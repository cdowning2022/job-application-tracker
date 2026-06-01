"""
API routes.

Day 1: GET endpoints (list and detail)
Day 2: will add POST/PATCH/DELETE
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from backend.database import get_db
from backend.models import Application
from backend import schemas

router = APIRouter(prefix="/api", tags=["applications"])


@router.get("/applications", response_model=list[schemas.ApplicationOut])
def list_applications(
    db: Session = Depends(get_db),
    status_filter: str | None = None,
):
    """
    List all applications, newest first.

    Optional ?status_filter=interview to filter by status.
    """
    query = db.query(Application).order_by(Application.date_applied.desc())
    if status_filter:
        query = query.filter(Application.current_status == status_filter)
    return query.all()


@router.get("/applications/{application_id}", response_model=schemas.ApplicationDetail)
def get_application(application_id: int, db: Session = Depends(get_db)):
    """Get a single application with its full timeline history."""
    app = (
        db.query(Application)
        .options(selectinload(Application.timeline))  # eager-load to avoid N+1
        .filter(Application.id == application_id)
        .first()
    )
    if not app:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application {application_id} not found",
        )
    return app


@router.get("/health")
def health_check():
    """Basic liveness check — useful for deployment health probes."""
    return {"status": "ok"}
