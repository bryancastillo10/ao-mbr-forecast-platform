# Backend API endpoint plan

## Required endpoints

| Method and path (relative to `/api/v1`)      | Request                                                                                                           | Result                                                                                                                                                           |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /connections`                          | Backend-configured `connection_id`. Omit it to use the default profile.                                           | Test connectivity and required source-read permissions. Return the profile ID and check results. |
| `POST /extractions`                          | `connection_id`, approved plant-mapping revision, inclusive local start and end                                   | Queue extraction. Return a raw dataset ID, coverage, quality summary and a small preview through the job result.                                                 |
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

Implemented in FastAPI. The other workbench routes in this plan are proposed.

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
This is a connection probe only, not SQLite extraction or persistence support,
and cannot establish SQL Server connectivity. The standalone `make demo-db`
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

## Next endpoint — extract a raw dataset

Planning baseline for backend issue #6 (M4), with data integration under #3
(M2). This endpoint and the job/storage capabilities below are not implemented.
The existing SQLite demo supports connection probing only; it is not yet an
extraction adapter. SQL Server remains the first production extraction target.

### Submission and polling

Proposed `POST /api/v1/extractions` body:

```json
{
  "connection_id": "plant-source",
  "mapping_id": "plant-sensors",
  "mapping_revision": "1",
  "start": "2026-04-01T00:00:00",
  "end": "2026-04-02T00:00:00"
}
```

All five fields are required; reject extra fields. IDs resolve backend-controlled
configuration. No SQL, identifiers, credentials, file paths, conversion rules or
ad hoc joins are accepted from the browser. The mapping revision must already
be reviewed, immutable and compatible with the selected connection.

For the first raw extraction contract, accept complete ISO local datetimes
without offsets, require `start <= end`, and include both exact instants. Do not
expand `end` to an entire minute or convert measurement timestamps to UTC.
Minute-range behavior remains a separate policy requiring an explicit contract.
Record the profile's evidenced timezone description, or mark it unspecified;
never infer it from the server/browser timezone. Reject ambiguous source time
representations rather than guessing how to convert them.

Validate configuration, mapping compatibility and configured window limits before
durably accepting work. Return `202 Accepted` only after committing the job and
its pinned configuration, with a `Location` header and this proposed body:

```json
{
  "job_id": "extraction-job-id",
  "status": "queued",
  "status_url": "/api/v1/jobs/extraction-job-id"
}
```

`GET /api/v1/jobs/{job_id}` returns `job_id`, `kind: "extraction"`, `status`
and a nullable `result`/`error`. A completed result contains `dataset_id`,
contract version, pinned mapping revision/hash, requested range, actual first/last
timestamps, per-alias coverage, quality counts and a bounded wide-table preview.
Include ordered alias/unit metadata; use JSON `null` for missing readings.
Do not expose storage paths or connection details. A failed or interrupted job
has no consumable dataset result and exposes only a stable safe error code.
Unknown job IDs return `404 job_not_found`.

### Execution and data boundaries

- Add `features/extractions/` with handler, schemas, service, repository protocols
  and source adapter. Register through `routes/v1.py` and wire in `main.py`.
  Shared error handlers continue to own HTTP translation.
- The service pins the mapping and extraction policy, creates the job, and
  coordinates source reads and immutable output publication. Source, job,
  mapping and artifact repositories have separate capabilities. Shared dataset
  contracts must not depend on FastAPI, SQL drivers or plant identifiers.
- Run extraction outside the HTTP request lifecycle with bounded local worker
  concurrency. Persist `queued -> running -> completed | failed | interrupted`.
  Specify job claiming and restart reconciliation before implementation; an
  untracked FastAPI background task is insufficient for this durable contract.
- Open a new short-lived source connection per execution. Discover/validate all
  mapped schema, table and column identifiers, quote them safely, parameterize
  range values, stream bounded batches, and close resources on every path.
  Configure query timeout, total duration, row/byte limits and preview limits on
  the backend. Exceeding a limit fails the job without publishing truncated data.
- Preserve `DATA_ID`, original date/time fields, raw values and source quality
  flags in the raw artifact/provenance alongside the wide dataset. Assemble
  `datetime` from `DATA_DATE` and `DATA_TIME`. Keep A1/A2 separate and apply no
  filling, rounding, resampling, averaging or unit conversion in the first slice.
- Proposed wide-table policy: sorted union of exact source timestamps, with
  missing readings distinguished from an absent source row through quality
  metadata. Reject duplicate timestamps within a mapped source until a reviewed,
  versioned resolution policy exists. Preserve failed-read diagnostics safely;
  never silently skip malformed timestamps or missing mapped columns.
- Publish artifacts and manifest with checksums before marking the job completed.
  Record connection ID/engine, mapping/policy versions, source record lineage,
  requested/actual ranges, extraction time, counts and quality provenance.
  A frozen artifact is reproducible input; rerunning a query is not guaranteed
  to reproduce mutable source tables. Record source consistency guarantees and
  limitations without claiming a cross-table snapshot that was not established.
- Empty ranges produce a proposed `no_source_data` failure. A partially populated
  range may complete with explicit per-alias coverage; it does not certify
  cleaning or forecasting eligibility. Repeated submissions create distinct jobs
  and dataset versions; extraction idempotency is deferred.

### Proposed errors and implementation sequence

Keep the shared `{"error":{"code":"..."}}` HTTP envelope. Proposed submission
errors are `422 invalid_request` (including reversed ranges),
`404 connection_profile_not_found` or `mapping_revision_not_found`,
`409 mapping_not_approved` or `mapping_connection_mismatch`,
`422 extraction_range_limit_exceeded`, and `503 job_storage_unavailable`.
Reject a probe-only engine with `422 extraction_engine_unsupported`.
After acceptance, source/driver errors appear as safe job failure codes;
polling a failed job still returns HTTP 200. Add codes for invalid source schema,
invalid timestamps, duplicate timestamps, resource limits and artifact failures
when defining the executable schemas. Never return raw driver exception text.

1. Define versioned mapping and dataset/job contracts. Resolve source timestamp
   types/precision and timezone evidence, duplicate/alignment policy, limits and
   source consistency semantics. The demo registry is a compatibility reference,
   not an approved production mapping; retain its documented alias differences.
2. Select and validate metadata persistence, artifact format and local worker
   claiming/recovery. SQLite metadata and Parquet/JSON remain proposals in
   [TECH_STACK.md](TECH_STACK.md), not dependencies already selected by this plan.
3. Implement the SQL Server reader and pure wide-table assembly behind protocols,
   then durable orchestration, submission and polling. A demo extraction adapter
   can follow explicitly for offline integration; do not disguise it as SQL Server.
4. Verify strict HTTP validation, safe errors, pinned revisions, exact inclusive
   boundaries and timestamp precision, NULL versus absent readings, aliases/units,
   A1/A2 separation, duplicates, empty/partial ranges, limits and resource cleanup.
   Test artifact round trips/checksums, publication failures and job recovery.
5. Run `make -C backend check`, add manual `.http` examples, and update implemented
   contracts. Separately compare an unchanged small SQL Server range with the
   sibling extractor's counts, bounds and values. Fake-driver/demo tests cannot
   establish live SQL Server acceptance.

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
