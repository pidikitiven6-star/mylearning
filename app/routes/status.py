from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.session import get_current_citizen
from app.models.benefit import Benefit
from app.models.notification import Notification

from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/status", response_class=HTMLResponse)
def application_status(
    request: Request,
    citizen=Depends(get_current_citizen),
    db: Session = Depends(get_db)
):
    benefits = (
        db.query(Benefit)
        .filter(Benefit.citizen_id == citizen.id)
        .all()
    )

    notifications = (
        db.query(Notification)
        .filter(Notification.citizen_id == citizen.id)
        .order_by(Notification.created_at.desc())
        .all()
    )

    return templates.TemplateResponse(
        "status.html",
        {
            "request": request,
            "citizen": citizen,
            "benefits": benefits,
            "notifications": notifications
        }
    )
