"""Error envelope consistency: AppError, LLMError and missing sessions."""

from app.api.deps import get_llm
from app.core.llm import LLMError


class _RaisingLLM:
    """Stub LLM whose JSON stage fails with a chosen LLMError code."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message

    def chat_json(self, *args, **kwargs):
        raise LLMError(self.code, self.message)

    def chat_text(self, *args, **kwargs):
        raise LLMError(self.code, self.message)

    def test_connection(self):
        raise RuntimeError("unused")


def test_missing_api_key_is_400_envelope(client, app):
    app.dependency_overrides[get_llm] = lambda: _RaisingLLM(
        "missing_api_key", "还没有配置 API key，请到设置页填写"
    )
    sid = client.post("/api/sessions").json()["id"]

    response = client.post(f"/api/sessions/{sid}/resume-text", json={"text": "张三"})

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "missing_api_key"
    assert "API key" in body["error"]["message"]


def test_invalid_json_is_502_envelope(client, app):
    app.dependency_overrides[get_llm] = lambda: _RaisingLLM(
        "invalid_json", "模型返回的不是合法 JSON"
    )
    sid = client.post("/api/sessions").json()["id"]

    response = client.post(f"/api/sessions/{sid}/resume-text", json={"text": "张三"})

    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "invalid_json"
    assert body["error"]["message"] == "模型返回的不是合法 JSON"


def test_settings_connection_error_uses_llm_envelope(client, app):
    class _Exploding:
        def test_connection(self):
            raise RuntimeError("connection refused")

    app.dependency_overrides[get_llm] = lambda: _Exploding()

    response = client.post("/api/settings/llm/test")

    assert response.status_code == 502
    body = response.json()
    assert body["error"]["code"] == "llm_request_failed"
    assert body["error"]["message"].startswith("连接模型失败：connection refused")
    assert "base URL / key / 网络" in body["error"]["message"]


def test_missing_session_uses_top_level_envelope(client):
    response = client.get("/api/sessions/does-not-exist")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
