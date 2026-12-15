import base64
import uuid

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"phase05-image"


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Image Studio Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_png(client, headers, workspace_id, project_id=None, rights="approved"):
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": workspace_id,
            "project_id": project_id,
            "filename": "reference.png",
            "declared_content_type": "image/png",
            "content_base64": base64.b64encode(PNG_BYTES).decode("ascii"),
            "rights_status": rights,
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def generate_image(client, headers, project, **overrides):
    payload = {
        "workspace_id": project["workspace_id"],
        "project_id": project["id"],
        "model_id": "minimax_h3_image",
        "prompt": "Product photo of a blue soda can on a neutral surface.",
        "parameters": {"size": "2048x2048", "quality": "high"},
        "references": [],
    }
    payload.update(overrides)
    response = client.post("/v1/image/generations", json=payload, headers=headers)
    return response


def test_general_image_generation_records_provenance(client, auth_headers):
    project = create_project(client, auth_headers)
    response = generate_image(client, auth_headers, project)
    assert response.status_code == 201, response.text
    body = response.json()
    asset = body["asset"]
    assert asset["kind"] == "image"
    assert asset["rights_status"] == "approved"
    generation = asset["version"]["media_metadata"]["generation"]
    assert generation["model_id"] == "minimax_h3_image"
    assert generation["prompt"] == "Product photo of a blue soda can on a neutral surface."
    assert generation["provider_request_id"].startswith("image-")

    forbidden = generate_image(client, auth_headers, project, model_id="forbidden-source-model")
    assert forbidden.status_code == 400


def test_image_edit_creates_child_asset_with_source_lineage(client, auth_headers):
    project = create_project(client, auth_headers)
    parent = upload_png(client, auth_headers, project["workspace_id"], project["id"])
    response = client.post(
        f"/v1/images/{parent['id']}/edit",
        json={
            "model_id": "gpt_image",
            "goal": "Change the can label to red and preserve the camera.",
            "preserve": ["camera", "lighting", "grade"],
            "parameters": {"quality": "high"},
        },
        headers=auth_headers,
    )
    assert response.status_code == 201, response.text
    child = response.json()["asset"]
    metadata = child["version"]["media_metadata"]
    assert metadata["source_asset_id"] == parent["id"]
    assert metadata["source_asset_version_id"] == parent["version"]["id"]
    assert metadata["transform"]["goal"].startswith("Change the can label")
    assert child["name"].endswith("· edit")


def test_cast_builder_generates_sheet_and_character_element(client, auth_headers):
    project = create_project(client, auth_headers)
    fields = {
        "genre": "Noir",
        "budget_in_millions": 12,
        "era": "2011",
        "archetype": "Reluctant investigator",
        "identity": "Maya Larkin",
        "physical_appearance": "Late twenties, athletic build, short dark hair.",
        "details": "Cracks knuckles when sizing up a situation.",
        "outfit": "White t-shirt, black trousers, worn trainers.",
    }
    response = client.post(
        "/v1/cast-builders/generate",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "model_id": "minimax_h3_image",
            "fields": fields,
            "create_element": True,
        },
        headers=auth_headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["asset"]["kind"] == "image"
    assert body["manifest"]["task"] == "cast_builder"
    assert body["manifest"]["fields"] == fields
    element = body["element"]
    assert element["category"] == "character"
    assert element["current_approval_status"] == "draft"
    assert element["handle"].startswith("@char_maya_larkin")

    missing = dict(fields)
    del missing["outfit"]
    rejected = client.post(
        "/v1/cast-builders/generate",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "fields": missing,
        },
        headers=auth_headers,
    )
    assert rejected.status_code == 400
    assert "outfit" in rejected.json()["error"]["message"]


def test_location_builder_records_color_transfer_and_camera(client, auth_headers):
    project = create_project(client, auth_headers)
    response = client.post(
        "/v1/location-builders/generate",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "model_id": "gpt_image",
            "prompt": "Empty boardwalk cafe at dawn, quiet ocean light.",
            "color_transfer": {
                "reference_asset_id": "asset-ref-1",
                "palette": {"dominant": "#b9c8bd", "secondary": "#4c5a50"},
            },
            "camera": {"angle": "three-quarter wide", "height": "eye level"},
            "parameters": {"size": "2048x1152"},
        },
        headers=auth_headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    generation = body["asset"]["version"]["media_metadata"]["generation"]
    assert generation["task"] == "location_builder"
    assert generation["color_transfer"]["palette"]["dominant"] == "#b9c8bd"
    assert generation["camera"]["angle"] == "three-quarter wide"


def test_generation_references_rights_blocked_media(client, auth_headers):
    project = create_project(client, auth_headers)
    reference = upload_png(
        client, auth_headers, project["workspace_id"], project["id"], rights="blocked"
    )
    response = generate_image(
        client, auth_headers, project, references=[reference["version"]["id"]]
    )
    assert response.status_code == 400
    assert "blocked by rights" in response.json()["error"]["message"]
