"""Environment configuration; database credentials are not needed at startup."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AO_MBR_", env_file=".env", env_file_encoding="utf-8", extra="forbid"
    )

    app_name: str = "AO-MBR Backend"
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
