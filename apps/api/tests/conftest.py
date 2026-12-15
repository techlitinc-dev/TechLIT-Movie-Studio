import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite:///./techlit-test.db")
os.environ.setdefault("QUEUE_PATH", ".runtime/test-queue")

import pytest
from fastapi.testclient import TestClient

from techlit_api.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {
        "X-Dev-User": "foundation-test",
        "X-Dev-Permissions": "job:create,cloud:execute,lora:import,artifact:create",
    }
