using System.Globalization;
using System.Windows;
using System.Windows.Data;
using CIMAS.Desktop.Models;

namespace CIMAS.Desktop.Converters;

/// <summary>Admin → Visible, Viewer → Collapsed. For admin-only UI sections.</summary>
public class RoleToVisibilityConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
        => value is UserRole.Admin ? Visibility.Visible : Visibility.Collapsed;

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotSupportedException();
}
