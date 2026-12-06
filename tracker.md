# Regression Radar — Tracker

## Progress

| Milestone | Progress | State |
|---|---:|---|
| M0 Foundation & baseline | 30% | 🟥 blocked — provisional 12 weeks/0.5 FTE accepted; sponsor/KPI owner, repo allowlist, and privacy approval remain missing |
| M1 Secure walking skeleton | 55% | 🟦 doing — API path/ref/auth, bounded diff capture, validated workflows and local CI implemented; hosted CI enforcement and approved test repository remain |
| M2 Evaluation-ready MVP | 50% | 🟦 doing — engine and demo evaluation exist; independent labelled-set targets unverified |
| M3 Internal pilot & hardening | 0% | ⬜ todo |
| M4 Launch decision | 0% | ⬜ todo |

Overall delivery progress: **27%** (unweighted mean of milestone progress; planning estimate, not code completion). Existing feature phases are implemented per `PLAN.md`; current-workspace validation is recorded below. [F]

## Readiness review — 2026-12-06

## Phase 4B release blocker audit — 2026-12-06

| Blocker | Status | Current evidence |
|---|---|---|
| B-CMP-01 Container and CI verification | BLOCKED | `Get-Command docker,docker-compose,podman,actionlint` found none. Latest Compose/workflow config, image builds, service health/readiness, auth and proxy smoke checks were not run. Read-only GitHub Actions lookup: destination has 0 runs; source has historical PR workflow successes, but none validate the current local Phase 4 Compose/CI changes. |
| B-IMG-01 Immutable base images | BLOCKED | `Dockerfile` and `ui/Dockerfile` still use mutable tags (`python:3.11-slim`, `node:24-alpine`, `nginxinc/nginx-unprivileged:stable-alpine`). Official Docker Hub tag pages were consulted, but retrieved metadata had inconsistent digest snapshots/platform details. No digest was pinned without a verified manifest/platform selection and build validation. |
| B-AUDIT-01 Dependency security | BLOCKED | `npm audit --audit-level=high` failed resolving `registry.npmjs.org` (`ENOTFOUND`). `uvx --from pip-audit pip-audit` failed because uv could not persist its managed interpreter/cache in the restricted environment. Current advisories remain unverified. |
| B-OBS-01 Observability | PARTIAL / BLOCKED for shared service | `/health` liveness, `/ready` configuration/root readiness, stdout/stderr logging, non-root containers, loopback binding and bounded Docker log rotation are present by code inspection. No external metrics, dashboards, alerting, or centralized log service is configured or available. No structured logging change was justified for this local-only release. |

