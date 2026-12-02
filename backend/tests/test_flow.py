"""One end-to-end backend flow driven by a staged ``FakeLLM``.

The happy path touches every pipeline endpoint in the order the wizard uses
them, starting from a brand-new session. It complements the per-stage tests:
those prove each step in isolation, this one proves the session detail and the
status chain still line up when all the steps run back to back, including the
server-side export gate.

Responses are staged fixture files rather than inline dicts so the exact shape
each stage must satisfy stays reviewable next to the schemas it feeds.
"""

import json
from pathlib import Path

from app.api.deps import get_llm
from tests.fake_llm import FakeLLM

FIXTURES = Path(__file__).parent / "fixtures" / "flow"

RESUME_TEXT = "张三 QPS 提升 20%"
JD_TEXT = "招后端，要求 Python"
CONTEXT_TEXT = "团队用 Kubernetes"

EXPECTED_STAGES = [
    "resume_extract",
    "jd_analyze",
    "match",
    "rewrite",
    "fact_check",
    "interview_prep",
]


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_full_flow_with_fake_llm(client, app):
    fake = FakeLLM(
        {
            "resume_extract": _fixture("resume_extract.json"),
            "jd_analyze": _fixture("jd_analyze.json"),
            "match": _fixture("match.json"),
            "rewrite": _fixture("rewrite.json"),
            "fact_check": _fixture("fact_check.json"),
            "interview_prep": _fixture("interview_prep.json"),
        }
    )
    app.dependency_overrides[get_llm] = lambda: fake

    # 1. A new session starts empty and created.
    created = client.post("/api/sessions")
    assert created.status_code == 200
    sid = created.json()["id"]
    assert created.json()["status"] == "created"
    assert created.json()["resume"] is None

    # 2. Paste the resume: structured by the model, status advances.
    body = client.post(f"/api/sessions/{sid}/resume-text", json={"text": RESUME_TEXT})
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "resume_ready"
    assert detail["resume"]["json"]["basics"]["name"] == "张三"
    assert detail["resume"]["json"]["experience"][0]["bullets"] == ["QPS 提升 20%"]

    # 3. Paste the JD: analysed, status advances.
    body = client.post(f"/api/sessions/{sid}/jd", json={"text": JD_TEXT})
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "jd_ready"
    assert detail["jd"]["json"]["title"] == "后端工程师"
    assert detail["jd"]["json"]["must_have"][0]["text"] == "Python"
    assert detail["jd"]["raw_text"] == JD_TEXT

    # 4. Save optional context: it invalidates downstream artifacts and marks
    #    the session ready for analysis.
    body = client.post(f"/api/sessions/{sid}/context", json={"text": CONTEXT_TEXT})
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "context_ready"
    assert detail["context"]["text"] == CONTEXT_TEXT
    assert detail["report"] is None

    # 5. Analyze: both lens totals are computed server-side from the model's
    #    sub-scores (only hard_constraints and impact_metrics were supplied).
    body = client.post(f"/api/sessions/{sid}/analyze")
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "analyzed"
    assert detail["report"]["screening"]["score"] == 27  # 90 * 30 / 100
    assert detail["report"]["screening"]["verdict"] == "low"
    assert detail["report"]["competitiveness"]["score"] == 18  # 70 * 25 / 100
    assert detail["report"]["gaps"][0]["id"] == "g1"
    assert detail["report"]["gaps"][0]["requirement"] == "Kubernetes"

    # 6. Answer the one gap; this is a supplement, not a new input, so it does
    #    not bump the revision and the report stays current.
    body = client.post(
        f"/api/sessions/{sid}/supplements",
        json={
            "items": [
                {
                    "gap_id": "g1",
                    "answer": "了解 Kubernetes 基本使用",
                    "source": "user",
                    "target": {"type": "existing"},
                    "confirmed_true": True,
                }
            ]
        },
    )
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "supplemented"
    assert [item["gap_id"] for item in detail["supplements"]] == ["g1"]
    assert detail["supplements"][0]["confirmed_true"] is True

    # 7. Rewrite into version 1 of the optimized resume.
    body = client.post(f"/api/sessions/{sid}/rewrite")
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "rewritten"
    assert detail["optimized"]["version"] == 1
    assert detail["optimized"]["resume"]["basics"]["name"] == "张三"
    assert detail["fact_check"] is None

    # 8. Fact check: the summary is recomputed from the kept claims, so the
    #    fixture's stale "supported: 1" cannot disagree with an empty list.
    body = client.post(f"/api/sessions/{sid}/fact-check")
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "checked"
    assert detail["fact_check"]["claims"] == []
    assert detail["fact_check"]["summary"] == {
        "supported": 0,
        "derived": 0,
        "unsupported": 0,
    }
    assert detail["fact_check"]["acknowledged_at"] is None

    # 9. Export only after the check passed; the gate is server-side.
    export = client.get(f"/api/sessions/{sid}/export?format=docx")
    assert export.status_code == 200
    assert export.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    # A DOCX is a ZIP archive, so the body starts with the local-file header.
    assert export.content[:2] == b"PK"

    # 10. Interview prep closes the flow and lands the final status.
    body = client.post(f"/api/sessions/{sid}/interview-prep")
    assert body.status_code == 200
    detail = body.json()
    assert detail["status"] == "prepped"
    assert detail["interview_prep"] == {
        "priority_gaps": [],
        "likely_questions": [],
        "capability_plan": [],
    }

    final = client.get(f"/api/sessions/{sid}").json()
    assert final["status"] == "prepped"
    assert final["optimized"]["version"] == 1
    assert final["fact_check"] is not None
    assert final["interview_prep"] is not None

    # Every stage called the model exactly once; no repair pass was needed
    # because the optimized resume introduced no unsupported claim.
    assert [call["stage"] for call in fake.calls] == EXPECTED_STAGES
