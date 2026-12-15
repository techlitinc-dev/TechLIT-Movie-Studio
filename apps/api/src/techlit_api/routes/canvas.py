from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import get_actor, require_permission
from techlit_api.canvas_service import CanvasService
from techlit_api.database import get_db
from techlit_api.models import Asset
from techlit_api.schemas import (
    AssetReviewRequest,
    AssetShareCreate,
    CanvasExecuteRequest,
    CanvasGraphResponse,
    CanvasGraphUpsert,
)
from techlit_common.policy import PolicyError

router = APIRouter(tags=["canvas"])


def get_canvas_service(request: Request) -> CanvasService:
    return request.app.state.canvas_service


def _graph_response(graph) -> dict[str, object]:
    return {
        "id": graph.id,
        "project_id": graph.project_id,
        "name": graph.name,
        "graph": graph.graph,
        "status": graph.status,
        "content_hash": graph.content_hash,
    }


@router.post("/v1/canvas-graphs", response_model=CanvasGraphResponse, status_code=201)
async def save_canvas_graph(
    payload: CanvasGraphUpsert,
    _actor=Depends(require_permission("canvas:execute")),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    graph = service.save_graph(db, payload.model_dump(mode="json"))
    return _graph_response(graph)


@router.get("/v1/canvas-graphs/{graph_id}", response_model=CanvasGraphResponse)
async def get_canvas_graph(
    graph_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    return _graph_response(service.get_graph(db, graph_id))


@router.post("/v1/canvas-graphs/{graph_id}/execute", status_code=200)
async def execute_canvas_graph(
    graph_id: str,
    payload: CanvasExecuteRequest,
    request: Request,
    _actor=Depends(require_permission("canvas:execute")),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    graph = service.get_graph(db, graph_id)
    return service.execute_graph(
        db,
        project_id=graph.project_id,
        graph_id=graph_id,
        target_node_id=payload.target_node_id,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )


@router.get("/v1/projects/{project_id}/sequence-status", status_code=200)
async def sequence_status(
    project_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    return service.sequence_status(db, project_id)


@router.post("/v1/projects/{project_id}/pilot-gate", status_code=200)
async def pilot_gate(
    project_id: str,
    _actor=Depends(require_permission("change:manage")),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    return service.pilot_gate(db, project_id)


@router.post("/v1/assets/{asset_id}/review", status_code=200)
async def review_asset(
    asset_id: str,
    payload: AssetReviewRequest,
    _actor=Depends(require_permission("asset:review")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise PolicyError(f"Unknown asset '{asset_id}'.")
    asset.review_status = payload.status
    db.commit()
    db.refresh(asset)
    return {"id": asset.id, "review_status": asset.review_status}


@router.post("/v1/asset-shares", status_code=201)
async def create_asset_share(
    payload: AssetShareCreate,
    request: Request,
    _actor=Depends(require_permission("asset:share")),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    share = service.create_asset_share(
        db,
        asset_id=str(payload.asset_id),
        scope=payload.scope,
        expires_at=payload.expires_at,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )
    return {
        "id": share.id,
        "asset_id": share.asset_id,
        "token": share.token,
        "scope": share.scope,
        "expires_at": share.expires_at,
        "public_url": f"/public/assets/{share.token}",
    }


@router.post("/v1/asset-shares/{share_id}/revoke", status_code=200)
async def revoke_asset_share(
    share_id: str,
    _actor=Depends(require_permission("asset:share")),
    db: Session = Depends(get_db),
    service: CanvasService = Depends(get_canvas_service),
) -> dict[str, object]:
    share = service.revoke_asset_share(db, share_id)
    return {
        "id": share.id,
        "revoked_at": share.revoked_at.isoformat() if share.revoked_at else None,
    }
