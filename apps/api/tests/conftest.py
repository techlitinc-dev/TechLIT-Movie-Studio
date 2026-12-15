import os

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "sqlite:///./techlit-test.db")
os.environ.setdefault("QUEUE_PATH", ".runtime/test-queue")

import pytest
from fastapi.testclient import TestClient

from techlit_api.database import Base, engine
from techlit_api.main import app

Base.metadata.create_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {
        "X-Dev-User": "foundation-test",
        "X-Dev-Permissions": (
            "job:create,cloud:execute,lora:import,artifact:create,project:create,"
            "project:export,asset:create,asset:review,element:create,element:approve,"
            "rights:manage,story:edit,ai:propose,prompt:compile,change:manage,"
            "workflow:manage,image:generate,video:generate,canvas:execute,asset:share,"
            "editorial:manage,ops:manage"
        ),
    }
