import uuid
from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    actor_id = Column(
        UUID(as_uuid=True),
        nullable=False
    )

    actor_type = Column(
        String,
        nullable=False
    )
    # citizen | admin | system

    action = Column(
        String,
        nullable=False
    )

    target_id = Column(
        UUID(as_uuid=True),
        nullable=True
    )

    reason = Column(String, nullable=True)
    timestamp = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
