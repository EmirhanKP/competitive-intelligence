namespace CIMAS.Desktop.Models;

/// <summary>Competitor DTO.</summary>
public record CompetitorDto
{
    public Guid Id { get; init; }
    public string Name { get; init; } = string.Empty;
    public List<string> Aliases { get; init; } = new();
    public Region Region { get; init; }
    public bool IsActive { get; init; }
}

/// <summary>Full competitor profile with categorized signal summaries.</summary>
public record CompetitorProfileDto
{
    public Guid CompetitorId { get; init; }
    public string CompetitorName { get; init; } = string.Empty;
    public List<CategorySummary> Categories { get; init; } = new();
}

/// <summary>Category summary within a competitor profile.</summary>
public record CategorySummary
{
    public SignalCategory Category { get; init; }
    public string Summary { get; init; } = string.Empty;
    public int SignalCount { get; init; }
    public List<SignalDto> Signals { get; init; } = new();
}
