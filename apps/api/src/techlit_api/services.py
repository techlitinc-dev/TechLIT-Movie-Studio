import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5

from techlit_api.settings import Settings
from techlit_common.civitai import CivitaiLoRARequest, validate_civitai_lora_request
from techlit_common.file_queue import FileQueue, QueueMessage
from techlit_common.policy import (
    Actor,
    CloudAuthorizer,
    CloudPolicy,
    ExecutionMode,
    JobKind,
    JobState,
    PolicyError,
    validate_media_model,
)
from techlit_common.runpod import FakeRunPodGateway, ManagedTemplatePolicy, RunPodGateway


@dataclass(slots=True)
class JobRecord:
    job_id: str
    workspace_id: str
    project_id: str
    kind: JobKind
    state: JobState
    idempotency_key: str
    request: dict[str, object]
    policy_snapshot: dict[str, object]
    trace_id: str

    def response(self) -> dict[str, object]:
        return {
            "job_id": self.job_id,
            "workspace_id": self.workspace_id,
            "project_id": self.project_id,
            "kind": self.kind,
            "state": self.state,
            "idempotency_key": self.idempotency_key,
            "request": self.request,
            "policy_snapshot": self.policy_snapshot,
            "trace_id": self.trace_id,
        }


class JobService:
    _TRANSITIONS = {
        JobState.DRAFT: {JobState.VALIDATING},
        JobState.VALIDATING: {
            JobState.QUEUED,
            JobState.WAITING_FOR_CLOUD,
            JobState.FAILED_PERMANENT,
        },
        JobState.WAITING_FOR_CLOUD: {JobState.QUEUED, JobState.CANCELLED},
        JobState.QUEUED: {JobState.PROVISIONING, JobState.RUNNING, JobState.CANCELLED},
        JobState.PROVISIONING: {JobState.RUNNING, JobState.FAILED_RETRYABLE, JobState.CANCELLED},
        JobState.RUNNING: {JobState.UPLOADING, JobState.FAILED_RETRYABLE, JobState.CANCELLED},
        JobState.UPLOADING: {JobState.SUCCEEDED, JobState.FAILED_RETRYABLE},
        JobState.FAILED_RETRYABLE: {JobState.QUEUED, JobState.CANCELLED},
    }

    def __init__(self, queue: FileQueue | None = None) -> None:
        self.jobs: dict[str, JobRecord] = {}
        self._idempotency: dict[tuple[str, str], str] = {}
        self.queue = queue

    def submit(self, payload: dict[str, object]) -> JobRecord:
        key = (str(payload["workspace_id"]), str(payload["idempotency_key"]))
        if key in self._idempotency:
            return self.jobs[self._idempotency[key]]

        kind = JobKind(str(payload["kind"]))
        execution_mode = ExecutionMode(str(payload.get("execution_mode", "local")))
        model_id = payload.get("model_id")
        if kind in {JobKind.IMAGE, JobKind.VIDEO}:
            if not isinstance(model_id, str) or not model_id:
                raise PolicyError("Image and video jobs require model_id.")
            validate_media_model(model_id)

        state = (
            JobState.WAITING_FOR_CLOUD if execution_mode == ExecutionMode.LOCAL else JobState.QUEUED
        )
        record = JobRecord(
            job_id=str(uuid4()),
            workspace_id=str(payload["workspace_id"]),
            project_id=str(payload["project_id"]),
            kind=kind,
            state=state,
            idempotency_key=str(payload["idempotency_key"]),
            request=dict(payload.get("request") or {}),
            policy_snapshot=dict(payload.get("policy_snapshot") or {}),
            trace_id=str(uuid4()),
        )
        self.jobs[record.job_id] = record
        self._idempotency[key] = record.job_id
        if self.queue is not None and state == JobState.QUEUED:
            self.queue.enqueue(
                QueueMessage(
                    kind=kind.value,
                    payload={"job_id": record.job_id, "state": state.value},
                )
            )
        return record

    def transition(self, job_id: str, to_state: JobState, message: str | None = None) -> JobRecord:
        record = self.jobs[job_id]
        allowed = self._TRANSITIONS.get(record.state, set())
        if to_state not in allowed:
            suffix = f": {message}" if message else ""
            raise PolicyError(f"Invalid job transition {record.state} -> {to_state}{suffix}")
        record.state = to_state
        return record

    def get(self, job_id: str) -> JobRecord:
        try:
            return self.jobs[job_id]
        except KeyError as exc:
            raise PolicyError(f"Unknown job '{job_id}'.") from exc


@dataclass(slots=True)
class CloudSessionRecord:
    id: str
    project_id: str
    state: str
    selected_pod_id: str | None
    network_volume_id: str | None
    idempotency_key: str


