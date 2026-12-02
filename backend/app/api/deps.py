from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.services.session_store import get_session


def get_session_or_404(session_id: str, db: Session = Depends(get_db)):
    try:
        return get_session(db, session_id)
    except LookupError:
        raise HTTPException(404, {"error": {"code": "not_found", "message": "会话不存在"}})
