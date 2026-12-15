import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from techlit_api.models import ChangeSet, Element, PromptVersion, ShotCard, StoryDocument
from techlit_api.text_provider import StaticTextProvider, TextProvider
from techlit_common.policy import PolicyError

DOCUMENT_ORDER = [
    ("constitution", "Project Constitution", "Always"),
    ("story_bible", "Story Bible", "Always, in short form"),
    ("world_look_bible", "World and Look Bible", "Image and video tasks"),
    ("cast_bible", "Cast Bible", "Active characters only"),
    ("asset_registry", "Asset Registry", "Always as an index"),
    ("locations_props_bible", "Locations and Props Bible", "Active scene records"),
    ("script", "Locked Script", "Breakdown and current scene only"),
    ("shot_cards", "Breakdown and Shot Cards", "Prompt writing and generation"),
    ("prompt_records", "Prompt Records", "Generation and audit"),
    ("qa_logs", "QA and Continuity Logs", "Review and subsequent shots"),
]

REQUIRED_DOCUMENT_TYPES = {item[0] for item in DOCUMENT_ORDER[:6]}
_DOC_HEADER_RE = re.compile(r"^## ([A-Z][A-Z0-9 /-]{1,80})\s*$", re.MULTILINE)


def _json_hash(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _text_hash(content: str) -> str:
    return hashlib.sha256(content.strip().encode()).hexdigest()


def _latest_documents(db: Session, project_id: str) -> dict[str, StoryDocument]:
    rows = list(
        db.execute(select(StoryDocument).where(StoryDocument.project_id == project_id)).scalars()
    )
    latest: dict[str, StoryDocument] = {}
    for row in rows:
        existing = latest.get(row.doc_type)
        if existing is None or row.revision > existing.revision:
            latest[row.doc_type] = row
    return latest


def _document_response(document: StoryDocument) -> dict[str, Any]:
    return {
        "id": document.id,
        "project_id": document.project_id,
        "doc_type": document.doc_type,
        "title": document.title,
        "revision": document.revision,
        "content": document.content,
        "status": document.status,
        "content_hash": document.content_hash,
    }


def _shot_response(shot: ShotCard) -> dict[str, Any]:
    return {
        "id": shot.id,
        "project_id": shot.project_id,
        "scene_id": shot.scene_id,
        "shot_id": shot.shot_id,
        "status": shot.status,
        "stale": shot.stale,
        "material": shot.material,
        "direction": shot.direction,
        "camera": shot.camera,
        "edit": shot.edit,
        "execution": shot.execution,
        "content_hash": shot.content_hash,
    }


def _prompt_response(prompt: PromptVersion) -> dict[str, Any]:
    return {
        "id": prompt.id,
        "project_id": prompt.project_id,
        "shot_card_id": prompt.shot_card_id,
        "lane": prompt.lane,
        "revision": prompt.revision,
        "content": prompt.content,
        "prompt_hash": prompt.prompt_hash,
        "source_hash": prompt.source_hash,
        "audit": prompt.audit,
        "approval_status": prompt.approval_status,
        "stale": prompt.stale,
    }


@dataclass(slots=True)
class PromptCompileResult:
    content: str
    prompt_hash: str


class StoryService:
    def __init__(self, text_provider: TextProvider | None = None) -> None:
        self.text_provider = text_provider or StaticTextProvider()

    def upsert_document(
        self,
        db: Session,
        *,
        project_id: str,
        doc_type: str,
        title: str,
        content: dict[str, Any],
        status: str,
        actor_id: str,
    ) -> StoryDocument:
        latest = _latest_documents(db, project_id).get(doc_type)
        if latest is not None and latest.status == "locked":
            revision = latest.revision + 1
        else:
            revision = latest.revision + 1 if latest is not None else 1
        document = StoryDocument(
            id=str(uuid4()),
            project_id=project_id,
            doc_type=doc_type,
            title=title,
            revision=revision,
            content=content,
            status=status,
            content_hash=_json_hash(content),
            created_by=actor_id,
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    def list_documents(self, db: Session, project_id: str) -> list[dict[str, Any]]:
        latest = _latest_documents(db, project_id)
        return [
            _document_response(latest[doc_type])
            for doc_type, _, _ in DOCUMENT_ORDER
            if doc_type in latest
        ]

    def _selected_element_index(self, db: Session, project_id: str) -> dict[str, str]:
        elements = list(
            db.execute(select(Element).where(Element.project_id == project_id)).scalars()
        )
        return {element.handle: element.name for element in elements}

    def build_knowledge_pack(
        self,
        db: Session,
        *,
        task_type: str,
        project_id: str,
        scene_id: str | None = None,
        shot_id: str | None = None,
    ) -> dict[str, Any]:
        latest = _latest_documents(db, project_id)
        missing = sorted(REQUIRED_DOCUMENT_TYPES - set(latest))
        if missing:
            raise PolicyError(f"Missing required knowledge records: {', '.join(missing)}")

        records = []
        for order, (doc_type, label, reason) in enumerate(DOCUMENT_ORDER, start=1):
            document = latest.get(doc_type)
            if document is None:
                continue
            if task_type in {"image", "video", "acting"} and doc_type == "script" and scene_id:
                script = document.content
                scenes = script.get("scenes") if isinstance(script.get("scenes"), list) else []
                selected = [
                    scene
                    for scene in scenes
                    if isinstance(scene, dict) and scene.get("id") == scene_id
                ]
                if not selected:
                    continue
                content = {"scenes": selected}
            elif task_type in {"image", "video", "acting"} and doc_type == "cast_bible":
                cast = document.content
                characters = (
                    cast.get("characters") if isinstance(cast.get("characters"), list) else []
                )
                if task_type == "acting" and shot_id:
                    shot = self._get_shot(db, project_id, shot_id)
                    active = set(
                        str(name)
                        for name in shot.material.get("characters", [])
                        if isinstance(name, str)
                    )
                    content = {
                        "characters": [
                            character
                            for character in characters
                            if isinstance(character, dict)
                            and str(character.get("handle") or character.get("name")) in active
                        ]
                    }
                else:
                    content = cast
            else:
                content = document.content
            records.append(
                {
                    "order": order,
                    "record_type": doc_type,
                    "record_id": document.id,
                    "revision": document.revision,
                    "title": label,
                    "inclusion_reason": reason,
                    "content_hash": document.content_hash,
                    "token_estimate": len(json.dumps(content, sort_keys=True)) // 4,
                    "content": content,
                }
            )

        shot = self._get_shot(db, project_id, shot_id) if shot_id else None
        if shot is not None:
            records.append(
                {
                    "order": 90,
                    "record_type": "shot_card",
                    "record_id": shot.id,
                    "revision": shot.updated_at.microsecond if shot.updated_at else 1,
                    "title": f"Shot {shot.shot_id}",
                    "inclusion_reason": "Current shot slice",
                    "content_hash": shot.content_hash,
                    "token_estimate": len(json.dumps(_shot_response(shot), sort_keys=True)) // 4,
                    "content": _shot_response(shot),
                }
            )
        element_index = self._selected_element_index(db, project_id)
        pack_hash = hashlib.sha256(
            json.dumps(
                [
                    [
                        record["record_type"],
                        record["record_id"],
                        record["revision"],
                        record["content_hash"],
                    ]
                    for record in records
                ],
                sort_keys=True,
            ).encode()
        ).hexdigest()
        return {
            "task_type": task_type,
            "project_id": project_id,
            "scene_id": scene_id,
            "shot_id": shot_id,
            "records": records,
            "element_index": element_index,
            "pack_hash": pack_hash,
        }

    def run_text_task(
        self,
        db: Session,
        *,
        task_type: str,
        project_id: str,
        scene_id: str | None,
        shot_id: str | None,
        payload: dict[str, Any],
        actor_id: str,
    ) -> dict[str, Any]:
        pack = self.build_knowledge_pack(
            db, task_type=task_type, project_id=project_id, scene_id=scene_id, shot_id=shot_id
        )
        prompt = json.dumps(
            {
                "task_type": task_type,
                "payload": payload,
                "knowledge_pack": pack,
                "output_rules": {"format": "json", "do_not_invent_asset_ids": True},
            },
            sort_keys=True,
        )
        raw_output = self.text_provider.complete(task_type=task_type, prompt=prompt)
        try:
            output = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            raise PolicyError(f"Text provider returned invalid JSON for '{task_type}'.") from exc
        if not isinstance(output, dict):
            raise PolicyError(f"Text provider returned a non-object payload for '{task_type}'.")
        if task_type == "breakdown":
            self._validate_breakdown_output(db, project_id, output)
            self._create_shots_from_breakdown(db, project_id, output, actor_id)
        return {
            "task_type": task_type,
            "knowledge_pack_hash": pack["pack_hash"],
            "provider_request_id": f"local-{uuid4()}",
            "output": output,
        }

    def _validate_breakdown_output(
        self, db: Session, project_id: str, output: dict[str, Any]
    ) -> None:
        shot_cards = output.get("shot_cards")
        if not isinstance(shot_cards, list):
            raise PolicyError("Breakdown output must include a shot_cards array.")
        element_index = self._selected_element_index(db, project_id)
        for shot in shot_cards:
            if not isinstance(shot, dict):
                raise PolicyError("Every breakdown shot card must be an object.")
            serialized = json.dumps(shot, sort_keys=True)
            for handle in re.findall(r"@[a-zA-Z0-9_-]+", serialized):
                if handle not in element_index:
                    raise PolicyError(f"Breakdown references unregistered Element '{handle}'.")

    def _create_shots_from_breakdown(
        self, db: Session, project_id: str, output: dict[str, Any], actor_id: str
    ) -> None:
        for item in output.get("shot_cards", []):
            if not isinstance(item, dict):
                continue
            self.create_shot_card(
                db,
                project_id=project_id,
                scene_id=str(item.get("scene_id") or "S000"),
                shot_id=str(item.get("shot_id") or f"S000-{uuid4().hex[:4]}"),
                material=dict(item.get("material") or {}),
                direction=dict(item.get("direction") or {}),
                camera=dict(item.get("camera") or {}),
                edit=dict(item.get("edit") or {}),
                execution=dict(item.get("execution") or {}),
                actor_id=actor_id,
            )

    def create_shot_card(
        self,
        db: Session,
        *,
        project_id: str,
        scene_id: str,
        shot_id: str,
        material: dict[str, Any],
        direction: dict[str, Any],
        camera: dict[str, Any],
        edit: dict[str, Any],
        execution: dict[str, Any],
        actor_id: str,
    ) -> ShotCard:
        existing = db.execute(
            select(ShotCard).where(ShotCard.project_id == project_id, ShotCard.shot_id == shot_id)
        ).scalar_one_or_none()
        if existing is not None:
            raise PolicyError(f"Shot card '{shot_id}' already exists.")
        shot = ShotCard(
            id=str(uuid4()),
            project_id=project_id,
            scene_id=scene_id,
            shot_id=shot_id,
            material=material,
            direction=direction,
            camera=camera,
            edit=edit,
            execution=execution,
            content_hash=_json_hash(
                {
                    "scene_id": scene_id,
                    "shot_id": shot_id,
                    "material": material,
                    "direction": direction,
                    "camera": camera,
                    "edit": edit,
                    "execution": execution,
                }
            ),
        )
        db.add(shot)
        db.commit()
        db.refresh(shot)
        return shot

    def _get_shot(self, db: Session, project_id: str, shot_id: str | None) -> ShotCard:
        shot = db.execute(
            select(ShotCard).where(ShotCard.project_id == project_id, ShotCard.shot_id == shot_id)
        ).scalar_one_or_none()
        if shot is None:
            raise PolicyError(f"Unknown shot '{shot_id}'.")
        return shot

    def list_shot_cards(
        self, db: Session, project_id: str, scene_id: str | None = None
    ) -> list[dict[str, Any]]:
        statement = select(ShotCard).where(ShotCard.project_id == project_id)
        if scene_id:
            statement = statement.where(ShotCard.scene_id == scene_id)
        return [
            _shot_response(shot)
            for shot in db.execute(statement.order_by(ShotCard.shot_id)).scalars()
        ]

    def patch_shot_card(self, db: Session, shot_card_id: str, payload: dict[str, Any]) -> ShotCard:
        shot = db.get(ShotCard, shot_card_id)
        if shot is None:
            raise PolicyError(f"Unknown shot card '{shot_card_id}'.")
        for field in ("material", "direction", "camera", "edit", "execution"):
            value = payload.get(field)
            if isinstance(value, dict):
                setattr(shot, field, value)
        if payload.get("status"):
            shot.status = payload["status"]
        shot.stale = False
        shot.content_hash = _json_hash(
            {
                "scene_id": shot.scene_id,
                "shot_id": shot.shot_id,
                "material": shot.material,
                "direction": shot.direction,
                "camera": shot.camera,
                "edit": shot.edit,
                "execution": shot.execution,
            }
        )
        db.commit()
        db.refresh(shot)
        return shot

    def _compile_image_prompt(self, shot: ShotCard) -> PromptCompileResult:
        material = shot.material
        dialogue = material.get("dialogue", "")
        lines = [
            "## SUBJECT AND LAYOUT",
            self._join_values(material.get("characters")) or "No active characters.",
            f"Action: {material.get('action', 'A controlled composition.')}",
            f"Location: {material.get('location', 'Approved project location.')}",
            "## MATERIALS AND PALETTE",
            "Name concrete materials and derive the 60/30/10 palette from the locked Look Bible.",
            "## LIGHTING",
            "Use technical light direction from the current shot card; no vague mood language.",
            "## TECH",
            "Photographic register, structured dimensions outside this prompt.",
        ]
        if dialogue:
            lines.extend(["## EXACT DIALOGUE", str(dialogue)])
        content = "\n\n".join(lines)
        return PromptCompileResult(content=content, prompt_hash=_text_hash(content))

    def _compile_video_prompt(self, shot: ShotCard) -> PromptCompileResult:
        material = shot.material
        direction = shot.direction
        lines = [
            "## SCENE CONTEXT",
            (
                f"Shot {shot.shot_id} in {shot.scene_id}: "
                f"{material.get('action', 'Current shot action.')}"
            ),
            "## ACTIVE REFERENCES",
            self._join_values(material.get("characters")) or "No active references.",
            "## LOCATION MAP",
            (
                f"Location: {material.get('location', 'Approved location')}. "
                "Landmark proximity is physically anchored."
            ),
            "## FIRST FRAME AND SPATIAL BLOCKING",
            "The first visible frame contains all required subjects in their correct positions.",
            "## OPTICS",
            (
                f"Camera intent: {shot.camera.get('fov', 47)} degree field of view; "
                f"{shot.camera.get('shot_size', 'grounded composition')}."
            ),
            "## CAMERA",
            "Describe operator behavior, camera side, height, and movement as physical action.",
            "## ACTION TIMING",
            self._join_values(direction.get("beats")) or "Beat map pending.",
            "## PHYSICS",
            "Bodies and objects retain mass, contact, friction, inertia, and follow-through.",
            "## LIGHTING",
            "Primary source, direction, camera side, and exposure priority are locked.",
            "## AUDIO",
            f"Exact dialogue: {material.get('dialogue', 'No scripted line.')}",
            "Only quoted dialogue is spoken. One second of clean silence follows each line.",
        ]
        content = "\n\n".join(lines)
        return PromptCompileResult(content=content, prompt_hash=_text_hash(content))

    def _compile_acting_prompt(self, shot: ShotCard) -> PromptCompileResult:
        direction = shot.direction
        lines = [
            "## OBJECTIVE",
            str(
                direction.get(
                    "objective", "Pursue the scene task with a verb aimed at the partner."
                )
            ),
            "## OBSTACLE AND STAKES",
            "Name the external or internal obstacle and the cost of failure.",
            "## BEATS AND TACTICS",
            self._join_values(direction.get("beats")) or "Define two to four visible beat changes.",
            "## BEHAVIOR",
            (
                "Write observable business, posture, proxemics, status, and triggered tics; "
                "do not label emotions."
            ),
            "## EYE LIFE",
            (
                "Gaze targets, micro-saccades, blink quality, catchlights, and eyes leading "
                "thought remain explicit."
            ),
            "## VOICE",
            "Paste the fixed voice prompt verbatim only when the character speaks.",
        ]
        content = "\n\n".join(lines)
        return PromptCompileResult(content=content, prompt_hash=_text_hash(content))

    @staticmethod
    def _join_values(value: Any) -> str:
        if isinstance(value, list):
            return ", ".join(str(item) for item in value)
        return str(value) if value is not None else ""

    def compile_prompt(self, db: Session, shot_card_id: str, lane: str) -> PromptVersion:
        shot = db.get(ShotCard, shot_card_id)
        if shot is None:
            raise PolicyError(f"Unknown shot card '{shot_card_id}'.")
        if lane == "image":
            result = self._compile_image_prompt(shot)
        elif lane == "video":
            result = self._compile_video_prompt(shot)
        elif lane == "acting":
            result = self._compile_acting_prompt(shot)
        else:
            raise PolicyError(f"Unknown prompt lane '{lane}'.")
        latest = (
            db.execute(
                select(PromptVersion)
                .where(
                    PromptVersion.shot_card_id == shot.id,
                    PromptVersion.lane == lane,
                )
                .order_by(PromptVersion.revision.desc())
            )
            .scalars()
            .first()
        )
        audit = self.audit_prompt(lane=lane, content=result.content)
        prompt = PromptVersion(
            id=str(uuid4()),
            project_id=shot.project_id,
            shot_card_id=shot.id,
            lane=lane,
            revision=(latest.revision + 1 if latest else 1),
            content=result.content,
            prompt_hash=result.prompt_hash,
            source_hash=shot.content_hash,
            audit=audit,
            approval_status="draft",
        )
        db.add(prompt)
        db.commit()
        db.refresh(prompt)
        return prompt

    def list_prompt_versions(
        self, db: Session, shot_card_id: str, lane: str | None = None
    ) -> list[dict[str, Any]]:
        statement = select(PromptVersion).where(PromptVersion.shot_card_id == shot_card_id)
        if lane:
            statement = statement.where(PromptVersion.lane == lane)
        return [
            _prompt_response(prompt)
            for prompt in db.execute(statement.order_by(PromptVersion.revision.desc())).scalars()
        ]

    def audit_prompt(self, *, lane: str, content: str) -> dict[str, Any]:
        headers = [match.group(1) for match in _DOC_HEADER_RE.finditer(content)]
        required = {
            "image": {"SUBJECT AND LAYOUT", "MATERIALS AND PALETTE", "LIGHTING", "TECH"},
            "video": {
                "SCENE CONTEXT",
                "ACTIVE REFERENCES",
                "FIRST FRAME AND SPATIAL BLOCKING",
                "OPTICS",
                "CAMERA",
                "LIGHTING",
                "AUDIO",
            },
            "acting": {
                "OBJECTIVE",
                "OBSTACLE AND STAKES",
                "BEATS AND TACTICS",
                "BEHAVIOR",
                "EYE LIFE",
            },
        }.get(lane, set())
        missing = sorted(required - set(headers))
        findings = []
        if missing:
            findings.append(
                {
                    "code": "MISSING_SECTIONS",
                    "section": "document",
                    "severity": "blocker",
                    "evidence": f"Missing sections: {', '.join(missing)}",
                }
            )
        if lane == "video" and "first visible frame contains" not in content.lower():
            findings.append(
                {
                    "code": "FIRST_FRAME_UNOCCUPIED",
                    "section": "FIRST FRAME AND SPATIAL BLOCKING",
                    "severity": "blocker",
                    "evidence": "The first-frame occupancy lock is absent.",
                }
            )
        return {"status": "fail" if findings else "pass", "findings": findings}

    def patch_prompt_section(
        self, db: Session, prompt_id: str, section: str, content: str
    ) -> PromptVersion:
        prompt = db.get(PromptVersion, prompt_id)
        if prompt is None:
            raise PolicyError(f"Unknown prompt version '{prompt_id}'.")
        header = f"## {section}"
        if header not in prompt.content:
            raise PolicyError(f"Prompt section '{section}' does not exist.")
        start = prompt.content.index(header)
        next_match = _DOC_HEADER_RE.search(prompt.content, start + len(header))
        end = next_match.start() if next_match else len(prompt.content)
        patched = prompt.content[:start] + f"{header}\n{content.strip()}" + prompt.content[end:]
        latest = (
            db.execute(
                select(PromptVersion)
                .where(
                    PromptVersion.shot_card_id == prompt.shot_card_id,
                    PromptVersion.lane == prompt.lane,
                )
                .order_by(PromptVersion.revision.desc())
            )
            .scalars()
            .first()
        )
        audit = self.audit_prompt(lane=prompt.lane, content=patched)
        revision = PromptVersion(
            id=str(uuid4()),
            project_id=prompt.project_id,
            shot_card_id=prompt.shot_card_id,
            lane=prompt.lane,
            revision=(latest.revision + 1 if latest else 1),
            content=patched,
            prompt_hash=_text_hash(patched),
            source_hash=prompt.source_hash,
            audit=audit,
            approval_status="draft",
        )
        db.add(revision)
        db.commit()
        db.refresh(revision)
        return revision

    def create_change_set(
        self,
        db: Session,
        *,
        project_id: str,
        reason: str,
        record_type: str,
        record_id: str,
        payload: dict[str, Any],
        actor_id: str,
        apply: bool = False,
    ) -> ChangeSet:
        affected_shots: list[ShotCard]
        if record_type == "script":
            scene_id = payload.get("scene_id")
            statement = select(ShotCard).where(ShotCard.project_id == project_id)
            if scene_id:
                statement = statement.where(ShotCard.scene_id == str(scene_id))
            affected_shots = list(db.execute(statement).scalars())
        else:
            affected_shots = list(
                db.execute(select(ShotCard).where(ShotCard.project_id == project_id)).scalars()
            )
        affected_prompts = []
        for shot in affected_shots:
            prompts = list(
                db.execute(
                    select(PromptVersion).where(PromptVersion.shot_card_id == shot.id)
                ).scalars()
            )
            affected_prompts.extend(prompts)
        change = ChangeSet(
            id=str(uuid4()),
            project_id=project_id,
            reason=reason,
            record_type=record_type,
            record_id=record_id,
            payload=payload,
            affected={
                "shot_cards": [shot.id for shot in affected_shots],
                "prompt_versions": [prompt.id for prompt in affected_prompts],
            },
            status="applied" if apply else "proposed",
            created_by=actor_id,
        )
        if apply:
            for shot in affected_shots:
                shot.stale = True
            for prompt in affected_prompts:
                prompt.stale = True
        db.add(change)
        db.commit()
        db.refresh(change)
        return change

    def apply_change_set(self, db: Session, change_set_id: str) -> ChangeSet:
        change = db.get(ChangeSet, change_set_id)
        if change is None:
            raise PolicyError(f"Unknown change set '{change_set_id}'.")
        if change.status == "applied":
            return change
        shot_ids = set(change.affected.get("shot_cards", []))
        prompt_ids = set(change.affected.get("prompt_versions", []))
        for shot_id in shot_ids:
            shot = db.get(ShotCard, shot_id)
            if shot is not None:
                shot.stale = True
        for prompt_id in prompt_ids:
            prompt = db.get(PromptVersion, prompt_id)
            if prompt is not None:
                prompt.stale = True
        change.status = "applied"
        db.commit()
        db.refresh(change)
        return change

    def list_change_sets(self, db: Session, project_id: str) -> list[dict[str, Any]]:
        changes = list(
            db.execute(
                select(ChangeSet)
                .where(ChangeSet.project_id == project_id)
                .order_by(ChangeSet.created_at.desc())
            ).scalars()
        )
        return [
            {
                "id": change.id,
                "project_id": change.project_id,
                "reason": change.reason,
                "record_type": change.record_type,
                "record_id": change.record_id,
                "affected": change.affected,
                "status": change.status,
            }
            for change in changes
        ]

    def create_ai_director_proposal(
        self,
        db: Session,
        *,
        project_id: str,
        command: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        if "missing" in command.lower():
            shot_cards = self.list_shot_cards(db, project_id)
            proposed = []
            for shot in shot_cards:
                required = [str(name) for name in shot["material"].get("characters", [])]
                proposed.append({"shot_id": shot["shot_id"], "requested_assets": required})
            return {
                "proposal_id": f"proposal-{uuid4()}",
                "approved": False,
                "requires_explicit_apply": True,
                "side_effects": [],
                "proposal": {"action": "request_missing_assets", "items": proposed},
            }
        if "shot" in command.lower():
            return {
                "proposal_id": f"proposal-{uuid4()}",
                "approved": False,
                "requires_explicit_apply": True,
                "side_effects": ["create_shot_cards"],
                "proposal": {
                    "action": "create_shot_cards",
                    "draft_scene_id": payload.get("scene_id", "S000"),
                },
            }
        return {
            "proposal_id": f"proposal-{uuid4()}",
            "approved": False,
            "requires_explicit_apply": True,
            "side_effects": ["change_set"],
            "proposal": {"action": "director_update", "command": command, "payload": payload},
        }
