"""Environment configuration; database credentials are not needed at startup."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field, SecretStr, StringConstraints, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.features.extractions.models import Limits

SqlIdentifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
]


class SqlServerProfile(BaseModel):
    engine: Literal["sqlserver"] = "sqlserver"
    host: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]+$")]
    port: int = Field(default=1433, ge=1, le=65535)
    database: str = Field(min_length=1)
    username: str = Field(min_length=1)
    password: SecretStr = Field(min_length=1)
    source_schema: SqlIdentifier = "dbo"
    source_table: SqlIdentifier
    source_column: SqlIdentifier


class SqliteDemoProfile(BaseModel):
    engine: Literal["sqlite"] = "sqlite"
    path: Path
    source_table: SqlIdentifier = "T02_0506A_SCADA"
    source_column: SqlIdentifier = "A1_Qinto"


ConnectionProfile = SqlServerProfile | SqliteDemoProfile


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AO_MBR_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="forbid",
        hide_input_in_errors=True,
    )

    app_name: str = "AO-MBR Backend"
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    default_connection_id: str = "plant-source"
    sql_server_profiles: dict[str, SqlServerProfile] = Field(default_factory=dict)
    sqlite_demo_profiles: dict[str, SqliteDemoProfile] = Field(default_factory=dict)
    extraction_mappings_file: Path | None = None
    extraction_root: Path = Path(".local/extractions")
    extraction_limits: Limits = Field(default_factory=Limits)

    @model_validator(mode="after")
    def unique_profile_ids(self) -> Settings:
        if self.sql_server_profiles.keys() & self.sqlite_demo_profiles.keys():
            raise ValueError("Connection profile IDs must be unique across engines")
        return self
