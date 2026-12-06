"""
tests/test_api.py — Unit tests for FastAPI endpoints.

Tests combine direct route checks, scripted ASGI messages, and a loopback Uvicorn integration case.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials

from regression_radar.api import (
    _ANALYSIS_PATHS,
    _MAX_REQUEST_BYTES,
    AnalysisRateLimitMiddleware,
    AnalyzeRequest,
    RequestBodyLimitMiddleware,
    _allow_analysis_request,
    analyze_endpoint,
    analyze_markdown_endpoint,
    app,
    get_config,
    health_check,
    readiness_check,
    require_api_token,
)
from regression_radar.git_history import GitOutputLimitExceeded
from tests.conftest import GitRepoFixture


def _run_immediate(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("ASGI unit coroutine attempted asynchronous I/O.")


def _asgi_status(
    application, path: str, *, headers: list[tuple[bytes, bytes]] | None = None,
    chunks: list[bytes] | None = None, client_host: str = "127.0.0.1",
) -> int:
    body_chunks = chunks or [b""]
    messages = [
        {
            "type": "http.request",
            "body": chunk,
            "more_body": index < len(body_chunks) - 1,
        }
        for index, chunk in enumerate(body_chunks)
    ]
    sent = []

    async def receive():
        if messages:
            return messages.pop(0)
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": headers or [],
        "client": (client_host, 12345),
        "server": ("testserver", 80),
    }
    _run_immediate(application(scope, receive, send))
    return next(message["status"] for message in sent if message["type"] == "http.response.start")


class TestApiFunctions:
    def test_health_check(self) -> None:
        res = health_check()
        assert res.status == "healthy"
        assert res.version != ""

    def test_readiness_requires_api_token_and_valid_repository_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("REGRESSION_RADAR_API_TOKEN", raising=False)
        monkeypatch.delenv("REGRESSION_RADAR_ALLOWED_ROOTS", raising=False)
        with pytest.raises(HTTPException) as missing_token:
            readiness_check()
        assert missing_token.value.status_code == 503

        monkeypatch.setenv("REGRESSION_RADAR_API_TOKEN", "local-test-token")
        with pytest.raises(HTTPException) as missing_roots:
            readiness_check()
        assert missing_roots.value.status_code == 503

        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(tmp_path / "missing"))
        with pytest.raises(HTTPException) as missing_directory:
            readiness_check()
        assert missing_directory.value.status_code == 503

        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(tmp_path))
        ready = readiness_check()
        assert ready.status == "ready"

    def test_get_config(self) -> None:
        cfg = get_config()
        assert "weights" in cfg
        assert "thresholds" in cfg
        assert "historical_hotspot" in cfg["weights"]

    def test_analyze_invalid_path(self) -> None:
        req = AnalyzeRequest(repo_path="/path/that/does/not/exist")
        with pytest.raises(HTTPException) as exc_info:
            analyze_endpoint(req)
        assert exc_info.value.status_code == 400

    def test_analyze_valid_repo(
        self, git_repo_with_history: GitRepoFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(git_repo_with_history.path.parent))
        git_repo_with_history.branch("feature/test-branch", checkout=True)
        git_repo_with_history.write("src/app.py", "def main(): return 'modified'\n")
        git_repo_with_history.commit("feat: update app in feature branch")

        req = AnalyzeRequest(
            repo_path=str(git_repo_with_history.path),
            base_ref="main",
            head_ref="HEAD",
        )
        res = analyze_endpoint(req)
        assert res.total_files_changed == 1
        assert "historical_hotspot" in res.signals
        assert len(res.why_flagged) > 0

    def test_analyze_markdown(
        self, git_repo_with_history: GitRepoFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(git_repo_with_history.path.parent))
        git_repo_with_history.branch("feature/test-branch-2", checkout=True)
        git_repo_with_history.write("src/app.py", "def main(): return 'modified 2'\n")
        git_repo_with_history.commit("feat: another update")

        req = AnalyzeRequest(
            repo_path=str(git_repo_with_history.path),
            base_ref="main",
            head_ref="HEAD",
        )
        res = analyze_markdown_endpoint(req)
        assert "markdown" in res
        assert "Regression Risk:" in res["markdown"]

    def test_analysis_fails_closed_without_approved_roots(
        self, git_repo_with_history: GitRepoFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("REGRESSION_RADAR_ALLOWED_ROOTS", raising=False)
        req = AnalyzeRequest(repo_path=str(git_repo_with_history.path))
        with pytest.raises(HTTPException) as exc_info:
            analyze_endpoint(req)
        assert exc_info.value.status_code == 503

    def test_analysis_rejects_path_outside_approved_root(
        self, git_repo_with_history: GitRepoFixture, tmp_path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        approved_root = tmp_path / "approved"
        approved_root.mkdir()
        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(approved_root))
        req = AnalyzeRequest(repo_path=str(git_repo_with_history.path))
        with pytest.raises(HTTPException) as exc_info:
            analyze_endpoint(req)
        assert exc_info.value.status_code == 403

    def test_analysis_maps_git_output_limit_to_413(
        self,
        git_repo_with_history: GitRepoFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from regression_radar import api

        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(git_repo_with_history.path))

        def oversized_diff(*_args, **_kwargs):
            raise GitOutputLimitExceeded("Git output capped")

        monkeypatch.setattr(api, "get_diff", oversized_diff)
        with pytest.raises(HTTPException) as exc_info:
            analyze_endpoint(AnalyzeRequest(repo_path=str(git_repo_with_history.path)))

        assert exc_info.value.status_code == 413

    def test_analysis_maps_oversized_git_history_to_413(
        self,
        git_repo_with_history: GitRepoFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        from regression_radar import api

        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(git_repo_with_history.path))

        def oversized_history(*_args, **_kwargs):
            raise GitOutputLimitExceeded("history output capped")

        monkeypatch.setattr(api, "get_commits", oversized_history)
        with pytest.raises(HTTPException) as exc_info:
            api._run_analysis(AnalyzeRequest(repo_path=str(git_repo_with_history.path)))

        assert exc_info.value.status_code == 413
        assert "history exceeds" in exc_info.value.detail.lower()

    def test_analysis_rejects_parent_traversal(
        self, tmp_path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        approved_root = tmp_path / "approved"
        approved_root.mkdir()
        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(approved_root))
        req = AnalyzeRequest(repo_path=str(approved_root / ".." / "outside"))
        with pytest.raises(HTTPException) as exc_info:
            analyze_endpoint(req)
        assert exc_info.value.status_code in {400, 403}

    def test_analysis_rejects_symlink_escape(
        self, tmp_path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        approved_root = tmp_path / "approved"
        outside_root = tmp_path / "outside"
        approved_root.mkdir()
        outside_root.mkdir()
        link = approved_root / "escape"
        try:
            link.symlink_to(outside_root, target_is_directory=True)
        except OSError:
            pytest.skip("Directory symlinks are unavailable in this Windows environment.")

        monkeypatch.setenv("REGRESSION_RADAR_ALLOWED_ROOTS", str(approved_root))
        with pytest.raises(HTTPException) as exc_info:
            analyze_endpoint(AnalyzeRequest(repo_path=str(link)))
        assert exc_info.value.status_code == 403


class TestApiSecurity:
    def test_analysis_routes_declare_bearer_authentication(self) -> None:
        schema = app.openapi()
        for path in ("/api/v1/analyze", "/api/v1/analyze/markdown"):
            assert schema["paths"][path]["post"]["security"] == [{"HTTPBearer": []}]

    def test_live_api_auth_and_root_scope(
        self, git_repo_with_history: GitRepoFixture, tmp_path_factory: pytest.TempPathFactory
    ) -> None:
        project_root = Path(__file__).resolve().parents[1]
        outside_repo = tmp_path_factory.mktemp("outside-repo")
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]

        child_env = os.environ.copy()
        child_env["PYTHONPATH"] = str(project_root / "src")
        child_env["REGRESSION_RADAR_API_TOKEN"] = "live-test-token"
        child_env["REGRESSION_RADAR_ALLOWED_ROOTS"] = str(git_repo_with_history.path)
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "regression_radar.api:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "error",
            ],
            cwd=project_root,
            env=child_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        base_url = f"http://127.0.0.1:{port}"
        try:
            for _ in range(100):
                if server.poll() is not None:
                    pytest.fail("Uvicorn exited before the API became ready.")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                pytest.skip(
                    "Loopback Uvicorn did not start in this sandbox; "
                    "live socket behavior is unverified."
                )

            payload = {"repo_path": str(git_repo_with_history.path)}
            with httpx.Client(base_url=base_url, timeout=30) as client:
                missing = client.post("/api/v1/analyze", json=payload)
                invalid = client.post(
                    "/api/v1/analyze",
                    json=payload,
                    headers={"Authorization": "Bearer wrong"},
                )
                outside = client.post(
                    "/api/v1/analyze",
                    json={"repo_path": str(outside_repo)},
                    headers={"Authorization": "Bearer live-test-token"},
                )
                authorized = client.post(
                    "/api/v1/analyze",
                    json=payload,
                    headers={"Authorization": "Bearer live-test-token"},
                )
            assert missing.status_code == 401
            assert invalid.status_code == 401
            assert outside.status_code == 403
            assert authorized.status_code == 200, authorized.text
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)

    def test_analysis_requires_configured_token(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("REGRESSION_RADAR_API_TOKEN", raising=False)
        with pytest.raises(HTTPException) as exc_info:
            _run_immediate(require_api_token(None))
        assert exc_info.value.status_code == 503

    def test_analysis_rejects_missing_and_invalid_tokens(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REGRESSION_RADAR_API_TOKEN", "test-token")
        with pytest.raises(HTTPException) as missing:
            _run_immediate(require_api_token(None))
        assert missing.value.status_code == 401
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="wrong")
        with pytest.raises(HTTPException) as invalid:
            _run_immediate(require_api_token(credentials))
        assert invalid.value.status_code == 401
        valid = HTTPAuthorizationCredentials(scheme="Bearer", credentials="test-token")
        assert _run_immediate(require_api_token(valid)) is None

    def test_asgi_authentication_rejects_missing_and_invalid_tokens(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REGRESSION_RADAR_API_TOKEN", "test-token")

        async def auth_handler(scope, receive, send):
            authorization = dict(scope.get("headers", [])).get(b"authorization", b"").decode()
            scheme, separator, token = authorization.partition(" ")
            credentials = (
                HTTPAuthorizationCredentials(scheme=scheme, credentials=token)
                if separator and scheme.lower() == "bearer"
                else None
            )
            try:
                _run_immediate(require_api_token(credentials))
                response = Response(status_code=204)
            except HTTPException as exc:
                response = JSONResponse(
                    status_code=exc.status_code,
                    content={"detail": exc.detail},
                    headers=exc.headers,
                )
            await response(scope, receive, send)

        asgi_app = AnalysisRateLimitMiddleware(
            RequestBodyLimitMiddleware(
                auth_handler,
                max_body_bytes=_MAX_REQUEST_BYTES,
                protected_paths=_ANALYSIS_PATHS,
            ),
            protected_paths=_ANALYSIS_PATHS,
        )

        assert _asgi_status(asgi_app, "/api/v1/analyze", chunks=[b"{}"]) == 401
        assert _asgi_status(
            asgi_app,
            "/api/v1/analyze",
            headers=[(b"authorization", b"Bearer wrong")],
            chunks=[b"{}"],
        ) == 401
        assert _asgi_status(
            asgi_app,
            "/api/v1/analyze",
            headers=[(b"authorization", b"Bearer test-token")],
            chunks=[b"{}"],
        ) == 204
        assert _asgi_status(
            app,
            "/api/v1/analyze",
            chunks=[b'{"repo_path":"/repo"}'],
        ) == 401
        assert _asgi_status(
            app,
            "/api/v1/analyze",
            headers=[(b"authorization", b"Bearer wrong")],
            chunks=[b'{"repo_path":"/repo"}'],
        ) == 401

    def test_request_fields_are_bounded(self) -> None:
        with pytest.raises(ValueError):
            AnalyzeRequest(repo_path="/repo", base_ref="b" * 257)

    def test_chunked_body_exceeding_limit_is_rejected(self) -> None:
        async def sink(scope, receive, send):
            response = Response(status_code=204)
            await response(scope, receive, send)

        asgi_app = RequestBodyLimitMiddleware(
            sink,
            max_body_bytes=_MAX_REQUEST_BYTES,
            protected_paths=_ANALYSIS_PATHS,
        )
        assert _asgi_status(
            asgi_app,
            "/api/v1/analyze",
            chunks=[b"a" * 40_000, b"b" * 30_000],
        ) == 413
        assert _asgi_status(
            app,
            "/api/v1/analyze",
            chunks=[b"a" * 40_000, b"b" * 30_000],
        ) == 413

    def test_analysis_rate_limit_is_bounded_and_resets(self) -> None:
        from regression_radar import api

        with api._rate_lock:
            api._rate_windows.clear()
        for _ in range(api._RATE_LIMIT):
            assert _allow_analysis_request("test-client", now=100.0)
        assert not _allow_analysis_request("test-client", now=100.0)
        assert _allow_analysis_request("test-client", now=161.0)

    def test_asgi_rate_limit_blocks_after_threshold(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from regression_radar import api

        monkeypatch.delenv("REGRESSION_RADAR_API_TOKEN", raising=False)
        with api._rate_lock:
            api._rate_windows.clear()

        async def sink(scope, receive, send):
            response = Response(status_code=204)
            await response(scope, receive, send)

        asgi_app = AnalysisRateLimitMiddleware(sink, protected_paths=_ANALYSIS_PATHS)
        codes = [
            _asgi_status(asgi_app, "/api/v1/analyze", client_host="test-client")
            for _ in range(api._RATE_LIMIT + 1)
        ]
        assert codes[:-1] == [204] * api._RATE_LIMIT
        assert codes[-1] == 429

        with api._rate_lock:
            api._rate_windows.clear()
        app_codes = [
            _asgi_status(app, "/api/v1/analyze", chunks=[b'{"repo_path":"/repo"}'])
            for _ in range(api._RATE_LIMIT + 1)
        ]
        assert app_codes[:-1] == [503] * api._RATE_LIMIT
        assert app_codes[-1] == 429
