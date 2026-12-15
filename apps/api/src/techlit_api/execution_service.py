import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from techlit_api.models import WorkflowRelease
from techlit_api.services import CloudService, JobService, LoRAImportService
from techlit_common.policy import (
    ExecutionMode,
    JobKind,
    JobState,
    PolicyError,
    validate_media_model,
)

H3_VIDEO_LIMITS = {"image": 9, "video": 3, "audio": 3}


@dataclass(slots=True)
class ComfyResult:
    prompt_id: str
    outputs: dict[str, Any]


class ComfyGateway(Protocol):
    def submit(self, *, pod_id: str, prompt: dict[str, Any]) -> ComfyResult: ...


@dataclass(slots=True)
class FakeComfyGateway:
    calls: list[dict[str, Any]] = field(default_factory=list)

    def submit(self, *, pod_id: str, prompt: dict[str, Any]) -> ComfyResult:
        self.calls.append({"pod_id": pod_id, "prompt": prompt})
        parameters = prompt.get("parameters") if isinstance(prompt.get("parameters"), dict) else {}
        return ComfyResult(
            prompt_id=f"comfy-{uuid4()}",
            outputs={
                "video": {
                    "codec": "h264",
                    "width": int(parameters.get("width", 1344)),
                    "height": int(parameters.get("height", 768)),
                    "fps": int(parameters.get("fps", 24)),
                    "duration_seconds": round(int(parameters.get("frame_count", 124)) / 24, 3),
                    "audio": {"codec": "aac", "channels": 2, "sample_rate": 32000},
                },
                "sha256": hashlib.sha256(json.dumps(prompt, sort_keys=True).encode()).hexdigest(),
            },
        )


class VolumeStorage(Protocol):
    def write_bytes(self, relative_path: str, content: bytes) -> str: ...

    def read_bytes(self, relative_path: str) -> bytes: ...

    def exists(self, relative_path: str) -> bool: ...

    def sha256(self, relative_path: str) -> str: ...


class LocalVolumeStorage:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, relative_path: str) -> Path:
        if relative_path.startswith("/") or ".." in Path(relative_path).parts:
            raise PolicyError("Volume paths must be relative and cannot traverse directories.")
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def write_bytes(self, relative_path: str, content: bytes) -> str:
        path = self._resolve(relative_path)
        temporary_path = path.with_name(path.name + ".tmp")
        temporary_path.write_bytes(content)
        temporary_path.replace(path)
        return relative_path

    def read_bytes(self, relative_path: str) -> bytes:
        return self._resolve(relative_path).read_bytes()

    def exists(self, relative_path: str) -> bool:
        return self._resolve(relative_path).exists()

    def sha256(self, relative_path: str) -> str:
        return hashlib.sha256(self.read_bytes(relative_path)).hexdigest()


@dataclass(slots=True)
class CivitaiDownload:
    content: bytes
    source_revision: str
    declared_sha256: str | None = None


class CivitaiGateway(Protocol):
    def fetch_lora(self, source_url: str) -> CivitaiDownload: ...


@dataclass(slots=True)
class FakeCivitaiGateway:
    content: bytes = b"techlit-qualified-lora"
    source_revision: str = "civitai-revision-1"

    def fetch_lora(self, source_url: str) -> CivitaiDownload:
        return CivitaiDownload(
            content=self.content,
            source_revision=self.source_revision,
            declared_sha256=hashlib.sha256(self.content).hexdigest(),
        )


