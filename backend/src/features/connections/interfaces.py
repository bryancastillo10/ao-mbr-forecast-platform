from typing import Protocol

from src.configs.settings import SqlServerProfile


class ProfileRepository(Protocol):
    def get(self, connection_id: str) -> SqlServerProfile | None: ...


class SourceProbeRepository(Protocol):
    def check_source(self, profile: SqlServerProfile) -> None: ...
