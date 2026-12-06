# Regression Radar — Blueprint

## 1. Overview and boundary

Internal GitHub PR review aid. Existing Python engine reads local Git history and PR diffs; GitHub Actions invokes the CLI and publishes a report-only PR comment. FastAPI and React provide a local interface. The score is a deterministic prioritisation signal, never an automated decision. [F]

**Boundary:** No pilot repositories are approved, and no shared deployment is authorized. GitHub Actions remains gated to an approved repository; its analysis and comment jobs are separated. The FastAPI API is local-only, bearer-token protected, and restricted to configured repository roots. No database or server-side analysis persistence is present; UI history is in-memory for the browser session. [F]

## 2. Architecture

### C4 L1 — Context

```mermaid
flowchart LR
  Author[PR author] --> GH[GitHub repository and PR]
  Reviewer[Human reviewer] --> GH
  GH --> Actions[Regression Radar GitHub Actions]
  Actions --> Comment[Report-only PR comment]
  Dev[Developer] --> CLI[Local CLI]
  Dev --> UI[React local UI]
  UI --> API[FastAPI local API]
  API --> Engine[Analysis engine]
  CLI --> Engine
  Actions --> Engine
  Engine --> Git[(Checked-out Git history and diff)]
  Engine -. structured findings only, opt-in .-> Gemini[Gemini API]
```

### C4 L2 — Containers and responsibilities

| Component | Current responsibility | Trust boundary |
|---|---|---|
| Python analysis package | Extract Git data, parse diffs, compute hotspot/co-change/test-gap/ownership signals, score, recommend, render | Treat repository metadata as untrusted input; deterministic engine has no network requirement |
| `rr` CLI | Local inspection and analysis; terminal/Markdown/JSON output | User process and local filesystem permissions |
| FastAPI | `/health`, `/ready`, `/api/v1/config`, `/api/v1/analyze`, `/api/v1/analyze/markdown` | Analysis requires `REGRESSION_RADAR_API_TOKEN`, configured approved roots, bounded fields/body, bounded diff/path/history Git output, rate limiting, and local-only bind; `/ready` verifies token and root availability [R-001] |
| React UI + unprivileged Nginx | Production static UI, same-origin proxy to FastAPI, SPA fallback | Browser boundary; API token remains in component memory; host UI/API bindings are loopback-only |
| Local Docker Compose | API and frontend containers; read-only host clone root mounted at `/repos`; rotating local logs and health checks | Local development only; no shared deployment, image publishing, or pilot activation |
| GitHub Actions workflow | Checkout trusted analyzer from base and PR merge commit as data, run report-only CLI, upload artifact, then comment for same-repository PRs | Analyzer job is `contents: read` only with no persisted checkout credentials; isolated comment job has `pull-requests: write` only. Fork PRs receive no comment. Actions are pinned to SHAs. |
| CI workflow | On PRs and pushes to `main`, run Python tests/coverage, Ruff, pip-audit, npm audit, UI lint/build | Separate from pilot workflow; read-only contents permission, pinned actions, no secrets, no deployment. Hosted run and required branch status rules remain pending. |
| Optional Gemini explanation | Summarize score/signals and recommendations; fallback stays deterministic | Third-party egress of structured findings only, requires explicit configuration and review |

### C4 L3 — Engine modules

`git_history.py` → `diff_parser.py` → parallel signal modules (`hotspot.py`, `cochange.py`, `test_gap.py`, `ownership.py`) → `scoring.py` → `recommendations.py` → `report.py`; entry points are `cli.py`, `api.py`, and the GitHub workflow. Pydantic v2 models in `models.py` are the internal contract. [F; legacy decisions D-001–D-007 in `DECISIONS.md`]

## 3. Stack decisions

| Choice | Why | Rejected alternative |
|---|---|---|
| Python 3.11+, Typer, Rich, Pydantic v2 | Existing CLI and validated models; local Git analysis | Rewriting engine in Node/Go adds migration cost without pilot evidence |
| Git CLI primary, GitPython helper | Stable Git log/diff behavior per D-001 | GitPython-only traversal |
| FastAPI + React/TypeScript | Existing API and UI support local/manual workflows | Replace with a new full-stack platform |
| GitHub Actions report-only integration | Existing delivery path, low infrastructure burden, repo-scoped token | GitHub App / hosted service now: more auth, tenancy, and operations work |
| TOML weights; no application database | Reproducible config and no central source retention | Database before a persistence requirement exists |
| Gemini optional, off without key | User value may merit summaries; deterministic fallback; metadata-only prompt | Mandatory LLM or sending diffs/source |

