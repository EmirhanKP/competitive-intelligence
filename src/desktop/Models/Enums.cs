namespace CIMAS.Desktop.Models;

/// <summary>Signal priority levels — mirror backend enums.</summary>
public enum SignalPriority
{
    Red,
    Yellow,
    Green,
}

/// <summary>User roles — mirror backend RBAC.</summary>
public enum UserRole
{
    Admin,
    Viewer,
}

/// <summary>Geographic regions.</summary>
public enum Region
{
    Europe,
    NorthAmerica,
    Asia,
}

/// <summary>Signal categories — all 24 from CLAUDE.md.</summary>
public enum SignalCategory
{
    // Red priority
    MAndA,
    StockStatus,
    Restructuring,
    NewFactories,
    TechTrends,
    RegionalStrategies,
    InvestorInfluence,
    JointVentures,
    TechPartnerships,
    CorporateVision,
    SalesDivestitures,
    MarketSegmentation,
    SpecificInnovations,
    StorageLogistics,

    // Yellow priority
    RevenueGrowth,
    Profitability,
    PricingPositioning,
    BrandManagement,
    TalentPoaching,
    ManagementChanges,
    DigitalServicesTraining,

    // Green priority
    ProductPortfolio,
    ProductionStrategy,
    OeInfluenceAftermarket,
}
