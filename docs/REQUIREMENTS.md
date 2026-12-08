# MVP requirements: brief scope

Build a local AO-MBR workbench for engineers to prepare sensor data, train models,
compare results and save predictions. Start with the database and workbook formats
already used by `ao-mbr-data-pipeline`.

## Main workflow

1. Configure and test a SQL Server connection.
2. Identify sensor data using existing source mappings and workbook aliases.
3. Extract a user-selected date range and preview the data.
4. Apply the supplied upstream cleaning principles; review and save cleaned data.
   Keep downstream forecasting preparation separate.
5. Select a workbook prediction task, forecast horizon/frequency, chronological
   train/validation/test percentages, and one or more algorithms:
   Ridge, Random Forest, XGBoost or LSTM.
6. Train and compare results, including R², RMSE and MAE.
7. Review suggestions, select a model and save its prediction dataset.

The UI controls these tasks through backend services and dedicated cleaning/ML
microservices. Support English (`en`) and Traditional Chinese (`zh-TW`), a static
process overview, and access to saved run settings and results.

## Essential boundaries

- Preserve the tested wide dataset format, sensor aliases, units and quality masks.
- Keep original measurements read only; save derived datasets to designated tables.
- Keep database credentials on the backend.
- Use chronological splits and fit learned preprocessing on training data only.
- Keep model recommendations separate from the user's selection.
- Start locally with SQL Server. Cloud hosting, login/multi-user operation,
  additional database engines, live SCADA and equipment control are outside MVP.

## Where details belong

- [DOMAIN.md](DOMAIN.md): workbook sensors and prediction tasks.
- [DATA_INTEGRATION.md](DATA_INTEGRATION.md) and
  [DATA_CONTRACT.md](DATA_CONTRACT.md): data workflow and formats.
- [ML_PIPELINE.md](ML_PIPELINE.md): user settings, splitting and evaluation.
- [ARCHITECTURE.md](ARCHITECTURE.md): component responsibilities.
- [TECH_STACK.md](TECH_STACK.md): selected tools.

Add detailed acceptance checks to the relevant implementation issue when needed.
The supplied cleaning principles and proposed service contract are reviewed in
[DATA_CLEANING_SERVICE.md](DATA_CLEANING_SERVICE.md). Executable rule details,
downstream preparation policy and exact deployment details remain open.
