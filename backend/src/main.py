"""Application factory used by Uvicorn and tests."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.configs.settings import Settings
from src.errors.handlers import register_error_handlers
from src.features.connections.repo import SettingsProfileRepository
from src.features.connections.service import ConnectionService
from src.features.connections.sqlite_demo import ConfiguredSourceProbeRepository
from src.features.extractions.artifacts import FileArtifactRepository
from src.features.extractions.configuration import load_mappings, repository_path
from src.features.extractions.interfaces import SourceReader
from src.features.extractions.service import ExtractionService
from src.features.extractions.sqlite_demo import ConfiguredSourceReader
from src.features.extractions.storage import SqliteJobRepository
from src.features.extractions.worker import ExtractionWorker
from src.features.raw_datasets.artifacts import FileAssemblyArtifactRepository
from src.features.raw_datasets.repo import (
    ExtractionParentRepository,
    SqliteAssemblyJobRepository,
)
from src.features.raw_datasets.service import RawDatasetService
from src.features.raw_datasets.worker import RawDatasetWorker
from src.routes.router import api_router


def init_app(
    settings: Settings | None = None, *, extraction_reader: SourceReader | None = None
) -> FastAPI:
    settings = settings if settings is not None else Settings()
    profiles = SettingsProfileRepository(
        {**settings.sql_server_profiles, **settings.sqlite_demo_profiles}
    )
    root = repository_path(settings.extraction_root)
    jobs = SqliteJobRepository(root, settings.extraction_limits.max_pending_jobs)
    artifacts = FileArtifactRepository(root, settings.extraction_limits)
    extractions = ExtractionService(
        profiles,
        load_mappings(settings.extraction_mappings_file),
        jobs,
        artifacts,
        extraction_reader
        if extraction_reader is not None
        else ConfiguredSourceReader(settings.extraction_limits),
        settings.extraction_limits,
    )
    worker = ExtractionWorker(extractions, jobs)
    assembly_root = root / "raw-datasets"
    assembly_jobs = SqliteAssemblyJobRepository(
        assembly_root, settings.extraction_limits.max_pending_jobs
    )
    raw_datasets = RawDatasetService(
        ExtractionParentRepository(jobs, artifacts, assembly_jobs),
        assembly_jobs,
        FileAssemblyArtifactRepository(assembly_root, root, settings.extraction_limits),
    )
    raw_worker = RawDatasetWorker(raw_datasets, assembly_jobs)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await asyncio.to_thread(worker.start)
        try:
            await asyncio.to_thread(raw_worker.start)
            yield
        finally:
            await asyncio.to_thread(raw_worker.stop)
            await asyncio.to_thread(worker.stop)

    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    register_error_handlers(app)
    # Added last so CORS also wraps unexpected-error responses.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Accept", "Content-Type"],
        allow_credentials=False,
        expose_headers=["Location"],
    )
    connections = ConnectionService(
        profiles,
        ConfiguredSourceProbeRepository(),
        settings.default_connection_id,
    )
    app.include_router(
        api_router(connections, extractions, worker, raw_datasets, raw_worker)
    )
    return app
