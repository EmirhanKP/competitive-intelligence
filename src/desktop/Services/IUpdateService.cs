using System.Threading.Tasks;
using CI_MAS.Desktop.Models;

namespace CI_MAS.Desktop.Services;

/// <summary>
/// Service for checking and installing application updates via MSIX.
/// </summary>
public interface IUpdateService
{
    /// <summary>Check Azure Blob manifest for available updates.</summary>
    Task<UpdateInfo?> CheckForUpdateAsync();

    /// <summary>Download and install an update.</summary>
    Task DownloadAndInstallAsync(UpdateInfo updateInfo);
}
