using System;
using System.Globalization;
using System.Windows.Data;

namespace CI_MAS.Desktop.Converters;

/// <summary>
/// Converts DateTime to relative time string (e.g., "vor 2 Stunden", "Gestern").
/// </summary>
public class DateTimeToRelativeConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
    {
        if (value is not DateTime dateTime)
            return string.Empty;

        var now = DateTime.UtcNow;
        var diff = now - dateTime.ToUniversalTime();

        return diff.TotalMinutes switch
        {
            < 1 => "Gerade eben",
            < 60 => $"vor {(int)diff.TotalMinutes} Min.",
            < 1440 => $"vor {(int)diff.TotalHours} Std.",
            < 2880 => "Gestern",
            < 10080 => $"vor {(int)diff.TotalDays} Tagen",
            _ => dateTime.ToString("dd.MM.yyyy", CultureInfo.InvariantCulture)
        };
    }

    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotSupportedException();
}
