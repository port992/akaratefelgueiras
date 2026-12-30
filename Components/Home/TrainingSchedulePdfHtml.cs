using System.Globalization;
using System.Net;
using System.Text;

namespace AKarateFelgueiras.Components.Home;

/// <summary>Renders a self-contained weekly timetable from the same filtered sessions as the UI.</summary>
internal static class TrainingSchedulePdfHtml
{
    internal static string Render(IReadOnlyList<TrainingSession> sessions, string locality, string discipline)
    {
        // Keep the Monday–Saturday grid stable when filters leave a day empty;
        // include Sunday if a Sunday session is ever configured.
        var days = Enum.GetValues<DayOfWeek>()
            .Where(day => day != DayOfWeek.Sunday || TrainingScheduleContent.Sessions.Any(s => s.Day == day))
            .OrderBy(day => ((int)day + 6) % 7)
            .ToArray();
        var venues = sessions.Select(session => session.LocationId).ToHashSet(StringComparer.Ordinal);
        var cells = sessions.ToLookup(session => (session.LocationId, session.Day));
        // PeachPDF treats explicit table cell widths as content widths, adding
        // padding and borders. Budget them explicitly for A4 landscape with
        // 15 mm margins (about 756.85 pt of usable page width).
        const double usableWidth = 755d;
        const double horizontalCellExtras = 11d; // 2 × 5 pt padding + borders
        const double venueWidth = 170d;
        var dayWidth = ((usableWidth - (days.Length + 1) * horizontalCellExtras - venueWidth) / days.Length)
            .ToString("0.####", CultureInfo.InvariantCulture);

        var html = new StringBuilder("""
            <!DOCTYPE html>
            <html lang="pt-PT"><head><meta charset="utf-8">
            <title>AKF — Horários de treino</title>
            <style>
            @page { size: A4 landscape; margin: 15mm; }
            body { font-family: "Liberation Sans", sans-serif; font-size: 10pt; line-height: 1.35; color: #263445; margin: 0; }
            h1 { font-size: 22pt; color: #e30417; margin: 0 0 3pt; }
            h2 { font-size: 14pt; color: #263445; margin: 0 0 10pt; }
            p { margin: 0 0 4pt; }
            .filters { border-top: 2pt solid #e30417; padding-top: 7pt; }
            .count { color: #475569; margin-bottom: 10pt; }
            table { width: 100%; border-collapse: collapse; table-layout: fixed; }
            th, td { padding: 7pt 5pt; border: 0.5pt solid #d6dbe0; vertical-align: top; }
            thead th { background-color: #334155; color: #ffffff; font-size: 10pt; text-align: center; }
            .venue-header { width: 170pt; text-align: left; }
            .venue-name { background-color: #eef2f6; color: #263445; text-align: left; font-weight: bold; }
            tbody td { text-align: center; }
            .alt td { background-color: #f8fafc; }
            .session { margin: 0; }
            .session.additional { border-top: 0.5pt solid #d6dbe0; margin-top: 5pt; padding-top: 5pt; }
            .time { font-size: 10pt; font-weight: bold; color: #e30417; white-space: nowrap; margin: 0 0 2pt; }
            .discipline { font-size: 9.5pt; line-height: 1.25; margin: 0; }
            .empty { color: #94a3b8; }
            tr { page-break-inside: avoid; }
            </style></head><body>
            <h1>Associação de Karaté de Felgueiras</h1>
            <h2>Horários de treino</h2>
            """);
        html.Append("<p class=\"filters\">Localidade: ").Append(E(locality))
            .Append("</p><p>Modalidade: ").Append(E(discipline))
            .Append("</p><p class=\"count\">Total: ").Append(sessions.Count)
            .Append(sessions.Count == 1 ? " treino" : " treinos").Append("</p>")
            .Append("<table><thead><tr><th class=\"venue-header\" scope=\"col\">Local de treino</th>");

        foreach (var day in days)
        {
            html.Append("<th scope=\"col\" style=\"width: ").Append(dayWidth).Append("pt\">")
                .Append(E(TrainingScheduleContent.DayName(day))).Append("</th>");
        }

        html.Append("</tr></thead><tbody>");
        var row = 0;
        foreach (var location in TrainingScheduleContent.Locations.Where(location => venues.Contains(location.Id)))
        {
            html.Append(row++ % 2 == 0 ? "<tr>" : "<tr class=\"alt\">")
                .Append("<th class=\"venue-name\" scope=\"row\">").Append(E(location.Name)).Append("</th>");

            foreach (var day in days)
            {
                var cellSessions = cells[(location.Id, day)].OrderBy(session => session.Start).ToArray();
                if (cellSessions.Length == 0)
                {
                    html.Append("<td class=\"empty\">—</td>");
                    continue;
                }

                html.Append("<td>");
                for (var index = 0; index < cellSessions.Length; index++)
                {
                    var session = cellSessions[index];
                    html.Append(index == 0 ? "<div class=\"session\">" : "<div class=\"session additional\">")
                        .Append("<p class=\"time\">").Append(E(session.StartText)).Append("–").Append(E(session.EndText))
                        .Append("</p><p class=\"discipline\">")
                        .Append(E(TrainingScheduleContent.DisciplineName(session.Discipline)))
                        .Append("</p></div>");
                }
                html.Append("</td>");
            }
            html.Append("</tr>");
        }

        return html.Append("</tbody></table></body></html>").ToString();
    }

    private static string E(string value) => WebUtility.HtmlEncode(value);
}
