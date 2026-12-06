# Regression Radar — Delivery Plan

## Planning basis

Provisional 12-week internal-tool plan, 2026-12-06 through 2027-03-06, at 0.5 FTE. Sponsor and KPI owner are TBD; confirm the exact deadline and team composition before M0 exit. Estimates are person-hours P50/P90 and include a ≥20% uncertainty buffer at P90. Rebaseline when any milestone slips >20%. Dates remain planning assumptions.

## Milestones

| ID | Window | Goal / scope | Exit criteria | Deps | Estimate P50/P90 | Risks | Demo |
|---|---|---|---|---|---:|---|---|
| M0 Foundation & baseline | Dec 7–18, 2026 | A-003/A-004 confirmation, baseline measurements, threat review; G1, G2 | Sponsor signs user/KPI/constraints; baseline run-time, test coverage, security findings recorded; pilot repo list approved | — | 24/36 h | R-007 | Approved measurement and threat baseline |
| M1 Secure walking skeleton | Dec 21, 2026–Jan 15, 2027 | Keep Actions path least privilege; harden local API boundary; CI quality gates; G2 | No shared API; repo path allowlist/auth tests pass; workflow token review passes; one end-to-end PR comment in a repository approved for testing | M0 | 48/72 h | R-001, R-002 | PR receives report-only comment after repository approval |
| M2 Evaluation-ready MVP | Jan 18–Feb 5, 2027 | Stable evidence report, low-data UX, labelled replay set; G1 | ≥50 time-split labelled PRs; recall/FPR and latency measured; source-egress test passes; deterministic output regression gate passes | M1 | 48/72 h | R-003, R-004 | Replay dashboard/report with limitations |
| M3 Internal pilot & hardening | Feb 8–26, 2027 | 30-PR opt-in pilot, feedback, accessibility, observability; G1–G3 | ≥30 eligible PRs or record blocked sample; usage and run success measured; no unresolved critical/high security findings; rollback demonstrated | M2 | 56/84 h | R-003, R-005, R-006 | Pilot readout and rollback demo |
| M4 Launch decision | Mar 1–6, 2027 | Go / iterate / stop decision; G1–G3 | KRs reviewed; residual risks accepted by sponsor; release/rollback notes and ownership documented | M3 | 16/24 h | R-007 | Decision memo and next-quarter backlog |

## Critical path

```mermaid
flowchart LR
  M0[ M0 Confirm scope and baseline ] --> M1[ M1 Secure skeleton ]
  M1 --> M2[ M2 Evaluation-ready MVP ]
  M2 --> M3[ M3 Internal pilot ]
  M3 --> M4[ M4 Launch decision ]
  M0 -. parallel: labelled data approval .-> M2
  M1 -. parallel: accessibility and CI .-> M3
```

Critical path: sponsor/pilot approval → security boundary → evaluation corpus → pilot sample → decision. A blocked corpus or security review shifts launch; do not relax gates to preserve dates.

## Parallel lanes

- **Engineering:** M1 API/workflow boundary, CI, engine tests; then M2 replay harness.
- **Product:** M0 interview/pilot criteria; M2 label protocol; M3 user feedback.
- **Security/privacy:** M0 threat review; M1 workflow/API review; M3 residual-risk sign-off.

## Release strategy

1. Local and test-repository validation.
2. Enable workflow only after an internal repository allowlist and privacy protocol are approved; currently no repositories are approved.
3. Report-only PR comments; no merge/approval/block behavior.
4. Expand only after M3 gates and sponsor decision.
5. Roll back by disabling the workflow or reverting the workflow change; current design has no persisted data migration.

## Budget and capacity

- Capacity: provisional 0.5 FTE (assumed 20 h/week, 240 h across 12 weeks); sponsor, KPI owner, and team composition are TBD. Estimates total P50 192 h, P90 288 h; P90 exceeds assumed capacity by 48 h, so scope must be cut or capacity/date reset if uncertainty realizes. [A-003]
- Service budget: ≤$100/month pilot incremental infrastructure; ≤$25/month optional AI. Existing GitHub plan excluded. [A-006]
- Buffer policy: P90 estimates carry ≥20% over P50; reserve the final week for integration and contingency. Protect security and evaluation gates before optional UI polish.

