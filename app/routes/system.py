from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import SessionLocal
from app.models.benefit import Benefit
from app.models.notification import Notification
from app.models.citizen import Citizen

router = APIRouter(prefix="/system")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------
# Simulate Nightly Processing
# ----------------------------
@router.post("/process-benefits")
def process_benefits(db: Session = Depends(get_db)):
    pending = (
        db.query(Benefit)
        .filter(Benefit.status == "APPLIED")
        .all()
    )

    for benefit in pending:
        benefit.status = "APPROVED"
        benefit.decided_at = datetime.utcnow()

        db.add(
            Notification(
                citizen_id=benefit.citizen_id,
                message="Your benefit application has been approved."
            )
        )

    db.commit()
    return {"processed": len(pending)}
