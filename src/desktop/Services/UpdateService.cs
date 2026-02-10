using System;
using System.Diagnostics;
using System.IO;
using System.Net.Http;
using System.Reflection;
using System.Security.Cryptography;
using System.Text.Json;
using System.Threading.Tasks;
using CI_MAS.Desktop.Models;

namespace CI_MAS.Desktop.Services;

/// <summary>
/// Checks Azure Blob manifest for updates, downloads MSIX, verifies hash, installs.
/// </summary>
public class UpdateService : IUpdateService
{
    private readonly HttpClient _httpClient;
    private readonly string _manifestUrl;

    public UpdateService(HttpClient httpClient, string manifestUrl)
    {
        _httpClient = httpClient;
        _manifestUrl = manifestUrl;
    }

    public async Task<UpdateInfo?> CheckForUpdateAsync()
    {
        try
        {
            var response = await _httpClient.GetStringAsync(_manifestUrl);
            var manifest = JsonSerializer.Deserialize<UpdateInfo>(response, new JsonSerializerOptions
            {
                PropertyNameCaseInsensitive = true
            });

            if (manifest == null) return null;

            var currentVersion = Assembly.GetExecutingAssembly().GetName().Version;
            var remoteVersion = Version.Parse(manifest.Version);

            if (remoteVersion > currentVersion)
            {
                return manifest;
            }

            return null;
        }
        catch
        {
            // Silently fail — update check is non-critical
            return null;
        }
    }

    public async Task DownloadAndInstallAsync(UpdateInfo updateInfo)
    {
        var tempPath = Path.Combine(Path.GetTempPath(), $"CI-MAS.Desktop.{updateInfo.Version}.msix");

        // Download MSIX
        using (var response = await _httpClient.GetAsync(updateInfo.DownloadUrl))
        {
            response.EnsureSuccessStatusCode();
            await using var fileStream = File.Create(tempPath);
            await response.Content.CopyToAsync(fileStream);
        }

        // Verify SHA256 hash
        if (!string.IsNullOrEmpty(updateInfo.Sha256Hash))
        {
            var fileHash = await ComputeFileHashAsync(tempPath);
            if (!string.Equals(fileHash, updateInfo.Sha256Hash, StringComparison.OrdinalIgnoreCase))
            {
                File.Delete(tempPath);
                throw new InvalidOperationException("Update file hash mismatch — download may be corrupted.");
            }
        }

        // Launch MSIX installer and exit
        Process.Start(new ProcessStartInfo(tempPath) { UseShellExecute = true });
        Environment.Exit(0);
    }

    private static async Task<string> ComputeFileHashAsync(string filePath)
    {
        using var sha256 = SHA256.Create();
        await using var stream = File.OpenRead(filePath);
        var hash = await sha256.ComputeHashAsync(stream);
        return BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();
    }
}
