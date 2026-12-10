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

### SQLite demo connection test

To use `demo-source` in `http/connections.http`, generate the file with
`make demo-db` and add this to your local `backend/.env`:

```dotenv
AO_MBR_SQLITE_DEMO_PROFILES__DEMO-SOURCE__PATH=.local/demo-source.sqlite3
```

Restart the backend, then send the **named profile** request:

```json
{"connection_id":"demo-source"}
```

The relative path resolves from the repository root. Defaults probe table
`T02_0506A_SCADA`, column `A1_Qinto`; optional `SOURCE_TABLE`/`SOURCE_COLUMN`
profile settings override these validated identifiers. Requests cannot supply
paths or SQL. The adapter opens an existing SQLite file in read-only mode and
does not generate it or write data. A missing file returns `database_unreachable`;
an unreadable schema/table/column returns `source_read_failed`.

Success includes `"engine":"sqlite"` (SQL Server success includes
`"engine":"sqlserver"`). This tests local file access and one source read,
not SQL Server connectivity or data extraction. The generator remains a separate
Make command. To make `{}` select the demo too, set
`AO_MBR_DEFAULT_CONNECTION_ID=demo-source`; otherwise it still selects `plant-source`.
Each profile ID must be unique across SQL Server and SQLite configuration.

```text
src/
  main.py                      # App factory, dependencies and middleware
  configs/settings.py          # Typed backend environment settings
  routes/
    router.py                  # Health and versioned router composition
    v1.py                      # /api/v1 prefix and feature registration
  errors/
    codes.py                   # Generic stable error codes
    exceptions.py              # HTTP-independent application errors
    schemas.py                 # Shared error response models
    handlers.py                # HTTP mappings and unexpected-error boundary
  features/
    health/
      handler.py
      schemas.py
    connections/
      handler.py               # Request handling; blocking work in thread pool
      schemas.py               # HTTP request/response models
      service.py               # Connection-testing use case
      interfaces.py            # Repository protocols
      repo.py                  # Config lookup and SQL Server probe
      errors.py                # Feature-specific safe errors/codes
  utils/                       # Domain-independent helpers when needed
http/                          # Manual .http request examples
tests/                         # Routes, errors and feature boundary checks
```

Handlers call services; services consume repository protocols; repositories own
external access and driver-error translation. Services and application exceptions
do not import FastAPI. Health has no service or repository because it needs neither.
Keep business rules inside their feature rather than in `utils/`.

To add a feature, define its relative routes in `features/<name>/handler.py`,
wire its dependencies in `main.py`, and pass its router through `routes/v1.py`.
Only `v1.py` defines the version prefix. Unversioned operational routes belong
in `routes/router.py`. Add only the layers the feature needs.

Feature exceptions extend `ApplicationError` with a stable, non-sensitive code.
Register each supported code/status pair in `errors/handlers.py`; unmapped
application codes fail closed as `500 internal_error`. Handlers let exceptions
propagate to this shared HTTP boundary. Document applicable error responses
using `ErrorResponse`; the central router adds shared 405/500 models.

## Error contract

Errors use `{"error":{"code":"..."}}`. Existing connection codes and HTTP
statuses are preserved. Generic errors are:

| HTTP status | Code | Meaning |
| --- | --- | --- |
| 422 | `invalid_request` | Invalid request fields, missing body, or malformed JSON |
| 404 | `not_found` | Unknown route |
| 405 | `method_not_allowed` | Unsupported method; preserves the `Allow` header |
| Other HTTP error status | `http_error` | Framework/application HTTP error; preserves its status and headers |
| 500 | `internal_error` | Unexpected exception, response validation failure, or unmapped application error |

Codes support translation by the frontend. Responses omit exception details and
validation input values. Unexpected-error logs contain only a fixed message and
the generic code, without exception text, tracebacks, request bodies, or URLs.
The error boundary runs inside CORS so allowed frontend origins receive CORS
headers on failures, including 500 responses. CORS preflight remains middleware
behavior, with its own response format. Once response headers have been sent,
a streaming/background failure cannot replace that response with a JSON error;
the boundary records only the safe generic failure.

## Manual API requests

The [http folder](http/README.md) contains ready-to-run requests:
[health](http/health.http) and [connections](http/connections.http).
Start the backend, open a file in a compatible HTTP client, and send the examples
individually. Each file defines a loopback `baseUrl`; connection examples include
default/named profile bodies and expected errors. Keep credentials in backend
configuration. Successful SQL probes require a configured profile and reachable
SQL Server; health and validation/routing error examples work without a database.

Extraction, shared domain/data contracts, persistence and cleaning/ML services
remain future work. See [architecture](../docs/ARCHITECTURE.md).

## Commands

Generate an offline synthetic source database with `make -C backend demo-db`
from the repository root (or `make demo-db` from `backend/`). This standalone
feature does not start or connect to the server. It creates the gitignored
`.local/demo-source.sqlite3` with nine minimal source tables, 30 sensor mappings,
and a synthetic-data manifest. Existing output files are refused.

Use `make demo-db DEMO_ARGS='--help'` from `backend/` for output path, seed,
start/end and interval options. Defaults are seed 17 and an inclusive naive-local
range of 2026-04-01 through 2026-04-02 at one minute intervals. Sample gaps and
NULLs are intentional; numeric values are arbitrary test values. To regenerate,
close readers and manually remove only the disposable demo file and its sidecars,
or select another output under `.local/`.

Mappings snapshot the sibling `config/sensors.py`, not verified plant DDL.
The fixture follows its `DO` columns rather than the workbook's trailing-space
`DO ` entries, and its `Q_A1_air`/`Q_A2_air` aliases rather than workbook aliases
`A1_Q_air`/`A2_Q_air`. SQLite uses INTEGER IDs, ISO text dates/times and nullable
REAL readings; `dbo` is recorded in mapping metadata. A1/A2 remain separate.
This file does not validate SQL Server driver, login, TLS or permissions, and
SQL Server connectivity still needs separate verification. Read-only inspection from `backend/`:

```bash
poetry run python -m sqlite3 'file:../.local/demo-source.sqlite3?mode=ro' 'SELECT * FROM demo_metadata;'
```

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
Validated on 2026-12-07 for the routing/error foundation: `make check` passed
lockfile validation, Ruff lint/format, strict mypy and all 30 tests. A temporary
loopback Uvicorn server with empty profiles served all 10 requests from the
`.http` examples with their expected status/payloads. Local documentation link
targets were checked. SQL Server success and the installed editor HTTP clients
were not exercised in this check; connection repository tests use a fake driver.


Validated on 2026-12-03 with Python 3.15.2 and Poetry 2.5.2:
locked install, Poetry lock consistency, Ruff lint/format, strict mypy and three
pytest checks passed. A temporary Uvicorn process served the expected health
JSON, local frontend CORS header and interactive docs over loopback.
GitHub Actions execution and a live SQL Server connection are not validated here.

Runtime pins: FastAPI 0.165.0, Pydantic 2.14.4, pydantic-settings 2.16.3,
Uvicorn 0.55.0. Test/tool pins: pytest 9.2.0, httpx2 2.17.0, Ruff 0.17.6,
mypy 2.4.1. Transitive versions and hashes are recorded in the lockfile.
