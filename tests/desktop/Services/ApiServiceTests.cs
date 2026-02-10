using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using CIMAS.Desktop.Services;
using FluentAssertions;
using Moq;
using Xunit;

namespace CIMAS.Desktop.Tests.Services;

/// <summary>
/// Tests for <see cref="ApiService"/> — HTTP calls, retry logic, and deserialization.
/// </summary>
public class ApiServiceTests
{
    /// <summary>Simple DTO for testing deserialization.</summary>
    private record TestDto
    {
        public string Name { get; init; } = string.Empty;
        public int Value { get; init; }
    }

    /// <summary>
    /// A custom <see cref="HttpMessageHandler"/> that returns predefined responses.
    /// Allows tracking call count for retry verification.
    /// </summary>
    private class MockHttpMessageHandler : HttpMessageHandler
    {
        private readonly Queue<HttpResponseMessage> _responses = new();
        public int CallCount { get; private set; }

        public void EnqueueResponse(HttpResponseMessage response)
        {
            _responses.Enqueue(response);
        }

        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken)
        {
            CallCount++;

            if (_responses.Count == 0)
                throw new InvalidOperationException("No more queued responses.");

            return Task.FromResult(_responses.Dequeue());
        }
    }

    private static ApiService CreateApiService(
        MockHttpMessageHandler handler,
        Mock<IAuthService>? authServiceMock = null)
    {
        var authMock = authServiceMock ?? new Mock<IAuthService>();
        authMock
            .Setup(a => a.GetTokenSilentlyAsync())
            .ReturnsAsync("fake-bearer-token");

        var httpClient = new HttpClient(handler)
        {
            BaseAddress = new Uri("https://api.test.com/api/"),
        };

        return new ApiService(httpClient, authMock.Object);
    }

    [Fact]
    public async Task GetAsync_ShouldReturnDeserializedResult()
    {
        // Arrange
        var expected = new TestDto { Name = "Test Signal", Value = 42 };
        var handler = new MockHttpMessageHandler();
        handler.EnqueueResponse(new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = JsonContent.Create(expected, options: new JsonSerializerOptions
            {
                PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
            }),
        });

        var apiService = CreateApiService(handler);

        // Act
        var result = await apiService.GetAsync<TestDto>("signals/test");

        // Assert
        result.Should().NotBeNull();
        result!.Name.Should().Be("Test Signal");
        result.Value.Should().Be(42);
        handler.CallCount.Should().Be(1, "should succeed on first attempt");
    }

    [Fact]
    public async Task GetAsync_ShouldRetryOnFailure()
    {
        // Arrange — first call fails, second succeeds
        var expected = new TestDto { Name = "Retry Success", Value = 7 };
        var handler = new MockHttpMessageHandler();

        // First attempt: transient failure
        handler.EnqueueResponse(new HttpResponseMessage(HttpStatusCode.ServiceUnavailable));
        // Second attempt: success
        handler.EnqueueResponse(new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = JsonContent.Create(expected, options: new JsonSerializerOptions
            {
                PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
            }),
        });

        var apiService = CreateApiService(handler);

        // Act
        var result = await apiService.GetAsync<TestDto>("signals/retry-test");

        // Assert
        result.Should().NotBeNull();
        result!.Name.Should().Be("Retry Success");
        handler.CallCount.Should().Be(2, "should have retried once after failure");
    }

    [Fact]
    public async Task GetAsync_ShouldThrowAfterMaxRetries()
    {
        // Arrange — all 3 attempts fail
        var handler = new MockHttpMessageHandler();
        handler.EnqueueResponse(new HttpResponseMessage(HttpStatusCode.ServiceUnavailable));
        handler.EnqueueResponse(new HttpResponseMessage(HttpStatusCode.ServiceUnavailable));
        handler.EnqueueResponse(new HttpResponseMessage(HttpStatusCode.ServiceUnavailable));

        var apiService = CreateApiService(handler);

        // Act & Assert
        var act = () => apiService.GetAsync<TestDto>("signals/always-fails");

        await act.Should().ThrowAsync<HttpRequestException>(
            "should throw after exhausting all retry attempts");

        handler.CallCount.Should().Be(3, "should have attempted MaxRetries (3) times");
    }
}
