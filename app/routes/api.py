from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta

from app.database import SessionLocal
from app.services.session import get_current_citizen
from app.services.idempotency import reserve_key, exists_key
from app.models.benefit import Benefit
from app.models.idempotency import IdempotencyKey
from app.models.audit import AuditLog

router = APIRouter(prefix="/api")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/citizen/benefits/apply")
async def api_apply_benefit(request: Request, citizen=Depends(get_current_citizen), db: Session = Depends(get_db)):
    data = await request.json()
    benefit_type = data.get("benefit_type")
    if not benefit_type:
        raise HTTPException(400, "benefit_type required")

    # Idempotency: require client to provide Idempotency-Key header
    idem = request.headers.get("Idempotency-Key")
    if idem:
        if exists_key(db, idem):
            return JSONResponse({"status": "duplicate", "message": "Idempotent request already processed"})
        reserve_key(db, idem, owner_id=str(citizen.id), endpoint="/api/citizen/benefits/apply", request_id=request.state.request_id)

    # Simple business rule snapshot: count previous same-type in last 365 days
    since = datetime.now(timezone.utc) - timedelta(days=365)
    recent = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.benefit_type == benefit_type, Benefit.applied_at >= since).count()

    # eligibility snapshot (minimal)
    snapshot = {
        "citizen_id": str(citizen.id),
        "benefit_type": benefit_type,
        "recent_same_type_last_year": recent,
        "applied_at": datetime.now(timezone.utc).isoformat()
    }

    b = Benefit(
        citizen_id=citizen.id,
        benefit_type=benefit_type,
        status="APPLIED",
        eligibility_snapshot=snapshot
    )
    db.add(b)

    db.add(
        AuditLog(
            actor_id=citizen.id,
            actor_type="citizen",
            action="BENEFIT_APPLIED_API",
            target_id=b.id,
            reason=None
        )
    )

    db.commit()

    return JSONResponse({"status": "ok", "benefit_id": str(b.id), "recent_same_type_last_year": recent})

