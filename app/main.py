from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from app.database import Base, engine

from app.routes.auth import router as auth_router
from app.routes.citizen import router as citizen_router
from app.routes.benefits import router as benefits_router
from app.routes.documents import router as documents_router
from app.routes.status import router as status_router
from app.routes.admin import router as admin_router
from app.routes.system import router as system_router
from app.routes.api import router as api_router

app = FastAPI(title="Government Citizen Services Portal")
from app.middleware import RequestIDMiddleware

app.add_middleware(RequestIDMiddleware)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
def root():
    return RedirectResponse("/auth/login")


app.include_router(auth_router)
app.include_router(citizen_router)
app.include_router(benefits_router)
app.include_router(documents_router)
app.include_router(status_router)
app.include_router(admin_router)
app.include_router(system_router)
app.include_router(api_router)
