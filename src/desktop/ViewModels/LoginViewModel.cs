using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Login — MSAL authentication via Entra ID.
/// </summary>
public partial class LoginViewModel : BaseViewModel
{
    private readonly IAuthService _authService;

    [ObservableProperty]
    private bool _isAuthenticating;

    public LoginViewModel(IAuthService authService)
    {
        _authService = authService;
    }

    [RelayCommand]
    private async Task LoginAsync()
    {
        IsAuthenticating = true;
        ClearError();

        try
        {
            await _authService.LoginAsync();
        }
        catch (Exception ex)
        {
            SetError($"Anmeldung fehlgeschlagen: {ex.Message}");
        }
        finally
        {
            IsAuthenticating = false;
        }
    }
}