## Definition of Ready

- User problem and measurable acceptance criteria agreed.
- Files/modules, dependencies, security/privacy impact, owner, and rollback known.
- Test data is synthetic or approved; external egress is explicit.
- Task ≤8 h and traces to a goal, risk, and milestone.

## Definition of Done

- Acceptance check passes and evidence is recorded; no secrets/source are logged or sent externally.
- Docs and error states updated; CI checks pass; security impact reviewed.
- No unresolved critical/high issue; rollback path remains available.
- Tracker state, dependency, and changelog updated.

## Change control

Any milestone slip >20%, new external data processor, persistent source storage, or change to report-only behavior requires a documented ADR and replan. Scope reduction is preferred over weakening privacy, least-privilege, or evidence gates.

## Completed implementation baseline (preserved from the prior `PLAN.md`)

These are the repository's existing delivery records, not claims newly verified by running tests during this planning update. [F]

| Phase | Recorded status | Existing acceptance evidence |
|---|---|---|
| Phase 0 — Foundation | ✅ complete | `pyproject.toml`, package scaffold, `AGENTS.md`, `README.md`, `PLAN.md`, `DECISIONS.md`, scoring config, `.gitignore`, `.env.example`; prior plan records editable install success |
| Phase 1 — Git history and diff parsing | ✅ complete | Commit metadata, bug-fix heuristics, ref diff, structured `FileDiff`; empty/shallow/rename/merge handling; prior plan recorded 59 tests and Ruff clean |
| Phase 2 — Intelligence engine | ✅ complete | Hotspot, co-change, test-gap, ownership signals with evidence, recommendations, data quality; prior plan recorded 23 unit tests and Ruff clean |
| Phase 3 — Scoring and CLI reports | ✅ complete | Configurable deterministic 0–100 score, category, terminal/Markdown/JSON, CLI options, boundary tests |
| Phase 4 — GitHub Actions | ✅ complete | PR workflow, full-history checkout, sticky comment update, `contents: read` + `pull-requests: write`, no approval/merge/block |
| Phase 5 — Optional AI | ✅ complete | Optional Gemini explanation, score/evidence constraints, fallback without key, metadata-only payload per repo docs |
| Phase 6 — Hackathon validation | ✅ complete | Reproducible demo repo, historical replay without future leakage, evaluation report, baseline comparison, limitations |

The earlier plan's implementation-phase checklist is retained in this summary; detailed current work state belongs in `tracker.md`. M0–M4 below are the next internal validation and rollout plan, not a re-labeling of completed engineering phases.

## Phase 1 engineering completion evidence — 2026-12-06

