namespace AKarateFelgueiras.Components.Home;

// Single source of truth for the timetable, location cards, and printable view.
// To update a map, use Google Maps > Partilhar > Incorporar um mapa; copy the
// iframe's src URL. Keep the query and (when known) Place ID in sync with that point.
internal static class TrainingScheduleContent
{
    private const string FelgueirasSchool = "escola-secundaria";
    private const string Horus = "horus";
    private const string GymnoLixa = "gymnolixa";
    private const string VilaCovaSchool = "escola-vila-cova";

    internal static IReadOnlyList<TrainingLocation> Locations { get; } = Array.AsReadOnly<TrainingLocation>(
    [
        new(FelgueirasSchool, "Escola Secundária de Felgueiras", "Felgueiras",
            "Av. Dr. Manuel de Faria e Sousa, 4610-178 Felgueiras",
            "ChIJhYFmKr7rJA0R2PzzAFcv0oY", "Escola Secundária de Felgueiras",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2994.7661920311193!2d-8.203040264110863!3d41.35743544403096!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24ebbe2a668185%3A0x86d22f5700f3fcd8!2sEscola%20Secund%C3%A1ria%20de%20Felgueiras!5e0!3m2!1spt-PT!2spt!4v1798637434097!5m2!1spt-PT!2spt"),
        new(Horus, "Ginásio Hórus", "Felgueiras",
            "Av. Dr. Leonardo Coimbra, 8, 4610-105 Felgueiras",
            "ChIJ-V61GpbrJA0RxOX4KGejLZU", "Hórus Ginásio Health Club, Felgueiras",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d4753.513352958665!2d-8.201272042128357!3d41.362661340270456!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24eb961ab55ef9%3A0x952da36728f8e5c4!2sH%C3%B3rus%20Gin%C3%A1sio%20Health%20Club!5e0!3m2!1spt-PT!2spt!4v1798637170331!5m2!1spt-PT!2spt"),
        new(GymnoLixa, "Ginásio GymnoLixa", "Lixa",
            "Largo do Terreiro, 54, R/C Cave, 4615-687 Lixa",
            "ChIJwfMv69rrJA0RQYdBbgvRQ_U", "Gymnolixa Ginásio, Lixa",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d23973.133921605648!2d-8.141365466137703!3d41.316656752533625!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24ebdaeb2ff3c1%3A0xf543d10b6e418741!2sGymnolixa%20Gin%C3%A1sio!5e0!3m2!1spt-PT!2spt!4v1798637261120!5m2!1spt-PT!2spt"),
        new(VilaCovaSchool, "Antiga Escola Primária de Vila Cova da Lixa", "Lixa",
            "Rua da Boavista 160, Vila Cova da Lixa",
            null, "Rua da Boavista 160, Vila Cova da Lixa",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2995.8592821124353!2d-8.157701087849649!3d41.33367318592728!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24eaeacc7856f7%3A0x21688974e1a4ae43!2sRua%20da%20Boavista%20160%2C%20Vila%20Cova%20da%20Lixa!5e0!3m2!1spt-PT!2spt!4v1798637395143!5m2!1spt-PT!2spt")
    ]);

    internal static IReadOnlyList<string> Localities { get; } = Array.AsReadOnly(
        Locations.Select(location => location.Locality)
            .Distinct(StringComparer.Ordinal)
            .OrderBy(locality => locality, StringComparer.Ordinal)
            .ToArray());

    internal static IReadOnlyList<TrainingSession> Sessions { get; } = Array.AsReadOnly<TrainingSession>(
    [
        new(DayOfWeek.Monday, TrainingDiscipline.TraditionalKarate, new(19, 15), new(20, 45), FelgueirasSchool),
        new(DayOfWeek.Tuesday, TrainingDiscipline.KarateKids, new(19, 0), new(20, 0), Horus),
        new(DayOfWeek.Tuesday, TrainingDiscipline.SelfDefense, new(20, 0), new(21, 0), Horus),
        new(DayOfWeek.Wednesday, TrainingDiscipline.KarateKids, new(19, 0), new(20, 0), GymnoLixa),
        new(DayOfWeek.Wednesday, TrainingDiscipline.TraditionalKarate, new(19, 15), new(20, 45), FelgueirasSchool),
        new(DayOfWeek.Thursday, TrainingDiscipline.TraditionalKarate, new(19, 0), new(20, 0), VilaCovaSchool),
        new(DayOfWeek.Friday, TrainingDiscipline.KarateKids, new(19, 0), new(20, 0), Horus),
        new(DayOfWeek.Saturday, TrainingDiscipline.KarateKids, new(10, 30), new(11, 30), GymnoLixa),
        new(DayOfWeek.Saturday, TrainingDiscipline.TraditionalKarate, new(17, 0), new(18, 30), VilaCovaSchool)
    ]);

    internal static TrainingLocation Location(string id) => Locations.Single(location => location.Id == id);

    internal static string DisciplineName(TrainingDiscipline discipline) => discipline switch
    {
        TrainingDiscipline.TraditionalKarate => "Karaté Tradicional",
        TrainingDiscipline.KarateKids => "Karaté Kids",
        TrainingDiscipline.SelfDefense => "Defesa Pessoal",
        _ => throw new ArgumentOutOfRangeException(nameof(discipline))
    };

    internal static string DayName(DayOfWeek day) => day switch
    {
        DayOfWeek.Monday => "Segunda",
        DayOfWeek.Tuesday => "Terça",
        DayOfWeek.Wednesday => "Quarta",
        DayOfWeek.Thursday => "Quinta",
        DayOfWeek.Friday => "Sexta",
        DayOfWeek.Saturday => "Sábado",
        DayOfWeek.Sunday => "Domingo",
        _ => throw new ArgumentOutOfRangeException(nameof(day))
    };
}
