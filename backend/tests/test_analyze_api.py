"""Match analysis endpoint: server-side totals and quote validation."""

from app.api.deps import get_llm
from app.services.scoring import COMPETITIVENESS_WEIGHTS, SCREENING_WEIGHTS
from tests.fake_llm import FakeLLM
from tests.helpers import _ready_session


def test_analyze_computes_scores_server_side(client, app):
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"match": {
        "screening": {"subscores": [{"id": k, "score": 100} for k in SCREENING_WEIGHTS], "blockers": []},
        "competitiveness": {"subscores": [{"id": k, "score": 50} for k in COMPETITIVENESS_WEIGHTS]},
        "matches": [], "gaps": [], "summary": "ok",
    }})
    sid = _ready_session(client, app)  # helper: create + resume-text + jd
    body = client.post(f"/api/sessions/{sid}/analyze").json()
    assert body["report"]["screening"]["score"] == 100
    assert body["report"]["competitiveness"]["score"] == 50
    assert body["status"] == "analyzed"


def test_invalid_resume_quote_is_removed(client, app):
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"match": {
        "screening": {"subscores": [], "blockers": []},
        "competitiveness": {"subscores": []},
        "matches": [{"requirement_id": "m1", "requirement": "Python", "resume_quote": "我精通 Rust", "resume_section": "技能", "strength": "strong", "why": "x"}],
        "gaps": [], "summary": "",
    }})
    sid = _ready_session(client, app)
    body = client.post(f"/api/sessions/{sid}/analyze").json()
    assert body["report"]["matches"] == []
