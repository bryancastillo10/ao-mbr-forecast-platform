"""Read-only local demo probe; never creates or generates a database."""

import sqlite3
from contextlib import closing
from pathlib import Path

from src.configs.settings import ConnectionProfile, SqliteDemoProfile
from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.connections.repo import SqlServerProbeRepository

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


class SqliteDemoProbeRepository:
    def check_source(self, profile: SqliteDemoProfile) -> None:
        path = profile.path
        if not path.is_absolute():
            path = REPOSITORY_ROOT / path
        source_probe_started = False
        try:
            uri = path.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=5)) as connection:
                connection.execute("PRAGMA query_only = ON")
                connection.execute("PRAGMA trusted_schema = OFF")
                connection.execute("SELECT 1").fetchone()
                source_probe_started = True
                table = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
                    (profile.source_table,),
                ).fetchone()
                columns = {
                    row[1]
                    for row in connection.execute(
                        f'PRAGMA table_info("{profile.source_table}")'
                    )
                }
                # Validate existence explicitly: SQLite double quotes can otherwise
                # turn an unknown column into a string literal instead of failing.
                if table is None or profile.source_column not in columns:
                    raise ConnectionProbeError(ConnectionErrorCode.SOURCE_READ_FAILED)
                connection.execute(
                    f'SELECT "{profile.source_column}" '
                    f'FROM "{profile.source_table}" LIMIT 1'
                ).fetchone()
        except (OSError, ValueError, sqlite3.Error):  # fmt: skip
            code = (
                ConnectionErrorCode.SOURCE_READ_FAILED
                if source_probe_started
                else ConnectionErrorCode.UNREACHABLE
            )
            raise ConnectionProbeError(code) from None


class ConfiguredSourceProbeRepository:
    def check_source(self, profile: ConnectionProfile) -> None:
        if isinstance(profile, SqliteDemoProfile):
            SqliteDemoProbeRepository().check_source(profile)
        else:
            SqlServerProbeRepository().check_source(profile)
