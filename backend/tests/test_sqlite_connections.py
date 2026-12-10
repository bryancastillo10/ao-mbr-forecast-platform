import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from src.configs.settings import Settings, SqliteDemoProfile
from src.features.connections import sqlite_demo
from src.features.database_demo.generator import DemoConfig, generate_database
from src.main import init_app


class IsolatedSettings(Settings):
    model_config = SettingsConfigDict(env_file=None)


def test_demo_probe_read_only_and_no_secret_paths(tmp_path: Path) -> None:
    path = generate_database(tmp_path / "demo #1?.sqlite3")
    before = path.read_bytes()
    settings = IsolatedSettings(
        default_connection_id="demo-source",
        sqlite_demo_profiles={"demo-source": SqliteDemoProfile(path=path)},
    )
    with TestClient(init_app(settings)) as client:
        for body in ({}, {"connection_id": "demo-source"}):
            response = client.post("/api/v1/connections", json=body)
            assert response.status_code == 200
            assert response.json() == {
                "connection_id": "demo-source",
                "engine": "sqlite",
                "status": "connected",
                "checks": {"database_access": "passed", "source_read": "passed"},
            }
        assert (
            client.post("/api/v1/connections", json={"path": str(path)}).status_code
            == 422
        )
    assert path.read_bytes() == before


@pytest.mark.parametrize("case", ["missing", "invalid", "table", "column", "empty"])
def test_demo_failures_and_empty_source(tmp_path: Path, case: str) -> None:
    path = tmp_path / "demo.sqlite3"
    if case == "invalid":
        path.write_bytes(b"not a SQLite file")
    elif case != "missing":
        generate_database(path, DemoConfig(end=datetime(2026, 4, 1)))
        if case == "empty":
            with closing(sqlite3.connect(path)) as connection, connection:
                connection.execute("DELETE FROM T02_0506A_SCADA")
    profile = SqliteDemoProfile(
        path=path,
        source_table="Missing" if case == "table" else "T02_0506A_SCADA",
        source_column="Missing" if case == "column" else "A1_Qinto",
    )
    settings = IsolatedSettings(sqlite_demo_profiles={"demo-source": profile})
    with TestClient(init_app(settings)) as client:
        response = client.post(
            "/api/v1/connections", json={"connection_id": "demo-source"}
        )
    if case == "empty":
        assert response.status_code == 200
    else:
        assert response.status_code == 503
        expected = "database_unreachable" if case == "missing" else "source_read_failed"
        assert response.json() == {"error": {"code": expected}}
        if case == "missing":
            assert not path.exists()


def test_sqlite_enforces_read_only_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = generate_database(tmp_path / "demo.sqlite3")
    connect = sqlite3.connect

    def inspect_connect(
        database: str, *, uri: bool, timeout: float
    ) -> sqlite3.Connection:
        assert database.endswith("?mode=ro")
        connection = connect(database, uri=uri, timeout=timeout)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            connection.execute("DELETE FROM T02_0506A_SCADA")
        return connection

    # The wrapper checks the real file permissions on the actual opened connection.
    monkeypatch.setattr(sqlite3, "connect", inspect_connect)
    sqlite_demo.SqliteDemoProbeRepository().check_source(SqliteDemoProfile(path=path))


def test_environment_and_relative_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    generate_database(tmp_path / "demo.sqlite3")
    monkeypatch.setattr(sqlite_demo, "REPOSITORY_ROOT", tmp_path)
    monkeypatch.setenv("AO_MBR_SQLITE_DEMO_PROFILES__DEMO-SOURCE__PATH", "demo.sqlite3")
    settings = IsolatedSettings()
    with TestClient(init_app(settings)) as client:
        assert (
            client.post(
                "/api/v1/connections", json={"connection_id": "demo-source"}
            ).status_code
            == 200
        )
    with pytest.raises(ValidationError, match="unique"):
        IsolatedSettings.model_validate(
            {
                "sql_server_profiles": {
                    "demo-source": {
                        "host": "localhost",
                        "database": "test",
                        "username": "test",
                        "password": "test",
                        "source_table": "Source",
                        "source_column": "Value",
                    }
                },
                "sqlite_demo_profiles": settings.sqlite_demo_profiles,
            }
        )