**Phase 4B regression evidence:** Python 3.14.6, `python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → **124 passed, 2 skipped, 82% branch-aware coverage** (208.04 s); skips are the documented Windows symlink and sandbox socket constraints. `python -m ruff check src tests` passed. UI `npm test` → 7 passed; `npm run lint` passed; `npm run build` passed (entry 266.18 kB, gzip 85.20 kB; lazy Overview 367.22 kB, gzip 106.22 kB). Current npm/Python dependency audits did not complete. No Docker runtime, deployment, commit or push occurred. API remains loopback-only; pilot remains disabled.

- **Repository readiness: FAIL for internal pilot.** Core engine, API, UI, and workflow exist. `origin` maps to destination and `upstream` to source. GitHub confirmed destination main equals local HEAD; the missing local tracking ref was restored, so `main` now tracks `origin/main`. No pilot repository is approved.
- **Architecture readiness: FAIL for shared use.** API controls were added, but local-only constraints remain and shared deployment is explicitly disallowed. Workflow now separates read-only analysis from comment-only authority; end-to-end operation awaits an approved test repository. R-001/R-002 remain open pending validation and approval.
- **Backend tests:** latest full local run → 124 passed, 2 skipped, 82% branch-aware coverage, Python 3.14.6. `api.py` 81%, `git_history.py` 85%, `cli.py` 25%, `report.py` 97%. Skips are Windows directory symlink creation and sandbox-blocked live loopback; live Uvicorn authentication/root-scope behavior was verified in the earlier socket-enabled run. No Python 3.11 matrix or hosted CI run yet.
- **Frontend/security:** seven UI tests, lint, and production build pass. Latest dependency audits are blocked: npm registry DNS failed and pip-audit could not run in this environment. Prior Phase 2 audits are historical; current advisories are unverified. Latest bundles: 266.18 kB entry / 85.20 kB gzip and 367.22 kB lazy Overview / 106.22 kB gzip.
- **Validation tools:** Ruff and UI build/tests/lint pass. actionlint and Compose/YAML validation passed for the previous configuration, before Phase 4 changes. Current Compose/workflow syntax and actual container build/start are unverified because Docker, Compose, YAML parser, and actionlint are unavailable here. Pilot workflow remains disabled; CI runtime job has not run.
- **M0 exit: FAIL / NOT READY.** Audience/internal-tool model confirmed. Plan is provisionally 12 weeks/0.5 FTE; sponsor and KPI owner remain TBD. No repository allowlist or privacy approval exists; only synthetic evaluation is authorized. No external security assessment.

| M0 exit criterion (`PLAN.md`) | Result | Evidence |
|---|---|---|
| Sponsor and KPI owner confirmed | ❌ FAIL | Sponsor/KPI owner TBD; audience/internal-tool model is recorded |
| Schedule and staffing approved | ⚠️ PARTIAL | Provisional 12 weeks/0.5 FTE recorded; exact deadline and staffing approval absent |
| Pilot repositories approved | ❌ FAIL | User confirmed no repositories approved; pilot workflow remains disabled by default |
| Privacy and evaluation protocol approved | ❌ FAIL | Synthetic fixtures only until privacy approval; no real PR labels or usage measurements approved |
| API security addressed and integration-tested | ⚠️ PARTIAL | Live socket test verifies 401/403/200; body/diff output caps and Git ref/subprocess safety tests pass. Directory symlink escape test remains platform-skipped on Windows. |
| GitHub Actions and Compose validated | ⚠️ PARTIAL | Prior versions passed actionlint and Compose validation. Latest Phase 4 Compose/CI edits have not been parsed or built locally; Docker/Compose/YAML parser are unavailable. No hosted run. |
| Required tests and acceptance criteria pass | ⚠️ PARTIAL | 124 passed, 2 environment skips; 82% branch coverage; Ruff, seven UI tests, UI lint/build pass. Current dependency audits and hosted CI are unverified/blocked. |

Workspace baseline commit: `bba7089` (`main`). This remediation is uncommitted; no history rewrite, commit, or push was performed.

## Tasks

| ID | M | Task | Type | Pri P0-P3 | Est(h) | Status | Deps | Acceptance (verifiable) | Traces→ |
|---|---|---|---|---:|---:|---|---|---|---|
| T-001 | M0 | Confirm sponsor, exact deadline, capacity, pilot repos, and KPI owner; audience/internal model already captured | Product | P0 | 2 | 🟥 blocked (partial) | — | Written answers replace A-003/A-006; pilot owner and repo allowlist named | G1, G2, M0, R-007 |
| T-002 | M0 | Record current-workspace verification baseline and security findings | Eng | P0 | 4 | ✅ done | — | Commit `bba7089`; 95/95 tests in 72.12 s; 75% coverage; UI build/lint; npm audit; R-001/R-002/R-008 recorded | KR1.3, KR3.1, M0, R-003 |
| T-003 | M0 | Approve PR label and privacy-safe reviewer-use measurement protocol | Product/Sec | P0 | 4 | 🟥 blocked — synthetic fixtures only | T-001 | Privacy-approved protocol defines ≥50 replay labels and 30 pilot observations without source/comment capture | KR1.1, KR1.2, M0, R-005 |
| T-004 | M1 | Restrict API repository access and resolve untrusted refs before Git CLI calls | Security/Eng | P0 | 8 | ✅ done | T-001 | Canonical root checks and OID resolution; traversal/outside and option-like refs fail closed; focused tests passed; symlink test skipped by OS limitation | KR2.1, M1, R-001, R-008 |
| T-005 | M1 | Add authentication and bounded request controls for local API | Security/Eng | P0 | 8 | ✅ verified | T-004 | Live Uvicorn test verifies missing/wrong token 401, outside-root 403, authorized analysis 200. ASGI tests cover chunked-body rejection; API diff, changed-path and history outputs are capped at 10 MB per subprocess and map overflow to 413. Ref/OID validation and per-Git 20s timeout tests pass. | KR2.1, M1, R-001 |
| T-006 | M1 | Audit workflow event/token/fork behavior and pin actions to reviewed SHAs | Security/Eng | P0 | 6 | ⚠️ earlier static validation; current syntax/runtime unverified; pilot gated | — | Prior actionlint v1.7.12/YAML checks passed; current workflow syntax is unverified; manual permissions/event review passes. Default-disabled gate, read-only analysis job, same-repo comment-only job, fork skip, SHA pinning, no persisted checkout credentials. GitHub Actions run not performed while pilot is disabled. | KR2.2, M1, R-002 |
| T-007 | M1 | Add CI gates for Python, UI, dependency/security checks | Eng | P1 | 6 | ⚠️ workflow implemented; hosted run / required status setting blocked | — | `.github/workflows/ci.yml` runs Ruff, tests with 80% branch coverage, pip-audit, npm audit, UI tests/lint/build, Compose validation, image builds and container health/auth smoke checks. Latest workflow has not been parsed or run. Current audits are blocked under B-AUDIT-01. Repo owner must require passing checks in branch rules. | G2, M1 |
| T-008 | M2 | Build a time-split replay harness and labelled PR dataset | Eng/Data | P0 | 8 | ⬜ todo | T-003 | ≥50 labelled PRs, no future-data leakage, repeatable report, cohort limitations documented | KR1.1, M2, R-003 |
| T-009 | M2 | Test deterministic scoring and source/secret egress constraints | Eng/Sec | P0 | 6 | ⬜ todo | T-008 | Identical inputs produce identical score; provider payload allowlist excludes source and secrets | KR2.1, M2, R-006 |
| T-010 | M2 | Measure latency and low-data behavior on representative repo sizes | Eng | P1 | 4 | ⬜ todo | T-008 | p50/p95 and low-data rates recorded; ≤60s p95 gate evaluated | KR1.3, M2, R-004 |
| T-011 | M3 | Run opt-in pilot across 30 eligible PRs and capture approved metrics | Product/Eng | P0 | 8 | ⬜ todo | T-006, T-008, T-009 | Success, adoption, recall/FPR, latency, failures, opt-outs summarized | KR1.1, KR1.2, KR3.1, M3 |
| T-012 | M3 | Complete accessibility, incident, and rollback review | Eng/Sec | P1 | 8 | ⬜ todo | T-011 | Keyboard and screen reader checklist; disable workflow demo; no critical/high open findings | G2, G3, M3, R-001 |
| T-013 | M4 | Make go / iterate / stop decision and publish support ownership | Product | P0 | 4 | ⬜ todo | T-011, T-012 | Decision uses explicit gates in `goals.md`; residual risks have owner/date | G1, G2, G3, M4 |

**Legacy delivery evidence:** `PLAN.md` marks Phases 0–6 done; source modules, tests, workflow, UI, Docker files, and evaluation docs exist. This is repository evidence, not a fresh verification run. [F]

## Blockers

- B-001: Named sponsor, exact deadline, and actual team capacity unanswered; A-003 remains provisional. Owner: maintainer. Due: before M0 exit.
- B-002: No internal repo allowlist or privacy approval; identity, data residency, and applicable policy remain unknown. User has explicitly gated the pilot. Owner: security reviewer. Due: before any pilot activation.
- B-003: No labelled real-PR evaluation set or baseline metrics identified. Owner: product + engineering. Due: before M2 exit.
- B-004: Remote URLs are configured correctly, but the local `refs/remotes/origin/main` tracking ref was missing even though GitHub confirmed destination `main` exists at local HEAD. Restored the local ref; shell fetch still needs network access. No fetch/push was performed. Owner: maintainer.


- B-005: Previous Compose/workflow revisions passed syntax validation, but latest Phase 4 edits remain unparsed/unbuilt because Docker, Compose, YAML parser, and actionlint are unavailable locally. Hosted CI container build/runtime job is added but has not run. Owner: maintainer. Due: next hosted CI run; keep pilot workflow disabled.
## Decision log

- 2026-12-06: Treat this as an internal engineering-team tool; user selected internal company tool and GitHub PR teams. [F]
- 2026-12-06: Use report-only GitHub Actions for pilot; see D-008 in `blueprint.md`.
- 2026-12-06: User accepted provisional 12 weeks/0.5 FTE; sponsor and KPI owner remain TBD.
- 2026-12-06: User approved local-only environment API token, no shared deployment, no approved pilot repos, and synthetic fixtures only pending privacy approval; see D-009.
- 2026-12-06: Implemented T-004/T-005 API safeguards and T-006 workflow separation; see D-010. Follow-up live API verification, diff output cap, workflow lint, and Compose config validation are recorded in the latest audit entry.

## Risk log

| ID | State | Next action |
|---|---|---|
| R-001 | Open / P0 | Keep API loopback-only; finish validation and do not permit shared exposure |
| R-002 | Open / P0 | Review workflow implementation and require approved repository before enabling |
| R-003 | Open / P1 | Use synthetic fixtures only until privacy approval; real labelled set is gated |
| R-004 | Open / P1 | Measure low-data rate and communicate limitations |
| R-005 | Open / P1 | Obtain privacy approval before real PR labels or reviewer-use measurements |
| R-006 | Open / P2 | Keep Gemini off by default; enforce payload and spend gates |
| R-007 | Open / P1 | Confirm capacity and rebaseline P90 plan |
| R-008 | Mitigated in code | Focused option-like/control-character ref tests and full backend suite passed |

## Changelog

- 2026-12-06: Created goals, blueprint, plan, and tracker from repo evidence; recorded assumptions because deadline, capacity, KPI baseline, and policy details remain unknown.
- 2026-12-06: T-004/T-005/T-006 implementation includes canonical root checks, OID refs, bearer auth, streaming body limits, per-Git timeout, loopback Compose binding, default-disabled pilot variable, and separated/pinned Actions jobs. Full suite: 109 passed, 2 skipped, 76% branch-aware coverage. Ruff and UI build/lint passed; bundle warning remains. Scripted ASGI auth/body/rate tests passed; loopback Uvicorn, actionlint, Docker, and YAML validators remain unavailable/unverified.
- 2026-12-06: Autonomous loop added terminal report coverage and lazy-loaded UI routes. Full suite: 111 passed, 2 skipped, 78% branch-aware coverage; Ruff, UI lint/build, and `git diff --check` passed. Entry chunk reduced from 713.52 kB to 265.89 kB; Overview is a separate 367.22 kB lazy chunk. M0 remains blocked; live socket auth and workflow syntax validation remain unverified.

## Next actions

1. **T-007 (P1, external):** allow CI to run on a hosted PR and have the repository owner require backend/frontend status checks in branch rules; no repository settings were changed.
2. **T-004/T-005 (P1, platform):** run the symlink-escape test on a symlink-capable OS before any shared exposure.
3. **Compose (P1, tool):** run `docker compose build` and a controlled local startup in a Docker-enabled environment; do not expose beyond loopback.
4. **T-001 (P0, human):** name sponsor/KPI owner and confirm schedule/staffing; remain blocked until written answers.
5. **T-003 (P0, human):** obtain privacy/evaluation and pilot repository approval; keep synthetic fixtures and the pilot gate disabled until then.

## Phase 1 engineering completion — 2026-12-06

- **Live API auth and root isolation:** final full suite ran outside the socket-restricted sandbox; live Uvicorn integration passed: unauthenticated/wrong token → 401, outside-root repository → 403, authorized repo → 200. Initial live failure was traced to a flawed test fixture whose outside path was under the approved root; fixture corrected. API stays loopback-only.
- **API request/Git output limits:** request middleware rejects declared and streamed bodies over 65,536 bytes. API diff capture now terminates the Git process as soon as output exceeds 10,000,000 bytes; endpoint returns 413. Added overflow mapping test. `git diff` disables external diff and textconv, refs resolve to OIDs, and Git calls retain 20s per-process timeout. Focused relevant tests: 11 passed.
- **Workflow and Compose:** actionlint v1.7.12 passed; YAML parse passed. Docker Compose v5.8.1 `config` passed both no-interpolation syntax and variable interpolation with temporary non-secret values. Docker engine/build/start was unavailable; no containers or Actions run started. Static workflow review confirms gate disabled by default, least-privilege job permissions, same-repo comment condition, SHA-pinned actions, and checkout credentials disabled.
- **Final backend suite:** `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` in socket-enabled process → **116 passed, 1 skipped, 81% branch-aware coverage**, 541.31s, Python 3.14.6. Only skip is directory symlink creation unavailable even under elevated Windows execution. The live API test ran and passed. Elevated execution once exposed ancestor Git discovery for a temp directory; the test now sets `GIT_CEILING_DIRECTORIES` and passes in that environment.
- **Quality checks:** `python -m ruff check src tests`, `npm run build`, `npm run lint`, and `git diff --check` passed. UI entry remains 265.89 kB; lazy Overview chunk 367.22 kB.
- **CI lane:** added `.github/workflows/ci.yml` with least-privilege read-only permissions, SHA-pinned actions, isolated Python venv, ≥80% coverage, Ruff, pip-audit, npm audit, UI lint/build. actionlint passes both workflows; all action pins match official tags. `npm audit --audit-level=high` found 0 vulnerabilities; temporary-target `pip-audit` reported no known vulnerabilities. Actual hosted run and required branch status settings remain unverified.
- **Human/runtime gates:** M0 remains BLOCKED. No approved pilot repositories or privacy/sponsor approvals; workflow variable remains disabled. GitHub Actions runtime and actual Docker container build/start remain **BLOCKED by authorization/tool availability**, not reported as passed.

## Phase 2 product journey audit — 2026-12-06

**Final local regression rerun:** `$env:PYTHONPATH='src'; python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → **115 passed, 2 skipped, 81% branch-aware coverage** (128.77s, Python 3.14.6). This sandbox skipped the directory-symlink case and live loopback API integration; the latter was separately verified in the socket-enabled Phase 1 run above (116 passed, 1 skipped). `python -m ruff check src tests` and `git diff --check` passed. UI `npm test` (5 passed), lint, build and audit results are recorded below and in `LOG.md`.

