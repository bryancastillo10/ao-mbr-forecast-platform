from fastapi import APIRouter, Response

from src.errors.schemas import ErrorResponse
from src.features.extractions.models import Accepted
from src.features.raw_datasets.errors import fail
from src.features.raw_datasets.models import AssemblyRequest
from src.features.raw_datasets.service import RawDatasetService
from src.features.raw_datasets.worker import RawDatasetWorker


def raw_dataset_router(
    service: RawDatasetService, worker: RawDatasetWorker
) -> APIRouter:
    router = APIRouter(
        tags=["raw-datasets"],
        responses={status: {"model": ErrorResponse} for status in (404, 409, 422, 503)},
    )

    @router.post("/raw-datasets", status_code=202, response_model=Accepted)
    def assemble(body: AssemblyRequest, response: Response) -> Accepted:
        if not worker.available:
            raise fail("raw_dataset_worker_unavailable")
        result = service.submit(body)
        response.headers["Location"] = result.status_url
        return result

    return router
