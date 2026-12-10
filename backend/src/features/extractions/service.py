"""Resolve approved mappings, pin source identity and orchestrate extraction."""

import hashlib
import json
from contextlib import closing
from datetime import timedelta

from src.configs.settings import ConnectionProfile
from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.connections.interfaces import ProfileRepository
from src.features.extractions.errors import fail
from src.features.extractions.interfaces import (
    ArtifactRepository,
    JobRepository,
    SourceReader,
)
from src.features.extractions.models import (
    Accepted,
    Catalog,
    ExtractionRequest,
    ExtractionResult,
    Job,
    Limits,
    MappingProfile,
    ParameterInfo,
    PinnedJob,
    Selection,
)


def source_hash(profile: ConnectionProfile) -> str:
    # Secrets can rotate; a queued job must not silently switch databases/users.
    identity = profile.model_dump(mode="json", exclude={"password"})
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


class ExtractionService:
    def __init__(
        self,
        profiles: ProfileRepository,
        mappings: tuple[MappingProfile, ...],
        jobs: JobRepository,
        artifacts: ArtifactRepository,
        reader: SourceReader,
        limits: Limits,
    ) -> None:
        self.profiles = profiles
        self.mappings = {(m.mapping_id, m.revision): m for m in mappings}
        self.jobs = jobs
        self.artifacts = artifacts
        self.reader = reader
        self.limits = limits

    def resolve(self, selection: Selection) -> tuple[ConnectionProfile, MappingProfile]:
        profile = self.profiles.get(selection.connection_id)
        if profile is None:
            raise ConnectionProbeError(ConnectionErrorCode.PROFILE_NOT_FOUND)
        mapping = self.mappings.get((selection.mapping_id, selection.mapping_revision))
        if mapping is None:
            raise fail("mapping_revision_not_found")
        if not mapping.approved:
            raise fail("mapping_not_approved")
        if selection.connection_id not in mapping.connection_ids:
            raise fail("mapping_connection_mismatch")
        return profile, mapping

    def catalog(self, selection: Selection) -> Catalog:
        _, mapping = self.resolve(selection)
        return Catalog(
            connection_id=selection.connection_id,
            mapping_id=mapping.mapping_id,
            mapping_revision=mapping.revision,
            mapping_hash=mapping.checksum,
            parameters=[
                ParameterInfo(
                    parameter_id=p.parameter_id,
                    alias=p.parameter_id,
                    description=p.description,
                    unit=p.unit,
                )
                for p in mapping.parameters
            ],
        )

    def submit(self, request: ExtractionRequest) -> Accepted:
        profile, mapping = self.resolve(request)
        if not any(p.parameter_id == request.parameter_id for p in mapping.parameters):
            raise fail("parameter_not_found")
        if request.end - request.start > timedelta(days=self.limits.max_range_days):
            raise fail("extraction_range_limit_exceeded")
        job_id = self.jobs.submit(
            PinnedJob(
                request=request,
                mapping=mapping,
                source_hash=source_hash(profile),
                engine=profile.engine,
            )
        )
        return Accepted(job_id=job_id, status_url=f"/api/v1/jobs/{job_id}")

    def get_job(self, job_id: str) -> Job:
        result = self.jobs.get(job_id)
        if result is None:
            raise fail("job_not_found")
        if result.result is not None:
            self.artifacts.verify(result.result)
        return result

    def execute(self, job_id: str, pinned: PinnedJob) -> ExtractionResult:
        profile = self.profiles.get(pinned.request.connection_id)
        if profile is None or source_hash(profile) != pinned.source_hash:
            raise fail("connection_configuration_changed")
        parameter = next(
            p
            for p in pinned.mapping.parameters
            if p.parameter_id == pinned.request.parameter_id
        )
        with closing(
            self.reader.read(profile, pinned.mapping, parameter, pinned.request)
        ) as rows:
            return self.artifacts.publish(job_id, pinned, rows)
