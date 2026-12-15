from fastapi import APIRouter, Depends, Request

from techlit_api.auth import require_permission
from techlit_api.schemas import LoRAImportRequest, LoRAImportResponse
from techlit_api.services import LoRAImportService

router = APIRouter(prefix="/v1/lora-imports", tags=["lora-imports"])


def get_lora_service(request: Request) -> LoRAImportService:
    return request.app.state.lora_service


@router.post("", response_model=LoRAImportResponse, status_code=202)
async def create_lora_import(
    payload: LoRAImportRequest,
    request: Request,
    _actor=Depends(require_permission("lora:import")),
    service: LoRAImportService = Depends(get_lora_service),
) -> dict[str, object]:
    record = service.create(payload.model_dump(mode="json"))
    return {
        "id": record.id,
        "job_id": record.job_id,
        "state": record.state,
        "source_url": record.source_url,
        "display_name": record.display_name,
        "intended_workflow": record.intended_workflow,
        "manifest": record.manifest,
    }


@router.get("/{record_id}", response_model=LoRAImportResponse)
async def get_lora_import(
    record_id: str,
    request: Request,
    _actor=Depends(require_permission("lora:import")),
    service: LoRAImportService = Depends(get_lora_service),
) -> dict[str, object]:
    record = service.get(record_id)
    return {
        "id": record.id,
        "job_id": record.job_id,
        "state": record.state,
        "source_url": record.source_url,
        "display_name": record.display_name,
        "intended_workflow": record.intended_workflow,
        "manifest": record.manifest,
    }
