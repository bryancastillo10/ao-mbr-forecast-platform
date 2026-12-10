"""Application factory used by Uvicorn and tests."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.configs.settings import Settings
from src.errors.handlers import register_error_handlers
from src.features.connections.repo import SettingsProfileRepository
from src.features.connections.service import ConnectionService
from src.features.connections.sqlite_demo import ConfiguredSourceProbeRepository
from src.routes.router import api_router


def init_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    register_error_handlers(app)
    # Added last so CORS also wraps unexpected-error responses.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Accept", "Content-Type"],
        allow_credentials=False,
    )
    connections = ConnectionService(
        SettingsProfileRepository(
            {**settings.sql_server_profiles, **settings.sqlite_demo_profiles}
        ),
        ConfiguredSourceProbeRepository(),
        settings.default_connection_id,
    )
    app.include_router(api_router(connections))
    return app
