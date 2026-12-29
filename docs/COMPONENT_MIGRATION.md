# M2-01 — Institutional component migration (#32)

## Approach

One section per reviewed PR. Preserve the AKF palette, assets, visible copy,
anchor destinations, crop, section geometry and responsiveness. Simplify the
markup, add semantic structure, isolate component styles using Blazor's static
CSS bundle, and then remove only the corresponding legacy selectors. Avoid a
visual redesign, global typography changes, new libraries, CMS or changes to
hosting. Existing original images and PDF must remain unchanged. After each
increment, compare same-runner Release layouts and Lighthouse; review visible
regressions before merging. The complete responsive/semantic acceptance pass is
tracked in #6 and #32 remains open until all sections migrate.

## Planned sections in order

| Section | Component | Status in this PR |
|---|---|---|
| `#home` | `Components/Home/HeroSection.razor` | implemented, awaiting validation |
| `#missao-valores` | `MissionValuesSection.razor` | unchanged |
| `#a-historia` | `HistorySection.razor` | unchanged |
| `#horarios-locais` | `ScheduleLocationsSection.razor` | unchanged |
| `#saiba-mais` | `ActivitiesSection.razor` | unchanged |
| `#parceiros` | `PartnersSection.razor` | unchanged |
| `#contacto` | `ContactSection.razor` | unchanged |

## Hero refactor

Starting point: deployed #54 (`c5c5742b1026c94dbf29a710c97bf0790942bf93`).
The hero is now a standalone Razor component with descriptive classes and
co-located `HeroSection.razor.css`. The generated app stylesheet bundle is
loaded once from `index.html` after the existing styles; future isolated
sections share this bundle. See Microsoft's [Blazor CSS isolation documentation
for ASP.NET Core 10](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/css-isolation?view=aspnetcore-10.0).

- Replace the generated markup's 45 IDs with stable `home` and `home-title`;
  public `#home` and focus target stay intact. The section gets its accessible
  name from the actual `h1`. The logo, original gradient assets, optimized
  responsive dojo image and exact preload attributes from #54 stay unchanged.
  Decorative gradients now have empty alternative text. No original files
  deleted or modified. Keep the original text, capitalization and positions.
- Reduce 51 HTML elements to 28 (including the section and line breaks; the
  remaining copy wrappers retain the original grid's intrinsic geometry).
  Remove 100 Hero-only rules from the legacy stylesheet. Use a single section
  background color instead of the decorative background grid and flatten
  redundant image wrappers. Retain the five original layout ranges and
  grid measurements, and express narrower ranges as descending max-width
  overrides to remove fractional gaps. Keep the legacy shared REM scale until
  all other generated sections are migrated. All remaining sections, content
  and handlers stay unchanged.
- The new h1 would activate the previous global FocusOnNavigate on first load.
  Preserve normal first-document tab order with `RouteFocusAfterNavigation`;
  delegate actual subsequent route changes to the framework component. Existing
  fragment links still use their earlier focus handling. There is only one
  current route, so later inter-page navigation needs coverage when news routes
  are introduced.

## Validation

CI builds both revisions, checks original published asset hashes, existing
functional interactions and responsive preloading, and compares local
Lighthouse medians. Add six Hero screenshot comparisons (360, 412, 640, 900,
1350, 1600 CSS px); require same visible copy, one labelled h1, no inline styles,
no horizontal overflow, maximum geometry delta 2 CSS px for hero/title/subtitle/
image/logo, and at most 1% changed pixels (existing comparison threshold >8).
Review actual cropped screenshots and record evidence in PR. Future deliberate
visual changes must explicitly update these parity expectations. No production
deployment from the branch. Local Lighthouse is not production PageSpeed or
field data; interpret small changes as noise, and do not claim new runtime
performance improvements without evidence.
