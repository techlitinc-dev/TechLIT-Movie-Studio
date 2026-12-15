import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from techlit_api.models import (
    Asset,
    ContinuityRecord,
    Delivery,
    Element,
    Project,
    PromptVersion,
    ReviewComment,
    ShotCard,
    StoryDocument,
    TimelineRevision,
)
from techlit_common.policy import PolicyError


def _hash(payload: Any) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _extract_asset_ids(value: Any) -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "asset_id" and isinstance(item, str):
                found.append(item)
            else:
                found.extend(_extract_asset_ids(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(_extract_asset_ids(item))
    return found


class EditorialService:
    def __init__(self, storage_root: Path) -> None:
        self.storage_root = storage_root
        self.storage_root.mkdir(parents=True, exist_ok=True)

    def review_queue(self, db: Session, project_id: str) -> dict[str, Any]:
        assets = list(
            db.execute(
                select(Asset).where(Asset.project_id == project_id, Asset.deleted_at.is_(None))
            ).scalars()
        )
        comments = list(
            db.execute(
                select(ReviewComment).where(ReviewComment.project_id == project_id)
            ).scalars()
        )
        unresolved = [comment for comment in comments if comment.resolved_at is None]
        queues = {
            "technical_qc": [],
            "creative_review": [],
            "rights_blockers": [],
            "stale_outputs": [],
        }
        for asset in assets:
            item = {
                "id": asset.id,
                "name": asset.name,
                "kind": asset.kind,
                "review_status": asset.review_status,
                "rights_status": asset.rights_status,
            }
            if asset.rights_status == "blocked":
                queues["rights_blockers"].append(item)
            elif asset.review_status in {"draft", "changes_requested"}:
                queues["creative_review"].append(item)
            elif asset.review_status == "stale":
                queues["stale_outputs"].append(item)
            else:
                queues["technical_qc"].append(item)
        return {
            "project_id": project_id,
            "queues": queues,
            "unresolved_comment_count": len(unresolved),
        }

    def add_comment(
        self,
        db: Session,
        *,
        project_id: str,
        asset_id: str,
        body: str,
        timecode: str,
        actor_id: str,
    ) -> ReviewComment:
        asset = db.get(Asset, asset_id)
        if asset is None or asset.deleted_at is not None:
            raise PolicyError("A visible Asset is required for review comments.")
        comment = ReviewComment(
            id=str(uuid4()),
            project_id=project_id,
            asset_id=asset.id,
            timecode=timecode,
            body=body,
            author=actor_id,
        )
        db.add(comment)
        db.commit()
        db.refresh(comment)
        return comment

    def list_comments(self, db: Session, asset_id: str) -> list[dict[str, Any]]:
        comments = list(
            db.execute(
                select(ReviewComment)
                .where(ReviewComment.asset_id == asset_id)
                .order_by(ReviewComment.created_at)
            ).scalars()
        )
        return [
            {
                "id": comment.id,
                "asset_id": comment.asset_id,
                "timecode": comment.timecode,
                "body": comment.body,
                "author": comment.author,
                "resolved_at": comment.resolved_at.isoformat() if comment.resolved_at else None,
            }
            for comment in comments
        ]

    def decide(
        self,
        db: Session,
        *,
        asset_id: str,
        status: str,
        scene_id: str | None,
        subject: str | None,
        continuity: dict[str, Any],
        actor_id: str,
    ) -> dict[str, Any]:
        asset = db.get(Asset, asset_id)
        if asset is None or asset.deleted_at is not None:
            raise PolicyError("A visible Asset is required for review decisions.")
        asset.review_status = status
        continuity_record = None
        if status == "approved" and scene_id and subject:
            continuity_record = ContinuityRecord(
                id=str(uuid4()),
                project_id=asset.project_id or "",
                scene_id=scene_id,
                subject=subject,
                source_asset_id=asset.id,
                payload=continuity,
                created_at=datetime.now(UTC),
            )
            db.add(continuity_record)
        db.commit()
        db.refresh(asset)
        return {
            "asset_id": asset.id,
            "review_status": asset.review_status,
            "continuity_record_id": continuity_record.id if continuity_record else None,
        }

    def create_timeline(
        self, db: Session, *, project_id: str, name: str, tracks: dict[str, Any]
    ) -> TimelineRevision:
        project = db.get(Project, project_id)
        if project is None:
            raise PolicyError("Unknown project for timeline.")
        timeline = TimelineRevision(
            id=str(uuid4()),
            project_id=project_id,
            name=name,
            tracks=tracks,
            content_hash=_hash({"name": name, "tracks": tracks}),
        )
        db.add(timeline)
        db.commit()
        db.refresh(timeline)
        return timeline

    def update_timeline(
        self, db: Session, timeline_id: str, payload: dict[str, Any]
    ) -> TimelineRevision:
        timeline = db.get(TimelineRevision, timeline_id)
        if timeline is None:
            raise PolicyError(f"Unknown timeline '{timeline_id}'.")
        if timeline.locked:
            raise PolicyError("Locked timelines are immutable; create a new revision.")
        if payload.get("name"):
            timeline.name = payload["name"]
        if isinstance(payload.get("tracks"), dict):
            timeline.tracks = payload["tracks"]
        if payload.get("status"):
            timeline.status = payload["status"]
        timeline.content_hash = _hash({"name": timeline.name, "tracks": timeline.tracks})
        db.commit()
        db.refresh(timeline)
        return timeline

    def list_timelines(self, db: Session, project_id: str) -> list[dict[str, Any]]:
        timelines = list(
            db.execute(
                select(TimelineRevision)
                .where(TimelineRevision.project_id == project_id)
                .order_by(TimelineRevision.updated_at.desc())
            ).scalars()
        )
        return [self._timeline_response(timeline) for timeline in timelines]

    def _timeline_response(self, timeline: TimelineRevision) -> dict[str, Any]:
        return {
            "id": timeline.id,
            "project_id": timeline.project_id,
            "name": timeline.name,
            "tracks": timeline.tracks,
            "status": timeline.status,
            "locked": timeline.locked,
            "content_hash": timeline.content_hash,
        }

    def lock_timeline(self, db: Session, timeline_id: str) -> TimelineRevision:
        timeline = db.get(TimelineRevision, timeline_id)
        if timeline is None:
            raise PolicyError(f"Unknown timeline '{timeline_id}'.")
        if timeline.locked:
            return timeline
        blockers = []
        asset_ids = _extract_asset_ids(timeline.tracks)
        for asset_id in sorted(set(asset_ids)):
            asset = db.get(Asset, asset_id)
            if asset is None or asset.deleted_at is not None:
                blockers.append(f"Missing Asset {asset_id}")
            elif asset.rights_status == "blocked":
                blockers.append(f"Rights-blocked Asset {asset.name}")
            elif asset.review_status != "approved":
                blockers.append(f"Unapproved Asset {asset.name}")
        stale_shots = list(
            db.execute(
                select(ShotCard).where(
                    ShotCard.project_id == timeline.project_id, ShotCard.stale.is_(True)
                )
            ).scalars()
        )
        stale_prompts = list(
            db.execute(
                select(PromptVersion).where(
                    PromptVersion.project_id == timeline.project_id,
                    PromptVersion.stale.is_(True),
                )
            ).scalars()
        )
        if stale_shots:
            blockers.append(f"Stale shots: {', '.join(shot.shot_id for shot in stale_shots)}")
        if stale_prompts:
            blockers.append(f"Stale prompts: {len(stale_prompts)}")
        if blockers:
            raise PolicyError("Picture lock blocked: " + "; ".join(blockers))
        timeline.locked = True
        timeline.status = "locked"
        timeline.content_hash = _hash(
            {"name": timeline.name, "tracks": timeline.tracks, "locked": True}
        )
        db.commit()
        db.refresh(timeline)
        return timeline

    def export_delivery(self, db: Session, timeline_id: str, actor_id: str) -> dict[str, Any]:
        timeline = db.get(TimelineRevision, timeline_id)
        if timeline is None:
            raise PolicyError(f"Unknown timeline '{timeline_id}'.")
        if not timeline.locked:
            raise PolicyError("Delivery requires a locked timeline.")
        project = db.get(Project, timeline.project_id)
        assets = list(
            db.execute(
                select(Asset).where(
                    Asset.project_id == timeline.project_id, Asset.deleted_at.is_(None)
                )
            ).scalars()
        )
        asset_ids = _extract_asset_ids(timeline.tracks)
        timeline_assets = [asset for asset in assets if asset.id in set(asset_ids)]
        documents = list(
            db.execute(
                select(StoryDocument).where(StoryDocument.project_id == timeline.project_id)
            ).scalars()
        )
        latest_docs = {}
        for document in documents:
            if (
                document.doc_type not in latest_docs
                or document.revision > latest_docs[document.doc_type].revision
            ):
                latest_docs[document.doc_type] = document
        elements = list(
            db.execute(select(Element).where(Element.project_id == timeline.project_id)).scalars()
        )
        shots = list(
            db.execute(select(ShotCard).where(ShotCard.project_id == timeline.project_id)).scalars()
        )
        prompts = list(
            db.execute(
                select(PromptVersion).where(PromptVersion.project_id == timeline.project_id)
            ).scalars()
        )
        continuity = list(
            db.execute(
                select(ContinuityRecord).where(ContinuityRecord.project_id == timeline.project_id)
            ).scalars()
        )
        delivery_id = str(uuid4())
        manifest = {
            "schema_version": "techlit-delivery/v1",
            "delivery_id": delivery_id,
            "project": {"id": project.id, "slug": project.slug, "title": project.title},
            "timeline": self._timeline_response(timeline),
            "assets": [
                {
                    "id": asset.id,
                    "name": asset.name,
                    "kind": asset.kind,
                    "rights_status": asset.rights_status,
                    "review_status": asset.review_status,
                    "current_version_id": asset.current_version_id,
                }
                for asset in timeline_assets
            ],
            "documents": [
                {
                    "doc_type": document.doc_type,
                    "revision": document.revision,
                    "content_hash": document.content_hash,
                }
                for document in latest_docs.values()
            ],
            "elements": [
                {"id": element.id, "handle": element.handle, "category": element.category}
                for element in elements
            ],
            "shots": [
                {"id": shot.id, "shot_id": shot.shot_id, "status": shot.status, "stale": shot.stale}
                for shot in shots
            ],
            "prompts": [
                {
                    "id": prompt.id,
                    "lane": prompt.lane,
                    "revision": prompt.revision,
                    "prompt_hash": prompt.prompt_hash,
                    "stale": prompt.stale,
                }
                for prompt in prompts
            ],
            "continuity": [
                {"scene_id": item.scene_id, "subject": item.subject, "payload": item.payload}
                for item in continuity
            ],
            "qc": {"picture_lock": True, "rights_review": True, "checksum_report": "pending"},
            "created_by": actor_id,
        }
        storage_key = str(self.storage_root / f"{delivery_id}.json")
        Path(storage_key).write_text(
            json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
        )
        delivery = Delivery(
            id=delivery_id,
            project_id=timeline.project_id,
            timeline_revision_id=timeline.id,
            status="succeeded",
            manifest=manifest,
            storage_key=storage_key,
        )
        db.add(delivery)
        db.commit()
        db.refresh(delivery)
        return {"delivery": self._delivery_response(delivery), "manifest": manifest}

    def _delivery_response(self, delivery: Delivery) -> dict[str, Any]:
        return {
            "id": delivery.id,
            "project_id": delivery.project_id,
            "timeline_revision_id": delivery.timeline_revision_id,
            "status": delivery.status,
            "storage_key": delivery.storage_key,
            "created_at": delivery.created_at.isoformat(),
        }

    def get_delivery(self, db: Session, delivery_id: str) -> Delivery:
        delivery = db.get(Delivery, delivery_id)
        if delivery is None:
            raise PolicyError(f"Unknown delivery '{delivery_id}'.")
        return delivery
