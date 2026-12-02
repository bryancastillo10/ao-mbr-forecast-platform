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

| Stage | Output |
| --- | --- |
| Extraction | Wide sensor dataset and source/date-range information |
| Cleaning | New cleaned dataset, quality masks and a summary of changes |
| Training | Models, settings, evaluation metrics and prediction results |
| Model selection | User-selected model reference |
| Saving predictions | Selected model's predictions with timestamps and target columns |

Preserve raw data separately from cleaned data. Keep filled, repaired and observed
values distinguishable through masks. For compatibility exports, retain the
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

The user will supply cleaning rules and preprocessing requirements. Confirm exact
target mappings, destination schemas and training settings during implementation.
Fit learned transformations on training data only and preserve quality information
for evaluation. See [ML_PIPELINE.md](ML_PIPELINE.md) for ML guidance and
[DATA_INTEGRATION.md](DATA_INTEGRATION.md) for the workflow.
