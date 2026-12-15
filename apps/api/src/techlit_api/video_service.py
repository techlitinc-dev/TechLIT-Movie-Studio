import base64
import hashlib
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import uuid4

from sqlalchemy.orm import Session

from techlit_api.models import Asset
from techlit_api.studio_service import StudioService
from techlit_common.policy import PolicyError, validate_media_model

REFERENCE_LIMITS = {"image": 9, "video": 3, "audio": 3}
REFERENCE_ROLES = {
    "identity",
    "location",
    "prop",
    "style",
    "color",
    "motion",
    "camera",
    "voice",
    "audio",
}
GENERATIVE_VIDEO_ACTIONS = {"edit_video", "extend", "change_scene", "relight"}


class VideoProviderGateway(Protocol):
    def generate_video(
        self, *, model_id: str, prompt: str, parameters: dict[str, Any]
    ) -> bytes: ...

    def postprocess(self, *, source: bytes, action: str, parameters: dict[str, Any]) -> bytes: ...

    def extract_audio(self, *, source: bytes) -> bytes: ...


@dataclass(slots=True)
class StaticVideoProvider:
    calls: list[dict[str, Any]] | None = None

    def generate_video(self, *, model_id: str, prompt: str, parameters: dict[str, Any]) -> bytes:
        if self.calls is not None:
            self.calls.append({"kind": "generate_video", "model_id": model_id, "prompt": prompt})
        digest = hashlib.sha256(f"{model_id}:{prompt}".encode()).digest()
        return b"\x00\x00\x00\x18ftypisom" + digest + b"techlit-video"

    def postprocess(self, *, source: bytes, action: str, parameters: dict[str, Any]) -> bytes:
        if self.calls is not None:
            self.calls.append({"kind": "postprocess", "action": action})
        digest = hashlib.sha256(action.encode() + source).digest()
        return b"\x00\x00\x00\x18ftypisom" + digest + b"techlit-post"

    def extract_audio(self, *, source: bytes) -> bytes:
        if self.calls is not None:
            self.calls.append({"kind": "extract_audio"})
        digest = hashlib.sha256(b"audio" + source).digest()
        return b"RIFF" + (36 + len(digest)).to_bytes(4, "little") + b"WAVE" + digest


