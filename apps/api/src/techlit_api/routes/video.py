from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import require_permission
from techlit_api.database import get_db
from techlit_api.schemas import (
    LocalizationRequest,
    VideoEditRequest,
    VideoGenerationRequest,
)
from techlit_api.video_service import VideoStudioService

router = APIRouter(tags=["video-studio"])


def get_video_service(request: Request) -> VideoStudioService:
    return request.app.state.video_service


@router.post("/v1/video/generations", status_code=201)
async def generate_video(
    payload: VideoGenerationRequest,
    _actor=Depends(require_permission("video:generate")),
    db: Session = Depends(get_db),
    service: VideoStudioService = Depends(get_video_service),
) -> dict[str, object]:
    return service.generate_video(db, payload.model_dump(mode="json"))


@router.post("/v1/videos/{asset_id}/edit", status_code=201)
async def edit_video(
    asset_id: str,
    payload: VideoEditRequest,
    _actor=Depends(require_permission("video:generate")),
    db: Session = Depends(get_db),
    service: VideoStudioService = Depends(get_video_service),
) -> dict[str, object]:
    return service.edit_video(db, asset_id, payload.model_dump(mode="json"))


@router.post("/v1/videos/{asset_id}/extract-audio", status_code=201)
async def extract_audio(
    asset_id: str,
    _actor=Depends(require_permission("video:generate")),
    db: Session = Depends(get_db),
    service: VideoStudioService = Depends(get_video_service),
) -> dict[str, object]:
    return service.extract_audio(db, asset_id)


@router.post("/v1/videos/{asset_id}/localize", status_code=201)
async def localize_video(
    asset_id: str,
    payload: LocalizationRequest,
    _actor=Depends(require_permission("video:generate")),
    db: Session = Depends(get_db),
    service: VideoStudioService = Depends(get_video_service),
) -> dict[str, object]:
    body = payload.model_dump(mode="json")
    body["source_asset_id"] = asset_id
    return service.localize_video(db, body)
