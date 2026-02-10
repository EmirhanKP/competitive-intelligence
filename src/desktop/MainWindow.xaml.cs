using System.Windows;

namespace CIMAS.Desktop;

/// <summary>
/// Main window — shell with sidebar navigation and content area.
/// DataContext is set in App.xaml.cs via DI.
/// </summary>
public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
    }
}
