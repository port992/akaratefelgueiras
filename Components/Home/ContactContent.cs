namespace AKarateFelgueiras.Components.Home;

internal static class ContactContent
{
    internal const string Email = "akfelgueiras@gmail.com";
    internal const string Illustration = "akaratefelgueiras/67a155fec0f0fbe4033b836e703fe251.svg";

    internal sealed record ContactLink(string Icon, string Label, string Text, string Href);

    internal static IReadOnlyList<ContactLink> Links { get; } =
        Array.AsReadOnly(new ContactLink[]
        {
            new("mail", "E-mail", Email, "mailto:" + Email),
            new("phone", "Telefone", "+351 913 925 934", "tel:+351913925934"),
            new("instagram", "Instagram", "akarate.felgueiras", "https://www.instagram.com/akarate.felgueiras"),
            new("facebook", "Facebook", "akarate.felgueiras", "https://www.facebook.com/akarate.felgueiras"),
            new("globe", "Blog", "linktr.ee/akarate.felgueiras", "https://linktr.ee/akarate.felgueiras")
        });

    internal static IReadOnlyList<string> Topics { get; } =
        Array.AsReadOnly(new[]
        {
            "Informações sobre treinos",
            "Inscrições",
            "Competições",
            "Parcerias",
            "Outro assunto"
        });
}
