"""Daily scan job — runs the full scan pipeline for all competitors/regions.

Error recovery strategy:
1. For each (competitor, region): create ScanRun, run pipeline
2. On failure: 1 immediate retry, then mark FAILED and continue
3. After all runs: check for failures, send admin alert
4. Next day: re-scan yesterday's FAILED runs first (priority retry)
5. 3 consecutive days of failure → escalate with CRITICAL alert
"""

import asyncio
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.pipeline import run_daily_scan_pipeline
from config.logging_config import get_logger
from models.competitor import Competitor
from models.database import async_session_factory
from models.enums import Region, ScanRunStatus
from models.scan_run import ScanRun
from services.email_service import send_email

logger = get_logger("daily_scan")


async def _get_active_competitors(db: AsyncSession) -> list[Competitor]:
    """Fetch all active competitors from the database."""
    result = await db.execute(
        select(Competitor).where(Competitor.is_active.is_(True))
    )
    return list(result.scalars().all())


async def _get_failed_runs_from_yesterday(
    db: AsyncSession,
    yesterday: date,
) -> list[ScanRun]:
    """Get FAILED scan runs from yesterday for priority retry."""
    result = await db.execute(
        select(ScanRun).where(
            and_(
                ScanRun.scan_date == yesterday,
                ScanRun.status == ScanRunStatus.FAILED,
            )
        )
    )
    return list(result.scalars().all())


async def _check_persistent_failures(
    db: AsyncSession,
    competitor_id: str,
    region: str,
    days: int = 3,
) -> bool:
    """Check if a competitor/region has failed for N consecutive days."""
    cutoff = date.today() - timedelta(days=days)
    result = await db.execute(
        select(func.count()).select_from(ScanRun).where(
            and_(
                ScanRun.competitor_id == competitor_id,
                ScanRun.region == region,
                ScanRun.status == ScanRunStatus.FAILED,
                ScanRun.scan_date >= cutoff,
            )
        )
    )
    count = result.scalar()
    return count >= days


async def _run_single_scan(
    competitor: Competitor,
    region: str,
    db: AsyncSession,
    scan_date: date,
    is_retry: bool = False,
) -> ScanRun:
    """Run scan for a single competitor/region pair with retry logic."""
    scan_run = ScanRun(
        competitor_id=competitor.id,
        region=region,
        status=ScanRunStatus.RUNNING,
        started_at=datetime.now(timezone.utc),
        scan_date=scan_date,
        retry_count=1 if is_retry else 0,
    )
    db.add(scan_run)
    await db.flush()

    max_attempts = 2  # 1 initial + 1 immediate retry
    for attempt in range(max_attempts):
        try:
            state = await run_daily_scan_pipeline(
                competitor_id=str(competitor.id),
                competitor_name=competitor.name,
                competitor_aliases=competitor.aliases or [],
                region=region,
                db=db,
            )

            scan_run.status = ScanRunStatus.SUCCESS
            scan_run.completed_at = datetime.now(timezone.utc)
            scan_run.signals_found = state.get("signals_found", 0)
            scan_run.queries_used = state.get("queries_used", 0)
            await db.commit()

            logger.info(
                "Scan SUCCESS: %s/%s — %d signals found",
                competitor.name, region, scan_run.signals_found,
            )
            return scan_run

        except Exception as e:
            if attempt < max_attempts - 1:
                logger.warning(
                    "Scan attempt %d failed for %s/%s: %s. Retrying...",
                    attempt + 1, competitor.name, region, e,
                )
                scan_run.retry_count += 1
                await asyncio.sleep(2)  # Brief pause before retry
            else:
                scan_run.status = ScanRunStatus.FAILED
                scan_run.completed_at = datetime.now(timezone.utc)
                scan_run.error_message = str(e)
                await db.commit()

                logger.error(
                    "Scan FAILED: %s/%s after %d attempts: %s",
                    competitor.name, region, max_attempts, e,
                )

    return scan_run


