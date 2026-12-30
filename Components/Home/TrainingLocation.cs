namespace AKarateFelgueiras.Components.Home;

public sealed record TrainingLocation(
    string Id,
    string Name,
    string Locality,
    string Address,
    string? GooglePlaceId,
    string GoogleMapsQuery,
    string GoogleMapsEmbedUrl,
    bool IsReferenceOnly = false)
{
    public string MapLink
    {
        get
        {
            var query = Uri.EscapeDataString(GoogleMapsQuery);
            var placeIdParameter = string.IsNullOrWhiteSpace(GooglePlaceId)
                ? string.Empty
                : $"&{(IsReferenceOnly ? "query" : "destination")}_place_id={Uri.EscapeDataString(GooglePlaceId)}";
            return IsReferenceOnly
                ? $"https://www.google.com/maps/search/?api=1&query={query}{placeIdParameter}"
                : $"https://www.google.com/maps/dir/?api=1&destination={query}{placeIdParameter}";
        }
    }

    public string MapTitle => IsReferenceOnly
        ? $"Mapa de referência — {GoogleMapsQuery}"
        : $"Mapa — {Name}";
}
