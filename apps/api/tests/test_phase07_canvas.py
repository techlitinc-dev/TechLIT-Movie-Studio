import base64
import uuid

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"phase07-canvas"


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Canvas Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_png(client, headers, project, rights="approved", review="draft"):
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "filename": "canvas-reference.png",
            "declared_content_type": "image/png",
            "content_base64": base64.b64encode(PNG_BYTES).decode("ascii"),
            "rights_status": rights,
        },
        headers=headers,
    )
    assert response.status_code == 201
    asset = response.json()
    reviewed = client.post(
        f"/v1/assets/{asset['id']}/review",
        json={"status": review},
        headers=headers,
    )
    assert reviewed.status_code == 200
    return reviewed.json()


def simple_graph(project, nodes, edges):
    return {
        "project_id": project["id"],
        "name": "Pilot graph",
        "graph": {"nodes": nodes, "edges": edges},
    }


def test_canvas_graph_executes_and_reuses_stable_cache(client, auth_headers):
    project = create_project(client, auth_headers)
    payload = simple_graph(
        project,
        [
            {
                "id": "image1",
                "type": "h3_image",
                "model_id": "minimax_h3_image",
                "prompt": "A neutral studio plate for the pilot scene.",
            },
            {"id": "output1", "type": "output"},
        ],
        [{"from": "image1", "to": "output1"}],
    )
    saved = client.post("/v1/canvas-graphs", json=payload, headers=auth_headers)
    assert saved.status_code == 201, saved.text
    graph = saved.json()

    first = client.post(
        f"/v1/canvas-graphs/{graph['id']}/execute",
        json={"target_node_id": "output1"},
        headers=auth_headers,
    )
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert first_body["executed_nodes"] == ["image1", "output1"]
    assert first_body["outputs"]["output1"]["kind"] == "image"
    assert first_body["outputs"]["output1"]["cache_hit"] is False

    second = client.post(
        f"/v1/canvas-graphs/{graph['id']}/execute",
        json={"target_node_id": "output1"},
        headers=auth_headers,
    )
    second_body = second.json()
    assert second_body["executed_nodes"] == []
    assert set(second_body["cache_hits"]) == {"image1", "output1"}
    assert (
        second_body["outputs"]["output1"]["asset_id"]
        == first_body["outputs"]["output1"]["asset_id"]
    )


def test_canvas_rejects_cycles_unknown_models_rights_and_stale_inputs(client, auth_headers):
    project = create_project(client, auth_headers)
    cycle = simple_graph(
        project,
        [{"id": "a", "type": "output"}, {"id": "b", "type": "output"}],
        [{"from": "a", "to": "b"}, {"from": "b", "to": "a"}],
    )
    response = client.post("/v1/canvas-graphs", json=cycle, headers=auth_headers)
    assert response.status_code == 400
    assert "cycle" in response.json()["error"]["message"]

    unknown_model = simple_graph(
        project,
        [{"id": "image1", "type": "h3_image", "model_id": "forbidden-source-model"}],
        [],
    )
    response = client.post("/v1/canvas-graphs", json=unknown_model, headers=auth_headers)
    assert response.status_code == 400

    blocked = upload_png(client, auth_headers, project, rights="blocked")
    blocked_graph = simple_graph(
        project,
        [{"id": "asset1", "type": "asset", "asset_id": blocked["id"]}],
        [],
    )
    response = client.post("/v1/canvas-graphs", json=blocked_graph, headers=auth_headers)
    assert response.status_code == 400
    assert "rights-blocked" in response.json()["error"]["message"]

    stale = upload_png(client, auth_headers, project, review="stale")
    stale_graph = simple_graph(
        project,
        [{"id": "asset1", "type": "asset", "asset_id": stale["id"]}],
        [],
    )
    response = client.post("/v1/canvas-graphs", json=stale_graph, headers=auth_headers)
    assert response.status_code == 400
    assert "stale" in response.json()["error"]["message"]


def seed_docs(client, headers, project):
    for doc_type in [
        "constitution",
        "story_bible",
        "world_look_bible",
        "cast_bible",
        "asset_registry",
        "locations_props_bible",
    ]:
        response = client.post(
            f"/v1/projects/{project['id']}/documents",
            json={
                "doc_type": doc_type,
                "title": doc_type,
                "content": {"locked": True},
                "status": "locked",
            },
            headers=headers,
        )
        assert response.status_code == 201


def test_sequence_dashboard_and_pilot_gate_track_blockers(client, auth_headers):
    project = create_project(client, auth_headers)
    initial = client.get(f"/v1/projects/{project['id']}/sequence-status", headers=auth_headers)
    assert initial.status_code == 200
    assert initial.json()["ready_for_pilot"] is False
    assert any("Missing constitution" in item for item in initial.json()["blockers"])

    seed_docs(client, auth_headers, project)
    asset = upload_png(client, auth_headers, project, review="approved")
    element = client.post(
        f"/v1/assets/{asset['id']}/create-element",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "category": "character",
            "name": "Maya Larkin",
        },
        headers=auth_headers,
    )
    assert element.status_code == 201
    shot = client.post(
        f"/v1/projects/{project['id']}/shot-cards",
        json={
            "scene_id": "S045",
            "shot_id": "S045B",
            "material": {"action": "Maya waits.", "dialogue": "Stay quiet."},
            "direction": {"objective": "Make him leave", "beats": ["press"]},
        },
        headers=auth_headers,
    )
    assert shot.status_code == 201

    ready = client.get(f"/v1/projects/{project['id']}/sequence-status", headers=auth_headers)
    assert ready.json()["ready_for_pilot"] is True
    gate = client.post(f"/v1/projects/{project['id']}/pilot-gate", headers=auth_headers)
    assert gate.status_code == 200
    assert gate.json()["passed"] is True
    assert gate.json()["project_status"] == "pilot_ready"


def test_asset_shares_enforce_review_and_rights_then_revoke(client, auth_headers):
    project = create_project(client, auth_headers)
    draft = upload_png(client, auth_headers, project, review="draft")

    publish_draft = client.post(
        "/v1/asset-shares",
        json={"asset_id": draft["id"], "scope": "publish"},
        headers=auth_headers,
    )
    assert publish_draft.status_code == 400
    assert "approved review" in publish_draft.json()["error"]["message"]

    review = client.post(
        f"/v1/assets/{draft['id']}/review",
        json={"status": "approved"},
        headers=auth_headers,
    )
    assert review.status_code == 200
    published = client.post(
        "/v1/asset-shares",
        json={"asset_id": draft["id"], "scope": "publish"},
        headers=auth_headers,
    )
    assert published.status_code == 201
    body = published.json()
    assert body["public_url"].startswith("/public/assets/")

    revoked = client.post(f"/v1/asset-shares/{body['id']}/revoke", headers=auth_headers)
    assert revoked.status_code == 200
    assert revoked.json()["revoked_at"] is not None

    blocked = upload_png(client, auth_headers, project, rights="blocked", review="approved")
    rejected = client.post(
        "/v1/asset-shares",
        json={"asset_id": blocked["id"], "scope": "review"},
        headers=auth_headers,
    )
    assert rejected.status_code == 400
    assert "Rights-blocked" in rejected.json()["error"]["message"]
