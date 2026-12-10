from src.errors.exceptions import ApplicationError

# Only these codes can escape a worker as known failures.
EXTRACTION_STATUSES = {
    "mapping_revision_not_found": 404,
    "parameter_not_found": 404,
    "job_not_found": 404,
    "mapping_not_approved": 409,
    "mapping_connection_mismatch": 409,
    "mapping_revision_conflict": 409,
    "extraction_range_limit_exceeded": 422,
    "job_storage_unavailable": 503,
    "extraction_worker_unavailable": 503,
    "extraction_queue_full": 503,
    "dataset_artifact_unavailable": 503,
}
WORKER_CODES = {
    "source_schema_invalid",
    "source_timestamp_invalid",
    "source_value_invalid",
    "duplicate_timestamps",
    "no_source_data",
    "extraction_resource_limit_exceeded",
    "artifact_write_failed",
    "connection_configuration_changed",
    "extraction_interrupted",
}


def fail(code: str) -> ApplicationError:
    return ApplicationError(code)
