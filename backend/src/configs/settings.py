"""Environment configuration; database credentials are not needed at startup."""

from typing import Annotated

from pydantic import BaseModel, Field, SecretStr, StringConstraints
from pydantic_settings import BaseSettings, SettingsConfigDict

SqlIdentifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
]


class SqlServerProfile(BaseModel):
    host: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]+$")]
    port: int = Field(default=1433, ge=1, le=65535)
    database: str = Field(min_length=1)
    username: str = Field(min_length=1)
    password: SecretStr = Field(min_length=1)
    source_schema: SqlIdentifier = "dbo"
    source_table: SqlIdentifier
    source_column: SqlIdentifier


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
