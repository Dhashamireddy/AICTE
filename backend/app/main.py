
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401
from app.config import settings
from app.database import Base, engine
from app.routes import (
    applications,
    chunks,
    fees,
    guidance,
    handbook_selection,
    handbooks,
    health,
    requirements,
)
from app.services.exceptions import ConflictError, NotFoundError


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "AI-based system for simplifying the AICTE approval process. "
        "Academic assistance prototype, not an official AICTE system."
    ),
    version="0.6.0",
    lifespan=lifespan,
)


allowed_origins = {
    origin.strip().rstrip("/")
    for origin in settings.frontend_origin.split(",")
    if origin.strip()
}

# Explicitly allow the deployed frontend.
allowed_origins.update({
    "http://localhost:5173",
    "https://aicte-xjrv.vercel.app",
})

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(allowed_origins),
    allow_methods=["*"],
    allow_headers=["*"],
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
async def not_found_handler(_request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
async def conflict_handler(_request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


app.include_router(health.router, prefix="/api")
app.include_router(handbooks.router, prefix="/api")
app.include_router(applications.router, prefix="/api")
app.include_router(requirements.router, prefix="/api")
app.include_router(guidance.router, prefix="/api")
app.include_router(fees.router, prefix="/api")
app.include_router(handbook_selection.router, prefix="/api")
app.include_router(chunks.router, prefix="/api")
