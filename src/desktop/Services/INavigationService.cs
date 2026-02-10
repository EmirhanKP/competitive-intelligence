namespace CIMAS.Desktop.Services;

/// <summary>
/// Navigation service — manages current view in the shell ContentControl.
/// </summary>
public interface INavigationService
{
    void NavigateTo(string viewKey);
    void GoBack();
    event Action<object>? CurrentViewChanged;
}
