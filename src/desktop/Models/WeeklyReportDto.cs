namespace CIMAS.Desktop.Models;

/// <summary>Weekly report DTO.</summary>
public record WeeklyReportDto
{
    public Guid Id { get; init; }
    public int WeekNumber { get; init; }
    public int Year { get; init; }
    public DateTime GeneratedAt { get; init; }
    public WeeklyReportContent Content { get; init; } = new();
    public bool EmailSent { get; init; }
    public DateTime? SentAt { get; init; }
}

/// <summary>Structured weekly report content.</summary>
public record WeeklyReportContent
{
    public string ExecutiveSummary { get; init; } = string.Empty;
    public int TotalSignals { get; init; }
    public int RedSignals { get; init; }
    public int YellowSignals { get; init; }
    public int GreenSignals { get; init; }
    public List<string> KeyTrends { get; init; } = new();
    public List<SignalDto> NotableSignals { get; init; } = new();
}
