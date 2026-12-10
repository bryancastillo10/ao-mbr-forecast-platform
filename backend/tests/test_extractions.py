import json
import logging
from collections.abc import Generator
from decimal import Decimal
from pathlib import Path
from threading import Event
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from src.configs.settings import ConnectionProfile, SqlServerProfile
from src.features.extractions.artifacts import checksum
from src.features.extractions.interfaces import SourceRow
from src.features.extractions.models import (
    ExtractionRequest,
    Limits,
    MappingProfile,
    Parameter,
)
from src.main import init_app
from tests.test_app import IsolatedSettings

BODY = {
    "connection_id": "plant-source",
    "mapping_id": "plant-sensors",
    "mapping_revision": "1",
    "parameter_id": "A1_Qin",
    "start": "2026-04-01T00:00:00",
    "end": "2026-04-01T00:00:01.123456",
}
PROFILE = SqlServerProfile(
    host="example.invalid",
    database="synthetic",
    username="reader",
    password=SecretStr("synthetic-private-password"),
    source_table="Probe",
    source_column="Value",
)
MAPPING = MappingProfile(
    mapping_id="plant-sensors",
    revision="1",
    approved=True,
    connection_ids=("plant-source",),
    schema_name="dbo",
    parameters=(
        Parameter(
            parameter_id="A1_Qin",
            table="Measurements",
            column="Value",
            unit="m3/hour",
            description="A1 Flow",
            full_tag="synthetic-a1",
            section="A1",
        ),
        Parameter(
            parameter_id="A2_Qin",
            table="Measurements",
            column="Other",
            unit="m3/hour",
            description="A2 Flow",
            full_tag="synthetic-a2",
            section="A2",
        ),
    ),
)


def settings(
    tmp_path: Path,
    mapping: MappingProfile = MAPPING,
    extraction_limits: Limits | None = None,
) -> IsolatedSettings:
    mapping_file = tmp_path / "mapping.json"
    mapping_file.write_text("[" + mapping.model_dump_json() + "]")
    return IsolatedSettings(
        extraction_mappings_file=mapping_file,
        extraction_root=tmp_path / "state",
        sql_server_profiles={"plant-source": PROFILE},
        extraction_limits=extraction_limits
        if extraction_limits is not None
        else Limits(),
    )


class Reader:
    def __init__(self) -> None:
        self.calls: list[ExtractionRequest] = []
        self.error: Exception | None = None

    def read(
        self,
        profile: ConnectionProfile,
        mapping: MappingProfile,
        parameter: Parameter,
        request: ExtractionRequest,
    ) -> Generator[SourceRow]:
        self.calls.append(request)
        if self.error:
            raise self.error
        yield SourceRow(
            1, "2026-04-01", "00:00:00", request.start, Decimal("1.1234567890123456789")
        )
        yield SourceRow(2, "2026-04-01", "00:00:01.123456", request.end, None)


def wait_for_job(client: TestClient, url: str) -> dict[str, object]:
    deadline = monotonic() + 5
    while monotonic() < deadline:
        response = client.get(url)
        assert response.status_code == 200
        job: dict[str, object] = response.json()
        if job["status"] in {"completed", "failed", "interrupted"}:
            return job
        sleep(0.01)
    raise AssertionError("Job did not finish")


def test_extraction_publishes_exact_raw_data_and_survives_restart(
    tmp_path: Path,
) -> None:
    config = settings(tmp_path, extraction_limits=Limits(preview_rows=1))
    reader = Reader()
    with TestClient(init_app(config, extraction_reader=reader)) as client:
        catalog = client.get(
            "/api/v1/parameters",
            params={
                k: BODY[k]
                for k in (
                    "connection_id",
                    "mapping_id",
                    "mapping_revision",
                )
            },
        )
        assert catalog.status_code == 200
        assert [p["parameter_id"] for p in catalog.json()["parameters"]] == [
            "A1_Qin",
            "A2_Qin",
        ]
        accepted = client.post(
            "/api/v1/extractions",
            json=BODY,
            headers={"Origin": "http://localhost:5173"},
        )
        assert accepted.status_code == 202
        url = accepted.json()["status_url"]
        assert accepted.headers["location"] == url
        assert "Location" in accepted.headers["access-control-expose-headers"]
        job = wait_for_job(client, url)
        assert job["status"] == "completed"
        result = job["result"]
        assert isinstance(result, dict)
        assert result["coverage"] == {
            "first_datetime": BODY["start"],
            "last_datetime": BODY["end"],
            "row_count": 2,
            "null_count": 1,
            "non_null_count": 1,
        }
        assert result["preview"]["truncated"] is True
        assert result["preview"]["columns"] == ["datetime", "A1_Qin"]
        folder = config.extraction_root / "artifacts" / result["dataset_id"]
        csv = (folder / "data.csv").read_text()
        assert "1.1234567890123456789" in csv
        assert csv.endswith(BODY["end"] + ",\n")
        records = [
            json.loads(line)
            for line in (folder / "records.jsonl").read_text().splitlines()
        ]
        assert [r["data_id"] for r in records] == [1, 2]
        assert records[1]["source_null"] is True
        manifest = json.loads((folder / "manifest.json").read_text())
        for name, digest in manifest["checksums"].items():
            assert checksum(folder / name) == digest
        second = client.post(
            "/api/v1/extractions", json={**BODY, "parameter_id": "A2_Qin"}
        )
        other = wait_for_job(client, second.json()["status_url"])
        assert isinstance(other["result"], dict)
        assert other["result"]["alias"] == "A2_Qin"
        assert other["result"]["dataset_id"] != result["dataset_id"]
        assert reader.calls[0].start == reader.calls[1].start
        assert "synthetic-private-password" not in str(job) + str(manifest)
    with TestClient(init_app(config, extraction_reader=Reader())) as client:
        assert client.get(url).json() == job
        (folder / "data.csv").write_text("corrupted")
        corrupted = client.get(url)
        assert corrupted.status_code == 503
        assert corrupted.json()["error"]["code"] == "dataset_artifact_unavailable"