class VideoStudioService:
    def __init__(
        self,
        studio_service: StudioService,
        provider: VideoProviderGateway | None = None,
    ) -> None:
        self.studio_service = studio_service
        self.provider = provider or StaticVideoProvider()

    def _validate_video_model(self, model_id: str):
        capability = validate_media_model(model_id)
        if capability.modality != "video_audio":
            raise PolicyError(f"Model '{model_id}' is not approved for video generation.")
        return capability

    def _validate_parameters(self, parameters: dict[str, Any]) -> None:
        width = int(parameters.get("width", 1344))
        height = int(parameters.get("height", 768))
        fps = int(parameters.get("fps", 24))
        frame_count = int(parameters.get("frame_count", 124))
        if width % 32 != 0 or height % 32 != 0 or min(width, height) != 768:
            raise PolicyError("H3 video dimensions must align to 32 and use a 768 short edge.")
        if fps != 24:
            raise PolicyError("H3 video runs at 24 FPS.")
        if not 107 <= frame_count <= 360 or (frame_count - 5) % 17 != 0:
            raise PolicyError("H3 frame count must use the 17k + 5 grid.")

    def _validate_references(
        self, db: Session, references: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        counts = {"image": 0, "video": 0, "audio": 0}
        resolved = []
        for reference in references:
            role = str(reference.get("role") or "")
            if role not in REFERENCE_ROLES:
                raise PolicyError(f"Unknown video reference role '{role}'.")
            asset_version_id = str(reference.get("asset_version_id") or "")
            if not asset_version_id:
                raise PolicyError("Every video reference requires asset_version_id.")
            checked = self.studio_service.validate_references(db, [asset_version_id])["references"][
                0
            ]
            media_kind = (
                "audio"
                if role in {"voice", "audio"}
                else "video"
                if role in {"motion", "camera"}
                else "image"
            )
            counts[media_kind] += 1
            resolved.append({**reference, **checked, "media_role": media_kind})
        for media_kind, count in counts.items():
            if count > REFERENCE_LIMITS[media_kind]:
                raise PolicyError(
                    f"Too many {media_kind} references: {count}/{REFERENCE_LIMITS[media_kind]}."
                )
        return resolved

    def _commit_video(
        self,
        db: Session,
        *,
        workspace_id: str,
        project_id: str | None,
        filename: str,
        content: bytes,
        manifest: dict[str, Any],
        parent_asset_id: str | None = None,
    ) -> Asset:
        content_base64 = base64.b64encode(content).decode("ascii")
        if parent_asset_id is not None:
            asset = self.studio_service.create_derived_asset(
                db,
                parent_asset_id=parent_asset_id,
                filename=filename,
                declared_content_type="video/mp4",
                content_base64=content_base64,
                transform_manifest=manifest,
            )
        else:
            asset = self.studio_service.upload_asset(
                db,
                workspace_id=workspace_id,
                project_id=project_id,
                filename=filename,
                declared_content_type="video/mp4",
                content_base64=content_base64,
                rights_status="approved",
            )
        version = self.studio_service._latest_asset_version(db, asset.id)
        version.media_metadata = {**version.media_metadata, "generation": manifest}
        db.commit()
        db.refresh(asset)
        return asset

    def generate_video(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        model_id = str(payload["model_id"])
        capability = self._validate_video_model(model_id)
        prompt = str(payload["prompt"]).strip()
        if not prompt:
            raise PolicyError("Video prompt is required.")
        parameters = dict(payload.get("parameters") or {})
        self._validate_parameters(parameters)
        references = self._validate_references(db, list(payload.get("references") or []))
        keyframes = dict(payload.get("keyframes") or {})
        motion_control = dict(payload.get("motion_control") or {})
        if capability.id == "minimax_h3_fl2va" and not keyframes.get(
            "first_frame_asset_version_id"
        ):
            raise PolicyError("FL2VA keyframe generation requires a first-frame Asset version.")
        if capability.id == "minimax_h3_ref2va" and not references and not keyframes:
            raise PolicyError("Ref2VA requires at least one reference or keyframe.")
        if motion_control:
            roles = {reference["role"] for reference in references}
            if not ({"motion", "camera"} & roles):
                raise PolicyError("Motion Control requires a motion or camera video reference.")
            if "identity" not in roles:
                raise PolicyError("Motion Control requires an identity reference.")
        content = self.provider.generate_video(
            model_id=capability.id, prompt=prompt, parameters=parameters
        )
        manifest = {
            "task": "video_generation",
            "model_id": capability.id,
            "prompt": prompt,
            "parameters": parameters,
            "references": references,
            "keyframes": keyframes,
            "native_audio": bool(payload.get("native_audio", True)),
            "motion_control": motion_control,
            "provider_request_id": f"video-{uuid4()}",
        }
        asset = self._commit_video(
            db,
            workspace_id=str(payload["workspace_id"]),
            project_id=str(payload["project_id"]) if payload.get("project_id") else None,
            filename=f"video-{uuid4().hex[:8]}.mp4",
            content=content,
            manifest=manifest,
        )
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
        }

    def edit_video(self, db: Session, asset_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        parent = db.get(Asset, asset_id)
        if parent is None or parent.deleted_at is not None or parent.kind != "video":
            raise PolicyError("A visible source video is required.")
        action = str(payload["action"])
        parameters = dict(payload.get("parameters") or {})
        manifest: dict[str, Any] = {
            "task": "video_edit",
            "action": action,
            "source_asset_id": parent.id,
            "parameters": parameters,
            "preserve": list(payload.get("preserve") or []),
            "provider_request_id": f"video-edit-{uuid4()}",
        }
        if action in GENERATIVE_VIDEO_ACTIONS:
            model_id = str(payload.get("model_id") or "minimax_h3_ref2va")
            capability = self._validate_video_model(model_id)
            if action == "extend":
                capability = self._validate_video_model("minimax_h3_fl2va")
            manifest["model_id"] = capability.id
            manifest["goal"] = str(payload.get("goal") or action)
            prompt = (
                f"{action}: {manifest['goal']}. Preserve exactly: "
                f"{', '.join(manifest['preserve']) or 'all unnamed content'}."
            )
            content = self.provider.generate_video(
                model_id=capability.id,
                prompt=prompt,
                parameters={
                    **parameters,
                    "width": 1344,
                    "height": 768,
                    "fps": 24,
                    "frame_count": 124,
                },
            )
        else:
            parent_version = self.studio_service._latest_asset_version(db, parent.id)
            with open(parent_version.storage_key, "rb") as stream:
                source_content = stream.read()
            content = self.provider.postprocess(
                source=source_content, action=action, parameters=parameters
            )
            manifest["deterministic_postprocess"] = True
        asset = self._commit_video(
            db,
            workspace_id=parent.workspace_id,
            project_id=parent.project_id,
            filename=f"{action}-{uuid4().hex[:8]}.mp4",
            content=content,
            manifest=manifest,
            parent_asset_id=parent.id,
        )
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
        }

    def extract_audio(self, db: Session, asset_id: str) -> dict[str, Any]:
        parent = db.get(Asset, asset_id)
        if parent is None or parent.deleted_at is not None or parent.kind != "video":
            raise PolicyError("A visible source video is required for audio extraction.")
        parent_version = self.studio_service._latest_asset_version(db, parent.id)
        with open(parent_version.storage_key, "rb") as stream:
            source_content = stream.read()
        content = self.provider.extract_audio(source=source_content)
        asset = self.studio_service.upload_asset(
            db,
            workspace_id=parent.workspace_id,
            project_id=parent.project_id,
            filename=f"audio-{uuid4().hex[:8]}.wav",
            declared_content_type="audio/wav",
            content_base64=base64.b64encode(content).decode("ascii"),
            rights_status=parent.rights_status,
        )
        version = self.studio_service._latest_asset_version(db, asset.id)
        version.media_metadata = {
            **version.media_metadata,
            "generation": {
                "task": "extract_audio",
                "source_asset_id": parent.id,
                "source_asset_version_id": parent_version.id,
                "provider_request_id": f"audio-{uuid4()}",
            },
        }
        db.commit()
        db.refresh(asset)
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "source_asset_id": parent.id,
        }

    def localize_video(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        source = db.get(Asset, str(payload["source_asset_id"]))
        if source is None or source.deleted_at is not None or source.kind != "video":
            raise PolicyError("A visible source video is required for localization.")
        voice_refs = self.studio_service.validate_references(
            db,
            [str(item) for item in payload.get("voice_reference_asset_version_ids", [])],
        )["references"]
        prompt = (
            f"Localize to {payload['target_language']} with exact translated script: "
            f"{payload['translated_script']}"
        )
        content = self.provider.generate_video(
            model_id="minimax_h3_ref2va",
            prompt=prompt,
            parameters={"width": 1344, "height": 768, "fps": 24, "frame_count": 124},
        )
        manifest = {
            "task": "localization",
            "model_id": "minimax_h3_ref2va",
            "source_asset_id": source.id,
            "target_language": payload["target_language"],
            "translated_script": payload["translated_script"],
            "voice_references": voice_refs,
            "provider_request_id": f"localization-{uuid4()}",
        }
        asset = self._commit_video(
            db,
            workspace_id=source.workspace_id,
            project_id=source.project_id,
            filename=f"localized-{uuid4().hex[:8]}.mp4",
            content=content,
            manifest=manifest,
            parent_asset_id=source.id,
        )
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
        }
