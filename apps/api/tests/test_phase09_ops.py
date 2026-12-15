import base64
import os
import subprocess
import sys
import uuid
from pathlib import Path

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"phase09-ops"


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Ops Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_png(client, headers, project):
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "filename": "ops.png",
            "declared_content_type": "image/png",
            "content_base64": base64.b64encode(PNG_BYTES).decode("ascii"),
            "rights_status": "approved",
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_security_headers_and_ops_status(client, auth_headers):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]

    status = client.get("/v1/ops/status", headers=auth_headers)
    assert status.status_code == 200
    body = status.json()
    assert body["database"] == "ready"
    assert body["security_headers"] == "enabled"
    assert body["managed_runpod_template"] == "bii5d425kp"
    assert body["approved_media_models"] == [
        "gpt_image",
        "minimax_h3_fl2va",
        "minimax_h3_image",
        "minimax_h3_ref2va",
    ]


def test_usage_backup_and_restore_round_trip(client, auth_headers):
    project = create_project(client, auth_headers)
    upload_png(client, auth_headers, project)
    usage = client.get(
        f"/v1/ops/usage?workspace_id={project['workspace_id']}&project_id={project['id']}",
        headers=auth_headers,
    )
    assert usage.status_code == 200
    assert usage.json()["project_count"] == 1
    assert usage.json()["asset_count"] == 1
    assert usage.json()["asset_bytes"] > 0

    backup = client.post(f"/v1/ops/projects/{project['id']}/backups", headers=auth_headers)
    assert backup.status_code == 201
    backup_body = backup.json()
    assert backup_body["kind"] == "project_backup"
    assert Path(backup_body["storage_key"]).exists()

    target_workspace_id = str(uuid.uuid4())
    restored = client.post(
        "/v1/ops/project-restore",
        json={
            "backup_id": backup_body["id"],
            "workspace_id": target_workspace_id,
            "title": "Restored Ops Project",
        },
        headers=auth_headers,
    )
    assert restored.status_code == 201
    restored_project_id = restored.json()["project_id"]
    restored_project = client.get(
        f"/v1/projects/by-slug/ops-project?workspace_id={target_workspace_id}",
        headers=auth_headers,
    )
    # Slug may receive a suffix, so query by list instead.
    projects = client.get(f"/v1/projects?workspace_id={target_workspace_id}", headers=auth_headers)
    assert restored_project.status_code in {200, 400}
    assert any(item["id"] == restored_project_id for item in projects.json())


def test_launch_rehearsal_passes_required_checks(client, auth_headers):
    rehearsal = client.post("/v1/ops/launch-rehearsal", headers=auth_headers)
    assert rehearsal.status_code == 201
    body = rehearsal.json()
    assert body["status"] == "passed"
    checks = {check["name"]: check for check in body["payload"]["checks"]}
    assert checks["database_schema"]["passed"] is True
    assert checks["provider_allowlist"]["passed"] is True
    assert checks["default_execution_mode"]["passed"] is True
    assert checks["local_no_pod_policy"]["passed"] is True
    assert checks["artifact_storage"]["passed"] is True
    assert Path(body["storage_key"]).exists()
    report = client.get(f"/v1/ops/reports/{body['id']}", headers=auth_headers)
    assert report.status_code == 200
    assert report.json()["kind"] == "launch_rehearsal"


def test_model_boundary_policy_script_passes_from_repo_root():
    root = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = (
        str(root / "apps/api/src") + os.pathsep + str(root / "packages/techlit-common/src")
    )
    result = subprocess.run(
        [sys.executable, "apps/api/scripts/check_model_boundary.py"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Model boundary OK" in result.stdout
