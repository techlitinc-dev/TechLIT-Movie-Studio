from dataclasses import asdict

from fastapi import APIRouter

from techlit_api.schemas import MediaModelResponse
from techlit_common.policy import MEDIA_MODELS

router = APIRouter(prefix="/v1/providers", tags=["providers"])


@router.get("/media", response_model=list[MediaModelResponse])
async def list_media_models() -> list[MediaModelResponse]:
    return [MediaModelResponse(**asdict(capability)) for capability in MEDIA_MODELS.values()]
