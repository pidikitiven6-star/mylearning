from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
import uuid
from sqlalchemy.orm import Session

from app.models.session import Session as UserSession
from app.models.citizen import Citizen
from app.models.admin import Admin
from app.models.session import AdminSession

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SESSION_DURATION_HOURS = 8  # realistic gov session

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)

def create_session(db: Session, citizen_id):
    expires = datetime.now(timezone.utc) + timedelta(hours=SESSION_DURATION_HOURS)

    # capture citizen state at login time for later testing of state/session drift
    citizen = db.query(Citizen).filter(Citizen.id == citizen_id).first()
    state_at_login = citizen.state if citizen else None

    session = UserSession(
        id=uuid.uuid4(),
        citizen_id=citizen_id,
        expires_at=expires,
        citizen_state_at_login=state_at_login
    )

    db.add(session)
    db.commit()
    return session


ADMIN_SESSION_HOURS = 2  # shorter admin sessions

def create_admin_session(db: Session, admin_id):
    expires = datetime.now(timezone.utc) + timedelta(hours=ADMIN_SESSION_HOURS)

    session = AdminSession(
        id=uuid.uuid4(),
        admin_id=admin_id,
        expires_at=expires
    )

    db.add(session)
    db.commit()
    return session

def delete_session(db: Session, session_id):
    db.query(UserSession).filter(UserSession.id == session_id).delete()
    db.commit()

def authenticate_citizen(db: Session, email: str, password: str):
    """Lookup citizen by email and verify password. Returns Citizen or None."""
    citizen = db.query(Citizen).filter(Citizen.email == email).first()
    if not citizen:
        return None

    if verify_password(password, citizen.password_hash):
        return citizen

    return None


def authenticate_admin(db: Session, email: str, password: str):
    admin = db.query(Admin).filter(Admin.email == email).first()
    if not admin or not admin.active:
        return None

    if verify_password(password, admin.password_hash):
        return admin

    return None
