from dataclasses import dataclass
from urllib.parse import urlparse

from techlit_common.policy import PolicyError


@dataclass(frozen=True, slots=True)
class CivitaiLoRARequest:
    source_url: str
    display_name: str
    intended_workflow: str
    license_confirmed: bool
    max_bytes: int = 2_000_000_000


def validate_civitai_lora_url(source_url: str, allowed_hosts: frozenset[str]) -> str:
    if not source_url or len(source_url) > 2_048:
        raise PolicyError("A Civitai LoRA URL is required and must be shorter than 2048 characters.")

    parsed = urlparse(source_url)
    if parsed.scheme != "https":
        raise PolicyError("Civitai LoRA imports require HTTPS.")
    if parsed.username is not None or parsed.password is not None:
        raise PolicyError("Credentials are not allowed in a LoRA source URL.")
    host = (parsed.hostname or "").lower()
    if host not in {allowed.lower() for allowed in allowed_hosts}:
        raise PolicyError(f"Civitai host '{host}' is not allowlisted.")
    if not parsed.path.strip("/"):
        raise PolicyError("The Civitai URL must identify a LoRA resource.")

    return source_url


def validate_civitai_lora_request(request: CivitaiLoRARequest, allowed_hosts: frozenset[str]) -> None:
    validate_civitai_lora_url(request.source_url, allowed_hosts)
    if not request.display_name.strip():
        raise PolicyError("LoRA display name is required.")
    if not request.intended_workflow.strip():
        raise PolicyError("Intended H3 workflow is required.")
    if not request.license_confirmed:
        raise PolicyError("License confirmation is required before importing a LoRA.")
    if request.max_bytes <= 0:
        raise PolicyError("LoRA byte limit must be positive.")
