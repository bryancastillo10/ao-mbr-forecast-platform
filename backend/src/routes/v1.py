from fastapi import APIRouter

from src.features.connections.handler import connection_router
from src.features.connections.service import ConnectionService
from src.features.extractions.handler import extraction_router
from src.features.extractions.service import ExtractionService
from src.features.extractions.worker import ExtractionWorker


def v1_router(
    connections: ConnectionService,
    extractions: ExtractionService,
    worker: ExtractionWorker,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1")
    router.include_router(connection_router(connections))
    router.include_router(extraction_router(extractions, worker))
    return router
