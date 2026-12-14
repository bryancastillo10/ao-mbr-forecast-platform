import csv
import json
from collections.abc import Generator
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.configs.settings import ConnectionProfile
from src.errors.exceptions import ApplicationError
from src.errors.handlers import register_error_handlers
from src.features.extractions.artifacts import FileArtifactRepository, checksum
from src.features.extractions.interfaces import SourceRow
from src.features.extractions.models import (
    Accepted,
    ExtractionRequest,
    Limits,
    MappingProfile,
    Parameter,
)
from src.features.extractions.storage import SqliteJobRepository
from src.features.raw_datasets.artifacts import FileAssemblyArtifactRepository
from src.features.raw_datasets.handler import raw_dataset_router
from src.features.raw_datasets.models import AssemblyRequest, PinnedAssembly
from src.features.raw_datasets.repo import (
    ExtractionParentRepository,
    SqliteAssemblyJobRepository,
)
from src.features.raw_datasets.service import RawDatasetService
from src.features.raw_datasets.worker import RawDatasetWorker
from src.main import init_app
from tests.test_extractions import BODY, Reader, settings, wait_for_job


class UnevenReader(Reader):
    def read(
        self,
        profile: ConnectionProfile,
        mapping: MappingProfile,
        parameter: Parameter,
        request: ExtractionRequest,
    ) -> Generator[SourceRow]:
        self.calls.append(request)
        if parameter.parameter_id == "A1_Qin":
            yield SourceRow(
                1,
                "2026-04-01",
                "00:00:00",
                request.start,
                Decimal("1.1234567890123456789"),
            )
            yield SourceRow(2, "2026-04-01", "00:00:01.123456", request.end, None)
        else:
            middle = request.start + timedelta(seconds=1)
            yield SourceRow(3, "2026-04-01", "00:00:01", middle, 0)


def extract(client: TestClient, parameter: str = "A1_Qin", **changes: str) -> str:
    response = client.post(
        "/api/v1/extractions", json={**BODY, "parameter_id": parameter, **changes}
    )
    assert response.status_code == 202
    job = wait_for_job(client, response.json()["status_url"])
    assert job["status"] == "completed"
    result = job["result"]
    assert isinstance(result, dict)
    return str(result["dataset_id"])


def test_assembly_preserves_union_exact_values_masks_lineage_and_restart(
    tmp_path: Path,
) -> None:
    config = settings(tmp_path, extraction_limits=Limits(preview_rows=1))
    reader = UnevenReader()
    with TestClient(init_app(config, extraction_reader=reader)) as client:
        one, two = extract(client), extract(client, "A2_Qin")
        parents_root = config.extraction_root / "artifacts"
        before = {str(path): checksum(path) for path in parents_root.glob("*/*")}
        response = client.post(
            "/api/v1/raw-datasets",
            json={"dataset_ids": [two, one]},
            headers={"Origin": "http://localhost:5173"},
        )
        assert response.status_code == 202
        url = response.json()["status_url"]
        assert response.headers["location"] == url
        assert "Location" in response.headers["access-control-expose-headers"]
        job = wait_for_job(client, url)
        assert job["kind"] == "raw_dataset_assembly"
        assert job["status"] == "completed"
        result = job["result"]
        assert isinstance(result, dict)
        assert result["preview"]["columns"] == ["datetime", "A2_Qin", "A1_Qin"]
        assert result["row_count"] == 3
        assert result["preview"]["truncated"] is True
        assert [p["dataset_id"] for p in result["parents"]] == [two, one]
        assert [
            p["quality_summary"]["absent_row_count"] for p in result["parameters"]
        ] == [2, 1]
        folder = (
            config.extraction_root / "raw-datasets" / "artifacts" / result["dataset_id"]
        )
        assert "1.1234567890123456789" in (folder / "data.csv").read_text()
        with (folder / "data.csv").open() as stream:
            data = list(csv.reader(stream))
        assert data[2][1:] == ["0", ""]
        with (folder / "quality.csv").open() as stream:
            masks = list(csv.reader(stream))
        assert [row[1:] for row in masks[1:]] == [
            ["absent", "observed"],
            ["observed", "absent"],
            ["absent", "source_null"],
        ]
        manifest = json.loads((folder / "manifest.json").read_text())
        assert "no common database snapshot" in manifest["consistency"]
        assert all(
            checksum(folder / name) == digest
            for name, digest in manifest["checksums"].items()
        )
        assert all(checksum(Path(path)) == digest for path, digest in before.items())
        assert len(reader.calls) == 2
        assert "synthetic-private-password" not in str(job) + str(manifest)
        invalid = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [result["dataset_id"]]}
        )
        assert invalid.status_code == 409
        assert invalid.json()["error"]["code"] == "dataset_stage_invalid"
    with TestClient(init_app(config, extraction_reader=reader)) as client:
        assert client.get(url).json() == job
        (folder / "quality.csv").write_text("corrupted")
        response = client.get(url)
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "dataset_artifact_unavailable"


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"dataset_ids": []},
        {"dataset_ids": ["../../secret"]},
        {"dataset_ids": [str(uuid4())] * 2},
        {"dataset_ids": [str(uuid4()) for _ in range(31)]},
        {"dataset_ids": [str(uuid4())], "sql": "private"},
    ],
)
def test_invalid_assembly_requests(tmp_path: Path, body: dict[str, object]) -> None:
    with TestClient(init_app(settings(tmp_path))) as client:
        response = client.post("/api/v1/raw-datasets", json=body)
        assert response.status_code == 422
        assert response.json() == {"error": {"code": "invalid_request"}}


