using System;
using System.Threading;
using System.Threading.Tasks;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CI_MAS.Desktop.Services;

namespace CI_MAS.Desktop.ViewModels;

/// <summary>
/// ViewModel for the connection error overlay when backend is unreachable.
/// Auto-retries every 30 seconds with countdown.
/// </summary>
public partial class ConnectionErrorViewModel : BaseViewModel
{
    private readonly IApiService _apiService;
    private readonly INavigationService _navigationService;
    private CancellationTokenSource? _autoRetryCts;

    [ObservableProperty]
    private string _errorDetails = string.Empty;

    [ObservableProperty]
    private int _countdownSeconds = 30;

    [ObservableProperty]
    private bool _isRetrying;

    [ObservableProperty]
    private bool _showDetails;

    public ConnectionErrorViewModel(IApiService apiService, INavigationService navigationService)
    {
        _apiService = apiService;
        _navigationService = navigationService;
    }

    public void StartAutoRetry()
    {
        _autoRetryCts?.Cancel();
        _autoRetryCts = new CancellationTokenSource();
        _ = AutoRetryLoopAsync(_autoRetryCts.Token);
    }

    public void StopAutoRetry()
    {
        _autoRetryCts?.Cancel();
        _autoRetryCts = null;
    }

    private async Task AutoRetryLoopAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            CountdownSeconds = 30;
            for (int i = 30; i > 0 && !ct.IsCancellationRequested; i--)
            {
                CountdownSeconds = i;
                await Task.Delay(1000, ct).ConfigureAwait(false);
            }

            if (!ct.IsCancellationRequested)
            {
                await RetryConnectionAsync();
            }
        }
    }

    [RelayCommand]
    private async Task RetryConnectionAsync()
    {
        IsRetrying = true;
        ClearError();

        try
        {
            var health = await _apiService.GetAsync<object>("api/health");
            if (health != null)
            {
                StopAutoRetry();
                _navigationService.NavigateTo("signals");
            }
        }
        catch (Exception ex)
        {
            ErrorDetails = $"Server: {ex.Message}";
        }
        finally
        {
            IsRetrying = false;
        }
    }

    [RelayCommand]
    private void ToggleDetails()
    {
        ShowDetails = !ShowDetails;
    }
}
