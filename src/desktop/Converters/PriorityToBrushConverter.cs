using System;
using System.Globalization;
using System.Windows.Data;
using System.Windows.Media;
using CI_MAS.Desktop.Models;

namespace CI_MAS.Desktop.Converters;

/// <summary>
/// Converts SignalPriority enum to a SolidColorBrush for WPF binding.
/// </summary>
public class PriorityToBrushConverter : IValueConverter
{
    private static readonly SolidColorBrush RedBrush = new((Color)ColorConverter.ConvertFromString("#E53935"));
    private static readonly SolidColorBrush YellowBrush = new((Color)ColorConverter.ConvertFromString("#FDD835"));
    private static readonly SolidColorBrush GreenBrush = new((Color)ColorConverter.ConvertFromString("#43A047"));
    private static readonly SolidColorBrush DefaultBrush = new((Color)ColorConverter.ConvertFromString("#9E9E9E"));

    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        if (value is SignalPriority priority)
        {
            return priority switch
            {
                SignalPriority.Red => RedBrush,
                SignalPriority.Yellow => YellowBrush,
                SignalPriority.Green => GreenBrush,
                _ => DefaultBrush
            };
        }
        return DefaultBrush;
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotSupportedException();
}
