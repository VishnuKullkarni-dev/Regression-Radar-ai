# DECISIONS.md — Technical decisions

---

## D-001: Python subprocess over pure GitPython for log extraction

**Date:** 2026-11-06  
**Decision:** Use `subprocess` to call `git log` / `git diff` with `--format` flags for primary
history extraction. Use GitPython only for path validation and repo detection.  
**Rationale:** `git log --format=...` output is stable, documented, and faster than GitPython's
object traversal for large repos. Subprocess also works in environments where the C extension
is unavailable.  
**Trade-off:** More manual parsing; mitigated by well-unit-tested parsers.

---

## D-002: Pydantic v2 for all data contracts

**Date:** 2026-11-06  
**Decision:** Every inter-module data structure uses a `pydantic.BaseModel`.  
**Rationale:** Provides automatic validation, clear schemas, and free JSON serialisation.
Catches integration bugs early.  
**Trade-off:** Minor overhead; acceptable for a CLI tool that isn't hot-path bound.

---

## D-003: Bug-fix commit heuristics — keyword-based, configurable

**Date:** 2026-11-06  
**Decision:** A commit is a "bug-fix candidate" if its message matches configurable regex
patterns (default: `fix`, `bug`, `defect`, `revert`, `hotfix`, `patch`, `regression`).
Case-insensitive. Matching is done on the first line (subject) only to avoid false positives
from body/footer text.  
**Rationale:** Conventional commit subject lines are the most reliable signal. Full-body
matching generates too many false positives (e.g. commit messages that mention "fix" in a
feature description).  
**Limitations:** Teams that don't use keywords in subject lines will produce low signal.
Document this prominently.

---

## D-004: Risk score is a prioritisation score, not a failure probability

**Date:** 2026-11-06  
**Decision:** All user-facing copy calls the output a "risk-prioritisation score". The
documentation explicitly states it is not a calibrated probability of production failure.  
**Rationale:** Miscalibrated probability claims are misleading and potentially harmful.

---

## D-005: Default scoring weights are hypotheses, not empirically validated

**Date:** 2026-11-06  
**Decision:** Default weights (hotspot 35 %, co-change 30 %, test-gap 25 %, ownership 10 %)
are engineering judgement starting points. Document this everywhere they appear.  
**Future:** Phase 6 evaluation will measure whether the weights correlate with actual
regression outcomes on the demo repository.

---

## D-006: Merge commits excluded from bug-fix signal by default

**Date:** 2026-11-06  
**Decision:** Merge commits (commits with more than one parent) are excluded from the
bug-fix frequency count by default. They are still used for co-change analysis (files
touched together in a merge are related).  
**Rationale:** Merge commit messages (e.g. "Merge pull request #123") frequently contain
keywords like "fix" but do not represent direct bug-fix activity on specific files.

---

## D-007: Shallow clone detection

**Date:** 2026-11-06  
**Decision:** Detect shallow clones by checking for `shallow` file in `.git/` or by counting
commits. Emit a `DataQuality.LOW` warning on all signals when fewer than 30 commits are
available.  
**Rationale:** Hotspot and co-change analysis require sufficient history to be meaningful.
Silently returning results on 3-commit histories is misleading.

---

## D-009: Local-only API authentication and synthetic evaluation gate

**Date:** 2026-12-06
**Decision:** The local FastAPI analysis endpoints require a bearer token from
`REGRESSION_RADAR_API_TOKEN` and restrict access to roots in
`REGRESSION_RADAR_ALLOWED_ROOTS`. Docker Compose binds the service to loopback. The API is
not approved for shared deployment. The UI keeps the entered token only in component memory.
No pilot repositories or real PR evaluation data are approved; use synthetic fixtures until
privacy review approval.
**Rationale:** The user selected local-only API-key authentication, no shared deployment, no
approved pilot repositories, and synthetic-only evaluation pending privacy approval.
**Limitations:** Declared and chunked request bodies are capped by streaming ASGI middleware;
API Git diff, changed-path, and commit-history output is capped during capture at 10 MB per
subprocess. Socket-level auth and root-isolation tests pass. Directory symlink testing remains
unavailable on this Windows host.

---

## D-010: Separate PR analysis from comment authority

