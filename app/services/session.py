from fastapi import Request, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from app.database import SessionLocal
from app.models.session import Session as DBSession
from app.models.citizen import Citizen


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_citizen(
    request: Request,
    db: Session = Depends(get_db)
) -> Citizen:
    session_id = request.cookies.get("citizen_session_id")

    if not session_id:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        sid = uuid.UUID(session_id)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid session")

    session = (
        db.query(DBSession)
        .filter(DBSession.id == sid)
        .first()
    )

    if not session or session.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Session expired")

    citizen = db.query(Citizen).filter(Citizen.id == session.citizen_id).first()
    if not citizen:
        raise HTTPException(status_code=401, detail="Invalid session")

    return citizen
