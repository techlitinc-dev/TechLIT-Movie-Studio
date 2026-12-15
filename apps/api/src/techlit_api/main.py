from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from techlit_api import __version__
from techlit_api.canvas_service import CanvasService
from techlit_api.database import engine
from techlit_api.editorial_service import EditorialService
from techlit_api.errors import install_error_handlers
from techlit_api.execution_service import ExecutionService
from techlit_api.image_service import ImageStudioService
from techlit_api.middleware import RequestContextMiddleware, SecurityHeadersMiddleware
from techlit_api.ops_service import OpsService
from techlit_api.routes import (
    artifacts,
    canvas,
    cloud,
    editorial,
    execution,
    health,
    image,
    jobs,
    lora,
    ops,
    providers,
    story,
    studio,
    video,
)
from techlit_api.services import ArtifactService, CloudService, JobService, LoRAImportService
from techlit_api.settings import get_settings
from techlit_api.story_service import StoryService
from techlit_api.studio_service import StudioService
from techlit_api.video_service import VideoStudioService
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
    studio_service = StudioService(settings=settings, storage_root=Path(".runtime/asset-storage"))
    story_service = StoryService()
    execution_service = ExecutionService(
        job_service=job_service,
        cloud_service=cloud_service,
        lora_service=lora_service,
    )
    image_service = ImageStudioService(studio_service=studio_service)
    video_service = VideoStudioService(studio_service=studio_service)
    canvas_service = CanvasService(
        studio_service=studio_service,
        image_service=image_service,
        video_service=video_service,
    )
    editorial_service = EditorialService(storage_root=Path(".runtime/deliveries"))
    ops_service = OpsService(
        settings=settings,
        studio_service=studio_service,
        storage_root=Path(".runtime/ops"),
    )

    app.state.settings = settings
    app.state.studio_service = studio_service
    app.state.story_service = story_service
    app.state.execution_service = execution_service
    app.state.image_service = image_service
    app.state.video_service = video_service
    app.state.canvas_service = canvas_service
    app.state.editorial_service = editorial_service
    app.state.ops_service = ops_service
    app.state.job_service = job_service
    app.state.cloud_service = cloud_service
    app.state.lora_service = lora_service
    app.state.artifact_service = artifact_service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)

    app.include_router(health.router)
    app.include_router(providers.router)
    app.include_router(jobs.router)
    app.include_router(cloud.router)
    app.include_router(lora.router)
    app.include_router(artifacts.router)
    app.include_router(studio.router)
    app.include_router(story.router)
    app.include_router(execution.router)
    app.include_router(image.router)
    app.include_router(video.router)
    app.include_router(canvas.router)
    app.include_router(editorial.router)
    app.include_router(ops.router)

    @app.on_event("shutdown")
    async def shutdown() -> None:
        engine.dispose()

    return app


app = create_app()