| Blueprint/user requirement | Status | Evidence / gap |
|---|---|---|
| GitHub PR input | ⚠️ Implemented, activation blocked | Workflow listens to PR events, checks out base tool + merge commit as data, then reports/comments. actionlint passes. Execution is gated and no repo is approved. UI manual input intentionally accepts local clones only. |
| Diff extraction and parsing | ✅ Verified | Git refs resolve to OIDs; bounded diff capture and parser are covered by backend tests. |
| Code and change-impact analysis | ✅ Verified | Hotspot, co-change, test-gap and ownership signals provide evidence and low-data states. |
| Dependency impact analysis | ⛔ BLOCKED — requirements undefined | No dedicated package graph/transitive impact analysis. Blueprint defines four history-derived signals, but no supported package ecosystems, direct/transitive impact rules, or scoring evidence for dependency changes. CI audits Regression Radar's own dependencies, not packages changed in an analyzed PR. Needs product/engineering decision before implementation can be verified against acceptance criteria. |
| Risk scoring, severity and explanation | ✅ Verified | Deterministic score/category, signal evidence, reasons and recommendations are rendered in UI and reports. |
| API/frontend integration | ✅ Verified | UI sends local API bearer token; live API test verified auth/root behavior. Markdown report requests now forward the token. |
| Reports and history | ✅ Verified | UI downloads Markdown from authenticated API; history remains in-memory/session-only per blueprint. |
| Loading, empty, success, error/recovery | ✅ UI-tested | Four component journeys plus one API-client auth unit test verify empty/loading/success/history, URL rejection, API error/retry, report token forwarding. |
| Hosted workflow, real PR data, persistence | ⛔ Approval-gated | No approved repositories/privacy protocol; no GitHub Actions run. Keep synthetic fixtures and pilot disabled. |

