"""Auth API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from models.schemas import UserResponse
from models.user import User
from services.auth_service import get_current_user

router = APIRouter()


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user info and role",
)
async def get_me(
    user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    """Return current authenticated user's info and role."""
    return UserResponse.model_validate(user)
