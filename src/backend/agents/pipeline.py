"""LangGraph pipelines — daily scan and weekly report.

Orchestrates agents into state graphs:
- Daily scan: ScanAgent → DedupAgent → ScoreAgent → Persist → Alert
- Weekly report: Aggregate → ReportAgent → Persist → Email
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from agents.dedup_agent import deduplicate_signals
from agents.report_agent import generate_weekly_report
from agents.scan_agent import execute_searches, extract_signals, generate_search_queries
from agents.score_agent import score_signals
from agents.state import ScanState, ScoredSignal, WeeklyReportState
from config.logging_config import get_logger
from models.enums import SignalCategory, SignalPriority
from models.signal import Signal
from services.email_service import send_email
from services.template_service import render_red_alert

logger = get_logger("pipeline")


async def _persist_signals(
    scored_signals: list[ScoredSignal],
    processing_log: list[dict],
    db: AsyncSession,
) -> list[Signal]:
    """Persist scored signals to the database."""
    persisted: list[Signal] = []

    for sig in scored_signals:
        try:
            priority = SignalPriority(sig.get("priority", "YELLOW"))
        except ValueError:
            priority = SignalPriority.YELLOW

        try:
            category = SignalCategory(sig.get("category", ""))
        except ValueError:
            category = SignalCategory.TECH_TRENDS

        db_signal = Signal(
            title=sig.get("title", ""),
            description=sig.get("description", ""),
            summary=sig.get("summary", ""),
            category=category,
            priority=priority,
            competitor_id=uuid.UUID(sig["competitor_id"]) if sig.get("competitor_id") else None,
            region=sig.get("region"),
            source_urls=sig.get("source_urls", []),
            raw_content=sig.get("raw_content", ""),
            confidence_score=sig.get("confidence_score", 0.85),
            is_duplicate=False,
            is_archived=False,
            created_by_agent="pipeline",
            processing_chain=processing_log,
            embedding=sig.get("embedding"),
        )
        db.add(db_signal)
        persisted.append(db_signal)

    await db.flush()
    logger.info("Persisted %d signals to database.", len(persisted))
    return persisted


async def _persist_duplicate_links(
    duplicate_pairs: list[dict],
    competitor_id: str,
    processing_log: list[dict],
    db: AsyncSession,
) -> None:
    """Create archived duplicate signal entries for tracking."""
    for pair in duplicate_pairs:
        dup_of_id = pair.get("existing_signal_id")
        if not dup_of_id:
            continue

        db_signal = Signal(
            title=pair.get("new_signal_title", ""),
            description=f"Duplicate of signal {dup_of_id}: {pair.get('reason', '')}",
            summary="",
            category=SignalCategory.TECH_TRENDS,
            priority=SignalPriority.GREEN,
            competitor_id=uuid.UUID(competitor_id) if competitor_id else None,
            source_urls=[],
            is_duplicate=True,
            duplicate_of_id=uuid.UUID(dup_of_id),
            is_archived=True,
            created_by_agent="dedup_agent",
            processing_chain=processing_log,
            embedding=pair.get("embedding"),
        )
        db.add(db_signal)

    await db.flush()


async def _send_red_alerts(signals: list[Signal], db: AsyncSession) -> None:
    """Send email alerts for RED priority signals."""
    from models.settings import SystemSettings
    from sqlalchemy import select

    red_signals = [s for s in signals if s.priority == SignalPriority.RED]
    if not red_signals:
        return

    # Get stakeholder email list from settings
    result = await db.execute(
        select(SystemSettings).where(SystemSettings.key == "email_stakeholders")
    )
    setting = result.scalar_one_or_none()
    if not setting or not setting.value:
        logger.warning("No email stakeholders configured — skipping red alert.")
        return

    recipients = setting.value if isinstance(setting.value, list) else []
    if not recipients:
        return

    # Render email
    signal_data = []
    for s in red_signals:
        signal_data.append({
            "title": s.title,
            "summary": s.summary or s.description,
            "competitor_name": s.competitor.name if s.competitor else "Unknown",
            "category": s.category.value if s.category else "",
            "source_urls": s.source_urls or [],
            "confidence_score": s.confidence_score,
        })

    html = render_red_alert(signal_data)
    today = datetime.now(timezone.utc).strftime("%d.%m.%Y")
    subject = f"[CI-MAS] {len(red_signals)} neue kritische Signale — {today}"

    await send_email(recipients, subject, html)
    logger.info("Red alert sent: %d signals to %d recipients.", len(red_signals), len(recipients))


async def run_daily_scan_pipeline(
    competitor_id: str,
    competitor_name: str,
    competitor_aliases: list[str],
    region: str,
    db: AsyncSession,
) -> ScanState:
    """Run the full daily scan pipeline for one competitor/region pair.

    Pipeline: ScanAgent → DedupAgent → ScoreAgent → Persist → Alert
    """
    logger.info("Starting scan pipeline: %s / %s", competitor_name, region)

    # Initialize state
    state = ScanState(
        competitor_id=competitor_id,
        competitor_name=competitor_name,
        competitor_aliases=competitor_aliases,
        region=region,
        processing_log=[],
        errors=[],
        queries_used=0,
        signals_found=0,
    )

    # Step 1: Generate search queries
    state = await generate_search_queries(state)
    if state.get("errors"):
        logger.warning("Errors during query generation: %s", state["errors"])

    # Step 2: Execute searches
    state = await execute_searches(state)

    # Step 3: Extract signal candidates
    state = await extract_signals(state)

    # Step 4: Deduplicate against existing signals
    state = await deduplicate_signals(state, db)

    # Step 5: Score signals
    state = await score_signals(state)

    # Step 6: Persist to database
    scored = state.get("scored_signals", [])
    if scored:
        persisted = await _persist_signals(
            scored, state.get("processing_log", []), db,
        )

        # Persist duplicate entries
        dups = state.get("duplicate_pairs", [])
        if dups:
            await _persist_duplicate_links(
                dups, competitor_id, state.get("processing_log", []), db,
            )

        await db.commit()

        # Step 7: Send red alerts
        try:
            await _send_red_alerts(persisted, db)
        except Exception as e:
            logger.error("Red alert email failed: %s", e)
            state["errors"] = state.get("errors", [])
            state["errors"].append(f"Red alert failed: {e}")

    state["signals_found"] = len(scored)

    logger.info(
        "Scan pipeline complete: %s/%s — %d signals, %d queries, %d errors",
        competitor_name, region,
        state.get("signals_found", 0),
        state.get("queries_used", 0),
        len(state.get("errors", [])),
    )

    return state


async def run_weekly_report_pipeline(
    week_number: int,
    year: int,
    signals: list[dict],
    db: AsyncSession,
) -> WeeklyReportState:
    """Run the weekly report generation pipeline.

    Pipeline: Aggregate → ReportAgent → Persist → Email
    """
    from models.weekly_report import WeeklyReport

    logger.info("Starting weekly report pipeline: KW%d/%d", week_number, year)

    state = WeeklyReportState(
        week_number=week_number,
        year=year,
        signals=signals,
        processing_log=[],
        errors=[],
    )

    # Step 1: Generate report
    state = await generate_weekly_report(state)

    # Step 2: Persist report to DB
    report = WeeklyReport(
        week_number=week_number,
        year=year,
        content=state.get("report_content", {}),
        email_sent=False,
    )
    db.add(report)
    await db.flush()

    # Step 3: Upload to Blob Storage
    from services.blob_service import upload_report
    import json

    blob_url = await upload_report(
        json.dumps(state.get("report_content", {}), ensure_ascii=False, indent=2),
        f"weekly_reports/KW{week_number}_{year}.json",
    )
    if blob_url:
        report.blob_url = blob_url

    # Step 4: Send weekly email
    from models.settings import SystemSettings
    from sqlalchemy import select

    result = await db.execute(
        select(SystemSettings).where(SystemSettings.key == "email_stakeholders")
    )
    setting = result.scalar_one_or_none()
    recipients = (setting.value if setting and isinstance(setting.value, list) else [])

    if recipients and state.get("report_html"):
        subject = (
            f"[CI-MAS] Weekly Report KW{week_number}/{year} "
            f"— {state.get('total_signals', 0)} Signale"
        )
        sent = await send_email(recipients, subject, state["report_html"])
        if sent:
            report.email_sent = True
            report.sent_at = datetime.now(timezone.utc)

    await db.commit()

    logger.info(
        "Weekly report pipeline complete: KW%d/%d — %d signals",
        week_number, year, state.get("total_signals", 0),
    )

    return state
