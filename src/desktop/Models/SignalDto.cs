using System.Text.Json.Serialization;

namespace CIMAS.Desktop.Models;

/// <summary>Signal DTO — read-only, mapped from API response.</summary>
public record SignalDto
{
    public Guid Id { get; init; }
    public string Title { get; init; } = string.Empty;
    public string Description { get; init; } = string.Empty;
    public string Summary { get; init; } = string.Empty;
    public SignalCategory Category { get; init; }
    public SignalPriority Priority { get; init; }
    public Guid CompetitorId { get; init; }
    public string CompetitorName { get; init; } = string.Empty;
    public Region Region { get; init; }
    public List<string> SourceUrls { get; init; } = new();
    public double ConfidenceScore { get; init; }
    public bool IsDuplicate { get; init; }
    public Guid? DuplicateOfId { get; init; }
    public bool IsArchived { get; init; }
    public DateTime CreatedAt { get; init; }
    public DateTime UpdatedAt { get; init; }
    public string CreatedByAgent { get; init; } = string.Empty;
    public List<ProcessingStep> ProcessingChain { get; init; } = new();
}

/// <summary>Signal processing chain entry for traceability.</summary>
public record ProcessingStep
{
    public string Agent { get; init; } = string.Empty;
    public string Action { get; init; } = string.Empty;
    public DateTime Timestamp { get; init; }
    public string? Details { get; init; }
}
