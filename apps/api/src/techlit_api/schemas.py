from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from techlit_common.policy import ExecutionMode, JobKind, JobState


class ErrorResponse(BaseModel):
    error: "ErrorBody"


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str
    details: dict[str, object] | None = None


class HealthStatus(BaseModel):
    status: Literal["ok"]
    service: str


ErrorResponse.model_rebuild()


class JobCreate(BaseModel):
    workspace_id: UUID
    project_id: UUID
    kind: JobKind
    idempotency_key: str = Field(min_length=8, max_length=200)
    execution_mode: ExecutionMode = ExecutionMode.LOCAL
    model_id: str | None = None
    request: dict[str, object] = Field(default_factory=dict)
    policy_snapshot: dict[str, object] = Field(default_factory=dict)


class JobResponse(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    job_id: UUID
    workspace_id: UUID
    project_id: UUID
    kind: JobKind
    state: JobState
    idempotency_key: str
    request: dict[str, object]
    policy_snapshot: dict[str, object]
    trace_id: UUID


class MediaModelResponse(BaseModel):
    id: str
    modality: Literal["image", "video_audio"]
    adapters: list[str]
    enabled: bool


class CloudSessionRequest(BaseModel):
    project_id: UUID
    desired_mode: ExecutionMode
    idempotency_key: str = Field(min_length=8, max_length=200)
    create_pod: bool = False
    selected_pod_id: UUID | None = None
    budget_ok: bool = True
    license_ok: bool = True
    preflight_ok: bool = True


class CloudPodResponse(BaseModel):
    id: UUID
    pod_id: str
    name: str
    template_id: str
    gpu: str
    data_center: str
    network_volume_id: str
    runtime_state: str
    health: Literal["unknown", "healthy", "unhealthy"]


class CloudSessionResponse(BaseModel):
    id: UUID
    project_id: UUID
    state: str
    selected_pod_id: str | None
    network_volume_id: str | None
    managed_template_id: str
    inactivity_cleanup_minutes: int


class LoRAImportRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID | None = None
    source_url: str = Field(min_length=1, max_length=2048)
    display_name: str = Field(min_length=1, max_length=200)
    intended_workflow: str = Field(min_length=1, max_length=200)
    license_confirmed: bool


class LoRAImportResponse(BaseModel):
    id: UUID
    job_id: UUID
    state: JobState
    source_url: str
    display_name: str
    intended_workflow: str
    manifest: dict[str, object]


class ArtifactUploadRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=240)
    content_type: str = Field(min_length=1, max_length=200)
    content_base64: str = Field(min_length=1, max_length=140_000_000)
    sha256: str = Field(min_length=64, max_length=64)

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        if "/" in value or "\\" in value or value in {".", ".."}:
            raise ValueError("Filename must not contain path segments.")
        return value


class ProjectCreate(BaseModel):
    workspace_id: UUID
    title: str = Field(min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=200)


class ProjectResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    slug: str
    title: str
    desired_mode: str
    status: str
    created_at: str


class AssetUploadRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID | None = None
    filename: str = Field(min_length=1, max_length=240)
    declared_content_type: str = Field(min_length=1, max_length=200)
    content_base64: str = Field(min_length=1, max_length=140_000_000)
    rights_status: str = Field(default="unknown", max_length=40)


class AssetVersionResponse(BaseModel):
    id: UUID
    version: int
    filename: str
    content_type: str
    byte_size: int
    sha256: str
    media_metadata: dict[str, object]


class AssetResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    project_id: UUID | None
    kind: str
    name: str
    review_status: str
    rights_status: str
    deleted_at: str | None
    favorite: bool
    version: AssetVersionResponse


class ElementCreateRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID
    asset_id: UUID
    category: str = Field(pattern="^(character|location|prop)$")
    name: str = Field(min_length=1, max_length=200)
    handle: str | None = Field(default=None, min_length=2, max_length=200)
    version_label: str = Field(default="v1", max_length=80)
    descriptor: str = Field(default="", max_length=4000)
    performer: str | None = Field(default=None, max_length=200)
    state: str = Field(default="clean", max_length=120)
    custom_properties: dict[str, object] = Field(default_factory=dict)


class ElementCreateFromAssetRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID
    category: str = Field(pattern="^(character|location|prop)$")
    name: str = Field(min_length=1, max_length=200)
    handle: str | None = Field(default=None, min_length=2, max_length=200)
    version_label: str = Field(default="v1", max_length=80)
    descriptor: str = Field(default="", max_length=4000)
    performer: str | None = Field(default=None, max_length=200)
    state: str = Field(default="clean", max_length=120)
    custom_properties: dict[str, object] = Field(default_factory=dict)


class ElementPatchRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    performer: str | None = Field(default=None, max_length=200)
    creative_status: str | None = Field(default=None, max_length=40)
    custom_properties: dict[str, object] | None = Field(default=None)


