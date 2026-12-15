from pathlib import Path

from fastapi import FastAPI

from techlit_api import __version__
from techlit_api.database import engine
from techlit_api.errors import install_error_handlers
from techlit_api.middleware import RequestContextMiddleware
from techlit_api.routes import artifacts, cloud, health, jobs, lora, providers
from techlit_api.services import ArtifactService, CloudService, JobService, LoRAImportService
from techlit_api.settings import get_settings
from techlit_common.file_queue import FileQueue


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="TechLIT AI Movie Studio API",
        version=__version__,
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url="/redoc" if settings.app_env != "production" else None,
        openapi_url="/openapi.json",
    )

    queue = FileQueue(settings.queue_path)
    job_service = JobService(queue=queue)
    cloud_service = CloudService(settings=settings)
    lora_service = LoRAImportService(settings=settings, job_service=job_service)
    artifact_service = ArtifactService(Path(".runtime/artifacts"))

    app.state.settings = settings
    app.state.job_service = job_service
    app.state.cloud_service = cloud_service
    app.state.lora_service = lora_service
    app.state.artifact_service = artifact_service

    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)

    app.include_router(health.router)
    app.include_router(providers.router)
    app.include_router(jobs.router)
    app.include_router(cloud.router)
    app.include_router(lora.router)
    app.include_router(artifacts.router)

    @app.on_event("shutdown")
    async def shutdown() -> None:
        engine.dispose()

    return app


app = create_app()
