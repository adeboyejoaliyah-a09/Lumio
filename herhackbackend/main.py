"""Main application entry point"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from app.database import Base, engine
from app.routers import auth, learning, students
from app.config import settings

from app.models.student import User  # noqa: F401
from app.models.topic import Topic, Concept  # noqa: F401
from app.models.learning import Question, Session, Attempt  # noqa: F401

# Create tables
Base.metadata.create_all(bind=engine)

# Create app
app = FastAPI(
    title="Lumio Adaptive Learning",
    version="0.0.1"
)

# CORS
allowed_origins = [
    origin.strip()
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip()
]
if not allowed_origins:
    raise ValueError("CORS_ORIGINS must contain at least one allowed origin")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(learning.router)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

@app.get("/api/v1/health")
async def api_health():
    return {"status": "ok", "service": "lumio-api"}

@app.get("/")
async def root():
    return {"message": "Lumio API Running", "docs": "/docs"}