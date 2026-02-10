"""Competitor API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.competitor import Competitor, CompetitorProfile
from models.database import get_db
from models.enums import SignalCategory
from models.schemas import (
    CategorySummaryResponse,
    CompetitorProfileResponse,
    CompetitorResponse,
    SignalResponse,
)
from models.signal import Signal
from models.user import User
from services.auth_service import require_viewer

router = APIRouter()


@router.get(
    "",
    response_model=list[CompetitorResponse],
    summary="List all competitors",
)
async def list_competitors(
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[CompetitorResponse]:
    """List all active competitors."""
    result = await db.execute(
        select(Competitor).where(Competitor.is_active == True).order_by(Competitor.name)  # noqa: E712
    )
    competitors = result.scalars().all()
    return [CompetitorResponse.model_validate(c) for c in competitors]


@router.get(
    "/{competitor_id}",
    response_model=CompetitorResponse,
    summary="Get competitor by ID",
)
async def get_competitor(
    competitor_id: UUID,
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CompetitorResponse:
    """Get a single competitor."""
    result = await db.execute(
        select(Competitor).where(Competitor.id == competitor_id)
    )
    competitor = result.scalar_one_or_none()
    if competitor is None:
        raise HTTPException(status_code=404, detail="Competitor not found.")
    return CompetitorResponse.model_validate(competitor)


@router.get(
    "/{competitor_id}/profile",
    response_model=CompetitorProfileResponse,
    summary="Get full competitor profile with categorized signals",
)
async def get_competitor_profile(
    competitor_id: UUID,
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CompetitorProfileResponse:
    """Get competitor profile: all categories with their signals."""
    result = await db.execute(
        select(Competitor).where(Competitor.id == competitor_id)
    )
    competitor = result.scalar_one_or_none()
    if competitor is None:
        raise HTTPException(status_code=404, detail="Competitor not found.")

    # Get all non-archived signals for this competitor, grouped by category
    signals_result = await db.execute(
        select(Signal)
        .where(
            Signal.competitor_id == competitor_id,
            Signal.is_archived == False,  # noqa: E712
        )
        .order_by(Signal.created_at.desc())
    )
    signals = signals_result.scalars().all()

    # Group by category
    categories_map: dict[SignalCategory, list[Signal]] = {}
    for signal in signals:
        categories_map.setdefault(signal.category, []).append(signal)

    # Get profile summaries
    profiles_result = await db.execute(
        select(CompetitorProfile).where(CompetitorProfile.competitor_id == competitor_id)
    )
    profiles = {p.category: p for p in profiles_result.scalars().all()}

    categories = []
    for cat in SignalCategory:
        cat_signals = categories_map.get(cat, [])
        profile = profiles.get(cat)
        categories.append(CategorySummaryResponse(
            category=cat,
            summary=profile.summary if profile else "",
            signal_count=len(cat_signals),
            signals=[SignalResponse.model_validate(s) for s in cat_signals[:10]],
        ))

    return CompetitorProfileResponse(
        competitor_id=competitor.id,
        competitor_name=competitor.name,
        categories=[c for c in categories if c.signal_count > 0],
    )
