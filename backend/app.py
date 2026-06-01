"""
FastAPI application entry point.

Run with:
    uvicorn backend.app:app --reload --port 8000

Then visit:
    http://localhost:8000/docs       — interactive API documentation
    http://localhost:8000/api/applications — list applications
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import Base, engine
from backend.routes import router

# Create database tables on startup if they don't exist.
# This is fine for SQLite. For production you'd use Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Job Application Tracker",
    description="A local tool for tracking job applications during a search.",
    version="0.1.0",
)

# CORS: allow the Vite dev server (port 5173) to call the API.
# In a deployed multi-user version you'd lock this down to specific origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    """Tiny landing page that points new users to the docs."""
    return {
        "name": "Job Application Tracker",
        "docs": "/docs",
        "api": "/api/applications",
    }
