from datetime import datetime, timezone, timedelta
from typing import Tuple, List, Dict

from sqlalchemy.orm import Session
from app.models.benefit import Benefit
from app.models.citizen import Citizen
from app.models.audit import AuditLog
from app.models.citizen_state_history import CitizenStateHistory
from app.models.document import Document


def calculate_risk(db: Session, citizen: Citizen, benefit_type: str, applied_at: datetime) -> Tuple[int, List[Dict]]:
    """Calculate an explainable risk score and return (score, factors).

    The function intentionally computes the score only based on current DB state
    and the provided application time. This score is stored with the application
    and NOT revalidated later (intentional weakness for testing).
    """
    score = 0
    factors = []

    # Identity Risk (max 25)
    #  - Non-ACTIVE state
    if citizen.state != "ACTIVE":
        score += 15
        factors.append({"name": "identity_state_not_active", "points": 15, "detail": citizen.state})

    #  - Recent identity change (<30 days)
    thirty_days_ago = applied_at - timedelta(days=30)
    recent_changes = db.query(CitizenStateHistory).filter(CitizenStateHistory.citizen_id == citizen.id, CitizenStateHistory.created_at >= thirty_days_ago).count()
    if recent_changes > 0:
        score += 10
        factors.append({"name": "recent_identity_change", "points": 10, "detail": f"{recent_changes} changes"})

    # Application Behavior (max 20)
    seven_days_ago = applied_at - timedelta(days=7)
    recent_same = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.benefit_type == benefit_type, Benefit.applied_at >= seven_days_ago).count()
    if recent_same > 0:
        score += 10
        factors.append({"name": "rapid_reapplication", "points": 10, "detail": f"{recent_same} in 7 days"})

    # same benefit after rejection
    last_same = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.benefit_type == benefit_type).order_by(Benefit.applied_at.desc()).first()
    if last_same and last_same.status == "REJECTED":
        score += 8
        factors.append({"name": "reapply_after_rejection", "points": 8})

    # application outside normal hours (0-5)
    hour = applied_at.astimezone(timezone.utc).hour
    if hour >=0 and hour <=5:
        score += 5
        factors.append({"name": "outside_business_hours", "points": 5, "detail": f"hour={hour}"})

    # Document & Evidence (max 20)
    docs_count = db.query(Document).filter(Document.citizen_id == citizen.id).count()
    if docs_count == 0:
        score += 10
        factors.append({"name": "missing_documents", "points": 10, "detail": "no documents on file"})

    # Historical Behavior (max 20)
    approvals = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.status == "APPROVED").count()
    rejections = db.query(Benefit).filter(Benefit.citizen_id == citizen.id, Benefit.status == "REJECTED").count()
    if approvals > 0:
        score -= 5
        factors.append({"name": "previous_approvals", "points": -5, "detail": f"{approvals}"})
    if rejections > 0:
        score += 5
        factors.append({"name": "previous_rejections", "points": 5, "detail": f"{rejections}"})

    suspensions = db.query(CitizenStateHistory).filter(CitizenStateHistory.citizen_id == citizen.id, CitizenStateHistory.new_state == "SUSPENDED").count()
    if suspensions > 0:
        score += 15
        factors.append({"name": "past_suspensions", "points": 15, "detail": f"{suspensions}"})

    # Administrative & System (max 15)
    # admin overrides in audit log
    overrides = db.query(AuditLog).filter(AuditLog.actor_type == "admin", AuditLog.target_id == citizen.id, AuditLog.action.ilike("%OVERRIDE%")).count()
    if overrides > 0:
        score += 10
        factors.append({"name": "admin_override_history", "points": 10, "detail": f"{overrides}"})

    # background job flagging - not implemented, but if any audit 'BACKGROUND' exists
    background = db.query(AuditLog).filter(AuditLog.action.ilike("%BACKGROUND%"), AuditLog.target_id == citizen.id).count()
    if background > 0:
        score += 5
        factors.append({"name": "background_processed", "points": 5, "detail": f"{background}"})

    # enforce bounds
    if score < 0:
        score = 0
    if score > 100:
        score = 100

    return score, factors
