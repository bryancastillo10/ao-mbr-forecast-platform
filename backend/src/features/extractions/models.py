"""Versioned extraction contracts, independent of HTTP and database drivers."""

import hashlib
import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Identifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
]
SourceIdentifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_ ]{0,127}$")
]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class Parameter(Contract):
    parameter_id: Identifier
    table: SourceIdentifier
    column: SourceIdentifier
    unit: str | None
    description: str
    full_tag: str
    section: str


class MappingProfile(Contract):
    mapping_id: Identifier
    revision: Identifier
    connection_ids: tuple[Identifier, ...] = Field(min_length=1)
    approved: bool = False
    schema_name: SourceIdentifier
    id_column: SourceIdentifier = "DATA_ID"
    date_column: SourceIdentifier = "DATA_DATE"
    time_column: SourceIdentifier = "DATA_TIME"
    timezone_description: str | None = None
    parameters: tuple[Parameter, ...] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def unique_parameters(self) -> MappingProfile:
        ids = [p.parameter_id for p in self.parameters]
        if len(ids) != len(set(ids)):
            raise ValueError("Parameter IDs must be unique")
        return self

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


class Selection(Contract):
    connection_id: Identifier
    mapping_id: Identifier
    mapping_revision: Identifier


class ExtractionRequest(Selection):
    parameter_id: Identifier
    start: datetime
    end: datetime

    @field_validator("start", "end", mode="before")
    @classmethod
    def exact_local_datetime(cls, value: object) -> object:
        # Strings only: no numeric epochs, offsets, dates or precision truncation.
        if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?", value
        ):
            raise ValueError("Expected a local ISO datetime through seconds")
        return value

    @model_validator(mode="after")
    def ordered_range(self) -> ExtractionRequest:
        if self.start > self.end:
            raise ValueError("Start must not follow end")
        return self


class Accepted(Contract):
    job_id: str
    status: Literal["queued"] = "queued"
    status_url: str


class ParameterInfo(Contract):
    parameter_id: str
    alias: str
    description: str
    unit: str | None


class Catalog(Contract):
    connection_id: str
    mapping_id: str
    mapping_revision: str
    mapping_hash: str
    parameters: list[ParameterInfo]


class Coverage(Contract):
    first_datetime: str
    last_datetime: str
    row_count: int
    non_null_count: int
    null_count: int


class Preview(Contract):
    columns: list[str]
    rows: list[dict[str, str | int | float | None]]
    limit: int
    truncated: bool


class ExtractionResult(Contract):
    dataset_id: str
    contract_version: Literal["1"] = "1"
    stage: Literal["raw"] = "raw"
    connection_id: str
    engine: Literal["sqlserver", "sqlite"] = "sqlserver"
    synthetic: bool = False
    mapping_id: str
    mapping_revision: str
    mapping_hash: str
    parameter_id: str
    alias: str
    unit: str | None
    requested_range: dict[str, str]
    coverage: Coverage
    quality_summary: dict[str, int]
    preview: Preview


class JobError(Contract):
    code: str


class Job(Contract):
    job_id: str
    kind: Literal["extraction"] = "extraction"
    status: Literal["queued", "running", "completed", "failed", "interrupted"]
    result: ExtractionResult | None = None
    error: JobError | None = None


class PinnedJob(Contract):
    request: ExtractionRequest
    mapping: MappingProfile
    source_hash: str
    engine: Literal["sqlserver", "sqlite"] = "sqlserver"
    policy_version: Literal["raw-exact-v1"] = "raw-exact-v1"


class Limits(Contract):
    max_range_days: int = Field(default=31, ge=1, le=3660)
    max_rows: int = Field(default=100_000, ge=1, le=10_000_000)
    max_bytes: int = Field(default=50_000_000, ge=1024)
    max_seconds: int = Field(default=120, ge=1, le=3600)
    query_timeout: int = Field(default=10, ge=1, le=60)
    preview_rows: int = Field(default=20, ge=1, le=100)
    max_pending_jobs: int = Field(default=100, ge=1, le=1000)
