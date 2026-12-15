import hashlib
import json
import secrets
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from techlit_api.image_service import ImageStudioService
from techlit_api.models import (
    Asset,
    AssetShare,
    CanvasExecution,
    CanvasGraph,
    Element,
    Project,
    PromptVersion,
    ShotCard,
    StoryDocument,
)
from techlit_api.studio_service import StudioService
from techlit_api.video_service import VideoStudioService
from techlit_common.policy import PolicyError, validate_media_model

CANVAS_NODE_TYPES = {
    "project_brief",
    "story_bible",
    "world_look",
    "element",
    "asset",
    "shot_card",
    "image_prompt",
    "video_prompt",
    "prompt_audit",
    "h3_image",
    "gpt_image",
    "h3_ref2va",
    "h3_fl2va",
    "ffmpeg",
    "review",
    "output",
}
EXECUTABLE_NODE_TYPES = {"h3_image", "gpt_image", "h3_ref2va", "h3_fl2va", "output"}
MEDIA_NODE_TYPES = {
    "h3_image": "image",
    "gpt_image": "image",
    "h3_ref2va": "video",
    "h3_fl2va": "video",
}


def _hash(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class CanvasService:
    def __init__(
        self,
        *,
        studio_service: StudioService,
        image_service: ImageStudioService,
        video_service: VideoStudioService,
    ) -> None:
        self.studio_service = studio_service
        self.image_service = image_service
        self.video_service = video_service

    def _validate_graph(self, db: Session, project_id: str, graph: dict[str, Any]) -> list[str]:
        nodes = graph.get("nodes")
        edges = graph.get("edges", [])
        if not isinstance(nodes, list) or not all(isinstance(node, dict) for node in nodes):
            raise PolicyError("Canvas graph requires a nodes array.")
        if not isinstance(edges, list) or not all(isinstance(edge, dict) for edge in edges):
            raise PolicyError("Canvas graph requires an edges array.")
        node_ids: list[str] = []
        for node in nodes:
            node_id = str(node.get("id") or "")
            node_type = str(node.get("type") or "")
            if not node_id:
                raise PolicyError("Every Canvas node requires an id.")
            if node_id in node_ids:
                raise PolicyError(f"Duplicate Canvas node id '{node_id}'.")
            node_ids.append(node_id)
            if node_type not in CANVAS_NODE_TYPES:
                raise PolicyError(f"Unsupported Canvas node type '{node_type}'.")
            if node_type in MEDIA_NODE_TYPES:
                model_id = str(node.get("model_id") or node_type)
                capability = validate_media_model(model_id)
                expected = MEDIA_NODE_TYPES[node_type]
                if capability.modality != ("image" if expected == "image" else "video_audio"):
                    raise PolicyError(
                        f"Canvas node '{node_id}' has unsupported model '{model_id}'."
                    )
            if node_type == "asset":
                asset_id = str(node.get("asset_id") or "")
                asset = db.get(Asset, asset_id)
                if asset is None or asset.deleted_at is not None:
                    raise PolicyError(
                        f"Canvas asset node '{node_id}' references unavailable media."
                    )
                if asset.project_id not in {None, project_id}:
                    raise PolicyError(f"Canvas asset node '{node_id}' belongs to another project.")
                if asset.rights_status == "blocked":
                    raise PolicyError(f"Canvas asset node '{node_id}' is rights-blocked.")
                if asset.review_status == "stale":
                    raise PolicyError(f"Canvas asset node '{node_id}' is stale.")
            if node_type == "element":
                element_id = str(node.get("element_id") or "")
                element = db.get(Element, element_id)
                if element is None or element.project_id != project_id:
                    raise PolicyError(f"Canvas element node '{node_id}' is unavailable.")
        node_set = set(node_ids)
        outgoing: dict[str, list[str]] = {node_id: [] for node_id in node_ids}
        incoming_count = {node_id: 0 for node_id in node_ids}
        for edge in edges:
            source = str(edge.get("from") or "")
            target = str(edge.get("to") or "")
            if source not in node_set or target not in node_set:
                raise PolicyError("Canvas edges must reference existing nodes.")
            if source == target:
                raise PolicyError("Canvas edges cannot be self-references.")
            if target in outgoing[source]:
                raise PolicyError(f"Duplicate Canvas edge {source} -> {target}.")
            outgoing[source].append(target)
            incoming_count[target] += 1
        queue = [node_id for node_id in node_ids if incoming_count[node_id] == 0]
        ordered: list[str] = []
        while queue:
            current = queue.pop(0)
            ordered.append(current)
            for target in outgoing[current]:
                incoming_count[target] -= 1
                if incoming_count[target] == 0:
                    queue.append(target)
        if len(ordered) != len(node_ids):
            raise PolicyError("Canvas graph contains a cycle.")
        return ordered

    def save_graph(self, db: Session, payload: dict[str, Any]) -> CanvasGraph:
        project = db.get(Project, str(payload["project_id"]))
        if project is None:
            raise PolicyError("Unknown Canvas project.")
        graph = dict(payload.get("graph") or {})
        self._validate_graph(db, project.id, graph)
        record = CanvasGraph(
            id=str(uuid4()),
            project_id=project.id,
            name=str(payload["name"]),
            graph=graph,
            status="validated",
            content_hash=_hash(graph),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get_graph(self, db: Session, graph_id: str) -> CanvasGraph:
        record = db.get(CanvasGraph, graph_id)
        if record is None:
            raise PolicyError(f"Unknown Canvas graph '{graph_id}'.")
        return record

    def _node_map(self, graph: dict[str, Any]) -> dict[str, dict[str, Any]]:
        return {
            str(node["id"]): node
            for node in graph.get("nodes", [])
            if isinstance(node, dict) and node.get("id")
        }

    def execute_graph(
        self,
        db: Session,
        *,
        project_id: str,
        graph_id: str,
        target_node_id: str | None = None,
        actor_id: str,
    ) -> dict[str, Any]:
        record = self.get_graph(db, graph_id)
        if record.project_id != project_id:
            raise PolicyError("Canvas graph belongs to another project.")
        ordered = self._validate_graph(db, project_id, record.graph)
        node_map = self._node_map(record.graph)
        if target_node_id is not None:
            if target_node_id not in node_map:
                raise PolicyError(f"Unknown Canvas target node '{target_node_id}'.")
            ancestors = self._ancestors(record.graph, target_node_id)
            ordered = [node_id for node_id in ordered if node_id in ancestors | {target_node_id}]
        outputs: dict[str, dict[str, Any]] = {}
        cache_hits: list[str] = []
        executed: list[str] = []
        for node_id in ordered:
            node = node_map[node_id]
            upstream = self._upstream_outputs(record.graph, node_id, outputs)
            inputs_hash = _hash({"node": node, "upstream": upstream})
            cached = db.execute(
                select(CanvasExecution).where(
                    CanvasExecution.graph_id == record.id,
                    CanvasExecution.node_id == node_id,
                    CanvasExecution.inputs_hash == inputs_hash,
                )
            ).scalar_one_or_none()
            if cached is not None and cached.output_asset_id is not None:
                outputs[node_id] = {**cached.output_payload, "cache_hit": True}
                cache_hits.append(node_id)
                continue
            result = self._execute_node(
                db,
                project_id=project_id,
                node=node,
                upstream=upstream,
                actor_id=actor_id,
            )
            execution = CanvasExecution(
                id=str(uuid4()),
                graph_id=record.id,
                node_id=node_id,
                inputs_hash=inputs_hash,
                output_asset_id=result.get("asset_id"),
                output_payload=result,
                cache_hit=False,
            )
            db.add(execution)
            outputs[node_id] = {**result, "cache_hit": False}
            executed.append(node_id)
        db.commit()
        return {
            "graph_id": record.id,
            "target_node_id": target_node_id,
            "executed_nodes": executed,
            "cache_hits": cache_hits,
            "outputs": outputs,
        }

    def _ancestors(self, graph: dict[str, Any], target: str) -> set[str]:
        reverse: dict[str, list[str]] = {}
        for edge in graph.get("edges", []):
            if isinstance(edge, dict):
                reverse.setdefault(str(edge.get("to")), []).append(str(edge.get("from")))
        found: set[str] = set()
        queue = list(reverse.get(target, []))
        while queue:
            current = queue.pop(0)
            if current in found:
                continue
            found.add(current)
            queue.extend(reverse.get(current, []))
        return found

    def _upstream_outputs(
        self,
        graph: dict[str, Any],
        node_id: str,
        outputs: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        upstream: dict[str, Any] = {}
        for edge in graph.get("edges", []):
            if isinstance(edge, dict) and str(edge.get("to")) == node_id:
                source = str(edge.get("from"))
                if source in outputs:
                    output = outputs[source]
                    upstream[source] = {
                        key: value for key, value in output.items() if key != "cache_hit"
                    }
        return upstream

    def _execute_node(
        self,
        db: Session,
        *,
        project_id: str,
        node: dict[str, Any],
        upstream: dict[str, Any],
        actor_id: str,
    ) -> dict[str, Any]:
        node_type = str(node.get("type"))
        if node_type == "asset":
            asset = db.get(Asset, str(node.get("asset_id")))
            version = self.studio_service._latest_asset_version(db, asset.id)
            return {"asset_id": asset.id, "asset_version_id": version.id, "kind": asset.kind}
        if node_type in {"h3_image", "gpt_image"}:
            model_id = str(node.get("model_id") or node_type)
            upstream_versions = [
                item["asset_version_id"]
                for item in upstream.values()
                if item.get("asset_version_id")
            ]
            generated = self.image_service.generate_image(
                db,
                {
                    "workspace_id": self._project_workspace(db, project_id),
                    "project_id": project_id,
                    "model_id": model_id,
                    "prompt": str(node.get("prompt") or "Canvas image generation."),
                    "parameters": dict(node.get("parameters") or {}),
                    "references": upstream_versions,
                    "idempotency_key": f"canvas-{uuid4()}",
                },
            )
            return {"asset_id": generated["asset"]["id"], "kind": "image"}
        if node_type in {"h3_ref2va", "h3_fl2va"}:
            model_id = str(node.get("model_id") or node_type)
            references = [
                {"role": "identity", "asset_version_id": item["asset_version_id"]}
                for item in upstream.values()
                if item.get("asset_version_id")
            ]
            generated = self.video_service.generate_video(
                db,
                {
                    "workspace_id": self._project_workspace(db, project_id),
                    "project_id": project_id,
                    "model_id": model_id,
                    "prompt": str(node.get("prompt") or "Canvas video generation."),
                    "parameters": {
                        "width": 1344,
                        "height": 768,
                        "fps": 24,
                        "frame_count": 124,
                        **dict(node.get("parameters") or {}),
                    },
                    "references": references,
                    "keyframes": dict(node.get("keyframes") or {}),
                    "native_audio": True,
                },
            )
            return {"asset_id": generated["asset"]["id"], "kind": "video"}
        if node_type == "output":
            if len(upstream) != 1:
                raise PolicyError("Canvas output nodes require exactly one input.")
            source = next(iter(upstream.values()))
            return {"asset_id": source.get("asset_id"), "kind": source.get("kind"), "output": True}
        return {"asset_id": None, "kind": node_type, "pass_through": True}

    def _project_workspace(self, db: Session, project_id: str) -> str:
        project = db.get(Project, project_id)
        if project is None:
            raise PolicyError("Unknown Canvas project.")
        return project.workspace_id

    def sequence_status(self, db: Session, project_id: str) -> dict[str, Any]:
        documents = list(
            db.execute(
                select(StoryDocument).where(StoryDocument.project_id == project_id)
            ).scalars()
        )
        latest_docs: dict[str, StoryDocument] = {}
        for document in documents:
            if (
                document.doc_type not in latest_docs
                or document.revision > latest_docs[document.doc_type].revision
            ):
                latest_docs[document.doc_type] = document
        shots = list(
            db.execute(select(ShotCard).where(ShotCard.project_id == project_id)).scalars()
        )
        prompts = list(
            db.execute(
                select(PromptVersion).where(PromptVersion.project_id == project_id)
            ).scalars()
        )
        elements = list(
            db.execute(select(Element).where(Element.project_id == project_id)).scalars()
        )
        assets = list(
            db.execute(
                select(Asset).where(Asset.project_id == project_id, Asset.deleted_at.is_(None))
            ).scalars()
        )
        required_docs = [
            "constitution",
            "story_bible",
            "world_look_bible",
            "cast_bible",
            "asset_registry",
            "locations_props_bible",
        ]
        blockers = []
        for doc_type in required_docs:
            if doc_type not in latest_docs:
                blockers.append(f"Missing {doc_type}")
        stale_shots = [shot.shot_id for shot in shots if shot.stale]
        failed_prompts = [prompt.id for prompt in prompts if prompt.audit.get("status") == "fail"]
        if stale_shots:
            blockers.append(f"Stale shots: {', '.join(stale_shots)}")
        if failed_prompts:
            blockers.append(f"Failed prompt audits: {len(failed_prompts)}")
        if not elements:
            blockers.append("No approved project Elements")
        if not shots:
            blockers.append("No shot cards")
        if not assets:
            blockers.append("No project assets")
        return {
            "project_id": project_id,
            "document_count": len(latest_docs),
            "element_count": len(elements),
            "shot_count": len(shots),
            "asset_count": len(assets),
            "prompt_count": len(prompts),
            "stale_shots": stale_shots,
            "failed_prompts": failed_prompts,
            "blockers": blockers,
            "ready_for_pilot": not blockers,
        }

    def pilot_gate(self, db: Session, project_id: str) -> dict[str, Any]:
        status = self.sequence_status(db, project_id)
        project = db.get(Project, project_id)
        if project is None:
            raise PolicyError("Unknown project.")
        if status["blockers"]:
            return {"passed": False, "blockers": status["blockers"], "status": status}
        project.status = "pilot_ready"
        db.commit()
        return {"passed": True, "blockers": [], "status": status, "project_status": project.status}

    def create_asset_share(
        self,
        db: Session,
        *,
        asset_id: str,
        scope: str,
        expires_at: str | None,
        actor_id: str,
    ) -> AssetShare:
        asset = db.get(Asset, asset_id)
        if asset is None or asset.deleted_at is not None:
            raise PolicyError("A visible Asset is required for sharing.")
        if asset.rights_status == "blocked":
            raise PolicyError("Rights-blocked media cannot be shared or published.")
        if scope == "publish" and asset.review_status != "approved":
            raise PolicyError("Publishing requires an approved review decision.")
        share = AssetShare(
            id=str(uuid4()),
            asset_id=asset.id,
            token=secrets.token_urlsafe(18),
            scope=scope,
            expires_at=expires_at,
            created_by=actor_id,
        )
        db.add(share)
        db.commit()
        db.refresh(share)
        return share

    def revoke_asset_share(self, db: Session, share_id: str) -> AssetShare:
        share = db.get(AssetShare, share_id)
        if share is None:
            raise PolicyError(f"Unknown Asset share '{share_id}'.")
        share.revoked_at = datetime.now(UTC)
        db.commit()
        db.refresh(share)
        return share
