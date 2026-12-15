import base64
import binascii
import csv
import hashlib
import io
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from techlit_api.models import (
    Asset,
    AssetVersion,
    Element,
    ElementMedia,
    ElementVersion,
    ExportJob,
    Favorite,
    Folder,
    Project,
    ProjectBudget,
    ProjectSettings,
    RightsRecord,
    Workspace,
)
from techlit_api.settings import Settings
from techlit_common.policy import PolicyError

MAX_ASSET_BYTES = 100_000_000

_MEDIA_SIGNATURES = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "image/webp": b"RIFF",
    "audio/wav": b"RIFF",
    "audio/mpeg": b"ID3",
}


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


def _content_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _detect_media(content: bytes) -> tuple[str, str]:
    if content.startswith(_MEDIA_SIGNATURES["image/png"]):
        return "image", "image/png"
    if content.startswith(_MEDIA_SIGNATURES["image/jpeg"]):
        return "image", "image/jpeg"
    if len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image", "image/webp"
    if len(content) >= 12 and content.startswith(b"RIFF") and content[8:12] == b"WAVE":
        return "audio", "audio/wav"
    if content.startswith(b"ID3") or (
        len(content) > 2 and content[0] == 0xFF and content[1] & 0xE0 == 0xE0
    ):
        return "audio", "audio/mpeg"
    if len(content) >= 12 and content[4:8] == b"ftyp":
        return "video", "video/mp4"
    raise PolicyError("Unsupported or unrecognized media content.")


def _normalize_declared_type(value: str) -> str:
    normalized = value.lower().strip()
    aliases = {
        "image/jpg": "image/jpeg",
        "image/x-png": "image/png",
        "audio/wave": "audio/wav",
        "audio/x-wav": "audio/wav",
        "audio/mp3": "audio/mpeg",
        "video/quicktime": "video/mp4",
    }
    return aliases.get(normalized, normalized)


