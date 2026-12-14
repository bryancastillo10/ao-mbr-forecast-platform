from src.features.connections.errors import ConnectionErrorCode
from src.features.extractions.errors import WORKER_CODES
from src.features.extractions.models import ExtractionResult, PinnedJob
from src.features.extractions.service import ExtractionService
from src.features.extractions.storage import SqliteJobRepository
from src.utils.job_worker import LocalJobWorker


class ExtractionWorker(LocalJobWorker[PinnedJob, ExtractionResult]):
    def __init__(self, service: ExtractionService, jobs: SqliteJobRepository) -> None:
        super().__init__(
            service, jobs, WORKER_CODES | {str(code) for code in ConnectionErrorCode}
        )
