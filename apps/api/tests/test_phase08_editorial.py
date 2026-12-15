import base64
import json
import uuid
from pathlib import Path

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"phase08-review"


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Editorial Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_png(client, headers, project, rights="approved"):
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "filename": "review.png",
            "declared_content_type": "image/png",
            "content_base64": base64.b64encode(PNG_BYTES).decode("ascii"),
            "rights_status": rights,
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_review_queue_comments_and_approval_record_continuity(client, auth_headers):
    project = create_project(client, auth_headers)
    asset = upload_png(client, auth_headers, project)

    queue = client.get(f"/v1/projects/{project['id']}/review-queue", headers=auth_headers)
    assert queue.status_code == 200
    assert asset["id"] in [item["id"] for item in queue.json()["queues"]["creative_review"]]

    comment = client.post(
        f"/v1/assets/{asset['id']}/comments",
        json={"body": "Check the left-hand prop continuity.", "timecode": "00:00:04:12"},
        headers=auth_headers,
    )
    assert comment.status_code == 201
    comments = client.get(f"/v1/assets/{asset['id']}/comments", headers=auth_headers)
    assert comments.status_code == 200
    assert comments.json()[0]["timecode"] == "00:00:04:12"

    decision = client.post(
        f"/v1/assets/{asset['id']}/decision",
        json={
            "status": "approved",
            "scene_id": "S045",
            "subject": "Maya Larkin",
            "continuity": {"wardrobe": "white t-shirt", "wounds": "none", "props": ["blue can"]},
        },
        headers=auth_headers,
    )
    assert decision.status_code == 200
    body = decision.json()
    assert body["review_status"] == "approved"
    assert body["continuity_record_id"]


def test_timeline_lock_blocks_unapproved_and_rights_then_exports_manifest(client, auth_headers):
    project = create_project(client, auth_headers)
    asset = upload_png(client, auth_headers, project)
    blocked = upload_png(client, auth_headers, project, rights="blocked")

    timeline = client.post(
        f"/v1/projects/{project['id']}/timelines",
        json={
            "name": "Pilot assembly",
            "tracks": {
                "video": [{"asset_id": asset["id"], "source_in": 0, "source_out": 100}],
                "audio": [],
                "captions": [],
            },
        },
        headers=auth_headers,
    )
    assert timeline.status_code == 201
    timeline_id = timeline.json()["id"]

    locked = client.post(f"/v1/timelines/{timeline_id}/lock", headers=auth_headers)
    assert locked.status_code == 400
    assert "Unapproved Asset" in locked.json()["error"]["message"]

    approved = client.post(
        f"/v1/assets/{asset['id']}/review",
        json={"status": "approved"},
        headers=auth_headers,
    )
    assert approved.status_code == 200
    locked = client.post(f"/v1/timelines/{timeline_id}/lock", headers=auth_headers)
    assert locked.status_code == 200
    assert locked.json()["locked"] is True

    immutable = client.patch(
        f"/v1/timelines/{timeline_id}",
        json={"name": "Attempted locked edit"},
        headers=auth_headers,
    )
    assert immutable.status_code == 400
    assert "immutable" in immutable.json()["error"]["message"]

    exported = client.post(f"/v1/timelines/{timeline_id}/export", headers=auth_headers)
    assert exported.status_code == 201
    manifest = exported.json()["manifest"]
    assert manifest["schema_version"] == "techlit-delivery/v1"
    assert manifest["timeline"]["locked"] is True
    assert manifest["assets"][0]["id"] == asset["id"]
    assert manifest["qc"]["picture_lock"] is True
    delivery = exported.json()["delivery"]
    assert Path(delivery["storage_key"]).exists()
    saved_manifest = json.loads(Path(delivery["storage_key"]).read_text(encoding="utf-8"))
    assert saved_manifest["delivery_id"] == delivery["id"]

    blocked_timeline = client.post(
        f"/v1/projects/{project['id']}/timelines",
        json={"name": "Blocked assembly", "tracks": {"video": [{"asset_id": blocked["id"]}]}},
        headers=auth_headers,
    )
    blocked_lock = client.post(
        f"/v1/timelines/{blocked_timeline.json()['id']}/lock", headers=auth_headers
    )
    assert blocked_lock.status_code == 400
    assert "Rights-blocked" in blocked_lock.json()["error"]["message"]


def test_export_requires_locked_timeline(client, auth_headers):
    project = create_project(client, auth_headers)
    timeline = client.post(
        f"/v1/projects/{project['id']}/timelines",
        json={"name": "Draft", "tracks": {"video": []}},
        headers=auth_headers,
    )
    response = client.post(f"/v1/timelines/{timeline.json()['id']}/export", headers=auth_headers)
    assert response.status_code == 400
    assert "locked timeline" in response.json()["error"]["message"]
