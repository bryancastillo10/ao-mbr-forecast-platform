from fastapi import APIRouter

from src.features.connections.handler import connection_router
from src.features.connections.service import ConnectionService


def v1_router(connections: ConnectionService) -> APIRouter:
    router = APIRouter(prefix="/api/v1")
    router.include_router(connection_router(connections))
    return router
