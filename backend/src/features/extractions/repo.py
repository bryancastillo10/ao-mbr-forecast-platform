"""Read-only SQL Server extraction with discovered, quoted identifiers."""

import re
from collections.abc import Generator
from contextlib import closing
from datetime import date, datetime, time
from time import monotonic

from src.configs.settings import SqlServerProfile
from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.connections.repo import _connection_string, _error_code
from src.features.extractions.errors import fail
from src.features.extractions.interfaces import SourceRow
from src.features.extractions.models import (
    ExtractionRequest,
    Limits,
    MappingProfile,
    Parameter,
)


def quote(identifier: str) -> str:
    return "[" + identifier.replace("]", "]]") + "]"


def source_datetime(raw_date: object, raw_time: object) -> datetime:
    try:
        if isinstance(raw_date, datetime):
            if raw_date.tzinfo is not None or raw_date.time() != time():
                raise ValueError
            day = raw_date.date()
        elif isinstance(raw_date, date):
            day = raw_date
        elif isinstance(raw_date, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
            day = date.fromisoformat(raw_date)
        else:
            raise ValueError
        if isinstance(raw_time, time):
            clock = raw_time
        elif isinstance(raw_time, str) and re.fullmatch(
            r"\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?", raw_time
        ):
            clock = time.fromisoformat(raw_time)
        else:
            raise ValueError
        if clock.tzinfo is not None:
            raise ValueError
        return datetime.combine(day, clock)
    except ValueError:
        raise fail("source_timestamp_invalid") from None


class SqlServerReader:
    def __init__(self, limits: Limits) -> None:
        self.limits = limits

    def read(
        self,
        profile: SqlServerProfile,
        mapping: MappingProfile,
        parameter: Parameter,
        request: ExtractionRequest,
    ) -> Generator[SourceRow]:
        try:
            import pyodbc
        except ImportError:
            raise ConnectionProbeError(ConnectionErrorCode.DRIVER_UNAVAILABLE) from None
        started = monotonic()
        reading = False
        try:
            with closing(
                pyodbc.connect(_connection_string(profile), timeout=5, autocommit=True)
            ) as connection:
                connection.timeout = self.limits.query_timeout
                with closing(connection.cursor()) as cursor:
                    reading = True
                    cursor.execute(
                        "SELECT COLUMN_NAME, DATA_TYPE, DATETIME_PRECISION "
                        "FROM INFORMATION_SCHEMA.COLUMNS "
                        "WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?",
                        mapping.schema_name,
                        parameter.table,
                    )
                    columns = {row[0]: (row[1], row[2]) for row in cursor.fetchall()}
                    required = (
                        mapping.id_column,
                        mapping.date_column,
                        mapping.time_column,
                        parameter.column,
                    )
                    if any(name not in columns for name in required):
                        raise fail("source_schema_invalid")
                    # pyodbc/Python time supports microseconds, not SQL time(7).
                    for name in (mapping.date_column, mapping.time_column):
                        kind, precision = columns[name]
                        if kind in {"datetimeoffset"} or (
                            precision is not None and precision > 6
                        ):
                            raise fail("source_schema_invalid")
                    if columns[parameter.column][0] not in {
                        "tinyint",
                        "smallint",
                        "int",
                        "bigint",
                        "decimal",
                        "numeric",
                        "float",
                        "real",
                        "money",
                        "smallmoney",
                    }:
                        raise fail("source_schema_invalid")
                    record, day, clock, value = map(quote, required)
                    # TOP bounds source work as well as the streamed output.
                    query = (
                        f"SELECT TOP ({self.limits.max_rows + 1}) "
                        f"{record}, {day}, {clock}, {value} "
                        f"FROM {quote(mapping.schema_name)}.{quote(parameter.table)} "
                        f"WHERE CAST({day} AS date) >= ? "
                        f"AND CAST({day} AS date) <= ? "
                        f"AND (CAST({day} AS date) > ? OR "
                        f"CAST({clock} AS time) >= CAST(? AS time)) "
                        f"AND (CAST({day} AS date) < ? OR "
                        f"CAST({clock} AS time) <= CAST(? AS time)) "
                        f"ORDER BY CAST({day} AS date), CAST({clock} AS time), {record}"
                    )
                    cursor.execute(
                        query,
                        request.start.date(),
                        request.end.date(),
                        request.start.date(),
                        request.start.time().isoformat(),
                        request.end.date(),
                        request.end.time().isoformat(),
                    )
                    while batch := cursor.fetchmany(256):
                        for row in batch:
                            if monotonic() - started > self.limits.max_seconds:
                                raise fail("extraction_resource_limit_exceeded")
                            if not isinstance(row[0], (int, str)) or isinstance(
                                row[0], bool
                            ):
                                raise fail("source_value_invalid")
                            yield SourceRow(
                                row[0],
                                str(row[1]),
                                str(row[2]),
                                source_datetime(row[1], row[2]),
                                row[3],
                            )
        except pyodbc.Error as error:
            raise ConnectionProbeError(_error_code(error, reading)) from None
