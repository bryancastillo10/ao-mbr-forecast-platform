"""Generate a local fixture without application settings or external connections."""

import json
import random
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from src.features.database_demo.registry import SENSORS

FIXTURE_VERSION = "1"
DEFAULT_OUTPUT = Path(__file__).resolve().parents[4] / ".local/demo-source.sqlite3"
MAX_SAMPLES = 10_000


@dataclass(frozen=True)
class DemoConfig:
    start: datetime = datetime(2026, 4, 1)
    end: datetime = datetime(2026, 4, 2)
    interval_seconds: int = 60
    seed: int = 17

    def sample_count(self) -> int:
        if self.start.tzinfo is not None or self.end.tzinfo is not None:
            raise ValueError("Use timezone-naive local timestamps for this fixture")
        if self.interval_seconds <= 0 or self.end < self.start:
            raise ValueError("Require start <= end and a positive interval")
        duration = self.end - self.start
        step = timedelta(seconds=self.interval_seconds)
        if duration % step:
            raise ValueError("End must align with the sampling interval")
        count = duration // step + 1
        if count > MAX_SAMPLES:
            raise ValueError(f"Limit the fixture to {MAX_SAMPLES} sample instants")
        return count


def generate_database(
    output: Path = DEFAULT_OUTPUT, config: DemoConfig = DemoConfig()
) -> Path:
    """Create a new fixture; never open an existing database for writing."""
    count = config.sample_count()
    output = output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation also refuses existing files and symlinks.
    with output.open("xb"):
        pass
    try:
        with closing(sqlite3.connect(output)) as connection, connection:
            connection.execute("CREATE TABLE demo_metadata (manifest TEXT NOT NULL)")
            manifest = {
                "synthetic": True,
                "fixture_version": FIXTURE_VERSION,
                "mapping_version": "sibling-sensors-v1",
                "start": config.start.isoformat(),
                "end": config.end.isoformat(),
                "interval_seconds": config.interval_seconds,
                "seed": config.seed,
                "timestamp_policy": "naive local; timezone unspecified",
                "gap_policy": "omit sample indices 7, 30, 53, ... in every table",
                "null_policy": "first measurement is NULL at indices 3, 20, 37, ...",
                "value_policy": "arbitrary numeric test values; not plant simulations",
            }
            connection.execute(
                "INSERT INTO demo_metadata VALUES (?)", (json.dumps(manifest),)
            )
            connection.execute(
                "CREATE TABLE demo_sensor_mapping ("
                "alias TEXT PRIMARY KEY, source_schema TEXT, source_table TEXT, "
                "source_column TEXT, unit TEXT, section TEXT)"
            )
            connection.executemany(
                "INSERT INTO demo_sensor_mapping VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (s.alias, "dbo", s.table, s.column, s.unit, s.section)
                    for s in SENSORS
                ],
            )
            rng = random.Random(config.seed)
            for table in sorted({s.table for s in SENSORS}):
                sensors = [s for s in SENSORS if s.table == table]
                columns = ", ".join(f'"{s.column}" REAL' for s in sensors)
                # Identifiers come only from the committed registry, never CLI input.
                connection.execute(
                    f'CREATE TABLE "{table}" (DATA_ID INTEGER PRIMARY KEY, '
                    f"DATA_DATE TEXT NOT NULL, DATA_TIME TEXT NOT NULL, {columns})"
                )
                placeholders = ", ".join("?" for _ in range(3 + len(sensors)))
                for index in range(count):
                    if index % 23 == 7:
                        continue
                    timestamp = config.start + timedelta(
                        seconds=index * config.interval_seconds
                    )
                    values = [
                        None
                        if column_index == 0 and index % 17 == 3
                        else round(100 * (SENSORS.index(sensor) + 1) + rng.random(), 6)
                        for column_index, sensor in enumerate(sensors)
                    ]
                    connection.execute(
                        f'INSERT INTO "{table}" VALUES ({placeholders})',
                        (
                            index + 1,
                            timestamp.date().isoformat(),
                            timestamp.time().isoformat(),
                            *values,
                        ),
                    )
    except BaseException:
        output.unlink()
        raise
    return output
