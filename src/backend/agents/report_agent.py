"""ReportAgent — generates structured weekly summary reports.

Single responsibility: Takes week's signals → generates structured summary →
key trends, notable signals, competitor movements. Outputs structured JSON
for storage + HTML for email.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage

from agents.llm import get_llm
from agents.state import ProcessingLogEntry, WeeklyReportState
from config.logging_config import get_logger
from services.template_service import render_weekly_summary

logger = get_logger("report_agent")

_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def _group_signals_by_competitor(signals: list[dict]) -> str:
    """Group signals by competitor for the prompt."""
    groups: dict[str, list[dict]] = {}
    for sig in signals:
        name = sig.get("competitor_name", "Unknown")
        groups.setdefault(name, []).append(sig)

    output_parts = []
    for competitor, sigs in groups.items():
        output_parts.append(f"\n### {competitor} ({len(sigs)} signals)")
        for s in sigs:
            priority = s.get("priority", "?")
            title = s.get("title", "Untitled")
            category = s.get("category", "?")
            output_parts.append(f"  - [{priority}] {title} ({category})")

    return "\n".join(output_parts)


def _compute_competitor_stats(signals: list[dict]) -> list[dict]:
    """Compute signal count stats per competitor."""
    stats: dict[str, dict] = {}
    for sig in signals:
        name = sig.get("competitor_name", "Unknown")
        if name not in stats:
            stats[name] = {"name": name, "red": 0, "yellow": 0, "green": 0, "total": 0}
        priority = sig.get("priority", "").upper()
        if priority == "RED":
            stats[name]["red"] += 1
        elif priority == "YELLOW":
            stats[name]["yellow"] += 1
        elif priority == "GREEN":
            stats[name]["green"] += 1
        stats[name]["total"] += 1

    return sorted(stats.values(), key=lambda x: x["total"], reverse=True)


async def generate_weekly_report(state: WeeklyReportState) -> WeeklyReportState:
    """Generate the weekly intelligence report.

    Flow:
    1. Aggregate signal statistics
    2. LLM generates executive summary, notable signals, trends
    3. Render HTML email template
    4. Package everything into report content
    """
    signals = state.get("signals", [])
    week = state.get("week_number", 0)
    year = state.get("year", 0)

    # Compute statistics
    red_count = sum(1 for s in signals if s.get("priority", "").upper() == "RED")
    yellow_count = sum(1 for s in signals if s.get("priority", "").upper() == "YELLOW")
    green_count = sum(1 for s in signals if s.get("priority", "").upper() == "GREEN")
    total = len(signals)

    competitor_stats = _compute_competitor_stats(signals)
    signals_grouped = _group_signals_by_competitor(signals)

    # LLM generates the report content
    llm = get_llm()
    prompt_template = _load_prompt("weekly_summary.txt")
    prompt = prompt_template.format(
        week=week,
        year=year,
        total_signals=total,
        red_count=red_count,
        yellow_count=yellow_count,
        green_count=green_count,
        signals_grouped=signals_grouped,
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        llm_output = json.loads(response.content)
    except Exception as e:
        logger.error("Weekly report LLM generation failed: %s", e)
        llm_output = {
            "executive_summary": [f"Report generation encountered an error: {e}"],
            "notable_signals": [],
            "trending_categories": [],
            "competitor_highlights": [],
        }
        state["errors"] = state.get("errors", [])
        state["errors"].append(f"LLM report generation failed: {e}")

    # Build state
    state["executive_summary"] = llm_output.get("executive_summary", [])
    state["competitor_stats"] = competitor_stats
    state["notable_signals"] = llm_output.get("notable_signals", [])
    state["trending_categories"] = llm_output.get("trending_categories", [])
    state["competitor_highlights"] = llm_output.get("competitor_highlights", [])
    state["total_signals"] = total

    # Package full report content
    report_content = {
        "executive_summary": state["executive_summary"],
        "competitor_stats": competitor_stats,
        "notable_signals": state["notable_signals"],
        "trending_categories": state["trending_categories"],
        "competitor_highlights": state["competitor_highlights"],
        "total_signals": total,
        "red_count": red_count,
        "yellow_count": yellow_count,
        "green_count": green_count,
    }
    state["report_content"] = report_content

    # Render HTML email
    try:
        html = render_weekly_summary(
            report_data=report_content,
            week_number=week,
            year=year,
        )
        state["report_html"] = html
    except Exception as e:
        logger.error("Weekly email template rendering failed: %s", e)
        state["report_html"] = ""
        state["errors"] = state.get("errors", [])
        state["errors"].append(f"Email rendering failed: {e}")

    state["processing_log"] = state.get("processing_log", [])
    state["processing_log"].append(ProcessingLogEntry(
        step="generate_report",
        agent="ReportAgent",
        timestamp=datetime.now(timezone.utc).isoformat(),
        details=(
            f"Generated KW{week}/{year} report. "
            f"Total signals: {total} (R:{red_count}/Y:{yellow_count}/G:{green_count}). "
            f"Competitors: {len(competitor_stats)}."
        ),
    ))

    logger.info(
        "Weekly report generated: KW%d/%d — %d signals, %d competitors",
        week, year, total, len(competitor_stats),
    )

    return state
