using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Duplicate Archive — view and manage archived duplicate signals.
/// </summary>
public partial class DuplicateArchiveViewModel : BaseViewModel
{
    private readonly IApiService _apiService;

    [ObservableProperty]
    private List<SignalDto> _duplicates = new();

    public DuplicateArchiveViewModel(IApiService apiService)
    {
        _apiService = apiService;
    }

    [RelayCommand]
    private async Task LoadDuplicatesAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            var result = await _apiService.GetAsync<PaginatedResult<SignalDto>>("signals/duplicates");
            if (result is not null)
            {
                Duplicates = result.Items;
            }
        }
        catch (Exception ex)
        {
            SetError($"Duplikate konnten nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }

    [RelayCommand]
    private async Task RestoreDuplicateAsync(Guid signalId)
    {
        try
        {
            await _apiService.PostAsync<object>($"signals/{signalId}/restore", null);
            await LoadDuplicatesAsync();
        }
        catch (Exception ex)
        {
            SetError($"Duplikat konnte nicht wiederhergestellt werden: {ex.Message}");
        }
    }
}
