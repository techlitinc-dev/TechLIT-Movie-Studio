from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from techlit_api.auth import get_actor, require_permission
from techlit_api.database import get_db
from techlit_api.schemas import (
    AIDirectorProposalRequest,
    ChangeSetCreate,
    ChangeSetResponse,
    KnowledgePackPreviewRequest,
    PromptPatchRequest,
    PromptVersionResponse,
    ShotCardCreate,
    ShotCardPatch,
    ShotCardResponse,
    StoryDocumentResponse,
    StoryDocumentUpsert,
    TextTaskRunRequest,
    TextTaskRunResponse,
)
from techlit_api.story_service import StoryService

router = APIRouter(tags=["story"])


def get_story_service(request: Request) -> StoryService:
    return request.app.state.story_service


def _document_response(document) -> dict[str, object]:
    return {
        "id": document.id,
        "project_id": document.project_id,
        "doc_type": document.doc_type,
        "title": document.title,
        "revision": document.revision,
        "content": document.content,
        "status": document.status,
        "content_hash": document.content_hash,
    }


def _change_response(change) -> dict[str, object]:
    return {
        "id": change.id,
        "project_id": change.project_id,
        "reason": change.reason,
        "record_type": change.record_type,
        "record_id": change.record_id,
        "affected": change.affected,
        "status": change.status,
    }


