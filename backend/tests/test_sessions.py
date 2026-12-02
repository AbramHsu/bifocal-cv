from app.models.entities import MatchReportRecord
from app.services.session_store import (
    SessionStatus,
    create_session,
    get_session,
    invalidate_downstream,
    set_status,
)


def test_create_list_delete(client):
    created = client.post("/api/sessions").json()
    assert created["status"] == "created"
    listed = client.get("/api/sessions").json()
    assert [s["id"] for s in listed] == [created["id"]]
    assert client.delete(f"/api/sessions/{created['id']}").status_code == 204
    assert client.get("/api/sessions").json() == []


def test_delete_removes_upload_dir(client, app, tmp_path):
    sid = client.post("/api/sessions").json()["id"]
    upload_dir = tmp_path / "uploads" / sid
    upload_dir.mkdir(parents=True)
    (upload_dir / "a.txt").write_text("x", encoding="utf-8")
    client.delete(f"/api/sessions/{sid}")
    assert not upload_dir.exists()


def test_invalidate_bumps_revision_and_resets_status(db_session):
    session = create_session(db_session)
    set_status(db_session, session, SessionStatus.analyzed)
    session.input_revision = 3
    invalidate_downstream(db_session, session)
    assert session.input_revision == 4
    assert session.status == SessionStatus.created


def test_stale_report_is_not_returned(client, db_session):
    sid = client.post("/api/sessions").json()["id"]
    session = get_session(db_session, sid)
    db_session.add(MatchReportRecord(session_id=sid, input_revision=0, json={"x": 1}))
    db_session.commit()
    session.input_revision = 1
    db_session.commit()
    detail = client.get(f"/api/sessions/{sid}").json()
    assert detail["report"] is None
