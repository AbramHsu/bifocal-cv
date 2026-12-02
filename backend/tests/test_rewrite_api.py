"""Supplements, rewrite versioning, and inline optimized-resume edits."""

from app.api.deps import get_llm
from tests.fake_llm import FakeLLM
from tests.helpers import _analyzed_session, _checked_session, _ready_session


def test_new_experience_requires_truth_confirmation(client):
    sid = client.post("/api/sessions").json()["id"]
    payload = {"gap_id": "g1", "answer": "做了支付", "target": {"type": "new_experience", "new_experience": {"company": "A", "title": "B", "start": "2020-01", "end": "2021-01", "bullets": []}}, "confirmed_true": False}
    assert client.post(f"/api/sessions/{sid}/supplements", json={"items": [payload]}).status_code == 422


def test_supplements_replace_previous_round(client, app):
    sid = _ready_session(client, app)
    client.post(f"/api/sessions/{sid}/supplements", json={"items": [{"gap_id": "g1", "answer": "a", "target": {"type": "existing", "ref": "experience[0]"}, "confirmed_true": True}]})
    client.post(f"/api/sessions/{sid}/supplements", json={"items": [{"gap_id": "g2", "answer": "b", "target": {"type": "skill", "ref": None}, "confirmed_true": True}]})
    detail = client.get(f"/api/sessions/{sid}").json()
    assert [s["gap_id"] for s in detail["supplements"]] == ["g2"]


def test_rewrite_increments_version(client, app):
    sid = _analyzed_session(client, app)  # helper: ready + analyze
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"rewrite": {"resume": {}, "change_log": [], "notes": []}})
    first = client.post(f"/api/sessions/{sid}/rewrite").json()["optimized"]["version"]
    second = client.post(f"/api/sessions/{sid}/rewrite").json()["optimized"]["version"]
    assert (first, second) == (1, 2)


def test_rewrite_clears_stale_fact_check(client, app):
    sid = _checked_session(client, app)
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"rewrite": {"resume": {}, "change_log": [], "notes": []}})
    body = client.post(f"/api/sessions/{sid}/rewrite").json()
    assert body["optimized"]["version"] == 2
    assert body["fact_check"] is None


def test_patch_edits_and_invalidates_fact_check(client, app, db_session):
    sid = _checked_session(client, app)
    response = client.patch(f"/api/sessions/{sid}/optimized", json={"path": ["resume", "summary"], "value": "新摘要"})
    assert response.status_code == 200
    assert response.json()["optimized"]["resume"]["summary"] == "新摘要"
    assert client.get(f"/api/sessions/{sid}").json()["fact_check"] is None
