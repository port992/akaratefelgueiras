namespace AKarateFelgueiras.Components.Home;

internal static class ActivitiesContent
{
    internal sealed record TechnicalMember(string Name, int Dan, string? CoachingGrade = null);
    internal sealed record TechnicalGroup(string Title, bool HasTptd, IReadOnlyList<TechnicalMember> Members);
    internal sealed record ExecutiveMember(string Role, string Name);
    internal sealed record ApproachPath(string Title, string Description);

    private const string Rui = "Rui Brochado";
    private const string Marcio = "Márcio Teixeira";
    private const string Luis = "Luis Brochado";
    private const string Rafael = "Rafael Teixeira";

    internal const string TechnicalIntroduction =
        "O Conselho Técnico reúne os cintos negros formados pela AKF. Integra treinadores detentores do Título Profissional de Treinador de Desporto (TPTD) do Instituto Português do Desporto e Juventude (IPDJ), bem como os restantes cintos negros que contribuem para a continuidade da formação e dos valores da associação.";

    internal static IReadOnlyList<TechnicalGroup> TechnicalGroups { get; } =
        Array.AsReadOnly(new TechnicalGroup[]
        {
            new("Treinadores com TPTD", true, Array.AsReadOnly(new TechnicalMember[]
            {
                new(Rui, 6, "II"),
                new(Marcio, 3, "I"),
                new("Isabel Teixeira", 3, "I"),
                new(Luis, 2, "I"),
                new("Lara Sousa", 2, "I"),
                new("António Teixeira", 1, "I")
            })),
            new("Restantes membros do Conselho Técnico", false, Array.AsReadOnly(new TechnicalMember[]
            {
                new("Adrião Costa", 4),
                new("Carlos Rodrigues", 1),
                new(Rafael, 1),
                new("Manuel Barbosa", 1),
                new("Luis Teixeira", 1)
            }))
        });

    internal const string ExecutiveIntroduction =
        "A direção executiva assegura a gestão da associação.";

    internal static IReadOnlyList<ExecutiveMember> ExecutiveMembers { get; } =
        Array.AsReadOnly(new ExecutiveMember[]
        {
            new("Presidente", $"Eng. {Marcio}"),
            new("Secretário", $"Eng. {Luis}"),
            new("Tesoureiro", $"Dr. {Rafael}")
        });

    internal const string FiscalCouncilPresident = "Sensei " + Rui;

    internal const string AthletesIntroduction =
        "Cada atleta encontra na AKF um percurso de aprendizagem acompanhado, desde o cinto branco até ao cinto negro, com apoio para continuar a evoluir para além dessa etapa. A equipa técnica acompanha o desenvolvimento técnico, físico e pessoal, incentiva a formação contínua e promove a perseverança, a resiliência e o respeito pelos valores tradicionais.";

    internal const string AthletesTransport =
        "A associação assegura transporte para as provas do calendário desportivo, de acordo com a disponibilidade e o número de atletas inscritos.";

    internal const string ApproachIntroduction =
        "Cada atleta tem motivações e objetivos próprios. Adaptamos o acompanhamento aos objetivos e ao ritmo de cada praticante, sem nos afastarmos da filosofia japonesa de melhoria contínua: a perfeição é um horizonte inatingível que nos convida a continuar a aprender.";

    internal static IReadOnlyList<ApproachPath> ApproachPaths { get; } =
        Array.AsReadOnly(new ApproachPath[]
        {
            new("Karaté tradicional", "Para quem procura aprofundar a técnica, a disciplina e os princípios e valores tradicionais do karaté."),
            new("Competição", "Acompanhamento especializado para quem pretende desenvolver competências e evoluir na vertente competitiva."),
            new("Tradição e competição", "Na filosofia da JKA, a tradição e a competição complementam-se e fazem parte do mesmo percurso de aprendizagem.")
        });
}
