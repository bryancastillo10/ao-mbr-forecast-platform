# Backend API endpoint plan

## Required endpoints

| Method and path (relative to `/api/v1`)      | Request                                                                                                           | Result                                                                                                                                                           |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /connections`                          | Backend-configured `connection_id`. Omit it to use the default profile.                                           | Test connectivity and required source-read permissions. Return the profile ID and check results. |
| `GET /parameters`                            | `connection_id`, `mapping_id`, `mapping_revision` query fields | List configured parameter IDs, aliases, descriptions and units for extraction. |
| `POST /extractions`                          | `connection_id`, approved mapping revision, one `parameter_id`, inclusive local start and end | Queue one parameter extraction. Return its immutable raw dataset ID, coverage, quality summary and bounded preview through the job result. |
| `POST /raw-datasets`                         | Completed parameter `dataset_ids` in the desired column order | Queue assembly of a raw wide dataset for cleaning; preserve parent datasets and lineage. |
| `POST /cleaning-runs`                        | Raw `dataset_id` and approved cleaning-rule revision                                                              | Queue cleaning. Return a cleaned dataset ID, small preview, changes, mask summary and forecasting eligibility.                                                   |
| `POST /splits`                               | Cleaned `dataset_id`, task, date range, horizon, forecast frequency, lookback and chronological split percentages | Validate and record a split. Return a `split_id`, actual boundaries and usable counts after exclusions, or actionable validation errors.                         |
| `POST /experiments`                          | `split_id`, algorithms and settings, seed and validation ranking metric                                           | Queue training and evaluation. Return the experiment ID, candidate model IDs, metrics, coverage, recommendation and a bounded observed-versus-predicted preview. |
| `PUT /experiments/{experiment_id}/selection` | `model_id` from that experiment                                                                                   | Record the user's choice and return a selection ID and the selected model's held-out prediction dataset ID and preview.                                          |
| `POST /dataset-saves`                        | Save kind and source ID, approved `destination_id` and `Idempotency-Key` header                                   | Queue an explicit database save for a cleaned dataset or a selected model with its training run and predictions. Return a receipt through the job result.        |
| `GET /jobs/{job_id}`                         | Job ID from an accepted operation                                                                                 | Return status, a safe failure reason or the operation-specific result. The frontend uses this same endpoint for extraction, cleaning, training and saves.        |

## Endpoint structure

Organize each workbench feature into handler, service, and repository layers.

| Layer | Owns | Test boundary |
| --- | --- | --- |
| Handler | FastAPI route, request and response schemas, dependency injection, and typed responses. Shared exception handlers own HTTP error mapping. | Substitute the service to verify request validation and response mapping. |
| Service | The use case, application rules, orchestration, and typed outcomes. | Substitute repositories to exercise success and failure without a real database or HTTP server. |
| Repository | External reads and writes, including configuration lookup, database access, and driver error translation. | Exercise the adapter with a fake driver and verify permissions and connectivity against a test database. |

Dependencies flow from handler to service to repository. Compose concrete
dependencies when building the application. Services consume repository
interfaces and return typed results without importing FastAPI. Repositories
keep driver-specific settings, queries, timeouts, and resource cleanup behind
those interfaces. Use a repository when the use case needs external state.
The existing process-liveness probe has no storage dependency.

## First endpoint — test a configured connection

Implemented in FastAPI. The parameter catalog, single-parameter extraction and
raw-dataset assembly and shared job polling are also implemented. Other workbench routes remain proposed.

The Data workspace calls `POST /api/v1/connections` when the user selects
**Test connection**. For the first deployment, configure one named source
profile on the backend. The request body is `{}` to test the default profile,
or `{"connection_id":"plant-source"}` to select a configured profile.
The schema accepts only this optional field. Server addresses, database names,
authentication settings, and credentials come from backend configuration
and secret storage. Changing the target installation requires a configuration
change. The same profile ID can be checked repeatedly.

A successful probe returns HTTP `200` with a response like this.

```json
{
  "connection_id": "plant-source",
  "engine": "sqlserver",
  "status": "connected",
  "checks": {
    "database_access": "passed",
    "source_read": "passed"
  }
}
```

| HTTP status | Stable error code | Meaning |
| --- | --- | --- |
| `422` | `invalid_request` | Request fields failed schema validation. |
| `404` | `connection_profile_not_found` | The supplied non-default profile ID is unknown. |
| `503` | `connection_not_configured` | The default profile is missing. |
| `503` | `database_driver_unavailable`, `database_unreachable`, `database_timeout`, `database_tls_failed`, or `database_auth_failed` | The driver was unavailable or could not open a verified connection. |
| `503` | `source_read_failed` | The login reached the database, but the approved source-read probe failed. |

Return errors as `{"error":{"code":"database_auth_failed"}}` so the frontend
can display translated guidance. Keep connection strings, credentials, and
raw driver errors out of responses and logs.

### Responsibilities in the backend

An optional development profile can probe a generated SQLite demo file through
the same endpoint. Configure `AO_MBR_SQLITE_DEMO_PROFILES__DEMO-SOURCE__PATH`
on the backend, then send `{"connection_id":"demo-source"}`. Relative paths
resolve from the repository root. SQLite success reports `"engine":"sqlite"`;
SQL Server success reports `"engine":"sqlserver"`. Paths and query identifiers
are backend-configured, never supplied in the request. Profile IDs must be unique
across engines. The SQLite adapter opens an existing file with `mode=ro`, checks
the approved table and column, and never generates or writes it. Missing files
return `503 database_unreachable`; invalid schema or missing source identifiers
return `503 source_read_failed`. Empty source tables can pass for both engines.
This route is a connection probe only and cannot establish SQL Server connectivity.
SQLite synthetic extraction uses a separate development reader described below;
database persistence is not implemented. The standalone `make demo-db`
generator remains independent of server startup.

| Module under `backend/src/` | Responsibility |
| --- | --- |
| `features/connections/handler.py` | Validate the body, call the connection service, and return a typed success response. Shared error handlers translate failures to HTTP. Run the blocking SQL probe off the event loop. |
| `features/connections/service.py` | Resolve the requested or default profile, invoke the configured probe repository, and return a safe outcome including its engine. |
| `features/connections/repo.py` | Read named profiles from backend settings and implement the SQL Server probe. Open the configured database with bounded login and query timeouts, perform a lightweight database check and a bounded read against the approved source mapping, and close the cursor and connection on every path. |
| `features/connections/sqlite_demo.py` | Dispatch by configured profile type and implement the read-only SQLite demo probe. Resolve backend paths and validate source identifiers against the file schema. |
| `main.py` | Wire dependencies, install shared error handlers and CORS, and include the centrally composed router. |

Route registration is centralized in `routes/router.py`; `routes/v1.py` owns the
single `/api/v1` prefix and includes feature routers. `features/health/handler.py`
keeps `GET /health` outside that prefix. Typed settings live in
`configs/settings.py`; repository protocols live beside each feature service.

All request validation uses `422 invalid_request`. Unknown routes use
`404 not_found`, unsupported methods use `405 method_not_allowed` (with `Allow`),
and other HTTP exceptions use their original status with `http_error`.
Unexpected exceptions, response validation failures and unregistered application
error codes use `500 internal_error`. `errors/handlers.py` owns this translation;
`errors/schemas.py` defines the shared `ErrorResponse` model used in OpenAPI.
Application and feature exceptions remain independent of FastAPI.

Every error above uses the same `{"error":{"code":"..."}}` envelope, with no
raw exception text, validation inputs or credentials. Unexpected failures log a
fixed safe message/code without exception text or tracebacks. Allowed local
frontend origins receive CORS headers on errors, including 500 responses.
CORS preflight uses the middleware's own response format. Errors after response
headers are sent cannot replace an existing streaming/background response.

See [manual API examples](../backend/http/README.md) for `.http` requests and
[backend conventions](../backend/README.md#structure-and-boundaries) for adding
features, registering routers and mapping stable application error codes.

The connection test is synchronous from the frontend's perspective and uses
a short-lived SQL session. FastAPI starts independently of SQL Server, and
`GET /health` continues to report process liveness. Extraction opens its own
connection through the database layer using the same configured profile.
Output-write permissions are checked separately for the approved save
destinations. The source probe issues read operations only.

### Verification

- Handler tests substitute a service and verify the default and explicit
  requests, response redaction, and HTTP error mapping.
- Service tests substitute profile and probe repositories to verify profile
  resolution, missing configuration, and safe failure outcomes.
- Repository tests verify connection and cursor cleanup after success and
  failure. A SQL Server integration check from the actual backend runtime
  verifies driver compatibility, access to the configured database, and
  source-read permission with the test identity.

## Next endpoint — extract one configured parameter

Implemented for backend issue #6 (M4), with data integration under #3 (M2):
parameter catalog, single-parameter submission, durable local jobs and immutable
artifacts. Multi-parameter assembly is also implemented; cleaning remains proposed.
The user selects a datetime range and calls the same endpoint once for each
parameter needed for later cleaning. The frontend can inspect and retry each
parameter independently and reuse completed datasets in subsequent procedures.
The SQLite demo supports extraction through an explicit read-only development
adapter, with a separate approved synthetic mapping. SQL Server remains the
first production extraction target.

### Parameter configuration

Use the 30 sensor records in
[SENSOR_TRAINING_STRATEGY.md](SENSOR_TRAINING_STRATEGY.md) as the mapping baseline.
For this profile, `parameter_id` is the exact, case-sensitive preferred alias,
such as `A1_Qin`, `A1_A_DO` or `Eff_NH4_N`. It identifies one measurement,
including its section, rather than a generic name such as `DO` shared by sensors.
Parameter IDs are scoped to a pinned mapping revision and connection.

The backend mapping holds schema/table/column bindings, timestamp and record-ID
fields, full tag, description, unit and domain identity. For example, `A1_Qin`
resolves to table `T02_0506A_SCADA`, column `A1_Qinto`, unit `m3/hour`.
The workbook does not establish the SQL schema or timestamp types; validate
these against the installation before approving the mapping. Preserve blank pH
units as `null`, and resolve the exact trailing-space `DO ` identifiers through
schema verification. Use workbook `A1_Q_air`/`A2_Q_air` aliases explicitly;
compatibility with `Q_A1_air`/`Q_A2_air` exports requires a versioned adapter.
Feature checkmarks and target colors do not change source extraction bindings.

Implemented `GET /api/v1/parameters` requires `connection_id`, `mapping_id` and
`mapping_revision` as query fields. Return HTTP 200 with the pinned revision/hash
and an ordered `parameters` list containing `parameter_id`, `alias`, `description`
and nullable `unit`. This catalog lets the frontend select approved parameters
without embedding SQL bindings or parsing Markdown at runtime. Unknown profiles
or revisions return the same 404 codes as submission; unapproved/incompatible
mappings use the same 409 codes. Backend validation must also apply when callers
bypass the catalog. SQL source schema validation occurs again at execution.

### Submission and polling

Implemented `POST /api/v1/extractions` body:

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

All six fields are required; reject extra fields and parameter lists. One request
extracts one parameter. IDs resolve backend-controlled configuration. No SQL,
source identifiers, credentials, file paths, conversion rules or
ad hoc joins are accepted from the browser. The mapping revision must already
be reviewed, immutable and compatible with the selected connection.

For the first raw extraction contract, accept complete ISO local datetimes
without offsets, require `start <= end`, and include both exact instants. Do not
expand `end` to an entire minute or convert measurement timestamps to UTC.
Minute-range behavior remains a separate policy requiring an explicit contract.
Record the profile's evidenced timezone description, or mark it unspecified;
never infer it from the server/browser timezone. Reject ambiguous source time
representations rather than guessing how to convert them.
Require an explicit time through seconds; date-only inputs are invalid. Preserve
supported fractional-second precision and reject unsupported precision rather
than rounding. A range whose start equals its end requests that exact instant.
The frontend sends local datetime strings without adding `Z` or converting them
through UTC; a frontend locale change must not alter the selected range.

Validate configuration, parameter membership, mapping compatibility and window
limits before durably accepting work. Return `202 Accepted` only after committing the job and
its pinned configuration, with a `Location` header and this body:

```json
{
  "job_id": "extraction-job-id",
  "status": "queued",
  "status_url": "/api/v1/jobs/extraction-job-id"
}
```

`GET /api/v1/jobs/{job_id}` returns `job_id`, `kind: "extraction"`, `status`
and nullable `result`/`error`. Queued/running jobs have both fields null;
completed jobs have a result and no error; failed/interrupted jobs have a safe
error and no result. A completed result contains:

| Field | Meaning |
| --- | --- |
| `dataset_id`, `contract_version`, `stage` | Immutable parameter dataset reference; stage is `raw` |
| `connection_id`, `mapping_id`, `mapping_revision`, `mapping_hash` | Pinned source/mapping identity, without secrets |
| `engine`, `synthetic` | `sqlserver`/false for production; `sqlite`/true for the local demo |
| `parameter_id`, `alias`, `unit` | The requested measurement and nullable documented unit |
| `requested_range` | Exact inclusive `start` and `end` echoed from the request |
| `coverage` | `first_datetime`, `last_datetime`, `row_count`, `non_null_count`, `null_count` |
| `quality_summary` | Observed/null/source-flag counts; no invented cleaning classifications |
| `preview` | Bounded `columns` and `rows`, plus `limit` and `truncated` |

The stored wide table has `datetime` plus just the requested alias. For `A1_Qin`,
preview columns are `["datetime", "A1_Qin"]`; rows use those names and JSON
`null` for a source NULL. Counts cover the full artifact, never just the preview.
Do not infer missing expected samples or a coverage percentage without an
evidenced sampling cadence. `truncated` describes the preview only; extraction
must not silently truncate its persisted dataset. Preview limits are backend
controlled. Cleaning consumes the full dataset reference, not preview rows.
Do not expose storage paths or connection details. A failed or interrupted job
has no consumable dataset result and exposes only a stable safe error code.
Unknown job IDs return `404 job_not_found`.
Malformed UUID job IDs use `422 invalid_request`. Polling a completed job checks
the persisted artifacts; missing or corrupt files use `503 dataset_artifact_unavailable`.
See [backend setup](../backend/README.md#single-parameter-extraction) for configuring
the unapproved 30-sensor example mapping. No mapping is active by default.

### Repeated frontend requests and cleaning handoff

1. Select one connection, mapping revision and datetime range, then choose
   parameters from the catalog. Pin those settings for the preparation session.
2. For each selected parameter, submit the same range to `POST /extractions`,
   changing only `parameter_id`. For example, request `A1_Qin`, then
   `A1_COD_in`, then `A1_A_DO`. Use bounded frontend concurrency rather than
   submitting every available sensor simultaneously without limits.
3. Track each job and its resulting dataset separately. Reuse an existing
   completed dataset ID when the user chooses that frozen result again. A new
   POST creates a new extraction; it is not an automatic cache lookup. Key UI
   state by connection, mapping revision, parameter and exact range. When a
   selection changes, disregard stale responses for the earlier selection.
4. Show failures and actual coverage per parameter. Retrying one failed request
   does not discard the successful datasets. A cancelled browser request does
   not imply that the backend job was cancelled.
5. Submit the explicitly selected completed dataset IDs for backend assembly,
   then use the resulting raw `dataset_id` in `POST /cleaning-runs` with the
   reviewed cleaning-rule revision. A single-parameter dataset is already a
   valid wide dataset; it can go directly to cleaning if the rule's input and
   history requirements are satisfied.

### Assemble extracted parameters — implemented

`POST /api/v1/raw-datasets` body:

```json
{
  "dataset_ids": [
    "00000000-0000-0000-0000-000000000001",
    "00000000-0000-0000-0000-000000000002",
    "00000000-0000-0000-0000-000000000003"
  ]
}
```

Replace these illustrative UUIDs with completed extraction dataset IDs.
Require 1–30 unique UUID dataset IDs identifying completed raw extractions, each
containing one distinct parameter. Reject extra fields. All parents must have
the same connection and pinned source identity, engine/synthetic status, mapping
ID/revision/hash, extraction policy and requested range; actual source coverage
may differ. Reject mixed ranges instead of
silently intersecting, expanding or cropping them. Duplicate parameters are
ambiguous even when their dataset IDs differ, so reject them.

Return the shared `202` job envelope with a `Location` header; polling uses
`kind: "raw_dataset_assembly"`. On completion, the result includes a new raw
`dataset_id`, ordered parent IDs/checksums, pinned source/range metadata,
ordered aliases/units, row count, per-parameter coverage/quality and bounded
preview. Assemble on the sorted union of exact timestamps. Preserve the
caller-specified parameter order, distinguish source NULLs from absent rows
through masks, and keep original parameter artifacts and record IDs intact.
No database requery, filling, resampling or cleaning occurs during assembly.

Only explicitly submitted completed parents participate; assembly cannot
silently omit a selected parameter whose extraction failed. Implemented errors are
`404 dataset_not_found`, `409 dataset_not_ready`, `409 dataset_stage_invalid`,
`409 dataset_inputs_incompatible` and `409 duplicate_parameter`; malformed
lists use `422 invalid_request`. A missing/corrupt parent artifact uses
`503 dataset_artifact_unavailable`. An assembled dataset cannot be used as a
single-parameter parent (`409 dataset_stage_invalid`).

Submission also uses `503 raw_dataset_worker_unavailable`, `raw_dataset_queue_full`
or `job_storage_unavailable` when the local worker/queue cannot accept work.
Publication, corruption and resource-limit failures after acceptance appear as
safe job errors with no result. Worker codes include `artifact_write_failed`,
`dataset_artifact_unavailable`, `raw_dataset_resource_limit_exceeded` and
`raw_dataset_assembly_interrupted`; unexpected failures use `internal_error`.

`features/raw_datasets/handler.py` validates the request and returns the typed
accepted response. Its service validates parent compatibility through repository
protocols before durable acceptance and revalidates pinned parents at execution.
The repositories own extraction lookup, SQLite jobs and artifact I/O. Shared
polling lives in `features/jobs/`; `utils/job_worker.py` supplies the same lease,
recovery and safe-error loop to extraction and assembly workers.

The result contains `dataset_id`, `contract_version: "1"`, `stage: "raw"`,
`connection_id`, `engine`, `synthetic`, mapping ID/revision/hash, requested range,
`policy_version: "raw-union-v1"`, `row_count`, ordered `parents` and `parameters`,
and `preview`. Each parent includes `dataset_id`, `manifest_checksum` and
`extracted_at`. Each parameter includes ID, alias, nullable unit, original coverage
and quality summary plus `absent_row_count` relative to the union. Preview limits
do not truncate artifacts. Source NULL and absent cells both display JSON null;
the aligned `quality.csv` distinguishes `observed`, `source_null` and `absent`.
Masks describe provenance, not validated cleaning quality.

Assembly has a separate durable queue, lease and artifact directory under
`<extraction_root>/raw-datasets/`, reusing the configured extraction row, byte,
deadline, preview and queue limits. One extraction and one assembly can execute
concurrently; limits apply to each queue/bundle independently. No extraction
metadata migration or new dependency is required. Parents remain immutable.
The Preparation UI extracts selected parameters sequentially for a pinned source,
mapping and inclusive local range, then submits their completed dataset IDs in
catalog order. React Query polls extraction and assembly jobs every second until
a terminal state; polling errors offer a status retry without a new POST. Failed
steps can be retried while retaining completed parents. Zustand stores session-only
workflow references and the completed assembly dataset ID for the future cleaning
step; full measurements and masks remain on the backend. Cleaning execution is
not connected yet. Navigation pauses polling and returning resumes tracking;
reload recovery is not implemented. Clearing preparation does not cancel backend jobs.

Repeated extractions may observe source changes even with identical ranges.
Record each parent's extraction time and consistency limitations; the assembled
dataset does not claim a common database snapshot. Additional history needed
by cleaning, such as previous-day statistics, needs separately identified context
datasets under the cleaning contract. Never silently extend the user's output
range. The cleaning service validates context and required co-measurements before
execution; a successful extraction alone does not establish cleaning eligibility.

### Execution and data boundaries

The current extraction implementation uses a single local thread, SQLite
metadata/ownership lease and immutable CSV/JSONL/JSON artifacts. No external queue
or scientific dependencies are required. Default limits are 31 days, 100,000 rows,
50 MB, a 120-second processing deadline, ten-second query timeout, 20 preview rows
and 100 pending jobs. Login is bounded to five seconds; deadline checks occur
between blocking calls, so a running driver call can last until its own timeout.
SQLite demo extraction is supported for the generated version-1 synthetic fixture
only. The reader opens with `mode=ro`, validates the synthetic manifest/schema
and uses exact microsecond-normalized local timestamps for inclusive filtering.
The separate demo mapping explicitly adapts its anoxic `DO` columns and `dbo`
namespace. Arbitrary SQLite plant databases and SQLite output writes remain out
of scope. See [demo setup and smoke test](../backend/README.md#test-extraction-with-the-local-demo-database).

Raw records preserve IDs and exact numeric/date/time text. JSON previews convert
decimals to approximate floating-point displays; cleaning must use the stored
exact-value artifact. Source quality-flag columns are not yet mapped; manifests
explicitly record them as unconfigured. This does not certify quality or
cleaning eligibility. Date/time precision above microseconds is rejected safely.

- Add `features/extractions/` with handler, schemas, service, repository protocols
  and source adapter. Register through `routes/v1.py` and wire in `main.py`.
  Shared error handlers continue to own HTTP translation.
- The service pins the mapping and extraction policy, creates the job, and
  coordinates source reads and immutable output publication. Source, job,
  mapping and artifact repositories have separate capabilities. Shared dataset
  contracts must not depend on FastAPI, SQL drivers or plant identifiers.
- Extraction runs outside the HTTP request lifecycle with one active local job.
  Persist `queued -> running -> completed | failed | interrupted`. A separate
  SQLite exclusive ownership lease prevents a second app process from claiming
  or reconciling the active worker's jobs. Only after acquiring ownership does
  restart recovery mark abandoned running jobs interrupted and resume queued jobs.
- Open a new short-lived source connection per execution. Discover/validate the
  selected parameter's schema, table, value/record-ID/date/time columns. Quote
  identifiers safely, parameterize range values, stream bounded batches, and
  close resources on every path.
  Configure query timeout, total duration, row/byte limits and preview limits on
  the backend. Exceeding a limit fails the job without publishing truncated data.
- Preserve `DATA_ID`, original date/time fields, raw values and source-NULL
  provenance alongside the wide dataset. Additional source quality-flag mappings
  remain future work. Assemble
  `datetime` from `DATA_DATE` and `DATA_TIME`. Keep A1/A2 separate and apply no
  filling, rounding, resampling, averaging or unit conversion in the first slice.
- Store one parameter in timestamp order without creating a synthetic time grid.
  Assembly uses the union policy above, with source NULLs distinguished from
  absent source rows. Reject duplicate timestamps for the parameter until a
  reviewed, versioned resolution policy exists. Preserve failed-read diagnostics safely;
  never silently skip malformed timestamps or missing mapped columns.
- Publish artifacts and manifest with checksums before marking the job completed.
  Record connection ID/engine, mapping/policy versions, source record lineage,
  requested/actual ranges, extraction time, counts and quality provenance.
  A frozen artifact is reproducible input; rerunning a query is not guaranteed
  to reproduce mutable source tables. Record source consistency guarantees and
  limitations without claiming a cross-table snapshot that was not established.
- Ranges with no source rows produce a proposed `no_source_data` failure. A partially populated
  range may complete with explicit per-alias coverage; it does not certify
  cleaning or forecasting eligibility. Repeated submissions create distinct jobs
  and dataset versions; extraction idempotency is deferred.

### Implemented errors and verification

Keep the shared `{"error":{"code":"..."}}` HTTP envelope. Submission
errors are `422 invalid_request` (including reversed ranges),
`404 connection_profile_not_found`, `mapping_revision_not_found` or
`parameter_not_found`,
`409 mapping_not_approved`, `mapping_connection_mismatch` or `mapping_revision_conflict`,
`422 extraction_range_limit_exceeded`, and `503 job_storage_unavailable`,
`extraction_worker_unavailable` or `extraction_queue_full`.
After acceptance, source/driver errors appear as safe job failure codes;
polling a failed job still returns HTTP 200. Worker codes include
`source_schema_invalid`, `source_timestamp_invalid`, `source_value_invalid`,
`duplicate_timestamps`, `no_source_data`, `extraction_resource_limit_exceeded`,
`artifact_write_failed`, `connection_configuration_changed` and `internal_error`.
Recovery uses `extraction_interrupted`. Never return raw driver exception text.

Tests cover request/catalog/error contracts, exact inclusive query parameters,
precision rejection, source NULLs, decimal artifact round trips, A1/A2 separation,
duplicate/empty/invalid data, limits, source resource cleanup, publication/corruption
failures, queued restart, interrupted recovery, immutable mapping revisions and
exclusive worker ownership. Run `make -C backend check`; manual examples are in
`backend/http/extractions.http`. A separate live SQL Server acceptance check must
compare an unchanged small range with the sibling extractor's counts, bounds and
values. Fake-driver and synthetic tests cannot establish live SQL Server acceptance.

Assembly regression tests cover different actual coverage, absent rows/source NULLs,
duplicate parameters, failed parents, incompatible source/mapping/policy/ranges,
preserved parent lineage, restart recovery, worker ownership, corruption and
publication/output-limit failures. Cleaning remains unimplemented.

Cleaning, derived-table saves, ML, frontend changes and sibling-repository edits
remain outside this extraction implementation slice. Domain-dependent choices
above need evidence or review before they become executable policies.

## Workflow rules

- Configure approved plant mappings, forecast tasks, cleaning rules and output
  destinations on the backend for the first release. Use stable IDs or revisions
  to identify them. Keep credentials in backend-controlled storage and redact
  responses and errors. Read measurements through the approved mapping with
  validated identifiers and parameterized range values. Plant source tables are
  read only.
- Preserve wide sensor aliases, units, quality masks and local timestamps.
  Keep dataset artifacts immutable and link each derived dataset to its inputs.
  Job results include bounded previews for review. Use JSON `null` for missing
  values and undefined metrics.
- Split chronologically. Exclude origins whose targets cross split boundaries,
  and reject splits with insufficient usable samples. Horizon is the time from
  origin to target. Forecast frequency is the interval between origins. Fit
  learned preprocessing on the training partition and use only features
  available at each origin.
- Compare trained models with persistence on common evaluation timestamps and
  report R², RMSE, MAE and coverage by split. Rank candidates on validation
  results. Keep the recommendation and the user's selection distinct.
- For the first release, training produces held-out forecasts for each
  candidate. Selection identifies the immutable prediction dataset eligible
  for saving, with origin and target timestamps, unit and model/run lineage.
  Future inference on new inputs is deferred.

## Database save outputs

Use the same save endpoint for both user-reviewed outputs.

| Save kind            | Source ID      | What to persist                                                                                                               |
| -------------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `cleaned_dataset`    | `dataset_id`   | Wide cleaned measurements, source and cleaning-rule lineage, and aligned quality masks or durable references to them.         |
| `selected_model_run` | `selection_id` | The selected fitted model, its training and evaluation record, and its held-out prediction rows, linked by model and run IDs. |

The backend resolves the model and prediction dataset from the saved selection.
The training record identifies the input cleaned dataset, algorithm and settings,
feature and target aliases, split boundaries, horizon, forecast frequency, and
validation and test metrics. Prediction rows preserve origin and target times,
predicted values, observed values where available, and the target unit. The
selected model can be the recommended candidate or another candidate chosen by
the user.

Proposed storage for the fitted model is a durable artifact reference and
checksum in the database record. Whether to store the serialized model itself
in SQL Server remains open.

Check destination schema and conflict rules before writing. Confirm how
single-target predictions map to the existing six-target output format. The
save receipt reports the destination, saved record IDs, row counts and
checksums. Mark the selected-model save complete only after the linked run
record and prediction rows are committed and the model artifact is retrievable.
A failed save leaves its source artifacts available. Retrying the same request
with the same idempotency key returns the original operation.

## Shared job contract

Long-running operations return `202 Accepted` with `job_id` and a status URL.
The frontend polls until the job reaches `completed`, `failed` or
`interrupted`. A completed job exposes verified outputs, including the dataset
ID or save receipt as applicable. A failed job returns a stable error code and
optional field details that the frontend can translate.

See [DATA_CONTRACT.md](DATA_CONTRACT.md) for data and output compatibility,
[ML_PIPELINE.md](ML_PIPELINE.md) for split and evaluation rules, and
[ARCHITECTURE.md](ARCHITECTURE.md) for service boundaries.
