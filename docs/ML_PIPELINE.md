# ML pipeline guideline

## Purpose

Train and compare user-selected models using a cleaned wide dataset and the
prediction tasks in
[Sensor_Configurations.xlsx](../../ao-mbr-data-pipeline/Sensor_Configurations.xlsx).
The UI collects settings; the backend validates them and dispatches work to the
ML training microservice. Reusable ML logic stays independent of SQL and HTTP.

## Workbook tasks and features

See [Sensor configuration and prediction inputs](SENSOR_TRAINING_STRATEGY.md)
for the workbook's sensor details, complete checked-input matrix and green
target markings as recorded.

Use Sheet1 G29:L29 for task headings and G30:L59 for checkmarked feature mappings.
Preserve workbook aliases and units as described in [DOMAIN.md](DOMAIN.md).

| Prediction task | Target alias |
| --- | --- |
| Eff NH3-N | Eff_NH4_N |
| Eff NO3-N | Eff_NO3_N |
| A1 CH3OH Flow | A1_FQ_CH3OH |
| A2 CH3OH Flow | A2_FQ_CH3OH |
| A1 Aeration Flow | A1_Q_air |
| A2 Aeration Flow | A2_Q_air |

Retain the prior training code's explicit mappings: the Eff NH3-N heading maps
to Eff_NH4_N, and airflow targets follow the A1/A2 headings despite inconsistent
green workbook marks. Do not infer targets from cell colors alone.

Feature checkmarks are the starting configuration. Record any approved preparation
mapping, unavailable inputs or feature changes; do not silently invent replacements.
A checked target may supply past observations, never its future value.

## User-selected training settings

| Setting | Meaning and validation |
| --- | --- |
| Dataset and task | Choose the cleaned dataset, date range and workbook prediction task |
| Forecast horizon | How far ahead to predict from each origin; must be positive |
| Forecast frequency | Time between forecast origins; must be positive |
| Train percentage | Earliest portion used to fit models and learned preprocessing |
| Validation percentage | Following portion used for tuning, early stopping and recommendations |
| Test percentage | Latest portion reserved for final evaluation |
| Algorithms | Choose one or more: Ridge, Random Forest, XGBoost, LSTM |
| Metrics | Always calculate R², RMSE and MAE; users may select additional supported metrics |

All three split percentages must be greater than zero and total 100%.
For example, 70%/15%/15% is a possible user choice, not a fixed default.

Horizon and frequency are independent: a 60-minute horizon with a 10-minute
frequency means predicting the value 60 minutes ahead at origins 10 minutes apart.
Frequency does not change the sensor sampling interval or automatically schedule
background execution. Validate both settings against the dataset time grid and
available history; do not silently round them.

Lookback/sequence length and model-specific parameters can be exposed as further
settings. Record any defaults explicitly. Do not reuse the old repository's fixed
dates, horizon, frequency or model list as mandatory platform settings.

## Chronological splitting

1. Sort eligible forecast origins by time within the selected dataset range.
2. Convert the chosen percentages into consecutive train, validation and test
   portions. Record the rounding rule and exact time boundaries.
3. Remove examples whose future target crosses into the next portion.
4. Recheck usable counts after lookback, missing-data and quality exclusions.
   Reject settings that leave insufficient data and explain what needs changing.

Never shuffle time-series rows. Show requested percentages and actual retained
counts/date ranges, since boundary exclusions can change the final proportions.
Earlier observed history can support later forecast windows when it would already
have been available at the origin.

## Training and evaluation

- Preserve the dataset and masks from [DATA_CONTRACT.md](DATA_CONTRACT.md).
- Fit scaling, learned imputation and other learned transformations on training
  data only. Cleaning rules remain those supplied by the user.
- Build features using information available at each forecast origin.
- Train only the selected algorithms. Keep a persistence baseline for comparison,
  separate from the selectable algorithm list.
- Use the same task, horizon, split boundaries and common evaluation timestamps
  when comparing models; report excluded samples and coverage.
- Use validation data for tuning and recommendations. Keep test data out of
  feature selection, tuning, early stopping and model ranking.
- LSTM uses ordered sequences; record its framework, lookback and preprocessing.
  Other models must have documented features using the same available information.

## Results, suggestions and model selection

Always report R², RMSE and MAE for trained models and the baseline where evaluable.
R² is dimensionless; RMSE and MAE use the target's unit. Mark R² undefined for
constant targets or insufficient observations rather than presenting a misleading
score. Show sample counts and time periods alongside metrics and plots.

A recommendation uses a declared validation metric: lower RMSE/MAE or higher R².
Record the ranking metric and tie rule before comparing models; do not rank by
undefined scores. The user can choose another compatible model after reviewing
results. Recommended, user-selected and active model states remain distinct.

The UI shows metrics, observed-versus-predicted charts and training outcomes.
After selection, the user can generate/review predictions and explicitly save the
selected model's prediction dataset through backend persistence. Keep origin,
target time, target alias, units and model/run references available.

## Saved run and verification

Save the dataset/workbook references, feature mappings, user settings, requested
percentages, actual split boundaries/counts, preprocessing, model artifacts,
metrics, predictions and user selection. Preserve masks and code/dependency
versions so the run can be traced and repeated.

Verify percentage validation, horizon/frequency handling, chronological boundaries,
training-only fitting, quality-mask handling and artifact reload. Test each
algorithm selection independently; unselected models must not run.
