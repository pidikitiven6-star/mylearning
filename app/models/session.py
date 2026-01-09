import uuid
from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base


class Session(Base):
    __tablename__ = "sessions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    citizen_id = Column(
        UUID(as_uuid=True),
        ForeignKey("citizens.id"),
        nullable=False
    )

    # capture the citizen's state at login time (PENDING | ACTIVE | SUSPENDED | REVOKED)
    citizen_state_at_login = Column(String, nullable=True)

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class AdminSession(Base):
    __tablename__ = "admin_sessions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    admin_id = Column(
        UUID(as_uuid=True),
        ForeignKey("admins.id"),
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
