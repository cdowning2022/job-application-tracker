"""
ORM models.

Two tables:
- Application: the job you're applying to
- TimelineEvent: a history of status changes and notes for each application

The Application has a 'current_status' field for fast queries (no need to join
to find each app's current state), but the full history lives in TimelineEvent.
This is a standard pattern — denormalize the current state, normalize the history.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import Integer, String, DateTime, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class ApplicationStatus(str, Enum):
    """
    The lifecycle stages of a job application.

    Using str as the base class means this enum serializes cleanly to JSON
    (the value is the string, not a number).
    """
    APPLIED = "applied"
    PHONE_SCREEN = "phone_screen"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    GHOSTED = "ghosted"   # no response after a long time — useful category


class Application(Base):
    __tablename__ = "applications"

    id:            Mapped[int]      = mapped_column(Integer, primary_key=True)
    company:       Mapped[str]      = mapped_column(String(200))
    role:          Mapped[str]      = mapped_column(String(200))
    location:      Mapped[str | None] = mapped_column(String(200), nullable=True)
    url:           Mapped[str | None] = mapped_column(String(500), nullable=True)
    salary_range:  Mapped[str | None] = mapped_column(String(100), nullable=True)
    notes:         Mapped[str | None] = mapped_column(Text,        nullable=True)

    current_status: Mapped[ApplicationStatus] = mapped_column(
        SQLEnum(ApplicationStatus),
        default=ApplicationStatus.APPLIED,
    )

    date_applied:  Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    date_updated:  Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )

    # One application has many timeline events
    timeline: Mapped[list["TimelineEvent"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",   # delete events when app is deleted
        order_by="TimelineEvent.date.desc()",  # newest first by default
    )


class TimelineEvent(Base):
    """
    A single event in an application's history.

    Created automatically whenever the status changes (see routes.py), and can
    also be created manually to record things like 'reached out to recruiter'
    or 'submitted take-home assignment'.
    """
    __tablename__ = "timeline_events"

    id:             Mapped[int]      = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int]      = mapped_column(ForeignKey("applications.id"))

    event_type:     Mapped[str]      = mapped_column(String(50))
    # event_type values: "status_change", "note", "interview_scheduled", etc.

    new_status:     Mapped[ApplicationStatus | None] = mapped_column(
        SQLEnum(ApplicationStatus), nullable=True
    )
    note:           Mapped[str | None] = mapped_column(Text, nullable=True)
    date:           Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    application: Mapped["Application"] = relationship(back_populates="timeline")
