"""Local development scheduler — runs daily scan and weekly report on schedule.

In production, Azure Container Apps Jobs handle scheduling.
This module is for local development and testing only.
"""

import asyncio
from datetime import datetime, timezone

from config.logging_config import get_logger
from jobs.daily_scan import run_daily_scan
from jobs.weekly_report import run_weekly_report

logger = get_logger("scheduler")


async def run_daily_scan_job() -> None:
    """Execute the daily scan job."""
    logger.info("Scheduler: triggering daily scan at %s", datetime.now(timezone.utc))
    try:
        summary = await run_daily_scan()
        logger.info("Daily scan result: %s", summary)
    except Exception as e:
        logger.error("Daily scan job failed: %s", e)


async def run_weekly_report_job() -> None:
    """Execute the weekly report job."""
    logger.info("Scheduler: triggering weekly report at %s", datetime.now(timezone.utc))
    try:
        summary = await run_weekly_report()
        logger.info("Weekly report result: %s", summary)
    except Exception as e:
        logger.error("Weekly report job failed: %s", e)


async def run_once(job: str = "daily") -> None:
    """Run a single job immediately (for testing/CLI use).

    Args:
        job: Which job to run — "daily" or "weekly".
    """
    if job == "daily":
        await run_daily_scan_job()
    elif job == "weekly":
        await run_weekly_report_job()
    else:
        logger.error("Unknown job: %s. Use 'daily' or 'weekly'.", job)


if __name__ == "__main__":
    import sys

    job_name = sys.argv[1] if len(sys.argv) > 1 else "daily"
    asyncio.run(run_once(job_name))
