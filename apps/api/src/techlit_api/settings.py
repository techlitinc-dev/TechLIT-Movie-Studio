from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from techlit_common.policy import ExecutionMode


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    service_name: str = "techlit-api"
    database_url: str = "sqlite:///./techlit.db"
    redis_url: str = "redis://localhost:6379/0"
    queue_path: str = ".runtime/queue"

    database_url_secret: str | None = None
    redis_url_secret: str | None = None
    object_storage_credentials_secret: str | None = None
    story_llm_base_url: str = "https://provider.example/v1"
    story_llm_api_key_secret: str | None = None
    story_llm_model: str = "approved-story-model"
    story_llm_timeout_seconds: float = 120.0
    openai_api_key_secret: str | None = None
    gpt_image_model: str = "gpt-image-2"
    minimax_api_base_url: str = "https://api.minimax.io/v1"
    minimax_api_key_secret: str | None = None
    runpod_api_key_secret: str | None = None
    civitai_api_key_secret: str | None = None

    runpod_template_id: str = Field(default="bii5d425kp")
    runpod_network_volume_id: str | None = None
    runpod_datacenter_id: str | None = None
    civitai_allowlist: str = "civitai.red"
    default_execution_mode: ExecutionMode = ExecutionMode.LOCAL

    @field_validator("civitai_allowlist")
    @classmethod
    def normalize_hosts(cls, value: str) -> str:
        hosts = {host.strip().lower() for host in value.split(",") if host.strip()}
        if not hosts:
            raise ValueError("At least one Civitai host is required.")
        return ",".join(sorted(hosts))

    @property
    def civitai_hosts(self) -> frozenset[str]:
        return frozenset(self.civitai_allowlist.split(","))

    def validate_production_secrets(self) -> None:
        if self.app_env != "production":
            return
        required = {
            "database_url_secret": self.database_url_secret,
            "redis_url_secret": self.redis_url_secret,
            "object_storage_credentials_secret": self.object_storage_credentials_secret,
            "story_llm_api_key_secret": self.story_llm_api_key_secret,
            "openai_api_key_secret": self.openai_api_key_secret,
            "minimax_api_key_secret": self.minimax_api_key_secret,
            "runpod_api_key_secret": self.runpod_api_key_secret,
            "runpod_network_volume_id": self.runpod_network_volume_id,
            "runpod_datacenter_id": self.runpod_datacenter_id,
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            raise RuntimeError(f"Missing production configuration: {', '.join(missing)}")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production_secrets()
    return settings
