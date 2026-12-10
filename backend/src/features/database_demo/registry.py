from dataclasses import dataclass


@dataclass(frozen=True)
class Sensor:
    alias: str
    table: str
    column: str
    unit: str | None
    section: str


SENSORS = (
    Sensor("A1_Qin", "T02_0506A_SCADA", "A1_Qinto", "m3/hour", "A1"),
    Sensor("A1_COD_in", "T02_06A1_SCADA", "COD_in", "mg/L", "A1"),
    Sensor("A1_FQ_CH3OH", "T02_06A1_SCADA", "FQ_CH3OH", "m3/hour", "A1"),
    Sensor("A1_Q_r1", "T02_06A1_SCADA", "Q_r1", "m3/hour", "A1"),
    Sensor("A1_NH3_N", "T02_06A1_SCADA", "NH3_N", "mg-N/L", "A1"),
    Sensor("A1_A_PH", "T02_06A1_RealData", "PH", None, "A1"),
    Sensor("A1_A_ORP", "T02_06A1_RealData", "ORP", "mV", "A1"),
    Sensor("A1_A_DO", "T02_06A1_RealData", "DO", "mg-O2/L", "A1"),
    Sensor("A1_A_MLSS", "T02_06A1_RealData", "MLSS", "mg/L", "A1"),
    Sensor("A1_O_PH", "T02_07A1_RealData", "PH", None, "A1"),
    Sensor("A1_O_ORP", "T02_07A1_RealData", "ORP", "mV", "A1"),
    Sensor("A1_O_DO", "T02_07A1_RealData", "DO", "mg-O2/L", "A1"),
    Sensor("A1_O_MLSS", "T02_07A1_RealData", "MLSS", "mg/L", "A1"),
    Sensor("Q_A1_air", "T02_07A_Air", "Q_A1_air", "m3/min", "A1"),
    Sensor("A2_Qin", "T02_0506A_SCADA", "A2_Qinto", "m3/hour", "A2"),
    Sensor("A2_COD_in", "T02_06A2_SCADA", "COD_in", "mg/L", "A2"),
    Sensor("A2_Q_r1", "T02_06A2_SCADA", "Q_r1", "m3/hour", "A2"),
    Sensor("A2_FQ_CH3OH", "T02_06A2_SCADA", "FQ_CH3OH", "m3/hour", "A2"),
    Sensor("A2_NH3_N", "T02_06A2_SCADA", "NH3_N", "mg-N/L", "A2"),
    Sensor("A2_A_PH", "T02_06A2_RealData", "PH", None, "A2"),
    Sensor("A2_A_ORP", "T02_06A2_RealData", "ORP", "mV", "A2"),
    Sensor("A2_A_DO", "T02_06A2_RealData", "DO", "mg-O2/L", "A2"),
    Sensor("A2_A_MLSS", "T02_06A2_RealData", "MLSS", "mg/L", "A2"),
    Sensor("A2_O_PH", "T02_07A2_RealData", "PH", None, "A2"),
    Sensor("A2_O_ORP", "T02_07A2_RealData", "ORP", "mV", "A2"),
    Sensor("A2_O_DO", "T02_07A2_RealData", "DO", "mg-O2/L", "A2"),
    Sensor("A2_O_MLSS", "T02_07A2_RealData", "MLSS", "mg/L", "A2"),
    Sensor("Q_A2_air", "T02_07A_Air", "Q_A2_air", "m3/min", "A2"),
    Sensor("Eff_NH4_N", "T02_08A_SCADA", "NH4_N", "mg-N/L", "Effluent"),
    Sensor("Eff_NO3_N", "T02_08A_SCADA", "NO3_N", "mg-N/L", "Effluent"),
)
