"""ScoreAgent — assigns Red/Yellow/Green priority to signals.

Single responsibility: Takes deduplicated signals → applies category-based
default priority → LLM contextual analysis for edge cases → returns
scored signals with priority and confidence.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage

from agents.llm import get_mini_llm
from agents.state import ProcessingLogEntry, ScanState, ScoredSignal
from config.logging_config import get_logger
from models.enums import CATEGORY_DEFAULT_PRIORITY, SignalCategory, SignalPriority

logger = get_logger("score_agent")

_PROMPTS_DIR = Path(__file__).parent / "prompts"


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def _get_default_priority(category_str: str) -> SignalPriority:
    """Map category string to default priority from CLAUDE.md matrix."""
    try:
        category = SignalCategory(category_str)
        return CATEGORY_DEFAULT_PRIORITY.get(category, SignalPriority.YELLOW)
    except ValueError:
        return SignalPriority.YELLOW


async def _llm_contextual_score(
    title: str,
    description: str,
    category: str,
    default_priority: str,
    competitor_name: str,
    region: str,
) -> dict:
    """Use LLM to check if the default priority should be adjusted."""
    llm = get_mini_llm()
    prompt_template = _load_prompt("scoring_analysis.txt")

    prompt = prompt_template.format(
        title=title,
        description=description,
        category=category,
        default_priority=default_priority,
        competitor_name=competitor_name,
        region=region,
    )

    try:
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        return json.loads(response.content)
    except Exception as e:
        logger.warning("LLM scoring failed for '%s': %s", title, e)
        return {
            "recommended_priority": default_priority,
            "priority_changed": False,
            "change_reasoning": f"LLM scoring failed: {e}",
            "confidence_score": 0.75,
            "uncertainty_flag": True,
            "uncertainty_reason": "LLM scoring unavailable",
        }


async def score_signals(state: ScanState) -> ScanState:
    """Score all deduplicated signals with priority assignment.

    Flow:
    1. Apply category-based default priority
    2. Run LLM contextual analysis for potential adjustments
    3. Return scored signals with priority and confidence
    """
    deduped = state.get("deduplicated_signals", [])
    if not deduped:
        state["scored_signals"] = []
        return state

    scored: list[ScoredSignal] = []
    priority_changes = 0

    for signal in deduped:
        category = signal.get("category", "")
        default_priority = _get_default_priority(category)

        # LLM contextual scoring
        scoring_result = await _llm_contextual_score(
            title=signal.get("title", ""),
            description=signal.get("description", ""),
            category=category,
            default_priority=default_priority.value,
            competitor_name=signal.get("competitor_name", ""),
            region=signal.get("region", ""),
        )

        final_priority = scoring_result.get("recommended_priority", default_priority.value)
        if scoring_result.get("priority_changed", False):
            priority_changes += 1
            logger.info(
                "Priority adjusted for '%s': %s → %s (%s)",
                signal.get("title", ""),
                default_priority.value,
                final_priority,
                scoring_result.get("change_reasoning", ""),
            )

        scored.append(ScoredSignal(
            title=signal.get("title", ""),
            description=signal.get("description", ""),
            summary=signal.get("summary", ""),
            category=category,
            competitor_id=signal.get("competitor_id", ""),
            competitor_name=signal.get("competitor_name", ""),
            region=signal.get("region", ""),
            source_urls=signal.get("source_urls", []),
            raw_content=signal.get("raw_content", ""),
            priority=final_priority,
            confidence_score=scoring_result.get("confidence_score", 0.85),
            embedding=signal.get("embedding", []),
            is_duplicate=False,
            duplicate_of_id=None,
        ))

    state["scored_signals"] = scored

    state["processing_log"] = state.get("processing_log", [])
    state["processing_log"].append(ProcessingLogEntry(
        step="score",
        agent="ScoreAgent",
        timestamp=datetime.now(timezone.utc).isoformat(),
        details=(
            f"Scored {len(scored)} signals. "
            f"Priority changes: {priority_changes}. "
            f"Red: {sum(1 for s in scored if s.get('priority') == 'RED')}. "
            f"Yellow: {sum(1 for s in scored if s.get('priority') == 'YELLOW')}. "
            f"Green: {sum(1 for s in scored if s.get('priority') == 'GREEN')}."
        ),
    ))

    logger.info(
        "Scoring complete for %s: %d signals scored, %d priority changes",
        state.get("competitor_name", ""),
        len(scored),
        priority_changes,
    )

    return state
