using CIMAS.Desktop.Models;
using CIMAS.Desktop.Services;
using CIMAS.Desktop.ViewModels;
using FluentAssertions;
using Moq;
using Xunit;

namespace CIMAS.Desktop.Tests.ViewModels;

/// <summary>
/// Tests for <see cref="SignalLibraryViewModel"/> — signal loading, filtering, and state management.
/// </summary>
public class SignalLibraryViewModelTests
{
    private readonly Mock<IApiService> _mockApiService;
    private readonly SignalLibraryViewModel _viewModel;

    public SignalLibraryViewModelTests()
    {
        _mockApiService = new Mock<IApiService>();
        _viewModel = new SignalLibraryViewModel(_mockApiService.Object);
    }

    [Fact]
    public async Task LoadSignals_ShouldPopulateSignalsList()
    {
        // Arrange
        var expectedSignals = new List<SignalDto>
        {
            new()
            {
                Id = Guid.NewGuid(),
                Title = "ZF acquires rival",
                Description = "Major M&A activity",
                Summary = "ZF strengthens position",
                Category = SignalCategory.MAndA,
                Priority = SignalPriority.Red,
                CompetitorId = Guid.NewGuid(),
                Region = Region.Europe,
                SourceUrls = new List<string> { "https://example.com/article" },
                ConfidenceScore = 0.92,
                CreatedByAgent = "scan_agent",
                ProcessingChain = new List<ProcessingStep>(),
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow,
            },
            new()
            {
                Id = Guid.NewGuid(),
                Title = "Tenneco new product line",
                Description = "Green signal",
                Summary = "Product expansion",
                Category = SignalCategory.ProductPortfolio,
                Priority = SignalPriority.Green,
                CompetitorId = Guid.NewGuid(),
                Region = Region.NorthAmerica,
                SourceUrls = new List<string> { "https://example.com/article2" },
                ConfidenceScore = 0.85,
                CreatedByAgent = "scan_agent",
                ProcessingChain = new List<ProcessingStep>(),
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow,
            },
        };

        var paginatedResult = new PaginatedResult<SignalDto>
        {
            Items = expectedSignals,
            Total = 2,
            Page = 1,
            PerPage = 20,
            TotalPages = 1,
        };

        _mockApiService
            .Setup(api => api.GetAsync<PaginatedResult<SignalDto>>(
                It.IsAny<string>(),
                It.IsAny<CancellationToken>()))
            .ReturnsAsync(paginatedResult);

        // Act
        await _viewModel.LoadSignalsAsyncCommand.ExecuteAsync(null);

        // Assert
        _viewModel.Signals.Should().HaveCount(2);
        _viewModel.Signals[0].Title.Should().Be("ZF acquires rival");
        _viewModel.Signals[1].Title.Should().Be("Tenneco new product line");
        _viewModel.TotalPages.Should().Be(1);
    }

    [Fact]
    public async Task LoadSignals_ShouldSetIsLoadingDuringFetch()
    {
        // Arrange
        var loadingStates = new List<bool>();

        _viewModel.PropertyChanged += (_, args) =>
        {
            if (args.PropertyName == nameof(SignalLibraryViewModel.IsLoading))
            {
                loadingStates.Add(_viewModel.IsLoading);
            }
        };

        var tcs = new TaskCompletionSource<PaginatedResult<SignalDto>?>();

        _mockApiService
            .Setup(api => api.GetAsync<PaginatedResult<SignalDto>>(
                It.IsAny<string>(),
                It.IsAny<CancellationToken>()))
            .Returns(tcs.Task);

        // Act — start loading (will block on the TCS)
        var loadTask = _viewModel.LoadSignalsAsyncCommand.ExecuteAsync(null);

        // IsLoading should be true now
        _viewModel.IsLoading.Should().BeTrue("IsLoading should be true while fetching");

        // Complete the API call
        tcs.SetResult(new PaginatedResult<SignalDto>
        {
            Items = new List<SignalDto>(),
            Total = 0,
            Page = 1,
            PerPage = 20,
            TotalPages = 1,
        });

        await loadTask;

        // IsLoading should be false after completion
        _viewModel.IsLoading.Should().BeFalse("IsLoading should be false after fetch completes");

        // Should have toggled: true -> false
        loadingStates.Should().Contain(true, "IsLoading should have been true during fetch");
        loadingStates.Should().Contain(false, "IsLoading should have been false after fetch");
    }

    [Fact]
    public async Task Filter_ShouldRefreshSignals()
    {
        // Arrange
        var filteredSignals = new List<SignalDto>
        {
            new()
            {
                Id = Guid.NewGuid(),
                Title = "Filtered Signal",
                Description = "Only red",
                Summary = "Red priority only",
                Category = SignalCategory.Restructuring,
                Priority = SignalPriority.Red,
                CompetitorId = Guid.NewGuid(),
                Region = Region.Europe,
                SourceUrls = new List<string> { "https://example.com/filtered" },
                ConfidenceScore = 0.90,
                CreatedByAgent = "scan_agent",
                ProcessingChain = new List<ProcessingStep>(),
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow,
            },
        };

        _mockApiService
            .Setup(api => api.GetAsync<PaginatedResult<SignalDto>>(
                It.IsAny<string>(),
                It.IsAny<CancellationToken>()))
            .ReturnsAsync(new PaginatedResult<SignalDto>
            {
                Items = filteredSignals,
                Total = 1,
                Page = 1,
                PerPage = 20,
                TotalPages = 1,
            });

        // Act — RefreshAsync resets page to 1 and reloads
        await _viewModel.RefreshAsyncCommand.ExecuteAsync(null);

        // Assert
        _viewModel.CurrentPage.Should().Be(1);
        _viewModel.Signals.Should().HaveCount(1);
        _viewModel.Signals[0].Title.Should().Be("Filtered Signal");

        _mockApiService.Verify(
            api => api.GetAsync<PaginatedResult<SignalDto>>(
                It.Is<string>(s => s.Contains("signals")),
                It.IsAny<CancellationToken>()),
            Times.Once);
    }
}
