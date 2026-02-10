"""Weekly report API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.database import get_db
from models.schemas import PaginatedResponse, WeeklyReportResponse
from models.user import User
from models.weekly_report import WeeklyReport
from services.auth_service import require_viewer

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[WeeklyReportResponse],
    summary="List weekly reports",
)
async def list_reports(
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
) -> PaginatedResponse[WeeklyReportResponse]:
    """List weekly reports, newest first."""
    query = select(WeeklyReport)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar_one()

    query = query.order_by(WeeklyReport.year.desc(), WeeklyReport.week_number.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    reports = result.scalars().all()

    return PaginatedResponse(
        items=[WeeklyReportResponse.model_validate(r) for r in reports],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page if total > 0 else 1,
    )


@router.get(
    "/current",
    response_model=WeeklyReportResponse,
    summary="Get latest weekly report",
)
async def get_current_report(
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WeeklyReportResponse:
    """Get the most recent weekly report."""
    result = await db.execute(
        select(WeeklyReport)
        .order_by(WeeklyReport.year.desc(), WeeklyReport.week_number.desc())
        .limit(1)
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="No weekly reports found.")
    return WeeklyReportResponse.model_validate(report)


@router.get(
    "/{report_id}",
    response_model=WeeklyReportResponse,
    summary="Get weekly report by ID",
)
async def get_report(
    report_id: UUID,
    _user: Annotated[User, Depends(require_viewer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WeeklyReportResponse:
    """Get a single weekly report."""
    result = await db.execute(
        select(WeeklyReport).where(WeeklyReport.id == report_id)
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return WeeklyReportResponse.model_validate(report)