## 4. Data and lifecycle

### Current data model

```mermaid
erDiagram
  ANALYSIS_REQUEST ||--|| ANALYSIS_RESULT : produces
  ANALYSIS_RESULT ||--o{ SIGNAL_RESULT : contains
  SIGNAL_RESULT ||--o{ EVIDENCE : explains
  ANALYSIS_RESULT ||--|| RECOMMENDED_ACTIONS : suggests
```

`AnalyzeRequest`: `repo_path`, `base_ref`, `head_ref`, optional author email, `use_ai`. `AnalysisResult`: score/category, quality, refs, file and line counts, per-signal evidence, effective weights, reasons, recommended actions. [F]

- Git history and diffs are read from the checked-out repository; no server DB is configured. [F]
- API response is transient; React stores up to 50 analysis records in memory for the current page session. [F]
- Do not persist source, diffs, author email, or reviewer profiles centrally without an explicit privacy decision. [A-006]
- Retention target for future pilot metrics: aggregate counts only, 90 days, then delete; validate policy with sponsor. [A-006]
- Any database addition requires a new ADR for schema, tenant isolation, retention, deletion, and migration.

## 5. Interfaces and contracts

| Interface | Contract | Error / safety behavior |
|---|---|---|
| `GET /health` | `{status, version}` | Health only; do not expose environment or paths |
| `GET /ready` | `{status, version}` | 503 until API token and configured roots exist and are directories; never expose token or paths |
| `GET /api/v1/config` | Weights and category thresholds | Configuration validation; no secret values |
| `POST /api/v1/analyze` | Bearer token + `AnalyzeRequest` → `AnalysisResult` | Local-only; configured root allowlist, validated refs, field and declared body size bounds, Git timeout, diff bounds, rate limit |
| `POST /api/v1/analyze/markdown` | Bearer token + `AnalyzeRequest` → markdown, score, category | Same validation and path restrictions |
| CLI `rr inspect/analyse` | Local path, refs, format, config; stdout or output file | Non-zero exit and actionable diagnostic on invalid repo/diff |
| GitHub PR comment | Marker `<!-- regression-radar-comment -->`; create/update one bot-authored report | Workflow must fail visibly on analysis/comment error; never change PR state |

Keep current `/api/v1` contracts backward-compatible; add an API version before incompatible changes. GitHub workflow comments are idempotent by marker. [F]

## 6. Key flows

### Happy path

```mermaid
sequenceDiagram
  participant GH as GitHub PR
  participant CI as Actions
  participant RR as CLI / engine
  participant G as Checked-out Git
  participant C as PR comments API
  GH->>CI: opened / synchronize / reopened
  CI->>G: checkout PR and full history
  CI->>RR: analyse base..HEAD
  RR->>G: read refs, history, diff
  RR->>RR: four signals → deterministic score → recommendations
  RR-->>CI: Markdown report
  CI->>C: create or update marked comment
  C-->>GH: report for human review
```

### Failure path 1: insufficient or shallow history

```mermaid
sequenceDiagram
  participant RR as Engine
  participant G as Git
  RR->>G: read commits and diff
  G-->>RR: empty / shallow / invalid ref
  RR->>RR: lower data quality; mark signal unavailable or return diagnostic
  RR-->>CI: explicit warning; never imply confidence
  CI-->>GH: visible failure or low-data report
```

### Failure path 2: comment permissions or GitHub API failure

```mermaid
sequenceDiagram
  participant CI as Actions
  participant C as GitHub API
  CI->>C: list/create/update marked comment
  C-->>CI: 403 / 5xx / rate limit
  CI->>CI: fail visibly; do not retry without bounded backoff
  CI-->>GH: failed check with actionable permissions diagnostic
```

## 7. Non-functional requirements

Proposed pilot gates; measure before claiming attainment. [A-004]

