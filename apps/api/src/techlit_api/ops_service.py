import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from techlit_api.models import (
    Asset,
    CostLedgerEntry,
    Element,
    GenerationJob,
    OpsReport,
    Project,
    ProjectBudget,
)
from techlit_api.settings import Settings
from techlit_api.studio_service import StudioService
from techlit_common.policy import (
    MEDIA_MODELS,
    Actor,
    CloudAuthorizer,
    CloudPolicy,
    ExecutionMode,
    PolicyError,
)

REQUIRED_TABLES = {
    "workspace",
    "project",
    "asset",
    "asset_version",
    "element",
    "story_document",
    "shot_card",
    "prompt_version",
    "workflow_release",
    "canvas_graph",
    "timeline_revision",
    "delivery",
    "ops_report",
}


class OpsService:
    def __init__(
        self,
        *,
        settings: Settings,
        studio_service: StudioService,
        storage_root: Path,
    ) -> None:
        self.settings = settings
        self.studio_service = studio_service
        self.storage_root = storage_root
        self.storage_root.mkdir(parents=True, exist_ok=True)
        self.authorizer = CloudAuthorizer()

    def system_status(self, db: Session) -> dict[str, Any]:
        tables = set(inspect(db.connection()).get_table_names())
        missing_tables = sorted(REQUIRED_TABLES - tables)
        return {
            "service": "techlit-api",
            "environment": self.settings.app_env,
            "database": "ready" if not missing_tables else "degraded",
            "missing_tables": missing_tables,
            "approved_media_models": sorted(MEDIA_MODELS),
            "default_execution_mode": self.settings.default_execution_mode,
            "managed_runpod_template": self.settings.runpod_template_id,
            "civitai_allowlist": sorted(self.settings.civitai_hosts),
            "openai_compatible_text_model": self.settings.story_llm_model,
            "security_headers": "enabled",
        }

    def usage_summary(
        self, db: Session, *, workspace_id: str, project_id: str | None
    ) -> dict[str, Any]:
        project_statement = select(Project).where(Project.workspace_id == workspace_id)
        if project_id:
            project_statement = project_statement.where(Project.id == project_id)
        projects = list(db.execute(project_statement).scalars())
        asset_statement = select(Asset).where(Asset.workspace_id == workspace_id)
        if project_id:
            asset_statement = asset_statement.where(Asset.project_id == project_id)
        assets = list(db.execute(asset_statement).scalars())
        elements = list(
            db.execute(select(Element).where(Element.workspace_id == workspace_id)).scalars()
        )
        jobs = list(
            db.execute(
                select(GenerationJob).where(GenerationJob.workspace_id == workspace_id)
            ).scalars()
        )
        ledger = list(
            db.execute(
                select(CostLedgerEntry).where(CostLedgerEntry.project_id == project_id)
            ).scalars()
            if project_id
            else []
        )
        budgets = (
            list(
                db.execute(
                    select(ProjectBudget).where(
                        ProjectBudget.project_id.in_([p.id for p in projects])
                    )
                ).scalars()
            )
            if projects
            else []
        )
        return {
            "workspace_id": workspace_id,
            "project_id": project_id,
            "project_count": len(projects),
            "asset_count": len(assets),
            "asset_bytes": sum(
                self.studio_service._latest_asset_version(db, asset.id).byte_size
                for asset in assets
            ),
            "element_count": len(elements),
            "job_count": len(jobs),
            "ledger_entries": len(ledger),
            "budgets": [
                {
                    "project_id": budget.project_id,
                    "currency": budget.currency,
                    "monthly_limit_cents": budget.monthly_limit_cents,
                    "current_period_spend_cents": budget.current_period_spend_cents,
                }
                for budget in budgets
            ],
        }

    def backup_project(self, db: Session, *, project_id: str, actor_id: str) -> OpsReport:
        project = db.get(Project, project_id)
        if project is None:
            raise PolicyError(f"Unknown project '{project_id}'.")
        package = self.studio_service.export_project(
            db,
            workspace_id=project.workspace_id,
            project_id=project.id,
            actor_id=actor_id,
        )
        backup_id = str(uuid4())
        storage_key = str(self.storage_root / f"backup-{backup_id}.json")
        Path(storage_key).write_text(
            json.dumps(package, indent=2, sort_keys=True), encoding="utf-8"
        )
        report = OpsReport(
            id=backup_id,
            project_id=project_id,
            kind="project_backup",
            status="succeeded",
            payload={"asset_count": len(package.get("elements", []))},
            storage_key=storage_key,
            created_by=actor_id,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    def restore_backup(
        self,
        db: Session,
        *,
        backup_id: str,
        workspace_id: str,
        title: str,
        actor_id: str,
    ) -> dict[str, Any]:
        report = db.get(OpsReport, backup_id)
        if report is None or report.kind != "project_backup" or report.storage_key is None:
            raise PolicyError(f"Unknown project backup '{backup_id}'.")
        package = json.loads(Path(report.storage_key).read_text(encoding="utf-8"))
        project = self.studio_service.import_project_package(
            db,
            workspace_id=workspace_id,
            package=package,
            title=title,
            owner_id=actor_id,
        )
        restore_report = OpsReport(
            id=str(uuid4()),
            project_id=project.id,
            kind="project_restore",
            status="succeeded",
            payload={"source_backup_id": backup_id, "source_project_id": report.project_id},
            storage_key=report.storage_key,
            created_by=actor_id,
        )
        db.add(restore_report)
        db.commit()
        return {"project_id": project.id, "restore_report_id": restore_report.id}

    def launch_rehearsal(self, db: Session, *, actor_id: str) -> OpsReport:
        checks: list[dict[str, Any]] = []

        def add_check(name: str, passed: bool, detail: str) -> None:
            checks.append({"name": name, "passed": passed, "detail": detail})

        tables = set(inspect(db.connection()).get_table_names())
        add_check(
            "database_schema",
            REQUIRED_TABLES <= tables,
            "All required tables exist"
            if REQUIRED_TABLES <= tables
            else f"Missing {sorted(REQUIRED_TABLES - tables)}",
        )
        add_check(
            "provider_allowlist",
            set(MEDIA_MODELS)
            == {"minimax_h3_image", "gpt_image", "minimax_h3_ref2va", "minimax_h3_fl2va"},
            ",".join(sorted(MEDIA_MODELS)),
        )
        add_check(
            "default_execution_mode",
            self.settings.default_execution_mode == ExecutionMode.LOCAL,
            str(self.settings.default_execution_mode),
        )
        actor = Actor(permissions=frozenset({"cloud:execute"}))
        policy = CloudPolicy(
            project_id="launch-rehearsal",
            desired_mode=ExecutionMode.LOCAL,
            cloud_session_status="requested",
            budget_ok=True,
            license_ok=True,
            preflight_ok=True,
            idempotency_key="launch-rehearsal",
        )
        try:
            self.authorizer.authorize("create_pod", actor, policy)
        except PolicyError:
            add_check("local_no_pod_policy", True, "Local mode rejected create_pod")
        else:
            add_check("local_no_pod_policy", False, "Local mode allowed create_pod")
        storage_path = self.storage_root / f"rehearsal-{uuid4().hex}.tmp"
        try:
            storage_path.write_text("ok", encoding="utf-8")
            storage_ok = storage_path.read_text(encoding="utf-8") == "ok"
        finally:
            storage_path.unlink(missing_ok=True)
        add_check("artifact_storage", storage_ok, "write/read/delete temporary artifact")
        status = "passed" if all(check["passed"] for check in checks) else "failed"
        report_id = str(uuid4())
        storage_key = str(self.storage_root / f"launch-rehearsal-{report_id}.json")
        payload = {
            "status": status,
            "checks": checks,
            "actor_id": actor_id,
            "run_at": datetime.now(UTC).isoformat(),
        }
        Path(storage_key).write_text(
            json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
        )
        report = OpsReport(
            id=report_id,
            kind="launch_rehearsal",
            status=status,
            payload=payload,
            storage_key=storage_key,
            created_by=actor_id,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    def get_report(self, db: Session, report_id: str) -> OpsReport:
        report = db.get(OpsReport, report_id)
        if report is None:
            raise PolicyError(f"Unknown Ops report '{report_id}'.")
        return report
