namespace AKarateFelgueiras.Components.Home;

internal static class HeroContent
{
    // Keep the first slide aligned with the early responsive preload in
    // wwwroot/index.html. Subsequent slides are not preloaded.
    internal static IReadOnlyList<HeroSlide> Slides { get; } = Array.AsReadOnly(new[]
    {
        new HeroSlide(
            Source: "akaratefelgueiras/optimized/dojo-1613.webp",
            AlternativeText: "Imagem Dojo Escola Secundária de Felgueiras",
            Width: 1613,
            Height: 1210,
            SourceSet: "akaratefelgueiras/optimized/dojo-480.webp 480w, akaratefelgueiras/optimized/dojo-807.webp 807w, akaratefelgueiras/optimized/dojo-1200.webp 1200w, akaratefelgueiras/optimized/dojo-1613.webp 1613w",
            Sizes: "(max-width: 375px) 90.55434038vw, (max-width: 480px) 92.40238815vw, (max-width: 768px) 90.7523455vw, (max-width: 1024px) 92.81489881vw, (min-width: 1366px) 1184px, 86.63996528vw")
    });
}
