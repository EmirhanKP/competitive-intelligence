"""Integration tests for Weekly Report API endpoints."""

import uuid
from datetime import datetime, timezone

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.enums import UserRole
from models.user import User
from models.weekly_report import WeeklyReport
from services.auth_service import get_current_user, require_viewer


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _make_viewer() -> User:
    """Create a fake viewer user for dependency overrides."""
    user = User.__new__(User)
    user.id = uuid.uuid4()
    user.entra_id = "viewer-entra-id"
    user.email = "viewer@test.com"
    user.display_name = "Test Viewer"
    user.role = UserRole.VIEWER
    user.is_active = True
    user.last_login = datetime.now(timezone.utc)
    return user


async def _seed_weekly_report(
    db: AsyncSession,
    week_number: int = 6,
    year: int = 2026,
) -> WeeklyReport:
    """Insert a test weekly report."""
    report = WeeklyReport(
        week_number=week_number,
        year=year,
        content={
            "executive_summary": "Test weekly summary",
            "total_signals": 15,
            "red_signals": 5,
            "yellow_signals": 7,
            "green_signals": 3,
            "key_trends": ["M&A activity rising"],
        },
        blob_url="https://blob.example.com/reports/w6-2026.html",
        email_sent=False,
    )
    db.add(report)
    await db.flush()
    return report


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_list_weekly_reports(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/weekly returns 200 with paginated weekly reports."""
    viewer = _make_viewer()
    app.dependency_overrides[require_viewer] = lambda: viewer
    app.dependency_overrides[get_current_user] = lambda: viewer

    await _seed_weekly_report(db_session, week_number=5, year=2026)
    await _seed_weekly_report(db_session, week_number=6, year=2026)

    response = await client.get("/weekly")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 2
    # Newest first
    if len(data["items"]) >= 2:
        assert data["items"][0]["week_number"] >= data["items"][1]["week_number"]


async def test_get_current_weekly(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/weekly/current returns the latest weekly report."""
    viewer = _make_viewer()
    app.dependency_overrides[require_viewer] = lambda: viewer
    app.dependency_overrides[get_current_user] = lambda: viewer

    await _seed_weekly_report(db_session, week_number=4, year=2026)
    await _seed_weekly_report(db_session, week_number=7, year=2026)

    response = await client.get("/weekly/current")

    assert response.status_code == 200
    data = response.json()
    # Should return the latest (week 7)
    assert data["week_number"] == 7
    assert data["year"] == 2026
    assert "content" in data
