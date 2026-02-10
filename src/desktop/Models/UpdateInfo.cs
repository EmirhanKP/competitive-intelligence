namespace CI_MAS.Desktop.Models;

/// <summary>
/// DTO for update manifest information from Azure Blob.
/// </summary>
public class UpdateInfo
{
    public string Version { get; set; } = string.Empty;
    public string DownloadUrl { get; set; } = string.Empty;
    public string ReleaseNotes { get; set; } = string.Empty;
    public string MinRequiredVersion { get; set; } = string.Empty;
    public string Sha256Hash { get; set; } = string.Empty;
}
