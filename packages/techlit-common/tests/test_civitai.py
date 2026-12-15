import pytest
from techlit_common.civitai import CivitaiLoRARequest, validate_civitai_lora_request
from techlit_common.policy import PolicyError


def test_civitai_red_is_allowlisted():
    request = CivitaiLoRARequest(
        source_url="https://civitai.red/models/example",
        display_name="Film texture",
        intended_workflow="h3-image-t2i-v1",
        license_confirmed=True,
    )
    validate_civitai_lora_request(request, frozenset({"civitai.red"}))


def test_civitai_rejects_credentials_and_http():
    with pytest.raises(PolicyError, match="HTTPS"):
        validate_civitai_lora_request(
            CivitaiLoRARequest(
                source_url="http://civitai.red/models/example",
                display_name="x",
                intended_workflow="y",
                license_confirmed=True,
            ),
            frozenset({"civitai.red"}),
        )
    with pytest.raises(PolicyError, match="Credentials"):
        validate_civitai_lora_request(
            CivitaiLoRARequest(
                source_url="https://user:pass@civitai.red/models/example",
                display_name="x",
                intended_workflow="y",
                license_confirmed=True,
            ),
            frozenset({"civitai.red"}),
        )
