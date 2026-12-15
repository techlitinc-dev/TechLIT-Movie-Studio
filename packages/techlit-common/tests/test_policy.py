import pytest
from techlit_common.policy import (
    Actor,
    CloudAuthorizer,
    CloudPolicy,
    ExecutionMode,
    PolicyError,
    validate_media_model,
)


def test_media_model_allowlist():
    assert validate_media_model("minimax_h3_ref2va").modality == "video_audio"
    with pytest.raises(PolicyError, match="Unknown media model"):
        validate_media_model("source-reference-model")


def test_local_mode_blocks_create_and_start():
    authorizer = CloudAuthorizer()
    actor = Actor(permissions=frozenset({"cloud:execute"}))
    policy = CloudPolicy(
        project_id="project-1",
        desired_mode=ExecutionMode.LOCAL,
        cloud_session_status="requested",
        budget_ok=True,
        license_ok=True,
        preflight_ok=True,
        idempotency_key="idem-1",
    )
    for action in ("create_pod", "start_pod"):
        with pytest.raises(PolicyError, match="explicit cloud mode"):
            authorizer.authorize(action, actor, policy)


def test_cloud_mode_requires_every_preflight_gate():
    authorizer = CloudAuthorizer()
    actor = Actor(permissions=frozenset({"cloud:execute"}))
    base = {
        "project_id": "project-1",
        "desired_mode": ExecutionMode.CLOUD,
        "cloud_session_status": "requested",
        "budget_ok": True,
        "license_ok": True,
        "preflight_ok": True,
        "idempotency_key": "idem-1",
    }
    for field in ("budget_ok", "license_ok", "preflight_ok"):
        policy = CloudPolicy(**{**base, field: False})
        with pytest.raises(PolicyError):
            authorizer.authorize("create_pod", actor, policy)
