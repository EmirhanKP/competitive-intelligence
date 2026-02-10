using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Settings — Admin only. Manage email stakeholders, scan config, scoring weights.
/// </summary>
public partial class SettingsViewModel : BaseViewModel
{
    private readonly IApiService _apiService;

    [ObservableProperty]
    private List<string> _emailStakeholders = new();

    [ObservableProperty]
    private string _newEmail = string.Empty;

    public SettingsViewModel(IApiService apiService)
    {
        _apiService = apiService;
    }

    [RelayCommand]
    private async Task LoadSettingsAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            var result = await _apiService.GetAsync<SettingsDto>("settings/stakeholders");
            if (result?.EmailStakeholders is not null)
            {
                EmailStakeholders = result.EmailStakeholders;
            }
        }
        catch (Exception ex)
        {
            SetError($"Einstellungen konnten nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }

    [RelayCommand]
    private async Task SaveSettingsAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            await _apiService.PutAsync("settings/email_stakeholders",
                new { value = EmailStakeholders });
        }
        catch (Exception ex)
        {
            SetError($"Einstellungen konnten nicht gespeichert werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }
}
