import base64
import uuid

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"techlit-phase02-test-image"


def create_project(client, headers, title="Warehouse Pilot"):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": title},
        headers=headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["desired_mode"] == "local"
    assert body["status"] == "draft"
    return body


def upload_png(
    client,
    headers,
    workspace_id,
    project_id=None,
    filename="plate.png",
    rights="approved",
):
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": workspace_id,
            "project_id": project_id,
            "filename": filename,
            "declared_content_type": "image/png",
            "content_base64": base64.b64encode(PNG_BYTES).decode("ascii"),
            "rights_status": rights,
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def create_character_element(client, headers, project, asset):
    response = client.post(
        f"/v1/assets/{asset['id']}/create-element",
        json={
            "workspace_id": project["workspace_id"],
            "project_id": project["id"],
            "category": "character",
            "name": "Maya Larkin",
            "descriptor": "Late twenties, short dark hair, athletic build, white t-shirt.",
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_create_project_and_resolve_by_slug(client, auth_headers):
    project = create_project(client, auth_headers)
    response = client.get(
        f"/v1/projects/by-slug/{project['slug']}",
        params={"workspace_id": project["workspace_id"]},
    )
    assert response.status_code == 200
    assert response.json()["id"] == project["id"]

    listing = client.get(
        "/v1/projects", params={"workspace_id": project["workspace_id"]}
    )
    assert response.status_code == 200
    assert project["id"] in [item["id"] for item in listing.json()]


def test_upload_rejects_spoofed_mime_type(client, auth_headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": workspace_id,
            "filename": "spoofed.jpg",
            "declared_content_type": "image/jpeg",
            "content_base64": base64.b64encode(PNG_BYTES).decode("ascii"),
            "rights_status": "approved",
        },
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "does not match detected" in response.json()["error"]["message"]


def test_asset_favorite_trash_and_restore(client, auth_headers):
    project = create_project(client, auth_headers)
    asset = upload_png(client, auth_headers, project["workspace_id"], project["id"])

    favorite = client.post(f"/v1/assets/{asset['id']}/favorite", headers=auth_headers)
    assert favorite.status_code == 200
    assert favorite.json()["favorite"] is True

    favorites = client.get(
        "/v1/assets",
        params={
            "workspace_id": project["workspace_id"],
            "bucket": "favorites",
        },
        headers=auth_headers,
    )
    assert favorites.status_code == 200
    assert asset["id"] in [item["id"] for item in favorites.json()]

    trashed = client.post(f"/v1/assets/{asset['id']}/trash", headers=auth_headers)
    assert trashed.status_code == 200
    assert trashed.json()["deleted_at"] is not None

    trash = client.get(
        "/v1/assets",
        params={"workspace_id": project["workspace_id"], "bucket": "trash"},
        headers=auth_headers,
    )
    assert asset["id"] in [item["id"] for item in trash.json()]

    restored = client.post(f"/v1/assets/{asset['id']}/restore", headers=auth_headers)
    assert restored.status_code == 200
    assert restored.json()["deleted_at"] is None


def test_element_versions_immutability_and_duplicate_labels(client, auth_headers):
    project = create_project(client, auth_headers)
    asset = upload_png(client, auth_headers, project["workspace_id"], project["id"])
    element = create_character_element(client, auth_headers, project, asset)

    patch_draft = client.patch(
        f"/v1/element-versions/{element['current_version_id']}",
        json={"descriptor": "Updated draft identity descriptor."},
        headers=auth_headers,
    )
    assert patch_draft.status_code == 200
    assert patch_draft.json()["descriptor"] == "Updated draft identity descriptor."

    approve = client.post(
        f"/v1/element-versions/{element['current_version_id']}/approve",
        headers=auth_headers,
    )
    assert approve.status_code == 200
    assert approve.json()["approval_status"] == "approved"

    patch_approved = client.patch(
        f"/v1/element-versions/{element['current_version_id']}",
        json={"descriptor": "Attempted overwrite."},
        headers=auth_headers,
    )
    assert patch_approved.status_code == 400
    assert "immutable" in patch_approved.json()["error"]["message"]

    duplicate = client.post(
        f"/v1/elements/{element['id']}/versions",
        json={"asset_id": asset["id"], "version_label": "v1"},
        headers=auth_headers,
    )
    assert duplicate.status_code == 400
    assert "already exists" in duplicate.json()["error"]["message"]


def test_rights_blocked_media_cannot_enter_reference_manifest(client, auth_headers):
    project = create_project(client, auth_headers)
    asset = upload_png(client, auth_headers, project["workspace_id"], project["id"])
    create_character_element(client, auth_headers, project, asset)

    asset_detail = client.get(f"/v1/assets/{asset['id']}", headers=auth_headers)
    version_id = asset_detail.json()["version"]["id"]
    approved = client.post(
        "/v1/references/validate",
        json={"asset_version_ids": [version_id]},
        headers=auth_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    blocked = client.patch(
        f"/v1/assets/{asset['id']}/rights",
        json={"status": "blocked", "rights_holder": "Unauthorized likeness"},
        headers=auth_headers,
    )
    assert blocked.status_code == 200
    assert blocked.json()["rights_status"] == "blocked"

    rejected = client.post(
        "/v1/references/validate",
        json={"asset_version_ids": [version_id]},
        headers=auth_headers,
    )
    assert rejected.status_code == 400
    assert "blocked by rights" in rejected.json()["error"]["message"]


def test_project_package_export_import_round_trip(client, auth_headers):
    project = create_project(client, auth_headers, title="Round Trip Project")
    asset = upload_png(client, auth_headers, project["workspace_id"], project["id"])
    element = create_character_element(client, auth_headers, project, asset)

    exported = client.post(
        f"/v1/projects/{project['id']}/exports",
        params={"workspace_id": project["workspace_id"]},
        headers=auth_headers,
    )
    assert exported.status_code == 200
    package = exported.json()
    assert package["schema_version"] == "techlit-project-package/v1"
    assert package["elements_csv"].startswith("id,category,name,handle")
    assert element["handle"] in package["elements_csv"]
    assert "06_ASSETS/registry.xlsx" in package["tree"]

    target_workspace_id = str(uuid.uuid4())
    imported = client.post(
        "/v1/projects/import",
        json={
            "workspace_id": target_workspace_id,
            "title": "Imported Round Trip",
            "package": package,
        },
        headers=auth_headers,
    )
    assert imported.status_code == 201
    imported_project = imported.json()
    assert imported_project["title"] == "Imported Round Trip"
    assert imported_project["desired_mode"] == "local"

    elements = client.get(
        "/v1/elements",
        params={
            "workspace_id": target_workspace_id,
            "project_id": imported_project["id"],
        },
        headers=auth_headers,
    )
    assert elements.status_code == 200
    assert len(elements.json()) == 1
    assert elements.json()[0]["current_descriptor"] == element["current_descriptor"]
