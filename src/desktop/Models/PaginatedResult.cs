namespace CIMAS.Desktop.Models;

/// <summary>Generic paginated response wrapper — mirrors backend PaginatedResponse.</summary>
public record PaginatedResult<T>
{
    public List<T> Items { get; init; } = new();
    public int Total { get; init; }
    public int Page { get; init; }
    public int PerPage { get; init; }
    public int TotalPages { get; init; }
}
