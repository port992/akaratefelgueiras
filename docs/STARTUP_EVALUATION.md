# M2-01 — Startup and hero discovery experiment (#32)

Base: `8dc9f60f25464ae5f76574d87d8d4bee182f7990` (native layout, #53).

The preceding same-runner evaluation found that the LCP image was not
request-discoverable from the initial HTML, and the long mobile task in
`dotnet.native.*.js` remained even after MudBlazor removal. This is the first
increment of #32, not the complete semantic homepage rebuild.

## Candidate

- Externalize the existing 6,068-line generated CSS from `CustomPage.razor`
  into `wwwroot/css/institutional-legacy.css` (unescape Razor `@@` to plain
  CSS `@`). Keep its rules/cascade order intact; it is loaded after app.css
  so the browser can parse it before WASM runs. This also applies legacy global
  styling to the single-page app's NotFound fallback until the later semantic
  rebuild. No changes to institutional copy, grid, links or PDF behavior.
- Introduce responsive WebP derivatives of the existing dojo photograph in a
  new `optimized/` directory. Preserve the source originals, including unused
  images, and the PDF. Use exact source dimensions, retain the existing
  responsive sizes and cap the widest desktop size at 1184px to match the
  legacy canvas cap. The HTML head preloads the same `imagesrcset` and
  `imagesizes` as the Razor image (no fallback `href` that could cause a
  second download in older browsers); the image remains eager/high priority.
  This advances network discovery, not static prerendering of the hero.
- Remove the unused `HttpClient` registration. No page or service consumes it;
  restore an appropriate typed/named client if a future API feature needs one.
  No changes to SDK, AOT, trimming settings, globalization, analytics, GitHub
  Pages publication, CMS or infrastructure.

## Image provenance

Source `wwwroot/akaratefelgueiras/d2d9fca1d86d3b22425d4c58a58d674d.webp`,
1613 × 1210, SHA-256 `d36613ed2b2c178b0e0f2a19f04e02cf8537b6b7cc83c49261a52b727d9aa8`.
The committed variants are derived using ImageMagick, webp method 6, quality 83,
metadata stripped. No alteration to the subject or crop.

| Variant | Dimensions | Bytes |
|---|---:|---:|
| Original | 1613 × 1210 | 1,127,394 |
| dojo-480.webp | 480 × 360 | 19,984 |
| dojo-807.webp | 807 × 605 | 41,772 |
| dojo-1200.webp | 1200 × 900 | 72,266 |
| dojo-1613.webp | 1613 × 1210 | 109,414 |

Reproduce locally with `magick <original> -resize "${width}x>" -strip -define
webp:method=6 -quality 83 <output>`. The largest derivative has SSIM 0.975
against the source (ImageMagick, same full dimensions); visual review remains
necessary. All four variants add ~243 KB to the repository because originals
are intentionally retained. Actual transfer selects one variant.

## Measurement and acceptance

The existing PR-only design workflow publishes both revisions with the same
SDK and measures all triggered UI revisions, rather than only when the project
file differs. It checks full rendered screenshots and existing interactions,
plus five viewport/DPR combinations proving that the correct hero image is
requested even when the Blazor loader is blocked and is consumed without
another image request in a normal cold navigation. The same-runner Lighthouse
comparison runs 3 cold navigations per revision/profile, records the actual
hero URL, request time/bytes, total published/transferred bytes and performance
metrics. The published original-image hash check remains mandatory.

Review before/after screenshots and source/content parity; compare LCP, TBT,
FCP, CLS, JS/main-thread work and network bytes. Report any regression; do not
claim local numbers are production PageSpeed or field data. The local gzip
server excludes analytics for identical conditions on both sides. No candidate
production deployment occurs; re-run production diagnostics only after merge.

The WASM runtime and its initial render still gate the first real homepage
paint; preloading alone cannot remove that CPU cost. Follow up with the
semantic section rebuild and a measured decision about build-time static
rendering/other runtime strategies if LCP/TBT remain high. Keep #32 open until
its remaining criteria and #6 responsive validation are complete.
