# Regression Radar — Engineering Log

## 2026-12-06 — Autonomous engineering loop

- Read `AGENTS.md`, `goals.md`, `blueprint.md`, `PLAN.md`, `tracker.md`, `DECISIONS.md`, and evaluation documentation; inspected current Git status, remotes, workflow, API test constraints, report module, and UI routing.
- Attempted live API auth/repository-root check with Uvicorn. Local bind succeeded, but loopback connection was denied by the execution environment; valid-token live response/root scope remain unverified. No API exposure change made.
- Manually reviewed `.github/workflows/regression-radar.yml`: pilot gate is explicit/default-disabled; analyzer uses `contents: read`; comment job is restricted to same-repository PRs and has `pull-requests: write`; actions are SHA-pinned; checkout credentials are not persisted. actionlint/YAML/Compose validator unavailable; no Actions run triggered.
- Added two tests for terminal report rendering (active and unavailable signals; populated and empty recommendations). `python -m pytest tests/test_report.py --no-cov` → 4 passed in 0.56s.
- Full suite: `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → 111 passed, 2 skipped, 78% branch-aware coverage, 95.49s, Python 3.14.6. Skips: Windows symlink limitation and loopback Uvicorn limitation. Report coverage 97%; CLI coverage 0%.
- Changed `ui/src/App.tsx` to lazy-load route components with a loading status. `npm run build` passed: entry JS 265.89 kB, Overview chunk 367.22 kB, AnalyzePR 19.01 kB, History 3.45 kB. `npm run lint` passed.
- `python -m ruff check .` passed. `git diff --check` passed. A full pytest invocation without `PYTHONPATH=src` initially imported an unrelated checkout and failed collection; corrected invocation above selects this repository's package and passed.
- Updated `tracker.md`, `PLAN.md`, and added this log plus `BUGS.md`. No application deployment, commit, push, or pilot activation.
- M0 remains BLOCKED; API remains loopback-only and pilot disabled.
- Follow-up: added `tests/test_cli.py` smoke coverage for `rr version`. Focused test passed (1 passed in 0.45s). Final full suite: 112 passed, 2 skipped, 81% branch-aware coverage, 93.18s; `cli.py` coverage 25%. Coverage threshold reached. No changes to pilot/API exposure or Git history.

## 2026-12-06 — Phase 1 engineering completion

- Reconciled the six planning/decision records with source, workflow, Compose, tests, local remotes and actual validation results. Kept M0 blocked and retained the disabled pilot gate.
- Live API integration initially failed its outside-root expectation. Root cause was test-fixture construction: its “outside” path was beneath the configured allowed root. Changed fixture to create a separate pytest-managed temporary directory and configured the allowed root to the repo itself. Socket-enabled live test passes: unauthenticated/wrong token 401, outside root 403, authorized in-root analysis 200.
- API Git diff capture now uses a pipe reader with a 10,000,000-byte stdout cap and terminates the Git child on overflow; endpoint responds 413. `--no-ext-diff` / `--no-textconv` prevent repo config launching external helpers. Added tests for bounded output, external helper suppression, and API 413 mapping. Focused tests: 11 passed.
- Fixed elevated-environment determinism in the non-Git directory test with `GIT_CEILING_DIRECTORIES`; isolated elevated test passes. It prevents a temp directory from being mistaken for a child of the host’s user-level repository.
- Validation tools ran from unique temporary locations, without project dependency changes: actionlint v1.7.12 passed after checksum verification; YAML parsing passed for workflow and Compose. Docker Compose v5.8.1 config validation passed both with no interpolation and with temporary non-secret values. No containers were started; Docker Engine remains unavailable.
- Final socket-enabled full suite: `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → 116 passed, 1 skipped, 81% branch-aware coverage, 541.31s, Python 3.14.6. Live API integration ran and passed. Only skip is directory symlink creation unavailable on Windows.
- `python -m ruff check src tests`, UI `npm run build`, UI `npm run lint`, and `git diff --check` passed. UI output: 265.89 kB entry and 367.22 kB lazy Overview chunk.
- Remaining gates: Docker engine build/start unavailable; GitHub Actions runtime must remain unrun until explicit pilot approval; symlink escape test requires a symlink-capable OS. No commit, push, deployment, or pilot enablement.
- Implemented planned unblocked T-007 in `.github/workflows/ci.yml`: backend and frontend read-only jobs, action SHAs pinned, Python venv isolated, pytest coverage gate ≥80%, Ruff, pip-audit, npm audit, UI lint/build. actionlint passes both workflow files and official action tag SHAs were checked.
- CI-equivalent local security checks: `npm audit --audit-level=high` → 0 vulnerabilities; isolated `pip-audit` over project declared dependencies → no known vulnerabilities. This is not a hosted CI run. Repo branch protection/ruleset was not edited; making checks required needs repository owner access.

