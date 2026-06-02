"""
Tests for the job application tracker API.

We use a fresh in-memory SQLite database for each test run, so tests can't
pollute your real job-search data. The dependency override pattern is the
standard FastAPI way to swap dependencies for testing.

Run with:
    python -m pytest -v
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import app
from backend.database import Base, get_db
from backend.models import ApplicationStatus


# ---------- Test fixtures ----------
@pytest.fixture
def client():
    """
    Provide a TestClient with an isolated in-memory database.

    Each test gets a fresh database. StaticPool ensures the same SQLite
    connection is reused across the test client and the dependency override
    (otherwise SQLite's :memory: would give each session its own empty db).
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    # Clean up: remove the override so tests don't leak between runs
    app.dependency_overrides.clear()


def _make_app(client, **overrides) -> dict:
    """Helper: create an application via the API and return the response body."""
    payload = {"company": "TestCo", "role": "Software Engineer"}
    payload.update(overrides)
    r = client.post("/api/applications", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


# ---------- Health ----------
class TestHealth:

    def test_health_ok(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok"}


# ---------- Create ----------
class TestCreate:

    def test_create_minimal(self, client):
        r = client.post("/api/applications", json={
            "company": "Stripe",
            "role": "SWE Intern",
        })
        assert r.status_code == 201
        data = r.json()
        assert data["company"] == "Stripe"
        assert data["role"] == "SWE Intern"
        assert data["current_status"] == "applied"
        assert data["id"] is not None

    def test_create_full(self, client):
        r = client.post("/api/applications", json={
            "company": "Anthropic",
            "role": "AI Engineer",
            "location": "SF, CA",
            "url": "https://example.com/job",
            "salary_range": "$60/hr",
            "notes": "Referred by friend",
        })
        assert r.status_code == 201
        data = r.json()
        assert data["location"] == "SF, CA"
        assert data["notes"] == "Referred by friend"

    def test_create_logs_initial_timeline_event(self, client):
        """Brand-new application should already have one timeline event."""
        created = _make_app(client)
        r = client.get(f"/api/applications/{created['id']}")
        timeline = r.json()["timeline"]
        assert len(timeline) == 1
        assert timeline[0]["event_type"] == "status_change"
        assert timeline[0]["new_status"] == "applied"

    def test_create_rejects_empty_company(self, client):
        r = client.post("/api/applications", json={"company": "", "role": "Engineer"})
        assert r.status_code == 422  # Pydantic validation

    def test_create_rejects_missing_required_fields(self, client):
        r = client.post("/api/applications", json={"company": "OnlyCompany"})
        assert r.status_code == 422


# ---------- Read ----------
class TestRead:

    def test_list_empty(self, client):
        r = client.get("/api/applications")
        assert r.status_code == 200
        assert r.json() == []

    def test_list_returns_all(self, client):
        _make_app(client, company="A")
        _make_app(client, company="B")
        _make_app(client, company="C")
        r = client.get("/api/applications")
        assert len(r.json()) == 3

    def test_list_filtered_by_status(self, client):
        a1 = _make_app(client, company="A")
        _make_app(client, company="B")
        # Move A into interview status
        client.patch(f"/api/applications/{a1['id']}", json={"current_status": "interview"})

        r = client.get("/api/applications?status_filter=interview")
        assert r.status_code == 200
        results = r.json()
        assert len(results) == 1
        assert results[0]["company"] == "A"

    def test_get_one(self, client):
        created = _make_app(client, company="DetailedCo")
        r = client.get(f"/api/applications/{created['id']}")
        assert r.status_code == 200
        assert r.json()["company"] == "DetailedCo"
        # Should include timeline
        assert "timeline" in r.json()

    def test_get_nonexistent_returns_404(self, client):
        r = client.get("/api/applications/9999")
        assert r.status_code == 404
        assert "not found" in r.json()["detail"].lower()


# ---------- Update ----------
class TestUpdate:

    def test_update_simple_field(self, client):
        created = _make_app(client)
        r = client.patch(f"/api/applications/{created['id']}", json={
            "notes": "Updated note",
        })
        assert r.status_code == 200
        assert r.json()["notes"] == "Updated note"

    def test_status_change_creates_timeline_event(self, client):
        """
        The most important test: changing status should auto-log it.
        """
        created = _make_app(client)
        client.patch(f"/api/applications/{created['id']}", json={
            "current_status": "interview",
        })

        # Should now have 2 timeline events: the initial "applied" plus the new "interview"
        r = client.get(f"/api/applications/{created['id']}")
        timeline = r.json()["timeline"]
        assert len(timeline) == 2
        # Newest first (per the ORM order_by)
        assert timeline[0]["new_status"] == "interview"

    def test_unchanged_status_does_not_log_event(self, client):
        """
        Updating other fields without changing status shouldn't add a duplicate event.
        """
        created = _make_app(client)
        client.patch(f"/api/applications/{created['id']}", json={
            "current_status": "applied",   # same as initial
            "notes": "Just updating notes",
        })
        r = client.get(f"/api/applications/{created['id']}")
        assert len(r.json()["timeline"]) == 1  # still just the initial event

    def test_update_nonexistent_returns_404(self, client):
        r = client.patch("/api/applications/9999", json={"notes": "x"})
        assert r.status_code == 404

    def test_partial_update_preserves_other_fields(self, client):
        created = _make_app(client, company="OrigCo", role="OrigRole")
        client.patch(f"/api/applications/{created['id']}", json={"role": "NewRole"})
        r = client.get(f"/api/applications/{created['id']}")
        assert r.json()["company"] == "OrigCo"
        assert r.json()["role"] == "NewRole"


# ---------- Delete ----------
class TestDelete:

    def test_delete_succeeds(self, client):
        created = _make_app(client)
        r = client.delete(f"/api/applications/{created['id']}")
        assert r.status_code == 204

        # Confirm it's gone
        r = client.get(f"/api/applications/{created['id']}")
        assert r.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        r = client.delete("/api/applications/9999")
        assert r.status_code == 404

    def test_delete_cascades_to_timeline(self, client):
        """Deleting an app should clean up its timeline events too."""
        created = _make_app(client)
        # Add a note so there's something to cascade
        client.post(f"/api/applications/{created['id']}/notes", json={
            "event_type": "note", "note": "test",
        })

        r = client.delete(f"/api/applications/{created['id']}")
        assert r.status_code == 204

        # Listing should be empty now
        r = client.get("/api/applications")
        assert r.json() == []


# ---------- Notes / timeline events ----------
class TestNotes:

    def test_add_note(self, client):
        created = _make_app(client)
        r = client.post(f"/api/applications/{created['id']}/notes", json={
            "event_type": "note",
            "note": "Recruiter responded same day",
        })
        assert r.status_code == 201
        assert r.json()["note"] == "Recruiter responded same day"

    def test_note_appears_in_timeline(self, client):
        created = _make_app(client)
        client.post(f"/api/applications/{created['id']}/notes", json={
            "event_type": "note", "note": "First contact",
        })
        r = client.get(f"/api/applications/{created['id']}")
        timeline = r.json()["timeline"]
        # 1 initial event + 1 note = 2
        assert len(timeline) == 2

    def test_note_on_nonexistent_app_returns_404(self, client):
        r = client.post("/api/applications/9999/notes", json={
            "event_type": "note", "note": "x",
        })
        assert r.status_code == 404


# ---------- Dashboard ----------
class TestDashboard:

    def test_dashboard_empty(self, client):
        r = client.get("/api/dashboard")
        assert r.status_code == 200
        data = r.json()
        assert data["total_applications"] == 0
        assert data["active_count"] == 0
        assert data["response_rate"] == 0.0

    def test_dashboard_counts(self, client):
        a1 = _make_app(client, company="A")
        a2 = _make_app(client, company="B")
        _make_app(client, company="C")
        # Move A to interview, B to rejected
        client.patch(f"/api/applications/{a1['id']}", json={"current_status": "interview"})
        client.patch(f"/api/applications/{a2['id']}", json={"current_status": "rejected"})

        r = client.get("/api/dashboard")
        data = r.json()
        assert data["total_applications"] == 3

        # Build a dict to check status counts ignoring order
        counts = {item["status"]: item["count"] for item in data["by_status"]}
        assert counts["applied"] == 1
        assert counts["interview"] == 1
        assert counts["rejected"] == 1

    def test_dashboard_response_rate(self, client):
        # 4 apps, 2 moved past "applied" → 50% response rate
        ids = [_make_app(client, company=f"Co{i}")["id"] for i in range(4)]
        client.patch(f"/api/applications/{ids[0]}", json={"current_status": "phone_screen"})
        client.patch(f"/api/applications/{ids[1]}", json={"current_status": "rejected"})

        r = client.get("/api/dashboard")
        assert r.json()["response_rate"] == 0.5

    def test_dashboard_active_count(self, client):
        # Active = not in (offer, rejected, withdrawn, ghosted)
        ids = [_make_app(client, company=f"Co{i}")["id"] for i in range(3)]
        client.patch(f"/api/applications/{ids[0]}", json={"current_status": "rejected"})
        client.patch(f"/api/applications/{ids[1]}", json={"current_status": "interview"})
        # ids[2] stays "applied" — also active

        r = client.get("/api/dashboard")
        assert r.json()["active_count"] == 2
