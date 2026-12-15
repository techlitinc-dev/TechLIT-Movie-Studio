from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from techlit_api.auth import get_actor, require_permission
from techlit_api.database import get_db
from techlit_api.models import AssetVersion
from techlit_api.schemas import (
    AssetResponse,
    AssetUploadRequest,
    ElementCreateFromAssetRequest,
    ElementPatchRequest,
    ElementResponse,
    ElementVersionCreateRequest,
    ElementVersionPatchRequest,
    ProjectCreate,
    ProjectPackageImport,
    ProjectResponse,
    ReferenceValidateRequest,
    RightsUpdateRequest,
)
from techlit_api.studio_service import StudioService

router = APIRouter(tags=["studio"])


def get_studio_service(request: Request) -> StudioService:
    return request.app.state.studio_service


def _project_response(project) -> dict[str, object]:
    return {
        "id": project.id,
        "workspace_id": project.workspace_id,
        "slug": project.slug,
        "title": project.title,
        "desired_mode": project.desired_mode,
        "status": project.status,
        "created_at": project.created_at.isoformat(),
    }


@router.post("/v1/projects", response_model=ProjectResponse, status_code=201)
async def create_project(
    payload: ProjectCreate,
    request: Request,
    actor=Depends(require_permission("project:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    project = service.create_project(
        db,
        workspace_id=str(payload.workspace_id),
        title=payload.title,
        slug=payload.slug,
        owner_id=getattr(request.state, "actor_id", "unknown"),
    )
    return _project_response(project)


@router.get("/v1/projects", response_model=list[ProjectResponse])
async def list_projects(
    workspace_id: str,
    request: Request,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> list[dict[str, object]]:
    return [_project_response(project) for project in service.list_projects(db, workspace_id)]


@router.get("/v1/projects/by-slug/{slug}", response_model=ProjectResponse)
async def get_project_by_slug(
    slug: str,
    workspace_id: str,
    request: Request,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    project = service.get_project_by_slug(db, workspace_id, slug)
    return _project_response(project)


@router.post("/v1/assets", response_model=AssetResponse, status_code=201)
async def upload_asset(
    payload: AssetUploadRequest,
    request: Request,
    _actor=Depends(require_permission("asset:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    asset = service.upload_asset(
        db,
        workspace_id=str(payload.workspace_id),
        project_id=str(payload.project_id) if payload.project_id else None,
        filename=payload.filename,
        declared_content_type=payload.declared_content_type,
        content_base64=payload.content_base64,
        rights_status=payload.rights_status,
    )
    return service.get_asset(db, asset.id, getattr(request.state, "actor_id", "anonymous"))


@router.get("/v1/assets", response_model=list[AssetResponse])
async def list_assets(
    workspace_id: str,
    request: Request,
    project_id: str | None = None,
    kind: str | None = None,
    bucket: str = "assets",
    query: str | None = None,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> list[dict[str, object]]:
    return service.list_assets(
        db,
        workspace_id=workspace_id,
        project_id=project_id,
        kind=kind,
        bucket=bucket,
        user_id=getattr(request.state, "actor_id", "anonymous"),
        query=query,
    )


@router.get("/v1/assets/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: str,
    request: Request,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    return service.get_asset(db, asset_id, getattr(request.state, "actor_id", "anonymous"))


@router.get("/v1/assets/{asset_id}/download")
async def download_asset(
    asset_id: str,
    request: Request,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> FileResponse:
    asset = service.get_asset(db, asset_id, getattr(request.state, "actor_id", "anonymous"))
    version_id = str(asset["version"]["id"])
    version = db.get(AssetVersion, version_id)
    if version is None:
        raise FileNotFoundError(asset_id)
    return FileResponse(
        version.storage_key, media_type=version.content_type, filename=version.filename
    )


@router.post("/v1/assets/{asset_id}/favorite", response_model=AssetResponse)
async def favorite_asset(
    asset_id: str,
    request: Request,
    favorite: bool = True,
    _actor=Depends(require_permission("asset:review")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    service.set_favorite(db, asset_id, getattr(request.state, "actor_id", "anonymous"), favorite)
    return service.get_asset(db, asset_id, getattr(request.state, "actor_id", "anonymous"))


@router.post("/v1/assets/{asset_id}/trash", response_model=AssetResponse)
async def trash_asset(
    asset_id: str,
    request: Request,
    _actor=Depends(require_permission("asset:review")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    service.trash_asset(db, asset_id)
    return service.get_asset(db, asset_id, getattr(request.state, "actor_id", "anonymous"))


@router.post("/v1/assets/{asset_id}/restore", response_model=AssetResponse)
async def restore_asset(
    asset_id: str,
    request: Request,
    _actor=Depends(require_permission("asset:review")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    service.restore_asset(db, asset_id)
    return service.get_asset(db, asset_id, getattr(request.state, "actor_id", "anonymous"))


@router.patch("/v1/assets/{asset_id}/rights", response_model=AssetResponse)
async def update_asset_rights(
    asset_id: str,
    payload: RightsUpdateRequest,
    request: Request,
    _actor=Depends(require_permission("rights:manage")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    asset = service.update_rights(
        db, asset_id, payload.model_dump(), getattr(request.state, "actor_id", "unknown")
    )
    return service.get_asset(db, asset.id, getattr(request.state, "actor_id", "unknown"))


@router.post(
    "/v1/assets/{asset_id}/create-element", response_model=ElementResponse, status_code=201
)
async def create_element_from_asset(
    asset_id: str,
    payload: ElementCreateFromAssetRequest,
    _actor=Depends(require_permission("element:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    body = payload.model_dump(mode="json")
    body["asset_id"] = asset_id
    element = service.create_element(db, body)
    return service.element_response(db, element)


@router.get("/v1/elements", response_model=list[ElementResponse])
async def list_elements(
    workspace_id: str,
    request: Request,
    project_id: str | None = None,
    category: str | None = None,
    status: str | None = None,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> list[dict[str, object]]:
    return service.list_elements(
        db,
        workspace_id=workspace_id,
        project_id=project_id,
        category=category,
        status=status,
    )


@router.post("/v1/elements/{element_id}/versions", response_model=ElementResponse, status_code=201)
async def add_element_version(
    element_id: str,
    payload: ElementVersionCreateRequest,
    _actor=Depends(require_permission("element:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    element = service.add_element_version(db, element_id, payload.model_dump(mode="json"))
    return service.element_response(db, element)


@router.post("/v1/elements/{element_id}/update", response_model=ElementResponse)
async def patch_element(
    element_id: str,
    payload: ElementPatchRequest,
    _actor=Depends(require_permission("element:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    element = service.patch_element(
        db, element_id, payload.model_dump(mode="json", exclude_unset=True)
    )
    return service.element_response(db, element)


@router.patch("/v1/element-versions/{version_id}", status_code=200)
async def patch_element_version(
    version_id: str,
    payload: ElementVersionPatchRequest,
    _actor=Depends(require_permission("element:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    version = service.patch_element_version(
        db,
        version_id,
        payload.model_dump(mode="json", exclude_unset=True),
    )
    return {
        "id": version.id,
        "descriptor": version.descriptor,
        "state": version.state,
        "approval_status": version.approval_status,
    }


@router.post("/v1/element-versions/{version_id}/approve", status_code=200)
async def approve_element_version(
    version_id: str,
    _actor=Depends(require_permission("element:approve")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    version = service.approve_element_version(db, version_id)
    return {"id": version.id, "approval_status": version.approval_status}


@router.post("/v1/references/validate", status_code=200)
async def validate_reference_manifest(
    payload: ReferenceValidateRequest,
    _actor=Depends(require_permission("job:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    return service.validate_references(db, [str(item) for item in payload.asset_version_ids])


@router.post("/v1/projects/{project_id}/exports", status_code=200)
async def export_project(
    project_id: str,
    workspace_id: str,
    request: Request,
    _actor=Depends(require_permission("project:export")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    return service.export_project(
        db,
        workspace_id=workspace_id,
        project_id=project_id,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )


@router.post("/v1/projects/import", response_model=ProjectResponse, status_code=201)
async def import_project(
    payload: ProjectPackageImport,
    request: Request,
    _actor=Depends(require_permission("project:create")),
    db: Session = Depends(get_db),
    service: StudioService = Depends(get_studio_service),
) -> dict[str, object]:
    project = service.import_project_package(
        db,
        workspace_id=str(payload.workspace_id),
        package=payload.package,
        title=payload.title,
        owner_id=getattr(request.state, "actor_id", "unknown"),
    )
    return _project_response(project)
