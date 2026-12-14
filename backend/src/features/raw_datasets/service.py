"""Validate frozen parents and orchestrate assembly without source access."""

from src.features.extractions.models import Accepted
from src.features.raw_datasets.errors import fail
from src.features.raw_datasets.interfaces import (
    AssemblyArtifacts,
    AssemblyJobs,
    ParentRepository,
)
from src.features.raw_datasets.models import (
    AssemblyJob,
    AssemblyRequest,
    AssemblyResult,
    Parent,
    PinnedAssembly,
)


def identity(parent: Parent) -> tuple[object, ...]:
    result = parent.result
    return (
        result.connection_id,
        result.engine,
        result.synthetic,
        parent.source_hash,
        result.mapping_id,
        result.mapping_revision,
        result.mapping_hash,
        parent.policy_version,
        result.requested_range,
    )


class RawDatasetService:
    def __init__(
        self,
        parents: ParentRepository,
        jobs: AssemblyJobs,
        artifacts: AssemblyArtifacts,
    ) -> None:
        self.parents = parents
        self.jobs = jobs
        self.artifacts = artifacts

    def submit(self, request: AssemblyRequest) -> Accepted:
        parents = tuple(
            self.parents.load(str(dataset_id)) for dataset_id in request.dataset_ids
        )
        aliases = [p.result.alias for p in parents]
        parameters = [p.result.parameter_id for p in parents]
        if len(set(parameters)) != len(parents) or len(set(aliases)) != len(parents):
            raise fail("duplicate_parameter")
        if "datetime" in aliases:
            raise fail("dataset_inputs_incompatible")
        if any(identity(p) != identity(parents[0]) for p in parents[1:]):
            raise fail("dataset_inputs_incompatible")
        job_id = self.jobs.submit(PinnedAssembly(parents=parents))
        return Accepted(job_id=job_id, status_url=f"/api/v1/jobs/{job_id}")

    def get_job(self, job_id: str) -> AssemblyJob | None:
        job = self.jobs.get(job_id)
        if job is not None and job.result is not None:
            self.artifacts.verify(job.result)
        return job

    def execute(self, job_id: str, pinned: PinnedAssembly) -> AssemblyResult:
        for parent in pinned.parents:
            current = self.parents.load(parent.result.dataset_id)
            if current != parent:
                raise fail("dataset_artifact_unavailable")
        return self.artifacts.publish(job_id, pinned)
