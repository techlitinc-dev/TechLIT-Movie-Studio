import uuid


def cloud_payload(**overrides):
    payload = {
        "project_id": str(uuid.uuid4()),
        "desired_mode": "local",
        "idempotency_key": "cloud-key-001",
        "create_pod": True,
        "budget_ok": True,
        "license_ok": True,
        "preflight_ok": True,
    }
    payload.update(overrides)
    return payload


def test_local_mode_never_calls_runpod_gateway(client, auth_headers):
    gateway = client.app.state.cloud_service.gateway
    calls_before = len(gateway.calls)
    response = client.post(
        f"/v1/projects/{uuid.uuid4()}/cloud-session",
        json=cloud_payload(),
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["state"] == "local"
    assert len(gateway.calls) == calls_before


def test_cloud_mode_uses_managed_template_and_records_cleanup_policy(client, auth_headers):
    response = client.post(
        f"/v1/projects/{uuid.uuid4()}/cloud-session",
        json=cloud_payload(desired_mode="cloud"),
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "ready"
    assert body["managed_template_id"] == "bii5d425kp"
    assert body["inactivity_cleanup_minutes"] == 20
    assert client.app.state.cloud_service.gateway.calls == ["create_pod"]


def test_cloud_mode_requires_pod_selection_or_create(client, auth_headers):
    response = client.post(
        f"/v1/projects/{uuid.uuid4()}/cloud-session",
        json=cloud_payload(desired_mode="cloud", create_pod=False),
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert "Cloud mode requires" in response.json()["error"]["message"]


def test_eligible_pod_listing_uses_template_and_volume(client, auth_headers):
    response = client.get("/v1/runpods", headers=auth_headers)
    assert response.status_code == 200
    pod = response.json()[0]
    assert pod["template_id"] == "bii5d425kp"
    assert pod["network_volume_id"]


def test_cloud_mode_binds_user_selected_pod(client, auth_headers):
    gateway = client.app.state.cloud_service.gateway
    calls_before = len(gateway.calls)
    pod = client.get("/v1/runpods", headers=auth_headers).json()[0]
    response = client.post(
        f"/v1/projects/{uuid.uuid4()}/cloud-session",
        json=cloud_payload(
            desired_mode="cloud",
            create_pod=False,
            selected_pod_id=pod["id"],
        ),
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["selected_pod_id"] == pod["pod_id"]
    assert len(gateway.calls) == calls_before
