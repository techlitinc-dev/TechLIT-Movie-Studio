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
