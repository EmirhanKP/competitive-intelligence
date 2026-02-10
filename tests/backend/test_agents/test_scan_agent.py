"""Unit tests for ScanAgent — query generation and signal extraction with mocked LLM."""

import json
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from agents.scan_agent import extract_signals, generate_search_queries
from agents.state import ScanState


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _base_state() -> ScanState:
    """Create a minimal ScanState for testing."""
    return ScanState(
        competitor_id=str(uuid.uuid4()),
        competitor_name="ZF",
        competitor_aliases=["Sachs"],
        region="europe",
    )


# ──────────────────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────────────────

async def test_generate_search_queries() -> None:
    """generate_search_queries calls LLM and populates search_queries in state."""
    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(
        return_value=MagicMock(
            content=json.dumps([
                "ZF Sachs aftermarket M&A 2026",
                "ZF aftermarket Europe restructuring",
                "ZF Sachs new factory announcement",
            ])
        )
    )

    state = _base_state()

    with patch("agents.scan_agent.get_llm", return_value=mock_llm):
        with patch("agents.scan_agent._load_prompt", return_value="Generate queries for {competitor_name} {competitor_aliases} {region} max {max_queries}"):
            result = await generate_search_queries(state)

    # Verify search queries were populated
    assert "search_queries" in result
    assert len(result["search_queries"]) == 3
    assert "ZF Sachs aftermarket M&A 2026" in result["search_queries"]

    # Verify processing log was appended
    assert "processing_log" in result
    assert len(result["processing_log"]) >= 1
    last_log = result["processing_log"][-1]
    assert last_log["step"] == "generate_queries"
    assert last_log["agent"] == "ScanAgent"

    # Verify LLM was called once
    mock_llm.ainvoke.assert_called_once()


async def test_extract_signals() -> None:
    """extract_signals parses raw search results into SignalCandidates via mocked LLM."""
    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(
        return_value=MagicMock(
            content=json.dumps([
                {
                    "title": "ZF acquires aftermarket division",
                    "description": "Major acquisition in the European aftermarket sector.",
                    "summary": "ZF strengthens aftermarket position through acquisition.",
                    "category": "m_and_a",
                    "source_urls": ["https://example.com/zf-acquisition"],
                    "raw_content": "Full article text here...",
                    "confidence_score": 0.92,
                },
                {
                    "title": "ZF opens new distribution center",
                    "description": "New logistics facility in Eastern Europe.",
                    "summary": "ZF expands logistics capacity.",
                    "category": "storage_logistics",
                    "source_urls": ["https://example.com/zf-logistics"],
                    "raw_content": "Another article...",
                    "confidence_score": 0.78,
                },
            ])
        )
    )

    state = _base_state()
    state["raw_results"] = [
        {
            "web": {
                "results": [
                    {
                        "title": "ZF acquires aftermarket division",
                        "url": "https://example.com/zf-acquisition",
                        "description": "Major acquisition...",
                    },
                    {
                        "title": "ZF opens new distribution center",
                        "url": "https://example.com/zf-logistics",
                        "description": "New logistics...",
                    },
                ]
            }
        }
    ]

    with patch("agents.scan_agent.get_llm", return_value=mock_llm):
        with patch("agents.scan_agent._load_prompt", return_value="Extract signals for {competitor_name} {region}: {raw_results}"):
            result = await extract_signals(state)

    # Verify signals were parsed
    assert "parsed_signals" in result
    assert len(result["parsed_signals"]) == 2

    first_signal = result["parsed_signals"][0]
    assert first_signal["title"] == "ZF acquires aftermarket division"
    assert first_signal["category"] == "m_and_a"
    assert first_signal["source_urls"] == ["https://example.com/zf-acquisition"]
    assert first_signal["competitor_name"] == "ZF"
    assert first_signal["region"] == "europe"

    second_signal = result["parsed_signals"][1]
    assert second_signal["category"] == "storage_logistics"
    assert second_signal["confidence_score"] == 0.78

    # Verify processing log
    assert "processing_log" in result
    log_entry = result["processing_log"][-1]
    assert log_entry["step"] == "extract_signals"
    assert "2 signal candidates" in log_entry["details"]

    # Verify signals_found counter
    assert result["signals_found"] == 2


async def test_extract_signals_empty_raw_results() -> None:
    """extract_signals returns empty list when raw_results is empty."""
    state = _base_state()
    state["raw_results"] = []

    result = await extract_signals(state)

    assert result["parsed_signals"] == []


async def test_generate_search_queries_llm_error() -> None:
    """generate_search_queries handles LLM errors gracefully."""
    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(side_effect=RuntimeError("LLM API unavailable"))

    state = _base_state()

    with patch("agents.scan_agent.get_llm", return_value=mock_llm):
        with patch("agents.scan_agent._load_prompt", return_value="Generate queries for {competitor_name} {competitor_aliases} {region} max {max_queries}"):
            result = await generate_search_queries(state)

    # Should set empty queries, not crash
    assert result["search_queries"] == []
    # Should log the error
    assert "errors" in result
    assert len(result["errors"]) >= 1
    assert "Query generation failed" in result["errors"][0]
