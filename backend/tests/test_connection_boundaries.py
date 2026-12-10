from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from src.configs.settings import SqlServerProfile
from src.errors.handlers import register_error_handlers
from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.connections.handler import connection_router
from src.features.connections.service import ConnectionResult, ConnectionService


def test_handler_uses_service_without_repositories() -> None:
    service = Mock(spec=ConnectionService)
    service.test_connection.return_value = ConnectionResult(
        "named-profile", "sqlserver"
    )
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(connection_router(service))
    with TestClient(app) as client:
        response = client.post("/connections", json={"connection_id": "named-profile"})
    assert response.status_code == 200
    assert response.json()["connection_id"] == "named-profile"
    service.test_connection.assert_called_once_with("named-profile")


def test_service_resolves_profiles_and_propagates_safe_errors() -> None:
    profile = SqlServerProfile(
        host="example.invalid",
        database="example",
        username="reader",
        password=SecretStr("synthetic-secret"),
        source_table="Measurements",
        source_column="Value",
    )
    profiles = Mock()
    probe = Mock()
    profiles.get.return_value = profile
    service = ConnectionService(profiles, probe, "default-profile")
    assert service.test_connection(None) == ConnectionResult(
        "default-profile", "sqlserver"
    )
    profiles.get.assert_called_once_with("default-profile")
    probe.check_source.assert_called_once_with(profile)

    probe.check_source.side_effect = ConnectionProbeError(ConnectionErrorCode.TIMEOUT)
    with pytest.raises(ConnectionProbeError) as failure:
        service.test_connection("named-profile")
    assert failure.value.code == ConnectionErrorCode.TIMEOUT
    profiles.get.assert_called_with("named-profile")

    probe.reset_mock()
    profiles.get.return_value = None
    for requested, code in [
        (None, ConnectionErrorCode.NOT_CONFIGURED),
        ("unknown", ConnectionErrorCode.PROFILE_NOT_FOUND),
    ]:
        with pytest.raises(ConnectionProbeError) as missing:
            service.test_connection(requested)
        assert missing.value.code == code
    probe.check_source.assert_not_called()
