"""Authentication service — Entra ID JWT validation and RBAC."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from models.database import get_db
from models.enums import UserRole
from models.user import User

security = HTTPBearer()


async def verify_token(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> dict:
    """Validate Entra ID JWT token and return claims."""
    settings = get_settings()
    token = credentials.credentials

    try:
        # In production, fetch JWKS from Entra ID discovery endpoint:
        # https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys
        # For now, using symmetric validation — replace with JWKS in production
        payload = jwt.decode(
            token,
            key=settings.ENTRA_CLIENT_ID,  # Replace with JWKS public key in production
            algorithms=["RS256"],
            audience=settings.ENTRA_AUDIENCE,
            issuer=f"https://login.microsoftonline.com/{settings.ENTRA_TENANT_ID}/v2.0",
            options={"verify_signature": settings.is_production},
        )
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


async def get_current_user(
    claims: Annotated[dict, Depends(verify_token)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Extract user from token claims, upsert in DB."""
    entra_id = claims.get("oid") or claims.get("sub")
    email = claims.get("preferred_username") or claims.get("email", "")
    display_name = claims.get("name", email)

    if not entra_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user identifier (oid/sub).",
        )

    # Upsert user
    result = await db.execute(select(User).where(User.entra_id == entra_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            entra_id=entra_id,
            email=email,
            display_name=display_name,
            role=UserRole.VIEWER,  # Default role; admins configured manually
        )
        db.add(user)
        await db.flush()

    # Update last login
    from datetime import datetime, timezone

    user.last_login = datetime.now(timezone.utc)
    return user


async def require_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Require ADMIN role. Raises 403 for viewers."""
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )
    return user


async def require_viewer(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Require at least VIEWER role (allows ADMIN too)."""
    if user.role not in (UserRole.ADMIN, UserRole.VIEWER):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied.",
        )
    return user
