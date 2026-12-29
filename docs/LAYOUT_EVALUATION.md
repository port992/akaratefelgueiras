# M1-02 — Native shared layout and MudBlazor evaluation (#38)

## Scope and design

Starting point: merged design tokens and production diagnostics (#51, #52).
Source base: cbf04f29289a28c6a1bdb648a726cc55a5897b56.

- Replace the app bar, breakpoint observers, popovers, collapses and footer
  with native Razor/HTML/CSS. The palette and actual association logo are
  retained. Desktop exposes all six institutional links and the existing
  Blogue disclosure; the mobile header uses one toggle, responsive to CSS
  rather than a runtime viewport observer. Desktop starts at 1080px to fit
  the destinations without squeezing text; below it, use the disclosure.
- Preserve both Medium article URLs, all existing section IDs and contact
  links, the schedule PDF/download handler, the original footer attribution,
  and all existing images in wwwroot. The favicon is reused as the header
  logo; no originals are deleted or re-encoded. The footer image has its
  original 400 × 250 ratio explicitly declared. The loading logo also
  declares its 298 × 421 ratio.
- Accessible native buttons announce expanded state, support keyboard and
  Escape, and return focus when disclosures close. The section links have
  genuine root/fragment hrefs and move focus to the existing section when it
  is present. The skip-to-main link from #3 remains.
- Replace the remaining homepage MudButton and five decorative MudIcons with
  the styled native schedule button and the reusable AkfIcon component. The
  button uses a separate row outside the cramped legacy grid cell, and
  contact icons retain a minimum readable size on mobile.
  Remove the library package, imports, service registration, provider and
  CSS/JS only because no other runtime use remains.
- Keep the legacy institutional grid, fonts, content and image references
  until #32. New shared controls use stable CSS pixel sizes (rather than
  shrinking with the legacy root font); footer/link sizes and header
  geometry intentionally change. No new framework, hosted font, library,
  AOT, analytics behavior, CMS or infrastructure.
- Reserve a viewport-height app root with a flow-root formatting context to
  prevent the initial logo margin from collapsing through body. Reserve
  image aspect ratios. This targets the trace-supported CLS hypothesis from
  #30; it is not static prerendering or an early hero-discovery solution.
  The homepage remains WASM-rendered.

## Comparison methodology

The PR-only [design foundations workflow](../.github/workflows/design-foundations.yml)
publishes the base and candidate separately on the same runner with the
existing pinned .NET 10 SDK and NuGet security checks. Chrome captures
completed full-page screenshots at 412 × 823 and 1350 × 940, verifies the
existing content and hero, logo, structural/contrast checks from #3,
keyboard skip and navigation disclosure interactions, destination focus,
schedule PDF download bytes and absence of page errors. It reports visual
differences rather than requiring identical pixels during this intentional
layout change.

When project dependencies differ, [compare-layout-performance.py](../scripts/compare-layout-performance.py)
also inventories both local Release outputs, asserts that all original
image files still have the same hashes, verifies that MudBlazor assets are
absent from the candidate, and runs Lighthouse 13.9.1 three times per
profile per version. Run order alternates; each navigation is cold. The
local server uses HTTP/1.1 and the generated gzip sidecars where available,
sets no-store, and blocks external scripts/connections with a test-only
CSP (avoids synthetic visits in production analytics). The reports compare
published bytes, actual local network transfer, startup/TBT, LCP, CLS and
other lab metrics under the same simulated throttling. Local values do not
represent GitHub Pages' CDN or the prior #30 external PSI/Lighthouse
environment, and analytics costs are intentionally excluded from both sides.

Screenshots, raw reports/traces and summary are uploaded to Actions for
seven days. The result and tradeoff decision are recorded in the PR and
issue #38. Re-run the production-only diagnostic after the user merges
and publishes; do not deploy a branch for this experiment.

## Tradeoffs

Removal is justified only if actual Release output no longer contains
MudBlazor, browser checks pass and measurements show a beneficial payload
change. Native CSS/disclosure behavior is deliberately small and must
be maintained/tested by the project. It is not a requirement to avoid every
third-party UI component forever; future complex features may warrant one
based on measured value. The generated institutional page and WASM startup
are still the major remaining performance work. Compare absolute metrics
and investigate any regression, not just an aggregate score.
