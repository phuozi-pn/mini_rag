import os
import tempfile
import uuid
from pathlib import Path

import pytest

# 这四行必须在 import app.* 之前执行。
# app.core.config 被导入的瞬间就会读取配置、创建数据库引擎，
# 之后再改环境变量已经来不及了。
_TMP_DIR = Path(tempfile.mkdtemp(prefix="kb-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TMP_DIR / "uploads")
os.environ["SECRET_KEY"] = "test-secret-key-at-least-thirty-two-bytes-long!!"
os.environ["EMBEDDING_API_KEY"] = "test-key"
os.environ["CHAT_API_KEY"] = "test-key"
os.environ["SEARCH_MIN_SCORE"] = "0.0"

from fastapi.testclient import TestClient

from app.api.deps import get_chat_client, get_embedding_client
from app.infrastructure.db.repositories import Base, engine
from app.main import app


class FakeEmbeddingClient:
    """离线的确定性向量实现，让测试不依赖外部 API、不花钱、结果可复现。"""

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * 16
        for char in text:
            vector[ord(char) % 16] += 1.0
        norm = sum(value * value for value in vector) ** 0.5 or 1.0
        return [value / norm for value in vector]


class FakeChatClient:
    """假大模型：固定返回答案，并记录是否被调用过。"""

    def __init__(self) -> None:
        self.call_count = 0
        self.last_system_prompt = ""
        self.last_user_prompt = ""

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        self.call_count += 1
        self.last_system_prompt = system_prompt
        self.last_user_prompt = user_prompt
        return "这是测试答案 [1]"


_fake_chat = FakeChatClient()
app.dependency_overrides[get_embedding_client] = FakeEmbeddingClient
app.dependency_overrides[get_chat_client] = lambda: _fake_chat


@pytest.fixture
def fake_chat() -> FakeChatClient:
    """每条用例前清零调用计数，避免互相污染。"""
    _fake_chat.call_count = 0
    _fake_chat.last_system_prompt = ""
    _fake_chat.last_user_prompt = ""
    return _fake_chat


@pytest.fixture(autouse=True)
def _reset_database():
    """每条用例开始前清空数据库，保证用例之间互不干扰。"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client() -> TestClient:
    """一个假的浏览器，可以对 app 发请求而不用真的启动服务。"""
    return TestClient(app)


def _register_and_login(client: TestClient, email: str) -> dict[str, str]:
    password = "password123"
    client.post("/api/v1/auth/register", json={"email": email, "password": password})
    response = client.post(
        "/api/v1/auth/login", data={"username": email, "password": password}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    """一个已注册并登录的用户，返回可直接塞进请求头的 token。"""
    return _register_and_login(client, f"owner-{uuid.uuid4().hex[:8]}@example.com")


@pytest.fixture
def other_auth_headers(client: TestClient) -> dict[str, str]:
    """另一个不相干的用户，用来验证越权访问会被拦住。"""
    return _register_and_login(client, f"other-{uuid.uuid4().hex[:8]}@example.com")


@pytest.fixture
def kb_id(client: TestClient, auth_headers: dict[str, str]) -> str:
    """属于 auth_headers 那个用户的一个知识库。"""
    response = client.post(
        "/api/v1/knowledge-bases", json={"name": "测试知识库"}, headers=auth_headers
    )
    return response.json()["id"]