@router.post(
    "/v1/projects/{project_id}/documents", response_model=StoryDocumentResponse, status_code=201
)
async def upsert_document(
    project_id: str,
    payload: StoryDocumentUpsert,
    request: Request,
    _actor=Depends(require_permission("story:edit")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    document = service.upsert_document(
        db,
        project_id=project_id,
        doc_type=payload.doc_type,
        title=payload.title,
        content=payload.content,
        status=payload.status,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )
    return _document_response(document)


@router.get("/v1/projects/{project_id}/documents", response_model=list[StoryDocumentResponse])
async def list_documents(
    project_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> list[dict[str, object]]:
    return service.list_documents(db, project_id)


@router.post("/v1/knowledge-packs:preview", status_code=200)
async def preview_knowledge_pack(
    payload: KnowledgePackPreviewRequest,
    _actor=Depends(require_permission("ai:propose")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    return service.build_knowledge_pack(
        db,
        task_type=payload.task_type,
        project_id=str(payload.project_id),
        scene_id=payload.scene_id,
        shot_id=payload.shot_id,
    )


@router.post("/v1/ai/tasks", response_model=TextTaskRunResponse, status_code=202)
async def run_text_task(
    payload: TextTaskRunRequest,
    request: Request,
    _actor=Depends(require_permission("ai:propose")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    return service.run_text_task(
        db,
        task_type=payload.task_type,
        project_id=str(payload.project_id),
        scene_id=payload.scene_id,
        shot_id=payload.shot_id,
        payload=payload.payload,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )


@router.post("/v1/ai-director/proposals", status_code=200)
async def create_ai_director_proposal(
    payload: AIDirectorProposalRequest,
    _actor=Depends(require_permission("ai:propose")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    return service.create_ai_director_proposal(
        db,
        project_id=str(payload.project_id),
        command=payload.command,
        payload=payload.payload,
    )


@router.post(
    "/v1/projects/{project_id}/shot-cards", response_model=ShotCardResponse, status_code=201
)
async def create_shot_card(
    project_id: str,
    payload: ShotCardCreate,
    request: Request,
    _actor=Depends(require_permission("story:edit")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    shot = service.create_shot_card(
        db,
        project_id=project_id,
        scene_id=payload.scene_id,
        shot_id=payload.shot_id,
        material=payload.material,
        direction=payload.direction,
        camera=payload.camera,
        edit=payload.edit,
        execution=payload.execution,
        actor_id=getattr(request.state, "actor_id", "unknown"),
    )
    return {
        "id": shot.id,
        "project_id": shot.project_id,
        "scene_id": shot.scene_id,
        "shot_id": shot.shot_id,
        "status": shot.status,
        "stale": shot.stale,
        "material": shot.material,
        "direction": shot.direction,
        "camera": shot.camera,
        "edit": shot.edit,
        "execution": shot.execution,
        "content_hash": shot.content_hash,
    }


@router.get("/v1/projects/{project_id}/shot-cards", response_model=list[ShotCardResponse])
async def list_shot_cards(
    project_id: str,
    scene_id: str | None = None,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> list[dict[str, object]]:
    return service.list_shot_cards(db, project_id, scene_id)


@router.patch("/v1/shot-cards/{shot_card_id}", response_model=ShotCardResponse)
async def patch_shot_card(
    shot_card_id: str,
    payload: ShotCardPatch,
    _actor=Depends(require_permission("story:edit")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    shot = service.patch_shot_card(
        db, shot_card_id, payload.model_dump(mode="json", exclude_unset=True)
    )
    return {
        "id": shot.id,
        "project_id": shot.project_id,
        "scene_id": shot.scene_id,
        "shot_id": shot.shot_id,
        "status": shot.status,
        "stale": shot.stale,
        "material": shot.material,
        "direction": shot.direction,
        "camera": shot.camera,
        "edit": shot.edit,
        "execution": shot.execution,
        "content_hash": shot.content_hash,
    }


@router.post(
    "/v1/shot-cards/{shot_card_id}/prompts/{lane}/compile",
    response_model=PromptVersionResponse,
    status_code=201,
)
async def compile_prompt(
    shot_card_id: str,
    lane: str,
    _actor=Depends(require_permission("prompt:compile")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    prompt = service.compile_prompt(db, shot_card_id, lane)
    return {
        "id": prompt.id,
        "project_id": prompt.project_id,
        "shot_card_id": prompt.shot_card_id,
        "lane": prompt.lane,
        "revision": prompt.revision,
        "content": prompt.content,
        "prompt_hash": prompt.prompt_hash,
        "source_hash": prompt.source_hash,
        "audit": prompt.audit,
        "approval_status": prompt.approval_status,
        "stale": prompt.stale,
    }


@router.get("/v1/shot-cards/{shot_card_id}/prompts", response_model=list[PromptVersionResponse])
async def list_prompt_versions(
    shot_card_id: str,
    lane: str | None = None,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> list[dict[str, object]]:
    return service.list_prompt_versions(db, shot_card_id, lane)


@router.patch("/v1/prompt-versions/{prompt_id}", response_model=PromptVersionResponse)
async def patch_prompt_section(
    prompt_id: str,
    payload: PromptPatchRequest,
    _actor=Depends(require_permission("prompt:compile")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    prompt = service.patch_prompt_section(db, prompt_id, payload.section, payload.content)
    return {
        "id": prompt.id,
        "project_id": prompt.project_id,
        "shot_card_id": prompt.shot_card_id,
        "lane": prompt.lane,
        "revision": prompt.revision,
        "content": prompt.content,
        "prompt_hash": prompt.prompt_hash,
        "source_hash": prompt.source_hash,
        "audit": prompt.audit,
        "approval_status": prompt.approval_status,
        "stale": prompt.stale,
    }


@router.post("/v1/change-sets", response_model=ChangeSetResponse, status_code=201)
async def create_change_set(
    payload: ChangeSetCreate,
    request: Request,
    apply: bool = False,
    _actor=Depends(require_permission("change:manage")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    change = service.create_change_set(
        db,
        project_id=str(payload.project_id),
        reason=payload.reason,
        record_type=payload.record_type,
        record_id=str(payload.record_id),
        payload=payload.payload,
        actor_id=getattr(request.state, "actor_id", "unknown"),
        apply=apply,
    )
    return _change_response(change)


@router.get("/v1/projects/{project_id}/change-sets", response_model=list[ChangeSetResponse])
async def list_change_sets(
    project_id: str,
    _actor=Depends(get_actor),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> list[dict[str, object]]:
    return service.list_change_sets(db, project_id)


@router.post("/v1/change-sets/{change_set_id}/apply", response_model=ChangeSetResponse)
async def apply_change_set(
    change_set_id: str,
    _actor=Depends(require_permission("change:manage")),
    db: Session = Depends(get_db),
    service: StoryService = Depends(get_story_service),
) -> dict[str, object]:
    change = service.apply_change_set(db, change_set_id)
    return _change_response(change)
