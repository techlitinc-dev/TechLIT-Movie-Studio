import uuid


def job_payload(**overrides):
    payload = {
        "workspace_id": str(uuid.uuid4()),
        "project_id": str(uuid.uuid4()),
        "kind": "image",
        "idempotency_key": "foundation-key-001",
        "execution_mode": "local",
        "model_id": "minimax_h3_image",
        "request": {"prompt": "test"},
    }
    payload.update(overrides)
    return payload


def test_local_image_job_waits_for_cloud(client, auth_headers):
    response = client.post("/v1/jobs", json=job_payload(), headers=auth_headers)
    assert response.status_code == 202
    body = response.json()
    assert body["state"] == "waiting_for_cloud"
    assert body["kind"] == "image"


def test_unknown_media_model_is_rejected(client, auth_headers):
    response = client.post(
        "/v1/jobs",
        json=job_payload(model_id="forbidden-source-model"),
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "POLICY_VIOLATION"


def test_job_idempotency_returns_same_job(client, auth_headers):
    payload = job_payload()
    first = client.post("/v1/jobs", json=payload, headers=auth_headers)
    second = client.post("/v1/jobs", json=payload, headers=auth_headers)
    assert first.status_code == second.status_code == 202
    assert first.json()["job_id"] == second.json()["job_id"]


def test_missing_permission_is_rejected(client):
    response = client.post("/v1/jobs", json=job_payload())
    assert response.status_code == 403