@dataclass(slots=True)
class CloudPodRecord:
    id: str
    pod_id: str
    name: str
    template_id: str
    gpu: str
    data_center: str
    network_volume_id: str
    runtime_state: str
    health: str
    last_activity_at: datetime

    def response(self) -> dict[str, object]:
        return {
            "id": self.id,
            "pod_id": self.pod_id,
            "name": self.name,
            "template_id": self.template_id,
            "gpu": self.gpu,
            "data_center": self.data_center,
            "network_volume_id": self.network_volume_id,
            "runtime_state": self.runtime_state,
            "health": self.health,
        }


class CloudService:
    def __init__(
        self,
        settings: Settings,
        gateway: RunPodGateway | None = None,
        authorizer: CloudAuthorizer | None = None,
    ) -> None:
        self.settings = settings
        self.template_policy = ManagedTemplatePolicy(
            template_id=settings.runpod_template_id,
            inactivity_cleanup_minutes=20,
        )
        self.gateway = gateway or FakeRunPodGateway()
        self.authorizer = authorizer or CloudAuthorizer()
        self.sessions: dict[str, CloudSessionRecord] = {}
        self.selected_pods: dict[str, str] = {}
        self.pods = [
            CloudPodRecord(
                id=str(uuid5(NAMESPACE_URL, "techlit/runpod-managed-001")),
                pod_id="runpod-managed-001",
                name="MiniMax managed template",
                template_id=self.template_policy.template_id,
                gpu="configured-by-template",
                data_center=settings.runpod_datacenter_id or "template-default",
                network_volume_id=settings.runpod_network_volume_id or "template-volume",
                runtime_state="idle",
                health="healthy",
                last_activity_at=datetime.now(UTC),
            )
        ]

    def _touch_pod(self, pod_id: str) -> None:
        pod = next((item for item in self.pods if item.pod_id == pod_id), None)
        if pod is not None:
            pod.last_activity_at = datetime.now(UTC)
            pod.runtime_state = "active"
            pod.health = "healthy"

    def reconcile_managed_pods(self, now: datetime | None = None) -> dict[str, object]:
        checked_at = now or datetime.now(UTC)
        deleted: list[str] = []
        for pod in self.pods:
            age = checked_at - pod.last_activity_at
            if pod.runtime_state == "active" and age.total_seconds() >= (
                self.template_policy.inactivity_cleanup_minutes * 60
            ):
                self.gateway.delete_pod(pod.pod_id)
                pod.runtime_state = "deleted"
                pod.health = "unknown"
                deleted.append(pod.pod_id)
        for session in self.sessions.values():
            if session.selected_pod_id in deleted:
                session.state = "pod_deleted"
        return {
            "template_id": self.template_policy.template_id,
            "inactivity_cleanup_minutes": self.template_policy.inactivity_cleanup_minutes,
            "deleted_pods": deleted,
            "pods": self.eligible_pods(),
        }

    def require_ready_pod(self, project_id: str) -> str:
        pod_id = self.selected_pods.get(project_id)
        if pod_id is None:
            raise PolicyError(
                "Cloud execution requires an explicit cloud session and Pod selection."
            )
        pod = next((item for item in self.pods if item.pod_id == pod_id), None)
        if pod is None or pod.runtime_state == "deleted":
            raise PolicyError("Selected Pod was removed by the managed template cleanup.")
        self._touch_pod(pod_id)
        return pod_id

    def create_or_update_session(
        self,
        *,
        actor: Actor,
        project_id: str,
        desired_mode: ExecutionMode,
        idempotency_key: str,
        create_pod: bool,
        selected_pod_id: str | None,
        budget_ok: bool,
        license_ok: bool,
        preflight_ok: bool,
    ) -> CloudSessionRecord:
        policy = CloudPolicy(
            project_id=project_id,
            desired_mode=desired_mode,
            cloud_session_status="requested" if desired_mode == ExecutionMode.CLOUD else None,
            budget_ok=budget_ok,
            license_ok=license_ok,
            preflight_ok=preflight_ok,
            idempotency_key=idempotency_key,
            has_active_pod=False,
        )

        if desired_mode == ExecutionMode.LOCAL:
            record = CloudSessionRecord(
                id=str(uuid4()),
                project_id=project_id,
                state="local",
                selected_pod_id=None,
                network_volume_id=self.settings.runpod_network_volume_id,
                idempotency_key=idempotency_key,
            )
            self.sessions[record.id] = record
            return record

        if create_pod:
            self.authorizer.authorize("create_pod", actor, policy)
            pod_id = self.gateway.create_pod(template_id=self.template_policy.template_id)
            selected_pod_id = pod_id
            self.pods.append(
                CloudPodRecord(
                    id=str(uuid4()),
                    pod_id=pod_id,
                    name="MiniMax managed template",
                    template_id=self.template_policy.template_id,
                    gpu="configured-by-template",
                    data_center=self.settings.runpod_datacenter_id or "template-default",
                    network_volume_id=self.settings.runpod_network_volume_id or "template-volume",
                    runtime_state="active",
                    health="healthy",
                    last_activity_at=datetime.now(UTC),
                )
            )
        elif selected_pod_id is not None:
            self.authorizer.authorize("bind_pod", actor, policy)
            pod = next((item for item in self.pods if item.id == selected_pod_id), None)
            if pod is None or pod.runtime_state == "deleted":
                raise PolicyError(
                    f"Selected Pod '{selected_pod_id}' is not eligible for this project."
                )
            selected_pod_id = pod.pod_id
            self._touch_pod(selected_pod_id)
        else:
            raise PolicyError(
                "Cloud mode requires an existing Pod selection or explicit create_pod=true."
            )

        record = CloudSessionRecord(
            id=str(uuid4()),
            project_id=project_id,
            state="ready",
            selected_pod_id=selected_pod_id,
            network_volume_id=self.settings.runpod_network_volume_id,
            idempotency_key=idempotency_key,
        )
        self.sessions[record.id] = record
        if selected_pod_id is not None:
            self.selected_pods[project_id] = selected_pod_id
        return record

    def get(self, session_id: str) -> CloudSessionRecord:
        try:
            return self.sessions[session_id]
        except KeyError as exc:
            raise PolicyError(f"Unknown cloud session '{session_id}'.") from exc

    def eligible_pods(self) -> list[dict[str, object]]:
        return [pod.response() for pod in self.pods]


