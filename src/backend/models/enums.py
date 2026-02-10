"""All enums used across the CI-MAS system."""

import enum


class SignalPriority(str, enum.Enum):
    """Signal priority levels — Red/Yellow/Green."""

    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"


class SignalCategory(str, enum.Enum):
    """All 24 signal categories from CLAUDE.md."""

    # Red priority categories
    M_AND_A = "m_and_a"
    STOCK_STATUS = "stock_status"
    RESTRUCTURING = "restructuring"
    NEW_FACTORIES = "new_factories"
    TECH_TRENDS = "tech_trends"
    REGIONAL_STRATEGIES = "regional_strategies"
    INVESTOR_INFLUENCE = "investor_influence"
    JOINT_VENTURES = "joint_ventures"
    TECH_PARTNERSHIPS = "tech_partnerships"
    CORPORATE_VISION = "corporate_vision"
    SALES_DIVESTITURES = "sales_divestitures"
    MARKET_SEGMENTATION = "market_segmentation"
    SPECIFIC_INNOVATIONS = "specific_innovations"
    STORAGE_LOGISTICS = "storage_logistics"

    # Yellow priority categories
    REVENUE_GROWTH = "revenue_growth"
    PROFITABILITY = "profitability"
    PRICING_POSITIONING = "pricing_positioning"
    BRAND_MANAGEMENT = "brand_management"
    TALENT_POACHING = "talent_poaching"
    MANAGEMENT_CHANGES = "management_changes"
    DIGITAL_SERVICES_TRAINING = "digital_services_training"

    # Green priority categories
    PRODUCT_PORTFOLIO = "product_portfolio"
    PRODUCTION_STRATEGY = "production_strategy"
    OE_INFLUENCE_AFTERMARKET = "oe_influence_aftermarket"


class Region(str, enum.Enum):
    """Geographic regions."""

    EUROPE = "europe"
    NORTH_AMERICA = "north_america"
    ASIA = "asia"


class UserRole(str, enum.Enum):
    """User roles for RBAC."""

    ADMIN = "admin"
    VIEWER = "viewer"


class AuditAction(str, enum.Enum):
    """Audit log action types."""

    EDIT_SIGNAL = "edit_signal"
    CHANGE_PRIORITY = "change_priority"
    RESTORE_DUPLICATE = "restore_duplicate"
    DELETE_DUPLICATE = "delete_duplicate"
    ARCHIVE_SIGNAL = "archive_signal"
    UPDATE_SETTINGS = "update_settings"
    USER_LOGIN = "user_login"


class ScanRunStatus(str, enum.Enum):
    """Daily scan run status."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


# Default priority mapping: category → default priority
CATEGORY_DEFAULT_PRIORITY: dict[SignalCategory, SignalPriority] = {
    # Red
    SignalCategory.M_AND_A: SignalPriority.RED,
    SignalCategory.STOCK_STATUS: SignalPriority.RED,
    SignalCategory.RESTRUCTURING: SignalPriority.RED,
    SignalCategory.NEW_FACTORIES: SignalPriority.RED,
    SignalCategory.TECH_TRENDS: SignalPriority.RED,
    SignalCategory.REGIONAL_STRATEGIES: SignalPriority.RED,
    SignalCategory.INVESTOR_INFLUENCE: SignalPriority.RED,
    SignalCategory.JOINT_VENTURES: SignalPriority.RED,
    SignalCategory.TECH_PARTNERSHIPS: SignalPriority.RED,
    SignalCategory.CORPORATE_VISION: SignalPriority.RED,
    SignalCategory.SALES_DIVESTITURES: SignalPriority.RED,
    SignalCategory.MARKET_SEGMENTATION: SignalPriority.RED,
    SignalCategory.SPECIFIC_INNOVATIONS: SignalPriority.RED,
    SignalCategory.STORAGE_LOGISTICS: SignalPriority.RED,
    # Yellow
    SignalCategory.REVENUE_GROWTH: SignalPriority.YELLOW,
    SignalCategory.PROFITABILITY: SignalPriority.YELLOW,
    SignalCategory.PRICING_POSITIONING: SignalPriority.YELLOW,
    SignalCategory.BRAND_MANAGEMENT: SignalPriority.YELLOW,
    SignalCategory.TALENT_POACHING: SignalPriority.YELLOW,
    SignalCategory.MANAGEMENT_CHANGES: SignalPriority.YELLOW,
    SignalCategory.DIGITAL_SERVICES_TRAINING: SignalPriority.YELLOW,
    # Green
    SignalCategory.PRODUCT_PORTFOLIO: SignalPriority.GREEN,
    SignalCategory.PRODUCTION_STRATEGY: SignalPriority.GREEN,
    SignalCategory.OE_INFLUENCE_AFTERMARKET: SignalPriority.GREEN,
}
