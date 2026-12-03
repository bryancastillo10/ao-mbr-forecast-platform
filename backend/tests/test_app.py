import pytest
from fastapi.testclient import TestClient
from pydantic_settings import SettingsConfigDict

from src.core.config import Settings
from src.main import create_app


class IsolatedSettings(Settings):
    model_config = SettingsConfigDict(env_file=None)


def test_health_and_openapi() -> None:
    with TestClient(create_app(IsolatedSettings())) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        schema = client.get("/openapi.json").json()
        assert schema["paths"]["/health"]["get"]["responses"]["200"]["content"][
            "application/json"
        ]["schema"] == {"$ref": "#/components/schemas/HealthResponse"}


def test_local_frontend_cors() -> None:
    with TestClient(create_app(IsolatedSettings())) as client:
        for origin in ["http://127.0.0.1:5173", "http://localhost:5173"]:
            response = client.options(
                "/health",
                headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
            )
            assert response.status_code == 200
            assert response.headers["access-control-allow-origin"] == origin
        response = client.get("/health", headers={"Origin": "https://example.com"})
        assert "access-control-allow-origin" not in response.headers


def test_environment_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AO_MBR_APP_NAME", "Test backend")
    monkeypatch.setenv("AO_MBR_CORS_ORIGINS", '["http://127.0.0.1:5174"]')
    settings = IsolatedSettings()
    assert settings.app_name == "Test backend"
    assert settings.cors_origins == ["http://127.0.0.1:5174"]
    assert create_app(settings).title == "Test backend"
