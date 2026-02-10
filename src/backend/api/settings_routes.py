"""Settings API endpoints — Admin only."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.audit_log import AuditLogEntry
from models.database import get_db
from models.enums import AuditAction
from models.schemas import SettingsResponse, SettingsUpdate
from models.settings import SystemSettings
from models.user import User
from services.auth_service import require_admin

router = APIRouter()


@router.get(
    "",
    response_model=list[SettingsResponse],
    summary="Get all settings (Admin only)",
)
async def list_settings(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[SettingsResponse]:
    """List all system settings."""
    result = await db.execute(select(SystemSettings))
    settings = result.scalars().all()
    return [SettingsResponse.model_validate(s) for s in settings]


@router.get(
    "/stakeholders",
    response_model=SettingsResponse,
    summary="Get email stakeholder list",
)
async def get_stakeholders(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SettingsResponse:
    """Get the email stakeholder list setting."""
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.key == "email_stakeholders")
    )
    setting = result.scalar_one_or_none()
    if setting is None:
        raise HTTPException(status_code=404, detail="Stakeholder setting not found.")
    return SettingsResponse.model_validate(setting)


@router.put(
    "/{key}",
    response_model=SettingsResponse,
    summary="Update setting (Admin only)",
)
async def update_setting(
    key: str,
    update: SettingsUpdate,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SettingsResponse:
    """Update a system setting by key."""
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.key == key)
    )
    setting = result.scalar_one_or_none()

    if setting is None:
        # Create new setting
        setting = SystemSettings(key=key, value=update.value, updated_by=admin.id)
        db.add(setting)
    else:
        old_value = setting.value
        setting.value = update.value
        setting.updated_by = admin.id

        db.add(AuditLogEntry(
            user_id=admin.id,
            action=AuditAction.UPDATE_SETTINGS,
            entity_type="settings",
            entity_id=setting.id,
            old_value=old_value,
            new_value=update.value,
        ))

    await db.flush()
    return SettingsResponse.model_validate(setting)
