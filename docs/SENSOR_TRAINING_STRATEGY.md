# Sensor configuration and prediction inputs

The sensor configuration lists 30 measurements and six prediction tasks. A checkmark (`✓`) selects an input for a prediction task. A green checkmark is labelled `Target Feature` in the workbook. Blank entries below remain blank, as in the workbook.

## Sensor details

| Table | Column | Unit | Prefered Alias | Full Tag Name | Description |
| --- | --- | --- | --- | --- | --- |
| T02_0506A_SCADA | A1_Qinto | m3/hour | A1_Qin | 70flowa1qin | A1 Flow Rate In |
| T02_0506A_SCADA | A2_Qinto | m3/hour | A2_Qin | 70flowa2qin | A2 Flow Rate In |
| T02_06A1_SCADA | COD_in | mg/L | A1_COD_in | 70coda1inf | A1 Influent COD |
| T02_06A1_SCADA | FQ_CH3OH | m3/hour | A1_FQ_CH3OH | 70flowa1methdosing | A1 Methanol Dosing Flow |
| T02_06A1_SCADA | Q_r1 | m3/hour | A1_Q_r1 | 70flowa1internalrecycle | A1 Internal Recycle Flow |
| T02_06A2_SCADA | COD_in | mg/L | A2_COD_in | 70coda2inf | A2 Influent COD |
| T02_06A2_SCADA | Q_r1 | m3/hour | A2_Q_r1 | 70flowa2internalrecycle | A2 Internal Recycle Flow |
| T02_06A2_SCADA | FQ_CH3OH | m3/hour | A2_FQ_CH3OH | 70flowa2methdosing | A2 Methanol Dosing Flow |
| T02_06A1_SCADA | NH3_N | mg-N/L | A1_NH3_N | 70nh3_na1nh3n | A1 Influent NH3-N |
| T02_06A2_SCADA | NH3_N | mg-N/L | A2_NH3_N | 70nh3_na2nh3n | A2 Influent NH3-N |
| T02_06A1_RealData | PH |  | A1_A_PH | 70pha1anoxic | A1 Anoxic Tank pH |
| T02_06A1_RealData | ORP | mV | A1_A_ORP | 70orpa1anoxic | A1 Anoxic Tank ORP |
| T02_06A1_RealData | `DO ` | mg-O2/L | A1_A_DO | 70doa1anoxic | A1 Anoxic Tank DO |
| T02_06A1_RealData | MLSS | mg/L | A1_A_MLSS | 70mlssa1anoxic | A1 Anoxic Tank MLSS |
| T02_06A2_RealData | PH |  | A2_A_PH | 70pha2anoxic | A2 Anoxic Tank pH |
| T02_06A2_RealData | ORP | mV | A2_A_ORP | 70orpa2anoxic | A2 Anoxic Tank ORP |
| T02_06A2_RealData | `DO ` | mg-O2/L | A2_A_DO | 70doa2anoxic | A2 Anoxic Tank DO |
| T02_06A2_RealData | MLSS | mg/L | A2_A_MLSS | 70mlssa2anoxic | A2 Anoxic Tank MLSS |
| T02_07A1_RealData | PH |  | A1_O_PH | 70pha1aerobic | A1 Aerobic Tank pH |
| T02_07A1_RealData | ORP | mV | A1_O_ORP | 70orpa1aerobic | A1 Aerobic Tank ORP |
| T02_07A1_RealData | DO | mg-O2/L | A1_O_DO | 70doa1aerobic | A1 Aerobic Tank DO |
| T02_07A1_RealData | MLSS | mg/L | A1_O_MLSS | 70mlssa1aerobic | A1 Aerobic Tank MLSS |
| T02_07A2_RealData | PH |  | A2_O_PH | 70pha2aerobic | A2 Aerobic Tank pH |
| T02_07A2_RealData | ORP | mV | A2_O_ORP | 70orpa2aerobic | A2 Aerobic Tank ORP |
| T02_07A2_RealData | DO | mg-O2/L | A2_O_DO | 70doa2aerobic | A2 Aerobic Tank DO |
| T02_07A2_RealData | MLSS | mg/L | A2_O_MLSS | 70mlssa2aerobic | A2 Aerobic Tank MLSS |
| T02_07A_Air | Q_A1_air | m3/min | A1_Q_air | 70flowa1aerobic | A1 Aeration Flow Rate |
| T02_07A_Air | Q_A2_air | m3/min | A2_Q_air | 70flowa2aerobic | A2 Aeration Flow Rate |
| T02_08A_SCADA | NH4_N | mg-N/L | Eff_NH4_N | 70nh4_neffammonia | Effluent NH4_N |
| T02_08A_SCADA | NO3_N | mg-N/L | Eff_NO3_N | 70no3_neffnitrate | Effluent NO3_N |

