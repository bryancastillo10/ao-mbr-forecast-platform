from fastapi import APIRouter

from src.features.connections.handler import connection_router
from src.features.connections.service import ConnectionService
from src.features.extractions.handler import extraction_router
from src.features.extractions.service import ExtractionService
from src.features.extractions.worker import ExtractionWorker
from src.features.jobs.handler import job_router
from src.features.jobs.service import JobService
from src.features.raw_datasets.handler import raw_dataset_router
from src.features.raw_datasets.service import RawDatasetService
from src.features.raw_datasets.worker import RawDatasetWorker


def v1_router(
    connections: ConnectionService,
    extractions: ExtractionService,
    worker: ExtractionWorker,
    raw_datasets: RawDatasetService,
    raw_worker: RawDatasetWorker,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1")
    router.include_router(connection_router(connections))
    router.include_router(extraction_router(extractions, worker))
    router.include_router(raw_dataset_router(raw_datasets, raw_worker))
    router.include_router(job_router(JobService(extractions, raw_datasets)))
    return router
