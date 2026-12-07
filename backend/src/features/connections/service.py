from src.features.connections.errors import ConnectionErrorCode, ConnectionProbeError
from src.features.connections.interfaces import ProfileRepository, SourceProbeRepository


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

    def test_connection(self, connection_id: str | None) -> str:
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
        return profile_id
