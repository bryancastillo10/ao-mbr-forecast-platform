import pytest
from fastapi.testclient import TestClient
from pydantic_settings import SettingsConfigDict

from src.configs.settings import Settings
from src.main import init_app


class IsolatedSettings(Settings):
    model_config = SettingsConfigDict(env_file=None)


def test_health_and_openapi() -> None:
    with TestClient(init_app(IsolatedSettings())) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        schema = client.get("/openapi.json").json()
        assert schema["paths"]["/health"]["get"]["responses"]["200"]["content"][
            "application/json"
        ]["schema"] == {"$ref": "#/components/schemas/HealthResponse"}


def test_local_frontend_cors() -> None:
    with TestClient(init_app(IsolatedSettings())) as client:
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
    assert init_app(settings).title == "Test backend"


def test_central_routes_and_shared_error_schema() -> None:
    with TestClient(init_app(IsolatedSettings())) as client:
        schema = client.get("/openapi.json").json()
        assert set(schema["paths"]) == {
            "/health",
            "/api/v1/connections",
            "/api/v1/parameters",
            "/api/v1/extractions",
            "/api/v1/raw-datasets",
            "/api/v1/jobs/{job_id}",
        }
        for path, method, statuses in [
            ("/health", "get", (405, 500)),
            ("/api/v1/connections", "post", (404, 405, 422, 500, 503)),
            ("/api/v1/extractions", "post", (404, 405, 409, 422, 500, 503)),
            ("/api/v1/raw-datasets", "post", (404, 405, 409, 422, 500, 503)),
            ("/api/v1/parameters", "get", (404, 405, 409, 422, 500, 503)),
            ("/api/v1/jobs/{job_id}", "get", (404, 405, 422, 500, 503)),
        ]:
            for status in statuses:
                response = schema["paths"][path][method]["responses"][str(status)]
                assert response["content"]["application/json"]["schema"] == {
                    "$ref": "#/components/schemas/ErrorResponse"
                }
        assert "HTTPValidationError" not in schema["components"]["schemas"]
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200
        assert client.post("/connections", json={}).status_code == 404
        assert client.get("/api/v1/health").status_code == 404
