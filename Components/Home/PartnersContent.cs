namespace AKarateFelgueiras.Components.Home;

internal static class PartnersContent
{
    internal sealed record PartnerLogo(
        string Name, string Source, int Width, int Height,
        string? SourceSet = null, string? Sizes = null);

    internal static IReadOnlyList<PartnerLogo> Logos { get; } =
        Array.AsReadOnly(new PartnerLogo[]
        {
            new("IPDJ", "akaratefelgueiras/4c47014fa82eac20af853cdd9c4000f0.webp", 617, 159),
            new("FNKP", "akaratefelgueiras/20f2d6b51af1d3f9b778607ec44e986e.webp", 320, 160),
            new("Câmara Municipal de Felgueiras", "akaratefelgueiras/62cd82cda2a48a75f32f866c0d398a48.webp", 503, 230),
            new("JKA", "akaratefelgueiras/e29c4648041d6430fb7374098ecb92a0.webp", 222, 105),
            new("UKSP", "akaratefelgueiras/953704569063fc59c9908e432ebf8208.webp", 228, 306,
                "akaratefelgueiras/21574107d123c385b6b22854c4ddacda.webp 152w, akaratefelgueiras/953704569063fc59c9908e432ebf8208.webp 228w",
                "(min-width: 1000px) 90px, 72px")
        });
}
