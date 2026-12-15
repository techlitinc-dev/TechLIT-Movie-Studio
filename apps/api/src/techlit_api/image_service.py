import base64
import hashlib
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import uuid4

from sqlalchemy.orm import Session

from techlit_api.models import Asset
from techlit_api.studio_service import StudioService
from techlit_common.policy import PolicyError, validate_media_model

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ImageProviderGateway(Protocol):
    def generate(self, *, model_id: str, prompt: str, parameters: dict[str, Any]) -> bytes: ...

    def edit(self, *, model_id: str, prompt: str, parameters: dict[str, Any]) -> bytes: ...


@dataclass(slots=True)
class StaticImageProvider:
    calls: list[dict[str, Any]] | None = None

    def generate(self, *, model_id: str, prompt: str, parameters: dict[str, Any]) -> bytes:
        if self.calls is not None:
            self.calls.append({"model_id": model_id, "prompt": prompt, "parameters": parameters})
        digest = hashlib.sha256(f"{model_id}:{prompt}".encode()).digest()
        return PNG_SIGNATURE + digest

    def edit(self, *, model_id: str, prompt: str, parameters: dict[str, Any]) -> bytes:
        if self.calls is not None:
            self.calls.append({"model_id": model_id, "prompt": prompt, "parameters": parameters})
        digest = hashlib.sha256(f"edit:{model_id}:{prompt}".encode()).digest()
        return PNG_SIGNATURE + digest


