namespace AKarateFelgueiras.Components.Home;

/// <summary>A Hero photograph, independent of how its content is supplied.</summary>
/// <remarks>Use positive intrinsic image dimensions and descriptive alternative text.
/// Optional responsive candidates should describe the same photograph.</remarks>
public sealed record HeroSlide(
    string Source,
    string AlternativeText,
    int Width,
    int Height,
    string? SourceSet = null,
    string? Sizes = null);
