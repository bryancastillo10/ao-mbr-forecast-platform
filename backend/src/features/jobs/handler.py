from uuid import UUID

from fastapi import APIRouter

from src.errors.schemas import ErrorResponse
from src.features.extractions.models import Job
from src.features.jobs.service import JobService
from src.features.raw_datasets.models import AssemblyJob


def job_router(service: JobService) -> APIRouter:
    router = APIRouter(
        tags=["jobs"],
        responses={status: {"model": ErrorResponse} for status in (404, 422, 503)},
    )

    @router.get("/jobs/{job_id}", response_model=Job | AssemblyJob)
    def job(job_id: UUID) -> Job | AssemblyJob:
        return service.get_job(str(job_id))

    return router