class ExecutionService:
    def __init__(
        self,
        *,
        job_service: JobService,
        cloud_service: CloudService,
        lora_service: LoRAImportService,
        comfy_gateway: ComfyGateway | None = None,
        volume: VolumeStorage | None = None,
        civitai_gateway: CivitaiGateway | None = None,
    ) -> None:
        self.job_service = job_service
        self.cloud_service = cloud_service
        self.lora_service = lora_service
        self.comfy_gateway = comfy_gateway or FakeComfyGateway()
        self.volume = volume or LocalVolumeStorage(Path(".runtime/network-volume"))
        self.civitai_gateway = civitai_gateway or FakeCivitaiGateway()

    def create_workflow_release(self, db: Session, payload: dict[str, Any]) -> WorkflowRelease:
        capability = validate_media_model(str(payload["model_id"]))
        graph = dict(payload.get("workflow_graph") or {})
        bindings = dict(payload.get("bindings") or {})
        self._validate_graph_bindings(graph, bindings)
        existing = db.execute(
            select(WorkflowRelease).where(WorkflowRelease.release_id == str(payload["release_id"]))
        ).scalar_one_or_none()
        if existing is not None:
            raise PolicyError(f"Workflow release '{payload['release_id']}' already exists.")
        release = WorkflowRelease(
            id=str(uuid4()),
            workspace_id=str(payload["workspace_id"]),
            project_id=payload.get("project_id"),
            release_id=str(payload["release_id"]),
            name=str(payload["name"]),
            model_id=capability.id,
            comfyui_version=str(payload["comfyui_version"]),
            workflow_graph=graph,
            bindings=bindings,
            model_manifest=dict(payload.get("model_manifest") or {}),
            status="draft",
        )
        db.add(release)
        db.commit()
        db.refresh(release)
        return release

    def _validate_graph_bindings(self, graph: dict[str, Any], bindings: dict[str, Any]) -> None:
        nodes = graph.get("nodes")
        if not isinstance(nodes, list):
            if bindings:
                raise PolicyError(
                    "Workflow graph must contain a nodes array when bindings are used."
                )
            return
        node_ids = {str(node.get("id")) for node in nodes if isinstance(node, dict)}
        for semantic, binding in bindings.items():
            if not isinstance(binding, dict):
                raise PolicyError(f"Workflow binding '{semantic}' must be an object.")
            node_id = str(binding.get("node") or "")
            if node_id not in node_ids:
                raise PolicyError(
                    f"Workflow binding '{semantic}' references unknown node '{node_id}'."
                )

    def list_workflow_releases(self, db: Session, workspace_id: str) -> list[dict[str, Any]]:
        releases = list(
            db.execute(
                select(WorkflowRelease)
                .where(WorkflowRelease.workspace_id == workspace_id)
                .order_by(WorkflowRelease.updated_at.desc())
            ).scalars()
        )
        return [self._workflow_response(release) for release in releases]

    def get_workflow_release(self, db: Session, release_id: str) -> WorkflowRelease:
        release = db.get(WorkflowRelease, release_id)
        if release is None:
            raise PolicyError(f"Unknown workflow release '{release_id}'.")
        return release

    def _workflow_response(self, release: WorkflowRelease) -> dict[str, Any]:
        return {
            "id": release.id,
            "workspace_id": release.workspace_id,
            "project_id": release.project_id,
            "release_id": release.release_id,
            "name": release.name,
            "model_id": release.model_id,
            "comfyui_version": release.comfyui_version,
            "bindings": release.bindings,
            "model_manifest": release.model_manifest,
            "status": release.status,
        }

    def workflow_readiness(self, db: Session, release_id: str) -> dict[str, Any]:
        release = self.get_workflow_release(db, release_id)
        required_files = release.model_manifest.get("required_files")
        if not isinstance(required_files, list):
            return {
                "release_id": release.release_id,
                "status": "fail",
                "reasons": ["model_manifest.required_files must be a list"],
            }
        reasons = []
        verified = []
        for item in required_files:
            if not isinstance(item, dict):
                reasons.append("Every required file entry must be an object.")
                continue
            path = str(item.get("path") or "")
            expected_sha = str(item.get("sha256") or "")
            if not path or not expected_sha:
                reasons.append("Required file entries need path and sha256.")
                continue
            if not self.volume.exists(path):
                reasons.append(f"Missing model file: {path}")
                continue
            actual_sha = self.volume.sha256(path)
            if actual_sha.lower() != expected_sha.lower():
                reasons.append(f"Checksum mismatch for {path}")
                continue
            verified.append(path)
        return {
            "release_id": release.release_id,
            "status": "pass" if not reasons else "fail",
            "verified_files": verified,
            "reasons": reasons,
        }

    def qualify_workflow_release(self, db: Session, release_id: str) -> WorkflowRelease:
        release = self.get_workflow_release(db, release_id)
        readiness = self.workflow_readiness(db, release_id)
        if readiness["status"] != "pass":
            raise PolicyError("Workflow readiness must pass before qualification.")
        release.status = "qualified"
        db.commit()
        db.refresh(release)
        return release

    def execute_comfy_generation(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        capability = validate_media_model(str(payload["model_id"]))
        release = self.get_workflow_release(db, str(payload["workflow_release_id"]))
        if release.model_id != capability.id:
            raise PolicyError(
                f"Workflow release '{release.release_id}' is bound to '{release.model_id}'."
            )
        if release.status == "retired":
            raise PolicyError("Retired workflow releases cannot execute.")
        parameters = dict(payload.get("parameters") or {})
        self._validate_parameters(release, capability.modality, parameters)
        references = list(payload.get("references") or [])
        self._validate_references(references)
        execution_mode = ExecutionMode(str(payload.get("execution_mode", "local")))
        job = self.job_service.submit(
            {
                "workspace_id": payload["workspace_id"],
                "project_id": payload["project_id"],
                "kind": JobKind.VIDEO if capability.modality == "video_audio" else JobKind.IMAGE,
                "idempotency_key": payload["idempotency_key"],
                "execution_mode": execution_mode,
                "model_id": capability.id,
                "request": {
                    "workflow_release_id": release.id,
                    "parameters": parameters,
                    "references": references,
                },
                "policy_snapshot": {
                    "workflow_release_status": release.status,
                    "model_manifest": release.model_manifest,
                },
            }
        )
        if execution_mode == ExecutionMode.LOCAL:
            return {
                "job_id": job.job_id,
                "state": job.state,
                "prompt_id": None,
                "pod_id": None,
                "output_manifest": None,
            }

        pod_id = self.cloud_service.require_ready_pod(str(payload["project_id"]))
        self.job_service.transition(job.job_id, JobState.RUNNING)
        result = self.comfy_gateway.submit(
            pod_id=pod_id,
            prompt={
                "workflow_release": release.release_id,
                "workflow_graph": release.workflow_graph,
                "bindings": release.bindings,
                "parameters": parameters,
                "references": references,
            },
        )
        self.job_service.transition(job.job_id, JobState.UPLOADING)
        self.job_service.transition(job.job_id, JobState.SUCCEEDED)
        output_manifest = {
            "job_id": job.job_id,
            "prompt_id": result.prompt_id,
            "pod_id": pod_id,
            "model_id": capability.id,
            "workflow_release_id": release.release_id,
            "parameters": parameters,
            "references": references,
            "outputs": result.outputs,
        }
        return {
            "job_id": job.job_id,
            "state": JobState.SUCCEEDED,
            "prompt_id": result.prompt_id,
            "pod_id": pod_id,
            "output_manifest": output_manifest,
        }

    def _validate_parameters(
        self, release: WorkflowRelease, modality: str, parameters: dict[str, Any]
    ) -> None:
        unknown = sorted(set(parameters) - set(release.bindings))
        if unknown:
            raise PolicyError(f"Unknown workflow parameters: {', '.join(unknown)}")
        if modality != "video_audio":
            return
        width = int(parameters.get("width", 1344))
        height = int(parameters.get("height", 768))
        fps = int(parameters.get("fps", 24))
        frame_count = int(parameters.get("frame_count", 124))
        if width % 32 != 0 or height % 32 != 0:
            raise PolicyError("H3 dimensions must align to multiples of 32.")
        if min(width, height) != 768:
            raise PolicyError("H3 video uses a 768-pixel short edge.")
        if fps != 24:
            raise PolicyError("H3 video runs at 24 FPS.")
        if not 107 <= frame_count <= 360 or (frame_count - 5) % 17 != 0:
            raise PolicyError("H3 frame count must use the 17k + 5 grid.")

    def _validate_references(self, references: list[dict[str, Any]]) -> None:
        counts: dict[str, int] = {"image": 0, "video": 0, "audio": 0}
        for reference in references:
            role = str(reference.get("role") or "")
            if role not in counts:
                raise PolicyError(f"Unknown reference role '{role}'.")
            counts[role] += 1
        for role, count in counts.items():
            if count > H3_VIDEO_LIMITS[role]:
                raise PolicyError(f"Too many {role} references: {count}/{H3_VIDEO_LIMITS[role]}.")

    def start_lora_download(self, record_id: str) -> dict[str, Any]:
        record = self.lora_service.get(record_id)
        download = self.civitai_gateway.fetch_lora(record.source_url)
        actual_sha = hashlib.sha256(download.content).hexdigest()
        if download.declared_sha256 and download.declared_sha256.lower() != actual_sha.lower():
            raise PolicyError("Civitai LoRA checksum mismatch.")
        relative_path = f"models/loras/{record.id}.safetensors"
        self.volume.write_bytes(relative_path, download.content)
        record.manifest.update(
            {
                "volume_path": relative_path,
                "sha256": actual_sha,
                "bytes": len(download.content),
                "source_revision": download.source_revision,
                "approval_state": "draft",
                "volume_directory": "/workspace/models/loras",
            }
        )
        record.state = JobState.SUCCEEDED
        return {
            "id": record.id,
            "job_id": record.job_id,
            "state": record.state,
            "source_url": record.source_url,
            "display_name": record.display_name,
            "intended_workflow": record.intended_workflow,
            "manifest": record.manifest,
        }
