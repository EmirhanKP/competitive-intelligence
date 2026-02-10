using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Weekly Overview — browse weekly reports.
/// </summary>
public partial class WeeklyOverviewViewModel : BaseViewModel
{
    private readonly IApiService _apiService;

    [ObservableProperty]
    private List<WeeklyReportDto> _reports = new();

    [ObservableProperty]
    private WeeklyReportDto? _selectedReport;

    public WeeklyOverviewViewModel(IApiService apiService)
    {
        _apiService = apiService;
    }

    [RelayCommand]
    private async Task LoadReportsAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            var result = await _apiService.GetAsync<PaginatedResult<WeeklyReportDto>>("weekly");
            if (result is not null)
            {
                Reports = result.Items;
            }
        }
        catch (Exception ex)
        {
            SetError($"Weekly Reports konnten nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }
}
