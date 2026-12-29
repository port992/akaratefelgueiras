namespace AKarateFelgueiras.Components.Home;

// Editorial content is kept separate from presentation so a future content
// provider can supply it without changing either Razor component.
internal static class HistoryContent
{
    internal const string Title = "A nossa história";

    internal static IReadOnlyList<string> Paragraphs { get; } = new string[]
    {
        "A história da Associação de Karaté de Felgueiras remonta a 9 de janeiro de 1979, data que marca o início da prática de karaté-do Shotokan no concelho.",
        "Nos anos que se seguiram, a modalidade manteve-se presente em Felgueiras, embora num percurso marcado por sucessivas mudanças de treinador e alguma intermitência na prática e nos treinos. Em 1986, inicia-se uma nova etapa com o surgimento do Shotokan Karate-do Felgueiras (SKF).",
        "A posterior dissolução do SKF deu origem a vários clubes de karaté, entre os quais a Associação de Karaté de Felgueiras. Foi neste contexto que, a 15 de junho de 1995, três antigos elementos do SKF — Rui Filipe Brochado, José Duarte Pereira e José Luiz Mariño — constituíram oficialmente a AKF.",
        "Hoje, a associação dá continuidade a este legado, preservando a tradição do karaté-do Shotokan da linha JKA e promovendo o desenvolvimento técnico, pessoal e ético dos seus praticantes."
    };

    internal static IReadOnlyList<HistoryMilestone> Milestones { get; } = new HistoryMilestone[]
    {
        new("1979", "As origens", "Início da prática de karaté-do Shotokan em Felgueiras.", "1979-01-09"),
        new("1986", "Uma nova etapa", "Surgimento do Shotokan Karate-do Felgueiras (SKF), após um período de prática intermitente.", "1986"),
        new("1995", "O nascimento da AKF", "Na sequência da dissolução do SKF, são constituídos vários clubes, entre os quais a Associação de Karaté de Felgueiras.", "1995-06-15"),
        new("Hoje", "A continuidade de um legado", "Preservação e transmissão dos valores do karaté tradicional às novas gerações.")
    };
}
