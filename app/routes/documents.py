import os
import uuid
from fastapi import APIRouter, Depends, Request, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.session import get_current_citizen
from app.models.document import Document
from app.models.audit import AuditLog

from fastapi.templating import Jinja2Templates

UPLOAD_DIR = "uploads"

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------
# List Documents
# ----------------------------
@router.get("/documents", response_class=HTMLResponse)
def list_documents(
    request: Request,
    citizen=Depends(get_current_citizen),
    db: Session = Depends(get_db)
):
    docs = (
        db.query(Document)
        .filter(Document.citizen_id == citizen.id)
        .all()
    )

    return templates.TemplateResponse(
        "documents.html",
        {
            "request": request,
            "citizen": citizen,
            "documents": docs
        }
    )


# ----------------------------
# Upload Form
# ----------------------------
@router.get("/documents/upload", response_class=HTMLResponse)
def upload_form(
    request: Request,
    citizen=Depends(get_current_citizen)
):
    return templates.TemplateResponse(
        "document_upload.html",
        {
            "request": request,
            "citizen": citizen
        }
    )


# ----------------------------
# Upload Handler
# ----------------------------
@router.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    citizen=Depends(get_current_citizen),
    db: Session = Depends(get_db)
):
    ext = os.path.splitext(file.filename)[1]
    stored_name = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as f:
        f.write(file.file.read())

    document = Document(
        citizen_id=citizen.id,
        filename=file.filename,
        path=file_path
    )

    db.add(document)

    db.add(
        AuditLog(
            actor_id=citizen.id,
            actor_type="citizen",
            action="DOCUMENT_UPLOADED",
            target_id=document.id
        )
    )

    db.commit()

    return RedirectResponse("/documents", status_code=302)


# ----------------------------
# Download Document
# ----------------------------
@router.get("/documents/{doc_id}")
def download_document(
    doc_id: str,
    citizen=Depends(get_current_citizen),
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(Document.id == doc_id).first()

    if not document:
        return RedirectResponse("/documents", status_code=302)

    # ⚠️ TRUST ASSUMPTION (INTENTIONAL)
    # If user is authenticated, we trust access to document
    return FileResponse(
        document.path,
        filename=document.filename
    )
