"""Fact check, one repair pass, acknowledgment, and the server-side export gate."""

from app.api.deps import get_llm
from tests.fake_llm import FakeLLM
from tests.helpers import _rewritten_with_unsupported


def test_deterministic_issue_blocks_export(client, app):
    sid = _rewritten_with_unsupported(client, app)
    app.dependency_overrides[get_llm] = lambda: FakeLLM({
        "fact_check": {"claims": []},
        "rewrite_repair": {"resume": {"experience": [{"bullets": ["QPS 提升 300%"]}]}, "change_log": [], "notes": []},
    })
    # optimized fixture contains "QPS 提升 300%" while the resume says 20%
    client.post(f"/api/sessions/{sid}/fact-check")
    response = client.get(f"/api/sessions/{sid}/export?format=docx")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "unsupported_claims"


def test_acknowledge_allows_export(client, app):
    sid = _rewritten_with_unsupported(client, app)
    app.dependency_overrides[get_llm] = lambda: FakeLLM({
        "fact_check": {"claims": []},
        "rewrite_repair": {"resume": {"experience": [{"bullets": ["QPS 提升 300%"]}]}, "change_log": [], "notes": []},
    })
    client.post(f"/api/sessions/{sid}/fact-check")
    assert client.post(f"/api/sessions/{sid}/fact-check/acknowledge").status_code == 204
    assert client.get(f"/api/sessions/{sid}/export?format=docx").status_code == 200


def test_repair_runs_once_and_creates_new_version(client, app):
    sid = _rewritten_with_unsupported(client, app)
    app.dependency_overrides[get_llm] = lambda: FakeLLM({
        "fact_check": {"claims": [{"claim": "QPS 提升 300%", "section": "experience", "status": "unsupported", "evidence": "", "note": ""}]},
        "rewrite_repair": {"resume": {}, "change_log": [], "notes": []},
    })
    body = client.post(f"/api/sessions/{sid}/fact-check").json()
    assert body["fact_check"]["repaired"] is True
    assert body["optimized"]["version"] == 2