## Phase 3 quality and security audit — 2026-12-06

| Audit area | Result | Verified evidence / limitation |
|---|---|---|
| API authentication, authorization, repository isolation | ✅ Verified previously; current socket run blocked | Phase 1 socket-enabled integration verified missing/wrong token 401, outside root 403, valid in-root 200. API remains loopback-only. Latest sandbox run skipped the live loopback test. |
| Git input and memory bounds | ✅ Hardened and tested | API now bounds diff output, changed-path output, and commit-log output to 10 MB per Git subprocess. Overflow maps to HTTP 413. Added changed-path and history cap tests plus API overflow mapping test. Existing OID/ref/timeout/external-diff protections preserved. |
| AI egress and deterministic fallback | ✅ Verified | Four unit cases cover no-key fallback, successful metadata-only prompt, empty response, provider error; source excerpt fixture is absent from prompt and score/category/actions are preserved. |
| UI accessibility and responsiveness | ✅ Improved and component-tested | Path errors are associated with field and announced; loading/error states expose status/alert roles; score gauge has an accessible label; AI toggle has a visible keyboard focus style; mobile navigation/history layout adapt to narrow screens. UI suite now has 6 tests. Manual screen-reader/browser audit remains open. |
| Performance and dependencies | ⚠️ Partially verified | Build passes. Entry JS 266.18 kB (85.20 kB gzip); Overview lazy chunk 367.22 kB (106.22 kB gzip). No representative repository latency/memory benchmark was run. Current `npm audit` could not reach registry (`ENOTFOUND registry.npmjs.org`); `pip-audit` is not installed. Prior Phase 2 audits passed, but this session's vulnerability state is unverified. |
| Regression quality | ✅ Verified locally | Final backend run: **122 passed, 2 skipped, 82% branch-aware coverage** in 133.77s (Python 3.14.6). Skips: Windows directory symlink and sandbox-blocked live loopback. UI: 7 passed. Ruff, UI lint/build, and `git diff --check` pass. |
| Dependency impact feature | ⛔ B-DEP-01 remains blocked | Supported ecosystems, direct/transitive impact semantics and scoring acceptance criteria are still undefined; this work did not change that status. |

