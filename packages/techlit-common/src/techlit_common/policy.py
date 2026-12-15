from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Final, Literal


class PolicyError(ValueError):
    """Raised when a project or provider policy would be violated."""


class ExecutionMode(StrEnum):
    LOCAL = "local"
    CLOUD = "cloud"


class JobKind(StrEnum):
    STORY = "story"
    IMAGE = "image"
    VIDEO = "video"
    LORA_IMPORT = "lora_import"
    POSTPROCESS = "postprocess"
    EXPORT = "export"


class JobState(StrEnum):
    DRAFT = "draft"
    VALIDATING = "validating"
    WAITING_FOR_CLOUD = "waiting_for_cloud"
    QUEUED = "queued"
    PROVISIONING = "provisioning"
    RUNNING = "running"
    UPLOADING = "uploading"
    SUCCEEDED = "succeeded"
    FAILED_RETRYABLE = "failed_retryable"
    FAILED_PERMANENT = "failed_permanent"
    CANCELLED = "cancelled"


MediaModality = Literal["image", "video_audio"]


@dataclass(frozen=True, slots=True)
class MediaModelCapability:
    id: str
    modality: MediaModality
    adapters: tuple[str, ...]
    enabled: bool = True


MEDIA_MODELS: Final[MappingProxyType[str, MediaModelCapability]] = MappingProxyType(
    {
        "minimax_h3_image": MediaModelCapability(
            id="minimax_h3_image",
            modality="image",
            adapters=("comfyui_h3_image", "minimax_images"),
        ),
        "gpt_image": MediaModelCapability(
            id="gpt_image",
            modality="image",
            adapters=("openai_images",),
        ),
        "minimax_h3_ref2va": MediaModelCapability(
            id="minimax_h3_ref2va",
            modality="video_audio",
            adapters=("comfyui_h3_ref2va",),
        ),
        "minimax_h3_fl2va": MediaModelCapability(
            id="minimax_h3_fl2va",
            modality="video_audio",
            adapters=("comfyui_h3_fl2va",),
        ),
    }
)


def validate_media_model(model_id: str) -> MediaModelCapability:
    capability = MEDIA_MODELS.get(model_id)
    if capability is None:
        allowed = ", ".join(sorted(MEDIA_MODELS))
        raise PolicyError(f"Unknown media model '{model_id}'. Allowed models: {allowed}")
    if not capability.enabled:
        raise PolicyError(f"Media model '{model_id}' is disabled by policy.")
    return capability


@dataclass(frozen=True, slots=True)
class Actor:
    permissions: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True, slots=True)
class CloudPolicy:
    project_id: str
    desired_mode: ExecutionMode
    cloud_session_status: str | None
    budget_ok: bool
    license_ok: bool
    preflight_ok: bool
    idempotency_key: str | None
    has_active_pod: bool = False


class CloudAuthorizer:
    """Enforces the lowest-layer boundary for RunPod create/start operations."""

    _MUTATING_ACTIONS = frozenset({"create_pod", "start_pod"})
    _SESSION_STATES = frozenset({"requested", "provisioning", "ready", "busy"})

    def authorize(self, action: str, actor: Actor, policy: CloudPolicy) -> None:
        if action in self._MUTATING_ACTIONS:
            self._authorize_mutating_action(actor, policy)

    def _authorize_mutating_action(self, actor: Actor, policy: CloudPolicy) -> None:
        if policy.desired_mode != ExecutionMode.CLOUD:
            raise PolicyError("RunPod Pods can be created or started only in explicit cloud mode.")
        if "cloud:execute" not in actor.permissions:
            raise PolicyError("Actor lacks cloud:execute permission.")
        if policy.cloud_session_status not in self._SESSION_STATES:
            raise PolicyError("A valid cloud session is required before creating or starting a Pod.")
        if not policy.budget_ok:
            raise PolicyError("Cloud execution is blocked by the project budget.")
        if not policy.license_ok:
            raise PolicyError("Cloud execution is blocked by model or media rights.")
        if not policy.preflight_ok:
            raise PolicyError("Cloud preflight checks have not passed.")
        if not policy.idempotency_key:
            raise PolicyError("An idempotency key is required.")
        if policy.has_active_pod:
            raise PolicyError("The cloud session already has an active Pod.")
