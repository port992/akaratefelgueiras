namespace AKarateFelgueiras.Components.Home;

/// <summary>A Hero photograph, independent of how its content is supplied.</summary>
/// <remarks>Use positive intrinsic image dimensions and descriptive alternative text.
/// Optional responsive candidates should describe the same photograph. MobileSourceSet
/// may supply an art-directed crop for the mobile 4:3 frame.</remarks>
public sealed record HeroSlide(
    string Source,
    string AlternativeText,
    int Width,
    int Height,
    string? SourceSet = null,
    string? Sizes = null,
    string? MobileSourceSet = null);