API/pilot controls unchanged: loopback-only, pilot disabled, synthetic fixtures only, no real PR processing, hosted Actions run, commit, push, or deployment.

### Phase 3 next priorities

1. Run npm and Python dependency audits in a network-enabled environment with `pip-audit` installed; address any verified advisories.
2. Run manual screen-reader/keyboard and narrow viewport checks; add an automated accessibility scan when its tooling is available.
3. Run the live API suite in a socket-enabled environment after the Git history output cap change; preserve loopback binding.
4. Measure p50/p95 latency and peak memory on approved synthetic repository sizes; keep real repositories gated.
5. Keep M0 and B-DEP-01 blocked pending their recorded human decisions and acceptance criteria.

## Phase 4 deployment readiness — 2026-12-06

| Area | Status | Evidence / blocker |
|---|---|---|
| API image | ⚠️ Implemented; build blocked | Reworked Dockerfile to install the app, run as UID 10001, use `/ready` healthcheck, and avoid copying `.env`. Docker executable is absent; image build not run. |
| UI image/runtime | ⚠️ Implemented; build blocked | Added Node 24 production build and unprivileged Nginx static server with same-origin API/readiness proxy and SPA fallback. Local UI production bundle builds, but image itself was not built. |
| Compose and repo isolation | ⚠️ Implemented; config blocked | Two services; both host ports bind loopback; selected host clone root mounts read-only at `/repos`; health checks, API dependency and bounded log rotation. Latest config cannot be validated locally without Docker/Compose/YAML parser. |
| Environment/secrets | ✅ Configured; runtime pending | `.env.example` has blank required token (Compose fails closed), host clone root, optional AI key, lowercase log level and optional custom weights path. `.dockerignore` excludes `.env` and build/test data. Custom `WEIGHTS_CONFIG` now works and has a regression test. `.env` does not exist in workspace. |
| Health/logging | ✅ Implemented; container behavior unverified | `/health` is liveness; `/ready` requires configured token and existing roots. Uvicorn level is configurable; Docker stdout/stderr logs rotate. No external metrics or alerting. Readiness tests pass. |
| CI/CD quality gate | ⚠️ Implemented; hosted run blocked | CI adds Compose config, image builds, service health, SPA/API proxy and unauthenticated 401 smoke checks with a dummy token. Workflow is not locally parsed and no hosted run was started. No deploy/publish step exists. |
| Documentation | ✅ Updated | README links to `docs/DEPLOYMENT.md`, including setup, read-only repo path mapping, secrets, health/log commands and local-only limits. |
| Tests/builds | ✅ Local code/build checks passed | Final backend: **124 passed, 2 skipped, 82% branch-aware coverage** in 135.64s. API+scoring focused suite: 26 passed, 2 skipped. UI: 7 passed; build/lint passed. Ruff and `git diff --check` passed. Synthetic 42-commit analysis: 2.26s, 1.24 MiB Python-traced peak; small single-run smoke benchmark, not an NFR result. |

