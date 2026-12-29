namespace AKarateFelgueiras.Components.Home;

public sealed class HistoryMilestone(string label, string title, string description, string? isoDate = null)
{
    public string Label { get; } = label;
    public string Title { get; } = title;
    public string Description { get; } = description;
    public string? IsoDate { get; } = isoDate;
}
