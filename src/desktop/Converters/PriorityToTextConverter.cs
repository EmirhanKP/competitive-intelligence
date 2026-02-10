using System;
using System.Globalization;
using System.Windows.Data;
using CI_MAS.Desktop.Models;

namespace CI_MAS.Desktop.Converters;

/// <summary>
/// Converts SignalPriority enum to localized display text.
/// </summary>
public class PriorityToTextConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        if (value is SignalPriority priority)
        {
            return priority switch
            {
                SignalPriority.Red => "Rot",
                SignalPriority.Yellow => "Gelb",
                SignalPriority.Green => "Grün",
                _ => "Unbekannt"
            };
        }
        return "Unbekannt";
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotSupportedException();
}