def test_parent_validation_and_single_parameter_assembly(tmp_path: Path) -> None:
    config = settings(tmp_path)
    with TestClient(init_app(config, extraction_reader=Reader())) as client:
        missing = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [str(uuid4())]}
        )
        assert missing.status_code == 404
        assert missing.json()["error"]["code"] == "dataset_not_found"
        one, repeated = extract(client), extract(client)
        duplicate = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [one, repeated]}
        )
        assert duplicate.status_code == 409
        assert duplicate.json()["error"]["code"] == "duplicate_parameter"
        other_range = extract(client, "A2_Qin", end="2026-04-01T00:00:02")
        incompatible = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [one, other_range]}
        )
        assert incompatible.status_code == 409
        assert incompatible.json()["error"]["code"] == "dataset_inputs_incompatible"
        response = client.post("/api/v1/raw-datasets", json={"dataset_ids": [one]})
        assert (
            wait_for_job(client, response.json()["status_url"])["status"] == "completed"
        )
        folder = config.extraction_root / "artifacts" / one
        (folder / "records.jsonl").write_text("corrupted")
        damaged = client.post("/api/v1/raw-datasets", json={"dataset_ids": [one]})
        assert damaged.status_code == 503
        assert damaged.json()["error"]["code"] == "dataset_artifact_unavailable"


def test_handler_delegates_and_worker_availability() -> None:
    service, worker = Mock(spec=RawDatasetService), Mock(spec=RawDatasetWorker)
    identifier = str(uuid4())
    accepted = Accepted(job_id=identifier, status_url=f"/api/v1/jobs/{identifier}")
    service.submit.return_value = accepted
    worker.available = True
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(raw_dataset_router(service, worker))
    body = {"dataset_ids": [str(uuid4())]}
    with TestClient(app) as client:
        response = client.post("/raw-datasets", json=body)
        assert response.status_code == 202
        assert response.json() == accepted.model_dump()
        service.submit.assert_called_once_with(AssemblyRequest.model_validate(body))
        worker.available = False
        assert client.post("/raw-datasets", json=body).json() == {
            "error": {"code": "raw_dataset_worker_unavailable"}
        }


def test_assembly_storage_recovery_and_output_limits(tmp_path: Path) -> None:
    config = settings(tmp_path)
    with TestClient(init_app(config, extraction_reader=UnevenReader())) as client:
        ids = [extract(client), extract(client, "A2_Qin")]
    root = config.extraction_root / "raw-datasets"
    jobs = SqliteAssemblyJobRepository(root, 2)
    parent_repo = ExtractionParentRepository(
        SqliteJobRepository(config.extraction_root, 10),
        FileArtifactRepository(config.extraction_root, Limits()),
        jobs,
    )
    pinned = PinnedAssembly(
        parents=tuple(parent_repo.load(identifier) for identifier in ids)
    )
    running, queued = jobs.submit(pinned), jobs.submit(pinned)
    with pytest.raises(ApplicationError, match="raw_dataset_queue_full"):
        jobs.submit(pinned)
    assert jobs.claim() is not None
    jobs.recover()
    active, waiting = jobs.get(running), jobs.get(queued)
    assert active is not None and active.status == "interrupted"
    assert (
        active.error is not None
        and active.error.code == "raw_dataset_assembly_interrupted"
    )
    assert waiting is not None and waiting.status == "queued"
    for limits in (Limits(max_rows=2), Limits(max_bytes=1024)):
        artifacts = FileAssemblyArtifactRepository(root, config.extraction_root, limits)
        with pytest.raises(
            ApplicationError, match="raw_dataset_resource_limit_exceeded"
        ):
            artifacts.publish(str(uuid4()), pinned)
        assert not list((root / "artifacts").iterdir())
    with TestClient(init_app(config)) as client:
        assert wait_for_job(client, f"/api/v1/jobs/{queued}")["status"] == "completed"
        assert client.get(f"/api/v1/jobs/{running}").json()["status"] == "interrupted"
        with TestClient(init_app(config)) as second:
            response = second.post("/api/v1/raw-datasets", json={"dataset_ids": ids})
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "raw_dataset_worker_unavailable"


