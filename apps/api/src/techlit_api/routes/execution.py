from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import get_actor, require_permission
from techlit_api.database import get_db
from techlit_api.execution_service import ExecutionService
from techlit_api.schemas import (
    ComfyExecutionRequest,
    WorkflowReleaseCreate,
    WorkflowReleaseResponse,
)

router = APIRouter(tags=["execution"])


def get_execution_service(request: Request) -> ExecutionService:
    return request.app.state.execution_service


@router.post("/v1/workflow-releases", response_model=WorkflowReleaseResponse, status_code=201)
async def create_workflow_release(
    payload: WorkflowReleaseCreate,
    _actor=Depends(require_permission("workflow:manage")),
    db: Session = Depends(get_db),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, object]:
    release = service.create_workflow_release(db, payload.model_dump(mode="json"))
    return service._workflow_response(release)


@router.get("/v1/workflow-releases", response_model=list[WorkflowReleaseResponse])
async def list_workflow_releases(
    workspace_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: ExecutionService = Depends(get_execution_service),
) -> list[dict[str, object]]:
    return service.list_workflow_releases(db, workspace_id)


@router.get("/v1/workflow-releases/{release_id}/readiness", status_code=200)
async def workflow_readiness(
    release_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, object]:
    return service.workflow_readiness(db, release_id)


@router.post("/v1/workflow-releases/{release_id}/qualify", response_model=WorkflowReleaseResponse)
async def qualify_workflow_release(
    release_id: str,
    _actor=Depends(require_permission("workflow:manage")),
    db: Session = Depends(get_db),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, object]:
    release = service.qualify_workflow_release(db, release_id)
    return service._workflow_response(release)


@router.post("/v1/comfy/generations", status_code=202)
async def execute_comfy_generation(
    payload: ComfyExecutionRequest,
    _actor=Depends(require_permission("job:create")),
    db: Session = Depends(get_db),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, object]:
    return service.execute_comfy_generation(db, payload.model_dump(mode="json"))
