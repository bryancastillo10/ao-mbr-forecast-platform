import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from src.configs.settings import SqliteDemoProfile
from src.features.database_demo.generator import generate_database
from src.features.extractions.configuration import load_mappings
from src.main import init_app
from tests.test_app import IsolatedSettings
from tests.test_extractions import wait_for_job


def demo_settings(tmp_path: Path, database: Path) -> IsolatedSettings:
    mapping_file = (
        Path(__file__).resolve().parents[1] / "configs/demo-sensor-mapping.json"
    )
    return IsolatedSettings(
        extraction_mappings_file=mapping_file,
        extraction_root=tmp_path / "state",
        sqlite_demo_profiles={"demo-source": SqliteDemoProfile(path=database)},
    )


BODY = {
    "connection_id": "demo-source",
    "mapping_id": "demo-sensors",
    "mapping_revision": "1",
    "parameter_id": "A1_Qin",
    "start": "2026-04-01T00:00:00",
    "end": "2026-04-01T00:10:00",
}


def test_demo_extraction_inclusive_null_gap_and_unchanged_source(
    tmp_path: Path,
) -> None:
    database = generate_database(tmp_path / "source.sqlite3")
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    config = demo_settings(tmp_path, database)
    with TestClient(init_app(config)) as client:
        response = client.post("/api/v1/extractions", json=BODY)
        assert response.status_code == 202
        job = wait_for_job(client, response.json()["status_url"])
        assert job["status"] == "completed"
        result = job["result"]
        assert isinstance(result, dict)
        assert result["engine"] == "sqlite" and result["synthetic"] is True
        assert result["coverage"] == {
            "first_datetime": BODY["start"],
            "last_datetime": BODY["end"],
            "row_count": 10,
            "non_null_count": 9,
            "null_count": 1,
        }
        rows = result["preview"]["rows"]
        assert rows[3]["A1_Qin"] is None
        assert all(row["datetime"] != "2026-04-01T00:07:00" for row in rows)
        one = client.post("/api/v1/extractions", json={**BODY, "end": BODY["start"]})
        single = wait_for_job(client, one.json()["status_url"])
        assert isinstance(single["result"], dict)
        assert single["result"]["coverage"]["row_count"] == 1
    assert hashlib.sha256(database.read_bytes()).hexdigest() == before


def test_arbitrary_sqlite_file_is_not_a_demo_source(tmp_path: Path) -> None:
    import sqlite3
    from contextlib import closing

    database = tmp_path / "ordinary.sqlite3"
    with closing(sqlite3.connect(database)) as db:
        db.execute("CREATE TABLE ordinary (value REAL)")
    with TestClient(init_app(demo_settings(tmp_path, database))) as client:
        response = client.post("/api/v1/extractions", json=BODY)
        job = wait_for_job(client, response.json()["status_url"])
        assert job["status"] == "failed"
        assert job["result"] is None
        assert job["error"] == {"code": "source_read_failed"}


def test_demo_mapping_adapts_only_documented_column_differences() -> None:
    config_root = Path(__file__).resolve().parents[1] / "configs"
    (demo,) = load_mappings(config_root / "demo-sensor-mapping.json")
    (original,) = load_mappings(config_root / "sensor-mapping.example.json")
    assert demo.approved
    assert len(demo.parameters) == 30
    for source, adapted in zip(original.parameters, demo.parameters, strict=True):
        assert source.parameter_id == adapted.parameter_id
        assert adapted.column == ("DO" if source.column == "DO " else source.column)
        assert source.unit == adapted.unit
    assert json.loads((config_root / "demo-sensor-mapping.json").read_text())[0][
        "connection_ids"
    ] == ["demo-source"]