@pytest.mark.parametrize(
    "field,value",
    [
        ("connection_id", "other"),
        ("engine", "sqlite"),
        ("synthetic", True),
        ("mapping_id", "other"),
        ("mapping_revision", "2"),
        ("mapping_hash", "other"),
        ("source_hash", "other"),
        ("policy_version", "other"),
    ],
)
def test_service_rejects_incompatible_parent_identity(
    tmp_path: Path, field: str, value: object
) -> None:
    config = settings(tmp_path)
    with TestClient(init_app(config, extraction_reader=Reader())) as client:
        ids = [extract(client), extract(client, "A2_Qin")]
    jobs = SqliteAssemblyJobRepository(config.extraction_root / "raw-datasets", 10)
    repository = ExtractionParentRepository(
        SqliteJobRepository(config.extraction_root, 10),
        FileArtifactRepository(config.extraction_root, Limits()),
        jobs,
    )
    parents = [repository.load(identifier) for identifier in ids]
    if field in {"source_hash", "policy_version"}:
        parents[1] = parents[1].model_copy(update={field: value})
    else:
        parents[1] = parents[1].model_copy(
            update={"result": parents[1].result.model_copy(update={field: value})}
        )
    fake_parents, fake_jobs, fake_artifacts = Mock(), Mock(), Mock()
    fake_parents.load.side_effect = parents
    service = RawDatasetService(fake_parents, fake_jobs, fake_artifacts)
    with pytest.raises(ApplicationError, match="dataset_inputs_incompatible"):
        service.submit(AssemblyRequest.model_validate({"dataset_ids": ids}))
    fake_jobs.submit.assert_not_called()
    fake_artifacts.publish.assert_not_called()


def test_failed_parent_is_rejected(tmp_path: Path) -> None:
    reader = Reader()
    reader.error = RuntimeError("synthetic-private-password")
    with TestClient(init_app(settings(tmp_path), extraction_reader=reader)) as client:
        response = client.post("/api/v1/extractions", json=BODY)
        job = wait_for_job(client, response.json()["status_url"])
        assert job["status"] == "failed"
        response = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [job["job_id"]]}
        )
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "dataset_not_ready"


def test_queued_assembly_revalidates_frozen_parents(tmp_path: Path) -> None:
    config = settings(tmp_path)
    with TestClient(init_app(config, extraction_reader=Reader())) as client:
        identifier = extract(client)
    root = config.extraction_root / "raw-datasets"
    jobs = SqliteAssemblyJobRepository(root, 10)
    repository = ExtractionParentRepository(
        SqliteJobRepository(config.extraction_root, 10),
        FileArtifactRepository(config.extraction_root, Limits()),
        jobs,
    )
    parent = repository.load(identifier)
    job_id = jobs.submit(PinnedAssembly(parents=(parent,)))
    (config.extraction_root / "artifacts" / identifier / "data.csv").write_text(
        "damaged"
    )
    with TestClient(init_app(config)) as client:
        job = wait_for_job(client, f"/api/v1/jobs/{job_id}")
        assert job["status"] == "failed"
        assert job["result"] is None
        assert job["error"] == {"code": "dataset_artifact_unavailable"}
    assert not list((root / "artifacts").glob("*"))


def test_assembly_publication_failure_and_unexpected_errors_are_safe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = settings(tmp_path)
    with TestClient(init_app(config, extraction_reader=Reader())) as client:
        identifier = extract(client)

        def unavailable(self: Path, target: Path) -> Path:
            raise OSError("synthetic-private-path")

        monkeypatch.setattr(Path, "rename", unavailable)
        response = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [identifier]}
        )
        failed = wait_for_job(client, response.json()["status_url"])
        assert failed["status"] == "failed"
        assert failed["result"] is None
        assert failed["error"] == {"code": "artifact_write_failed"}

        def broken(
            self: FileAssemblyArtifactRepository, job_id: str, pinned: PinnedAssembly
        ) -> None:
            raise RuntimeError("synthetic-private-password")

        monkeypatch.setattr(FileAssemblyArtifactRepository, "publish", broken)
        response = client.post(
            "/api/v1/raw-datasets", json={"dataset_ids": [identifier]}
        )
        failed = wait_for_job(client, response.json()["status_url"])
        assert failed["error"] == {"code": "internal_error"}
        assert "synthetic-private" not in str(failed)
    assert not list((config.extraction_root / "raw-datasets" / "artifacts").iterdir())
