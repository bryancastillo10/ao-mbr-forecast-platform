"""Application factory used by Uvicorn and tests."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.connections import connection_router
from src.api.health import router as health_router
from src.core.config import Settings
from src.repositories.connections import (
    SettingsProfileRepository,
    SqlServerProbeRepository,
)
from src.services.connections import ConnectionService


## 起點
def init_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Accept", "Content-Type"],
        allow_credentials=False,
    )
    app.include_router(health_router)
    service = ConnectionService(
        SettingsProfileRepository(settings.sql_server_profiles),
        SqlServerProbeRepository(),
        settings.default_connection_id,
    )
    app.include_router(connection_router(service), prefix="/api/v1")
    return app
