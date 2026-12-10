"""Exercise the actual local HTTP API against the existing synthetic source.

Run from backend/: poetry run python -m scripts.demo_extraction_smoke
Starts an isolated temporary loopback server; never edits backend/.env or source.
"""

import csv
import hashlib
import json
import socket
import sqlite3
from contextlib import closing
from threading import Thread
from time import monotonic, sleep
from urllib.request import Request, urlopen

import uvicorn

from src.configs.settings import Settings, SqliteDemoProfile
from src.features.extractions.configuration import REPOSITORY_ROOT
from src.features.extractions.models import Limits
from src.features.extractions.repo import source_datetime
from src.main import init_app

BODY = {
    "connection_id": "demo-source",
    "mapping_id": "demo-sensors",
    "mapping_revision": "1",
    "parameter_id": "A1_Qin",
    "start": "2026-04-01T00:00:00",
    "end": "2026-04-01T00:10:00",
}


def main() -> None:
    database = REPOSITORY_ROOT / ".local/demo-source.sqlite3"
    state = REPOSITORY_ROOT / ".local/demo-extraction-smoke"
    before = hashlib.sha256(database.read_bytes()).hexdigest()
    settings = Settings(
        _env_file=None,
        sql_server_profiles={},
        sqlite_demo_profiles={"demo-source": SqliteDemoProfile(path=database)},
        extraction_mappings_file=REPOSITORY_ROOT
        / "backend/configs/demo-sensor-mapping.json",
        extraction_root=state,
        extraction_limits=Limits(),
    )
    app = init_app(settings)
    with closing(socket.socket()) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        base = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(
            uvicorn.Config(
                app,
                log_config=None,
                access_log=False,
                log_level="warning",
            )
        )
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 10
            while not server.started:
                if monotonic() > deadline or not thread.is_alive():
                    raise RuntimeError("Local smoke server did not start")
                sleep(0.02)
            request = Request(
                base + "/api/v1/extractions",
                data=json.dumps(BODY).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=5) as response:
                assert response.status == 202
                accepted = json.load(response)
                assert response.headers["Location"] == accepted["status_url"]
            deadline = monotonic() + 10
            while True:
                with urlopen(base + accepted["status_url"], timeout=5) as response:
                    job = json.load(response)
                if job["status"] in {"completed", "failed", "interrupted"}:
                    break
                if monotonic() > deadline:
                    raise RuntimeError("Demo extraction did not finish")
                sleep(0.02)
            assert job["status"] == "completed", job
            result = job["result"]
            assert result["engine"] == "sqlite" and result["synthetic"] is True
            with closing(
                sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
            ) as db:
                expected = [
                    {"datetime": stamp, "A1_Qin": row[2]}
                    for row in db.execute(
                        'SELECT DATA_DATE,DATA_TIME,A1_Qinto FROM "T02_0506A_SCADA" '
                        "ORDER BY DATA_DATE,DATA_TIME,DATA_ID"
                    )
                    if BODY["start"]
                    <= (stamp := source_datetime(row[0], row[1]).isoformat())
                    <= BODY["end"]
                ]
            assert result["preview"]["rows"] == expected
            assert result["coverage"]["row_count"] == len(expected) == 10
            assert result["coverage"]["null_count"] == 1
            assert expected[0]["datetime"] == BODY["start"]
            assert expected[-1]["datetime"] == BODY["end"]
            artifact = state / "artifacts" / result["dataset_id"] / "data.csv"
            with artifact.open(newline="") as stream:
                stored = list(csv.DictReader(stream))
            assert len(stored) == len(expected)
            for raw, wanted in zip(stored, expected, strict=True):
                assert raw["datetime"] == wanted["datetime"]
                assert (float(raw["A1_Qin"]) if raw["A1_Qin"] else None) == wanted[
                    "A1_Qin"
                ]
            assert hashlib.sha256(database.read_bytes()).hexdigest() == before
            report = {
                "request": BODY,
                "submission_status": 202,
                "job": job,
                "matches_source": True,
                "source_unchanged": True,
            }
            (state / "report.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report, indent=2))
        finally:
            server.should_exit = True
            thread.join(10)
            if thread.is_alive():
                raise RuntimeError("Local smoke server did not stop")


if __name__ == "__main__":
    main()
