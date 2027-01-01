# M2-01 — Institutional component migration (#32)

## Approach

One section per reviewed PR. Preserve the AKF palette, assets, visible copy,
anchor destinations, crop, section geometry and responsiveness unless Luis explicitly
approves a redesign of a particular section. Simplify the
markup, add semantic structure, isolate component styles using Blazor's static
CSS bundle, and then remove only the corresponding legacy selectors. Avoid unapproved
visual redesigns, global typography changes, new libraries, CMS or changes to
hosting. Existing original images and PDF must remain unchanged. After each
increment, compare same-runner Release layouts and Lighthouse; review visible
regressions before merging. The complete responsive/semantic acceptance pass is
tracked in #6 and #32 remains open until all sections migrate.

## Planned sections in order

| Section | Component | Status in this PR |
|---|---|---|
| `#home` | `Components/Home/HeroSection.razor` | merged in #55 |
| `#missao-valores` | `Components/Home/MissionValuesSection.razor` | redesigned in merged #59 |
| `#a-historia` | `Components/Home/HistorySection.razor` + `HistoryTimeline.razor` | merged in #57/#58 |
| `#horarios-locais` | `ScheduleLocationsSection.razor` + `TrainingSchedule.razor` + `TrainingLocationCard.razor` | redesigned, awaiting review |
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

## Mission and values refactor

Starting point: deployed #55 (`18cb110db0a621c2933466f87dc1d911b02d7cb1`).
Extract `#missao-valores` into `MissionValuesSection.razor` with its own
isolated stylesheet. Retain the public anchor, focus target, navy and off-white
palette, original heading and copy, gym image and responsive source set,
decorative red arrow, Japanese watermarks and their original grid positions.

- Replace generated IDs with descriptive classes and the stable section and
  heading IDs. Introduce a labelled h2, strong labels and hide purely
  decorative elements from assistive technologies.
- Remove redundant background and image wrappers, replace five identical
  rectangle SVGs with the panel's background color, and retain the original
  sizing reservations and text margins to preserve responsive geometry.
- Remove 185 Mission-only legacy rules. Use the same five responsive ranges as
  the Hero component. No new dependencies, assets, global styling or changes
  outside this section.

## History redesign — approved exception to visual parity

Starting point: merged #56 (`e9670a37c5cc08b4967aadc1917101f55ede131e`).
Luis approved a revised editorial narrative and timeline: origins in 1979,
continued but intermittent practice and successive changes of trainer, emergence
of SKF in 1986, dissolution of SKF leading to several clubs including AKF,
formal foundation on 15 June 1995 by Rui Filipe Brochado, José Duarte Pereira
and José Luiz Mariño, and continuity today. These are the approved editorial
facts, not independent historical research.

- `HistorySection.razor` presents the four approved paragraphs. A reusable,
  typed `HistoryTimeline.razor` displays the four chronological milestones.
  `HistoryContent.cs` and `HistoryMilestone.cs` keep content separate from
  rendering; a future content provider can replace the static data without
  requiring the layout to change. No backend or CMS introduced.
- Keep the navy slate and white/red palette, public `#a-historia` anchor,
  accessible heading and existing assets. After review, restore the original
  `松涛館` navy-on-slate watermark behind the entire section: horizontal at
  960px or above, upright vertical below. The absolute clipped layer is
  non-interactive and hidden from assistive technology. A locally hosted
  4,032-byte WOFF2 subset of Noto Sans CJK JP Regular (renamed AKF History
  Kanji; only those three code points) prevents missing glyphs without external
  font services. The included OFL text documents provenance and licensing.
  No changes to the earlier sections. Use a
  normal-flow layout with legible 16px minimum text and a horizontal timeline
  at 960px or above, vertical below it. No JS, runtime libraries or new images.
  Remove 110 history-only legacy rules, including duplicated generated IDs.
- The History copy and height deliberately differ from the baseline.
  Verify the approved facts, order, dates, labelled timeline, headings,
  computed contrast on both navy shades, minimum text size, loaded watermark font,
  orientation, painted glyphs, fit and layout across nine widths
  (including 320, 959 and 960 CSS px). Preserve unchanged copy and geometry of
  other sections, accounting for the intentional downstream vertical shift;
  retain Hero/Mission visual parity, navigation and download tests.

## Mission and Values redesign — approved visual change

Starting with merged #58, replace the original 568-line responsive canvas
with a normal-flow, CSS-isolated photo-and-copy panel. Preserve the two
existing editorial statements verbatim in `MissionValuesContent.cs`
until a separate editorial revision is approved. Use an h2 with two h3
subheadings, left-aligned text at 16–18 CSS px, the original GymnoLixa
photograph and its 410w/820w sources, the original decorative arrow, and
the existing slate/red/off-white palette. Image and copy are side by side
from 960px; below that they stack, photo first. No remote assets or JS.

The pale `空手` watermark occupies an absolute, non-interactive,
aria-hidden layer centered behind the text (rather than obscured by the photo),
upright vertical below 960px
and horizontal from 960px. Share the local `AKF Section Kanji` WOFF2
font with History, containing exactly the five characters `松涛館空手`.
The original three History glyph outlines and horizontal and vertical
metrics are unchanged. The only font request serves both sections;
the new file is 4,612 bytes (+580 bytes), with updated OFL notice.