| Area | Target |
|---|---|
| Latency | Engine p50 ≤20 s / p95 ≤60 s for ≤100k commits and ≤500 changed paths on 2 vCPU / 4 GiB runner; oversize inputs return a bounded warning |
| Availability | ≥99% successful analysis jobs over a rolling 30-day pilot window, excluding GitHub platform outages |
| Throughput | 20 concurrent PR jobs per organization without service contention; CI handles horizontal concurrency |
| Recovery | No persistent analysis state; RPO 0 for derived results. Restore workflow from Git; RTO ≤1 business day for pilot |
| Cost | Added cloud/service cost ≤$100/month for pilot excluding existing GitHub plan; Gemini spend ≤$25/month and disabled by default [A-006] |
| Accessibility | UI target WCAG 2.2 AA before general rollout; keyboard paths and status/error announcements required |
| Retention | No server-side source/diff persistence; pilot aggregate metrics retained ≤90 days pending policy approval |

## 8. Security and privacy

| STRIDE | Threat | Required control / gate |
|---|---|---|
| Spoofing | Unauthenticated caller invokes API as another user | Local-only bind or authenticated SSO/OIDC with user identity before shared deployment [R-001] |
| Tampering | Crafted repo path, Git refs, diff, or report content | Canonical allowlisted repo roots; resolve refs to commit object IDs before `git diff`/`git log`; reject option-like refs; path traversal and option-injection tests; bound Git runtime and output [R-008] |
| Repudiation | No evidence who triggered or published report | GitHub workflow run identity and audit log; avoid logging source or secrets |
| Information disclosure | API reads arbitrary local paths; metadata sent to Gemini; repo paths shown in browser history | Sandbox to approved repo roots; redact paths/emails from logs; Gemini explicit opt-in and metadata-only payload; CORS allowlist |
| Denial of service | Huge history/ref/diff or repeated requests exhaust runner | Git subprocess timeout, 15-minute workflow analysis job, analysis history/file/byte bounds, streaming request-body size enforcement, and per-client API rate limits |
| Elevation of privilege | PR workflow token can write more than comments or executes untrusted PR code with write token | `pull_request`; trusted base-branch analyzer treats PR checkout as data; separate same-repository comment job; minimal job permissions and SHA-pinned actions [R-002] |

**PII:** commit author names/emails and reviewer suggestions are personal data. Minimize output; do not retain profiles; display only when useful to reviewers. [A-006]

## 9. Optional AI

Current optional Gemini integration sends score, category, changed-file count, reasons, signal scores/explanations, test suggestions, and reviewer suggestions; it does not send source code. It cannot alter score/evidence and falls back to deterministic text. [F]

Gate: opt-in only, provider/data terms approved, metadata redaction documented, spend cap enforced, and tests prove payload excludes file contents/secrets. If unavailable, AI failure must not fail deterministic analysis.

## 10. Infrastructure and delivery

- Environments: local development, GitHub Actions pilot, optional isolated internal service after R-001.
- CI: Python tests/lint/type checks, UI test/build/lint, dependency audits, Compose validation, container image builds, and local health/auth smoke checks on PR. Hosted result and required branch checks remain unverified. Pilot workflow is separate and approval-gated. [F]
- Local Compose: two containers, non-root API process, unprivileged Nginx, selected clone-root read-only at `/repos`, API/UI published only on `127.0.0.1`, liveness/readiness checks, and bounded Docker log rotation. This is not a shared deployment profile.
- Rollout: opt-in on a small allowlist of internal repositories; report-only; feature flag/workflow disable is rollback.
- Rollback: disable workflow or revert workflow commit; no data migration needed in current design.
- Infrastructure-as-code: none required for CI pilot; introduce only with service deployment.

## 11. Observability

Local runtime exposes liveness (`/health`) and configuration readiness (`/ready`), writes application/server logs to stdout/stderr, and rotates container logs. No external metrics, dashboard, or alerting is configured. Future pilot metrics remain as proposed: capture job ID, duration, status, commit SHA, history depth bucket, counts, signal availability, and error class. Do not capture source, diff text, secrets, full paths, or author email. [A-004]

## 12. Test strategy

