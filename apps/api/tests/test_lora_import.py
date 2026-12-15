import uuid


def lora_payload(**overrides):
    payload = {
        "workspace_id": str(uuid.uuid4()),
        "source_url": "https://civitai.red/models/example-lora",
        "display_name": "Qualified film grain LoRA",
        "intended_workflow": "h3-image-t2i-v1",
        "license_confirmed": True,
    }
    payload.update(overrides)
    return payload


def test_civitai_lora_import_creates_job(client, auth_headers):
    response = client.post("/v1/lora-imports", json=lora_payload(), headers=auth_headers)
    assert response.status_code == 202
    body = response.json()
    assert body["state"] == "waiting_for_cloud"
    assert body["manifest"]["volume_directory"] == "/workspace/models/loras"


def test_lora_import_rejects_unapproved_host(client, auth_headers):
    response = client.post(
        "/v1/lora-imports",
        json=lora_payload(source_url="https://example.com/lora.safetensors"),
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "not allowlisted" in response.json()["error"]["message"]


def test_lora_import_requires_license_confirmation(client, auth_headers):
    response = client.post(
        "/v1/lora-imports",
        json=lora_payload(license_confirmed=False),
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "License confirmation" in response.json()["error"]["message"]
