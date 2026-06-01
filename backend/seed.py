"""
Populate the database with sample applications.

Useful for two things:
1. Demos — anyone cloning the repo can see the app with data immediately
2. Frontend development — having realistic data on hand while building the UI

Run with:
    python -m backend.seed

This is destructive: it wipes existing data first. Don't run it on your real
job-search database.
"""

from datetime import datetime, timedelta

from backend.database import Base, SessionLocal, engine
from backend.models import Application, ApplicationStatus, TimelineEvent


SAMPLE_DATA = [
    {
        "company": "Stripe",
        "role": "Software Engineering Intern",
        "location": "Seattle, WA (Remote-friendly)",
        "url": "https://stripe.com/jobs",
        "salary_range": "$50/hr",
        "current_status": ApplicationStatus.INTERVIEW,
        "days_ago": 14,
        "timeline": [
            (12, "status_change", ApplicationStatus.PHONE_SCREEN, "Recruiter reached out via LinkedIn"),
            (7,  "status_change", ApplicationStatus.INTERVIEW,    "Passed phone screen, scheduled for technical"),
            (3,  "note",          None, "Studying systems design, expecting OOD round"),
        ],
    },
    {
        "company": "Anthropic",
        "role": "AI Safety Engineer Intern",
        "location": "San Francisco, CA",
        "url": "https://anthropic.com/jobs",
        "salary_range": "Not disclosed",
        "current_status": ApplicationStatus.APPLIED,
        "days_ago": 5,
        "timeline": [
            (5, "note", None, "Tailored resume to mention phishing detector project"),
        ],
    },
    {
        "company": "Datadog",
        "role": "Associate Software Engineer",
        "location": "New York, NY",
        "url": "https://datadog.com/careers",
        "current_status": ApplicationStatus.REJECTED,
        "days_ago": 21,
        "timeline": [
            (18, "status_change", ApplicationStatus.PHONE_SCREEN, "Initial call with recruiter"),
            (10, "status_change", ApplicationStatus.REJECTED, "Position closed before next round"),
        ],
    },
    {
        "company": "GitHub",
        "role": "Security Engineering Intern",
        "location": "Remote",
        "url": "https://github.com/about/careers",
        "salary_range": "$45-55/hr",
        "current_status": ApplicationStatus.OFFER,
        "days_ago": 35,
        "timeline": [
            (30, "status_change", ApplicationStatus.PHONE_SCREEN, "Recruiter screen"),
            (22, "status_change", ApplicationStatus.INTERVIEW,    "Technical: live code review + system design"),
            (12, "status_change", ApplicationStatus.OFFER,        "Offer received, deciding by Friday"),
        ],
    },
    {
        "company": "Palantir",
        "role": "Forward Deployed Engineer Intern",
        "location": "Denver, CO",
        "current_status": ApplicationStatus.GHOSTED,
        "days_ago": 60,
        "timeline": [],
    },
    {
        "company": "Cloudflare",
        "role": "Engineering Intern",
        "location": "Austin, TX (Hybrid)",
        "url": "https://cloudflare.com/careers",
        "current_status": ApplicationStatus.WITHDRAWN,
        "days_ago": 28,
        "timeline": [
            (20, "note", None, "Withdrew — accepted a different opportunity for first round"),
        ],
    },
]


def seed():
    print("Resetting database...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    now = datetime.now()

    try:
        for entry in SAMPLE_DATA:
            app = Application(
                company=entry["company"],
                role=entry["role"],
                location=entry.get("location"),
                url=entry.get("url"),
                salary_range=entry.get("salary_range"),
                current_status=entry["current_status"],
                date_applied=now - timedelta(days=entry["days_ago"]),
            )
            db.add(app)
            db.flush()  # populate app.id without committing yet

            for days_ago, event_type, new_status, note in entry["timeline"]:
                db.add(TimelineEvent(
                    application_id=app.id,
                    event_type=event_type,
                    new_status=new_status,
                    note=note,
                    date=now - timedelta(days=days_ago),
                ))

        db.commit()
        print(f"Inserted {len(SAMPLE_DATA)} sample applications.")
        print("Run `uvicorn backend.app:app --reload` and visit http://localhost:8000/docs")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
