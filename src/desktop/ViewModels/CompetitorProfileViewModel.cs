using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Competitor Profile — view competitor profiles with categorized signals.
/// </summary>
public partial class CompetitorProfileViewModel : BaseViewModel
{
    private readonly IApiService _apiService;

    [ObservableProperty]
    private List<CompetitorDto> _competitors = new();

    [ObservableProperty]
    private CompetitorDto? _selectedCompetitor;

    [ObservableProperty]
    private CompetitorProfileDto? _profile;

    public CompetitorProfileViewModel(IApiService apiService)
    {
        _apiService = apiService;
    }

    [RelayCommand]
    private async Task LoadCompetitorsAsync()
    {
        IsLoading = true;
        ClearError();

        try
        {
            var result = await _apiService.GetAsync<List<CompetitorDto>>("competitors");
            if (result is not null)
            {
                Competitors = result;
            }
        }
        catch (Exception ex)
        {
            SetError($"Wettbewerber konnten nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }

    partial void OnSelectedCompetitorChanged(CompetitorDto? value)
    {
        if (value is not null)
        {
            _ = LoadProfileAsync(value.Id);
        }
    }

    private async Task LoadProfileAsync(Guid competitorId)
    {
        IsLoading = true;
        ClearError();

        try
        {
            Profile = await _apiService.GetAsync<CompetitorProfileDto>(
                $"competitors/{competitorId}/profile");
        }
        catch (Exception ex)
        {
            SetError($"Profil konnte nicht geladen werden: {ex.Message}");
        }
        finally
        {
            IsLoading = false;
        }
    }
}
