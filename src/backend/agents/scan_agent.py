"""ScanAgent — discovers competitive intelligence signals via Brave Search.

Single responsibility: Takes competitor + region → generates search queries →
calls Brave Search → parses results into raw signal candidates.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage

from agents.llm import get_llm
from agents.state import ProcessingLogEntry, ScanState, SignalCandidate
from agents.tools import get_search_service
from config.logging_config import get_logger

logger = get_logger("scan_agent")

_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _load_prompt(name: str) -> str:
    """Load a prompt template from the prompts directory."""
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


async def generate_search_queries(state: ScanState) -> ScanState:
    """Generate targeted search queries for a competitor/region pair."""
    llm = get_llm()
    prompt_template = _load_prompt("scan_queries.txt")

    prompt = prompt_template.format(
        competitor_name=state["competitor_name"],
        competitor_aliases=", ".join(state.get("competitor_aliases", [])),
        region=state["region"],
        max_queries=5,
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        queries = json.loads(response.content)
        if not isinstance(queries, list):
            queries = [queries]

        state["search_queries"] = queries[:5]
        state["processing_log"] = state.get("processing_log", [])
        state["processing_log"].append(ProcessingLogEntry(
            step="generate_queries",
            agent="ScanAgent",
            timestamp=datetime.now(timezone.utc).isoformat(),
            details=f"Generated {len(state['search_queries'])} search queries",
        ))
        logger.info(
            "Generated %d queries for %s/%s",
            len(state["search_queries"]),
            state["competitor_name"],
            state["region"],
        )
    except Exception as e:
        logger.error("Query generation failed for %s: %s", state["competitor_name"], e)
        state["errors"] = state.get("errors", [])
        state["errors"].append(f"Query generation failed: {e}")
        state["search_queries"] = []

    return state


async def execute_searches(state: ScanState) -> ScanState:
    """Execute Brave Search queries with rate limiting."""
    search_service = get_search_service()
    queries = state.get("search_queries", [])

    if not queries:
        state["raw_results"] = []
        return state

    results = await search_service.search_batch(queries)

    state["raw_results"] = [r for r in results if r is not None]
    state["queries_used"] = len(queries)

    state["processing_log"] = state.get("processing_log", [])
    state["processing_log"].append(ProcessingLogEntry(
        step="execute_searches",
        agent="ScanAgent",
        timestamp=datetime.now(timezone.utc).isoformat(),
        details=f"Executed {len(queries)} queries, got {len(state['raw_results'])} results",
    ))

    logger.info(
        "Search complete for %s/%s: %d/%d queries returned results",
        state["competitor_name"],
        state["region"],
        len(state["raw_results"]),
        len(queries),
    )

    return state


async def extract_signals(state: ScanState) -> ScanState:
    """Parse raw search results into structured signal candidates via LLM."""
    llm = get_llm()
    prompt_template = _load_prompt("signal_extraction.txt")
    raw_results = state.get("raw_results", [])

    if not raw_results:
        state["parsed_signals"] = []
        return state

    # Flatten search results into a readable format for the LLM
    results_text = ""
    for i, result in enumerate(raw_results):
        web_results = result.get("web", {}).get("results", [])
        for item in web_results[:5]:  # Top 5 per query
            results_text += (
                f"\n--- Result {i + 1} ---\n"
                f"Title: {item.get('title', 'N/A')}\n"
                f"URL: {item.get('url', 'N/A')}\n"
                f"Description: {item.get('description', 'N/A')}\n"
            )

    prompt = prompt_template.format(
        competitor_name=state["competitor_name"],
        region=state["region"],
        raw_results=results_text,
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        signals = json.loads(response.content)
        if not isinstance(signals, list):
            signals = []

        parsed: list[SignalCandidate] = []
        for sig in signals:
            parsed.append(SignalCandidate(
                title=sig.get("title", ""),
                description=sig.get("description", ""),
                summary=sig.get("summary", ""),
                category=sig.get("category", ""),
                competitor_id=state["competitor_id"],
                competitor_name=state["competitor_name"],
                region=state["region"],
                source_urls=sig.get("source_urls", []),
                raw_content=sig.get("raw_content", ""),
                confidence_score=sig.get("confidence_score", 0.7),
            ))

        state["parsed_signals"] = parsed
        state["signals_found"] = len(parsed)

        state["processing_log"] = state.get("processing_log", [])
        state["processing_log"].append(ProcessingLogEntry(
            step="extract_signals",
            agent="ScanAgent",
            timestamp=datetime.now(timezone.utc).isoformat(),
            details=f"Extracted {len(parsed)} signal candidates",
        ))

        logger.info(
            "Extracted %d signals for %s/%s",
            len(parsed),
            state["competitor_name"],
            state["region"],
        )

    except Exception as e:
        logger.error("Signal extraction failed for %s: %s", state["competitor_name"], e)
        state["errors"] = state.get("errors", [])
        state["errors"].append(f"Signal extraction failed: {e}")
        state["parsed_signals"] = []

    return state
