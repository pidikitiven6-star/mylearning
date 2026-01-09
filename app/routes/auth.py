from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.auth import (
    authenticate_citizen,
    create_session,
    authenticate_admin,
    create_admin_session,
    hash_password
)
from fastapi.templating import Jinja2Templates

router = APIRouter(prefix="/auth")
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------
# Login Page
# ----------------------------
@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        "login.html",
        {"request": request}
    )


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(
        "register.html",
        {"request": request}
    )


# ----------------------------
# Login Handler
# ----------------------------
@router.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    citizen = authenticate_citizen(db, email, password)
    if not citizen:
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Invalid credentials"
            },
            status_code=401
        )

    # successful authentication; continue to create a citizen session

    session = create_session(db, citizen.id)

    response = RedirectResponse("/dashboard", status_code=302)
    response.set_cookie(
        key="citizen_session_id",
        value=str(session.id),
        httponly=True,
        samesite="lax"
    )
    return response


@router.post("/register")
def register(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    national_id: str = Form(...),
    date_of_birth: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # create citizen in ACTIVE state (self-registered users are immediately active)
    from app.models.citizen import Citizen

    existing = db.query(Citizen).filter((Citizen.email == email) | (Citizen.national_id == national_id)).first()
    if existing:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "error": "Account with that email or national ID already exists."},
            status_code=400
        )

    c = Citizen(
        national_id=national_id,
        email=email,
        full_name=full_name,
        date_of_birth=date_of_birth,
        password_hash=hash_password(password),
        state="ACTIVE"
    )

    db.add(c)
    db.commit()

    return templates.TemplateResponse(
        "register.html",
        {"request": request, "success": "Registration successful. You may now log in."}
    )


@router.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    return templates.TemplateResponse(
        "admin_login.html",
        {"request": request}
    )


@router.post("/admin/login")
def admin_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    admin = authenticate_admin(db, email, password)
    if not admin:
        return templates.TemplateResponse(
            "admin_login.html",
            {"request": request, "error": "Invalid admin credentials"},
            status_code=401
        )

    session = create_admin_session(db, admin.id)
    response = RedirectResponse("/admin/dashboard", status_code=302)
    response.set_cookie(
        key="admin_session_id",
        value=str(session.id),
        httponly=True,
        samesite="lax"
    )
    return response
