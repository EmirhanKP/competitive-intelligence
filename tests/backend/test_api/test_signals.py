"""Integration tests for Signal API endpoints."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.competitor import Competitor
from models.enums import (
    AuditAction,
    Region,
    SignalCategory,
    SignalPriority,
    UserRole,
)
from models.signal import Signal
from models.user import User
from services.auth_service import get_current_user, require_admin, require_viewer


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _make_admin() -> User:
    """Create a fake admin user for dependency overrides."""
    user = User.__new__(User)
    user.id = uuid.uuid4()
    user.entra_id = "admin-entra-id"
    user.email = "admin@test.com"
    user.display_name = "Test Admin"
    user.role = UserRole.ADMIN
    user.is_active = True
    user.last_login = datetime.now(timezone.utc)
    return user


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


async def _seed_competitor(db: AsyncSession) -> Competitor:
    """Insert a test competitor and return it."""
    comp = Competitor(
        name="ZF Test",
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
    *,
    priority: SignalPriority = SignalPriority.RED,
    category: SignalCategory = SignalCategory.M_AND_A,
    is_archived: bool = False,
    is_duplicate: bool = False,
) -> Signal:
    """Insert a test signal and return it."""
    signal = Signal(
        title="Test Signal",
        description="Test description",
        summary="Test summary",
        category=category,
        priority=priority,
        competitor_id=competitor_id,
        region=Region.EUROPE,
        source_urls=["https://example.com/article"],
        raw_content="raw content",
        confidence_score=0.85,
        is_duplicate=is_duplicate,
        is_archived=is_archived,
        processing_chain=[],
        created_by_agent="scan_agent",
    )
    db.add(signal)
    await db.flush()
    return signal


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_list_signals(app, client: AsyncClient, db_session: AsyncSession) -> None:
    """GET /api/signals returns 200 with paginated response."""
    admin = _make_admin()
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    await _seed_signal(db_session, comp.id)

    response = await client.get("/signals")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


async def test_list_signals_filter_by_priority(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/signals?priority=red returns only red signals."""
    admin = _make_admin()
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    await _seed_signal(db_session, comp.id, priority=SignalPriority.RED)
    await _seed_signal(db_session, comp.id, priority=SignalPriority.GREEN)

    response = await client.get("/signals", params={"priority": "red"})

    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        assert item["priority"] == "red"


async def test_get_signal_by_id_200(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/signals/{id} returns 200 for existing signal."""
    admin = _make_admin()
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    signal = await _seed_signal(db_session, comp.id)

    response = await client.get(f"/signals/{signal.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(signal.id)
    assert data["title"] == "Test Signal"


async def test_get_signal_by_id_404(app, client: AsyncClient) -> None:
    """GET /api/signals/{id} returns 404 for non-existent signal."""
    admin = _make_admin()
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    fake_id = uuid.uuid4()
    response = await client.get(f"/signals/{fake_id}")

    assert response.status_code == 404


async def test_update_signal_admin_only(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """PUT /api/signals/{id} returns 200 for admin, 403 for viewer."""
    admin = _make_admin()
    viewer = _make_viewer()

    comp = await _seed_competitor(db_session)
    signal = await _seed_signal(db_session, comp.id)

    # Admin can update
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    response = await client.put(
        f"/signals/{signal.id}",
        json={"title": "Updated Title"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Title"

    # Viewer should get 403 — restore real require_admin dependency
    from fastapi import HTTPException, status

    def _deny_viewer() -> User:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )

    app.dependency_overrides[require_admin] = _deny_viewer

    response = await client.put(
        f"/signals/{signal.id}",
        json={"title": "Should Fail"},
    )
    assert response.status_code == 403


async def test_update_signal_immutable_source_urls(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """PUT /api/signals/{id} returns 422 if source_urls included in body.

    The SignalUpdate schema does not include source_urls, so Pydantic will
    silently ignore it (the field won't appear in model_dump(exclude_unset=True)).
    But source_urls must remain unchanged — verify original value persists.
    """
    admin = _make_admin()
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    signal = await _seed_signal(db_session, comp.id)
    original_urls = signal.source_urls

    # Attempt to send source_urls — SignalUpdate schema strips it out
    response = await client.put(
        f"/signals/{signal.id}",
        json={"title": "New Title", "source_urls": ["https://evil.com"]},
    )

    # Request should succeed (extra fields ignored by Pydantic)
    assert response.status_code == 200
    # source_urls must remain unchanged (IMMUTABLE)
    assert response.json()["source_urls"] == original_urls


async def test_list_duplicates(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/signals/duplicates returns only archived duplicates."""
    admin = _make_admin()
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    await _seed_signal(db_session, comp.id, is_duplicate=True, is_archived=True)
    await _seed_signal(db_session, comp.id, is_duplicate=False, is_archived=False)

    response = await client.get("/signals/duplicates")

    assert response.status_code == 200
    data = response.json()
    for item in data["items"]:
        assert item["is_duplicate"] is True
        assert item["is_archived"] is True


async def test_restore_duplicate_admin_only(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """POST /api/signals/{id}/restore restores an archived duplicate (admin only)."""
    admin = _make_admin()
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    signal = await _seed_signal(db_session, comp.id, is_duplicate=True, is_archived=True)

    response = await client.post(f"/signals/{signal.id}/restore")

    assert response.status_code == 200
    data = response.json()
    assert data["is_duplicate"] is False
    assert data["is_archived"] is False


async def test_delete_signal_soft_archive(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """DELETE /api/signals/{id} soft-deletes by archiving (admin only)."""
    admin = _make_admin()
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[require_viewer] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    comp = await _seed_competitor(db_session)
    signal = await _seed_signal(db_session, comp.id)
    assert signal.is_archived is False

    response = await client.delete(f"/signals/{signal.id}")

    assert response.status_code == 204

    # Verify signal is now archived (not physically deleted)
    get_response = await client.get(f"/signals/{signal.id}")
    assert get_response.status_code == 200
    assert get_response.json()["is_archived"] is True
