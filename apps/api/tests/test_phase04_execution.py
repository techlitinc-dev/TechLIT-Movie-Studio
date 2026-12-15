import hashlib
import uuid
from datetime import UTC, datetime, timedelta


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Execution Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def release_payload(workspace_id, release_id=None):
    return {
        "workspace_id": workspace_id,
        "release_id": release_id or f"h3-ref2va-{uuid.uuid4().hex[:8]}",
        "name": "H3 Ref2VA Film",
        "model_id": "minimax_h3_ref2va",
        "comfyui_version": "0.45.0",
        "workflow_graph": {
            "nodes": [
                {"id": "42", "type": "prompt"},
                {"id": "51", "type": "seed"},
            ]
        },
        "bindings": {
            "prompt": {"node": "42", "field": "text"},
            "seed": {"node": "51", "field": "seed"},
            "width": {"node": "51", "field": "width"},
            "height": {"node": "51", "field": "height"},
            "fps": {"node": "51", "field": "fps"},
            "frame_count": {"node": "51", "field": "frame_count"},
        },
        "model_manifest": {
            "required_files": [
                {
                    "path": "models/minimax_h3_ref2va.safetensors",
                    "sha256": "pending",
                }
            ]
        },
    }


def write_required_model(client):
    service = client.app.state.execution_service
    content = b"minimax-h3-ref2va-model"
    path = "models/minimax_h3_ref2va.safetensors"
    service.volume.write_bytes(path, content)
    payload = release_payload(str(uuid.uuid4()))
    payload["model_manifest"]["required_files"][0]["sha256"] = hashlib.sha256(content).hexdigest()
    return payload


