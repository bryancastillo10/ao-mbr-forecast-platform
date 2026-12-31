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
not SQL Server connectivity or extraction through this connection-test route.
The separate demo extraction adapter is described below. The generator remains a separate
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

Raw-dataset assembly is implemented as described below. Derived database saves
and cleaning/ML services remain future work. See [architecture](../docs/ARCHITECTURE.md).

## Single-parameter extraction

Implemented routes:

- `GET /api/v1/parameters?connection_id=plant-source&mapping_id=plant-sensors&mapping_revision=1`
  lists parameters from the approved backend mapping.
- `POST /api/v1/extractions` durably queues one parameter and one inclusive local
  datetime range. It returns HTTP 202, `job_id`, `status: "queued"`, a status URL
  and a browser-readable `Location` header.
- `GET /api/v1/jobs/{job_id}` returns queued/running/completed/failed/interrupted
  status. Completion includes the immutable raw dataset ID, pinned mapping hash,
  range, coverage, NULL counts and bounded preview. Failed jobs have no result.

No extraction mappings load by default. From the repository root, prepare a
local mapping file:

```bash
mkdir -p .local
cp backend/configs/sensor-mapping.example.json .local/plant-sensors.json
```

The example contains all 30 documented workbook measurements and is deliberately
`approved: false`. Review that local copy against the actual SQL Server schema:
connection IDs, schema, tables, value/record-ID/date/time fields and their types.
Verify the exact anoxic `DO ` names, airflow aliases, units and local time meaning.
The example's `dbo` schema and date/time/ID fields are compatibility assumptions,
not verified plant DDL. Record known time meaning in `timezone_description`;
otherwise retain `null`. Mark the reviewed mapping `approved: true` and configure
the existing SQL Server profile separately with backend credentials.

In `backend/.env`, add:

```dotenv
AO_MBR_EXTRACTION_MAPPINGS_FILE=.local/plant-sensors.json
AO_MBR_EXTRACTION_ROOT=.local/extractions
```

Both paths resolve from the repository root. Restart the backend after mapping
changes. Once used, a mapping ID/revision/hash is immutable in job metadata;
changed bindings require a new revision. SQL Server identifiers are discovered
and verified again for the selected parameter at execution, not trusted merely
because a mapping was approved. Source tables receive SELECT operations only.
The configured SQL identity must enforce read-only source permissions.

Example request (use [extractions.http](http/extractions.http) for repeated calls):

```json
{
  "connection_id": "plant-source",
  "mapping_id": "plant-sensors",
  "mapping_revision": "1",
  "parameter_id": "A1_Qin",
  "start": "2026-04-01T00:00:00",
  "end": "2026-04-02T00:00:00"
}
```

All fields are required. Parameter IDs are exact case-sensitive workbook aliases.
Only complete local ISO datetimes through seconds, optionally with up to six
fractional digits, are accepted. Reject offsets/`Z`, numeric epochs, dates without
times and reversed ranges. Equal endpoints request one exact instant. Both
endpoints are inclusive; end minutes are not expanded. SQL time precision above
six fractional digits (including `time(7)`) is rejected rather than truncated by
the Python/ODBC time representation. Source date strings must be ISO dates and
time strings must be ISO times through seconds; native date/time values are
supported. Non-midnight time in a native date-field datetime is rejected.

The frontend repeats the request with a different `parameter_id` and the same
range, polls each job, and retains each completed dataset ID. Each POST creates
a separate version. No source queries run while polling. No resampling, filling,
unit conversions, paired-section combination or duplicate resolution occurs.
Duplicate timestamps, nonnumeric/nonfinite readings and malformed timestamps
fail safely. Source NULLs remain NULL; no expected sampling cadence is inferred.
Additional source quality-flag columns are not yet supported by the mapping
contract; manifests explicitly mark them unconfigured. Do not treat these
artifacts as having validated source-quality flags or cleaning eligibility.

### Execution, artifacts and recovery

The app lifespan starts one local worker with one active extraction at a time.
SQLite owns durable jobs and mapping hashes; a separate SQLite exclusive lease
allows only one worker owner per storage root across app processes. A second
process keeps health/polling available but rejects submissions with
`extraction_worker_unavailable`. This is a single local deployment, not a
distributed queue. Startup does not connect to SQL Server. Source sessions have
a five-second login timeout and a configurable query timeout (default ten seconds).

