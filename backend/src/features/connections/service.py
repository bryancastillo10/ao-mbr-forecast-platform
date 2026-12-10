from dataclasses import dataclass
from typing import Literal

from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.connections.interfaces import ProfileRepository, SourceProbeRepository


@dataclass(frozen=True)
class ConnectionResult:
    connection_id: str
    engine: Literal["sqlserver", "sqlite"]


class ConnectionService:
    def __init__(
        self,
        profiles: ProfileRepository,
        probe: SourceProbeRepository,
        default_connection_id: str,
    ) -> None:
        self.profiles = profiles
        self.probe = probe
        self.default_connection_id = default_connection_id

    def test_connection(self, connection_id: str | None) -> ConnectionResult:
        profile_id = connection_id or self.default_connection_id
        profile = self.profiles.get(profile_id)
        if profile is None:
            code = (
                ConnectionErrorCode.NOT_CONFIGURED
                if profile_id == self.default_connection_id
                else ConnectionErrorCode.PROFILE_NOT_FOUND
            )
            raise ConnectionProbeError(code)
        self.probe.check_source(profile)
        return ConnectionResult(profile_id, profile.engine)