class ElementVersionCreateRequest(BaseModel):
    asset_id: UUID
    version_label: str = Field(min_length=1, max_length=80)
    descriptor: str = Field(default="", max_length=4000)
    state: str = Field(default="clean", max_length=120)
    approval_status: str = Field(default="draft", max_length=40)


class ElementVersionPatchRequest(BaseModel):
    descriptor: str | None = Field(default=None, max_length=4000)
    state: str | None = Field(default=None, max_length=120)


class ElementResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    project_id: UUID
    category: str
    name: str
    handle: str
    performer: str | None
    creative_status: str
    current_version_id: UUID | None
    current_approval_status: str | None
    current_descriptor: str | None


class RightsUpdateRequest(BaseModel):
    status: str = Field(pattern="^(unknown|approved|blocked)$")
    rights_holder: str | None = Field(default=None, max_length=240)
    permitted_scope: str | None = Field(default=None, max_length=1000)
    territory: str | None = Field(default=None, max_length=120)


class ReferenceValidateRequest(BaseModel):
    asset_version_ids: list[UUID] = Field(min_length=1)


class ProjectPackageImport(BaseModel):
    package: dict[str, object]
    workspace_id: UUID
    title: str = Field(min_length=1, max_length=200)


class StoryDocumentUpsert(BaseModel):
    doc_type: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=1, max_length=240)
    content: dict[str, object] = Field(default_factory=dict)
    status: str = Field(default="draft", pattern="^(draft|locked)$")


class StoryDocumentResponse(BaseModel):
    id: UUID
    project_id: UUID
    doc_type: str
    title: str
    revision: int
    content: dict[str, object]
    status: str
    content_hash: str


class ShotCardCreate(BaseModel):
    scene_id: str = Field(min_length=1, max_length=80)
    shot_id: str = Field(min_length=1, max_length=80)
    material: dict[str, object] = Field(default_factory=dict)
    direction: dict[str, object] = Field(default_factory=dict)
    camera: dict[str, object] = Field(default_factory=dict)
    edit: dict[str, object] = Field(default_factory=dict)
    execution: dict[str, object] = Field(default_factory=dict)


class ShotCardPatch(BaseModel):
    material: dict[str, object] | None = None
    direction: dict[str, object] | None = None
    camera: dict[str, object] | None = None
    edit: dict[str, object] | None = None
    execution: dict[str, object] | None = None
    status: str | None = Field(default=None, pattern="^(draft|approved|in_production|locked)$")


class ShotCardResponse(BaseModel):
    id: UUID
    project_id: UUID
    scene_id: str
    shot_id: str
    status: str
    stale: bool
    material: dict[str, object]
    direction: dict[str, object]
    camera: dict[str, object]
    edit: dict[str, object]
    execution: dict[str, object]
    content_hash: str


class PromptCompileRequest(BaseModel):
    lane: str = Field(pattern="^(image|video|acting)$")
    approved_only: bool = False


class PromptPatchRequest(BaseModel):
    section: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1)


class PromptVersionResponse(BaseModel):
    id: UUID
    project_id: UUID
    shot_card_id: UUID
    lane: str
    revision: int
    content: str
    prompt_hash: str
    source_hash: str
    audit: dict[str, object]
    approval_status: str
    stale: bool


class KnowledgePackPreviewRequest(BaseModel):
    task_type: str = Field(pattern="^(story|breakdown|image|video|acting|audit|translation)$")
    project_id: UUID
    scene_id: str | None = Field(default=None, max_length=80)
    shot_id: str | None = Field(default=None, max_length=80)


class TextTaskRunRequest(KnowledgePackPreviewRequest):
    payload: dict[str, object] = Field(default_factory=dict)


class TextTaskRunResponse(BaseModel):
    task_type: str
    knowledge_pack_hash: str
    provider_request_id: str
    output: dict[str, object]


class ChangeSetCreate(BaseModel):
    project_id: UUID
    reason: str = Field(min_length=1, max_length=2000)
    record_type: str = Field(min_length=2, max_length=120)
    record_id: UUID
    payload: dict[str, object] = Field(default_factory=dict)


class ChangeSetResponse(BaseModel):
    id: UUID
    project_id: UUID
    reason: str
    record_type: str
    record_id: UUID
    affected: dict[str, object]
    status: str


class AIDirectorProposalRequest(BaseModel):
    project_id: UUID
    command: str = Field(min_length=1, max_length=2000)
    payload: dict[str, object] = Field(default_factory=dict)


class WorkflowReleaseCreate(BaseModel):
    workspace_id: UUID
    project_id: UUID | None = None
    release_id: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=1, max_length=240)
    model_id: str = Field(min_length=2, max_length=120)
    comfyui_version: str = Field(min_length=2, max_length=80)
    workflow_graph: dict[str, object] = Field(default_factory=dict)
    bindings: dict[str, object] = Field(default_factory=dict)
    model_manifest: dict[str, object] = Field(default_factory=dict)


class WorkflowReleaseResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    project_id: UUID | None
    release_id: str
    name: str
    model_id: str
    comfyui_version: str
    bindings: dict[str, object]
    model_manifest: dict[str, object]
    status: str


class ComfyExecutionRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID
    workflow_release_id: UUID
    model_id: str = Field(min_length=2, max_length=120)
    idempotency_key: str = Field(min_length=8, max_length=200)
    execution_mode: ExecutionMode = ExecutionMode.LOCAL
    parameters: dict[str, object] = Field(default_factory=dict)
    references: list[dict[str, object]] = Field(default_factory=list)


class ImageGenerationRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID | None = None
    model_id: str = Field(min_length=2, max_length=120)
    prompt: str = Field(min_length=1, max_length=8000)
    parameters: dict[str, object] = Field(default_factory=dict)
    references: list[UUID] = Field(default_factory=list)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=200)


class CastBuilderGenerateRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID
    model_id: str = Field(default="minimax_h3_image", max_length=120)
    fields: dict[str, object] = Field(default_factory=dict)
    create_element: bool = True
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=200)


class LocationBuilderGenerateRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID
    model_id: str = Field(default="minimax_h3_image", max_length=120)
    prompt: str = Field(min_length=1, max_length=8000)
    color_transfer: dict[str, object] = Field(default_factory=dict)
    camera: dict[str, object] = Field(default_factory=dict)
    parameters: dict[str, object] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=200)


class ImageEditRequest(BaseModel):
    model_id: str = Field(min_length=2, max_length=120)
    goal: str = Field(min_length=1, max_length=4000)
    preserve: list[str] = Field(default_factory=list)
    parameters: dict[str, object] = Field(default_factory=dict)


class VideoGenerationRequest(BaseModel):
    workspace_id: UUID
    project_id: UUID | None = None
    model_id: str = Field(min_length=2, max_length=120)
    prompt: str = Field(min_length=1, max_length=12000)
    parameters: dict[str, object] = Field(default_factory=dict)
    references: list[dict[str, object]] = Field(default_factory=list)
    keyframes: dict[str, object] = Field(default_factory=dict)
    native_audio: bool = True
    motion_control: dict[str, object] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=200)


class VideoEditRequest(BaseModel):
    action: str = Field(
        pattern="^(edit_video|extend|trim|reframe|upscale|remove_background|sdr_to_hdr|change_scene|relight|edit_color_palette)$"
    )
    model_id: str | None = Field(default=None, max_length=120)
    goal: str = Field(default="", max_length=4000)
    parameters: dict[str, object] = Field(default_factory=dict)
    preserve: list[str] = Field(default_factory=list)


class LocalizationRequest(BaseModel):
    workspace_id: UUID
    source_asset_id: UUID
    target_language: str = Field(min_length=2, max_length=40)
    translated_script: str = Field(min_length=1, max_length=8000)
    voice_reference_asset_version_ids: list[UUID] = Field(default_factory=list)


class CanvasGraphUpsert(BaseModel):
    project_id: UUID
    name: str = Field(min_length=1, max_length=240)
    graph: dict[str, object] = Field(default_factory=dict)


class CanvasGraphResponse(BaseModel):
    id: UUID
    project_id: UUID
    name: str
    graph: dict[str, object]
    status: str
    content_hash: str


class CanvasExecuteRequest(BaseModel):
    target_node_id: str | None = Field(default=None, max_length=120)


class AssetShareCreate(BaseModel):
    asset_id: UUID
    scope: str = Field(default="review", pattern="^(review|publish)$")
    expires_at: str | None = Field(default=None, max_length=40)


class AssetReviewRequest(BaseModel):
    status: str = Field(pattern="^(draft|changes_requested|approved|rejected|stale)$")


class ReviewCommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)
    timecode: str = Field(default="00:00:00:00", max_length=40)


class ReviewDecisionRequest(BaseModel):
    status: str = Field(pattern="^(approved|rejected|changes_requested)$")
    scene_id: str | None = Field(default=None, max_length=80)
    subject: str | None = Field(default=None, max_length=200)
    continuity: dict[str, object] = Field(default_factory=dict)


class TimelineCreate(BaseModel):
    name: str = Field(min_length=1, max_length=240)
    tracks: dict[str, object] = Field(default_factory=dict)


class TimelineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=240)
    tracks: dict[str, object] | None = None
    status: str | None = Field(default=None, pattern="^(draft|review|locked)$")


class ProjectRestoreRequest(BaseModel):
    backup_id: UUID
    workspace_id: UUID
    title: str = Field(min_length=1, max_length=200)