- Socket-enabled full suite: `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → 116 passed, 1 skipped, 81% branch-aware coverage in 541.31s (Python 3.14.6). Live API auth/root test ran and passed; only remaining skip is Windows directory symlink creation unavailable under elevated execution. The non-Git temp-directory test now caps upward Git discovery for elevated environments.
- Live API cases verified: missing and invalid tokens return 401, request outside configured repository root returns 403, valid token and in-root repository returns 200. API request streams remain bounded to 65,536 bytes. Git diff subprocess output is now capped during capture at 10,000,000 bytes; API returns 413 on overflow. Git refs are resolved to OIDs; diff external helpers/textconv are disabled; each Git child has a 20-second timeout.
- `actionlint` v1.7.12 and PyYAML parsing passed for both workflow files; PyYAML also parsed Compose. Docker Compose v5.8.1 `config` validation passed with no interpolation and with temporary non-secret interpolation values. Actual Docker build/start is unverified because the Docker engine is unavailable. Pilot Actions workflow was not run because the gate must remain disabled pending human approvals.
- `python -m ruff check src tests`, UI `npm run build`, `npm run lint`, and `git diff --check` passed. UI chunks remain 265.89 kB entry and 367.22 kB lazy Overview.
- Added `.github/workflows/ci.yml`: read-only Python/UI jobs, pinned actions, isolated Python venv, Ruff, full tests with ≥80% coverage gate, pip-audit, npm audit, UI lint/build. `actionlint` passes both workflow files and the CI action SHAs match their official upstream tags. `npm audit --audit-level=high` reports 0 vulnerabilities; isolated `pip-audit` reports no known vulnerabilities. Actual hosted run and repository branch-rule enforcement were not changed or verified.
- No commit, push, deployment, or pilot activation. M0 remains BLOCKED on sponsor/KPI owner, approved schedule/staffing, repository allowlist, and privacy/evaluation decisions. See current task states in `tracker.md`; unresolved platform and approval issues in `BUGS.md`; commands and chronology in `LOG.md`.

## Phase 2 product completion evidence — 2026-12-06

- Final sandbox regression rerun: backend **115 passed, 2 skipped, 81% branch-aware coverage** in 128.77s; skipped cases were directory symlink creation and live loopback API integration (environment limits). Live auth/root integration remains verified by the socket-enabled Phase 1 run above. Ruff and `git diff --check` pass.
- Fixed frontend Markdown report integration: client sends the bearer token; result view offers a Markdown download with loading and visible failure recovery. Four UI journeys cover empty/loading/success/history, local GitHub URL rejection, API error/retry; a client unit test checks bearer header forwarding.
- Added Vitest/jsdom/Testing Library and `npm test`. Latest frontend checks: 5 UI tests passed; `npm run lint`, `npm run build`, and `npm audit --audit-level=high` passed (0 vulnerabilities). CI workflow now runs UI journey tests.
- Existing GitHub PR input is the gated GitHub Actions workflow; local UI path analysis is by design. Workflow runtime remains blocked by no approved pilot repo/privacy protocol.
- Dependency impact is explicitly blocked pending acceptance criteria: the blueprint does not define ecosystems, direct/transitive impact semantics, or scoring evidence. No dedicated dependency graph or PR package impact analysis exists; `pip-audit`/`npm audit` check this app's dependencies. See B-DEP-01; do not claim this feature is present.

## Phase 3 quality and security evidence — 2026-12-06

- Bounded all API Git output paths that capture changed diffs, changed paths and commit history to 10 MB per subprocess. Overflow maps to 413. Added Git history and name-only cap regression tests plus API history-overflow mapping test; retained reference resolution, process timeout and external-diff suppression.
- Improved UI accessibility semantics for validation, loading, errors and the score gauge. Added visible keyboard focus for the AI toggle and responsive mobile navigation/history rows. Added a layout regression test; UI suite now **6 passed**.
- Added optional-AI tests for no-key, provider success, empty output and provider failure. The success test verifies a source-excerpt fixture is excluded from provider prompt and that score/category/actions remain unchanged.
- Final backend regression: **122 passed, 2 skipped, 82% branch-aware coverage** in 133.77s. Skips are Windows symlink creation and sandbox-restricted loopback. Ruff, UI lint/build, and `git diff --check` passed. Build output: entry 266.18 kB, lazy Overview 367.22 kB.
- Current dependency audit status: `npm audit --audit-level=high` could not reach `registry.npmjs.org` (DNS `ENOTFOUND`); `python -m pip_audit` could not run because module is unavailable. Prior Phase 2 audit evidence remains historical; current advisories are unverified. No dependency upgrades were made.
- No representative latency/peak-memory benchmark, manual screen-reader run, live socket rerun, hosted workflow run, commit, push, deployment, or real PR processing. API remains loopback-only; pilot remains disabled; B-DEP-01 remains blocked.

## Phase 4 deployment readiness — 2026-12-06

- Rebuilt `Dockerfile` as a non-root API image (UID 10001) with `/ready` healthcheck; added `.dockerignore` exclusions for `.env`, Git metadata, tests, caches and frontend build outputs. Added a Node 24 frontend build plus unprivileged Nginx image with same-origin API proxy, SPA fallback and readiness route. No image was built locally because Docker is not installed.
- Reworked Compose for API + UI services. API mounts only `REGRESSION_RADAR_REPO_ROOT` read-only at `/repos`; allowed roots are fixed to `/repos`; both published ports bind `127.0.0.1`; health checks, startup dependency, configurable Uvicorn log level and 10 MB × 3 Docker log rotation are configured.
- Added `/ready`, which returns 503 without a token or valid repository roots; UI status and container health checks now use readiness. Tests cover missing token/root, nonexistent root and ready configuration.
- Fixed `.env.example` mismatch: the documented `WEIGHTS_CONFIG` variable now overrides TOML configuration and has a test. Token template is blank so Compose refuses startup until a local token is set. `.env` is absent and excluded from build contexts.
- Added `docs/DEPLOYMENT.md` and linked it from README. CI now includes Compose config validation, API/UI image builds and local health/UI/API-auth smoke checks with a dummy token; no deployment/publishing step was added.
- Backend final: **124 passed, 2 skipped, 82% branch-aware coverage** (135.64s, Python 3.14.6). Two skips: Windows symlink and sandbox loopback. API/scoring focus: 26 passed, 2 skipped. UI: 7 passed; production build and lint pass; Ruff and `git diff --check` pass.
- Synthetic 42-commit, one-file analysis smoke: 2.26 seconds and 1.24 MiB Python-traced peak. It is a single small fixture run and does not represent production p50/p95 or subprocess peak memory.
- Deployment limitations: Docker, Compose, YAML parser and actionlint unavailable in this workspace. Thus current Dockerfiles, Nginx config, Compose YAML, and modified CI workflow were not locally parsed/built/run. Hosted CI has not run. Current npm/pip audits remain blocked under B-AUDIT-01. Image tags are mutable and must be digest-pinned before release. API remains loopback-only; pilot remains disabled; no real PR, commit, push or deployment occurred.

## Phase 4B release blocker closure — 2026-12-06

- **B-CMP-01: BLOCKED.** Rechecked tool availability: Docker Engine/Compose, Podman, actionlint and YAML validation tools are unavailable. Therefore latest Compose/workflow syntax, API/UI image builds and health/readiness/auth/proxy runtime smoke checks were not executed. GitHub read-only Actions API showed 0 destination runs. Source has historical successful PR runs, but they do not include or validate this unpushed Phase 4 configuration.
- **B-IMG-01: BLOCKED.** Current Dockerfiles retain mutable Python 3.11 slim, Node 24 Alpine and Nginx unprivileged stable Alpine tags. Consulted official Docker Hub pages; the exposed digest/platform metadata was inconsistent across page snapshots, and target platform/build validation is unavailable. No digest was guessed or applied.
- **B-AUDIT-01: BLOCKED.** Repeated `npm audit --audit-level=high` failed at `registry.npmjs.org` DNS resolution. `uvx --from pip-audit pip-audit` could not persist uv's managed interpreter metadata/cache under the sandbox. No current vulnerability status can be claimed.
- **B-OBS-01: LOCAL CONTROLS VERIFIED BY INSPECTION; SHARED OBSERVABILITY BLOCKED.** `/health` is liveness; `/ready` checks token and configured roots. Compose is loopback-only, containers are non-root, logs use stdout/stderr with JSON-file rotation (10 MB × 3). External metrics, dashboards, alerting and centralized logs have no configured infrastructure or approved owner. Existing application debug logs may contain local paths/commands; keep debug logging disabled for shared exposure.
- **Fresh local regression:** Python 3.14.6 full backend suite **124 passed, 2 skipped, 82% branch-aware coverage** in 208.04 s; Ruff passed. UI tests **7 passed**, lint passed and production build passed (entry 266.18 kB / 85.20 kB gzip; Overview 367.22 kB / 106.22 kB gzip). These checks do not validate image/runtime or dependency advisories.
- M0 and release readiness remain **BLOCKED**. API and UI remain loopback-bound; pilot remains disabled. No real PR data, secrets, deployment, commit or push was used.

## Finalization — 2026-12-06

- Audited the remaining T-001 through T-013 rows. T-001/T-003 and downstream evaluation/pilot tasks still require human privacy, ownership, staffing, repository and data approvals. T-004/T-005 remain verified; the symlink case needs a symlink-capable host. T-006/T-007 are implemented but latest workflow validation/hosted execution is blocked by unavailable validators and the fact that local changes have not been published. No other safe, unblocked implementation task remains in the tracker queue.
- Git tracking diagnosis: configured remotes are `origin=https://github.com/VishnuKullkarni-dev/Regression-Radar-ai.git` and `upstream=https://github.com/VishnuCoderr/Regression-Radar-ai.git`. GitHub API confirmed destination and source `main` at `bba70893aef3bf8b3f00e9451d08be2d7f94e64d`; destination main equals local HEAD. The local remote-tracking ref `refs/remotes/origin/main` was missing, causing the `[gone]` marker. Restored that local tracking ref to the verified SHA; branch now reports `main [origin/main]` and no ahead/behind count. Shell `git ls-remote` could not resolve/connect; no fetch, worktree rewrite, commit or push occurred.
- Added `docs/RELEASE-VALIDATION.md` with exact Docker/Compose smoke commands, destination CI instructions, Python/npm audit commands, digest/platform metadata requirements, and observability/M0 gates. Updated deployment and README links.
- Hardened the CI container smoke to verify both missing-token 401 and valid synthetic-token 400 from a deliberately nonexistent path (auth passes; analysis does not run). Expanded Python CI installation/audit to include the optional `ai` extra. Latest workflow syntax/runtime remain unverified until a Docker-enabled CI run.
- Fresh full local regression result from Phase 4B remains: backend 124 passed, 2 skipped, 82% branch coverage; Ruff passed; UI 7 tests, lint and production build passed. Final rerun after workflow/docs edits: backend 124 passed, 2 skipped, 82% branch coverage in 161.77 s; Ruff and pip check passed; UI 7 passed, lint/build passed. npm/pip audits remain blocked and were not repeated.
- M0 and release readiness remain BLOCKED. API remains loopback-only; pilot disabled; no real PR, deployment, commit or push.

