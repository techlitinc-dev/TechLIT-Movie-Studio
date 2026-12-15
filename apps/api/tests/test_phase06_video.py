import base64
import uuid

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"phase06-reference"
WAV_BYTES = b"RIFF" + (36).to_bytes(4, "little") + b"WAVE" + b"phase06-audio"


def create_project(client, headers):
    workspace_id = str(uuid.uuid4())
    response = client.post(
        "/v1/projects",
        json={"workspace_id": workspace_id, "title": "Video Studio Project"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def upload_asset(
    client,
    headers,
    workspace_id,
    project_id=None,
    filename="reference.bin",
    declared="image/png",
    content=PNG_BYTES,
    rights="approved",
):
    response = client.post(
        "/v1/assets",
        json={
            "workspace_id": workspace_id,
            "project_id": project_id,
            "filename": filename,
            "declared_content_type": declared,
            "content_base64": base64.b64encode(content).decode("ascii"),
            "rights_status": rights,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


def generate_video(client, headers, project, **overrides):
    reference = upload_asset(
        client,
        headers,
        project["workspace_id"],
        project["id"],
        filename="identity.png",
    )
    payload = {
        "workspace_id": project["workspace_id"],
        "project_id": project["id"],
        "model_id": "minimax_h3_ref2va",
        "prompt": "@identity sits at the counter and takes a slow sip. Exact dialogue: Stay quiet.",
        "parameters": {"width": 1344, "height": 768, "fps": 24, "frame_count": 124},
        "references": [{"role": "identity", "asset_version_id": reference["version"]["id"]}],
        "native_audio": True,
    }
    payload.update(overrides)
    response = client.post("/v1/video/generations", json=payload, headers=headers)
    return response, reference


def test_ref2va_generation_records_native_audio_and_rejects_invalid_h3(client, auth_headers):
    project = create_project(client, auth_headers)
    response, reference = generate_video(client, auth_headers, project)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["asset"]["kind"] == "video"
    generation = body["asset"]["version"]["media_metadata"]["generation"]
    assert generation["model_id"] == "minimax_h3_ref2va"
    assert generation["native_audio"] is True
    assert generation["references"][0]["asset_version_id"] == reference["version"]["id"]

    invalid, _ = generate_video(
        client,
        auth_headers,
        project,
        parameters={"width": 1344, "height": 768, "fps": 24, "frame_count": 125},
    )
    assert invalid.status_code == 400
    assert "17k + 5" in invalid.json()["error"]["message"]

    forbidden, _ = generate_video(client, auth_headers, project, model_id="gpt_image")
    assert forbidden.status_code == 400

    too_many, _ = generate_video(
        client,
        auth_headers,
        project,
        references=[
            {"role": "identity", "asset_version_id": reference["version"]["id"]} for _ in range(10)
        ],
    )
    assert too_many.status_code == 400
    assert "Too many image references" in too_many.json()["error"]["message"]


def test_fl2va_requires_first_frame_and_motion_control_requires_roles(client, auth_headers):
    project = create_project(client, auth_headers)
    missing, reference = generate_video(
        client, auth_headers, project, model_id="minimax_h3_fl2va", references=[]
    )
    assert missing.status_code == 400
    assert "first-frame" in missing.json()["error"]["message"]

    fl2va, _ = generate_video(
        client,
        auth_headers,
        project,
        model_id="minimax_h3_fl2va",
        references=[],
        keyframes={"first_frame_asset_version_id": reference["version"]["id"]},
    )
    assert fl2va.status_code == 201
    assert fl2va.json()["manifest"]["model_id"] == "minimax_h3_fl2va"

    base_video, identity_reference = generate_video(client, auth_headers, project)
    motion_reference = base_video.json()["asset"]
    motion, _ = generate_video(
        client,
        auth_headers,
        project,
        references=[
            {"role": "motion", "asset_version_id": motion_reference["version"]["id"]},
            {"role": "identity", "asset_version_id": identity_reference["version"]["id"]},
        ],
        motion_control={"copy_camera": True, "copy_motion": True},
    )
    assert motion.status_code == 201
    assert motion.json()["manifest"]["motion_control"]["copy_motion"] is True

    no_identity, _ = generate_video(
        client,
        auth_headers,
        project,
        references=[{"role": "motion", "asset_version_id": motion_reference["version"]["id"]}],
        motion_control={"copy_motion": True},
    )
    assert no_identity.status_code == 400
    assert "identity reference" in no_identity.json()["error"]["message"]


def test_video_edit_actions_create_lineage_and_deterministic_postprocess_manifest(
    client, auth_headers
):
    project = create_project(client, auth_headers)
    generated, _ = generate_video(client, auth_headers, project)
    source = generated.json()["asset"]

    trimmed = client.post(
        f"/v1/videos/{source['id']}/edit",
        json={"action": "trim", "parameters": {"in": 12, "out": 100}},
        headers=auth_headers,
    )
    assert trimmed.status_code == 201
    trim_body = trimmed.json()
    assert trim_body["manifest"]["deterministic_postprocess"] is True
    assert trim_body["asset"]["version"]["media_metadata"]["source_asset_id"] == source["id"]

    relit = client.post(
        f"/v1/videos/{source['id']}/edit",
        json={
            "action": "relight",
            "model_id": "minimax_h3_ref2va",
            "goal": "Move the key light to the window side.",
            "preserve": ["identity", "blocking", "dialogue"],
        },
        headers=auth_headers,
    )
    assert relit.status_code == 201
    relit_body = relit.json()
    assert relit_body["manifest"]["model_id"] == "minimax_h3_ref2va"
    assert "dialogue" in relit_body["manifest"]["preserve"]

    extended = client.post(
        f"/v1/videos/{source['id']}/edit",
        json={"action": "extend", "goal": "Continue the same motion."},
        headers=auth_headers,
    )
    assert extended.status_code == 201
    assert extended.json()["manifest"]["model_id"] == "minimax_h3_fl2va"


def test_audio_extraction_and_localization_create_derivatives(client, auth_headers):
    project = create_project(client, auth_headers)
    generated, _ = generate_video(client, auth_headers, project)
    source = generated.json()["asset"]

    extracted = client.post(f"/v1/videos/{source['id']}/extract-audio", headers=auth_headers)
    assert extracted.status_code == 201
    audio = extracted.json()["asset"]
    assert audio["kind"] == "audio"
    assert audio["version"]["content_type"] == "audio/wav"
    assert audio["version"]["media_metadata"]["generation"]["source_asset_id"] == source["id"]

    voice = upload_asset(
        client,
        auth_headers,
        project["workspace_id"],
        project["id"],
        filename="voice.wav",
        declared="audio/wav",
        content=WAV_BYTES,
    )
    localized = client.post(
        f"/v1/videos/{source['id']}/localize",
        json={
            "workspace_id": project["workspace_id"],
            "source_asset_id": source["id"],
            "target_language": "es-ES",
            "translated_script": "Permanece en silencio.",
            "voice_reference_asset_version_ids": [voice["version"]["id"]],
        },
        headers=auth_headers,
    )
    assert localized.status_code == 201
    localized_body = localized.json()
    assert localized_body["manifest"]["task"] == "localization"
    assert localized_body["manifest"]["target_language"] == "es-ES"
    assert localized_body["asset"]["version"]["media_metadata"]["source_asset_id"] == source["id"]
