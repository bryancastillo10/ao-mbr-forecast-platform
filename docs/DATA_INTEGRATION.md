# Data integration: initial guideline

## Goal

Reproduce the example SQL Server workflow already tested with
`ao-mbr-data-pipeline`, then expose it through the workbench. Support this first
case before generalizing to other database formats.

The previous repository is the implementation reference, not a runtime dependency.
The other computer's database has not been reverified during this planning task.

## Basic workflow

1. **Connect:** the user enters database details; the backend tests access.
2. **Identify:** load the existing sensor configuration and workbook aliases,
   then verify the required tables, columns and timestamps.
3. **Extract:** the user selects a date range; the backend reads the measurements
   using the previous workflow's inclusive range behavior. The implemented API
   accepts one approved parameter alias per request, so the frontend can reuse
   the same range for each selected measurement and retry failures independently.
   Backend assembly of completed parameter datasets is implemented before planned multi-parameter
   cleaning; retain parent lineage and distinguish source NULLs from absent rows.
   See [the endpoint plan](API_ENDPOINTS.md#next-endpoint--extract-one-configured-parameter).
4. **Clean:** apply the supplied Word-document procedure as upstream Stage A,
   returning a cleaned dataset, masks and a change summary. Sibling-style
   forecasting preparation is a separate downstream Stage B; see
   [DATA_CLEANING_SERVICE.md](DATA_CLEANING_SERVICE.md) for the proposed handoff
   and unresolved rule semantics.
5. **Review and save:** the user reviews the cleaned data and saves it to a
   designated database table.
6. **Train and compare:** the ML service uses the chosen dataset, time-series
   settings and selected models; the UI shows results and suggestions.
7. **Select and save predictions:** the user selects a model, reviews its
   predictions and saves the prediction dataset.

Use the formats in [DATA_CONTRACT.md](DATA_CONTRACT.md) throughout this workflow.

## Development rules

- Start with existing source bindings and aliases rather than new universal names.
- Keep connection settings configurable and database credentials on the backend.
- Keep original measurement tables read only; save derived data to output tables.
- Preserve local timestamps, units, raw values and quality masks.
- Keep SQL/table bindings outside cleaning and ML logic.
- Validate selected tables/columns and parameterize date-range values.
- Do not invent cleaning thresholds, fill rules or section-combination rules.
- Keep statistical fitting limited to training data; do not introduce future-data
  leakage when reusing earlier preprocessing.
- Make save destinations and duplicate/update behavior clear to the user.
- Add detailed service and database contracts as the relevant feature is implemented.

## Where to look in the previous repository

| Files under ao-mbr-data-pipeline | Purpose |
| --- | --- |
| config/sensors.py and config/common.py | Source mappings and timestamp configuration |
| src/etl/extractor.py | Raw date-range extraction |
| src/sensor_aliases.py | Workbook aliases |
| src/cleaning.py and src/prepared_data.py | Wide dataset preparation and mask exports |
| src/training/source.py | Training dataset and mask loading |
| src/etl/csv_loader.py and src/etl/forecast_loader.py | Cleaned-data and prediction saves |

Consult these files when implementing the corresponding task. Preserve tested
behavior unless a requested change requires an explicit adjustment.

## First verification

On the computer with database access, compare a small unchanged date range with
the previous workflow: row counts, first/last timestamps, aliases and values.
Then verify cleaning outputs/masks and database saves separately.

Cleaning principles have been supplied; executable rule details remain open in
[DATA_CLEANING_SERVICE.md](DATA_CLEANING_SERVICE.md). Target-name differences and
output-table details still need resolution during their implementation tasks.
