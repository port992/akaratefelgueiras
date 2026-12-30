namespace AKarateFelgueiras.Components.Home;

// Single source of truth for the timetable, location cards, and printable view.
// To update a map, use Google Maps > Partilhar > Incorporar um mapa; copy the
// iframe's src URL. Keep the query and Place ID in sync with that same point.
internal static class TrainingScheduleContent
{
    private const string FelgueirasSchool = "escola-secundaria";
    private const string Horus = "horus";
    private const string GymnoLixa = "gymnolixa";
    private const string VilaCovaSchool = "escola-vila-cova";

    internal static IReadOnlyList<TrainingLocation> Locations { get; } = Array.AsReadOnly<TrainingLocation>(
    [
        new(FelgueirasSchool, "Escola Secundária de Felgueiras",
            "Av. Dr. Manuel de Faria e Sousa, 4610-178 Felgueiras",
            "ChIJhYFmKr7rJA0R2PzzAFcv0oY", "Escola Secundária de Felgueiras",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2994.771945542803!2d-8.201069300000002!3d41.357310399999996!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24ebbe2a668185%3A0x86d22f5700f3fcd8!2sEscola%20Secund%C3%A1ria%20de%20Felgueiras!5e0!3m2!1spt-PT!2spt!4v1798633202495!5m2!1spt-PT!2spt"),
        new(Horus, "Ginásio Hórus",
            "Av. Dr. Leonardo Coimbra, 8, 4610-105 Felgueiras",
            "ChIJ-V61GpbrJA0RxOX4KGejLZU", "Hórus Ginásio Health Club, Felgueiras",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2994.4979979531013!2d-8.2002128!3d41.3632639!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24eb961ab55ef9%3A0x952da36728f8e5c4!2sH%C3%B3rus%20Gin%C3%A1sio%20Health%20Club!5e0!3m2!1spt-PT!2spt!4v1798633217089!5m2!1spt-PT!2spt"),
        new(GymnoLixa, "Ginásio GymnoLixa",
            "Largo do Terreiro, 54, R/C Cave, 4615-687 Lixa",
            "ChIJwfMv69rrJA0RQYdBbgvRQ_U", "Gymnolixa Ginásio, Lixa",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2996.3003642765148!2d-8.143227099999999!3d41.3240815!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24ebdaeb2ff3c1%3A0xf543d10b6e418741!2sGymnolixa%20Gin%C3%A1sio!5e0!3m2!1spt-PT!2spt!4v1798633233348!5m2!1spt-PT!2spt"),
        // TODO: replace the reference point with the confirmed school address,
        // school Place ID/query/embedding URL, then set IsReferenceOnly to false.
        new(VilaCovaSchool, "Antiga Escola Primária de Vila Cova da Lixa",
            "Vila Cova da Lixa, junto à Junta de Freguesia",
            "ChIJb-wSL5XqJA0RlLW6uwmj4AU", "Junta de Freguesia de Vila Cova da Lixa",
            "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d2995.8360838611516!2d-8.1548499!3d41.3341776!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0xd24ea952f12ec6f%3A0x5e0a309bbbab594!2sJunta%20de%20Freguesia%20de%20Vila%20Cova%20da%20Lixa!5e0!3m2!1spt-PT!2spt!4v1798633249604!5m2!1spt-PT!2spt",
            IsReferenceOnly: true)
    ]);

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
