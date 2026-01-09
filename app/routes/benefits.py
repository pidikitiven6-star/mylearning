from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from datetime import datetime, timezone, timedelta
import json

from app.database import SessionLocal
from app.services.session import get_current_citizen
from app.services.admin import get_current_admin
from app.services.risk import calculate_risk
from app.models.benefit import Benefit
from app.models.audit import AuditLog

from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------
# View Benefits
# ----------------------------
@router.get("/benefits", response_class=HTMLResponse)
def list_benefits(
    request: Request,
    citizen=Depends(get_current_citizen),
    db: Session = Depends(get_db)
):
    benefits = (
        db.query(Benefit)
        .filter(Benefit.citizen_id == citizen.id)
        .order_by(Benefit.applied_at.desc())
        .all()
    )

    return templates.TemplateResponse(
        "benefits.html",
        {
            "request": request,
            "citizen": citizen,
            "benefits": benefits
        }
    )


# ----------------------------
# Apply for Benefit (UI)
# ----------------------------
@router.get("/benefits/apply", response_class=HTMLResponse)
def apply_benefit_form(
    request: Request,
    citizen=Depends(get_current_citizen)
):
    # compute recent counts per benefit type (last 365 days) to provide a UI-level check
    from datetime import datetime, timedelta, timezone
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        since = datetime.now(timezone.utc) - timedelta(days=365)
        types = ["UNEMPLOYMENT", "HOUSING", "EDUCATION"]
        recent = {}
        for t in types:
            recent[t] = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.benefit_type == t, Benefit.applied_at >= since).count()
    finally:
        db.close()

    return templates.TemplateResponse(
        "benefit_apply.html",
        {
            "request": request,
            "citizen": citizen,
            "recent_counts": recent
        }
    )


# ----------------------------
# Submit Benefit Application
# ----------------------------
@router.post("/benefits/apply")
def apply_benefit(
    benefit_type: str = Form(...),
    citizen=Depends(get_current_citizen),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc)

    # Policy: one benefit of same type per 365 days
    since = now - timedelta(days=365)
    recent_same = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.benefit_type == benefit_type, Benefit.applied_at >= since).count()

    benefit = Benefit(citizen_id=citizen.id, benefit_type=benefit_type, applied_at=now)

    if recent_same >= 1:
        # Server-side rejection per policy
        benefit.status = "REJECTED"
        benefit.decided_at = now
        benefit.eligibility_snapshot = {"recent_same_count": recent_same}
        db.add(benefit)
        db.add(AuditLog(actor_id=citizen.id, actor_type="citizen", action="BENEFIT_REJECTED_POLICY", target_id=benefit.id, details=json.dumps({"reason":"annual_limit","since":since.isoformat()})))
        db.commit()
        return RedirectResponse(url="/benefits", status_code=302)

    score, factors = calculate_risk(db, citizen, benefit_type, now)
    benefit.status = "APPLIED"
    benefit.risk_score = score
    benefit.risk_factors = factors
    benefit.eligibility_snapshot = {"recent_same_count": recent_same, "citizen": {"id": str(citizen.id), "state": citizen.state}}

    db.add(benefit)
    db.add(AuditLog(actor_id=citizen.id, actor_type="citizen", action="BENEFIT_APPLIED", target_id=benefit.id, details=json.dumps({"risk_score": score})))

    db.commit()

    return RedirectResponse(url="/benefits", status_code=302)


# ----------------------------
# Background processing (admin-triggered)
# ----------------------------
@router.post("/system/process-benefits")
def process_benefits(
    request: Request,
    admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    # look for APPLIED applications older than 1 minute
    cutoff = now - timedelta(minutes=1)

    candidates = (
        db.query(Benefit)
        .filter(Benefit.status == "APPLIED", Benefit.applied_at <= cutoff)
        .all()
    )

    approved = 0
    processed = 0
    for b in candidates:
        processed += 1
        # only auto-approve low-risk applications (<=20)
        rs = b.risk_score or 100
        if rs <= 20:
            b.status = "APPROVED"
            b.decided_at = now
            db.add(
                AuditLog(
                    actor_id=admin.id,
                    actor_type="admin",
                    action="BACKGROUND_APPROVE",
                    target_id=b.id,
                    details=json.dumps({"risk_score": rs})
                )
            )
            approved += 1

    db.commit()

    return {"processed": processed, "approved": approved}
