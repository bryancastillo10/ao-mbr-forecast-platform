import logging

import pytest
from fastapi import APIRouter, HTTPException
from fastapi.testclient import TestClient

from src.errors.exceptions import ApplicationError
from src.main import init_app
from tests.test_app import IsolatedSettings

ORIGIN = "http://localhost:5173"
SECRET = "synthetic-password-and-driver-diagnostic"


@pytest.fixture
def client() -> TestClient:
    app = init_app(IsolatedSettings(sql_server_profiles={}))
    router = APIRouter()

    @router.get("/_test/validated")
    def validated(count: int) -> dict[str, int]:
        return {"count": count}

    @router.get("/_test/unexpected")
    def unexpected() -> None:
        raise RuntimeError(SECRET)

    @router.get("/_test/response-validation", response_model=dict[str, int])
    def invalid_response() -> dict[str, str]:
        return {"count": SECRET}

    @router.get("/_test/http")
    def http_error() -> None:
        raise HTTPException(409, detail=SECRET, headers={"Retry-After": "3"})

    @router.get("/_test/unmapped")
    def unmapped_error() -> None:
        raise ApplicationError(SECRET)

    app.include_router(router)
    return TestClient(app)


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/_test/validated?count=synthetic-secret", 422, "invalid_request"),
        ("/api/v1/missing", 404, "not_found"),
        ("/api/v1/connections", 405, "method_not_allowed"),
        ("/_test/http", 409, "http_error"),
        ("/_test/unexpected", 500, "internal_error"),
        ("/_test/response-validation", 500, "internal_error"),
        ("/_test/unmapped", 500, "internal_error"),
    ],
)
def test_global_errors_and_cors(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
    path: str,
    status: int,
    code: str,
) -> None:
    with caplog.at_level(logging.ERROR):
        response = client.get(path, headers={"Origin": ORIGIN})
    assert response.status_code == status
    assert response.json() == {"error": {"code": code}}
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert SECRET not in response.text
    assert SECRET not in caplog.text
    assert "synthetic-secret" not in caplog.text
    for record in caplog.records:
        assert record.exc_info is None
    if status == 405:
        assert "POST" in response.headers["allow"]
    if status == 409:
        assert response.headers["retry-after"] == "3"


@pytest.mark.parametrize(
    "body",
    [
        '{"connection_id":',
        '{"password":"synthetic-password-and-driver-diagnostic"}',
        '{"connection_id":42}',
        "",
    ],
)
def test_invalid_connection_bodies(
    client: TestClient, caplog: pytest.LogCaptureFixture, body: str
) -> None:
    with caplog.at_level(logging.ERROR):
        response = client.post(
            "/api/v1/connections",
            content=body,
            headers={"Content-Type": "application/json", "Origin": ORIGIN},
        )
    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request"}}
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert SECRET not in response.text + caplog.text


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [
        ({}, 503, "connection_not_configured"),
        ({"connection_id": "unknown"}, 404, "connection_profile_not_found"),
    ],
)
def test_application_errors_have_cors(
    client: TestClient, body: dict[str, str], status: int, code: str
) -> None:
    response = client.post("/api/v1/connections", json=body, headers={"Origin": ORIGIN})
    assert response.status_code == status
    assert response.json() == {"error": {"code": code}}
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_disallowed_origin_on_server_error(client: TestClient) -> None:
    response = client.get(
        "/_test/unexpected", headers={"Origin": "https://example.com"}
    )
    assert response.status_code == 500
    assert "access-control-allow-origin" not in response.headers