**Release readiness: FAIL / BLOCKED.** The local-only package is implemented, but Docker image builds, latest Compose/workflow parsing, container runtime smoke, current dependency audit, immutable image pinning, hosted CI, and approval gates are unverified. Keep API/UI loopback-only, pilot disabled, and do not deploy.


## Finalization task audit — 2026-12-06

| Tracker task | Current state | Safe-work reconciliation |
|---|---|---|
| T-001 | BLOCKED — human decisions | Sponsor/KPI owner, final schedule/staffing, and pilot allowlist remain unanswered. |
| T-002 | DONE | Baseline retained; latest regression is recorded above. |
| T-003 | BLOCKED — privacy approval | Synthetic fixtures only; no real PR labels or pilot measurements. |
| T-004 | DONE; symlink case platform-blocked | Root/ref protections and regression tests remain; symlink test requires a symlink-capable runner. |
| T-005 | VERIFIED | Auth, streamed body bounds, output caps and live auth/root integration evidence retained. |
| T-006 | PARTIAL — current static validation blocked | Least-privilege design and pinned actions remain; latest workflow revisions need actionlint/YAML validation. Pilot stays disabled. |
| T-007 | IMPLEMENTED; validation blocked | CI covers backend, UI, audits, Compose and container smoke. Added valid-token smoke using a nonexistent path; no analysis is performed. Current YAML/runtime/hosted run remain unverified. |
| T-008–T-010 | BLOCKED by T-003 / approved dataset | Evaluation set and representative latency measurements require approved data/protocol. |
| T-011–T-013 | BLOCKED by M0 approvals and preceding evaluation | Pilot, accessibility/incident review in pilot context, and launch decision remain gated. |

