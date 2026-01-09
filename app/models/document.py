import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    citizen_id = Column(UUID(as_uuid=True), ForeignKey("citizens.id"), nullable=False)

    filename = Column(String, nullable=False)
    path = Column(String, nullable=False)

    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
