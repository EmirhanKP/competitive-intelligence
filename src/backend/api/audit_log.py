"""Audit log API endpoints — Admin only."""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.audit_log import AuditLogEntry
from models.database import get_db
from models.enums import AuditAction
from models.schemas import AuditLogResponse, PaginatedResponse
from models.user import User
from services.auth_service import require_admin

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[AuditLogResponse],
    summary="List audit log entries (Admin only)",
)
async def list_audit_log(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    action: AuditAction | None = None,
    user_id: UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> PaginatedResponse[AuditLogResponse]:
    """List audit log entries with optional filters."""
    query = select(AuditLogEntry)

    if action:
        query = query.where(AuditLogEntry.action == action)
    if user_id:
        query = query.where(AuditLogEntry.user_id == user_id)
    if date_from:
        query = query.where(AuditLogEntry.timestamp >= date_from)
    if date_to:
        from datetime import datetime, time

        query = query.where(
            AuditLogEntry.timestamp <= datetime.combine(date_to, time.max)
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(AuditLogEntry.timestamp.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    entries = result.scalars().all()

    return PaginatedResponse(
        items=[AuditLogResponse.model_validate(e) for e in entries],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page if total > 0 else 1,
    )
