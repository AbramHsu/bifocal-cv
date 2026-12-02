from app.api.deps import get_llm
from app.models.entities import LlmConfigRecord
from app.services.llm_config import resolve_llm_config
from tests.fake_llm import FakeLLM


def test_key_is_masked_and_never_returned(client):
    client.put("/api/settings/llm", json={"base_url": "http://x", "api_key": "sk-secret", "model": "m", "temperature": 0.1})
    body = client.get("/api/settings/llm").json()
    assert body["api_key_set"] is True
    assert "sk-secret" not in str(body)
    assert body["api_key_masked"].endswith("cret")


def test_test_connection_uses_injected_client(client, app):
    app.dependency_overrides[get_llm] = lambda: FakeLLM({})
    response = client.post("/api/settings/llm/test")
    assert response.json() == {"ok": True, "model": "fake-model", "latency_ms": 1}


def test_db_config_overrides_env(db_session, monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "env-model")
    db_session.add(LlmConfigRecord(id=1, base_url="http://db", api_key="k", model="db-model", temperature=0.1))
    db_session.commit()
    assert resolve_llm_config(db_session).model == "db-model"
