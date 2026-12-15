from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import require_permission
from techlit_api.database import get_db
from techlit_api.image_service import ImageStudioService
from techlit_api.schemas import (
    CastBuilderGenerateRequest,
    ImageEditRequest,
    ImageGenerationRequest,
    LocationBuilderGenerateRequest,
)

router = APIRouter(tags=["image-studio"])


def get_image_service(request: Request) -> ImageStudioService:
    return request.app.state.image_service


@router.post("/v1/image/generations", status_code=201)
async def generate_image(
    payload: ImageGenerationRequest,
    _actor=Depends(require_permission("image:generate")),
    db: Session = Depends(get_db),
    service: ImageStudioService = Depends(get_image_service),
) -> dict[str, object]:
    return service.generate_image(db, payload.model_dump(mode="json"))


@router.post("/v1/cast-builders/generate", status_code=201)
async def generate_cast_builder(
    payload: CastBuilderGenerateRequest,
    _actor=Depends(require_permission("image:generate")),
    db: Session = Depends(get_db),
    service: ImageStudioService = Depends(get_image_service),
) -> dict[str, object]:
    return service.generate_cast_builder(db, payload.model_dump(mode="json"))


@router.post("/v1/location-builders/generate", status_code=201)
async def generate_location_builder(
    payload: LocationBuilderGenerateRequest,
    _actor=Depends(require_permission("image:generate")),
    db: Session = Depends(get_db),
    service: ImageStudioService = Depends(get_image_service),
) -> dict[str, object]:
    return service.generate_location_builder(db, payload.model_dump(mode="json"))


@router.post("/v1/images/{asset_id}/edit", status_code=201)
async def edit_image(
    asset_id: str,
    payload: ImageEditRequest,
    _actor=Depends(require_permission("image:generate")),
    db: Session = Depends(get_db),
    service: ImageStudioService = Depends(get_image_service),
) -> dict[str, object]:
    return service.edit_image(db, asset_id, payload.model_dump(mode="json"))
