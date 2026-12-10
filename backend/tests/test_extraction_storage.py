from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest

from src.errors.exceptions import ApplicationError
from src.features.connections.repo import SettingsProfileRepository
from src.features.extractions.artifacts import FileArtifactRepository
from src.features.extractions.interfaces import SourceRow
from src.features.extractions.models import ExtractionRequest, Limits, PinnedJob
from src.features.extractions.service import ExtractionService, source_hash
from src.features.extractions.storage import SqliteJobRepository
from tests.test_extractions import (
    BODY,
    MAPPING,
    PROFILE,
    Reader,
    settings,
    wait_for_job,
)


def pinned() -> PinnedJob:
    return PinnedJob(
        request=ExtractionRequest.model_validate(BODY),
        mapping=MAPPING,
        source_hash=source_hash(PROFILE),
    )


@pytest.mark.parametrize(
    ("values", "limits", "code"),
    [
        ([], Limits(), "no_source_data"),
        ([1, 2], Limits(max_rows=1), "extraction_resource_limit_exceeded"),
        ([float("nan")], Limits(), "source_value_invalid"),
        ([float("inf")], Limits(), "source_value_invalid"),
        ([True], Limits(), "source_value_invalid"),
        ([1], Limits(max_bytes=1024), "extraction_resource_limit_exceeded"),
    ],
)
def test_artifact_failures_publish_no_dataset(
    tmp_path: Path, values: list[int | float], limits: Limits, code: str
) -> None:
    def rows() -> Iterator[SourceRow]:
        for i, value in enumerate(values):
            stamp = datetime(2026, 4, 1, 0, 0, i)
            yield SourceRow(i, "2026-04-01", str(stamp.time()), stamp, value)

    artifacts = FileArtifactRepository(tmp_path, limits)
    with pytest.raises(ApplicationError) as error:
        artifacts.publish("synthetic-id", pinned(), rows())
    assert error.value.code == code
    assert not list((tmp_path / "artifacts").iterdir())


def test_duplicates_fail_without_dropping_raw_values(tmp_path: Path) -> None:
    row = SourceRow(1, "2026-04-01", "00:00:00", datetime(2026, 4, 1), 1)
    with pytest.raises(ApplicationError) as error:
        FileArtifactRepository(tmp_path, Limits()).publish(
            "synthetic-id", pinned(), iter([row, row])
        )
    assert error.value.code == "duplicate_timestamps"
    assert not list((tmp_path / "artifacts").iterdir())


def test_publication_failure_leaves_no_consumable_dataset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(self: Path, target: Path) -> Path:
        raise OSError("synthetic-sensitive-path")

    monkeypatch.setattr(Path, "rename", unavailable)
    row = SourceRow(1, "2026-04-01", "00:00:00", datetime(2026, 4, 1), 1)
    with pytest.raises(ApplicationError) as error:
        FileArtifactRepository(tmp_path, Limits()).publish(
            "synthetic-id",
            pinned(),
            iter([row]),
        )
    assert error.value.code == "artifact_write_failed"
    assert not list((tmp_path / "artifacts").iterdir())


def test_mapping_revisions_are_immutable_and_credentials_not_stored(
    tmp_path: Path,
) -> None:
    jobs = SqliteJobRepository(tmp_path, 2)
    jobs.initialize()
    jobs.submit(pinned())
    modified = pinned().model_copy(
        update={
            "mapping": MAPPING.model_copy(update={"timezone_description": "changed"})
        }
    )
    with pytest.raises(ApplicationError) as error:
        jobs.submit(modified)
    assert error.value.code == "mapping_revision_conflict"
    assert b"synthetic-private-password" not in jobs.path.read_bytes()


def test_recovery_preserves_queued_and_interrupts_running(tmp_path: Path) -> None:
    jobs = SqliteJobRepository(tmp_path, 10)
    jobs.initialize()
    active = jobs.submit(pinned())
    queued = jobs.submit(pinned())
    assert jobs.claim() is not None
    jobs.recover()
    running = jobs.get(active)
    assert running is not None and running.status == "interrupted"
    assert running.error is not None and running.error.code == "extraction_interrupted"
    pending = jobs.get(queued)
    assert pending is not None and pending.status == "queued"


def test_exclusive_worker_lease_and_queued_restart(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from src.main import init_app

    config = settings(tmp_path)
    jobs = SqliteJobRepository(config.extraction_root, 10)
    jobs.initialize()
    queued = jobs.submit(pinned())
    with TestClient(init_app(config, extraction_reader=Reader())) as first:
        assert wait_for_job(first, f"/api/v1/jobs/{queued}")["status"] == "completed"
        with TestClient(init_app(config, extraction_reader=Reader())) as second:
            response = second.post("/api/v1/extractions", json=BODY)
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "extraction_worker_unavailable"
            assert second.get("/health").status_code == 200


def test_queued_job_rejects_changed_source_target(tmp_path: Path) -> None:
    jobs = SqliteJobRepository(tmp_path, 10)
    service = ExtractionService(
        SettingsProfileRepository(
            {"plant-source": PROFILE.model_copy(update={"database": "other"})}
        ),
        (MAPPING,),
        jobs,
        FileArtifactRepository(tmp_path, Limits()),
        Reader(),
        Limits(),
    )
    with pytest.raises(ApplicationError) as error:
        service.execute("synthetic-id", pinned())
    assert error.value.code == "connection_configuration_changed"


def test_unwritable_storage_does_not_break_health(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from src.main import init_app

    blocked = tmp_path / "file"
    blocked.write_text("not a directory")
    config = settings(tmp_path).model_copy(
        update={"extraction_root": blocked / "state"}
    )
    with TestClient(init_app(config)) as client:
        assert client.get("/health").status_code == 200
        assert client.post("/api/v1/extractions", json=BODY).status_code == 503


def test_example_mapping_matches_documented_sensor_details() -> None:
    from src.features.extractions.configuration import load_mappings

    path = Path(__file__).resolve().parents[1] / "configs/sensor-mapping.example.json"
    (mapping,) = load_mappings(path)
    assert not mapping.approved
    assert len(mapping.parameters) == 30
    assert len({p.parameter_id for p in mapping.parameters}) == 30
    assert {p.parameter_id: p.column for p in mapping.parameters}["A1_A_DO"] == "DO "
    assert {p.parameter_id: p.column for p in mapping.parameters}[
        "A1_Q_air"
    ] == "Q_A1_air"
    assert all(
        p.unit is None for p in mapping.parameters if p.parameter_id.endswith("_PH")
    )
