from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from src.errors.schemas import ErrorResponse
from src.features.extractions.errors import fail
from src.features.extractions.models import (
    Accepted,
    Catalog,
    ExtractionRequest,
    Job,
    Selection,
)
from src.features.extractions.service import ExtractionService
from src.features.extractions.worker import ExtractionWorker


def extraction_router(
    service: ExtractionService, worker: ExtractionWorker
) -> APIRouter:
    router = APIRouter(
        tags=["extractions"],
        responses={
            404: {"model": ErrorResponse},
            409: {"model": ErrorResponse},
            422: {"model": ErrorResponse},
            503: {"model": ErrorResponse},
        },
    )

    @router.get("/parameters", response_model=Catalog)
    def parameters(selection: Annotated[Selection, Query()]) -> Catalog:
        return service.catalog(selection)

    @router.post("/extractions", status_code=202, response_model=Accepted)
    def extract(body: ExtractionRequest, response: Response) -> Accepted:
        if not worker.available:
            raise fail("extraction_worker_unavailable")
        result = service.submit(body)
        response.headers["Location"] = result.status_url
        return result

    @router.get("/jobs/{job_id}", response_model=Job)
    def job(job_id: UUID) -> Job:
        return service.get_job(str(job_id))

    return router
