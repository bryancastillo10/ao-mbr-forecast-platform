from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints


class ConnectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    connection_id: (
        Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")] | None
    ) = None


class ConnectionChecks(BaseModel):
    database_access: Literal["passed"] = "passed"
    source_read: Literal["passed"] = "passed"


class ConnectionResponse(BaseModel):
    connection_id: str
    engine: Literal["sqlserver", "sqlite"]
    status: Literal["connected"] = "connected"
    checks: ConnectionChecks