@dataclass(slots=True)
class LoRAImportRecord:
    id: str
    job_id: str
    state: JobState
    source_url: str
    display_name: str
    intended_workflow: str
    manifest: dict[str, object]


class LoRAImportService:
    def __init__(self, settings: Settings, job_service: JobService) -> None:
        self.settings = settings
        self.job_service = job_service
        self.records: dict[str, LoRAImportRecord] = {}

    def create(self, payload: dict[str, object]) -> LoRAImportRecord:
        request = CivitaiLoRARequest(
            source_url=str(payload["source_url"]),
            display_name=str(payload["display_name"]),
            intended_workflow=str(payload["intended_workflow"]),
            license_confirmed=bool(payload["license_confirmed"]),
        )
        validate_civitai_lora_request(request, self.settings.civitai_hosts)

        job = self.job_service.submit(
            {
                "workspace_id": payload["workspace_id"],
                "project_id": payload.get("project_id") or payload["workspace_id"],
                "kind": JobKind.LORA_IMPORT,
                "idempotency_key": f"lora-{secrets.token_urlsafe(12)}",
                "execution_mode": "local",
                "request": {
                    "source_url": request.source_url,
                    "display_name": request.display_name,
                    "intended_workflow": request.intended_workflow,
                },
                "policy_snapshot": {"allowed_hosts": sorted(self.settings.civitai_hosts)},
            }
        )
        record = LoRAImportRecord(
            id=str(uuid4()),
            job_id=job.job_id,
            state=job.state,
            source_url=request.source_url,
            display_name=request.display_name,
            intended_workflow=request.intended_workflow,
            manifest={
                "source_url": request.source_url,
                "source_host": request.source_url.split("/")[2],
                "intended_workflow": request.intended_workflow,
                "license_confirmed": request.license_confirmed,
                "volume_directory": "/workspace/models/loras",
                "managed_template_id": self.settings.runpod_template_id,
            },
        )
        self.records[record.id] = record
        return record

    def list(self) -> list[LoRAImportRecord]:
        return list(self.records.values())

    def get(self, record_id: str) -> LoRAImportRecord:
        try:
            return self.records[record_id]
        except KeyError as exc:
            raise PolicyError(f"Unknown LoRA import '{record_id}'.") from exc


@dataclass(slots=True)
class ArtifactRecord:
    id: str
    filename: str
    content_type: str
    byte_size: int
    sha256: str
    storage_path: Path


class ArtifactService:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.records: dict[str, ArtifactRecord] = {}
        self.download_tokens: dict[str, str] = {}

    def commit(
        self,
        *,
        filename: str,
        content_type: str,
        content: bytes,
        expected_sha256: str,
    ) -> ArtifactRecord:
        actual_sha256 = hashlib.sha256(content).hexdigest()
        if actual_sha256.lower() != expected_sha256.lower():
            raise PolicyError("Artifact checksum mismatch.")
        artifact_id = str(uuid4())
        storage_path = self.root / f"{artifact_id}-{filename}"
        temporary_path = storage_path.with_suffix(storage_path.suffix + ".tmp")
        temporary_path.write_bytes(content)
        temporary_path.replace(storage_path)
        record = ArtifactRecord(
            id=artifact_id,
            filename=filename,
            content_type=content_type,
            byte_size=len(content),
            sha256=actual_sha256,
            storage_path=storage_path,
        )
        self.records[artifact_id] = record
        token = secrets.token_urlsafe(24)
        self.download_tokens[token] = artifact_id
        return record

    def get(self, artifact_id: str) -> ArtifactRecord:
        try:
            return self.records[artifact_id]
        except KeyError as exc:
            raise PolicyError(f"Unknown artifact '{artifact_id}'.") from exc

    def resolve_download_token(self, token: str) -> ArtifactRecord:
        try:
            return self.get(self.download_tokens[token])
        except KeyError as exc:
            raise PolicyError("Invalid or expired download token.") from exc
