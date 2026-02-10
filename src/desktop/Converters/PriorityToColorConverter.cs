using System.Globalization;
using System.Windows.Data;
using System.Windows.Media;
using CIMAS.Desktop.Models;

namespace CIMAS.Desktop.Converters;

/// <summary>Converts SignalPriority to Color for signal cards and badges.</summary>
public class PriorityToColorConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        if (value is SignalPriority priority)
        {
            return priority switch
            {
                SignalPriority.Red => Color.FromRgb(0xE5, 0x39, 0x35),    // #E53935
                SignalPriority.Yellow => Color.FromRgb(0xFD, 0xD8, 0x35), // #FDD835
                SignalPriority.Green => Color.FromRgb(0x43, 0xA0, 0x47),  // #43A047
                _ => Colors.Gray,
            };
        }
        return Colors.Gray;
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotSupportedException();
}

/// <summary>Converts SignalPriority to SolidColorBrush for XAML bindings.</summary>
public class PriorityToBrushConverter : IValueConverter
{
    private static readonly PriorityToColorConverter _colorConverter = new();

    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        var color = (Color)_colorConverter.Convert(value, typeof(Color), parameter, culture);
        return new SolidColorBrush(color);
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotSupportedException();
}
