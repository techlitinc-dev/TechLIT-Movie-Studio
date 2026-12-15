from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import get_actor, require_permission
from techlit_api.database import get_db
from techlit_api.ops_service import OpsService
from techlit_api.schemas import ProjectRestoreRequest

router = APIRouter(prefix="/v1/ops", tags=["ops"])


def get_ops_service(request: Request) -> OpsService:
    return request.app.state.ops_service


def _report_response(report) -> dict[str, object]:
    return {
        "id": report.id,
        "project_id": report.project_id,
        "kind": report.kind,
        "status": report.status,
        "payload": report.payload,
        "storage_key": report.storage_key,
        "created_by": report.created_by,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/status", status_code=200)
async def system_status(
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: OpsService = Depends(get_ops_service),
) -> dict[str, object]:
    return service.system_status(db)


@router.get("/usage", status_code=200)
async def usage_summary(
    workspace_id: str,
    project_id: str | None = None,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: OpsService = Depends(get_ops_service),
) -> dict[str, object]:
    return service.usage_summary(db, workspace_id=workspace_id, project_id=project_id)


@router.post("/projects/{project_id}/backups", status_code=201)
async def backup_project(
    project_id: str,
    request: Request,
    _actor=Depends(require_permission("ops:manage")),
    db: Session = Depends(get_db),
    service: OpsService = Depends(get_ops_service),
) -> dict[str, object]:
    report = service.backup_project(
        db, project_id=project_id, actor_id=getattr(request.state, "actor_id", "unknown")
    )
    return _report_response(report)


@router.post("/project-restore", status_code=201)
async def restore_project(
    payload: ProjectRestoreRequest,
    request: Request,
    _actor=Depends(require_permission("ops:manage")),
    db: Session = Depends(get_db),
    service: OpsService = Depends(get_ops_service),
) -> dict[str, object]:
    return service.restore_backup(
        db,
        backup_id=str(payload.backup_id),
        workspace_id=str(payload.workspace_id),
        title=payload.title,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )


@router.post("/launch-rehearsal", status_code=201)
async def launch_rehearsal(
    request: Request,
    _actor=Depends(require_permission("ops:manage")),
    db: Session = Depends(get_db),
    service: OpsService = Depends(get_ops_service),
) -> dict[str, object]:
    report = service.launch_rehearsal(db, actor_id=getattr(request.state, "actor_id", "unknown"))
    return _report_response(report)


@router.get("/reports/{report_id}", status_code=200)
async def get_report(
    report_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: OpsService = Depends(get_ops_service),
) -> dict[str, object]:
    return _report_response(service.get_report(db, report_id))