class StudioService:
    def __init__(self, settings: Settings, storage_root: Path) -> None:
        self.settings = settings
        self.storage_root = storage_root
        self.storage_root.mkdir(parents=True, exist_ok=True)

    def ensure_workspace(self, db: Session, workspace_id: str) -> None:
        if db.get(Workspace, workspace_id) is None:
            db.add(Workspace(id=workspace_id, name="TechLIT Workspace"))
            db.commit()

    def create_project(
        self,
        db: Session,
        *,
        workspace_id: str,
        title: str,
        slug: str | None,
        owner_id: str,
    ) -> Project:
        self.ensure_workspace(db, workspace_id)
        base_slug = _slugify(slug or title)
        candidate = base_slug
        suffix = 2
        while db.execute(select(Project).where(Project.slug == candidate)).scalar_one_or_none():
            candidate = f"{base_slug}-{suffix}"
            suffix += 1
        project = Project(
            id=str(uuid4()),
            workspace_id=workspace_id,
            slug=candidate,
            title=title,
            desired_mode="local",
            status="draft",
            owner_id=owner_id,
        )
        db.add(project)
        db.flush()
        db.add(ProjectSettings(project_id=project.id, default_execution_mode="local"))
        db.add(ProjectBudget(project_id=project.id))
        for folder_name in ("characters", "locations", "props", "rejected"):
            db.add(Folder(project_id=project.id, name=folder_name))
        db.commit()
        db.refresh(project)
        return project

    def list_projects(self, db: Session, workspace_id: str) -> list[Project]:
        return list(
            db.execute(
                select(Project)
                .where(Project.workspace_id == workspace_id)
                .order_by(Project.updated_at.desc())
            ).scalars()
        )

    def get_project_by_slug(self, db: Session, workspace_id: str, slug: str) -> Project:
        project = db.execute(
            select(Project).where(Project.workspace_id == workspace_id, Project.slug == slug)
        ).scalar_one_or_none()
        if project is None:
            raise PolicyError(f"Unknown project slug '{slug}'.")
        return project

    def upload_asset(
        self,
        db: Session,
        *,
        workspace_id: str,
        project_id: str | None,
        filename: str,
        declared_content_type: str,
        content_base64: str,
        rights_status: str,
    ) -> Asset:
        self.ensure_workspace(db, workspace_id)
        if "/" in filename or "\\" in filename or filename in {".", ".."}:
            raise PolicyError("Filename must not contain path segments.")
        try:
            content = base64.b64decode(content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise PolicyError("Asset content_base64 is invalid.") from exc
        if not content or len(content) > MAX_ASSET_BYTES:
            raise PolicyError("Asset must be non-empty and smaller than 100 MB.")
        kind, detected_type = _detect_media(content)
        if _normalize_declared_type(declared_content_type) != detected_type:
            message = (
                f"Declared content type '{declared_content_type}' does not match "
                f"detected '{detected_type}'."
            )
            raise PolicyError(message)

        asset = Asset(
            id=str(uuid4()),
            workspace_id=workspace_id,
            project_id=project_id,
            kind=kind,
            name=filename,
            rights_status=rights_status,
        )
        db.add(asset)
        db.flush()
        storage_dir = self.storage_root / asset.id
        storage_dir.mkdir(parents=True, exist_ok=True)
        storage_path = storage_dir / f"v1-{filename}"
        temporary_path = storage_path.with_name(storage_path.name + ".tmp")
        temporary_path.write_bytes(content)
        temporary_path.replace(storage_path)
        version = AssetVersion(
            id=str(uuid4()),
            asset_id=asset.id,
            version=1,
            filename=filename,
            content_type=detected_type,
            byte_size=len(content),
            sha256=_sha256(content),
            storage_key=str(storage_path),
            media_metadata={
                "detected_content_type": detected_type,
                "declared_content_type": declared_content_type,
            },
        )
        db.add(version)
        db.flush()
        asset.current_version_id = version.id
        db.commit()
        db.refresh(asset)
        return asset

    def create_derived_asset(
        self,
        db: Session,
        *,
        parent_asset_id: str,
        filename: str,
        declared_content_type: str,
        content_base64: str,
        transform_manifest: dict[str, Any],
    ) -> Asset:
        parent = db.get(Asset, parent_asset_id)
        if parent is None or parent.deleted_at is not None:
            raise PolicyError("A visible parent Asset is required for a derived Asset.")
        try:
            content = base64.b64decode(content_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise PolicyError("Derived Asset content_base64 is invalid.") from exc
        if not content or len(content) > MAX_ASSET_BYTES:
            raise PolicyError("Derived Asset must be non-empty and smaller than 100 MB.")
        kind, detected_type = _detect_media(content)
        if _normalize_declared_type(declared_content_type) != detected_type:
            message = (
                f"Declared content type '{declared_content_type}' does not match "
                f"detected '{detected_type}'."
            )
            raise PolicyError(message)
        asset = Asset(
            id=str(uuid4()),
            workspace_id=parent.workspace_id,
            project_id=parent.project_id,
            kind=kind,
            name=f"{parent.name} · edit",
            rights_status=parent.rights_status,
        )
        db.add(asset)
        db.flush()
        storage_dir = self.storage_root / asset.id
        storage_dir.mkdir(parents=True, exist_ok=True)
        storage_path = storage_dir / f"v1-{filename}"
        temporary_path = storage_path.with_name(storage_path.name + ".tmp")
        temporary_path.write_bytes(content)
        temporary_path.replace(storage_path)
        parent_version = self._latest_asset_version(db, parent.id)
        version = AssetVersion(
            id=str(uuid4()),
            asset_id=asset.id,
            version=1,
            filename=filename,
            content_type=detected_type,
            byte_size=len(content),
            sha256=_sha256(content),
            storage_key=str(storage_path),
            media_metadata={
                "detected_content_type": detected_type,
                "declared_content_type": declared_content_type,
                "source_asset_id": parent.id,
                "source_asset_version_id": parent_version.id,
                "transform": transform_manifest,
            },
        )
        db.add(version)
        db.flush()
        asset.current_version_id = version.id
        db.commit()
        db.refresh(asset)
        return asset

    def _latest_asset_version(self, db: Session, asset_id: str) -> AssetVersion:
        version = (
            db.execute(
                select(AssetVersion)
                .where(AssetVersion.asset_id == asset_id)
                .order_by(AssetVersion.version.desc())
            )
            .scalars()
            .first()
        )
        if version is None:
            raise PolicyError(f"Asset '{asset_id}' has no versions.")
        return version

    def _asset_response(self, db: Session, asset: Asset, user_id: str) -> dict[str, Any]:
        version = db.get(AssetVersion, asset.current_version_id) or self._latest_asset_version(
            db, asset.id
        )
        favorite = db.execute(
            select(Favorite).where(Favorite.asset_id == asset.id, Favorite.user_id == user_id)
        ).scalar_one_or_none()
        return {
            "id": asset.id,
            "workspace_id": asset.workspace_id,
            "project_id": asset.project_id,
            "kind": asset.kind,
            "name": asset.name,
            "review_status": asset.review_status,
            "rights_status": asset.rights_status,
            "deleted_at": asset.deleted_at.isoformat() if asset.deleted_at else None,
            "favorite": favorite is not None,
            "version": {
                "id": version.id,
                "version": version.version,
                "filename": version.filename,
                "content_type": version.content_type,
                "byte_size": version.byte_size,
                "sha256": version.sha256,
                "media_metadata": version.media_metadata,
            },
        }

    def list_assets(
        self,
        db: Session,
        *,
        workspace_id: str,
        project_id: str | None,
        kind: str | None,
        bucket: str,
        user_id: str,
        query: str | None,
    ) -> list[dict[str, Any]]:
        statement = select(Asset).where(Asset.workspace_id == workspace_id)
        if project_id:
            statement = statement.where(Asset.project_id == project_id)
        if kind:
            statement = statement.where(Asset.kind == kind)
        if bucket == "trash":
            statement = statement.where(Asset.deleted_at.is_not(None))
        else:
            statement = statement.where(Asset.deleted_at.is_(None))
        if query:
            statement = statement.where(Asset.name.ilike(f"%{query}%"))
        assets = list(db.execute(statement.order_by(Asset.created_at.desc()).limit(200)).scalars())
        responses = [self._asset_response(db, asset, user_id) for asset in assets]
        if bucket == "favorites":
            favorites = set(
                db.execute(select(Favorite.asset_id).where(Favorite.user_id == user_id)).scalars()
            )
            responses = [item for item in responses if item["id"] in favorites]
        return responses

    def get_asset(self, db: Session, asset_id: str, user_id: str) -> dict[str, Any]:
        asset = db.get(Asset, asset_id)
        if asset is None:
            raise PolicyError(f"Unknown asset '{asset_id}'.")
        return self._asset_response(db, asset, user_id)

    def set_favorite(self, db: Session, asset_id: str, user_id: str, favorite: bool) -> None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            raise PolicyError(f"Unknown asset '{asset_id}'.")
        existing = db.execute(
            select(Favorite).where(Favorite.asset_id == asset_id, Favorite.user_id == user_id)
        ).scalar_one_or_none()
        if favorite and existing is None:
            db.add(Favorite(id=str(uuid4()), asset_id=asset_id, user_id=user_id))
        if not favorite and existing is not None:
            db.delete(existing)
        db.commit()

    def trash_asset(self, db: Session, asset_id: str) -> None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            raise PolicyError(f"Unknown asset '{asset_id}'.")
        asset.deleted_at = _utcnow()
        db.commit()

    def restore_asset(self, db: Session, asset_id: str) -> None:
        asset = db.get(Asset, asset_id)
        if asset is None:
            raise PolicyError(f"Unknown asset '{asset_id}'.")
        asset.deleted_at = None
        db.commit()

    def update_rights(
        self, db: Session, asset_id: str, payload: dict[str, Any], actor_id: str
    ) -> Asset:
        asset = db.get(Asset, asset_id)
        if asset is None:
            raise PolicyError(f"Unknown asset '{asset_id}'.")
        asset.rights_status = payload["status"]
        db.add(
            RightsRecord(
                id=str(uuid4()),
                workspace_id=asset.workspace_id,
                project_id=asset.project_id,
                asset_id=asset.id,
                status=payload["status"],
                rights_holder=payload.get("rights_holder"),
                permitted_scope=payload.get("permitted_scope"),
                territory=payload.get("territory"),
            )
        )
        db.commit()
        db.refresh(asset)
        return asset

    def _generate_handle(self, db: Session, workspace_id: str, category: str, name: str) -> str:
        prefix = {"character": "char", "location": "loc", "prop": "prop"}.get(category, category)
        base = f"@{prefix}_{_slugify(name).replace('-', '_')}"
        candidate = base
        suffix = 2
        while (
            db.execute(
                select(Element).where(
                    Element.workspace_id == workspace_id,
                    Element.handle == candidate,
                )
            )
            .scalars()
            .first()
        ):
            candidate = f"{base}_v{suffix}"
            suffix += 1
        return candidate

    def create_element(self, db: Session, payload: dict[str, Any]) -> Element:
        asset = db.get(Asset, str(payload["asset_id"]))
        if asset is None or asset.deleted_at is not None:
            raise PolicyError("A visible Asset is required to create an Element.")
        asset_version = self._latest_asset_version(db, asset.id)
        handle = payload.get("handle") or self._generate_handle(
            db, str(payload["workspace_id"]), payload["category"], payload["name"]
        )
        if not str(handle).startswith("@"):
            handle = f"@{handle}"
        existing = (
            db.execute(
                select(Element).where(
                    Element.workspace_id == str(payload["workspace_id"]),
                    Element.handle == str(handle),
                )
            )
            .scalars()
            .first()
        )
        if existing is not None:
            raise PolicyError(f"Element handle '{handle}' already exists in this workspace.")
        element = Element(
            id=str(uuid4()),
            workspace_id=str(payload["workspace_id"]),
            project_id=str(payload["project_id"]),
            category=payload["category"],
            name=payload["name"],
            handle=handle,
            performer=payload.get("performer"),
            creative_status="draft",
            custom_properties=dict(payload.get("custom_properties") or {}),
        )
        db.add(element)
        db.flush()
        descriptor = payload.get("descriptor") or asset.name
        version = ElementVersion(
            id=str(uuid4()),
            element_id=element.id,
            version_label=payload.get("version_label") or "v1",
            descriptor=descriptor,
            state=payload.get("state") or "clean",
            content_hash=_content_hash(
                {"descriptor": descriptor, "state": payload.get("state") or "clean"}
            ),
            created_by="foundation-user",
        )
        db.add(version)
        db.flush()
        db.add(
            ElementMedia(
                id=str(uuid4()),
                element_version_id=version.id,
                asset_version_id=asset_version.id,
                role="identity",
            )
        )
        element.current_version_id = version.id
        db.commit()
        db.refresh(element)
        return element

    def _element_current_version(self, db: Session, element: Element) -> ElementVersion | None:
        if element.current_version_id is None:
            return None
        return db.get(ElementVersion, element.current_version_id)

    def element_response(self, db: Session, element: Element) -> dict[str, Any]:
        version = self._element_current_version(db, element)
        return {
            "id": element.id,
            "workspace_id": element.workspace_id,
            "project_id": element.project_id,
            "category": element.category,
            "name": element.name,
            "handle": element.handle,
            "performer": element.performer,
            "creative_status": element.creative_status,
            "current_version_id": element.current_version_id,
            "current_approval_status": version.approval_status if version else None,
            "current_descriptor": version.descriptor if version else None,
        }

    def list_elements(
        self,
        db: Session,
        *,
        workspace_id: str,
        project_id: str | None,
        category: str | None,
        status: str | None,
    ) -> list[dict[str, Any]]:
        statement = select(Element).where(Element.workspace_id == workspace_id)
        if project_id:
            statement = statement.where(Element.project_id == project_id)
        if category:
            statement = statement.where(Element.category == category)
        elements = list(
            db.execute(statement.order_by(Element.updated_at.desc()).limit(200)).scalars()
        )
        responses = [self.element_response(db, element) for element in elements]
        if status:
            responses = [item for item in responses if item["creative_status"] == status]
        return responses

    def add_element_version(self, db: Session, element_id: str, payload: dict[str, Any]) -> Element:
        element = db.get(Element, element_id)
        if element is None:
            raise PolicyError(f"Unknown Element '{element_id}'.")
        asset = db.get(Asset, str(payload["asset_id"]))
        if asset is None or asset.deleted_at is not None:
            raise PolicyError("A visible Asset is required for an Element version.")
        asset_version = self._latest_asset_version(db, asset.id)
        existing_version = db.execute(
            select(ElementVersion).where(
                ElementVersion.element_id == element.id,
                ElementVersion.version_label == payload["version_label"],
            )
        ).scalar_one_or_none()
        if existing_version is not None:
            raise PolicyError(f"Element version '{payload['version_label']}' already exists.")
        descriptor = payload.get("descriptor") or element.name
        version = ElementVersion(
            id=str(uuid4()),
            element_id=element.id,
            version_label=payload["version_label"],
            descriptor=descriptor,
            state=payload.get("state") or "clean",
            approval_status=payload.get("approval_status") or "draft",
            parent_version_id=element.current_version_id,
            content_hash=_content_hash(
                {"descriptor": descriptor, "state": payload.get("state") or "clean"}
            ),
            created_by="foundation-user",
        )
        db.add(version)
        db.flush()
        db.add(
            ElementMedia(
                id=str(uuid4()),
                element_version_id=version.id,
                asset_version_id=asset_version.id,
                role="identity",
            )
        )
        element.current_version_id = version.id
        element.updated_at = _utcnow()
        db.commit()
        db.refresh(element)
        return element

    def patch_element(self, db: Session, element_id: str, payload: dict[str, Any]) -> Element:
        element = db.get(Element, element_id)
        if element is None:
            raise PolicyError(f"Unknown Element '{element_id}'.")
        current = self._element_current_version(db, element)
        if (
            current is not None
            and current.approval_status == "approved"
            and "descriptor" in payload
        ):
            raise PolicyError("Approved Element versions are immutable; create a new version.")
        element.name = payload.get("name", element.name)
        element.performer = payload.get("performer", element.performer)
        element.creative_status = payload.get("creative_status", element.creative_status)
        element.custom_properties = dict(
            payload.get("custom_properties") or element.custom_properties
        )
        element.updated_at = _utcnow()
        db.commit()
        db.refresh(element)
        return element

    def patch_element_version(
        self, db: Session, version_id: str, payload: dict[str, Any]
    ) -> ElementVersion:
        version = db.get(ElementVersion, version_id)
        if version is None:
            raise PolicyError(f"Unknown Element version '{version_id}'.")
        if version.approval_status == "approved":
            raise PolicyError("Approved Element versions are immutable; create a new version.")
        version.descriptor = payload.get("descriptor", version.descriptor)
        version.state = payload.get("state", version.state)
        version.content_hash = _content_hash(
            {"descriptor": version.descriptor, "state": version.state}
        )
        db.commit()
        db.refresh(version)
        return version

    def approve_element_version(self, db: Session, version_id: str) -> ElementVersion:
        version = db.get(ElementVersion, version_id)
        if version is None:
            raise PolicyError(f"Unknown Element version '{version_id}'.")
        version.approval_status = "approved"
        db.commit()
        db.refresh(version)
        return version

    def validate_references(self, db: Session, asset_version_ids: list[str]) -> dict[str, Any]:
        resolved = []
        for version_id in asset_version_ids:
            version = db.get(AssetVersion, version_id)
            if version is None:
                raise PolicyError(f"Unknown Asset version '{version_id}'.")
            asset = db.get(Asset, version.asset_id)
            if asset is None or asset.deleted_at is not None:
                raise PolicyError(f"Asset version '{version_id}' is deleted or unavailable.")
            if asset.rights_status == "blocked":
                raise PolicyError(f"Asset '{asset.name}' is blocked by rights policy.")
            resolved.append(
                {
                    "asset_version_id": version.id,
                    "asset_id": asset.id,
                    "name": asset.name,
                    "rights_status": asset.rights_status,
                    "sha256": version.sha256,
                }
            )
        return {"status": "approved", "references": resolved}

    def export_project(
        self, db: Session, *, workspace_id: str, project_id: str, actor_id: str
    ) -> dict[str, Any]:
        project = db.get(Project, project_id)
        if project is None or project.workspace_id != workspace_id:
            raise PolicyError("Unknown project for export.")
        elements = list(
            db.execute(select(Element).where(Element.project_id == project.id)).scalars()
        )
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "id",
                "category",
                "name",
                "handle",
                "version_label",
                "descriptor",
                "state",
                "status",
                "performer_id",
                "rights_id",
                "folder",
                "custom_properties_json",
                "media_manifest",
            ],
        )
        writer.writeheader()
        element_records = []
        for element in elements:
            version = self._element_current_version(db, element)
            record = self.element_response(db, element)
            record["version_label"] = version.version_label if version else ""
            record["media_manifest"] = json.dumps(
                {"asset_version_id": version.id if version else None}
            )
            writer.writerow(
                {
                    "id": element.id,
                    "category": element.category,
                    "name": element.name,
                    "handle": element.handle,
                    "version_label": version.version_label if version else "",
                    "descriptor": version.descriptor if version else "",
                    "state": version.state if version else "",
                    "status": element.creative_status,
                    "performer_id": element.performer or "",
                    "rights_id": "",
                    "folder": "",
                    "custom_properties_json": json.dumps(element.custom_properties),
                    "media_manifest": record["media_manifest"],
                }
            )
            element_records.append(record)
        package = {
            "schema_version": "techlit-project-package/v1",
            "project": {"source_id": project.id, "slug": project.slug, "title": project.title},
            "elements_csv": output.getvalue(),
            "tree": {
                "00_CONSTITUTION/project_brief.md": f"# {project.title}\n",
                "06_ASSETS/registry.xlsx": "Exported structured data is included in elements_csv.",
                "07_BREAKDOWN/continuity_tracker.xlsx": "Continuity tracker placeholder.",
            },
            "elements": element_records,
        }
        db.add(
            ExportJob(
                id=str(uuid4()),
                workspace_id=workspace_id,
                project_id=project.id,
                kind="project_package",
                state="succeeded",
                summary={"element_count": len(element_records)},
            )
        )
        db.commit()
        return package

    def import_project_package(
        self, db: Session, *, workspace_id: str, package: dict[str, Any], title: str, owner_id: str
    ) -> Project:
        if package.get("schema_version") != "techlit-project-package/v1":
            raise PolicyError("Unsupported project package schema.")
        source_project = package.get("project") if isinstance(package.get("project"), dict) else {}
        project = self.create_project(
            db,
            workspace_id=workspace_id,
            title=title,
            slug=str(source_project.get("slug") or title),
            owner_id=owner_id,
        )
        elements = package.get("elements") if isinstance(package.get("elements"), list) else []
        for record in elements:
            if not isinstance(record, dict):
                continue
            element = Element(
                id=str(uuid4()),
                workspace_id=workspace_id,
                project_id=project.id,
                category=str(record.get("category") or "prop"),
                name=str(record.get("name") or "Imported Element"),
                handle=str(record.get("handle") or f"@imported_{uuid4().hex[:8]}"),
                performer=record.get("performer"),
                creative_status="draft",
                custom_properties={"source_element_id": record.get("id")},
            )
            db.add(element)
            db.flush()
            descriptor = str(record.get("current_descriptor") or "")
            version = ElementVersion(
                id=str(uuid4()),
                element_id=element.id,
                version_label=str(record.get("version_label") or "v1"),
                descriptor=descriptor,
                state="clean",
                content_hash=_content_hash({"descriptor": descriptor}),
                created_by=owner_id,
            )
            db.add(version)
            db.flush()
            element.current_version_id = version.id
        db.commit()
        return project
