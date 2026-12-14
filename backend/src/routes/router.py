from fastapi import APIRouter

from src.errors.schemas import ErrorResponse
from src.features.connections.service import ConnectionService
from src.features.extractions.service import ExtractionService
from src.features.extractions.worker import ExtractionWorker
from src.features.health.handler import router as health_router
from src.features.raw_datasets.service import RawDatasetService
from src.features.raw_datasets.worker import RawDatasetWorker
from src.routes.v1 import v1_router


def api_router(
    connections: ConnectionService,
    extractions: ExtractionService,
    worker: ExtractionWorker,
    raw_datasets: RawDatasetService,
    raw_worker: RawDatasetWorker,
) -> APIRouter:
    router = APIRouter(
        responses={
            405: {"model": ErrorResponse, "description": "Method not allowed"},
            500: {"model": ErrorResponse, "description": "Internal error"},
        }
    )
    router.include_router(health_router)
    router.include_router(
        v1_router(connections, extractions, worker, raw_datasets, raw_worker)
    )
    return router
