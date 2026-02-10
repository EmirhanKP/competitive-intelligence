"""Brave Search service with rate limiting and query budget."""

import asyncio
import time
from datetime import datetime, timezone

import httpx

from config.logging_config import get_logger
from config.settings import get_settings

logger = get_logger("search")


class BraveSearchService:
    """
    Wraps Brave Search API with:
    - Token bucket rate limiting
    - Exponential backoff on 429
    - Per-scan query budget
    - Daily global budget
    """

    def __init__(
        self,
        max_requests_per_second: float = 5.0,
        max_requests_per_day: int = 500,
        max_queries_per_scan_run: int = 5,
        retry_max_attempts: int = 3,
        inter_query_delay_ms: int = 200,
    ) -> None:
        self._max_rps = max_requests_per_second
        self._max_daily = max_requests_per_day
        self._max_per_run = max_queries_per_scan_run
        self._retry_max = retry_max_attempts
        self._inter_delay = inter_query_delay_ms / 1000.0

        self._daily_count = 0
        self._daily_reset_date = datetime.now(timezone.utc).date()
        self._last_request_time = 0.0

    def _check_daily_reset(self) -> None:
        """Reset daily counter at midnight UTC."""
        today = datetime.now(timezone.utc).date()
        if today > self._daily_reset_date:
            self._daily_count = 0
            self._daily_reset_date = today

    @property
    def budget_remaining(self) -> int:
        """Remaining daily query budget."""
        self._check_daily_reset()
        return max(0, self._max_daily - self._daily_count)

    async def search(self, query: str) -> dict | None:
        """
        Execute a Brave Search query with rate limiting and retry.
        Returns search results dict or None on failure.
        """
        self._check_daily_reset()

        if self._daily_count >= self._max_daily:
            logger.warning("Daily Brave Search budget exhausted (%d/%d).",
                           self._daily_count, self._max_daily)
            return None

        # Rate limiting: minimum delay between requests
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self._inter_delay:
            await asyncio.sleep(self._inter_delay - elapsed)

        settings = get_settings()
        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": settings.BRAVE_API_KEY,
        }

        for attempt in range(self._retry_max):
            try:
                self._last_request_time = time.monotonic()
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(
                        "https://api.search.brave.com/res/v1/web/search",
                        params={"q": query, "count": 10},
                        headers=headers,
                    )

                if response.status_code == 429:
                    wait = 2 ** attempt
                    logger.warning("Rate limited (429). Waiting %ds before retry %d/%d.",
                                   wait, attempt + 1, self._retry_max)
                    await asyncio.sleep(wait)
                    continue

                response.raise_for_status()
                self._daily_count += 1
                return response.json()

            except httpx.HTTPError as e:
                if attempt < self._retry_max - 1:
                    wait = 2 ** attempt
                    logger.warning("Search error: %s. Retry %d/%d in %ds.",
                                   e, attempt + 1, self._retry_max, wait)
                    await asyncio.sleep(wait)
                else:
                    logger.error("Search failed after %d attempts: %s", self._retry_max, e)
                    return None

        return None

    async def search_batch(
        self,
        queries: list[str],
    ) -> list[dict | None]:
        """Execute multiple queries respecting per-run budget."""
        limited = queries[:self._max_per_run]
        if len(queries) > self._max_per_run:
            logger.info("Query budget: limited %d queries to %d per run.",
                        len(queries), self._max_per_run)

        results = []
        for q in limited:
            result = await self.search(q)
            results.append(result)

        return results
