from fastapi import Request, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from app.database import SessionLocal
from app.models.admin import Admin
from app.models.session import AdminSession


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_admin(request: Request, db: Session = Depends(get_db)) -> Admin:
    session_id = request.cookies.get("admin_session_id")
    if not session_id:
        raise HTTPException(status_code=401, detail="Admin not authenticated")

    try:
        sid = uuid.UUID(session_id)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid admin session")

    s = db.query(AdminSession).filter(AdminSession.id == sid).first()
    if not s or s.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Admin session expired")

    admin = db.query(Admin).filter(Admin.id == s.admin_id).first()
    if not admin or not admin.active:
        raise HTTPException(status_code=403, detail="Admin account inactive")

    return admin
