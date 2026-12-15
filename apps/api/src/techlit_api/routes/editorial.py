from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import get_actor, require_permission
from techlit_api.database import get_db
from techlit_api.editorial_service import EditorialService
from techlit_api.schemas import (
    ReviewCommentCreate,
    ReviewDecisionRequest,
    TimelineCreate,
    TimelineUpdate,
)
from techlit_common.policy import PolicyError

router = APIRouter(tags=["editorial"])


def get_editorial_service(request: Request) -> EditorialService:
    return request.app.state.editorial_service


@router.get("/v1/projects/{project_id}/review-queue", status_code=200)
async def review_queue(
    project_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    return service.review_queue(db, project_id)


@router.post("/v1/assets/{asset_id}/comments", status_code=201)
async def add_comment(
    asset_id: str,
    payload: ReviewCommentCreate,
    request: Request,
    actor=Depends(require_permission("asset:review")),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    asset = service_asset(db, asset_id)
    comment = service.add_comment(
        db,
        project_id=asset.project_id or "",
        asset_id=asset.id,
        body=payload.body,
        timecode=payload.timecode,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )
    return {
        "id": comment.id,
        "asset_id": comment.asset_id,
        "timecode": comment.timecode,
        "body": comment.body,
        "author": comment.author,
        "resolved_at": None,
    }


@router.get("/v1/assets/{asset_id}/comments", status_code=200)
async def list_comments(
    asset_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> list[dict[str, object]]:
    return service.list_comments(db, asset_id)


@router.post("/v1/assets/{asset_id}/decision", status_code=200)
async def review_decision(
    asset_id: str,
    payload: ReviewDecisionRequest,
    request: Request,
    _actor=Depends(require_permission("asset:review")),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    return service.decide(
        db,
        asset_id=asset_id,
        status=payload.status,
        scene_id=payload.scene_id,
        subject=payload.subject,
        continuity=payload.continuity,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )


@router.post("/v1/projects/{project_id}/timelines", status_code=201)
async def create_timeline(
    project_id: str,
    payload: TimelineCreate,
    _actor=Depends(require_permission("editorial:manage")),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    timeline = service.create_timeline(
        db, project_id=project_id, name=payload.name, tracks=payload.tracks
    )
    return service._timeline_response(timeline)


@router.get("/v1/projects/{project_id}/timelines", status_code=200)
async def list_timelines(
    project_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> list[dict[str, object]]:
    return service.list_timelines(db, project_id)


@router.patch("/v1/timelines/{timeline_id}", status_code=200)
async def update_timeline(
    timeline_id: str,
    payload: TimelineUpdate,
    _actor=Depends(require_permission("editorial:manage")),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    timeline = service.update_timeline(
        db, timeline_id, payload.model_dump(mode="json", exclude_unset=True)
    )
    return service._timeline_response(timeline)


@router.post("/v1/timelines/{timeline_id}/lock", status_code=200)
async def lock_timeline(
    timeline_id: str,
    _actor=Depends(require_permission("editorial:manage")),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    timeline = service.lock_timeline(db, timeline_id)
    return service._timeline_response(timeline)


@router.post("/v1/timelines/{timeline_id}/export", status_code=201)
async def export_timeline(
    timeline_id: str,
    request: Request,
    _actor=Depends(require_permission("editorial:manage")),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    return service.export_delivery(
        db, timeline_id, actor_id=getattr(request.state, "actor_id", "unknown")
    )


@router.get("/v1/deliveries/{delivery_id}", status_code=200)
async def get_delivery(
    delivery_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: EditorialService = Depends(get_editorial_service),
) -> dict[str, object]:
    delivery = service.get_delivery(db, delivery_id)
    return service._delivery_response(delivery)


def service_asset(db: Session, asset_id: str):
    from techlit_api.models import Asset

    asset = db.get(Asset, asset_id)
    if asset is None or asset.deleted_at is not None:
        raise PolicyError(f"Unknown asset '{asset_id}'.")
    return asset