def create_release(client, headers, payload):
    response = client.post("/v1/workflow-releases", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def execution_payload(workspace_id, project_id, release_id, mode="local", key=None):
    return {
        "workspace_id": workspace_id,
        "project_id": project_id,
        "workflow_release_id": release_id,
        "model_id": "minimax_h3_ref2va",
        "idempotency_key": key or f"exec-{uuid.uuid4()}",
        "execution_mode": mode,
        "parameters": {"width": 1344, "height": 768, "fps": 24, "frame_count": 124},
        "references": [{"role": "image", "asset_version_id": str(uuid.uuid4())}],
    }


def create_cloud_session(client, headers, project_id):
    response = client.post(
        f"/v1/projects/{project_id}/cloud-session",
        json={
            "project_id": project_id,
            "desired_mode": "cloud",
            "idempotency_key": f"cloud-{uuid.uuid4()}",
            "create_pod": True,
            "budget_ok": True,
            "license_ok": True,
            "preflight_ok": True,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_workflow_release_validation_readiness_and_qualification(client, auth_headers):
    workspace_id = str(uuid.uuid4())
    payload = write_required_model(client)
    payload["workspace_id"] = workspace_id
    release = create_release(client, auth_headers, payload)

    readiness = client.get(f"/v1/workflow-releases/{release['id']}/readiness", headers=auth_headers)
    assert readiness.status_code == 200
    assert readiness.json()["status"] == "pass"

    qualified = client.post(f"/v1/workflow-releases/{release['id']}/qualify", headers=auth_headers)
    assert qualified.status_code == 200
    assert qualified.json()["status"] == "qualified"

    duplicate = client.post("/v1/workflow-releases", json=payload, headers=auth_headers)
    assert duplicate.status_code == 400

    bad_graph = release_payload(workspace_id, release_id="bad-binding-v1")
    bad_graph["bindings"]["prompt"] = {"node": "999", "field": "text"}
    rejected = client.post("/v1/workflow-releases", json=bad_graph, headers=auth_headers)
    assert rejected.status_code == 400
    assert "unknown node" in rejected.json()["error"]["message"]

    bad_model = release_payload(workspace_id, release_id="bad-model-v1")
    bad_model["model_id"] = "forbidden-source-model"
    rejected_model = client.post("/v1/workflow-releases", json=bad_model, headers=auth_headers)
    assert rejected_model.status_code == 400


def test_local_comfy_generation_waits_for_cloud_and_validates_h3(client, auth_headers):
    project = create_project(client, auth_headers)
    payload = write_required_model(client)
    payload["workspace_id"] = project["workspace_id"]
    release = create_release(client, auth_headers, payload)
    gateway = client.app.state.execution_service.comfy_gateway
    calls_before = len(gateway.calls)

    local = client.post(
        "/v1/comfy/generations",
        json=execution_payload(project["workspace_id"], project["id"], release["id"], mode="local"),
        headers=auth_headers,
    )
    assert local.status_code == 202
    assert local.json()["state"] == "waiting_for_cloud"
    assert local.json()["prompt_id"] is None
    assert len(gateway.calls) == calls_before

    invalid = execution_payload(project["workspace_id"], project["id"], release["id"], mode="local")
    invalid["parameters"]["frame_count"] = 125
    rejected = client.post("/v1/comfy/generations", json=invalid, headers=auth_headers)
    assert rejected.status_code == 400
    assert "17k + 5" in rejected.json()["error"]["message"]

    unknown_parameter = execution_payload(
        project["workspace_id"], project["id"], release["id"], mode="local"
    )
    unknown_parameter["parameters"]["forbidden_node"] = 1
    rejected_parameter = client.post(
        "/v1/comfy/generations", json=unknown_parameter, headers=auth_headers
    )
    assert rejected_parameter.status_code == 400
    assert "Unknown workflow parameters" in rejected_parameter.json()["error"]["message"]

    too_many_refs = execution_payload(
        project["workspace_id"], project["id"], release["id"], mode="local"
    )
    too_many_refs["references"] = [
        {"role": "image", "asset_version_id": str(uuid.uuid4())} for _ in range(10)
    ]
    rejected_refs = client.post("/v1/comfy/generations", json=too_many_refs, headers=auth_headers)
    assert rejected_refs.status_code == 400
    assert "Too many image references" in rejected_refs.json()["error"]["message"]


def test_cloud_execution_and_twenty_minute_cleanup_reconciliation(client, auth_headers):
    project = create_project(client, auth_headers)
    payload = write_required_model(client)
    payload["workspace_id"] = project["workspace_id"]
    release = create_release(client, auth_headers, payload)
    session = create_cloud_session(client, auth_headers, project["id"])
    cloud_service = client.app.state.cloud_service

    cloud = client.post(
        "/v1/comfy/generations",
        json=execution_payload(project["workspace_id"], project["id"], release["id"], mode="cloud"),
        headers=auth_headers,
    )
    assert cloud.status_code == 202
    body = cloud.json()
    assert body["state"] == "succeeded"
    assert body["pod_id"] == session["selected_pod_id"]
    assert body["output_manifest"]["outputs"]["video"]["fps"] == 24
    assert body["output_manifest"]["outputs"]["video"]["audio"]["channels"] == 2

    pod = next(item for item in cloud_service.pods if item.pod_id == session["selected_pod_id"])
    pod.last_activity_at = datetime.now(UTC) - timedelta(minutes=21)
    reconcile = client.post(f"/v1/cloud-sessions/{session['id']}/reconcile", headers=auth_headers)
    assert reconcile.status_code == 200
    assert session["selected_pod_id"] in reconcile.json()["deleted_pods"]
    assert cloud_service.get(session["id"]).state == "pod_deleted"

    blocked = client.post(
        "/v1/comfy/generations",
        json=execution_payload(project["workspace_id"], project["id"], release["id"], mode="cloud"),
        headers=auth_headers,
    )
    assert blocked.status_code == 400
    assert "removed by the managed template cleanup" in blocked.json()["error"]["message"]

    replacement_session = create_cloud_session(client, auth_headers, project["id"])
    rerun = client.post(
        "/v1/comfy/generations",
        json=execution_payload(
            project["workspace_id"],
            project["id"],
            release["id"],
            mode="cloud",
            key=f"exec-{uuid.uuid4()}",
        ),
        headers=auth_headers,
    )
    assert rerun.status_code == 202
    assert rerun.json()["pod_id"] == replacement_session["selected_pod_id"]


def test_civitai_lora_download_writes_volume_manifest(client, auth_headers):
    response = client.post(
        "/v1/lora-imports",
        json={
            "workspace_id": str(uuid.uuid4()),
            "source_url": "https://civitai.red/models/qualified-lora",
            "display_name": "Qualified film texture LoRA",
            "intended_workflow": "h3-image-t2i-v1",
            "license_confirmed": True,
        },
        headers=auth_headers,
    )
    assert response.status_code == 202
    record = response.json()

    downloaded = client.post(f"/v1/lora-imports/{record['id']}/download", headers=auth_headers)
    assert downloaded.status_code == 200
    body = downloaded.json()
    assert body["state"] == "succeeded"
    manifest = body["manifest"]
    assert manifest["volume_path"] == f"models/loras/{record['id']}.safetensors"
    assert manifest["approval_state"] == "draft"
    volume = client.app.state.execution_service.volume
    assert volume.exists(str(manifest["volume_path"]))
    assert volume.sha256(str(manifest["volume_path"])) == manifest["sha256"]