## Final release verification — 2026-12-06

Fresh validation after all local workflow and runbook edits: backend **124 passed, 2 skipped, 82% branch-aware coverage** in 56.79 s on Python 3.14.6; Ruff 0.17.4, `python -m pip check`, UI tests (7), UI lint and production build passed. Build chunks: entry 266.18 kB / 85.20 kB gzip; Overview 367.22 kB / 106.22 kB gzip. `git diff --check` passed. Credential marker scan found no common GitHub/OpenAI/Google token forms or private-key header; `.env` is absent (scan limitations apply).

Docker/Compose, actionlint and current dependency audit tooling are unavailable; npm audit remains blocked on registry DNS. No CI run of these unpushed local changes exists. Do not claim current dependency or container security is passed. Release stays blocked on Docker runner validation, network audits, reviewed image digests/platform, and M0 human approvals. No push, deployment, pilot activation or real PR processing occurred.

### Local Git completion

Created 22 focused, non-empty Conventional Commits, then committed the final audit record as commit 23. Final pre-closeout verification confirmed all earlier groups were non-empty, commit subjects followed Conventional Commit form, `main` tracked the verified `origin/main` SHA, and the worktree/index were clean. The final record is committed locally only; no push was made.

## Remote release gate — 2026-12-07

Read-only verification confirms destination `origin/main` and `upstream/main` at `bba70893aef3bf8b3f00e9451d08be2d7f94e64d`, which is the merge base of local `main`; 23 local commits are a fast-forward. Current destination Actions runs could not be queried (GitHub API HTTP 403 rate limit). The committed CI workflow runs on push to `main` or pull request. Await explicit push authorization; then use `git push origin main` and inspect checks for the resulting exact head SHA. Do not enable the pilot or deploy; M0 approvals and container/security evidence remain gates.