@pytest.mark.parametrize(
    "change",
    [
        {"start": "2026-04-02T00:00:00"},
        {"start": "2026-04-01"},
        {"start": "2026-04-01T00:00:00Z"},
        {"end": "2026-04-01T00:00:00+08:00"},
        {"start": "2026-04-01T00:00:00.1234567"},
        {"start": 123},
        {"parameter_id": ["A1_Qin", "A2_Qin"]},
        {"table": "secret-table"},
    ],
)
def test_invalid_requests_do_not_read_source(
    tmp_path: Path, change: dict[str, object]
) -> None:
    reader = Reader()
    with TestClient(init_app(settings(tmp_path), extraction_reader=reader)) as client:
        response = client.post("/api/v1/extractions", json={**BODY, **change})
        assert response.status_code == 422
        assert response.json() == {"error": {"code": "invalid_request"}}
    assert reader.calls == []


@pytest.mark.parametrize(
    ("change", "status", "code"),
    [
        ({"connection_id": "missing"}, 404, "connection_profile_not_found"),
        ({"mapping_revision": "missing"}, 404, "mapping_revision_not_found"),
        ({"parameter_id": "a1_qin"}, 404, "parameter_not_found"),
        ({"end": "2026-06-01T00:00:00"}, 422, "extraction_range_limit_exceeded"),
    ],
)
def test_selection_failures(
    tmp_path: Path, change: dict[str, str], status: int, code: str
) -> None:
    with TestClient(init_app(settings(tmp_path), extraction_reader=Reader())) as client:
        response = client.post("/api/v1/extractions", json={**BODY, **change})
        assert response.status_code == status
        assert response.json() == {"error": {"code": code}}


def test_mapping_approval_and_connection_binding(tmp_path: Path) -> None:
    changes: list[tuple[dict[str, object], str]] = [
        ({"approved": False}, "mapping_not_approved"),
        ({"connection_ids": ("other",)}, "mapping_connection_mismatch"),
    ]
    for change, code in changes:
        with TestClient(
            init_app(settings(tmp_path, MAPPING.model_copy(update=change)))
        ) as client:
            response = client.post("/api/v1/extractions", json=BODY)
            assert response.status_code == 409
            assert response.json() == {"error": {"code": code}}


def test_worker_redacts_unexpected_failure(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    reader = Reader()
    reader.error = RuntimeError("synthetic-private-password")
    with (
        caplog.at_level(logging.ERROR),
        TestClient(init_app(settings(tmp_path), extraction_reader=reader)) as client,
    ):
        response = client.post("/api/v1/extractions", json=BODY)
        job = wait_for_job(client, response.json()["status_url"])
        assert job["status"] == "failed"
        assert job["result"] is None
        assert job["error"] == {"code": "internal_error"}
        assert (
            client.get("/api/v1/jobs/00000000-0000-0000-0000-000000000000").status_code
            == 404
        )
    assert "synthetic-private-password" not in str(job) + caplog.text
    assert not list((tmp_path / "state" / "artifacts").glob(".pending-*"))


def test_queue_is_nonblocking_and_bounded(tmp_path: Path) -> None:
    entered, release = Event(), Event()

    class SlowReader(Reader):
        def read(
            self,
            profile: ConnectionProfile,
            mapping: MappingProfile,
            parameter: Parameter,
            request: ExtractionRequest,
        ) -> Generator[SourceRow]:
            entered.set()
            assert release.wait(5)
            yield from super().read(profile, mapping, parameter, request)

    config = settings(tmp_path, extraction_limits=Limits(max_pending_jobs=1))
    with TestClient(init_app(config, extraction_reader=SlowReader())) as client:
        try:
            response = client.post("/api/v1/extractions", json=BODY)
            assert response.status_code == 202
            assert entered.wait(2)
            assert client.get("/health").json() == {"status": "ok"}
            second = client.post("/api/v1/extractions", json=BODY)
            assert second.status_code == 503
            assert second.json()["error"]["code"] == "extraction_queue_full"
        finally:
            release.set()
        assert (
            wait_for_job(client, response.json()["status_url"])["status"] == "completed"
        )


def test_missing_sqlite_source_is_a_safe_failed_job(tmp_path: Path) -> None:
    from src.configs.settings import SqliteDemoProfile

    config = settings(tmp_path).model_copy(
        update={
            "sql_server_profiles": {},
            "sqlite_demo_profiles": {
                "plant-source": SqliteDemoProfile(path=tmp_path / "unused")
            },
        }
    )
    with TestClient(init_app(config)) as client:
        response = client.post("/api/v1/extractions", json=BODY)
        assert response.status_code == 202
        job = wait_for_job(client, response.json()["status_url"])
        assert job["status"] == "failed"
        assert job["error"] == {"code": "database_unreachable"}
