# Local container setup

This setup runs the production-built UI and API on the local machine. It is not a shared deployment or pilot configuration.

## Requirements

- Docker Engine with the Docker Compose v2 plugin, or Docker Desktop with Compose v2.
- Git clones to analyze, placed below one host directory that Docker can mount.

## Configure

1. Copy `.env.example` to `.env` in the repository root. `.env` is ignored by Git and must not be committed.
2. Generate a random local API token, for example with `openssl rand -hex 32`, and set `REGRESSION_RADAR_API_TOKEN` in `.env`.
3. Set `REGRESSION_RADAR_REPO_ROOT` to the host directory containing local clones. On Windows, use a Docker Desktop path such as `C:/Users/you/src`.
4. Keep `GEMINI_API_KEY` empty unless optional third-party AI processing has been explicitly approved. The default UI setting uses deterministic analysis.

Compose mounts the selected directory read-only at `/repos` inside the API container. In the UI, enter paths such as `/repos/team/project`. Only repositories below the configured root are accepted.

## Build and run locally

```sh
docker compose config -q
docker compose up --build --detach --wait
docker compose ps
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The API is also available on loopback at [http://127.0.0.1:8000](http://127.0.0.1:8000); do not change either published binding to `0.0.0.0`.

The API `/health` endpoint reports process liveness. `/ready` reports ready only when the API token and all configured repository roots are available. Compose health checks use `/ready` for the API and the proxied `/health` route for the UI. The frontend proxies API requests inside the Compose network; the browser does not need cross-origin API access.

## Logs and stop

```sh
docker compose logs --follow regression-radar frontend
docker compose down
```

Container logs go to stdout/stderr and use Docker's rotating `json-file` driver (10 MB per file, three files). Health status is available from `docker compose ps`. No external metrics, alerting, or centralized log export is configured.

## Secret and data handling

- `.env` stays on the local machine and is excluded from both image build contexts.
- The API token is supplied to the local container environment and required for analysis endpoints.
- Repository mounts are read-only. Do not put unrelated or sensitive repositories under the selected root.
- AI is off by default. If explicitly enabled and configured, the optional provider receives structured findings, not source code, as described in `blueprint.md`.
- The API and UI ports are bound to loopback. Do not expose them on a network or use this Compose setup for shared hosting.

## Release limitations

The base image tags are not pinned by digest. Pin and review image digests, rerun dependency audits, verify Docker/Compose builds and health checks on the target platform, and complete privacy, ownership, evaluation and accessibility approvals before considering any shared deployment. The PR workflow remains disabled unless its explicit pilot repository variable is enabled; this local Compose setup does not enable it.

For the exact container smoke sequence, CI run requirements, network-enabled dependency audits, image digest metadata checklist, and remaining M0/observability gates, see [RELEASE-VALIDATION.md](RELEASE-VALIDATION.md).
