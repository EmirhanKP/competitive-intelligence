"""Integration tests for Settings API endpoints (Admin only)."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from models.enums import UserRole
from models.settings import SystemSettings
from models.user import User
from services.auth_service import get_current_user, require_admin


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


def _deny_non_admin() -> User:
    """Simulate require_admin denying a viewer."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Admin access required.",
    )


async def _seed_setting(
    db: AsyncSession,
    key: str = "email_stakeholders",
    value: dict | None = None,
) -> SystemSettings:
    """Insert a test system setting."""
    setting = SystemSettings(
        key=key,
        value=value or {"emails": ["test@example.com"]},
    )
    db.add(setting)
    await db.flush()
    return setting


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_get_settings_admin_only(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """GET /api/settings returns 200 for admin, 403 for viewer."""
    admin = _make_admin()

    # Admin can access settings
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    await _seed_setting(db_session, key="scan_config", value={"max_queries": 50})

    response = await client.get("/settings")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1

    # Viewer should get 403
    app.dependency_overrides[require_admin] = _deny_non_admin
    response = await client.get("/settings")
    assert response.status_code == 403


async def test_update_settings_admin_only(
    app, client: AsyncClient, db_session: AsyncSession
) -> None:
    """PUT /api/settings/{key} creates or updates a setting (admin only)."""
    admin = _make_admin()
    app.dependency_overrides[require_admin] = lambda: admin
    app.dependency_overrides[get_current_user] = lambda: admin

    # Create a new setting via PUT
    response = await client.put(
        "/settings/email_stakeholders",
        json={"value": {"emails": ["admin@example.com", "manager@example.com"]}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["key"] == "email_stakeholders"
    assert "admin@example.com" in data["value"]["emails"]

    # Update the same setting
    response = await client.put(
        "/settings/email_stakeholders",
        json={"value": {"emails": ["updated@example.com"]}},
    )
    assert response.status_code == 200
    assert response.json()["value"]["emails"] == ["updated@example.com"]

    # Viewer should get 403
    app.dependency_overrides[require_admin] = _deny_non_admin
    response = await client.put(
        "/settings/email_stakeholders",
        json={"value": {"emails": ["hacker@evil.com"]}},
    )
    assert response.status_code == 403
