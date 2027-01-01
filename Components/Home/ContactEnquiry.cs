using System.ComponentModel.DataAnnotations;

namespace AKarateFelgueiras.Components.Home;

internal sealed class ContactEnquiry
{
    public const int NameLimit = 80;
    public const int EmailLimit = 254;
    public const int MessageLimit = 1000;

    [Required(ErrorMessage = "Introduz o teu nome.")]
    [StringLength(NameLimit, ErrorMessage = "O nome não pode exceder 80 caracteres.")]
    public string Name { get; set; } = string.Empty;

    [Required(ErrorMessage = "Introduz o teu endereço de e-mail.")]
    [EmailAddress(ErrorMessage = "Introduz um endereço de e-mail válido.")]
    [RegularExpression(@"^[^\s@]+@[^\s@]+$", ErrorMessage = "Introduz um endereço de e-mail válido.")]
    [StringLength(EmailLimit, ErrorMessage = "O e-mail não pode exceder 254 caracteres.")]
    public string Email { get; set; } = string.Empty;

    [Required(ErrorMessage = "Seleciona um assunto.")]
    public string Topic { get; set; } = string.Empty;

    [Required(ErrorMessage = "Escreve a tua mensagem.")]
    [StringLength(MessageLimit, MinimumLength = 10, ErrorMessage = "A mensagem deve ter entre 10 e 1000 caracteres.")]
    public string Message { get; set; } = string.Empty;

    // The static website prepares a draft only. Neither this model nor the
    // component sends email or writes contact data to browser storage.
    internal string CreateMailto()
    {
        var subject = $"AKF — {Topic}";
        var body = $"Nome: {Name.Trim()}\r\nE-mail: {Email.Trim()}\r\n\r\n{Message.Trim().ReplaceLineEndings("\r\n")}";
        return $"mailto:{ContactContent.Email}?subject={Uri.EscapeDataString(subject)}&body={Uri.EscapeDataString(body)}";
    }
}
