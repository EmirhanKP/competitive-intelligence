"""Scoring service — maps signals to Red/Yellow/Green priority."""

from models.enums import CATEGORY_DEFAULT_PRIORITY, SignalCategory, SignalPriority


def get_default_priority(category: SignalCategory) -> SignalPriority:
    """Get default priority for a signal category from the CLAUDE.md matrix."""
    return CATEGORY_DEFAULT_PRIORITY.get(category, SignalPriority.YELLOW)


async def score_signal(
    title: str,
    description: str,
    category: SignalCategory,
) -> tuple[SignalPriority, float]:
    """
    Score a signal to determine priority.

    1. Apply category-based default priority from CLAUDE.md matrix
    2. (Future) Apply LLM contextual scoring for edge cases
    3. (Future) Incorporate admin feedback history

    Returns: (priority, confidence_score)
    """
    default_priority = get_default_priority(category)

    # For now, use category default. LLM scoring will be added in Phase 5.
    # Confidence is high for category-based defaults
    confidence = 0.85

    return default_priority, confidence
