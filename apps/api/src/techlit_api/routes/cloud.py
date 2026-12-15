from fastapi import APIRouter, Depends, Request

from techlit_api.auth import require_permission
from techlit_api.schemas import CloudPodResponse, CloudSessionRequest, CloudSessionResponse
from techlit_api.services import CloudService

router = APIRouter(tags=["cloud"])


def get_cloud_service(request: Request) -> CloudService:
    return request.app.state.cloud_service


@router.post("/v1/projects/{project_id}/cloud-session", response_model=CloudSessionResponse)
async def create_cloud_session(
    project_id: str,
    payload: CloudSessionRequest,
    request: Request,
    actor=Depends(require_permission("cloud:execute")),
    service: CloudService = Depends(get_cloud_service),
) -> dict[str, object]:
    record = service.create_or_update_session(
        actor=actor,
        project_id=project_id,
        desired_mode=payload.desired_mode,
        idempotency_key=payload.idempotency_key,
        create_pod=payload.create_pod,
        selected_pod_id=str(payload.selected_pod_id) if payload.selected_pod_id else None,
        budget_ok=payload.budget_ok,
        license_ok=payload.license_ok,
        preflight_ok=payload.preflight_ok,
    )
    return {
        "id": record.id,
        "project_id": record.project_id,
        "state": record.state,
        "selected_pod_id": record.selected_pod_id,
        "network_volume_id": record.network_volume_id,
        "managed_template_id": service.template_policy.template_id,
        "inactivity_cleanup_minutes": service.template_policy.inactivity_cleanup_minutes,
    }


@router.get("/v1/cloud-sessions/{session_id}", response_model=CloudSessionResponse)
async def get_cloud_session(
    session_id: str,
    request: Request,
    _actor=Depends(require_permission("cloud:execute")),
    service: CloudService = Depends(get_cloud_service),
) -> dict[str, object]:
    record = service.get(session_id)
    return {
        "id": record.id,
        "project_id": record.project_id,
        "state": record.state,
        "selected_pod_id": record.selected_pod_id,
        "network_volume_id": record.network_volume_id,
        "managed_template_id": service.template_policy.template_id,
        "inactivity_cleanup_minutes": service.template_policy.inactivity_cleanup_minutes,
    }


@router.get("/v1/runpods", response_model=list[CloudPodResponse])
async def list_eligible_pods(
    request: Request,
    _actor=Depends(require_permission("cloud:execute")),
    service: CloudService = Depends(get_cloud_service),
) -> list[dict[str, object]]:
    return service.eligible_pods()


@router.post("/v1/cloud-sessions/{session_id}/reconcile", status_code=200)
async def reconcile_cloud_session(
    session_id: str,
    request: Request,
    _actor=Depends(require_permission("cloud:execute")),
    service: CloudService = Depends(get_cloud_service),
) -> dict[str, object]:
    service.get(session_id)
    return service.reconcile_managed_pods()
