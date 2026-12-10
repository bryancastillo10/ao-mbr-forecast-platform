from unittest.mock import Mock

import pyodbc
import pytest
from fastapi.testclient import TestClient
from pydantic_settings import SettingsConfigDict

from src.configs.settings import Settings, SqlServerProfile
from src.main import init_app

PATH = "/api/v1/connections"


class IsolatedSettings(Settings):
    model_config = SettingsConfigDict(env_file=None)


@pytest.fixture
def settings() -> IsolatedSettings:
    profile = SqlServerProfile.model_validate(
        {
            "host": "sql.example.internal",
            "database": "plant",
            "username": "reader",
            "password": "private};Encrypt=no",
            "source_table": "ApprovedSource",
            "source_column": "ApprovedColumn",
        }
    )
    return IsolatedSettings(sql_server_profiles={"plant-source": profile})


def test_connection_probe(
    settings: IsolatedSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    connection = Mock()
    cursor = connection.cursor.return_value
    connect = Mock(return_value=connection)
    monkeypatch.setattr(pyodbc, "connect", connect)

    with TestClient(init_app(settings)) as client:
        response = client.post(PATH, json={})
        assert response.status_code == 200
        assert response.json() == {
            "connection_id": "plant-source",
            "engine": "sqlserver",
            "status": "connected",
            "checks": {"database_access": "passed", "source_read": "passed"},
        }
        preflight = client.options(
            PATH,
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert preflight.status_code == 200

    assert connect.call_args.kwargs == {"autocommit": True, "timeout": 5}
    assert "PWD={private}};Encrypt=no};" in connect.call_args.args[0]
    assert "Encrypt=yes;TrustServerCertificate=no" in connect.call_args.args[0]
    assert connection.timeout == 5
    assert [call.args[0] for call in cursor.execute.call_args_list] == [
        "SELECT 1",
        "SELECT TOP (1) [ApprovedColumn] FROM [dbo].[ApprovedSource]",
    ]
    cursor.close.assert_called_once()
    connection.close.assert_called_once()


def test_invalid_unknown_and_missing_profile() -> None:
    with TestClient(init_app(IsolatedSettings(sql_server_profiles={}))) as client:
        invalid = client.post(PATH, json={"password": "private-value"})
        assert invalid.status_code == 422
        assert invalid.json() == {"error": {"code": "invalid_request"}}
        unknown = client.post(PATH, json={"connection_id": "unknown"})
        assert unknown.status_code == 404
        assert unknown.json() == {"error": {"code": "connection_profile_not_found"}}
        missing = client.post(PATH, json={})
        assert missing.status_code == 503
        assert missing.json() == {"error": {"code": "connection_not_configured"}}
        assert client.get("/health").status_code == 200


def test_profile_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    prefix = "AO_MBR_SQL_SERVER_PROFILES__PLANT-SOURCE__"
    for name, value in {
        "HOST": "sql.example.internal",
        "DATABASE": "plant",
        "USERNAME": "reader",
        "PASSWORD": "private",
        "SOURCE_TABLE": "ApprovedSource",
        "SOURCE_COLUMN": "ApprovedColumn",
    }.items():
        monkeypatch.setenv(prefix + name, value)

    profile = IsolatedSettings().sql_server_profiles["plant-source"]
    assert profile.port == 1433
    assert profile.source_table == "ApprovedSource"
    assert profile.password.get_secret_value() == "private"


@pytest.mark.parametrize(
    ("state", "diagnostic", "code"),
    [
        ("28000", "private login failure", "database_auth_failed"),
        ("HYT00", "private timeout", "database_timeout"),
        ("08001", "private certificate failure", "database_tls_failed"),
        ("08001", "private network failure", "database_unreachable"),
        ("IM002", "private driver failure", "database_driver_unavailable"),
        ("01000", "Can't open lib 'ODBC Driver 18'", "database_driver_unavailable"),
    ],
)
def test_driver_failures_are_redacted(
    settings: IsolatedSettings,
    monkeypatch: pytest.MonkeyPatch,
    state: str,
    diagnostic: str,
    code: str,
) -> None:
    monkeypatch.setattr(
        pyodbc, "connect", Mock(side_effect=pyodbc.Error(state, diagnostic))
    )
    with TestClient(init_app(settings)) as client:
        response = client.post(PATH, json={"connection_id": "plant-source"})
        assert response.status_code == 503
        assert response.json() == {"error": {"code": code}}


def test_source_read_failure_closes_resources(
    settings: IsolatedSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    connection = Mock()
    cursor = connection.cursor.return_value
    cursor.execute.side_effect = [cursor, pyodbc.Error("42000", "permission denied")]
    monkeypatch.setattr(pyodbc, "connect", Mock(return_value=connection))
    with TestClient(init_app(settings)) as client:
        response = client.post(PATH, json={})
        assert response.status_code == 503
        assert response.json() == {"error": {"code": "source_read_failed"}}
    cursor.close.assert_called_once()
    connection.close.assert_called_once()
