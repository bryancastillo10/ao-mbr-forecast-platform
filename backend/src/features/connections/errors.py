from enum import StrEnum

from src.errors.exceptions import ApplicationError


class ConnectionErrorCode(StrEnum):
    PROFILE_NOT_FOUND = "connection_profile_not_found"
    NOT_CONFIGURED = "connection_not_configured"
    DRIVER_UNAVAILABLE = "database_driver_unavailable"
    UNREACHABLE = "database_unreachable"
    TIMEOUT = "database_timeout"
    TLS_FAILED = "database_tls_failed"
    AUTH_FAILED = "database_auth_failed"
    SOURCE_READ_FAILED = "source_read_failed"


class ConnectionProbeError(ApplicationError):
    def __init__(self, code: ConnectionErrorCode) -> None:
        self.code = code
        super().__init__(code)
