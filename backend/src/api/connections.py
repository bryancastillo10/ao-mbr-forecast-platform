from collections.abc import Callable, Coroutine
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, StringConstraints

from src.core.connection_errors import ConnectionErrorCode, ConnectionProbeError
from src.services.connections import ConnectionService


class ConnectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    connection_id: (
        Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")] | None
    ) = None


class ConnectionChecks(BaseModel):
    database_access: Literal["passed"] = "passed"
    source_read: Literal["passed"] = "passed"


class ConnectionResponse(BaseModel):
    connection_id: str
    status: Literal["connected"] = "connected"
    checks: ConnectionChecks


class ErrorDetail(BaseModel):
    code: ConnectionErrorCode | Literal["invalid_request"]


class ErrorResponse(BaseModel):
    error: ErrorDetail


def _error_response(
    status: int, code: ConnectionErrorCode | Literal["invalid_request"]
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ErrorResponse(error=ErrorDetail(code=code)).model_dump(mode="json"),
    )


class _ConnectionRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError:
                return _error_response(422, "invalid_request")

        return handle


def connection_router(service: ConnectionService) -> APIRouter:
    router = APIRouter(route_class=_ConnectionRoute, tags=["connections"])

    @router.post(
        "/connections",
        response_model=ConnectionResponse,
        responses={
            404: {"model": ErrorResponse, "description": "Unknown connection profile"},
            422: {"model": ErrorResponse, "description": "Invalid request"},
            503: {
                "model": ErrorResponse,
                "description": "Source connection check failed",
            },
        },
    )
    def test_connection(body: ConnectionRequest) -> ConnectionResponse | JSONResponse:
        # The synchronous handler runs the blocking ODBC probe in a thread pool.
        try:
            connection_id = service.test_connection(body.connection_id)
        except ConnectionProbeError as error:
            status = 404 if error.code == ConnectionErrorCode.PROFILE_NOT_FOUND else 503
            return _error_response(status, error.code)
        return ConnectionResponse(
            connection_id=connection_id, checks=ConnectionChecks()
        )

    return router