**Date:** 2026-12-06
**Decision:** Disable both GitHub Actions jobs by default unless the repository variable
`REGRESSION_RADAR_PILOT_ENABLED` is exactly `true`. The analysis job checks out the trusted
base commit as the tool and the PR merge commit as data, with `contents: read` only and
checkout credentials disabled. A separate same-repository job receives only
`pull-requests: write` to publish the report. Fork PRs do not run the comment job. Pin Actions
to full commit SHAs. Bound analysis and comment jobs to 15 and 5 minutes, respectively.
**Rationale:** PR-controlled code and data must not receive a write token or AI secret.
**Consequences:** Forks are not commented automatically. The trusted base-version analyzer
runs until the remediation is merged. Workflow syntax passes actionlint v1.7.12 and YAML
parsing; no Actions run was made while the pilot remains disabled.

---

## D-011: Bound API Git diff capture and disable repository-configured diff helpers

**Date:** 2026-12-06
**Decision:** API-triggered Git diff stdout is capped during capture at 10,000,000 bytes.
Terminate the Git process on overflow and return HTTP 413. Pass `--no-ext-diff` and
`--no-textconv` so repository config cannot select external diff/text conversion tools.
Continue resolving refs to commit OIDs and enforcing the existing 20-second child timeout.
**Rationale:** A size check after `capture_output=True` occurs after memory has already been
allocated. Repository config must not launch external tools during API analysis.
**Verification:** Large output cap, external diff config, and API 413 mapping tests pass;
final full backend suite passes.
**Trade-off:** The bounded capture is applied to API analysis. CLI output remains uncapped for
local use; timeout is per Git child, not an aggregate request deadline.

---

## D-012: Package local production UI and API in loopback-only Compose

**Date:** 2026-12-06

**Decision:** Run a non-root Python API and unprivileged Nginx UI in local Compose. Mount only
the selected host clone root read-only at `/repos`; publish API and UI ports on `127.0.0.1`;
add `/ready`, health checks, rotating local logs, and CI image/runtime smoke checks using a
non-secret placeholder token. The frontend proxies API calls over the Compose network.

**Rationale:** The previous API-only image did not mount approved user clones or expose a
readiness check, and the production UI build had no runtime static server or same-origin API
proxy.

**Consequences:** UI users analyze paths below `/repos`; `.env` stays local and is excluded from
image contexts. This package remains local-only and does not activate the gated GitHub pilot.

**Verification:** Readiness and config environment tests, backend tests/Ruff, and UI
build/tests/lint are recorded in the Phase 4 tracker. Docker, Compose, a YAML parser, and
actionlint are unavailable in this workspace, so Compose/workflow parsing, image builds, and
startup are blocked locally. The new CI job contains a hosted validation gate but has not run.

## Phase 4B review note — 2026-12-06

No architecture decision changed. Preserve D-012's local-only loopback deployment and disabled pilot. Fresh Phase 4B checks reconfirmed that Compose/runtime validation, current dependency audits, and immutable image pinning are blocked by unavailable local tools/network and unresolved authoritative manifest/platform validation; evidence is recorded in `tracker.md`, `PLAN.md`, `BUGS.md`, and `LOG.md`.

## Finalization note — 2026-12-06

No architecture decision changed. The missing `origin/main` status was caused by an absent local remote-tracking ref, not an absent destination branch: read-only GitHub API showed the destination `main` at the same SHA as local HEAD. Restored the local tracking ref only; no fetch or publication occurred. See `tracker.md` and `LOG.md` for evidence.

## Final release verification note — 2026-12-06

No architecture decision changed. Final local checks passed (backend 124 passed/2 skipped/82% branch coverage; Ruff, pip check, seven UI tests, lint/build). Container validation, current vulnerability audits, digest pinning and M0 approvals remain external blockers. The API remains loopback-only and pilot disabled. Full evidence is in `tracker.md`, `PLAN.md`, `BUGS.md`, and `LOG.md`.

## Local commit organization — 2026-12-06

The verified implementation and documentation changes were organized into focused local Conventional Commits. This records history organization only; no architecture decision changed, and nothing was pushed. See `LOG.md` and `tracker.md` for commit and release verification evidence.

## Remote release verification — 2026-12-07

No architecture decision changed. Read-only remote checks show destination and source `main` at the verified common base of the 23 local commits. The commits are fast-forwardable as of the check, but publishing remains gated on explicit user authorization. Git read access does not establish destination write permission. See `tracker.md` and `LOG.md` for exact SHA, command results, and CI/API limitations.
