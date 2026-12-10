"""Development-only reader for the versioned synthetic SQLite fixture."""

import json
import sqlite3
from collections.abc import Generator
from contextlib import closing
from time import monotonic

from src.configs.settings import ConnectionProfile, SqliteDemoProfile
from src.errors.exceptions import ApplicationError
from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.extractions.configuration import repository_path
from src.features.extractions.errors import fail
from src.features.extractions.interfaces import SourceRow
from src.features.extractions.models import (
    ExtractionRequest,
    Limits,
    MappingProfile,
    Parameter,
)
from src.features.extractions.repo import SqlServerReader, source_datetime


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


class SqliteDemoReader:
    def __init__(self, limits: Limits) -> None:
        self.limits = limits

    def read(
        self,
        profile: SqliteDemoProfile,
        mapping: MappingProfile,
        parameter: Parameter,
        request: ExtractionRequest,
    ) -> Generator[SourceRow]:
        started = monotonic()
        opened = False
        timestamp_error: ApplicationError | None = None

        def stamp(day: object, clock: object) -> str:
            nonlocal timestamp_error
            try:
                return source_datetime(day, clock).isoformat(timespec="microseconds")
            except ApplicationError as exc:
                timestamp_error = exc
                raise

        def expired() -> bool:
            return monotonic() - started > self.limits.max_seconds

        try:
            path = repository_path(profile.path).resolve()
            with closing(
                sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)
            ) as db:
                opened = True
                db.execute("PRAGMA query_only = ON")
                db.execute("PRAGMA trusted_schema = OFF")
                db.set_progress_handler(expired, 1000)
                # Never treat arbitrary SQLite files as supported plant sources.
                fixture_row = db.execute(
                    "SELECT manifest FROM demo_metadata"
                ).fetchone()
                if fixture_row is None:
                    raise fail("source_schema_invalid")
                fixture = json.loads(fixture_row[0])
                if (
                    fixture.get("synthetic") is not True
                    or fixture.get("fixture_version") != "1"
                ):
                    raise fail("source_schema_invalid")
                if mapping.schema_name != "dbo":
                    raise fail("source_schema_invalid")
                table = db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (parameter.table,),
                ).fetchone()
                columns = {
                    row[1]
                    for row in db.execute(
                        f"PRAGMA table_info({quote(parameter.table)})"
                    )
                }
                required = (
                    mapping.id_column,
                    mapping.date_column,
                    mapping.time_column,
                    parameter.column,
                )
                if table is None or any(name not in columns for name in required):
                    raise fail("source_schema_invalid")
                record, day, clock, value = map(quote, required)
                db.create_function("exact_stamp", 2, stamp, deterministic=True)
                query = (
                    f"SELECT {record},{day},{clock},{value},"
                    f"exact_stamp({day},{clock}) AS stamp "
                    f"FROM {quote(parameter.table)} "
                    f"WHERE exact_stamp({day},{clock}) >= ? "
                    f"AND exact_stamp({day},{clock}) <= ? "
                    f"ORDER BY stamp,{record} LIMIT ?"
                )
                with closing(
                    db.execute(
                        query,
                        (
                            request.start.isoformat(timespec="microseconds"),
                            request.end.isoformat(timespec="microseconds"),
                            self.limits.max_rows + 1,
                        ),
                    )
                ) as cursor:
                    while batch := cursor.fetchmany(256):
                        for row in batch:
                            if expired():
                                raise fail("extraction_resource_limit_exceeded")
                            if not isinstance(row[0], (int, str)):
                                raise fail("source_value_invalid")
                            yield SourceRow(
                                row[0],
                                row[1],
                                row[2],
                                source_datetime(row[1], row[2]),
                                row[3],
                            )
        except OSError, ValueError, TypeError, sqlite3.Error:
            if timestamp_error is not None:
                raise fail("source_timestamp_invalid") from None
            if expired():
                raise fail("extraction_resource_limit_exceeded") from None
            code = (
                ConnectionErrorCode.SOURCE_READ_FAILED
                if opened
                else ConnectionErrorCode.UNREACHABLE
            )
            raise ConnectionProbeError(code) from None


class ConfiguredSourceReader:
    def __init__(self, limits: Limits) -> None:
        self.sqlserver = SqlServerReader(limits)
        self.sqlite = SqliteDemoReader(limits)

    def read(
        self,
        profile: ConnectionProfile,
        mapping: MappingProfile,
        parameter: Parameter,
        request: ExtractionRequest,
    ) -> Generator[SourceRow]:
        if isinstance(profile, SqliteDemoProfile):
            yield from self.sqlite.read(profile, mapping, parameter, request)
        else:
            yield from self.sqlserver.read(profile, mapping, parameter, request)