No additional safe application feature or test task remains from the current tracker queue. Exact Docker, dependency audit and digest review procedures are in [`docs/RELEASE-VALIDATION.md`](docs/RELEASE-VALIDATION.md). No design change was made; `blueprint.md` remains unchanged.

### Final local rerun — 2026-12-06

After the final CI/runbook edits: Python 3.14.6 backend full suite **124 passed, 2 skipped, 82% branch-aware coverage** in 161.77 s; `python -m ruff check src tests` passed; `python -m pip check` reported no broken requirements. UI `npm test` → **7 passed**, `npm run lint` passed, and `npm run build` passed (entry 266.18 kB / 85.20 kB gzip; Overview 367.22 kB / 106.22 kB gzip). These edits did not change backend/UI application code. `git diff --check` passed. Current audits and Docker checks remain blocked; no repeat was warranted.
## Final release verification — 2026-12-06

- Backend: `PYTHONPATH=src python -m pytest --cov=regression_radar --cov-branch --cov-report=term-missing -q` → **124 passed, 2 skipped, 82% branch coverage**, Python 3.14.6, 56.79 s. Skips: Windows symlink capability and sandbox-restricted loopback socket test; prior socket-enabled auth/root integration remains documented in Phase 1.
- Ruff: `python -m ruff check src tests` passed (Ruff 0.17.4). UI: `npm test` → **7 passed**; `npm run lint` passed; `npm run build` passed (entry 266.18 kB / 85.20 kB gzip; Overview chunk 367.22 kB / 106.22 kB gzip). `python -m pip check` passed.
- `git diff --check` passed. Changed-file credential-marker scan found no GitHub/OpenAI/Google token patterns or private-key headers; `.env` is absent. This pattern scan is not a complete secret scanner.
- Docker, Compose, actionlint, pip-audit, Bandit, Semgrep and Trivy are unavailable. Current npm audit was previously blocked by registry DNS; no current dependency audit result is claimed. No current Compose/workflow parser, image build/runtime or hosted CI run has occurred.
- GitHub API confirmed destination `main` equals `HEAD` (`bba70893aef3bf8b3f00e9451d08be2d7f94e64d`); the missing local tracking ref was restored. `git branch -vv` now shows `main [origin/main]`. Git shell fetch remains unavailable; no fetch/push occurred.
- Release remains **BLOCKED** by Docker-enabled validation, network-enabled current dependency audits, reviewed immutable image digests/platform selection, hosted CI validation after normal review, and M0 ownership/schedule/privacy/repository approvals. Pilot stays disabled and API stays loopback-only.

