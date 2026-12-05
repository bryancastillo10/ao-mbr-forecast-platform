# Backend

Minimal FastAPI orchestration service, validated on Ubuntu 22.04 in WSL with
pyenv-managed Python 3.15.2 and Poetry 2.5.2. This project owns its own
`pyproject.toml`, `poetry.lock` and `.venv`. Cleaning and ML will have separate
Poetry projects when implemented; their scientific dependencies do not belong here.

## WSL setup

Install pyenv and its Ubuntu Python build prerequisites using the
[pyenv instructions](https://github.com/pyenv/pyenv#installation).
Install [Poetry 2.5.2](https://python-poetry.org/docs/#installation) in an isolated
tool environment (for example, `pipx install poetry==2.5.2`), and put both tools
on your shell PATH. Poetry's own interpreter can differ from the backend's.
On the validated host, Poetry is installed in
`~/.local/share/poetry/2.5.2` and exposed through `~/.local/bin/poetry`.

From the repository root:

```bash
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init - bash)"
cd backend
pyenv install -s "$(cat .python-version)"
poetry env use "$(pyenv which python)"
make install
# Optional: customize local settings. The file is ignored by Git.
cp .env.example .env
make dev
```

The backend listens on loopback. Health: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health);
interactive API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
Use `make start` for a single local server process without reload. Native Windows and
SQL Server/ODBC compatibility have not been validated by this foundation.

## Configuration and frontend access

Settings load from `backend/.env` when commands run in `backend/`; environment
variables take precedence. All settings use the `AO_MBR_` prefix.
`APP_NAME` controls the API title; `CORS_ORIGINS` is a JSON list of exact
frontend origins. Defaults allow GET and POST requests from `http://127.0.0.1:5173`
and `http://localhost:5173`, without cookies or other browser credentials.
If Vite chooses a different port, set the exact origin explicitly.

With both servers running, the frontend browser console can check:

```javascript
await fetch("http://127.0.0.1:8000/health").then((response) => response.json())
// { status: "ok" }
```

The existing frontend UI does not call the backend yet. CORS permits the browser
request above; it is not authentication. `GET /health` reports process liveness
only, with HTTP 200 and `{"status":"ok"}`. Database, cleaning and ML readiness
will need separate contracts when those capabilities exist.

## SQL Server connection test

`POST /api/v1/connections` with body `{}` probes the default profile. To
test a different configured profile, send `{"connection_id":"profile-id"}`.
The route checks access to the configured database and read permission on one
approved source column. `GET /health` remains independent of the probe.

Install Microsoft ODBC Driver 18 in the environment that runs FastAPI, then
complete the commented profile settings in `.env.example` in your local
`backend/.env` or backend environment. Use a SQL Server login with read
permission on the approved source. Set the host and actual TCP port as seen
from the backend runtime. The driver requires encrypted transport and a trusted
certificate matching the configured host. Keep credentials outside version
control and browser requests.

```bash
curl -i http://127.0.0.1:8000/api/v1/connections \
  -H 'Content-Type: application/json' -d '{}'
```

A successful response includes `database_access: "passed"` and
`source_read: "passed"`. Failed probes return a stable error code. With no
default profile configured, the route returns `503 connection_not_configured`.
See the [endpoint contract](../docs/API_ENDPOINTS.md).

## Structure and boundaries

- `src/main.py`: app factory and HTTP middleware composition.
- `src/api/`: routes and API-owned typed response models.
- `src/core/`: backend configuration.
- `tests/`: health/OpenAPI, local CORS and environment configuration checks.

The connection test uses `src/api/connections.py`, `src/services/connections.py`,
and `src/repositories/connections.py`. Extraction, shared domain/data contracts,
persistence and cleaning/ML services remain future work. See
[architecture](../docs/ARCHITECTURE.md).

## Commands

Run from `backend/`:

```bash
make help          # List available commands
make dev           # Local development server with reload
make test          # Run tests
make lint          # Ruff lint
make format        # Apply formatting
make format-check  # Verify formatting
make typecheck     # Strict mypy
make lock-check    # Validate project and lockfile
make check         # All checks and tests
```

GNU Make is required (available as `make` on the validated WSL host).
Use `make dev PORT=8001` to select another loopback port. From the repository
root, use `make -C backend dev` or `make -C backend test`. All Python commands
run through Poetry; select the pyenv interpreter before `make install`.

The backend workflow runs `make check` on Python 3.15.2 with Poetry 2.5.2.
CI uses a pinned interpreter provisioned by setup-python; local interpreter
management uses pyenv. Commit dependency changes and the regenerated lockfile
together. Dependency upgrades require rerunning these checks.

## Validation record

Validated on 2026-12-03 with Python 3.15.2 and Poetry 2.5.2:
locked install, Poetry lock consistency, Ruff lint/format, strict mypy and three
pytest checks passed. A temporary Uvicorn process served the expected health
JSON, local frontend CORS header and interactive docs over loopback.
GitHub Actions execution and a live SQL Server connection are not validated here.

Runtime pins: FastAPI 0.165.0, Pydantic 2.14.4, pydantic-settings 2.16.3,
Uvicorn 0.55.0. Test/tool pins: pytest 9.2.0, httpx2 2.17.0, Ruff 0.17.6,
mypy 2.4.1. Transitive versions and hashes are recorded in the lockfile.
