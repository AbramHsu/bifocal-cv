from app.api.deps import get_llm
from app.models.entities import MatchReportRecord
from app.services.session_store import get_session
from tests.fake_llm import FakeLLM
from tests.helpers import _analyzed_session


def test_jd_is_analyzed_and_editable(client, app):
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"jd_analyze": {
        "title": "后端工程师", "must_have": [{"id": "m1", "text": "Python", "category": "skill", "basis": "explicit"}],
        "nice_to_have": [], "hard_constraints": [], "responsibilities": [], "keywords": [], "signals": [],
    }})
    sid = client.post("/api/sessions").json()["id"]
    body = client.post(f"/api/sessions/{sid}/jd", json={"text": "招后端"}).json()
    assert body["jd"]["json"]["title"] == "后端工程师"
    payload = body["jd"]["json"]
    payload["must_have"].append({"id": "m2", "text": "Kubernetes", "category": "skill", "basis": "explicit"})
    updated = client.put(f"/api/sessions/{sid}/jd", json=payload).json()
    assert len(updated["jd"]["json"]["must_have"]) == 2


def test_jd_edit_invalidates_report(client, app, db_session):
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"jd_analyze": {
        "title": "后端", "must_have": [], "nice_to_have": [],
        "hard_constraints": [], "responsibilities": [], "keywords": [], "signals": [],
    }})
    sid = client.post("/api/sessions").json()["id"]
    session = get_session(db_session, sid)
    db_session.add(MatchReportRecord(session_id=sid, input_revision=0, json={"x": 1}))
    db_session.commit()
    client.post(f"/api/sessions/{sid}/jd", json={"text": "x"})
    assert client.get(f"/api/sessions/{sid}/report").status_code == 409


def test_context_change_invalidates_report(client, app):
    sid = _analyzed_session(client, app)
    body = client.post(
        f"/api/sessions/{sid}/context", json={"text": "团队用 Kubernetes"}
    ).json()
    assert body["input_revision"] == 1
    assert body["status"] == "context_ready"
    assert body["report"] is None
    assert client.get(f"/api/sessions/{sid}").json()["report"] is None
    assert client.get(f"/api/sessions/{sid}/report").status_code == 409