## 2026-12-06 — Phase 2 product journey

- Audited `AnalyzePR.tsx`, API client, store, report endpoint, history page, Actions workflow and engine signals against the blueprint. GitHub PR integration is the existing gated Actions path; manual UI input is local-clone only; history is session-only.
- Fixed `/api/v1/analyze/markdown` frontend call to forward the local bearer token. Added result-view Markdown download with a loading label and visible error recovery.
- Added Vitest/jsdom/Testing Library; `npm test` → 5 passed across two files. Four component journeys cover empty/loading/success plus history record, GitHub URL rejection in the local flow, API error/retry, report download; a client unit test verifies the bearer authorization header.
- `npm run lint`, `npm run build`, `npm audit --audit-level=high` passed; audit found 0 vulnerabilities. CI actionlint passed after adding UI journey tests.
- Dependency impact gap: no dependency graph or dedicated target-PR package impact signal exists. `pip-audit` and `npm audit` apply to Regression Radar's own dependencies, not analyzed repo changes. Logged as B-DEP-01; no real PR data or fabricated vulnerability claims.
- B-DEP-01 is explicitly blocked: blueprint has no supported ecosystem list, direct/transitive impact rule, or scoring evidence criteria. Product/engineering must define these before implementing and validating a dependency-impact signal.
- M0/pilot gates unchanged. No hosted Actions run, commit, push, or deployment.
- Final local regression rerun: backend 115 passed, 2 skipped, 81% branch-aware coverage in 128.77s. Skips: Windows directory-symlink creation and sandbox-blocked live loopback API test. `python -m ruff check src tests` and `git diff --check` passed; socket-enabled live API verification remains evidenced by the Phase 1 full run. UI test/lint/build results above remain green.

## 2026-12-06 — Phase 3 security and quality

