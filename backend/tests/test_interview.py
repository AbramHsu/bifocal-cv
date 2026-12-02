"""Interview preparation endpoint: gaps and questions from match + resume."""

from app.api.deps import get_llm
from tests.fake_llm import FakeLLM
from tests.helpers import _checked_session


def test_interview_prep_uses_match_and_optimized(client, app):
    sid = _checked_session(client, app)
    app.dependency_overrides[get_llm] = lambda: FakeLLM({"interview_prep": {
        "priority_gaps": [{"area": "Kubernetes", "why": "JD 必填", "how": "补一个迁移项目"}],
        "likely_questions": [], "capability_plan": [],
    }})
    body = client.post(f"/api/sessions/{sid}/interview-prep").json()
    assert body["interview_prep"]["priority_gaps"][0]["area"] == "Kubernetes"
    assert body["status"] == "prepped"
