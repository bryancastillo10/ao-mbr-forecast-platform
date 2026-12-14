from src.errors.exceptions import ApplicationError
from src.features.extractions.models import Job
from src.features.extractions.service import ExtractionService
from src.features.raw_datasets.models import AssemblyJob
from src.features.raw_datasets.service import RawDatasetService


class JobService:
    def __init__(
        self, extractions: ExtractionService, raw_datasets: RawDatasetService
    ) -> None:
        self.extractions = extractions
        self.raw_datasets = raw_datasets

    def get_job(self, job_id: str) -> Job | AssemblyJob:
        try:
            return self.extractions.get_job(job_id)
        except ApplicationError as error:
            if error.code != "job_not_found":
                raise
            assembled = self.raw_datasets.get_job(job_id)
            if assembled is None:
                raise error
            return assembled
