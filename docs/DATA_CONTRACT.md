# Data contract: initial guideline

## Dataset format

Use a wide table: one timestamp column and one column per sensor.

```csv
datetime,A1_Qin,A1_COD_in,Q_A1_air
2026-04-01 10:00:00,3.5,42.0,1.2
2026-04-01 10:01:00,3.6,,1.3
```

These values are illustrative.

- Preserve existing sensor aliases and workbook mappings.
- Combine `DATA_DATE` and `DATA_TIME` when reading raw tables;
  keep `DATA_ID` as the source record identifier.
- Preserve local timestamps and the previous workflow's inclusive date ranges.
  Raw queries include the end instant; minute-range queries include the end minute.
- Use `datetime` for extracted/cleaned wide datasets and `target_time` for
  saved prediction tables.
- Keep readings numeric; missing values are blank in CSV and NULL in SQL.
- Prepared training data must have unique, sorted timestamps and sensor columns.
- Do not silently change units, rename measurements, or combine process sections.

## What each stage passes forward

The implemented extraction API reads one configured parameter per request using an
inclusive local datetime range. Its immutable raw dataset is a wide table with
`datetime` and that parameter's alias, plus source record lineage, mapping revision,
requested/actual coverage and quality metadata. The frontend repeats the request
for other parameters without supplying source SQL or bindings.

For future multi-parameter cleaning, the implemented backend assembly combines selected parameter
datasets with the same connection, mapping revision, extraction policy and
requested range. Use the sorted union of exact timestamps and preserve parameter
order; distinguish source NULL readings from absent source rows through masks.
Retain every parent ID/checksum and extraction time. Assembly does not fill,
resample, requery or combine section measurements. Source reads performed at
different times do not establish one shared database snapshot.
See [the extraction API plan](API_ENDPOINTS.md#next-endpoint--extract-one-configured-parameter)
for implemented submission/polling and the proposed cleaning handoff. Raw artifacts
currently use exact-value CSV, typed raw-record JSONL and a checksum manifest.
Source NULL provenance is preserved; additional source quality flags are not yet
configured. Assembly writes exact numeric text to `data.csv`, with aligned
`quality.csv` cells labeled `observed`, `source_null` or `absent`. These labels
describe provenance, not cleaning validity or sensor health. Its manifest pins
ordered parent IDs, manifest checksums, extraction times and policies; source
record IDs remain in the unchanged parent artifacts. JSON decimal previews are
approximate and must not replace artifacts.

| Stage | Output |
| --- | --- |
| Extraction | Wide sensor dataset and source/date-range information |
| Cleaning | New cleaned dataset, quality masks and a summary of changes |
| Training | Models, settings, evaluation metrics and prediction results |
| Model selection | User-selected model reference |
| Saving predictions | Selected model's predictions with timestamps and target columns |

Preserve raw data separately from cleaned data. Keep filled, repaired and observed
values distinguishable through masks. Upstream Word-procedure correction and
downstream sibling-style preparation are separate dataset stages. Preserve
upstream quality through downstream transformations; the existing sibling loader
does not consume upstream masks. See the proposed
[cleaning service guide](DATA_CLEANING_SERVICE.md) before using these outputs for ML.
For downstream compatibility exports, retain the
reference bundle: `data_filled.csv`, `data_filled_mask.csv`,
`data_sensor_fault_mask.csv`, `data_short_error_replacement_mask.csv` and
`data_synchronized_corrupt_mask.csv`. Preserve their existing alignment rules;
the synchronized-corrupt mask can include timestamps removed from cleaned data.

## Database outputs

- Cleaned data follows the existing `dbo.CleanedSensorData` wide-table format.
- Predictions follow the existing `dbo.ForecastPredictions` wide-table format.
- These are reference defaults; confirm actual destinations before implementation.
- Cleaned imports currently reject existing timestamps; prediction imports update
  matching target times and insert new ones. Keep save behavior explicit.
- Keep source, cleaning settings, model/run references and masks alongside the
  dataset without forcing extra columns into existing tables.
- Saving one selected model needs an adapter: the prior forecast importer expects
  all six target selections.

## Details to add later

The supplied Word principles are reviewed in
[DATA_CLEANING_SERVICE.md](DATA_CLEANING_SERVICE.md); executable rule choices and
the downstream preparation policy still need confirmation. Confirm exact
target mappings, destination schemas and training settings during implementation.
Fit learned transformations on training data only and preserve quality information
for evaluation. See [ML_PIPELINE.md](ML_PIPELINE.md) for ML guidance and
[DATA_INTEGRATION.md](DATA_INTEGRATION.md) for the workflow.
