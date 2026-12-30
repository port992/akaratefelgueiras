using System.Net;
using System.Text;

namespace AKarateFelgueiras.Components.Home;

/// <summary>Renders a self-contained printable document from the same filtered sessions as the UI.</summary>
internal static class TrainingSchedulePdfHtml
{
    internal static string Render(IReadOnlyList<TrainingSession> sessions, string locality, string discipline)
    {
        var html = new StringBuilder("""
            <!DOCTYPE html>
            <html lang="pt-PT"><head><meta charset="utf-8">
            <title>AKF — Horários de treino</title>
            <style>
            @page { size: A4; margin: 15mm; }
            body { font-family: "Liberation Sans", sans-serif; font-size: 10pt; line-height: 1.4; color: #263445; margin: 0; }
            h1 { font-size: 22pt; color: #e30417; margin: 0 0 3pt; }
            h2 { font-size: 14pt; color: #263445; margin: 0 0 12pt; }
            p { margin: 0 0 6pt; }
            .filters { border-top: 2pt solid #e30417; padding-top: 8pt; }
            .count { color: #475569; margin-bottom: 12pt; }
            table { width: 100%; border-collapse: collapse; table-layout: fixed; }
            th { text-align: left; background-color: #334155; color: #ffffff; }
            th, td { padding: 8pt 6pt; border: 0.5pt solid #d6dbe0; vertical-align: top; }
            tr { page-break-inside: avoid; }
            .day { width: 16%; }
            .time { width: 20%; }
            .discipline { width: 24%; }
            .venue { width: 40%; }
            .alt { background-color: #f1f5f9; }
            </style></head><body>
            <h1>Associação de Karaté de Felgueiras</h1>
            <h2>Horários de treino</h2>
            """);
        html.Append("<p class=\"filters\">Localidade: ").Append(E(locality))
            .Append("</p><p>Modalidade: ").Append(E(discipline))
            .Append("</p><p class=\"count\">Total: ").Append(sessions.Count)
            .Append(sessions.Count == 1 ? " treino" : " treinos").Append("</p>")
            .Append("<table><thead><tr><th class=\"day\">Dia</th><th class=\"time\">Horário</th>")
            .Append("<th class=\"discipline\">Modalidade</th><th class=\"venue\">Local de treino</th></tr></thead><tbody>");

        for (var index = 0; index < sessions.Count; index++)
        {
            var session = sessions[index];
            var location = TrainingScheduleContent.Location(session.LocationId);
            html.Append(index % 2 == 0 ? "<tr>" : "<tr class=\"alt\">")
                .Append("<td>").Append(E(TrainingScheduleContent.DayName(session.Day))).Append("</td>")
                .Append("<td>").Append(E(session.StartText)).Append("–").Append(E(session.EndText)).Append("</td>")
                .Append("<td>").Append(E(TrainingScheduleContent.DisciplineName(session.Discipline))).Append("</td>")
                .Append("<td>").Append(E(location.Name)).Append("</td></tr>");
        }

        return html.Append("</tbody></table></body></html>").ToString();
    }

    private static string E(string value) => WebUtility.HtmlEncode(value);
}