Defaults: 31-day maximum range, 100,000 rows, 50 MB per artifact bundle, 120-second
processing deadline, 20 preview rows, and 100 queued/running jobs. Configure
`AO_MBR_EXTRACTION_LIMITS__<FIELD>` using the names in `.env.example`. Deadline
checks occur between blocking driver operations/batches; an active call may run
until its query/login timeout. Row/byte/deadline breaches fail without publishing
a truncated dataset. Shutdown waits for the active bounded job to finish; queued
jobs remain queued. On restart, ownership is acquired before marking abandoned
running jobs interrupted and resuming queued jobs. Source identity changes fail
queued work safely; secret rotation alone does not change source identity.

The gitignored storage root contains `jobs.sqlite3`, `worker.sqlite3` and
`artifacts/<dataset_id>/`. Artifact files are:

- `data.csv`: `datetime` plus one alias, exact numeric text and blank source NULLs.
- `records.jsonl`: source IDs, original date/time text, assembled timestamps,
  typed numeric text and source-NULL provenance, preserving decimal precision.
- `manifest.json`: result, pinned mapping/policy, extraction time, implementation
  and dependency versions, consistency limitations and file SHA-256 checksums.

JSON previews use approximate floating-point displays for decimal readings;
the stored CSV and typed raw records retain exact numeric values. Artifact files
are flushed, checked and atomically published before job completion. Polling a
completed job verifies the manifest and checksums; missing/corrupt outputs return
`503 dataset_artifact_unavailable`. A crash between publication and job completion
can leave an unreferenced artifact, never a completed dataset result. Staging and
orphan files are retained for backend maintenance after a crash, not auto-reused.
Back up the full storage root with the backend stopped; metadata and artifacts
must be restored together. No automatic deletion/retention policy is implemented.

Application metadata uses SQLite schema version 1. Source secrets are resolved
from current backend settings at execution and are never placed in job metadata,
artifacts, previews or errors. Storage paths also stay out of responses.

`POST /raw-datasets` consumes these immutable extraction IDs; `POST /cleaning-runs`
remains proposed. The browser should not upload its preview as cleaning input.
SQLite demo success does not exercise this SQL Server extraction reader.

## Raw-dataset assembly

`POST /api/v1/raw-datasets` accepts only a `dataset_ids` list of 1–30 unique UUIDs
from completed single-parameter extractions, in the desired column order:

```json
{"dataset_ids": ["<completed-extraction-uuid-1>", "<completed-extraction-uuid-2>"]}
```

Use actual UUIDs returned by extraction job results. Parameters must be distinct
and parents must share the source identity, connection, engine/synthetic status,
mapping ID/revision/hash, extraction policy and exact requested range. Actual
coverage can differ. Failed or active extractions, missing/corrupt artifacts,
duplicate parameters and incompatible inputs are rejected before acceptance.
An assembled dataset cannot serve as a single-parameter parent.

The response is the existing HTTP 202 envelope with `job_id`, `status: "queued"`,
`status_url` and `Location`. Poll `GET /api/v1/jobs/{job_id}`; assembly jobs use
`kind: "raw_dataset_assembly"`. Completion returns a new raw dataset ID, source
and mapping metadata, ordered parent references/checksums/extraction times,
per-parameter coverage and quality summaries, total row count and bounded preview.
Each submission creates a new job and dataset; no automatic cache/idempotency.

`features/raw_datasets/` uses handler, service, protocol and repository layers,
with a local worker. The reusable lease/recovery worker loop lives in
`utils/job_worker.py`; extraction retains its existing jobs and artifacts.
`features/jobs/` provides shared polling for both kinds. No source database is
queried or written during assembly, and existing artifacts are unchanged.

The sorted union of exact timestamps becomes `data.csv`, preserving exact
numeric text and caller column order. `quality.csv` has the same shape, with
`observed`, `source_null` and `absent` cells. Zero remains numeric zero. No filling,
resampling, unit conversion, section averaging or cleaning is performed.
`observed` describes a non-NULL source reading, not certified sensor quality.
JSON previews may approximate numbers; both kinds of missing cell display null.
The manifest pins parent checksums, extraction times, policy and versions. Source
record IDs remain available in the unchanged parent `records.jsonl` files.
Reads at different times do not establish a common source snapshot.

State is stored under `<AO_MBR_EXTRACTION_ROOT>/raw-datasets/` with separate
`jobs.sqlite3`, `worker.sqlite3` and `artifacts/<dataset_id>/`. One assembly and
one extraction may run concurrently. Existing extraction limits apply separately
to assembly: pending jobs, union rows, total output bytes (including masks and
manifest), duration and preview size. Assembly jobs survive restart; abandoned
running jobs become interrupted only after obtaining exclusive worker ownership.
Back up the whole extraction root, including assembly state and all parents.
Outputs are atomically published and verified before completion; completed job
polling verifies assembly files. Parent validation occurs at submission and
execution, and parent checksums are checked again before publication.

