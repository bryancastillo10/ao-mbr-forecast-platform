from collections.abc import Generator, Iterator
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from src.configs.settings import ConnectionProfile
from src.features.extractions.models import (
    ExtractionRequest,
    ExtractionResult,
    Job,
    MappingProfile,
    Parameter,
    PinnedJob,
)


@dataclass(frozen=True)
class SourceRow:
    data_id: int | str
    raw_date: str
    raw_time: str
    timestamp: datetime
    value: int | float | Decimal | None


class SourceReader(Protocol):
    def read(
        self,
        profile: ConnectionProfile,
        mapping: MappingProfile,
        parameter: Parameter,
        request: ExtractionRequest,
    ) -> Generator[SourceRow]: ...


class JobRepository(Protocol):
    def submit(self, pinned: PinnedJob) -> str: ...
    def get(self, job_id: str) -> Job | None: ...
    def claim(self) -> tuple[str, PinnedJob] | None: ...
    def finish(
        self, job_id: str, result: ExtractionResult | None, error: str | None
    ) -> None: ...


class ArtifactRepository(Protocol):
    def verify(self, result: ExtractionResult) -> None: ...

    def publish(
        self, job_id: str, pinned: PinnedJob, rows: Iterator[SourceRow]
    ) -> ExtractionResult: ...