| Layer | Required coverage / gate |
|---|---|
| Unit | Parser, signals, scoring boundaries, deterministic same-input same-output, error mapping |
| Integration | Real temporary Git repos: empty, shallow, rename, merge, binary, invalid ref, no changed files |
| API | Schema, input validation, repo-root allowlist, auth, CORS, timeout, path traversal, rate limit |
| Container | Compose config, API/UI image builds, health/readiness, same-origin proxy, unauthenticated analysis rejection; synthetic-only smoke data |
| Workflow | PR opened/synchronize/reopened, marker idempotency, fork permissions, 403/429/5xx behavior |
| AI/privacy | Payload allowlist; source/secret non-egress; provider outage fallback; spend cap |
| UI | Keyboard accessibility, empty/loading/error states, secure repo picker, no persisted sensitive history |
| Acceptance | KRs 1.1–1.3 and 2.1–2.2 in `goals.md`; time-split evaluation to avoid future-data leakage |

Targets: ≥90% branch coverage for scoring/parsing modules; ≥80% overall engine statement coverage; zero known critical/high security findings at pilot. Proposed, not measured. [A-004]

## 13. Repository layout and conventions

Existing layout: `src/regression_radar/` engine and entry points; `tests/`; `configs/weights.toml`; `examples/`; `docs/`; `.github/workflows/`; `ui/`. Keep code in its owning module, Pydantic v2 at module boundaries, Python 3.11+ typing, structured logging, and tests under `tests/`. [F]

## 14. Decisions, risks, assumptions, questions

### ADRs

Legacy engineering decisions D-001–D-007 remain in `DECISIONS.md`; this project blueprint adds the product rollout decision:

**D-008 — Pilot through report-only GitHub Actions**

- Context: internal users need PR-time review context; a shared API currently lacks authentication and safely scoped repository access. [F, R-001]
- Options scored 1–5; weighted points = score × weight; higher is better.

| Criterion (weight) | Actions | GitHub App | Hosted SaaS |
|---|---:|---:|---:|
| Security / least privilege (30%) | 4 | 4 | 2 |
| Delivery effort (25%) | 5 | 2 | 1 |
| Adoption fit (20%) | 4 | 5 | 4 |
| Operating burden (15%) | 5 | 3 | 1 |
| UX flexibility (10%) | 3 | 4 | 5 |
| Weighted score / 5 | **4.30** | 3.55 | 2.35 |

- Decision: use existing Actions integration, allowlisted pilot repos, report-only comments, and minimum token permissions. Keep UI/API local-only until R-001 is fixed.
- Consequences: fastest validation and no central source store; Actions limits UX/control and needs safe handling for fork PRs.
- Reversibility: high; the analysis engine remains independent of delivery.
- Revisit when pilot KRs pass, team asks for broader repo onboarding, or workflow limits block adoption.

**D-009 — Local-only authenticated API and synthetic evaluation gate**

- Context: the user selected local-only API-key authentication, no shared deployment, no approved pilot repositories, and synthetic fixtures only until privacy approval.
- Decision: require `REGRESSION_RADAR_API_TOKEN` and `REGRESSION_RADAR_ALLOWED_ROOTS` for analysis; bind Compose to loopback; never enable a pilot or use real PR data until the allowlist and privacy protocol are approved. The UI holds the entered key in component memory and sends it only as a bearer header.
- Consequences: browser callers must enter the local key; API endpoint access is scoped by configured roots. The API remains unsuitable for shared deployment. Chunked and declared bodies are bounded, but live socket-level integration tests and a pre-capture diff byte cap remain open.
- Reversibility: configuration and UI wiring can be removed without data migration.

**D-012 — Package local production UI and API in loopback-only Compose**

- Context: the API image had no readiness check or correctly scoped clone mount, and the production UI build had no static server/proxy container.
- Decision: run a non-root Python API and unprivileged Nginx UI in local Compose; mount only the selected host clone root read-only at `/repos`; publish both ports on loopback; add `/ready`, health checks, rotating local logs, and CI image/runtime smoke checks using a non-secret placeholder token.
- Consequences: browser requests use a same-origin Nginx proxy; analyzed paths use `/repos/...`; actual local Docker runtime and hosted CI still need validation. This does not authorize shared hosting or pilot use.
- Reversibility: remove the frontend service, mounts, and local deployment docs without data migration.

