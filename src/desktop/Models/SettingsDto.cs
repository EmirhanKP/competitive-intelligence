namespace CIMAS.Desktop.Models;

/// <summary>System settings DTO.</summary>
public record SettingsDto
{
    public List<string>? EmailStakeholders { get; init; }
    public Dictionary<string, object>? ScanConfig { get; init; }
    public Dictionary<string, double>? ScoringWeights { get; init; }
}
