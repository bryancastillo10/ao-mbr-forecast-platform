from datetime import date, datetime, time
from pathlib import Path
from unittest.mock import Mock

import pyodbc
import pytest

from src.errors.exceptions import ApplicationError
from src.features.extractions.models import ExtractionRequest, Limits
from src.features.extractions.repo import SqlServerReader, source_datetime
from tests.test_extractions import BODY, MAPPING, PROFILE, settings, wait_for_job


def test_sql_reader_through_submission_job_and_artifact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from fastapi.testclient import TestClient

    from src.main import init_app

    connection, cursor = driver(monkeypatch)
    with TestClient(init_app(settings(tmp_path))) as client:
        response = client.post("/api/v1/extractions", json=BODY)
        assert response.status_code == 202
        completed = wait_for_job(client, response.json()["status_url"])
        assert completed["status"] == "completed"
        result = completed["result"]
        assert isinstance(result, dict)
        assert result["coverage"]["row_count"] == 2
        assert result["preview"]["rows"][1]["A1_Qin"] is None
    cursor.close.assert_called_once()
    connection.close.assert_called_once()


def driver(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, Mock]:
    cursor = Mock()
    cursor.fetchall.return_value = [
        ("DATA_ID", "int", None),
        ("DATA_DATE", "date", None),
        ("DATA_TIME", "time", 6),
        ("Value", "decimal", None),
    ]
    cursor.fetchmany.side_effect = [
        [
            (1, date(2026, 4, 1), time(), 3.5),
            (2, date(2026, 4, 1), time(0, 0, 1, 123456), None),
        ],
        [],
    ]
    connection = Mock()
    connection.cursor.return_value = cursor
    monkeypatch.setattr(pyodbc, "connect", Mock(return_value=connection))
    return connection, cursor


def test_reader_parameters_exact_boundaries_and_cleanup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connection, cursor = driver(monkeypatch)
    request = ExtractionRequest.model_validate(BODY)
    rows = list(
        SqlServerReader(Limits()).read(PROFILE, MAPPING, MAPPING.parameters[0], request)
    )
    assert [r.timestamp for r in rows] == [request.start, request.end]
    assert rows[1].value is None
    discovery = cursor.execute.call_args_list[0].args
    assert discovery[1:] == ("dbo", "Measurements")
    query = cursor.execute.call_args_list[1].args
    assert "[dbo].[Measurements]" in query[0]
    assert "[Value]" in query[0]
    assert "CAST(? AS time)" in query[0]
    assert "2026-04-01" not in query[0]
    assert query[1:] == (
        request.start.date(),
        request.end.date(),
        request.start.date(),
        request.start.time().isoformat(),
        request.end.date(),
        request.end.time().isoformat(),
    )
    assert connection.timeout == 10
    cursor.close.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize(
    "columns",
    [
        [("Value", "decimal", None)],
        [
            ("DATA_ID", "int", None),
            ("DATA_DATE", "date", None),
            ("DATA_TIME", "time", 7),
            ("Value", "decimal", None),
        ],
        [
            ("DATA_ID", "int", None),
            ("DATA_DATE", "date", None),
            ("DATA_TIME", "time", 6),
            ("Value", "varchar", None),
        ],
    ],
)
def test_invalid_schema_never_queries_measurements(
    monkeypatch: pytest.MonkeyPatch, columns: list[tuple[str, str, int | None]]
) -> None:
    connection, cursor = driver(monkeypatch)
    cursor.fetchall.return_value = columns
    with pytest.raises(ApplicationError) as error:
        list(
            SqlServerReader(Limits()).read(
                PROFILE,
                MAPPING,
                MAPPING.parameters[0],
                ExtractionRequest.model_validate(BODY),
            )
        )
    assert error.value.code == "source_schema_invalid"
    assert cursor.execute.call_count == 1
    cursor.close.assert_called_once()
    connection.close.assert_called_once()


def test_read_failure_and_early_close_release_resources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for broken in (False, True):
        connection, cursor = driver(monkeypatch)
        if broken:
            cursor.fetchmany.side_effect = pyodbc.Error("HYT00", "synthetic-secret")
        stream = SqlServerReader(Limits()).read(
            PROFILE,
            MAPPING,
            MAPPING.parameters[0],
            ExtractionRequest.model_validate(BODY),
        )
        if broken:
            with pytest.raises(ApplicationError) as error:
                next(stream)
            assert error.value.code == "database_timeout"
        else:
            next(stream)
            stream.close()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()


@pytest.mark.parametrize(
    ("day", "clock"),
    [
        ("2026-04-01", "00:00:00.1234567"),
        ("2026-04-01", "00:00:00+08:00"),
        (datetime(2026, 4, 1, 12), time()),
        (None, time()),
        ("2026-04-31", "00:00:00"),
    ],
)
def test_timestamp_conversion_rejects_ambiguous_or_lossy_values(
    day: object, clock: object
) -> None:
    with pytest.raises(ApplicationError) as error:
        source_datetime(day, clock)
    assert error.value.code == "source_timestamp_invalid"
