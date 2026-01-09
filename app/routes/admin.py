from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import SessionLocal
from app.services.admin import get_current_admin
from app.models.benefit import Benefit
from app.models.citizen import Citizen
from app.models.audit import AuditLog

from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/admin")
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------
# Admin Dashboard
# ----------------------------
@router.get("/dashboard", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    admin=Depends(get_current_admin)
):
    return templates.TemplateResponse(
        "admin_dashboard.html",
        {"request": request, "admin": admin}
    )


@router.get("/citizens", response_class=HTMLResponse)
def list_citizens(
    request: Request,
    admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    # show pending and recent citizens for admin review
    citizens = db.query(Citizen).order_by(Citizen.created_at.desc()).all()
    return templates.TemplateResponse(
        "admin_citizens.html",
        {"request": request, "admin": admin, "citizens": citizens}
    )


@router.post("/citizens/decide")
def decide_citizen(
    citizen_id: str = Form(...),
    action: str = Form(...),
    reason: str = Form(None),
    admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    c = db.query(Citizen).filter(Citizen.id == citizen_id).first()
    if not c:
        return RedirectResponse("/admin/citizens", status_code=302)
    previous = c.state

    if action == "activate":
        c.state = "ACTIVE"
    elif action == "suspend":
        c.state = "SUSPENDED"

    # record state change history
    from app.models.citizen_state_history import CitizenStateHistory

    history = CitizenStateHistory(
        citizen_id=c.id,
        previous_state=previous,
        new_state=c.state,
        changed_by=admin.id,
        reason=reason
    )

    db.add(history)

    db.add(
        AuditLog(
            actor_id=admin.id,
            actor_type="admin",
            action=f"CITIZEN_{action.upper()}",
            target_id=c.id,
            reason=reason
        )
    )

    db.add(c)
    db.commit()
    return RedirectResponse("/admin/citizens", status_code=302)


@router.get('/logout')
def admin_logout():
    resp = RedirectResponse(url='/auth/admin/login', status_code=302)
    resp.delete_cookie('admin_session_id')
    return resp


# ----------------------------
# View All Benefit Applications
# ----------------------------
@router.get("/benefits", response_class=HTMLResponse)
def review_benefits(
    request: Request,
    admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    benefits = (
        db.query(Benefit, Citizen)
        .join(Citizen, Benefit.citizen_id == Citizen.id)
        .order_by(Benefit.applied_at.desc())
        .all()
    )

    return templates.TemplateResponse(
        "admin_benefits.html",
        {
            "request": request,
            "admin": admin,
            "benefits": benefits
        }
    )


# ----------------------------
# Approve / Reject Benefit
# ----------------------------
@router.post("/benefits/decide")
def decide_benefit(
    benefit_id: str = Form(...),
    decision: str = Form(...),
    admin=Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    benefit = db.query(Benefit).filter(Benefit.id == benefit_id).first()
    if not benefit:
        return RedirectResponse("/admin/benefits", status_code=302)

    benefit.status = decision
    benefit.decided_at = datetime.utcnow()

    db.add(
        AuditLog(
            actor_id=admin.id,
            actor_type="admin",
            action=f"BENEFIT_{decision}",
            target_id=benefit.id
        )
    )

    db.commit()

    return RedirectResponse("/admin/benefits", status_code=302)


@router.get("/logout")
def admin_logout():
    response = RedirectResponse(url="/auth/admin/login", status_code=302)
    response.delete_cookie("admin_session_id")
    return response
