namespace CIMAS.Desktop.Services;

/// <summary>
/// Central API client — all backend communication goes through this service.
/// No caching. Always fresh data from the server.
/// </summary>
public interface IApiService
{
    Task<T?> GetAsync<T>(string endpoint, CancellationToken cancellationToken = default);
    Task<T?> PostAsync<T>(string endpoint, object? body, CancellationToken cancellationToken = default);
    Task<T?> PutAsync<T>(string endpoint, object? body, CancellationToken cancellationToken = default);
    Task PutAsync(string endpoint, object? body, CancellationToken cancellationToken = default);
    Task DeleteAsync(string endpoint, CancellationToken cancellationToken = default);
    Task<bool> CheckHealthAsync(CancellationToken cancellationToken = default);
}
