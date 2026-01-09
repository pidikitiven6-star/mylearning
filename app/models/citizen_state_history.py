import uuid
from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base


class CitizenStateHistory(Base):
    __tablename__ = "citizen_state_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    citizen_id = Column(UUID(as_uuid=True), nullable=False)
    previous_state = Column(String, nullable=True)
    new_state = Column(String, nullable=False)
    changed_by = Column(UUID(as_uuid=True), nullable=True)
    reason = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
