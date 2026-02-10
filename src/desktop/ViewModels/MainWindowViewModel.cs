using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using CIMAS.Desktop.Services;

namespace CIMAS.Desktop.ViewModels;

/// <summary>
/// Main window ViewModel — manages navigation, user info, and current view.
/// </summary>
public partial class MainWindowViewModel : BaseViewModel
{
    private readonly INavigationService _navigationService;
    private readonly IAuthService _authService;

    [ObservableProperty]
    private object? _currentView;

    [ObservableProperty]
    private string _currentUserName = string.Empty;

    [ObservableProperty]
    private string _currentUserRole = string.Empty;

    [ObservableProperty]
    private NavigationItem? _selectedNavigationItem;

    public ObservableCollection<NavigationItem> NavigationItems { get; } = new();

    public MainWindowViewModel(INavigationService navigationService, IAuthService authService)
    {
        _navigationService = navigationService;
        _authService = authService;

        InitializeNavigation();
    }

    private void InitializeNavigation()
    {
        NavigationItems.Add(new NavigationItem("Signal Library", "SignalLibrary"));
        NavigationItems.Add(new NavigationItem("Competitors", "CompetitorProfile"));
        NavigationItems.Add(new NavigationItem("Weekly Reports", "WeeklyOverview"));
        NavigationItems.Add(new NavigationItem("Duplicate Archive", "DuplicateArchive"));

        // TODO: Show admin-only items based on role
        NavigationItems.Add(new NavigationItem("Settings", "Settings"));
        NavigationItems.Add(new NavigationItem("Audit Log", "AuditLog"));
    }

    partial void OnSelectedNavigationItemChanged(NavigationItem? value)
    {
        if (value is not null)
        {
            _navigationService.NavigateTo(value.ViewKey);
        }
    }

    [RelayCommand]
    private async Task LogoutAsync()
    {
        await _authService.LogoutAsync();
    }
}

/// <summary>
/// Navigation sidebar item.
/// </summary>
public record NavigationItem(string Label, string ViewKey, string Icon = "");
