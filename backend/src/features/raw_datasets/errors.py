from src.errors.exceptions import ApplicationError

ASSEMBLY_STATUSES = {
    "dataset_not_found": 404,
    "dataset_not_ready": 409,
    "dataset_stage_invalid": 409,
    "dataset_inputs_incompatible": 409,
    "duplicate_parameter": 409,
    "raw_dataset_worker_unavailable": 503,
    "raw_dataset_queue_full": 503,
}
WORKER_CODES = {
    "dataset_artifact_unavailable",
    "dataset_inputs_incompatible",
    "raw_dataset_resource_limit_exceeded",
    "artifact_write_failed",
    "raw_dataset_assembly_interrupted",
}


def fail(code: str) -> ApplicationError:
    return ApplicationError(code)