Mission changes are intentional: keep the original photograph and copy
and verify the responsive arrangement, semantic headings, minimum
body text size, contrast, clipping, focus navigation, actual font load,
painted glyphs, and panel/foreground stacking at nine widths. Keep Hero
pixel/geometry parity and all downstream section dimensions, allowing
only the Mission height change to translate their vertical position.
History keeps its original narrative, timeline, glyph shape and layout;
compare relative geometry, report unmodified cropped screenshots, and compare
additional captures at a shared integer raster origin (at most half a CSS
pixel translation for testing only). Require at most 1% changed pixels in
the aligned captures; the live page is not modified by the test.

## Schedule and training locations — approved redesign

Starting with merged #59, replace the legacy image-based timetable with the
nine approved sessions in `TrainingScheduleContent.cs` (typed `TrainingSession`,
`TrainingDiscipline` and `TrainingLocation`). The original times/modalities are
unchanged; Thursday and Saturday traditional karate move from Pavilhão do
Ladário to the former primary school near the Junta of Vila Cova da Lixa.
The other three locations are unchanged. Keep the red background, dark slate
day headers, light surfaces and original karate/shield/clock/location icons.
`TrainingIcon.razor` reuses the actual vector paths extracted from the original
AKF timetable PDF, uniformly scaled into a 24-unit viewBox; no extra icon
library, asset request, or tracing/replacement. Use one column on mobile,
two from 560px, three from 800px, and six from 1200px. Filters combine location
and discipline; the default shows every session in chronological order.

The second subsection has independently expandable `TrainingLocationCard`
components (two columns from 760px). Button/ARIA state supports keyboard
activation. No Maps scripts or iframes are rendered at initial load or when all
cards are closed; expansion creates only that location's lazy iframe, closure
removes it. The user sees the third-party loading notice before expanding.
Use the Google Maps Share → Embed a map URLs obtained from the four public
Google listings, with no paid API, key, backend or map library. Location and
embed data live in one record each, including Google Place ID/query for the
external directions link. Three are exact POIs; the new school's **exact
building remains unconfirmed**. The fourth explicitly embeds the nearby Junta
as an approximate reference (not a directions link to the training venue).
When the school pin is confirmed update its name/address as appropriate,
GooglePlaceId, GoogleMapsQuery, GoogleMapsEmbedUrl, and IsReferenceOnly=false
in `TrainingScheduleContent.cs`; no markup change is necessary. For future
updates, replace the iframe src with the URL copied directly from Google Maps.

Replace the old static PDF download with a browser print/Save as PDF action
for the current filtered timetable (all nine sessions by default), using one
data source and landscape A4 print CSS. Keep all original image/PDF files
untouched in the repository as archival assets, but no longer request the
old timetable graphic or download the outdated PDF from the UI; remove the
unused download JS reference and implementation. Remove 60 schedule-only legacy
CSS selectors; retain public #horarios-locais anchor and overall heading.
This intentional layout/copy change may push following sections vertically;
earlier sections and all other section dimensions must retain parity.

CI compares six widths and extra responsive edges; verify every original
session except the approved venue change, four location records, icon paths,
semantic headings, readability, no clipping or horizontal overflow, filters,
keyboard/ARIA disclosure, zero Google Maps requests before expansion, one
request per opened card and iframe removal on close, and actual print CSS/JS
callback. The network test fulfills the exact external map URLs with an
isolated deterministic HTML fixture rather than contacting Google from CI.
It is not a test of Google's live availability; the embed URLs were collected
from the actual Maps UI. Check all original asset hashes and unchanged
Hero/Mission/History screenshots, and retain slider and Lighthouse checks.

## Saiba mais — team, athletes and approach

Following merged #60, the three institutional cards are now separate from
the generated legacy markup. Keep #saiba-mais and the slate/light/red AKF
palette, but use semantic headings, lists, scoped CSS and normal CSS-pixel
typography. The full-width team card separates the six TPTD holders from the
five other technical council members and the executive board. Rui
Brochado has 6th Dan and Grade II; Márcio Teixeira, Isabel Teixeira, Luis Brochado, Lara
Sousa and António Teixeira have Grade I, as confirmed by the AKF. Keep
the executive introduction concise, followed by the three existing roles and
names. Below the treasurer, show Sensei Rui Brochado as President of the
Fiscal Council, with a separate card outside the executive member list.
No portraits or additional assets are required.

Keep names, Dan, TPTD grouping, executive roles and approach pathways in
`ActivitiesContent.cs`. The two lower cards are side-by-side from 960px,
and stacked on smaller screens. Technical groups use two columns from
760px; the technical council and executive board are side-by-side from
1100px. Explain continuous training from white belt to black belt and
beyond, transport to calendar events subject to availability and number
registered, and the traditional, competitive and integrated JKA pathways.
Remove only the 285 Saiba mais legacy style rules; retain other sections and
all original assets. CI checks the names, ranks, roles, explicit grades,
required copy, layout, readable text and absence of clipping, and compares
schedule layout/screenshots against the merged baseline in addition to the
earlier sections. Following sections may shift by the new section height.

