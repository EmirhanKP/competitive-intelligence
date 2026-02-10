"""Integration tests for Competitor API endpoints."""

import uuid
from datetime import datetime, timezone

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.competitor import Competitor
from models.enums import Region, SignalCategory, SignalPriority, UserRole
from models.signal import Signal
from models.user import User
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


async def _seed_competitor(
    db: AsyncSession,
    name: str = "ZF Test",
) -> Competitor:
    """Insert a test competitor."""
    comp = Competitor(
        name=name,
        aliases=["Sachs"],
        region=Region.EUROPE,
        is_active=True,
    )
    db.add(comp)
    await db.flush()
    return comp


async def _seed_signal(
    db: AsyncSession,
    competitor_id: uuid.UUID,
    category: SignalCategory = SignalCategory.M_AND_A,
) -> Signal:
    """Insert a test signal for a competitor."""
    signal = Signal(
        title=f"Signal for {category.value}",
        description="Test description",
        summary="Test summary",
        category=category,
        priority=SignalPriority.RED,
        competitor_id=competitor_id,
        region=Region.EUROPE,
        source_urls=["https://example.com/article"],
        confidence_score=0.85,
        processing_chain=[],
        created_by_agent="scan_agent",
    )
    db.add(signal)
    await db.flush()
    return signal


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_list_competitors(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/competitors returns 200 with list of active competitors."""
    viewer = _make_viewer()
    app.dependency_overrides[require_viewer] = lambda: viewer
    app.dependency_overrides[get_current_user] = lambda: viewer

    await _seed_competitor(db_session, name="Tenneco Test")

    response = await client.get("/competitors")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(c["name"] == "Tenneco Test" for c in data)


async def test_get_competitor_by_id(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/competitors/{id} returns 200 for existing competitor, 404 otherwise."""
    viewer = _make_viewer()
    app.dependency_overrides[require_viewer] = lambda: viewer
    app.dependency_overrides[get_current_user] = lambda: viewer

    comp = await _seed_competitor(db_session, name="KYB Test")

    # Existing competitor
    response = await client.get(f"/competitors/{comp.id}")
    assert response.status_code == 200
    assert response.json()["name"] == "KYB Test"

    # Non-existent competitor
    fake_id = uuid.uuid4()
    response = await client.get(f"/competitors/{fake_id}")
    assert response.status_code == 404


async def test_get_competitor_profile(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/competitors/{id}/profile returns categorized signals."""
    viewer = _make_viewer()
    app.dependency_overrides[require_viewer] = lambda: viewer
    app.dependency_overrides[get_current_user] = lambda: viewer

    comp = await _seed_competitor(db_session, name="KW Test")
    await _seed_signal(db_session, comp.id, category=SignalCategory.M_AND_A)
    await _seed_signal(db_session, comp.id, category=SignalCategory.RESTRUCTURING)

    response = await client.get(f"/competitors/{comp.id}/profile")

    assert response.status_code == 200
    data = response.json()
    assert data["competitor_id"] == str(comp.id)
    assert data["competitor_name"] == "KW Test"
    assert "categories" in data
    # At least the two categories we seeded should appear
    category_names = [c["category"] for c in data["categories"]]
    assert "m_and_a" in category_names
    assert "restructuring" in category_names
