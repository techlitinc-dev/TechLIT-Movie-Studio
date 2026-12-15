import json
from typing import Protocol

import httpx

from techlit_api.settings import Settings
from techlit_common.policy import PolicyError


class TextProvider(Protocol):
    def complete(self, *, task_type: str, prompt: str) -> str: ...


class StaticTextProvider:
    """Deterministic local provider used by tests and offline development."""

    def complete(self, *, task_type: str, prompt: str) -> str:
        outputs = {
            "story_outline": {
                "logline": "A controlled pilot validates the production workflow.",
                "acts": [{"id": "ACT_1", "summary": "Foundation and setup"}],
            },
            "breakdown": {
                "shot_cards": [
                    {
                        "scene_id": "S045",
                        "shot_id": "S045B",
                        "material": {
                            "location": "Warehouse interior",
                            "characters": ["Maya Larkin"],
                            "action": "Maya waits beside the rear door.",
                            "dialogue": "Stay quiet.",
                        },
                        "direction": {
                            "objective": "Make the guard leave the room",
                            "beats": ["listen", "press", "relent"],
                        },
                        "camera": {"fov": 47, "shot_size": "medium"},
                        "edit": {"cut": "HARD CUT", "pace": "controlled"},
                    }
                ],
                "missing_asset_requests": [],
            },
            "image_prompt": {"prompt": "Three studio photographs of the same character..."},
            "video_prompt": {"prompt": "SCENE CONTEXT\nA controlled shot."},
            "acting_adaptation": {"acting": "Objective-led observable behavior."},
            "prompt_audit": {"findings": []},
            "translation": {"translation": "Translated dialogue."},
        }
        return json.dumps(outputs.get(task_type, {"result": "ok"}))


class OpenAICompatibleTextProvider:
    """Minimal chat-completions adapter for approved text endpoints."""

    def __init__(self, settings: Settings, api_key: str | None = None) -> None:
        self.settings = settings
        self.api_key = api_key

    def complete(self, *, task_type: str, prompt: str) -> str:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.settings.story_llm_model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"Return schema-valid JSON for task {task_type}. Do not invent asset IDs."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        }
        try:
            response = httpx.post(
                f"{self.settings.story_llm_base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.settings.story_llm_timeout_seconds,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, httpx.HTTPError) as exc:
            raise PolicyError(f"Text provider failed for task '{task_type}'.") from exc
        if not isinstance(content, str):
            raise PolicyError(f"Text provider returned non-text content for '{task_type}'.")
        return content