async def _send_failure_alert(
    failed_runs: list[ScanRun],
    total_runs: int,
    success_count: int,
    db: AsyncSession,
) -> None:
    """Send admin alert email about scan failures."""
    from models.settings import SystemSettings

    result = await db.execute(
        select(SystemSettings).where(SystemSettings.key == "email_stakeholders")
    )
    setting = result.scalar_one_or_none()
    recipients = setting.value if setting and isinstance(setting.value, list) else []
    if not recipients:
        logger.warning("No email stakeholders configured — skipping failure alert.")
        return

    failures_text = "\n".join(
        f"- {r.region} (Error: {r.error_message or 'Unknown'})"
        for r in failed_runs
    )

    html = f"""
    <div style="font-family: Segoe UI, Arial, sans-serif; padding: 20px;">
        <h2 style="color: #c62828;">Daily Scan Partially Failed</h2>
        <p><strong>{success_count}/{total_runs}</strong> scan runs succeeded.</p>
        <p><strong>Failed runs:</strong></p>
        <pre style="background: #f5f5f5; padding: 12px; border-radius: 4px;">{failures_text}</pre>
        <p style="color: #666;">These will be retried with priority in tomorrow's scan.</p>
    </div>
    """
    today = datetime.now(timezone.utc).strftime("%d.%m.%Y")
    await send_email(
        recipients,
        f"[CI-MAS] Daily scan partially failed — {today}",
        html,
    )


async def _send_persistent_failure_alert(
    competitor_name: str,
    region: str,
    days: int,
    db: AsyncSession,
) -> None:
    """Send CRITICAL escalation alert for persistent failures."""
    from models.settings import SystemSettings

    result = await db.execute(
        select(SystemSettings).where(SystemSettings.key == "email_stakeholders")
    )
    setting = result.scalar_one_or_none()
    recipients = setting.value if setting and isinstance(setting.value, list) else []
    if not recipients:
        return

    html = f"""
    <div style="font-family: Segoe UI, Arial, sans-serif; padding: 20px;">
        <h2 style="color: #b71c1c;">CRITICAL: Persistent Scan Failure</h2>
        <p>The scan for <strong>{competitor_name} / {region}</strong> has failed
        for <strong>{days} consecutive days</strong>.</p>
        <p>Manual investigation is required. Possible causes:</p>
        <ul>
            <li>Brave Search API issues or quota exhaustion</li>
            <li>Azure AI Foundry service disruption</li>
            <li>Network connectivity problems</li>
        </ul>
        <p>Please check the scan logs and resolve the issue.</p>
    </div>
    """
    await send_email(
        recipients,
        f"[CI-MAS] CRITICAL: Persistent scan failure for {competitor_name}",
        html,
    )


async def run_daily_scan() -> dict:
    """Main entry point for the daily scan job.

    Returns summary dict with success/failure counts.
    """
    logger.info("=== Daily Scan Job Starting ===")
    today = date.today()
    yesterday = today - timedelta(days=1)

    regions = [r.value for r in Region]
    summary = {"total": 0, "success": 0, "failed": 0, "signals_total": 0}
    failed_runs: list[ScanRun] = []

    async with async_session_factory() as db:
        competitors = await _get_active_competitors(db)
        if not competitors:
            logger.warning("No active competitors found. Exiting.")
            return summary

        # Priority: retry yesterday's failures first
        yesterday_failures = await _get_failed_runs_from_yesterday(db, yesterday)
        if yesterday_failures:
            logger.info(
                "Retrying %d failed scans from yesterday.",
                len(yesterday_failures),
            )

        retry_pairs = {
            (str(r.competitor_id), r.region) for r in yesterday_failures
        }

        # Build scan schedule: retry pairs first, then normal scan
        scan_schedule: list[tuple[Competitor, str, bool]] = []

        for comp in competitors:
            for region in regions:
                is_retry = (str(comp.id), region) in retry_pairs
                scan_schedule.append((comp, region, is_retry))

        # Sort: retries first
        scan_schedule.sort(key=lambda x: (not x[2], x[0].name, x[1]))

        # Execute scans sequentially (rate limiting requires sequential)
        for comp, region, is_retry in scan_schedule:
            summary["total"] += 1
            run = await _run_single_scan(comp, region, db, today, is_retry)

            if run.status == ScanRunStatus.SUCCESS:
                summary["success"] += 1
                summary["signals_total"] += run.signals_found or 0
            elif run.status == ScanRunStatus.FAILED:
                summary["failed"] += 1
                failed_runs.append(run)

                # Check persistent failure (3 days)
                is_persistent = await _check_persistent_failures(
                    db, str(comp.id), region,
                )
                if is_persistent:
                    await _send_persistent_failure_alert(
                        comp.name, region, 3, db,
                    )

        # Send failure summary if any failed
        if failed_runs:
            await _send_failure_alert(
                failed_runs, summary["total"], summary["success"], db,
            )

    logger.info(
        "=== Daily Scan Complete: %d/%d success, %d signals ===",
        summary["success"], summary["total"], summary["signals_total"],
    )
    return summary
