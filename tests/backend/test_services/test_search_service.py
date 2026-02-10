"""Unit tests for BraveSearchService — rate limiting, budget, and batch logic."""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.search_service import BraveSearchService


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_daily_budget_exhaustion() -> None:
    """search() returns None when daily budget is exhausted."""
    service = BraveSearchService(
        max_requests_per_day=2,
        max_queries_per_scan_run=10,
        inter_query_delay_ms=0,
    )

    # Simulate that 2 queries have already been used
    service._daily_count = 2

    result = await service.search("test query")
    assert result is None, "Expected None when daily budget is exhausted"

    # Verify budget_remaining is 0
    assert service.budget_remaining == 0


async def test_rate_limiting_delay() -> None:
    """search() enforces minimum inter-query delay."""
    service = BraveSearchService(
        max_requests_per_day=100,
        max_queries_per_scan_run=10,
        inter_query_delay_ms=200,
        retry_max_attempts=1,
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"web": {"results": []}}
    mock_response.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)

    # Context manager for AsyncClient
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("services.search_service.httpx.AsyncClient", return_value=mock_client):
        with patch("services.search_service.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(BRAVE_API_KEY="test-key")

            # Set last request time to now to trigger delay
            service._last_request_time = time.monotonic()

            start = time.monotonic()
            await service.search("query 1")
            elapsed = time.monotonic() - start

            # Should have waited at least ~200ms (allow some tolerance)
            assert elapsed >= 0.15, (
                f"Expected at least 150ms delay, got {elapsed * 1000:.0f}ms"
            )


async def test_batch_respects_per_run_limit() -> None:
    """search_batch() limits queries to max_queries_per_scan_run."""
    service = BraveSearchService(
        max_requests_per_day=100,
        max_queries_per_scan_run=3,
        inter_query_delay_ms=0,
        retry_max_attempts=1,
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"web": {"results": []}}
    mock_response.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("services.search_service.httpx.AsyncClient", return_value=mock_client):
        with patch("services.search_service.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(BRAVE_API_KEY="test-key")

            queries = [f"query {i}" for i in range(10)]
            results = await service.search_batch(queries)

            # Should only execute max_queries_per_scan_run (3)
            assert len(results) == 3, (
                f"Expected 3 results (per-run limit), got {len(results)}"
            )
            # All should have succeeded (not None)
            assert all(r is not None for r in results)
