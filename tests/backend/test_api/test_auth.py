"""Integration tests for Auth API endpoints."""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from httpx import AsyncClient

from models.enums import UserRole
from models.user import User
from services.auth_service import get_current_user


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _make_user() -> User:
    """Create a fake authenticated user for dependency overrides."""
    user = User.__new__(User)
    user.id = uuid.uuid4()
    user.entra_id = "test-entra-id"
    user.email = "emirhan.kavakpinar@thyssenkrupp-automotive.com"
    user.display_name = "Emirhan Kavakpinar"
    user.role = UserRole.ADMIN
    user.is_active = True
    user.last_login = datetime.now(timezone.utc)
    return user


def _unauthenticated_user() -> User:
    """Simulate unauthenticated request by raising 401."""
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication token.",
        headers={"WWW-Authenticate": "Bearer"},
    )


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_auth_me_returns_user(app, client: AsyncClient) -> None:
    """GET /api/auth/me returns current user info."""
    user = _make_user()
    app.dependency_overrides[get_current_user] = lambda: user

    response = await client.get("/auth/me")

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "emirhan.kavakpinar@thyssenkrupp-automotive.com"
    assert data["display_name"] == "Emirhan Kavakpinar"
    assert data["role"] == "admin"
    assert data["is_active"] is True
    assert data["id"] == str(user.id)


async def test_unauthenticated_request_401(app, client: AsyncClient) -> None:
    """GET /api/auth/me returns 401 when no valid token is provided."""
    app.dependency_overrides[get_current_user] = _unauthenticated_user

    response = await client.get("/auth/me")

    assert response.status_code == 401