Implementation validation (2026-12-06): live Uvicorn tests verify 401 for missing/invalid tokens, 403 outside configured roots, and 200 for authorized in-root analysis. Request-body and Git-diff capture limits return 413. Directory symlink escape test is skipped on this Windows host because symlink creation is unavailable; keep loopback-only regardless.

**D-010 — Isolate PR analysis from comment authority**

- Context: repository-controlled code must not receive a write token or AI secret.
- Decision: gate both jobs on the repository variable `REGRESSION_RADAR_PILOT_ENABLED == 'true'`; checkout analyzer code from the PR base commit and PR merge commit separately; run trusted code against the PR checkout in a read-only job, upload the report, then use an isolated same-repository comment job with only `pull-requests: write`. Skip the comment job for fork PRs. Pin actions to full SHAs.
- Consequences: fork PRs are analyzed but do not receive automated comments; base-version analyzer is used until merged. Action pin provenance is recorded in the workflow comments; `actionlint` is not currently installed.
- Reversibility: workflow can be disabled or reverted; no data migration is involved.

Implementation validation (2026-12-06): actionlint and YAML parsing pass. Compose configuration and interpolation validation pass; actual image build/container startup remains unverified without Docker Engine. Pilot stays disabled pending approval.

Phase 4 implementation validation (2026-12-06): API readiness tests, Python tests/Ruff, UI build/tests/lint passed. Docker/Compose executables and a YAML parser are unavailable in this workspace; image build, Compose config validation, and runtime remain explicitly blocked. CI now contains the equivalent Compose build/health/auth smoke gate. No workflow run or deployment was started.

### Risks

| ID | P×I (1–5) | Risk | Mitigation | Owner | Trigger |
|---|---:|---|---|---|---|
| R-001 | 4×5=20 | Unauthenticated API trusts caller path and can read files available to process | Local-only; canonical repo allowlist, auth, sandbox, rate limits, security tests before shared exposure | Engineering | Any non-local bind/deployment |
| R-002 | 3×5=15 | PR workflow comment token or untrusted code path enables unauthorized write | Minimize permissions; test fork behavior; pin actions; never run untrusted code with write token | Engineering | Before pilot activation |
| R-003 | 4×4=16 | Heuristic signal/weights mislead reviewers | Label score as prioritisation, show evidence/data quality, calibrate on held-out labelled PRs | Product + engineering | Pilot recall/FPR miss target |
| R-004 | 3×4=12 | Low or biased history creates weak signals | Explicit low-data states; minimum-history warning; evaluate varied repositories | Engineering | <30 commits / high low-data rate |
| R-005 | 3×4=12 | Commit names/emails or reviewer hints expose PII | Minimize output and logs; no central retention; policy review | Security/privacy reviewer | Before pilot metrics collection |
| R-006 | 3×3=9 | Gemini provider outage, policy change, or spend drift | Off by default, deterministic fallback, payload allowlist, budget cap | Engineering | Any opt-in enablement |
| R-007 | 4×3=12 | No confirmed deadline/team/KPI; proposed plan exceeds capacity | Rebaseline after sponsor confirms A-003/A-004 | Maintainer | Plan variance >20% |
| R-008 | 3×5=15 | Caller-controlled refs are inserted into Git command arguments; Git may parse option-like values as flags (including output-writing flags) | Resolve valid refs to commit OIDs before commands; reject option-like refs; add adversarial API/CLI tests | Engineering | Before untrusted/shared API use |

### Open questions

1. Confirm deadline, engineer capacity, and pilot sponsor; A-003 is provisional.
2. What is the internal identity provider, repo allowlist, data residency, and approval process? A-006 remains unconfirmed.
3. Which labelled PR corpus and reviewer-use mechanism can be used without collecting source or comment text?
4. Are GitHub Actions allowed on all target repos, including forks, and who owns permission setup?

### Glossary

| Term | Meaning |
|---|---|
| Risk-prioritisation score | Deterministic relative signal score from 0–100; not failure probability |
| Co-change | Files that historically changed in the same commits |
| Low-data state | Signal result flagged unavailable or weak due to sparse/shallow history |
| Report-only | Comment advises reviewers; it cannot approve, merge, or block |
