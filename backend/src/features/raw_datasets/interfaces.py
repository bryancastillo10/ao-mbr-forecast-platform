from typing import Protocol

from src.features.raw_datasets.models import (
    AssemblyJob,
    AssemblyResult,
    Parent,
    PinnedAssembly,
)


class ParentRepository(Protocol):
    def load(self, dataset_id: str) -> Parent: ...


class AssemblyJobs(Protocol):
    def submit(self, pinned: PinnedAssembly) -> str: ...
    def get(self, job_id: str) -> AssemblyJob | None: ...


class AssemblyArtifacts(Protocol):
    def publish(self, job_id: str, pinned: PinnedAssembly) -> AssemblyResult: ...
    def verify(self, result: AssemblyResult) -> None: ...