Shared errors retain `{"error":{"code":"..."}}`. Submission errors include
`404 dataset_not_found`, `409 dataset_not_ready`, `dataset_stage_invalid`,
`dataset_inputs_incompatible` or `duplicate_parameter`, `422 invalid_request`,
and `503 dataset_artifact_unavailable`, `job_storage_unavailable`,
`raw_dataset_worker_unavailable` or `raw_dataset_queue_full`. After acceptance,
safe errors appear in job polling with no consumable result. See the
[API contract](../docs/API_ENDPOINTS.md#assemble-extracted-parameters--implemented)
and [manual requests](http/raw-datasets.http). The Preparation UI now extracts
selected parameters, submits their completed IDs for assembly and selects the
completed raw dataset ID for future cleaning. Cleaning and ML execution remain
unconnected.

### Extraction error codes

The shared `{"error":{"code":"..."}}` envelope applies to submission/catalog
errors: unknown connection/mapping/parameter/job (404), unapproved/incompatible
mapping or changed revision content (409), invalid range/body (422), and
unavailable storage/worker or full queue (503). See
[the detailed API contract](../docs/API_ENDPOINTS.md) for exact codes.
After acceptance, stable source/schema/value/timestamp/duplicate/limit/artifact
failure codes appear in the HTTP 200 job response, with `result: null`.
Raw driver exceptions, SQL text, credentials and request input values are omitted.

### Test extraction with the local demo database

SQLite extraction is supported only by the explicit development adapter for the
version-1 synthetic fixture. It opens the existing file with `mode=ro`, enables
query-only operation and checks the synthetic manifest and selected table/columns.
It does not create the source database or support arbitrary SQLite plant schemas.
Results report `engine: "sqlite"` and `synthetic: true`; SQL Server results report
`engine: "sqlserver"` and `synthetic: false`.

The committed [demo mapping](configs/demo-sensor-mapping.json) is approved only
for `demo-source`. It uses workbook parameter aliases but explicitly binds the
two anoxic `DO ` entries to the fixture's `DO` columns. Its `dbo` namespace maps
to SQLite's main database, following the fixture metadata. The production mapping
example remains unapproved. No real plant bindings are changed.

To use a normal running backend, configure these backend-only settings and restart:

```dotenv
AO_MBR_SQLITE_DEMO_PROFILES__DEMO-SOURCE__PATH=.local/demo-source.sqlite3
AO_MBR_EXTRACTION_MAPPINGS_FILE=backend/configs/demo-sensor-mapping.json
```

If the source file does not exist, create it first with `make -C backend demo-db`.
Do not regenerate or overwrite an existing source just to run this test. Send
[demo-extractions.http](http/demo-extractions.http), or run this isolated smoke
test from `backend/` against the existing default fixture:

```bash
poetry run python -m scripts.demo_extraction_smoke
```

The smoke test starts a real HTTP server on an available loopback port, requests
`A1_Qin` from `2026-04-01T00:00:00` through `2026-04-01T00:10:00`, polls the job,
compares the preview/CSV with a direct read-only source query and checks that the
source file checksum is unchanged. It then stops the server. It does not edit
`.env`; outputs and the JSON report go under `.local/demo-extraction-smoke/`.
The default fixture returns 10 rows (9 numeric, 1 NULL), includes both endpoints
and preserves the missing 00:07 row. This verifies the SQLite path, not SQL Server
driver, TLS, authentication or production data semantics.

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

Validated the local demo extraction on 2026-12-10: the isolated real HTTP smoke
test returned 202 then completed with the expected 10 rows, matched source values
and preserved the source checksum. `make -C backend check` passed with 91 tests,
including SQLite NULL/gap/boundary behavior and rejection of non-demo files.

Validated on 2026-12-10 for single-parameter extraction: `make -C backend check`
passed lockfile consistency, Ruff lint/format, strict mypy and all 88 tests.
Coverage includes HTTP submission through the SQL reader with a fake driver,
exact decimal/NULL artifacts, checksums, repeated parameters, safe failures,
limits, queue ownership and restart recovery. Local documentation links, JSON
examples, `git diff --check` and generated-storage ignore rules passed.
Live SQL Server extraction, native Windows operation and an installed editor's
manual HTTP client were not exercised. No real plant mappings were approved.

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
