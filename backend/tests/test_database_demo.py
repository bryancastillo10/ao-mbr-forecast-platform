import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

import pytest

from src.features.database_demo.generator import DemoConfig, generate_database


def test_source_schema_values_and_boundaries(tmp_path: Path) -> None:
    output = generate_database(
        tmp_path / "demo.sqlite3",
        DemoConfig(end=datetime(2026, 4, 1, 0, 10)),
    )
    with closing(sqlite3.connect(f"{output.as_uri()}?mode=ro", uri=True)) as db:
        tables = db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'T02_%'"
        ).fetchall()
        assert len(tables) == 9
        assert db.execute("SELECT COUNT(*) FROM demo_sensor_mapping").fetchone() == (
            30,
        )
        rows = db.execute(
            "SELECT DATA_ID, DATA_DATE, DATA_TIME, A1_Qinto, A2_Qinto "
            "FROM T02_0506A_SCADA ORDER BY DATA_ID"
        ).fetchall()
        assert len(rows) == 10
        assert rows[0][:3] == (1, "2026-04-01", "00:00:00")
        assert rows[-1][:3] == (11, "2026-04-01", "00:10:00")
        assert 8 not in [row[0] for row in rows]
        assert rows[3][3] is None and rows[3][4] is not None
        assert rows[0][3] != rows[0][4]
        manifest = json.loads(
            db.execute("SELECT manifest FROM demo_metadata").fetchone()[0]
        )
        assert manifest["synthetic"] is True
        for (table,) in tables:
            columns = {row[1] for row in db.execute(f'PRAGMA table_info("{table}")')}
            expected = {
                row[0]
                for row in db.execute(
                    "SELECT source_column FROM demo_sensor_mapping "
                    "WHERE source_table = ?",
                    (table,),
                )
            }
            assert columns == expected | {"DATA_ID", "DATA_DATE", "DATA_TIME"}


def test_reproducibility_and_existing_output_protection(tmp_path: Path) -> None:
    config = DemoConfig(end=datetime(2026, 4, 1, 0, 5))
    first = generate_database(tmp_path / "one.sqlite3", config)
    second = generate_database(tmp_path / "two.sqlite3", config)
    with (
        closing(sqlite3.connect(first)) as one,
        closing(sqlite3.connect(second)) as two,
    ):
        assert list(one.iterdump()) == list(two.iterdump())
    before = first.read_bytes()
    with pytest.raises(FileExistsError):
        generate_database(first, config)
    assert first.read_bytes() == before


@pytest.mark.parametrize(
    "config",
    [
        DemoConfig(interval_seconds=0),
        DemoConfig(end=datetime(2026, 3, 31)),
        DemoConfig(end=datetime(2026, 4, 1, 0, 0, 1)),
        DemoConfig(start=datetime.fromisoformat("2026-04-01T00:00:00+08:00")),
        DemoConfig(interval_seconds=1),
    ],
)
def test_invalid_configuration_creates_no_file(
    tmp_path: Path, config: DemoConfig
) -> None:
    output = tmp_path / "demo.sqlite3"
    with pytest.raises(ValueError):
        generate_database(output, config)
    assert not output.exists()


def test_cli_runs_without_server_or_connection_imports(tmp_path: Path) -> None:
    output = tmp_path / "cli.sqlite3"
    # Fail immediately if standalone execution starts importing server concerns.
    script = """
import runpy
import sys
class NoServerImports:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.startswith(('fastapi', 'pyodbc', 'src.main', 'src.configs',
                                'src.features.connections')):
            raise AssertionError(fullname)
sys.meta_path.insert(0, NoServerImports())
sys.argv = ['database_demo', '--output', sys.argv[1]]
runpy.run_module('src.features.database_demo', run_name='__main__')
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(output)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert output.exists()
    assert "synthetic SQLite demo" in result.stdout
