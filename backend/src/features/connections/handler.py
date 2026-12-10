from fastapi import APIRouter

from src.errors.schemas import ErrorResponse
from src.features.connections.schemas import (
    ConnectionChecks,
    ConnectionRequest,
    ConnectionResponse,
)
from src.features.connections.service import ConnectionService


def connection_router(service: ConnectionService) -> APIRouter:
    router = APIRouter(tags=["connections"])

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
    def test_connection(body: ConnectionRequest) -> ConnectionResponse:
        # A synchronous handler keeps blocking database work in the thread pool.
        result = service.test_connection(body.connection_id)
        return ConnectionResponse(
            connection_id=result.connection_id,
            engine=result.engine,
            checks=ConnectionChecks(),
        )

    return router
