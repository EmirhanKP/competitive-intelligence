"""Signal API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.database import get_db
from models.enums import AuditAction, Region, SignalCategory, SignalPriority
from models.signal import Signal
from models.schemas import (
    ErrorResponse,
    PaginatedResponse,
    SignalResponse,
    SignalUpdate,
)
from models.user import User
from services.auth_service import require_admin, require_viewer

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[SignalResponse],
    summary="List signals with filters and pagination",
)
async def list_signals(
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    priority: SignalPriority | None = None,
    category: SignalCategory | None = None,
    competitor_id: UUID | None = None,
    region: Region | None = None,
    is_archived: bool = False,
) -> PaginatedResponse[SignalResponse]:
    """List signals, optionally filtered by priority, category, competitor, region."""
    query = select(Signal).where(Signal.is_archived == is_archived)

    if priority:
        query = query.where(Signal.priority == priority)
    if category:
        query = query.where(Signal.category == category)
    if competitor_id:
        query = query.where(Signal.competitor_id == competitor_id)
    if region:
        query = query.where(Signal.region == region)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    # Paginate
    query = query.order_by(Signal.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    signals = result.scalars().all()

    return PaginatedResponse(
        items=[SignalResponse.model_validate(s) for s in signals],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page if total > 0 else 1,
    )


@router.get(
    "/duplicates",
    response_model=PaginatedResponse[SignalResponse],
    summary="List archived duplicate signals",
)
async def list_duplicates(
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
) -> PaginatedResponse[SignalResponse]:
    """List signals that have been marked as duplicates and archived."""
    query = select(Signal).where(
        Signal.is_duplicate == True,  # noqa: E712
        Signal.is_archived == True,  # noqa: E712
    )

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(Signal.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    signals = result.scalars().all()

    return PaginatedResponse(
        items=[SignalResponse.model_validate(s) for s in signals],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page if total > 0 else 1,
    )


@router.get(
    "/{signal_id}",
    response_model=SignalResponse,
    summary="Get single signal by ID",
)
async def get_signal(
    signal_id: UUID,
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SignalResponse:
    """Get a single signal by its ID."""
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    signal = result.scalar_one_or_none()

    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found.")
    return SignalResponse.model_validate(signal)


@router.put(
    "/{signal_id}",
    response_model=SignalResponse,
    summary="Update signal (Admin only — source_urls IMMUTABLE)",
)
async def update_signal(
    signal_id: UUID,
    update: SignalUpdate,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SignalResponse:
    """Update signal fields. source_urls cannot be changed (IMMUTABLE)."""
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    signal = result.scalar_one_or_none()

    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found.")

    # Build audit log old values
    from models.audit_log import AuditLogEntry

    old_values = {}
    update_data = update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        old_values[field] = getattr(signal, field)
        if hasattr(old_values[field], "value"):  # Enum
            old_values[field] = old_values[field].value
        setattr(signal, field, value)

    # Append to processing chain
    from datetime import datetime, timezone

    chain = list(signal.processing_chain or [])
    chain.append({
        "agent": "admin",
        "action": f"manual_edit by {admin.email}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "details": f"Fields updated: {', '.join(update_data.keys())}",
    })
    signal.processing_chain = chain

    # Create audit log
    new_values = {k: v.value if hasattr(v, "value") else v for k, v in update_data.items()}
    audit_entry = AuditLogEntry(
        user_id=admin.id,
        action=AuditAction.EDIT_SIGNAL,
        entity_type="signal",
        entity_id=signal_id,
        old_value=old_values,
        new_value=new_values,
    )
    db.add(audit_entry)

    return SignalResponse.model_validate(signal)


@router.post(
    "/{signal_id}/restore",
    response_model=SignalResponse,
    summary="Restore archived duplicate (Admin only)",
)
async def restore_duplicate(
    signal_id: UUID,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SignalResponse:
    """Restore a signal from the duplicate archive."""
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    signal = result.scalar_one_or_none()

    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found.")
    if not signal.is_archived:
        raise HTTPException(status_code=400, detail="Signal is not archived.")

    signal.is_duplicate = False
    signal.duplicate_of_id = None
    signal.is_archived = False

    from models.audit_log import AuditLogEntry

    db.add(AuditLogEntry(
        user_id=admin.id,
        action=AuditAction.RESTORE_DUPLICATE,
        entity_type="signal",
        entity_id=signal_id,
        old_value={"is_archived": True, "is_duplicate": True},
        new_value={"is_archived": False, "is_duplicate": False},
    ))

    return SignalResponse.model_validate(signal)


@router.delete(
    "/{signal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete / archive signal (Admin only)",
)
async def archive_signal(
    signal_id: UUID,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Soft-delete a signal by archiving it."""
    result = await db.execute(select(Signal).where(Signal.id == signal_id))
    signal = result.scalar_one_or_none()

    if signal is None:
        raise HTTPException(status_code=404, detail="Signal not found.")

    signal.is_archived = True

    from models.audit_log import AuditLogEntry

    db.add(AuditLogEntry(
        user_id=admin.id,
        action=AuditAction.ARCHIVE_SIGNAL,
        entity_type="signal",
        entity_id=signal_id,
        old_value={"is_archived": False},
        new_value={"is_archived": True},
    ))
