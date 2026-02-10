"""Audit service — logs all admin actions."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.audit_log import AuditLogEntry
from models.enums import AuditAction


async def log_action(
    db: AsyncSession,
    user_id: UUID,
    action: AuditAction,
    entity_type: str,
    entity_id: UUID,
    old_value: dict[str, Any] | None = None,
    new_value: dict[str, Any] | None = None,
) -> AuditLogEntry:
    """Create an audit log entry for an admin action."""
    entry = AuditLogEntry(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_value=old_value,
        new_value=new_value,
    )
    db.add(entry)
    await db.flush()
    return entry
