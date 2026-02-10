using System.Globalization;
using System.Windows.Media;
using CIMAS.Desktop.Converters;
using CIMAS.Desktop.Models;
using FluentAssertions;
using Xunit;

namespace CIMAS.Desktop.Tests.Converters;

/// <summary>
/// Tests for <see cref="PriorityToColorConverter"/> — ensures correct color mapping
/// for the Red/Yellow/Green signal priority system.
/// </summary>
public class PriorityToColorConverterTests
{
    private readonly PriorityToColorConverter _converter = new();

    [Fact]
    public void Convert_Red_ShouldReturnRedColor()
    {
        // Arrange & Act
        var result = _converter.Convert(
            SignalPriority.Red,
            typeof(Color),
            parameter: null!,
            CultureInfo.InvariantCulture);

        // Assert — expected: #E53935
        result.Should().BeOfType<Color>();
        var color = (Color)result;
        color.R.Should().Be(0xE5);
        color.G.Should().Be(0x39);
        color.B.Should().Be(0x35);
    }

    [Fact]
    public void Convert_Yellow_ShouldReturnYellowColor()
    {
        // Arrange & Act
        var result = _converter.Convert(
            SignalPriority.Yellow,
            typeof(Color),
            parameter: null!,
            CultureInfo.InvariantCulture);

        // Assert — expected: #FDD835
        result.Should().BeOfType<Color>();
        var color = (Color)result;
        color.R.Should().Be(0xFD);
        color.G.Should().Be(0xD8);
        color.B.Should().Be(0x35);
    }

    [Fact]
    public void Convert_Green_ShouldReturnGreenColor()
    {
        // Arrange & Act
        var result = _converter.Convert(
            SignalPriority.Green,
            typeof(Color),
            parameter: null!,
            CultureInfo.InvariantCulture);

        // Assert — expected: #43A047
        result.Should().BeOfType<Color>();
        var color = (Color)result;
        color.R.Should().Be(0x43);
        color.G.Should().Be(0xA0);
        color.B.Should().Be(0x47);
    }

    [Fact]
    public void Convert_InvalidValue_ShouldReturnGray()
    {
        // Arrange & Act — pass a non-SignalPriority value
        var result = _converter.Convert(
            "invalid",
            typeof(Color),
            parameter: null!,
            CultureInfo.InvariantCulture);

        // Assert
        result.Should().BeOfType<Color>();
        var color = (Color)result;
        color.Should().Be(Colors.Gray);
    }
}
