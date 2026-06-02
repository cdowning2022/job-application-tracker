"""
API routes for the job application tracker.

Endpoints:
    GET    /api/applications              List all (with optional status filter)
    POST   /api/applications              Create a new application
    GET    /api/applications/{id}         Get one with full timeline
    PATCH  /api/applications/{id}         Update fields; status changes auto-log
    DELETE /api/applications/{id}         Delete an application
    POST   /api/applications/{id}/notes   Add a manual timeline note
    GET    /api/dashboard                 Aggregate stats for the dashboard
    GET    /api/health                    Liveness check

The big idea: status changes are special. When PATCH updates current_status,
we automatically create a TimelineEvent recording the change. The frontend
never needs to manually log status changes — it just updates the status, and
the history takes care of itself.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from backend.database import get_db
from backend.models import Application, TimelineEvent, ApplicationStatus
from backend import schemas

router = APIRouter(prefix="/api", tags=["applications"])


# ---------- Helpers ----------
def _get_app_or_404(db: Session, application_id: int) -> Application:
    """Fetch an application or raise 404. Centralized so all routes 404 consistently."""
    app = (
        db.query(Application)
        .options(selectinload(Application.timeline))
        .filter(Application.id == application_id)
        .first()
    )
    if not app:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application {application_id} not found",
        )
    return app


# ---------- Read ----------
@router.get("/applications", response_model=list[schemas.ApplicationOut])
def list_applications(
    db: Session = Depends(get_db),
    status_filter: str | None = None,
):
    """List all applications, newest first. Optional ?status_filter=interview."""
    query = db.query(Application).order_by(Application.date_applied.desc())
    if status_filter:
        query = query.filter(Application.current_status == status_filter)
    return query.all()


@router.get("/applications/{application_id}", response_model=schemas.ApplicationDetail)
def get_application(application_id: int, db: Session = Depends(get_db)):
    """Get a single application with its full timeline history."""
    return _get_app_or_404(db, application_id)


# ---------- Create ----------
@router.post(
    "/applications",
    response_model=schemas.ApplicationDetail,
    status_code=status.HTTP_201_CREATED,
)
def create_application(
    payload: schemas.ApplicationCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new application.

    A timeline event recording the initial "applied" status is created
    automatically — so even a brand-new application has a history.
    """
    new_app = Application(**payload.model_dump())
    db.add(new_app)
    db.flush()  # populate new_app.id before creating the timeline event

    initial_event = TimelineEvent(
        application_id=new_app.id,
        event_type="status_change",
        new_status=ApplicationStatus.APPLIED,
        note="Application submitted",
    )
    db.add(initial_event)
    db.commit()
    db.refresh(new_app)
    return new_app


# ---------- Update ----------
@router.patch(
    "/applications/{application_id}",
    response_model=schemas.ApplicationDetail,
)
def update_application(
    application_id: int,
    payload: schemas.ApplicationUpdate,
    db: Session = Depends(get_db),
):
    """
    Update one or more fields on an application.

    If `current_status` is included AND different from the existing status,
    a TimelineEvent is automatically created so the history is preserved.
    """
    app = _get_app_or_404(db, application_id)

    # Only apply fields the caller actually provided (PATCH semantics).
    # exclude_unset=True is the Pydantic way to get "only the fields that
    # were in the request body" rather than "all fields including defaults".
    updates = payload.model_dump(exclude_unset=True)

    status_changed = (
        "current_status" in updates
        and updates["current_status"] != app.current_status
    )
    new_status_value = updates.get("current_status") if status_changed else None

    for field, value in updates.items():
        setattr(app, field, value)

    if status_changed:
        db.add(TimelineEvent(
            application_id=app.id,
            event_type="status_change",
            new_status=new_status_value,
            note=f"Status changed to {new_status_value.value}",
        ))

    db.commit()
    db.refresh(app)
    return app


# ---------- Delete ----------
@router.delete("/applications/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(application_id: int, db: Session = Depends(get_db)):
    """
    Delete an application and all its timeline events.

    Cascade is configured on the relationship in models.py, so the timeline
    events get cleaned up automatically.
    """
    app = _get_app_or_404(db, application_id)
    db.delete(app)
    db.commit()
    return None  # 204 No Content


# ---------- Timeline notes ----------
@router.post(
    "/applications/{application_id}/notes",
    response_model=schemas.TimelineEventOut,
    status_code=status.HTTP_201_CREATED,
)
def add_note(
    application_id: int,
    payload: schemas.TimelineEventCreate,
    db: Session = Depends(get_db),
):
    """
    Manually add a timeline event (note, reminder, etc.).

    Useful for things like "recruiter mentioned the team is hiring 2 people"
    that aren't tied to a status change.
    """
    _get_app_or_404(db, application_id)  # validate it exists

    event = TimelineEvent(
        application_id=application_id,
        event_type=payload.event_type,
        new_status=payload.new_status,
        note=payload.note,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


# ---------- Analytics ----------
TERMINAL_STATUSES = {
    ApplicationStatus.OFFER,
    ApplicationStatus.REJECTED,
    ApplicationStatus.WITHDRAWN,
    ApplicationStatus.GHOSTED,
}


@router.get("/dashboard", response_model=schemas.DashboardStats)
def dashboard(db: Session = Depends(get_db)):
    """
    Aggregate stats for the dashboard view.

    Returns:
        - total count
        - breakdown by status
        - response rate (apps that got beyond 'applied')
        - active count (apps not yet in a terminal state)
    """
    all_apps = db.query(Application).all()
    total = len(all_apps)

    # Count by status
    counts: dict[ApplicationStatus, int] = {}
    for app in all_apps:
        counts[app.current_status] = counts.get(app.current_status, 0) + 1
    by_status = [
        schemas.StatusCount(status=s, count=c)
        for s, c in counts.items()
    ]

    # Response rate: anything past "applied" counts as a response (positive or not)
    responses = sum(1 for app in all_apps if app.current_status != ApplicationStatus.APPLIED)
    response_rate = (responses / total) if total > 0 else 0.0

    # Active = not in a terminal status
    active = sum(1 for app in all_apps if app.current_status not in TERMINAL_STATUSES)

    return schemas.DashboardStats(
        total_applications=total,
        by_status=by_status,
        response_rate=round(response_rate, 3),
        active_count=active,
    )


# ---------- Health ----------
@router.get("/health")
def health_check():
    """Basic liveness check — useful for deployment health probes."""
    return {"status": "ok"}