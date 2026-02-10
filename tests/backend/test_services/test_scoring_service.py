"""Unit tests for the scoring service — category-to-priority mapping."""

from models.enums import SignalCategory, SignalPriority
from services.scoring_service import get_default_priority, score_signal


# ──────────────────────────────────────────────────────────
# Tests for get_default_priority
# ──────────────────────────────────────────────────────────

def test_red_category_returns_red_priority() -> None:
    """Red categories (M&A, Restructuring, etc.) must map to RED priority."""
    red_categories = [
        SignalCategory.M_AND_A,
        SignalCategory.STOCK_STATUS,
        SignalCategory.RESTRUCTURING,
        SignalCategory.NEW_FACTORIES,
        SignalCategory.TECH_TRENDS,
        SignalCategory.REGIONAL_STRATEGIES,
        SignalCategory.INVESTOR_INFLUENCE,
        SignalCategory.JOINT_VENTURES,
        SignalCategory.TECH_PARTNERSHIPS,
        SignalCategory.CORPORATE_VISION,
        SignalCategory.SALES_DIVESTITURES,
        SignalCategory.MARKET_SEGMENTATION,
        SignalCategory.SPECIFIC_INNOVATIONS,
        SignalCategory.STORAGE_LOGISTICS,
    ]
    for cat in red_categories:
        priority = get_default_priority(cat)
        assert priority == SignalPriority.RED, (
            f"Expected RED for category {cat.value}, got {priority.value}"
        )


def test_yellow_category_returns_yellow_priority() -> None:
    """Yellow categories (Revenue, Profitability, etc.) must map to YELLOW priority."""
    yellow_categories = [
        SignalCategory.REVENUE_GROWTH,
        SignalCategory.PROFITABILITY,
        SignalCategory.PRICING_POSITIONING,
        SignalCategory.BRAND_MANAGEMENT,
        SignalCategory.TALENT_POACHING,
        SignalCategory.MANAGEMENT_CHANGES,
        SignalCategory.DIGITAL_SERVICES_TRAINING,
    ]
    for cat in yellow_categories:
        priority = get_default_priority(cat)
        assert priority == SignalPriority.YELLOW, (
            f"Expected YELLOW for category {cat.value}, got {priority.value}"
        )


def test_green_category_returns_green_priority() -> None:
    """Green categories (Product Portfolio, etc.) must map to GREEN priority."""
    green_categories = [
        SignalCategory.PRODUCT_PORTFOLIO,
        SignalCategory.PRODUCTION_STRATEGY,
        SignalCategory.OE_INFLUENCE_AFTERMARKET,
    ]
    for cat in green_categories:
        priority = get_default_priority(cat)
        assert priority == SignalPriority.GREEN, (
            f"Expected GREEN for category {cat.value}, got {priority.value}"
        )


def test_unknown_category_defaults_to_yellow() -> None:
    """Unknown/unmapped category should default to YELLOW.

    This tests the fallback behavior of CATEGORY_DEFAULT_PRIORITY.get().
    Since all 24 categories are mapped, we test by calling get_default_priority
    with a mock category. We monkey-patch the dict for this test.
    """
    from models import enums

    # Save original and temporarily remove one entry
    original = enums.CATEGORY_DEFAULT_PRIORITY.copy()
    test_cat = SignalCategory.M_AND_A  # Known to be RED normally

    try:
        del enums.CATEGORY_DEFAULT_PRIORITY[test_cat]
        priority = get_default_priority(test_cat)
        assert priority == SignalPriority.YELLOW, (
            f"Expected YELLOW fallback for unmapped category, got {priority.value}"
        )
    finally:
        # Restore original mapping
        enums.CATEGORY_DEFAULT_PRIORITY.update(original)


# ──────────────────────────────────────────────────────────
# Tests for score_signal (async)
# ──────────────────────────────────────────────────────────

async def test_score_signal_returns_priority_and_confidence() -> None:
    """score_signal returns a (priority, confidence) tuple."""
    priority, confidence = await score_signal(
        title="ZF acquires rival company",
        description="Major M&A activity in the aftermarket.",
        category=SignalCategory.M_AND_A,
    )
    assert priority == SignalPriority.RED
    assert isinstance(confidence, float)
    assert 0.0 <= confidence <= 1.0
