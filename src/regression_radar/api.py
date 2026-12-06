"""
api.py — FastAPI backend service for Regression Radar.

Provides REST endpoints for triggering PR risk analysis, webhook consumption,
and retrieving structured analysis results.
"""

from __future__ import annotations

import hmac
import os
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from starlette.types import ASGIApp, Receive, Scope, Send

from regression_radar import __version__
from regression_radar.cochange import calculate_cochange_signal
from regression_radar.diff_parser import parse_diff
from regression_radar.git_history import (
    GitOutputLimitExceeded,
    get_commits,
    get_diff,
    get_repo_stats,
    validate_repo,
)
from regression_radar.hotspot import calculate_hotspot_signal
from regression_radar.llm_explain import generate_ai_explanation
from regression_radar.models import AnalysisResult
from regression_radar.ownership import calculate_ownership_signal
from regression_radar.recommendations import build_recommendations
from regression_radar.report import format_markdown_report
from regression_radar.scoring import (
    build_analysis_result,
    compute_risk_score,
    load_scoring_config,
)
from regression_radar.test_gap import calculate_test_gap_signal

app = FastAPI(
    title="Regression Radar API",
    description="Backend service for Pull Request Risk Analysis",
    version=__version__,
)

_bearer = HTTPBearer(auto_error=False)
_RATE_LIMIT = 30
_RATE_WINDOW_SECONDS = 60.0
_rate_lock = Lock()
_rate_windows: dict[str, tuple[float, int]] = {}
_ANALYSIS_PATHS = {"/api/v1/analyze", "/api/v1/analyze/markdown"}
_MAX_REQUEST_BYTES = 65_536
_MAX_DIFF_BYTES = 10_000_000

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RequestBodyLimitMiddleware:
    """Bound request body buffering even when the caller uses chunked transfer."""

    def __init__(
        self,
        inner_app: ASGIApp,
        *,
        max_body_bytes: int,
        protected_paths: set[str],
    ) -> None:
        self.inner_app = inner_app
        self.max_body_bytes = max_body_bytes
        self.protected_paths = protected_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http" or scope.get("path") not in self.protected_paths:
            await self.inner_app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        raw_length = headers.get(b"content-length")
        if raw_length is not None:
            try:
                declared_length = int(raw_length)
            except ValueError:
                await self._reject(scope, receive, send, 400, "Invalid Content-Length.")
                return
            if declared_length < 0:
                await self._reject(scope, receive, send, 400, "Invalid Content-Length.")
                return
            if declared_length > self.max_body_bytes:
                await self._reject(scope, receive, send, 413, "Request body is too large.")
                return

        chunks: list[bytes] = []
        body_length = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            body_length += len(chunk)
            if body_length > self.max_body_bytes:
                await self._reject(scope, receive, send, 413, "Request body is too large.")
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break

        body = b"".join(chunks)
        body_sent = False

        async def replay_body() -> dict:
            nonlocal body_sent
            if not body_sent:
                body_sent = True
                return {"type": "http.request", "body": body, "more_body": False}
            return {"type": "http.disconnect"}

        await self.inner_app(scope, replay_body, send)

    @staticmethod
    async def _reject(
        scope: Scope,
        receive: Receive,
        send: Send,
        status_code: int,
        detail: str,
    ) -> None:
        response = JSONResponse(status_code=status_code, content={"detail": detail})
        await response(scope, receive, send)


class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repo_path: str = Field(
        min_length=1, max_length=4096, description="Local repository filesystem path"
    )
    base_ref: str = Field(
        default="main", min_length=1, max_length=256, description="Base branch or ref"
    )
    head_ref: str = Field(
        default="HEAD", min_length=1, max_length=256, description="PR head branch or ref"
    )
    pr_author_email: str | None = Field(default=None, max_length=320, description="PR author email")
    use_ai: bool = Field(default=False, description="Enrich recommendations with AI")


class HealthResponse(BaseModel):
    status: str
    version: str


