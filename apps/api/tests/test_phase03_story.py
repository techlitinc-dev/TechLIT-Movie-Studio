import json
import uuid


class BadBreakdownProvider:
    def complete(self, *, task_type: str, prompt: str) -> str:
        return json.dumps(
            {
                "shot_cards": [
                    {
                        "scene_id": "S046",
                        "shot_id": "S046A",
                        "material": {"characters": ["@char_unknown"]},
                    }
                ],
                "missing_asset_requests": [],
            }
        )


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Story Knowledge Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def seed_required_documents(client, headers, project):
    documents = [
        (
            "constitution",
            "Project Constitution",
            {"period": "2011", "banned_words": ["smartphone"]},
        ),
        ("story_bible", "Story Bible", {"logline": "A pilot validates the workflow.", "acts": []}),
        (
            "world_look_bible",
            "World and Look Bible",
            {"palette": {"dominant": "ochre"}, "camera_language": "grounded"},
        ),
        (
            "cast_bible",
            "Cast Bible",
            {"characters": [{"handle": "@char_maya_larkin", "name": "Maya Larkin"}]},
        ),
        ("asset_registry", "Asset Registry", {"index": [{"handle": "@char_maya_larkin"}]}),
        ("locations_props_bible", "Locations and Props Bible", {"locations": []}),
        (
            "script",
            "Locked Script",
            {
                "scenes": [
                    {
                        "id": "S045",
                        "dialogue": "Stay quiet.",
                        "location": "Warehouse interior",
                    }
                ]
            },
        ),
    ]
    for doc_type, title, content in documents:
        response = client.post(
            f"/v1/projects/{project['id']}/documents",
            json={
                "doc_type": doc_type,
                "title": title,
                "content": content,
                "status": "locked",
            },
            headers=headers,
        )
        assert response.status_code == 201, response.text


def list_documents(client, headers, project):
    response = client.get(f"/v1/projects/{project['id']}/documents", headers=headers)
    assert response.status_code == 200
    return {item["doc_type"]: item for item in response.json()}


