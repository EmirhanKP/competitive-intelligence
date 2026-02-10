"""Weekly report job — generates and distributes the weekly intelligence report."""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.pipeline import run_weekly_report_pipeline
from config.logging_config import get_logger
from models.database import async_session_factory
from models.signal import Signal

logger = get_logger("weekly_report_job")


def _get_week_date_range(week_number: int, year: int) -> tuple[date, date]:
    """Get Monday–Sunday date range for a given ISO week."""
    jan4 = date(year, 1, 4)
    start_of_week1 = jan4 - timedelta(days=jan4.weekday())
    week_start = start_of_week1 + timedelta(weeks=week_number - 1)
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


async def _fetch_week_signals(
    db: AsyncSession,
    week_start: date,
    week_end: date,
) -> list[dict]:
    """Fetch all non-archived signals created during the week."""
    result = await db.execute(
        select(Signal).where(
            and_(
                Signal.is_archived.is_(False),
                Signal.created_at >= datetime.combine(week_start, datetime.min.time()),
                Signal.created_at <= datetime.combine(
                    week_end, datetime.max.time(),
                ),
            )
        )
    )
    signals = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "title": s.title,
            "description": s.description,
            "summary": s.summary,
            "category": s.category.value if s.category else "",
            "priority": s.priority.value if s.priority else "YELLOW",
            "competitor_name": s.competitor.name if s.competitor else "Unknown",
            "region": s.region or "",
            "source_urls": s.source_urls or [],
            "confidence_score": s.confidence_score,
            "created_at": s.created_at.isoformat() if s.created_at else "",
        }
        for s in signals
    ]


async def run_weekly_report(
    week_number: int | None = None,
    year: int | None = None,
) -> dict:
    """Main entry point for the weekly report job.

    Args:
        week_number: ISO week number (defaults to last completed week).
        year: Year (defaults to current year).

    Returns:
        Summary dict with report details.
    """
    today = date.today()

    if week_number is None or year is None:
        # Default: generate report for the last completed week
        last_monday = today - timedelta(days=today.weekday() + 7)
        iso_cal = last_monday.isocalendar()
        week_number = iso_cal[1]
        year = iso_cal[0]

    logger.info("=== Weekly Report Job Starting: KW%d/%d ===", week_number, year)

    week_start, week_end = _get_week_date_range(week_number, year)

    async with async_session_factory() as db:
        signals = await _fetch_week_signals(db, week_start, week_end)

        if not signals:
            logger.info("No signals found for KW%d/%d. Skipping report.", week_number, year)
            return {
                "week": week_number,
                "year": year,
                "total_signals": 0,
                "report_generated": False,
            }

        state = await run_weekly_report_pipeline(
            week_number=week_number,
            year=year,
            signals=signals,
            db=db,
        )

    summary = {
        "week": week_number,
        "year": year,
        "total_signals": state.get("total_signals", 0),
        "report_generated": True,
        "email_sent": bool(state.get("report_html")),
        "errors": state.get("errors", []),
    }

    logger.info(
        "=== Weekly Report Complete: KW%d/%d — %d signals ===",
        week_number, year, summary["total_signals"],
    )

    return summary
