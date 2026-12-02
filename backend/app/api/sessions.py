from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_session_or_404
from app.core.db import get_db
from app.models.entities import SessionRecord
from app.schemas.session import SessionCreate, SessionSummary
from app.services.session_store import (
    clear_all,
    create_session,
    delete_session,
    list_sessions,
    session_detail,
)

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("")
def list_items(db: Session = Depends(get_db)) -> list[dict]:
    return [
        SessionSummary.model_validate(session).model_dump(mode="json")
        for session in list_sessions(db)
    ]


@router.post("")
def create_item(
    payload: SessionCreate | None = None, db: Session = Depends(get_db)
) -> dict:
    session = create_session(db, title=payload.title if payload else "")
    return session_detail(db, session)


@router.get("/{session_id}")
def read_item(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> dict:
    return session_detail(db, session)


@router.delete("/{session_id}", status_code=204)
def delete_item(
    request: Request,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> Response:
    delete_session(db, session.id, settings=request.app.state.settings)
    return Response(status_code=204)


@router.delete("", status_code=204)
def delete_all(request: Request, db: Session = Depends(get_db)) -> Response:
    clear_all(db, settings=request.app.state.settings)
    return Response(status_code=204)
