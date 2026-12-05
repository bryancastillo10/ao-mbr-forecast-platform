# Backend API endpoint plan

## Required endpoints

| Method and path (relative to `/api/v1`)      | Request                                                                                                           | Result                                                                                                                                                           |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST /connections`                          | SQL Server settings and credentials, or an existing `connection_id` to retest                                     | Test connectivity and required source-read permissions. Store a new profile after a successful test and return its redacted summary and ID.                      |
| `POST /extractions`                          | `connection_id`, approved plant-mapping revision, inclusive local start and end                                   | Queue extraction. Return a raw dataset ID, coverage, quality summary and a small preview through the job result.                                                 |
| `POST /cleaning-runs`                        | Raw `dataset_id` and approved cleaning-rule revision                                                              | Queue cleaning. Return a cleaned dataset ID, small preview, changes, mask summary and forecasting eligibility.                                                   |
| `POST /splits`                               | Cleaned `dataset_id`, task, date range, horizon, forecast frequency, lookback and chronological split percentages | Validate and record a split. Return a `split_id`, actual boundaries and usable counts after exclusions, or actionable validation errors.                         |
| `POST /experiments`                          | `split_id`, algorithms and settings, seed and validation ranking metric                                           | Queue training and evaluation. Return the experiment ID, candidate model IDs, metrics, coverage, recommendation and a bounded observed-versus-predicted preview. |
| `PUT /experiments/{experiment_id}/selection` | `model_id` from that experiment                                                                                   | Record the user's choice and return a selection ID and the selected model's held-out prediction dataset ID and preview.                                          |
| `POST /dataset-saves`                        | Save kind and source ID, approved `destination_id` and `Idempotency-Key` header                                   | Queue an explicit database save for a cleaned dataset or a selected model with its training run and predictions. Return a receipt through the job result.        |
| `GET /jobs/{job_id}`                         | Job ID from an accepted operation                                                                                 | Return status, a safe failure reason or the operation-specific result. The frontend uses this same endpoint for extraction, cleaning, training and saves.        |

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
