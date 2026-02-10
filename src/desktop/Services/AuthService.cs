using Microsoft.Identity.Client;

namespace CIMAS.Desktop.Services;

/// <summary>
/// MSAL-based authentication service for Entra ID.
/// </summary>
public class AuthService : IAuthService
{
    private readonly IPublicClientApplication _msalClient;
    private AuthenticationResult? _authResult;

    // TODO: Move to configuration
    private const string ClientId = "YOUR_CLIENT_ID";
    private const string TenantId = "YOUR_TENANT_ID";
    private const string Authority = $"https://login.microsoftonline.com/{TenantId}";
    private static readonly string[] Scopes = new[] { "api://cimas-backend/.default" };

    public AuthService()
    {
        _msalClient = PublicClientApplicationBuilder
            .Create(ClientId)
            .WithAuthority(Authority)
            .WithDefaultRedirectUri()
            .Build();
    }

    public bool IsAuthenticated => _authResult is not null && _authResult.ExpiresOn > DateTimeOffset.UtcNow;

    public string? CurrentUserName => _authResult?.Account?.Username;

    public string? CurrentUserEmail => _authResult?.Account?.Username;

    public async Task LoginAsync()
    {
        try
        {
            // Try silent auth first (cached token)
            var accounts = await _msalClient.GetAccountsAsync();
            _authResult = await _msalClient
                .AcquireTokenSilent(Scopes, accounts.FirstOrDefault())
                .ExecuteAsync();
        }
        catch (MsalUiRequiredException)
        {
            // Interactive login required
            _authResult = await _msalClient
                .AcquireTokenInteractive(Scopes)
                .WithPrompt(Prompt.SelectAccount)
                .ExecuteAsync();
        }
    }

    public async Task LogoutAsync()
    {
        var accounts = await _msalClient.GetAccountsAsync();
        foreach (var account in accounts)
        {
            await _msalClient.RemoveAsync(account);
        }
        _authResult = null;
    }

    public async Task<string?> GetTokenSilentlyAsync()
    {
        if (_authResult is null) return null;

        try
        {
            var accounts = await _msalClient.GetAccountsAsync();
            var result = await _msalClient
                .AcquireTokenSilent(Scopes, accounts.FirstOrDefault())
                .ExecuteAsync();
            _authResult = result;
            return result.AccessToken;
        }
        catch (MsalUiRequiredException)
        {
            return null;
        }
    }
}
