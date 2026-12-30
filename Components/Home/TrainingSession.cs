using System.Globalization;

namespace AKarateFelgueiras.Components.Home;

public enum TrainingDiscipline
{
    TraditionalKarate,
    KarateKids,
    SelfDefense
}

public sealed record TrainingSession(
    DayOfWeek Day,
    TrainingDiscipline Discipline,
    TimeOnly Start,
    TimeOnly End,
    string LocationId)
{
    internal string StartText => Start.ToString("HH:mm", CultureInfo.InvariantCulture);
    internal string EndText => End.ToString("HH:mm", CultureInfo.InvariantCulture);
}
