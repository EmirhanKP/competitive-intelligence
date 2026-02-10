using System.Windows;
using Microsoft.Extensions.DependencyInjection;
using CIMAS.Desktop.Services;
using CIMAS.Desktop.ViewModels;

namespace CIMAS.Desktop;

/// <summary>
/// Application entry point with dependency injection setup.
/// </summary>
public partial class App : Application
{
    private readonly ServiceProvider _serviceProvider;

    public App()
    {
        var services = new ServiceCollection();
        ConfigureServices(services);
        _serviceProvider = services.BuildServiceProvider();
    }

    public static ServiceProvider Services => ((App)Current)._serviceProvider;

    private static void ConfigureServices(IServiceCollection services)
    {
        // Services (Singleton — shared across app lifetime)
        services.AddSingleton<IAuthService, AuthService>();
        services.AddSingleton<INavigationService, NavigationService>();

        // HttpClient for API communication
        services.AddHttpClient<IApiService, ApiService>(client =>
        {
            // TODO: Load base URL from configuration
            client.BaseAddress = new Uri("http://localhost:8000/api/");
            client.Timeout = TimeSpan.FromSeconds(30);
        });

        // ViewModels (Transient — new instance per navigation)
        services.AddTransient<MainWindowViewModel>();
        services.AddTransient<SignalLibraryViewModel>();
        services.AddTransient<CompetitorProfileViewModel>();
        services.AddTransient<WeeklyOverviewViewModel>();
        services.AddTransient<DuplicateArchiveViewModel>();
        services.AddTransient<SettingsViewModel>();
        services.AddTransient<AuditLogViewModel>();
        services.AddTransient<LoginViewModel>();
    }

    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);

        var mainWindow = new MainWindow
        {
            DataContext = _serviceProvider.GetRequiredService<MainWindowViewModel>()
        };
        mainWindow.Show();
    }

    protected override void OnExit(ExitEventArgs e)
    {
        _serviceProvider.Dispose();
        base.OnExit(e);
    }
}