### Local commit completion

The completed changes were organized into 22 focused, non-empty Conventional Commits; each staged group passed `git diff --cached --check`. Final history verification showed a clean index/worktree and `main` ahead of verified `origin/main`. This tracker closeout is the 23rd commit. No push was made.

## Remote release verification — 2026-12-07

- Read-only `git ls-remote origin refs/heads/main` returned `bba70893aef3bf8b3f00e9451d08be2d7f94e64d`; the local `origin/main` tracking ref and `merge-base(origin/main, main)` are the same SHA. `git rev-list --count origin/main..main` reports 23, so local `main` is a strict fast-forward with no remote-only commits as of this check. The read-only source query also returned that SHA for `upstream/main`.
- Verified 23 non-empty commits in the local range; `git diff --check origin/main..main` passed. Destination URL and tracking config are correct. No push was performed. A fetch/push credential or destination write permission was not established by `ls-remote`.
- Destination Actions API query returned HTTP 403 rate limit; current hosted run status is unverified. Docker, Compose, GitHub CLI, and actionlint are unavailable locally; no container or hosted workflow check is claimed.
- The current CI workflow is committed on local `main` and triggers on push to `main` or pull request. After explicit push authorization, `git push origin main` will request publication and trigger the push workflow if repository policy permits it. API/UI remain loopback-only; pilot stays disabled; M0 approvals remain outstanding.