- Reconciled tracker, plan, blueprint, bugs, log and decisions with current code. Preserved loopback-only API, disabled pilot and B-DEP-01's blocked status.
- Bounded API Git output for diff text, changed-path listing and commit history to 10 MB per subprocess. Git overflow maps to 413. Added tests for changed-path output cap, oversized history cap and API error mapping.
- Added four optional-AI unit tests covering deterministic fallback, metadata-only provider prompt (source excerpt excluded), response handling and provider failure. Score, category and existing recommendations remain unchanged.
- Improved UI field/error/loading/score accessibility, keyboard focus styling, and mobile shell/history layout. Added responsive shell test. UI test suite: **6 passed**; `npm run lint` and `npm run build` passed. Production entry 266.18 kB (85.20 kB gzip); lazy Overview 367.22 kB (106.22 kB gzip).
- Final full backend command: `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → **122 passed, 2 skipped, 82% branch-aware coverage** in 133.77s (Python 3.14.6). Skips: Windows directory symlink and sandbox-blocked live loopback. Socket-enabled auth/root evidence remains in Phase 1; latest live test was not executed.
- `python -m ruff check src tests` and `git diff --check` passed. `npm audit --audit-level=high` could not reach npm registry (`ENOTFOUND`); `python -m pip_audit` unavailable because module is not installed. Current dependency advisories therefore remain unverified; prior Phase 2 audit results are historical only.
- No representative repo performance benchmark, manual screen-reader audit, hosted Actions run, real PR processing, commit, push or deployment. M0/pilot remain blocked and unchanged.

## 2026-12-06 — Phase 4 deployment readiness

- Audited Dockerfile, Compose, environment template, production UI build, CI and docs. Found API image ran as root, mounted the app checkout rather than selected clones, lacked readiness/health checks; no production frontend container or same-origin API proxy existed; `LOG_LEVEL` and documented `WEIGHTS_CONFIG` were ineffective.
- Reworked API Dockerfile to non-root UID 10001 and readiness health check; added root/UI `.dockerignore` files, Node 24 frontend build, unprivileged Nginx server, API/SPA proxy, and loopback-only Compose API/UI services. Selected host clones mount read-only at `/repos`; log rotation and readiness dependencies are configured.
- Added `/ready` to require a non-empty API token and existing configured roots. Added API readiness tests. Switched UI status and frontend health checks from liveness to readiness. Updated Compose env propagation and made token example empty/fail-closed.
- Made scoring config honor `WEIGHTS_CONFIG`; new test validates override. Added `docs/DEPLOYMENT.md`, linked it from README, and gated README's PR-workflow description with explicit approval state.
- Added CI container-runtime job to parse Compose, build both images, run services, test UI/health/config proxy and confirm analysis returns 401 without bearer auth. It uses a synthetic placeholder token and does not analyze a PR, publish an image, or deploy.
- Backend final command → **124 passed, 2 skipped, 82% branch-aware coverage** in 135.64s. Focused API/scoring tests → 26 passed, 2 skipped. UI → 7 passed; production build and lint passed. Ruff and `git diff --check` passed.
- Synthetic workload: 42 commits / one changed file, one `_run_analysis` → 2.26s, 1.24 MiB Python `tracemalloc` peak, score 15.0. Small single-run fixture only; not p50/p95 and excludes child process RSS.
- Local Docker/Compose/YAML parser/actionlint unavailable, so latest Compose/workflow YAML parsing, API/UI image builds and actual runtime were **BLOCKED**. CI job is not run/hosted. Image tags are mutable and B-IMG-01 remains a release blocker. Current dependency audit remains blocked under B-AUDIT-01. No real PR, commit, push or deployment; API and UI remain loopback-only and pilot disabled.

## 2026-12-06 — Phase 4B release blocker audit

- Re-read tracker, plan, blueprint, bugs, log, decisions and the user-supplied master completion instructions. Preserved the existing Phase 4 implementation and working tree; no application files were changed in this phase.
- Availability check: `Get-Command docker,docker-compose,podman,actionlint,hadolint,cosign,syft,trivy` → all unavailable. Python 3.14.6, npm 11.11.0, uv 0.13.10 are available. Consequently no Compose/workflow parser, image build, runtime health/auth/proxy smoke, container scan or hosted job for this local state was executed.
- Read-only GitHub Actions API check: destination `VishnuKullkarni-dev/Regression-Radar-ai` returned 0 workflow runs; source `VishnuCoderr/Regression-Radar-ai` returned historical successful PR-analysis runs. Those source runs do not validate the destination or the current unpushed CI/container changes.
- Dependency audit recheck: `npm audit --audit-level=high` failed with `getaddrinfo ENOTFOUND registry.npmjs.org`. `uvx --from pip-audit pip-audit` failed to persist uv interpreter metadata/cache under the restricted environment (Access denied). No current backend/frontend advisory result is asserted.
- Reviewed official Docker Hub pages for current Python, Node and unprivileged Nginx tags. The displayed digest/platform details varied across page snapshots, and no local registry manifest/build tooling is available; did not pin a possibly incorrect digest. B-IMG-01 stays blocked pending authoritative manifest resolution, platform selection and image build validation.
- Observability review: `/health` liveness and `/ready` checks API token plus roots; Compose config sets non-root images, loopback ports, stdout/stderr and 10 MB × 3 local JSON log rotation. There is no metrics/dashboard/alert infrastructure. Existing debug Git log statements can contain local command/path values; no added telemetry is justified for this local-only service.
- Fresh regression: `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → **124 passed, 2 skipped, 82% branch coverage**, 208.04 s on Python 3.14.6. `python -m ruff check src tests` passed. In UI, `npm test` → **7 passed**, `npm run lint` passed, `npm run build` passed (266.18 kB entry / 85.20 kB gzip; 367.22 kB Overview / 106.22 kB gzip).
- Pilot remains disabled, API/UI remain loopback-only, synthetic data only. No deployment, commit, push, or repository setting changed.

## 2026-12-06 — Finalization and Git tracking repair

