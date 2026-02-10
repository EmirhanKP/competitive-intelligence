namespace CIMAS.Desktop.Services;

/// <summary>
/// Authentication service — MSAL integration with Microsoft Entra ID.
/// </summary>
public interface IAuthService
{
    bool IsAuthenticated { get; }
    string? CurrentUserName { get; }
    string? CurrentUserEmail { get; }
    Task LoginAsync();
    Task LogoutAsync();
    Task<string?> GetTokenSilentlyAsync();
}
