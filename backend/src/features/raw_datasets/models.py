from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from src.features.extractions.models import (
    Contract,
    Coverage,
    ExtractionResult,
    JobError,
    Preview,
)


class AssemblyRequest(Contract):
    dataset_ids: tuple[UUID, ...] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_ids(self) -> AssemblyRequest:
        if len(set(self.dataset_ids)) != len(self.dataset_ids):
            raise ValueError("Dataset IDs must be unique")
        return self


class Parent(Contract):
    result: ExtractionResult
    manifest_checksum: str
    extracted_at: str
    source_hash: str
    policy_version: str


class PinnedAssembly(Contract):
    parents: tuple[Parent, ...]
    policy_version: Literal["raw-union-v1"] = "raw-union-v1"


class ParentReference(Contract):
    dataset_id: str
    manifest_checksum: str
    extracted_at: str


class ParameterSummary(Contract):
    parameter_id: str
    alias: str
    unit: str | None
    coverage: Coverage
    quality_summary: dict[str, int]


class AssemblyResult(Contract):
    dataset_id: str
    contract_version: Literal["1"] = "1"
    stage: Literal["raw"] = "raw"
    connection_id: str
    engine: Literal["sqlserver", "sqlite"]
    synthetic: bool
    mapping_id: str
    mapping_revision: str
    mapping_hash: str
    requested_range: dict[str, str]
    policy_version: Literal["raw-union-v1"] = "raw-union-v1"
    parents: list[ParentReference]
    parameters: list[ParameterSummary]
    row_count: int
    preview: Preview


class AssemblyJob(Contract):
    job_id: str
    kind: Literal["raw_dataset_assembly"] = "raw_dataset_assembly"
    status: Literal["queued", "running", "completed", "failed", "interrupted"]
    result: AssemblyResult | None = None
    error: JobError | None = None
