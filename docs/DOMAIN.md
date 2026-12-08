# AO-MBR domain guideline


## Process groups

| Group | Workbook context |
| --- | --- |
| A1 and A2 | Named sections with influent, dosing, internal recycle, anoxic, aerobic and airflow measurements |
| Anoxic tank / 缺氧槽 | Alias segment A: pH, ORP, DO and MLSS |
| Aerobic tank / 好氧槽 | Alias segment O: pH, ORP, DO and MLSS |
| Effluent / 放流水 | Shared workbook records Eff_NH4_N and Eff_NO3_N |

The workbook contains A1/A2 data, not B1/B2 mappings. It does not define membrane
pressure, permeate flow, complete plant topology or sampling cadence. Add those
only when supplied. Do not duplicate effluent measurements across sections or
combine A1/A2 values without an explicit reviewed rule.

## Workbook sensor registry

Units below reproduce column C. The two aliases on each paired row remain
separate measurements. Source table/column bindings and full tags are in A:B
and E of the workbook.

| Measurement | Preferred aliases | Workbook unit | Sheet1 rows |
| --- | --- | --- | --- |
| Influent flow / 進流水流量 | A1_Qin, A2_Qin | m3/hour | 30–31 |
| Influent COD / 進流水化學需氧量 | A1_COD_in, A2_COD_in | mg/L | 32, 35 |
| Methanol dosing flow / 甲醇加藥流量 | A1_FQ_CH3OH, A2_FQ_CH3OH | m3/hour | 33, 37 |
| Internal recycle flow / 內迴流流量 | A1_Q_r1, A2_Q_r1 | m3/hour | 34, 36 |
| Influent NH3-N / 進流水氨氮 | A1_NH3_N, A2_NH3_N | mg-N/L | 38–39 |
| Anoxic pH / 缺氧槽酸鹼值 | A1_A_PH, A2_A_PH | Blank in workbook | 40, 44 |
| Anoxic ORP / 缺氧槽氧化還原電位 | A1_A_ORP, A2_A_ORP | mV | 41, 45 |
| Anoxic DO / 缺氧槽溶氧 | A1_A_DO, A2_A_DO | mg-O2/L | 42, 46 |
| Anoxic MLSS / 缺氧槽混合液懸浮固體 | A1_A_MLSS, A2_A_MLSS | mg/L | 43, 47 |
| Aerobic pH / 好氧槽酸鹼值 | A1_O_PH, A2_O_PH | Blank in workbook | 48, 52 |
| Aerobic ORP / 好氧槽氧化還原電位 | A1_O_ORP, A2_O_ORP | mV | 49, 53 |
| Aerobic DO / 好氧槽溶氧 | A1_O_DO, A2_O_DO | mg-O2/L | 50, 54 |
| Aerobic MLSS / 好氧槽混合液懸浮固體 | A1_O_MLSS, A2_O_MLSS | mg/L | 51, 55 |
| Aeration flow / 曝氣流量 | A1_Q_air, A2_Q_air | m3/min | 56–57 |
| Effluent NH4_N / 放流水銨態氮 | Eff_NH4_N | mg-N/L | 58 |
| Effluent NO3_N / 放流水硝酸鹽氮 | Eff_NO3_N | mg-N/L | 59 |

Do not substitute L/h for the workbook's dosing unit or m3/h for its airflow
unit without an explicit conversion. Keep pH unit cells recorded as unspecified;
a display convention can be selected later. Units alone do not establish sensor
accuracy, gas reference conditions or chemical concentration.

## Prediction tasks and input features

| Workbook heading | Target used by the prior training code | Unit |
| --- | --- | --- |
| Eff NH3-N | Eff_NH4_N | mg-N/L |
| Eff NO3-N | Eff_NO3_N | mg-N/L |
| A1 CH3OH Flow | A1_FQ_CH3OH | m3/hour |
| A2 CH3OH Flow | A2_FQ_CH3OH | m3/hour |
| A1 Aeration Flow | A1_Q_air | m3/min |
| A2 Aeration Flow | A2_Q_air | m3/min |


## Development guidance

- Start with the workbook aliases and wide dataset format in
  [DATA_CONTRACT.md](DATA_CONTRACT.md); new canonical column names are unnecessary.
- Keep source, workbook and prepared-feature mappings explicit. The prior pipeline
  consolidates some tank sensors; this is a preprocessing rule, not a statement
  that paired sensors are identical.
- Feature checkmarks describe the configured tasks, not proven causal relationships
  or guaranteed availability. Verify data coverage before training each task.
- Cleaning thresholds, filling, sensor-fault rules and sampling assumptions are
  not specified by this workbook. See the supplied Word principles and unresolved
  rule choices in [DATA_CLEANING_SERVICE.md](DATA_CLEANING_SERVICE.md).
- Forecasts of recorded dosing/airflow do not constitute optimized setpoints or
  permission to control equipment.
