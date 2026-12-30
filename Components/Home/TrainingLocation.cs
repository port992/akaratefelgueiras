namespace AKarateFelgueiras.Components.Home;

public sealed record TrainingLocation(
    string Id,
    string Name,
    string Address,
    string GooglePlaceId,
    string GoogleMapsQuery,
    string GoogleMapsEmbedUrl,
    bool IsReferenceOnly = false)
{
    public string MapLink
    {
        get
        {
            var query = Uri.EscapeDataString(GoogleMapsQuery);
            var placeId = Uri.EscapeDataString(GooglePlaceId);
            return IsReferenceOnly
                ? $"https://www.google.com/maps/search/?api=1&query={query}&query_place_id={placeId}"
                : $"https://www.google.com/maps/dir/?api=1&destination={query}&destination_place_id={placeId}";
        }
    }

    public string MapTitle => IsReferenceOnly
        ? $"Mapa de referência — {GoogleMapsQuery}"
        : $"Mapa — {Name}";
}