- Read all project planning/decision records, deployment docs and repository instructions; inventoried repository files and audited every T-001–T-013 row for safe remaining work. No unblocked product implementation task remained; approvals/evaluation data gate downstream tasks.
- Checked `branch.main.remote=origin`, `branch.main.merge=refs/heads/main`, both remote URLs and local refs. GitHub read-only API confirmed destination `main` exists at `bba70893aef3bf8b3f00e9451d08be2d7f94e64d`, matching local HEAD. `refs/remotes/origin/main` did not exist, which caused `[origin/main: gone]`. The same GitHub API showed source main at that SHA. Shell `git ls-remote origin/upstream` failed with DNS/thread-start errors, so no fetch was performed.
- Restored only the local `refs/remotes/origin/main` pointer to the API-verified SHA using `git update-ref`; `git branch -vv` now shows `main [origin/main]` with no ahead/behind marker. No files were discarded; all existing uncommitted changes remain.
- Added valid-token auth smoke to `.github/workflows/ci.yml`: a dummy token against an intentionally nonexistent repo path must return 400 after passing auth, avoiding analysis. Expanded CI's declared dependency install/audit to include the optional AI extra. Added `docs/RELEASE-VALIDATION.md` and linked it from README and deployment guide. A final review detected the referenced runbook absent from the workspace; restored it and confirmed the file exists before closing.
- `git diff --check` passed after documentation changes (line-ending conversion warnings only). Fresh final run after workflow/docs edits: backend 124 passed/2 skipped/82% branch coverage in 161.77 s; Ruff and `python -m pip check` passed; UI 7 passed, lint and build passed. Docker/Compose, current YAML validation, hosted CI and current audits remain blocked as listed in tracker/bugs.
- No fetch, commit, push, reset, deployment, pilot activation or real PR analysis was performed.

## 2026-12-06 — Final release verification

- Read the project records and release runbook; audited changed and untracked files, remotes, branch tracking, CI configuration and local tool availability. Preserved all existing changes.
- Fresh full backend suite: 124 passed, 2 skipped, 82% branch-aware coverage in 56.79 s (Python 3.14.6). Ruff 0.17.4 passed; `python -m pip check` reported no broken requirements. UI: 7 tests passed, lint/build passed; entry bundle 266.18 kB (85.20 kB gzip), Overview 367.22 kB (106.22 kB gzip). `git diff --check` passed.
- Docker, Compose, actionlint, pip-audit, Bandit, Semgrep and Trivy are unavailable. Latest npm audit had already failed on registry DNS; it was not retried without a network change. Current dependency advisories remain unverified. No hosted CI run validates the local unpushed changes.
- Checked changed files for common GitHub/OpenAI/Google token prefixes and private-key header markers: none found. `.env` is absent. This is a limited pattern scan, not a comprehensive secret scan.
- GitHub API previously confirmed destination main SHA equals local HEAD. Repaired missing local `refs/remotes/origin/main`; local branch tracks `origin/main` with no ahead/behind count. Shell fetch was unavailable; no fetch or push was run.
- M0 and release remain blocked by Docker-enabled CI/container validation, online dependency audits, reviewed image digest/platform selections, and outstanding human approvals (sponsor/KPI owner, staffing/schedule, allowlisted repositories, privacy/evaluation). Pilot remains disabled; API remains loopback-only.
- Organized the actual changes into 22 non-empty, focused Conventional Commits by subsystem and documentation purpose. Each staged group passed `git diff --cached --check`; generated build outputs, `.env`, and credentials were excluded. Final history verification confirmed 22 commits ahead of the verified `origin/main` baseline, with clean index/worktree. This log closeout is committed as the 23rd commit. No push/deploy/activation/real PR processing.

## 2026-12-07 — Remote release verification

- Read `tracker.md` and `docs/RELEASE-VALIDATION.md`; inspected current local history, branch configuration, remotes, CI workflow, and project-recorded verification evidence.
- Read-only `git ls-remote origin refs/heads/main` returned `bba70893aef3bf8b3f00e9451d08be2d7f94e64d`. Local `origin/main` and `git merge-base origin/main main` match; `git rev-list --count origin/main..main` returned 23. `git diff --check origin/main..main` passed. A read-only query of `upstream/main` returned the same SHA. Thus current local history is a strict fast-forward; no unrelated remote-only commits were present at check time.
- Verified the 23 commit subjects and SHAs; destination URL is `https://github.com/VishnuKullkarni-dev/Regression-Radar-ai.git`, source URL is `https://github.com/VishnuCoderr/Regression-Radar-ai.git`, and the worktree was clean before this documentation update. No push or fetch was performed. Read access does not prove destination write permission.
- Destination Actions API returned HTTP 403 rate limit; `gh`, Docker, Compose, and actionlint are unavailable. CI status for these commits, latest container validation, and current online dependency audits remain unverified. Existing CI workflow has push-to-main and pull-request triggers; it is not possible to monitor a run until publication and API access are available.
- Exact pending command: `git push origin main`. Not executed; explicit user authorization is required. API/UI remain loopback-only; pilot is disabled; M0 approvals remain outstanding.
