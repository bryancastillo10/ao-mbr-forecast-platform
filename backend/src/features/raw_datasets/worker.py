from src.features.raw_datasets.errors import WORKER_CODES
from src.features.raw_datasets.models import AssemblyResult, PinnedAssembly
from src.features.raw_datasets.repo import SqliteAssemblyJobRepository
from src.features.raw_datasets.service import RawDatasetService
from src.utils.job_worker import LocalJobWorker


class RawDatasetWorker(LocalJobWorker[PinnedAssembly, AssemblyResult]):
    def __init__(
        self, service: RawDatasetService, jobs: SqliteAssemblyJobRepository
    ) -> None:
        super().__init__(service, jobs, WORKER_CODES)
