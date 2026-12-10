from collections.abc import Mapping
from contextlib import closing

from src.configs.settings import ConnectionProfile, SqlServerProfile
from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError

LOGIN_TIMEOUT_SECONDS = 5
QUERY_TIMEOUT_SECONDS = 5


class SettingsProfileRepository:
    def __init__(self, profiles: Mapping[str, ConnectionProfile]) -> None:
        self.profiles = profiles

    def get(self, connection_id: str) -> ConnectionProfile | None:
        return self.profiles.get(connection_id)


def _odbc_value(value: str) -> str:
    return "{" + value.replace("}", "}}") + "}"


def _connection_string(profile: SqlServerProfile) -> str:
    return ";".join(
        (
            "DRIVER={ODBC Driver 18 for SQL Server}",
            f"SERVER=tcp:{profile.host},{profile.port}",
            f"DATABASE={_odbc_value(profile.database)}",
            f"UID={_odbc_value(profile.username)}",
            f"PWD={_odbc_value(profile.password.get_secret_value())}",
            "Authentication=SqlPassword",
            "Encrypt=yes",
            "TrustServerCertificate=no",
            "ConnectRetryCount=0",
        )
    )


def _error_code(error: Exception, source_probe_started: bool) -> ConnectionErrorCode:
    state = str(error.args[0]) if error.args else ""
    diagnostic = str(error).lower()
    if state in {"IM002", "IM003"} or (
        state == "01000" and "can't open lib" in diagnostic
    ):
        return ConnectionErrorCode.DRIVER_UNAVAILABLE
    if state in {"HYT00", "HYT01", "S1T00"}:
        return ConnectionErrorCode.TIMEOUT
    if state == "28000":
        return ConnectionErrorCode.AUTH_FAILED
    if state.startswith("08"):
        if any(word in diagnostic for word in ("certificate", "ssl provider", "tls")):
            return ConnectionErrorCode.TLS_FAILED
        return ConnectionErrorCode.UNREACHABLE
    if source_probe_started:
        return ConnectionErrorCode.SOURCE_READ_FAILED
    return ConnectionErrorCode.UNREACHABLE


class SqlServerProbeRepository:
    def check_source(self, profile: SqlServerProfile) -> None:
        try:
            import pyodbc
        except ImportError:
            raise ConnectionProbeError(ConnectionErrorCode.DRIVER_UNAVAILABLE) from None

        source_probe_started = False
        try:
            with closing(
                pyodbc.connect(
                    _connection_string(profile),
                    timeout=LOGIN_TIMEOUT_SECONDS,
                    autocommit=True,
                )
            ) as connection:
                connection.timeout = QUERY_TIMEOUT_SECONDS
                with closing(connection.cursor()) as cursor:
                    cursor.execute("SELECT 1").fetchone()
                    source_probe_started = True
                    # Profile identifiers are administrator-approved and validated.
                    cursor.execute(
                        f"SELECT TOP (1) [{profile.source_column}] "
                        f"FROM [{profile.source_schema}].[{profile.source_table}]"
                    ).fetchone()
        except pyodbc.Error as error:
            raise ConnectionProbeError(
                _error_code(error, source_probe_started)
            ) from None
