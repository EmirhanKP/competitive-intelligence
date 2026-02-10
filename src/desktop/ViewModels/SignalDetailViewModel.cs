using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading.Tasks;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CI_MAS.Desktop.Models;
using CI_MAS.Desktop.Services;

namespace CI_MAS.Desktop.ViewModels;

/// <summary>
/// ViewModel for full signal detail view with admin edit capability.
/// </summary>
public partial class SignalDetailViewModel : BaseViewModel
{
    private readonly IApiService _apiService;
    private readonly IAuthService _authService;

    [ObservableProperty]
    private SignalDto? _signal;

    [ObservableProperty]
    private bool _isEditing;

    [ObservableProperty]
    private string _editTitle = string.Empty;

    [ObservableProperty]
    private string _editDescription = string.Empty;

    [ObservableProperty]
    private string _editSummary = string.Empty;

    [ObservableProperty]
    private string _editCategory = string.Empty;

    [ObservableProperty]
    private string _editPriority = string.Empty;

    public bool IsAdmin => _authService.CurrentUser?.Role == UserRole.Admin;

    public SignalDetailViewModel(IApiService apiService, IAuthService authService)
    {
        _apiService = apiService;
        _authService = authService;
    }

    [RelayCommand]
    private async Task LoadSignalAsync(string signalId)
    {
        IsLoading = true;
        ClearError();

        try
        {
            Signal = await _apiService.GetAsync<SignalDto>($"api/signals/{signalId}");
            if (Signal != null)
            {
                EditTitle = Signal.Title;
                EditDescription = Signal.Description;
                EditSummary = Signal.Summary ?? string.Empty;
                EditCategory = Signal.Category;
                EditPriority = Signal.Priority.ToString();
            }
        }
        catch (Exception ex)
        {
            SetError($"Signal konnte nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }

    [RelayCommand]
    private void StartEditing()
    {
        if (!IsAdmin) return;
        IsEditing = true;
    }

    [RelayCommand]
    private void CancelEditing()
    {
        IsEditing = false;
        if (Signal != null)
        {
            EditTitle = Signal.Title;
            EditDescription = Signal.Description;
            EditSummary = Signal.Summary ?? string.Empty;
            EditCategory = Signal.Category;
            EditPriority = Signal.Priority.ToString();
        }
    }

    [RelayCommand]
    private async Task SaveChangesAsync()
    {
        if (Signal == null || !IsAdmin) return;

        IsLoading = true;
        ClearError();

        try
        {
            var update = new Dictionary<string, object?>
            {
                ["title"] = EditTitle,
                ["description"] = EditDescription,
                ["summary"] = EditSummary,
                ["category"] = EditCategory,
                ["priority"] = EditPriority
            };

            var updated = await _apiService.PutAsync<SignalDto>($"api/signals/{Signal.Id}", update);
            if (updated != null)
            {
                Signal = updated;
            }
            IsEditing = false;
        }
        catch (Exception ex)
        {
            SetError($"Speichern fehlgeschlagen: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }

    [RelayCommand]
    private static void OpenUrl(string url)
    {
        if (!string.IsNullOrWhiteSpace(url))
        {
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
        }
    }
}