## Partners — continuous logo carousel

Following merged #62, move the generated `#parceiros` markup into
`PartnersSection.razor` and scoped CSS. Preserve the red section, white logo
surface, heading/anchor, all five original logos (IPDJ, FNKP, Município de
Felgueiras, JKA, UKSP) and the existing UKSP responsive variant. Source,
alternative text and intrinsic image dimensions are maintained in
`PartnersContent.cs`. No new logos, links, libraries or external requests.

The CSS-only transform animation advances one complete list every 50
seconds. Two equal consecutive lists provide a seamless loop, with a
minimum group width covering the viewport on large displays. The duplicate
group is excluded from assistive technology. Images are lazy-loaded,
contained without cropping and have reserved layout dimensions. A native
keyboard-operable Blazor button pauses or resumes the animation; desktop
pointer hover also pauses it. Respect `prefers-reduced-motion` with a
static responsive grid of all original logos, hiding the duplicate list
and unnecessary pause button.

Remove the 105 partner-only generated CSS rules. Check all original asset
hashes, static and animated modes, responsive containment, preserved section
copy, exact loop seam, keyboard pause/resume and hover behaviour in CI.
The preceding sections retain their copy, geometry and visual parity except
for the fiscal council card added to Saiba mais. The contact section may
shift vertically by the combined section height changes.

## Contact — responsive contact channels and enquiry draft

The final legacy homepage section is now `ContactSection.razor` with
scoped CSS. Preserve the `#contacto` anchor, original illustration, five
original icons/links, AKF grey/navy/red palette and current phone/email.
The phone and email are now direct links; the removed phone stays removed.
`ContactContent.cs` contains the contact channels and selectable topics.
On smaller screens the two cards stack; from 800px the contact channels
and form are side-by-side. The original SVG is decorative and lazy-loaded.
Remove 284 contact-only rules from the legacy stylesheet; the other
six homepage sections are unchanged.

The four-field native Blazor form uses local data annotations and a
separate `ContactEnquiry` model. The reusable `LiveInputText` and
`LiveInputTextArea` components bind on input instead of change, so correcting
validation errors updates the form before the visitor clicks submit. This
avoids moving the submit target during the blur event. A valid submission prepares an encoded
mailto draft; the visitor explicitly opens the mail application and
confirms sending there. The site does not send anything itself or persist
contact details. The form never represents a draft as a sent message.
Verifalia verification, the 72-hour cooldown (after confirmed server send),
anti-abuse protection, and email delivery are subsequent infrastructure
integration work; see the infrastructure README. No API credentials,
dependencies or new resources are introduced.

CI captures the revised section at all comparison widths and responsive
edges, verifies original contact links/icons/illustration, accessible
fields, containment, validation (including clearing errors while a field
still has focus), correctly encoded synthetic draft, edit behaviour and
absence of submission requests. Keep all six
preceding sections' copy, geometry and visual parity requirements.

## Shared footer — AKF copyright and Port992 attribution

Keep the native footer in the shared layout and scope its styles to
`Shared/CustomFooter.razor.css`. Use the AKF navy surface and white text;
stack copyright and developer credit on smaller viewports, then align
them side by side from 760px. Keep the 2023-to-current-year copyright
notice for the association and distinguish the separate development
credit, "Desenvolvido por". The credit points to `https://port992.net/`.

The official `public/images/logo-full.webp` wordmark is copied verbatim
from `port992/website` (Git blob
`e7ed2cf7891c82f0ddf5fa7b244a9b2e0573e0b9`), locally served as
`akaratefelgueiras/port992-logo.webp`. Its dimensions are 875×263;
reserve the ratio, load it lazily, and use its accessible name for the
link. Retain the former personal logo in the repository as an archival
asset, but no longer render it. No external image request or dependency.
The footer remains hidden by the existing schedule print rules.

CI checks the new wordmark's exact hash, every existing asset hash,
copyright/credit, the brand link, keyboard focus, contrast and responsive
containment at all comparison widths and edges. Screenshot tools may
leave empty style attributes on inputs when restoring caret visibility;
only nonempty style declarations count as inline CSS in the contact test.

## Validation

CI builds both revisions, checks original published asset hashes, existing
functional interactions and responsive preloading, and compares local
Lighthouse medians. Compare Hero pixel/geometry at six widths (360, 412, 640,
900, 1350, 1600 CSS px), require same copy and labelled h1, no inline styles
or overflow, maximum geometry delta 2 CSS px and at most 1% changed pixels.
Validate revised Mission/History layouts including 320, 959 and 960px and
check original editorial statements and assets.
Review actual cropped screenshots and record evidence in PR. Future deliberate
visual changes must explicitly update these parity expectations. No production
deployment from the branch. Local Lighthouse is not production PageSpeed or
field data; interpret small changes as noise, and do not claim new runtime
performance improvements without evidence.
