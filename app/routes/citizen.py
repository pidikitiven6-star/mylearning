from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.session import get_current_citizen
from app.models.citizen import Citizen

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

from fastapi.templating import Jinja2Templates
templates = Jinja2Templates(directory="app/templates")

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    citizen: Citizen = Depends(get_current_citizen)
):
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "citizen": citizen
        }
    )

@router.get("/profile", response_class=HTMLResponse)
def profile(
    request: Request,
    citizen: Citizen = Depends(get_current_citizen)
):
    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "citizen": citizen
        }
    )

@router.get("/logout")
def logout():
    response = RedirectResponse(url="/auth/login", status_code=302)
    response.delete_cookie("citizen_session_id")
    return response
