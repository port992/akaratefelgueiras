namespace AKarateFelgueiras.Components.Home;

public sealed record HistoryMilestone(
    string Label,
    string Title,
    string Description,
    string? DateTime = null);
