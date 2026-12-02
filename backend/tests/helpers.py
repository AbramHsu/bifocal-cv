from app.models.entities import (
    FactCheckRecord,
    JdAnalysisRecord,
    MatchReportRecord,
    OptimizedResumeRecord,
    ResumeFileRecord,
    SessionRecord,
)

RESUME = {
    "basics": {"name": "张三", "headline": "后端工程师", "email": "", "phone": "", "city": "", "links": []},
    "summary": "五年的后端经验", "skills": [], "projects": [], "education": [],
    "certifications": [], "languages": [], "other": [],
    "experience": [{"company": "A 公司", "title": "工程师", "start": "2020-01",
                    "end": "2023-01", "location": "", "bullets": ["QPS 提升 20%"]}],
}
JD = {"title": "后端工程师", "company": "", "seniority": "", "domain": "",
      "responsibilities": [], "must_have": [], "nice_to_have": [],
      "hard_constraints": [], "keywords": [], "signals": []}
MATCH = {"screening": {"score": 80, "verdict": "high", "subscores": [], "blockers": []},
         "competitiveness": {"score": 70, "verdict": "medium", "subscores": []},
         "summary": "", "matches": [], "gaps": []}


def _db(app):
    return app.state.db.session()


def _ready_session(client, app):
    sid = client.post("/api/sessions").json()["id"]
    db = _db(app)
    db.add(ResumeFileRecord(session_id=sid, original_filename="r.txt", storage_path="",
                            text="张三 QPS 提升 20%", extracted_json=RESUME, parse_status="ok"))
    db.add(JdAnalysisRecord(session_id=sid, raw_text="招后端", analyzed_json=JD))
    db.get(SessionRecord, sid).status = "jd_ready"
    db.commit(); db.close()
    return sid


def _analyzed_session(client, app):
    sid = _ready_session(client, app)
    db = _db(app)
    db.add(MatchReportRecord(session_id=sid, input_revision=0, json=MATCH))
    db.get(SessionRecord, sid).status = "analyzed"
    db.commit(); db.close()
    return sid


def _rewritten_session(client, app, bullets=("QPS 提升 20%",)):
    sid = _analyzed_session(client, app)
    db = _db(app)
    resume = {**RESUME, "experience": [{**RESUME["experience"][0], "bullets": list(bullets)}]}
    db.add(OptimizedResumeRecord(session_id=sid, input_revision=0, version=1,
                                 json={"resume": resume, "change_log": [], "notes": []},
                                 change_log=[]))
    db.get(SessionRecord, sid).status = "rewritten"
    db.commit(); db.close()
    return sid


def _rewritten_with_unsupported(client, app):
    return _rewritten_session(client, app, bullets=("QPS 提升 300%",))


def _checked_session(client, app):
    sid = _rewritten_session(client, app)
    db = _db(app)
    db.add(FactCheckRecord(session_id=sid, input_revision=0, optimized_version=1,
                           json={"claims": [], "summary": {"supported": 1, "derived": 0, "unsupported": 0},
                                 "repaired": False}, repaired=False))
    db.get(SessionRecord, sid).status = "checked"
    db.commit(); db.close()
    return sid
