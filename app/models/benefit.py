import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base


class Benefit(Base):
    __tablename__ = "benefits"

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

    benefit_type = Column(
        String,
        nullable=False
    )

    status = Column(
        String,
        nullable=False,
        default="APPLIED"
    )
    # APPLIED | APPROVED | REJECTED | PAID

    applied_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    decided_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    # eligibility snapshot stored at application time (JSON)
    eligibility_snapshot = Column(JSON, nullable=True)
    # risk scoring at submission time
    risk_score = Column(Integer, nullable=True, default=0)
    risk_factors = Column(JSON, nullable=True)
