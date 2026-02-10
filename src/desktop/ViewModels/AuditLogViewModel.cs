using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Audit Log — Admin only. View all system changes.
/// </summary>
public partial class AuditLogViewModel : BaseViewModel
{
    private readonly IApiService _apiService;

    [ObservableProperty]
    private List<AuditLogEntryDto> _entries = new();

    [ObservableProperty]
    private int _currentPage = 1;

    [ObservableProperty]
    private int _totalPages = 1;

    public AuditLogViewModel(IApiService apiService)
    {
        _apiService = apiService;
    }

    [RelayCommand]
    private async Task LoadEntriesAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            var result = await _apiService.GetAsync<PaginatedResult<AuditLogEntryDto>>(
                $"audit-log?page={CurrentPage}&per_page=50");

            if (result is not null)
            {
                Entries = result.Items;
                TotalPages = result.TotalPages;
            }
        }
        catch (Exception ex)
        {
            SetError($"Audit-Log konnte nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }
}
