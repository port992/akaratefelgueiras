# AKF design foundations — M1-01 (#3)

## Source of truth

Use CSS custom properties with the `--akf-` prefix in
[`wwwroot/css/app.css`](../wwwroot/css/app.css). No new frontend package,
font download or stylesheet request is required. #3 extracted the existing
identity without redesigning it. #38 replaces the shared MudBlazor layout
with native Razor and CSS; institutional colours and originals remain. Reference source revision:
`882b6fc5545378bd2c38f29f467b57ffd72426e0` (post-security patch #50).

The original [design reference](https://akaratefelgueiras.my.canva.site/) is
retained in issue #3. The current implemented institutional site and audited
production Release artifact are the reference for this extraction.

## Colours

The source homepage contains both navy/slate and two close reds (the
institutional red and generic app action red). Do not collapse these into
a single approximate colour or replace the logo assets.

| CSS token (prefix --akf-color-) | Value | Existing use |
|---|---|---|
| navy | #1f2a47 | Institutional text, accents |
| slate | #27324a | Additional dark text/backgrounds |
| red | #e30417 | Institutional emphasis, red backgrounds, schedule CTA |
| action-red | #e20014 | Existing app.css link/primary/focus treatment |
| white | #ffffff | White text/backgrounds |
| off-white | #fafafa | Neutral backgrounds and nav |
| soft-white | #f1eeee | Existing light Japanese lettering |
| gray | #d9d9d9 | Existing neutral background |
| black | #000000 | Contact labels |
| nav-text | #263238 | MudBlazor Colors.BlueGray.Darken4 |
| footer-link | #222222 | Footer attribution |
| footer-surface / footer-overlay | rgba(0,0,0,.02) / rgba(0,0,0,.2) | Existing layered footer |

For new UI, prefer semantic aliases: text (navy), surface (off-white),
primary (institutional red), on-primary (white), link (action red), and
focus-light / focus-dark (white/navy). The precise palette is unchanged;
CSS variable references replace existing literal colours in the homepage,
nav and footer. Framework error/validation status colours are deliberately
not brand aliases. Do not assign arbitrary user roles or advertising colours
in this phase.

### Contrast guardrails

Contrast ratios below use WCAG relative luminance for opaque solid colours,
not sampled photograph pixels or a claim that the current generated website
passes a full accessibility audit. Use at least 4.5:1 for normal text;
large text can use 3:1. Select the dual-tone keyboard indicator on both
light and dark surfaces. Do not use the red alone as text on navy.

| Foreground / background | Ratio |
|---|---:|
| Navy / white | 14.19:1 |
| Slate / off-white | 12.26:1 |
| White / institutional red | 4.89:1 |
| Institutional red / off-white | 4.68:1 |
| Action red / white | 4.95:1 |
| Nav text / off-white | 12.61:1 |
| Institutional red / navy | 2.90:1 — avoid |

The browser check resolves these semantic CSS aliases and verifies selected
contrast pairs. Photo overlays, state-specific component colours, legacy
text sizes, links on complex backgrounds and full WCAG compliance need
further review in #38, #32, #6 and #43.

## Typography, spacing and responsive behavior

- Main content: **system-ui**, as used in the original homepage and footer.
  The shell still uses Helvetica Neue / Helvetica / Arial / sans-serif;
  no external font service. Mission and History use the shared local
  `--akf-font-kanji` five-character WOFF2 subset for decorative watermarks,
  with one request and the OFL notice in `wwwroot/fonts/`. Both sections
  use stable CSS-pixel typography and switch orientation at 960px.
- Font weight tokens: 450 (existing menu), 600 (footer), 700 (bold).
  Relative bolder/bold declarations remain where originally used.
- Spacing tokens: xs 0.25rem, sm 0.5rem, md 1rem, lg 1.5rem.
  These retain the legacy page's fluid REM behavior; they are not yet a
  fixed 4/8/16/24px scale. The generated document scales its root font with
  the viewport (capped at 13.66px), and its grid is based on 100rem.
  Those values are tokenized, not redesigned. Normalize the root sizing
  and define a stable, accessible typography/spacing scale when the generated
  layout is replaced; do not make that global geometry change in #3.
- Legacy responsive ranges: <=375px; 375.05–480px; 480.05–768px;
  768.05–1024px; >=1024.05px. Existing fractional boundaries are retained.
  The former MudBlazor menu/footer used Breakpoint.Sm (600px); the native
  shared layout now switches to the desktop nav at 1080px, where all links
  fit. The native sticky header height and scroll offset are independent
  of the legacy viewport-scaled root font.
- CSS custom properties cannot replace the values directly in normal media
  query conditions. For new shared layout (#38), use mobile-first media
  queries and document any consolidated breakpoints here.
- Keyboard focus uses a white outline and navy outer ring; a skip link
  exposes the main landmark on focus. Respect reduced-motion preference
  for loading animation and smooth scrolling. #38 prevents loading-logo
  margin collapse through the app root and reserves the footer image ratio.
  Validate CLS rather than assuming it is solved.

## Logo assets

Exact existing files below are retained. The favicon is the square variant
and the other file is the canvas with transparent vertical padding used in
the loading shell and institutional homepage. Verified dimensions and SHA-256
against the post-#50 Release artifact, and paths against the source.

| Asset under wwwroot/ | Dimensions | SHA-256 |
|---|---|---|
| favicon-akf.webp | 280 × 280 | 0db01ff419c6817554e7ef030972a6171bba49fbc795812e533a35721b602969 |
| akaratefelgueiras/5cdc80c184087119d255cf9f629e95e8.webp | 298 × 421 | 829b529f7dca88a420e80132e7013bedcbcc0ca46ffc304e93846a323174ab9a |

Do not resample or recolour either image for this extraction. The HTML
favicon MIME type now matches WebP; loading image alt text is in Portuguese.

## Structure and verification

The static document owns metadata and declares `lang="pt-PT"`. The homepage
no longer emits duplicated head/body elements; the generated CSS and section
IDs/order remain. The shared layout provides a main landmark and footer,
with a sticky native header, an accessible nav disclosure and a native footer.
Content, routes, images, download handler, telemetry and hosting remain.
Root title is standardized to the correctly spelled full association name.

Use [Design foundations validation](../.github/workflows/design-foundations.yml)
on a same-repository pull request touching the UI: it builds both base and
candidate with .NET 10.0.116, serves the two Release trees locally, blocks
external/analytics network calls, captures screenshots at 412×823 and
1350×940 and checks startup, logo, hero, schedule button, section landmarks,
language, contrast, keyboard focus and the mobile/desktop menu. It records
representative geometry, text parity and screenshot differences for review;
it does not require pixel-identical images for all future design work.
Artifacts are retained for seven days, no deployment is performed. This
is a browser smoke/visual comparison, not a full accessibility or Lighthouse
benchmark. The original production Lighthouse baseline (#30) should be used for
post-deployment comparisons. #38 also adds a controlled local comparison
for UI changes. See [layout evaluation](LAYOUT_EVALUATION.md) and
[startup evaluation](STARTUP_EVALUATION.md). The legacy generated stylesheet
now lives in `wwwroot/css/institutional-legacy.css` so the browser can parse
it before the Blazor runtime starts.