class ImageStudioService:
    def __init__(
        self,
        studio_service: StudioService,
        provider: ImageProviderGateway | None = None,
    ) -> None:
        self.studio_service = studio_service
        self.provider = provider or StaticImageProvider()

    def _validate_image_model(self, model_id: str):
        capability = validate_media_model(model_id)
        if capability.modality != "image":
            raise PolicyError(f"Model '{model_id}' is not approved for image generation.")
        return capability

    def _validate_references(self, db: Session, references: list[str]) -> list[dict[str, Any]]:
        if not references:
            return []
        return list(self.studio_service.validate_references(db, references)["references"])

    def _commit_generation(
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
                declared_content_type="image/png",
                content_base64=content_base64,
                transform_manifest=manifest,
            )
        else:
            asset = self.studio_service.upload_asset(
                db,
                workspace_id=workspace_id,
                project_id=project_id,
                filename=filename,
                declared_content_type="image/png",
                content_base64=content_base64,
                rights_status="approved",
            )
        version = self.studio_service._latest_asset_version(db, asset.id)
        version.media_metadata = {
            **version.media_metadata,
            "generation": manifest,
        }
        db.commit()
        db.refresh(asset)
        return asset

    def generate_image(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        model_id = str(payload["model_id"])
        capability = self._validate_image_model(model_id)
        prompt = str(payload["prompt"]).strip()
        if not prompt:
            raise PolicyError("Image prompt is required.")
        parameters = dict(payload.get("parameters") or {})
        references = self._validate_references(
            db, [str(item) for item in payload.get("references", [])]
        )
        content = self.provider.generate(
            model_id=capability.id, prompt=prompt, parameters=parameters
        )
        manifest = {
            "task": "image_generation",
            "model_id": capability.id,
            "prompt": prompt,
            "parameters": parameters,
            "references": references,
            "provider_request_id": f"image-{uuid4()}",
        }
        asset = self._commit_generation(
            db,
            workspace_id=str(payload["workspace_id"]),
            project_id=str(payload["project_id"]) if payload.get("project_id") else None,
            filename=f"image-{uuid4().hex[:8]}.png",
            content=content,
            manifest=manifest,
        )
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
        }

    def generate_cast_builder(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        model_id = str(payload.get("model_id") or "minimax_h3_image")
        capability = self._validate_image_model(model_id)
        fields = dict(payload.get("fields") or {})
        ordered_fields = [
            "genre",
            "budget_in_millions",
            "era",
            "archetype",
            "identity",
            "physical_appearance",
            "details",
            "outfit",
        ]
        missing = [field for field in ordered_fields if field not in fields]
        if missing:
            raise PolicyError(f"Cast Builder fields are missing: {', '.join(missing)}.")
        prompt = (
            "Three studio photographs of the same approved character arranged side by side: "
            "front full body, back full body, large three-quarter close portrait. "
            f"Genre: {fields['genre']}. Era: {fields['era']}. Archetype: {fields['archetype']}. "
            f"Identity: {fields['identity']}. Appearance: {fields['physical_appearance']}. "
            f"Details: {fields['details']}. Outfit: {fields['outfit']}."
        )
        content = self.provider.generate(
            model_id=capability.id, prompt=prompt, parameters={"sheet": "three-panel"}
        )
        manifest = {
            "task": "cast_builder",
            "model_id": capability.id,
            "fields": fields,
            "prompt": prompt,
            "provider_request_id": f"cast-{uuid4()}",
        }
        asset = self._commit_generation(
            db,
            workspace_id=str(payload["workspace_id"]),
            project_id=str(payload["project_id"]),
            filename=f"cast-{uuid4().hex[:8]}.png",
            content=content,
            manifest=manifest,
        )
        element = None
        if bool(payload.get("create_element", True)):
            name = str(fields.get("identity") or "Cast Character").split(",")[0]
            element = self.studio_service.create_element(
                db,
                {
                    "workspace_id": str(payload["workspace_id"]),
                    "project_id": str(payload["project_id"]),
                    "asset_id": asset.id,
                    "category": "character",
                    "name": name,
                    "descriptor": prompt,
                    "state": "clean",
                    "custom_properties": {"cast_builder_fields": fields},
                },
            )
        response: dict[str, Any] = {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
            "element": self.studio_service.element_response(db, element)
            if element is not None
            else None,
        }
        return response

    def generate_location_builder(self, db: Session, payload: dict[str, Any]) -> dict[str, Any]:
        model_id = str(payload.get("model_id") or "minimax_h3_image")
        capability = self._validate_image_model(model_id)
        prompt = str(payload["prompt"]).strip()
        if not prompt:
            raise PolicyError("Location prompt is required.")
        parameters = dict(payload.get("parameters") or {})
        content = self.provider.generate(
            model_id=capability.id, prompt=prompt, parameters=parameters
        )
        manifest = {
            "task": "location_builder",
            "model_id": capability.id,
            "prompt": prompt,
            "parameters": parameters,
            "color_transfer": dict(payload.get("color_transfer") or {}),
            "camera": dict(payload.get("camera") or {}),
            "provider_request_id": f"location-{uuid4()}",
        }
        asset = self._commit_generation(
            db,
            workspace_id=str(payload["workspace_id"]),
            project_id=str(payload["project_id"]),
            filename=f"location-{uuid4().hex[:8]}.png",
            content=content,
            manifest=manifest,
        )
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
        }

    def edit_image(self, db: Session, asset_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        model_id = str(payload["model_id"])
        capability = self._validate_image_model(model_id)
        parent = db.get(Asset, asset_id)
        if parent is None or parent.deleted_at is not None:
            raise PolicyError("A visible source image is required for editing.")
        goal = str(payload["goal"]).strip()
        preserve = list(payload.get("preserve") or [])
        if not preserve:
            preserve = [
                "identity",
                "geometry",
                "camera",
                "wardrobe",
                "props",
                "light",
                "shadows",
                "grade",
            ]
        edit_prompt = (
            f"Edit the image: {goal}. CHANGE: {goal}. PRESERVE EXACTLY: {', '.join(preserve)}. "
            "ONLY CHANGE the requested goal; otherwise remain identical."
        )
        content = self.provider.edit(
            model_id=capability.id,
            prompt=edit_prompt,
            parameters=dict(payload.get("parameters") or {}),
        )
        parent_version = self.studio_service._latest_asset_version(db, parent.id)
        manifest = {
            "task": "image_edit",
            "model_id": capability.id,
            "goal": goal,
            "preserve": preserve,
            "source_asset_id": parent.id,
            "source_asset_version_id": parent_version.id,
            "provider_request_id": f"edit-{uuid4()}",
        }
        asset = self._commit_generation(
            db,
            workspace_id=parent.workspace_id,
            project_id=parent.project_id,
            filename=f"edit-{uuid4().hex[:8]}.png",
            content=content,
            manifest=manifest,
            parent_asset_id=parent.id,
        )
        return {
            "asset": self.studio_service.get_asset(db, asset.id, "foundation-user"),
            "manifest": manifest,
        }
