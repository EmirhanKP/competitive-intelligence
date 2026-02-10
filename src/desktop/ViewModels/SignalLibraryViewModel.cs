using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Signal Library — main view for browsing, filtering, and editing signals.
/// </summary>
public partial class SignalLibraryViewModel : BaseViewModel
{
    private readonly IApiService _apiService;

    [ObservableProperty]
    private List<SignalDto> _signals = new();

    [ObservableProperty]
    private SignalDto? _selectedSignal;

    [ObservableProperty]
    private int _currentPage = 1;

    [ObservableProperty]
    private int _totalPages = 1;

    // Filters
    [ObservableProperty]
    private SignalPriority? _filterPriority;

    [ObservableProperty]
    private string? _filterCompetitor;

    [ObservableProperty]
    private string? _filterCategory;

    public SignalLibraryViewModel(IApiService apiService)
    {
        _apiService = apiService;
    }

    [RelayCommand]
    private async Task LoadSignalsAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            var result = await _apiService.GetAsync<PaginatedResult<SignalDto>>(
                $"signals?page={CurrentPage}&per_page=20");

            if (result is not null)
            {
                Signals = result.Items;
                TotalPages = result.TotalPages;
            }
        }
        catch (Exception ex)
        {
            SetError($"Signale konnten nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }

    [RelayCommand]
    private async Task RefreshAsync()
    {
        CurrentPage = 1;
        await LoadSignalsAsync();
    }
}