## Input features for prediction

| Prefered Alias | Eff NH3-N | Eff NO3-N | A1 CH3OH Flow | A2 CH3OH Flow | A1 Aeration Flow | A2 Aeration Flow |
| --- | --- | --- | --- | --- | --- | --- |
| A1_Qin | ✓ | ✓ | ✓ |  | ✓ |  |
| A2_Qin | ✓ | ✓ |  | ✓ |  | ✓ |
| A1_COD_in | ✓ | ✓ | ✓ |  |  |  |
| A1_FQ_CH3OH |  | ✓ | ✓ |  | ✓ |  |
| A1_Q_r1 |  | ✓ | ✓ |  | ✓ |  |
| A2_COD_in | ✓ | ✓ |  | ✓ |  | ✓ |
| A2_Q_r1 |  | ✓ |  | ✓ |  | ✓ |
| A2_FQ_CH3OH |  | ✓ |  | ✓ |  | ✓ |
| A1_NH3_N | ✓ | ✓ | ✓ |  | ✓ |  |
| A2_NH3_N | ✓ | ✓ |  | ✓ |  | ✓ |
| A1_A_PH |  | ✓ | ✓ |  |  |  |
| A1_A_ORP |  | ✓ | ✓ |  |  |  |
| A1_A_DO |  | ✓ | ✓ |  |  |  |
| A1_A_MLSS |  | ✓ | ✓ |  |  |  |
| A2_A_PH |  | ✓ |  | ✓ |  |  |
| A2_A_ORP |  | ✓ |  | ✓ |  |  |
| A2_A_DO |  | ✓ |  | ✓ |  |  |
| A2_A_MLSS |  | ✓ |  | ✓ |  |  |
| A1_O_PH | ✓ |  |  |  | ✓ |  |
| A1_O_ORP | ✓ |  |  |  | ✓ |  |
| A1_O_DO | ✓ |  |  |  | ✓ |  |
| A1_O_MLSS | ✓ |  |  |  | ✓ |  |
| A2_O_PH | ✓ |  |  |  |  | ✓ |
| A2_O_ORP | ✓ |  |  |  |  | ✓ |
| A2_O_DO | ✓ |  |  |  |  | ✓ |
| A2_O_MLSS | ✓ |  |  |  |  | ✓ |
| A1_Q_air | ✓ | ✓ |  |  |  |  |
| A2_Q_air | ✓ | ✓ |  |  | ✓ |  |
| Eff_NH4_N | ✓ | ✓ | ✓ | ✓ |  | ✓ |
| Eff_NO3_N |  | ✓ | ✓ | ✓ |  |  |

## Target features marked in green

| Prediction task | Marked feature | Unit |
| --- | --- | --- |
| Eff NH3-N | Eff_NH4_N | mg-N/L |
| Eff NO3-N | Eff_NO3_N | mg-N/L |
| A1 CH3OH Flow | A1_FQ_CH3OH | m3/hour |
| A2 CH3OH Flow | A2_FQ_CH3OH | m3/hour |
| A1 Aeration Flow | A2_Q_air | m3/min |
| A2 Aeration Flow | Eff_NH4_N | mg-N/L |

The A1 Aeration Flow task marks `A2_Q_air` in green. The A2 Aeration Flow task marks `Eff_NH4_N` in green. These markings are reproduced as they appear in the workbook.

The source column `DO ` includes a trailing space for the two anoxic DO sensors. Backticks preserve that space in the sensor details table. The pH unit entries are blank.

## Training settings

The workbook supplies prediction task names and input selections. It does not specify algorithms, forecast horizon, lookback, sampling frequency, train/validation/test splits, hyperparameters or cleaning rules.
