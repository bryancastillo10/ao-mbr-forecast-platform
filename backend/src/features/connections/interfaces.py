from typing import Protocol

from src.configs.settings import ConnectionProfile


class ProfileRepository(Protocol):
    def get(self, connection_id: str) -> ConnectionProfile | None: ...


class SourceProbeRepository(Protocol):
    def check_source(self, profile: ConnectionProfile) -> None: ...
