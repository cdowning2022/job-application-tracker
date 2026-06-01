"""
Pydantic models for the API layer.

These are NOT the same as the SQLAlchemy ORM models. ORM models describe the
database; Pydantic models describe the API contract. Keeping them separate
means you can change the database schema without breaking API clients, and
vice versa. (Real-world systems get this wrong constantly.)

Naming convention:
- *Base: shared fields used by both create and response
- *Create: shape of incoming POST/PUT payloads
- *Out: shape of outgoing responses
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.models import ApplicationStatus


# ---------- TimelineEvent ----------
class TimelineEventBase(BaseModel):
    event_type: str = Field(..., examples=["status_change", "note"])
    new_status: Optional[ApplicationStatus] = None
    note: Optional[str] = None


class TimelineEventCreate(TimelineEventBase):
    pass


class TimelineEventOut(TimelineEventBase):
    id: int
    date: datetime
    model_config = ConfigDict(from_attributes=True)   # allows ORM → Pydantic


# ---------- Application ----------
class ApplicationBase(BaseModel):
    company: str = Field(..., min_length=1, max_length=200)
    role:    str = Field(..., min_length=1, max_length=200)
    location:     Optional[str] = None
    url:          Optional[str] = None
    salary_range: Optional[str] = None
    notes:        Optional[str] = None


class ApplicationCreate(ApplicationBase):
    """Shape of POST /applications payload."""
    pass


class ApplicationUpdate(BaseModel):
    """
    Shape of PATCH /applications/{id} payload.

    All fields optional so callers can update only what they want.
    """
    company:      Optional[str] = None
    role:         Optional[str] = None
    location:     Optional[str] = None
    url:          Optional[str] = None
    salary_range: Optional[str] = None
    notes:        Optional[str] = None
    current_status: Optional[ApplicationStatus] = None


class ApplicationOut(ApplicationBase):
    """Shape of GET responses — includes server-generated fields."""
    id: int
    current_status: ApplicationStatus
    date_applied: datetime
    date_updated: datetime
    model_config = ConfigDict(from_attributes=True)


class ApplicationDetail(ApplicationOut):
    """Full detail view with timeline history attached."""
    timeline: list[TimelineEventOut] = []


# ---------- Analytics ----------
class StatusCount(BaseModel):
    status: ApplicationStatus
    count: int


class DashboardStats(BaseModel):
    total_applications: int
    by_status: list[StatusCount]
    response_rate: float       # % of apps that got beyond "applied"
    active_count: int          # apps not in a terminal state