async def require_api_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> None:
    expected = os.environ.get("REGRESSION_RADAR_API_TOKEN", "")
    if not expected:
        raise HTTPException(status_code=503, detail="Analysis API token is not configured.")
    if credentials is None or not hmac.compare_digest(credentials.credentials, expected):
        raise HTTPException(
            status_code=401,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def _allow_analysis_request(client_id: str, now: float | None = None) -> bool:
    current = monotonic() if now is None else now
    with _rate_lock:
        stale = [
            key for key, (started, _) in _rate_windows.items()
            if current - started >= _RATE_WINDOW_SECONDS
        ]
        for key in stale:
            _rate_windows.pop(key, None)

        started, count = _rate_windows.get(client_id, (current, 0))
        if current - started >= _RATE_WINDOW_SECONDS:
            started, count = current, 0
        if count >= _RATE_LIMIT:
            return False
        if client_id not in _rate_windows and len(_rate_windows) >= 1024:
            return False
        _rate_windows[client_id] = (started, count + 1)
        return True


class AnalysisRateLimitMiddleware:
    """Rate-limit analysis routes without buffering requests in BaseHTTPMiddleware."""

    def __init__(self, inner_app: ASGIApp, *, protected_paths: set[str]) -> None:
        self.inner_app = inner_app
        self.protected_paths = protected_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") == "http" and scope.get("path") in self.protected_paths:
            client = scope.get("client")
            client_id = client[0] if client else "unknown"
            if not _allow_analysis_request(client_id):
                response = JSONResponse(
                    status_code=429,
                    content={"detail": "Analysis request rate limit exceeded."},
                    headers={"Retry-After": str(int(_RATE_WINDOW_SECONDS))},
                )
                await response(scope, receive, send)
                return
        await self.inner_app(scope, receive, send)


app.add_middleware(
    RequestBodyLimitMiddleware,
    max_body_bytes=_MAX_REQUEST_BYTES,
    protected_paths=_ANALYSIS_PATHS,
)
app.add_middleware(AnalysisRateLimitMiddleware, protected_paths=_ANALYSIS_PATHS)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Service health and version check."""
    return HealthResponse(status="healthy", version=__version__)


@app.get("/ready", response_model=HealthResponse)
def readiness_check() -> HealthResponse:
    """Report ready only when authentication and at least one readable root are configured."""
    if not os.environ.get("REGRESSION_RADAR_API_TOKEN", ""):
        raise HTTPException(status_code=503, detail="Analysis API token is not configured.")

    raw_roots = os.environ.get("REGRESSION_RADAR_ALLOWED_ROOTS", "")
    roots = [value.strip() for value in raw_roots.split(os.pathsep) if value.strip()]
    if not roots:
        raise HTTPException(status_code=503, detail="No approved repository roots are configured.")

    for value in roots:
        try:
            root = Path(value).expanduser().resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise HTTPException(
                status_code=503, detail="An approved repository root is unavailable."
            ) from exc
        if not root.is_dir():
            raise HTTPException(
                status_code=503, detail="An approved repository root is not a directory."
            )

    return HealthResponse(status="ready", version=__version__)


@app.get("/api/v1/config")
def get_config() -> dict:
    """Return default scoring weights and category thresholds."""
    return load_scoring_config()


def _run_analysis(req: AnalyzeRequest) -> AnalysisResult:
    path = Path(req.repo_path).expanduser()
    try:
        resolved_path = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail="Repository path is unavailable.") from exc

    raw_roots = os.environ.get("REGRESSION_RADAR_ALLOWED_ROOTS", "")
    if not raw_roots.strip():
        raise HTTPException(status_code=503, detail="No approved repository roots are configured.")

    roots: list[Path] = []
    for root_value in raw_roots.split(os.pathsep):
        if not root_value.strip():
            continue
        try:
            root = Path(root_value.strip()).expanduser().resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise HTTPException(
                status_code=503, detail="An approved repository root is unavailable."
            ) from exc
        if not root.is_dir():
            raise HTTPException(
                status_code=503, detail="An approved repository root is not a directory."
            )
        roots.append(root)

    if not roots:
        raise HTTPException(status_code=503, detail="No approved repository roots are configured.")

    if not any(resolved_path.is_relative_to(root) for root in roots):
        raise HTTPException(status_code=403, detail="Repository path is outside approved roots.")

    try:
        validated_path = validate_repo(resolved_path)
        if not any(validated_path.is_relative_to(root) for root in roots):
            raise HTTPException(
                status_code=403, detail="Repository path resolves outside approved roots."
            )
        stats = get_repo_stats(validated_path)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        raw_diff = get_diff(
            validated_path,
            base_ref=req.base_ref,
            head_ref=req.head_ref,
            max_output_bytes=_MAX_DIFF_BYTES,
        )
    except GitOutputLimitExceeded as exc:
        raise HTTPException(
            status_code=413, detail="Diff exceeds the analysis size limit."
        ) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Git diff failed: {exc}") from exc

    parsed_diff = parse_diff(raw_diff.text)
    if len(parsed_diff.files) > 500:
        raise HTTPException(status_code=413, detail="Diff exceeds the analysis size limit.")
    changed_files = parsed_diff.changed_paths
    try:
        history_commits = get_commits(
            validated_path,
            max_commits=2000,
            exclude_merges=True,
            max_output_bytes=_MAX_DIFF_BYTES,
        )
    except GitOutputLimitExceeded as exc:
        raise HTTPException(
            status_code=413, detail="Repository history exceeds the analysis size limit."
        ) from exc

    hotspot_signal = calculate_hotspot_signal(
        changed_files, history_commits, data_quality=stats.data_quality
    )
    cochange_signal = calculate_cochange_signal(
        changed_files, history_commits, data_quality=stats.data_quality
    )
    test_gap_signal = calculate_test_gap_signal(
        changed_files, history_commits, data_quality=stats.data_quality
    )
    ownership_signal = calculate_ownership_signal(
        changed_files,
        history_commits,
        pr_author_email=req.pr_author_email,
        data_quality=stats.data_quality,
    )

    signals = {
        "historical_hotspot": hotspot_signal,
        "cochange_anomaly": cochange_signal,
        "test_gap": test_gap_signal,
        "ownership": ownership_signal,
    }

    cfg = load_scoring_config()
    score, category, effective_weights = compute_risk_score(
        signals, weights=cfg["weights"], thresholds=cfg["thresholds"]
    )
    actions = build_recommendations(signals, score, category)

    result = build_analysis_result(
        signals=signals,
        base_ref=req.base_ref,
        head_ref=req.head_ref,
        total_files_changed=len(parsed_diff.files),
        additions=parsed_diff.total_additions,
        deletions=parsed_diff.total_deletions,
        data_quality=stats.data_quality,
        custom_weights=effective_weights,
        custom_thresholds=cfg["thresholds"],
        recommended_actions=actions,
    )

    if req.use_ai:
        enhanced_actions = generate_ai_explanation(result)
        result.recommended_actions = enhanced_actions

    return result


@app.post("/api/v1/analyze", response_model=AnalysisResult)
def analyze_endpoint(
    req: AnalyzeRequest, _token: None = Depends(require_api_token)
) -> AnalysisResult:
    """Analyze a pull request and return complete structured risk assessment."""
    return _run_analysis(req)


@app.post("/api/v1/analyze/markdown")
def analyze_markdown_endpoint(
    req: AnalyzeRequest, _token: None = Depends(require_api_token)
) -> dict[str, str]:
    """Analyze a pull request and return a pre-formatted GitHub PR comment."""
    result = _run_analysis(req)
    return {
        "markdown": format_markdown_report(result),
        "overall_score": str(result.overall_score),
        "category": result.risk_category.value,
    }
