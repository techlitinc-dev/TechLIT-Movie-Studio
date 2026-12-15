def test_provider_discovery_is_allowlisted(client):
    response = client.get("/v1/providers/media")
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [
        "minimax_h3_image",
        "gpt_image",
        "minimax_h3_ref2va",
        "minimax_h3_fl2va",
    ]


def test_openapi_contains_core_contract(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in [
        "/health/live",
        "/v1/providers/media",
        "/v1/jobs",
        "/v1/projects/{project_id}/cloud-session",
        "/v1/lora-imports",
        "/v1/artifacts",
        "/v1/projects",
        "/v1/assets",
        "/v1/elements",
        "/v1/references/validate",
        "/v1/projects/{project_id}/documents",
        "/v1/knowledge-packs:preview",
        "/v1/ai/tasks",
        "/v1/projects/{project_id}/shot-cards",
        "/v1/change-sets",
        "/v1/workflow-releases",
        "/v1/comfy/generations",
        "/v1/cloud-sessions/{session_id}/reconcile",
        "/v1/lora-imports/{record_id}/download",
        "/v1/image/generations",
        "/v1/cast-builders/generate",
        "/v1/location-builders/generate",
        "/v1/images/{asset_id}/edit",
        "/v1/video/generations",
        "/v1/videos/{asset_id}/edit",
        "/v1/videos/{asset_id}/extract-audio",
        "/v1/videos/{asset_id}/localize",
        "/v1/canvas-graphs",
        "/v1/canvas-graphs/{graph_id}/execute",
        "/v1/projects/{project_id}/sequence-status",
        "/v1/projects/{project_id}/pilot-gate",
        "/v1/asset-shares",
        "/v1/assets/{asset_id}/review",
        "/v1/projects/{project_id}/review-queue",
        "/v1/assets/{asset_id}/comments",
        "/v1/assets/{asset_id}/decision",
        "/v1/projects/{project_id}/timelines",
        "/v1/timelines/{timeline_id}/lock",
        "/v1/timelines/{timeline_id}/export",
        "/v1/deliveries/{delivery_id}",
        "/v1/ops/status",
        "/v1/ops/usage",
        "/v1/ops/projects/{project_id}/backups",
        "/v1/ops/project-restore",
        "/v1/ops/launch-rehearsal",
        "/v1/ops/reports/{report_id}",
    ]:
        assert path in paths
