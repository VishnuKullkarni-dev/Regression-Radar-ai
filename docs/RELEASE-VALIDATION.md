# Release validation runbook

This runbook validates the local container package and current dependency set. It does not enable the PR pilot, deploy, publish images, or analyze real PR data. Keep `REGRESSION_RADAR_PILOT_ENABLED` unset/false.

## Docker Compose and container smoke checks

Run from the repository root in a Docker Engine environment with Compose v2 and `curl` installed. Use only a synthetic token and the checkout itself as the read-only mount; no hosted PR or secrets are required.

```bash
set -euo pipefail
export REGRESSION_RADAR_API_TOKEN=ci-only-validation-token
export REGRESSION_RADAR_REPO_ROOT="$PWD"
export LOG_LEVEL=warning
cleanup() { docker compose down --remove-orphans; }
trap cleanup EXIT

docker compose config --quiet
docker compose up --build --detach --wait --wait-timeout 120

# API readiness and UI's same-origin health proxy.
curl --fail --silent http://127.0.0.1:8000/ready
curl --fail --silent http://127.0.0.1:5173/health

# SPA and API proxy.
curl --fail --silent http://127.0.0.1:5173/ | grep -q "Regression Radar"
curl --fail --silent http://127.0.0.1:5173/api/v1/config | grep -q "weights"

# Missing bearer token must be rejected.
unauthenticated_status=$(curl --silent --output /dev/null --write-out '%{http_code}' \
  --request POST http://127.0.0.1:5173/api/v1/analyze \
  --header 'Content-Type: application/json' --data '{"repo_path":"/repos"}')
test "$unauthenticated_status" = "401"

# The synthetic token must pass auth; the intentionally nonexistent path returns 400
# before analysis, so this does not process repository or PR data.
authenticated_status=$(curl --silent --output /dev/null --write-out '%{http_code}' \
  --request POST http://127.0.0.1:5173/api/v1/analyze \
  --header "Authorization: Bearer ${REGRESSION_RADAR_API_TOKEN}" \
  --header 'Content-Type: application/json' \
  --data '{"repo_path":"/repos/__codex_auth_smoke_missing__"}')
test "$authenticated_status" = "400"
```

`trap` stops the local containers even when a smoke assertion fails. For a running stack, inspect `docker compose ps` and `docker compose logs --no-color regression-radar frontend` before stopping it. Do not expose the ports beyond loopback.

## GitHub Actions CI

The destination currently has no run for the local workflow version. Once changes are approved through the repository's normal review and branch process, open/update a pull request targeting `main` and verify the `backend`, `frontend`, and `container-runtime` jobs for that exact head SHA. The CI workflow is triggered by `pull_request` and pushes to `main`; it has no `workflow_dispatch`. The pilot workflow remains separately disabled. Do not change branch rules or pilot settings as part of validation.

The container job must pass Compose parsing, image builds, readiness and UI proxy checks, plus both authentication expectations above. The dummy token is limited to CI and is not a production credential. Confirm cleanup completes and no image is pushed or deployment performed.

## Dependency audits

Run in a network-enabled Linux runner using Python 3.11, Node 24, and the repository root as the working directory. The Python project currently declares version ranges and has no Python lock file; the audit command is reproducible, but dependency resolution can change over time. npm uses the committed `ui/package-lock.json`.

```bash
set -euo pipefail
python -m venv .ci-venv
.ci-venv/bin/python -m pip install -e ".[dev,api,ai]" "pip-audit==2.10.1"
.ci-venv/bin/python -m pip_audit

(cd ui && npm ci && npm audit --audit-level=high)
```

Record UTC date, Python/pip-audit/npm versions, exact command output, and the resolved Python package versions with the result. Remediate only confirmed findings, preserve constraints/compatibility, then rerun backend and UI tests. The CI backend job should install the same `.[dev,api,ai]` extra set before its audit.

## Base image digest review

Current `FROM` tags are `python:3.11-slim`, `node:24-alpine`, and `nginxinc/nginx-unprivileged:stable-alpine`. Before pinning, the maintainer must approve supported runtime platform(s) (for example, `linux/amd64`, `linux/arm64`, or both). On a Docker Buildx-enabled host, retrieve authoritative registry metadata:

```bash
docker buildx imagetools inspect docker.io/library/python:3.11-slim
docker buildx imagetools inspect docker.io/library/node:24-alpine
docker buildx imagetools inspect docker.io/nginxinc/nginx-unprivileged:stable-alpine
```

For each base, record the source tag, full `sha256:` digest, whether it is a multi-platform index or platform manifest, supported OS/architecture/variant entries, registry URL, and retrieval date. Prefer the reviewed multi-platform index digest when supporting multiple architectures; use a platform manifest digest only when a single platform is explicitly selected. Replace tags with `image@sha256:<verified-digest>` only after confirming the manifest belongs to the named image/tag and the selected platform is present. Then build and run the container checks above on every supported platform and record vulnerability/provenance review. Never copy short digest prefixes or infer values from cached search snippets.

## Observability and M0 release gates

Local controls currently include `/health` liveness, `/ready` checks for token/root configuration, stdout/stderr logs, non-root containers, loopback-only ports, and Compose JSON log rotation (10 MB × 3 files). No external metrics, dashboards, alert routing, centralized logs, retention owner, or incident response integration exists. Shared-service observability is blocked until infrastructure, data/privacy limits, and an accountable owner are approved. Keep debug logging off outside local development because Git diagnostics can include local paths and command details.

M0 stays blocked until a sponsor and KPI owner are named; schedule and staffing are approved; pilot repositories are explicitly allowlisted; privacy/evaluation protocol is approved; and security/integration acceptance checks are run. Use synthetic fixtures only until those approvals arrive. Do not activate the pilot.
