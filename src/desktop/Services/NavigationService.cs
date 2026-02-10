using Microsoft.Extensions.DependencyInjection;
using CIMAS.Desktop.ViewModels;

namespace CIMAS.Desktop.Services;

/// <summary>
/// ViewModel-first navigation service.
/// </summary>
public class NavigationService : INavigationService
{
    private readonly IServiceProvider _serviceProvider;
    private readonly Stack<object> _navigationStack = new();

    public event Action<object>? CurrentViewChanged;

    public NavigationService(IServiceProvider serviceProvider)
    {
        _serviceProvider = serviceProvider;
    }

    public void NavigateTo(string viewKey)
    {
        var viewModel = ResolveViewModel(viewKey);
        if (viewModel is not null)
        {
            _navigationStack.Push(viewModel);
            CurrentViewChanged?.Invoke(viewModel);
        }
    }

    public void GoBack()
    {
        if (_navigationStack.Count > 1)
        {
            _navigationStack.Pop();
            var previous = _navigationStack.Peek();
            CurrentViewChanged?.Invoke(previous);
        }
    }

    private object? ResolveViewModel(string viewKey) => viewKey switch
    {
        "SignalLibrary" => _serviceProvider.GetService<SignalLibraryViewModel>(),
        "CompetitorProfile" => _serviceProvider.GetService<CompetitorProfileViewModel>(),
        "WeeklyOverview" => _serviceProvider.GetService<WeeklyOverviewViewModel>(),
        "DuplicateArchive" => _serviceProvider.GetService<DuplicateArchiveViewModel>(),
        "Settings" => _serviceProvider.GetService<SettingsViewModel>(),
        "AuditLog" => _serviceProvider.GetService<AuditLogViewModel>(),
        "Login" => _serviceProvider.GetService<LoginViewModel>(),
        _ => null,
    };
}