def run_breakdown(client, headers, project):
    response = client.post(
        "/v1/ai/tasks",
        json={"task_type": "breakdown", "project_id": project["id"]},
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()


def test_knowledge_pack_requires_first_six_documents_and_is_stable(client, auth_headers):
    project = create_project(client, auth_headers)
    missing = client.post(
        "/v1/knowledge-packs:preview",
        json={"task_type": "video", "project_id": project["id"]},
        headers=auth_headers,
    )
    assert missing.status_code == 400
    assert "Missing required knowledge records" in missing.json()["error"]["message"]

    seed_required_documents(client, auth_headers, project)
    preview = client.post(
        "/v1/knowledge-packs:preview",
        json={"task_type": "video", "project_id": project["id"]},
        headers=auth_headers,
    )
    assert preview.status_code == 200
    pack = preview.json()
    first_six = [record["record_type"] for record in pack["records"][:6]]
    assert first_six == [
        "constitution",
        "story_bible",
        "world_look_bible",
        "cast_bible",
        "asset_registry",
        "locations_props_bible",
    ]
    repeat = client.post(
        "/v1/knowledge-packs:preview",
        json={"task_type": "video", "project_id": project["id"]},
        headers=auth_headers,
    )
    assert repeat.json()["pack_hash"] == pack["pack_hash"]


def test_breakdown_task_creates_shots_and_rejects_unknown_elements(client, auth_headers):
    project = create_project(client, auth_headers)
    seed_required_documents(client, auth_headers, project)
    result = run_breakdown(client, auth_headers, project)
    assert result["knowledge_pack_hash"]
    assert result["output"]["shot_cards"][0]["shot_id"] == "S045B"

    shots = client.get(f"/v1/projects/{project['id']}/shot-cards", headers=auth_headers)
    assert shots.status_code == 200
    assert shots.json()[0]["shot_id"] == "S045B"
    assert shots.json()[0]["material"]["dialogue"] == "Stay quiet."

    original_provider = client.app.state.story_service.text_provider
    client.app.state.story_service.text_provider = BadBreakdownProvider()
    try:
        rejected = client.post(
            "/v1/ai/tasks",
            json={"task_type": "breakdown", "project_id": project["id"]},
            headers=auth_headers,
        )
        assert rejected.status_code == 400
        assert "unregistered Element" in rejected.json()["error"]["message"]
    finally:
        client.app.state.story_service.text_provider = original_provider


def test_prompt_compilers_are_isolated_and_reproducible(client, auth_headers):
    project = create_project(client, auth_headers)
    seed_required_documents(client, auth_headers, project)
    run_breakdown(client, auth_headers, project)
    shot = client.get(f"/v1/projects/{project['id']}/shot-cards", headers=auth_headers).json()[0]

    compiled = {}
    for lane in ("image", "video", "acting"):
        response = client.post(
            f"/v1/shot-cards/{shot['id']}/prompts/{lane}/compile",
            headers=auth_headers,
        )
        assert response.status_code == 201
        compiled[lane] = response.json()

    assert "## SUBJECT AND LAYOUT" in compiled["image"]["content"]
    assert "## SCENE CONTEXT" in compiled["video"]["content"]
    assert "## OBJECTIVE" in compiled["acting"]["content"]
    assert "Stay quiet." in compiled["image"]["content"]
    assert "Stay quiet." in compiled["video"]["content"]
    assert "FIRST FRAME" not in compiled["image"]["content"]
    assert "OPTICS" not in compiled["acting"]["content"]
    assert compiled["image"]["prompt_hash"] != compiled["video"]["prompt_hash"]

    again = client.post(
        f"/v1/shot-cards/{shot['id']}/prompts/video/compile",
        headers=auth_headers,
    )
    assert again.status_code == 201
    assert again.json()["revision"] == 2
    assert again.json()["prompt_hash"] == compiled["video"]["prompt_hash"]


def test_prompt_section_patch_preserves_approved_content(client, auth_headers):
    project = create_project(client, auth_headers)
    seed_required_documents(client, auth_headers, project)
    run_breakdown(client, auth_headers, project)
    shot = client.get(f"/v1/projects/{project['id']}/shot-cards", headers=auth_headers).json()[0]
    prompt = client.post(
        f"/v1/shot-cards/{shot['id']}/prompts/video/compile",
        headers=auth_headers,
    ).json()

    patched = client.patch(
        f"/v1/prompt-versions/{prompt['id']}",
        json={
            "section": "ACTIVE REFERENCES",
            "content": "@char_maya_larkin is the only active subject.",
        },
        headers=auth_headers,
    )
    assert patched.status_code == 200
    assert patched.json()["revision"] == 2
    assert patched.json()["audit"]["status"] == "pass"
    assert "Stay quiet." in patched.json()["content"]
    assert "SCENE CONTEXT" in patched.json()["content"]

    missing = client.patch(
        f"/v1/prompt-versions/{prompt['id']}",
        json={"section": "NO SUCH SECTION", "content": "invalid"},
        headers=auth_headers,
    )
    assert missing.status_code == 400


def test_script_change_set_marks_scene_shots_and_prompts_stale(client, auth_headers):
    project = create_project(client, auth_headers)
    seed_required_documents(client, auth_headers, project)
    run_breakdown(client, auth_headers, project)
    shot = client.get(f"/v1/projects/{project['id']}/shot-cards", headers=auth_headers).json()[0]
    prompt = client.post(
        f"/v1/shot-cards/{shot['id']}/prompts/video/compile",
        headers=auth_headers,
    ).json()
    script = list_documents(client, auth_headers, project)["script"]

    change = client.post(
        "/v1/change-sets",
        json={
            "project_id": project["id"],
            "reason": "Locked script line changed after approval.",
            "record_type": "script",
            "record_id": script["id"],
            "payload": {"scene_id": "S045"},
        },
        params={"apply": "true"},
        headers=auth_headers,
    )
    assert change.status_code == 201
    body = change.json()
    assert body["status"] == "applied"
    assert shot["id"] in body["affected"]["shot_cards"]
    assert prompt["id"] in body["affected"]["prompt_versions"]

    refreshed_shots = client.get(
        f"/v1/projects/{project['id']}/shot-cards", headers=auth_headers
    ).json()
    assert refreshed_shots[0]["stale"] is True
    refreshed_prompts = client.get(
        f"/v1/shot-cards/{shot['id']}/prompts", headers=auth_headers
    ).json()
    assert refreshed_prompts[0]["stale"] is True


def test_ai_director_proposal_has_no_side_effects_until_apply(client, auth_headers):
    project = create_project(client, auth_headers)
    seed_required_documents(client, auth_headers, project)
    run_breakdown(client, auth_headers, project)

    proposal = client.post(
        "/v1/ai-director/proposals",
        json={
            "project_id": project["id"],
            "command": "Find missing assets for this sequence",
            "payload": {},
        },
        headers=auth_headers,
    )
    assert proposal.status_code == 200
    body = proposal.json()
    assert body["approved"] is False
    assert body["requires_explicit_apply"] is True
    assert body["side_effects"] == []

    changes = client.get(f"/v1/projects/{project['id']}/change-sets", headers=auth_headers)
    assert changes.json() == []
