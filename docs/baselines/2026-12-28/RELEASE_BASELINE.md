# M0-03 — Release and asset baseline (issue #37)

**Measured:** 2026-12-28 · **Status:** pre-revamp evidence; no application changes.

## 1. Provenance and reproduction

This baseline uses the exact successful production Pages artifact, not a local Debug build
or the older `gh-pages` branch. The Release build ran on GitHub Actions before any UI
refactor. The artifact was downloaded, its ZIP SHA-256 verified against GitHub's metadata,
and the contained `artifact.tar` extracted without changing published files.

| Property | Value |
|---|---|
| Repository | `port992/akaratefelgueiras` |
| Source commit | `16ea25311129509a6ef36b8ff67cecb93ae7216d` (merged PR #48) |
| Workflow | [Run 52389410192](https://github.com/port992/akaratefelgueiras/actions/runs/52389410192) |
| Build job | [162049877231](https://github.com/port992/akaratefelgueiras/actions/runs/52389410192/job/162049877231) |
| Runner | `ubuntu-latest` resolved to Ubuntu 26.04, image 20261214.36.1, linux-x64 |
| SDK / .NET runtime | 10.0.101 / 10.0.1 |
| Pages artifact | `github-pages`, ID 18088293104; 7-day retention |
| ZIP size | 13,601,461 bytes |
| ZIP SHA-256 | `2d6955abba179a52b906892137232c30f3502a7399967c734817d71fc17401ee` |
| Uncompressed tar | 20,889,600 bytes (tar overhead included) |
| Output | `release/wwwroot`; CI copies `index.html` to `404.html` |

The CI log confirms restore, Release publish and Pages artifact validation succeeded.
The output's embedded boot configuration in `_framework/dotnet.js` has
`debugLevel: 0`, `linkerEnabled: true`, `globalizationMode: "sharded"`, 41 managed
assemblies (2 core + 39 assembly entries), one native runtime WASM and three ICU data
files. The project does not enable AOT (commented-out `RunAOTCompilation`).
The publish log says "Publishing without optimizations" and recommends `wasm-tools`;
this is **not** evidence that the managed linker was disabled. The baseline uses the
actual artifact rather than installing additional workloads or changing publish properties.

For a new measurement, use an isolated checkout/worktree and the same SDK as above.
The following commands reproduce the workflow's build and static fallback without
deploying anything. Run them from a checkout containing this documentation/script:

```bash
git worktree add --detach ../akf-baseline-src 16ea25311129509a6ef36b8ff67cecb93ae7216d
(
  cd ../akf-baseline-src
  test "$(dotnet --version)" = "10.0.101"
  dotnet restore AKarateFelgueiras.csproj
  dotnet publish AKarateFelgueiras.csproj -c Release -o release --no-restore --nologo
  cp release/wwwroot/index.html release/wwwroot/404.html
  cmp release/wwwroot/index.html release/wwwroot/404.html
)
python -m venv .venv
. .venv/bin/activate
python -m pip install Pillow==13.0.0
python scripts/measure-release.py ../akf-baseline-src/release/wwwroot \
    --source ../akf-baseline-src --output /tmp/akf-measured.json
```

The versioned [JSON inventory](release-baseline.json) was generated with Python
3.12.16 and Pillow 13.0.0; it includes canonical file paths, sizes, SHA-256 hashes,
sidecar sizes, image dimensions, static source references, decoded RGBA image
hashes, boot metadata and Razor metrics. All 11 sampled source blobs (all Razor
files plus shell/CSS/JS/project/program) were verified against the source commit's
Git tree hashes and lengths. Two measurements of the same extracted tree produced
identical JSON; all 60 Gzip files decoded to the corresponding canonical bytes.
Brotli sidecars were measured but not independently decoded. The runner image,
source commit and SDK are documented; the repository has no `global.json` or
NuGet lock file at the measured commit, and `ubuntu-latest` is mutable, so a
fresh restore/build is not a guarantee of byte-identical binaries. No second
production deployment was triggered.

## 2. Published file sizes

All values below are **exact bytes**, not disk block allocation, network request totals
or Lighthouse transfer sizes. "Raw" counts each canonical file once, excluding
`.br` and `.gz` sidecars. Compressed columns include only files for which that
sidecar exists; their counts show coverage, not an alternative total for the whole site.

| Category | Canonical files | Raw bytes | Brotli bytes (files) | Gzip bytes (files) |
|---|---:|---:|---:|---:|
| Native .NET WASM runtime | 1 | 3,001,957 | 976,573 (1) | 1,207,839 (1) |
| Managed assemblies (Webcil WASM) | 41 | 4,316,765 | 1,323,924 (41) | 1,637,609 (41) |
| ICU globalization data | 3 | 2,614,416 | 615,073 (3) | 927,617 (3) |
| CSS | 2 | 614,205 | 42,922 (2) | 67,330 (2) |
| JavaScript | 7 | 532,345 | 123,784 (7) | 144,238 (7) |
| Font files | 0 | 0 | 0 (0) | 0 (0) |
| Images (including favicon and SVG) | 22 | 2,503,890 | 2,857 (5) | 3,382 (5) |
| HTML | 2 | 3,392 | 615 (1) | 862 (1) |
| PDF | 1 | 66,657 | 0 (0) | 0 (0) |
| **Total** | **79** | **13,653,627** | **3,085,748 (60)** | **3,988,877 (60)** |

Total published tree: **20,728,252 bytes / 199 files** (20.73 MB decimal,
19.77 MiB). This includes all 120 compressed sidecars and both HTML fallback files;
the Actions ZIP size is a separate measurement. The 79 canonical assets total
13.65 MB. The artifact includes all ICU shards, lazy assets, and the schedule PDF;
they are not necessarily downloaded at initial navigation.

Largest canonical assets:

| File | Raw bytes |
|---|---:|
| `_framework/dotnet.native.muve7a13r4.wasm` | 3,001,957 |
| `_framework/System.Private.CoreLib.f8i88m577j.wasm` | 1,715,989 |
| Hero large WebP | 1,127,394 |
| `_framework/icudt_no_CJK.lfu7j35m59.dat` | 1,107,168 |
| `_framework/icudt_CJK.tjcz0u77k5.dat` | 956,416 |
| `_content/MudBlazor/MudBlazor.min.css` | 610,885 |
| `_framework/icudt_EFIGS.tptq2av103.dat` | 550,832 |
| Hero JPEG (not referenced in inspected source) | 503,422 |
| `_framework/AKarateFelgueiras.8c7ocrwu6q.wasm` | 480,021 |
| Schedule background large WebP | 405,518 |

### Actual HTTP response sample

Three production GET requests on 2026-12-28, with
`Accept-Encoding: br, gzip`, all returned HTTP 200 after publication. The body
bytes were recorded via curl's `%{size_download}` (without `--compressed`).
These are samples, not a browser waterfall or a total transferred payload.

| Resource | Response content encoding | Response body bytes | Published matching sidecar bytes |
|---|---|---:|---:|
| Native WASM runtime | gzip | 1,197,471 | 1,207,839 (.gz) |
| MudBlazor CSS | gzip | 69,588 | 65,532 (.gz) |
| Large hero WebP | none | 1,127,394 | n/a |

The sampled server responses are gzip (or identity for WebP), not the exact
precompressed sidecars. The presence of Brotli files on disk does not prove
Brotli delivery. The response headers showed `Vary: Accept-Encoding`.
Measure the browser's actual requested resources, transfer sizes, cache status,
ICU shard selection, third-party Google Analytics and startup sequence in #30.

## 3. Image inventory

The full paths, dimensions, hashes, source locations, `srcset` descriptors and
priority attributes are in the JSON file. The path prefixes below uniquely identify
the files within the measured artifact (except the explicitly distinguished JPEG
and WebP of the hero). All except the favicon are under `akaratefelgueiras/`.
The loading/priority column is **declared** source behavior; it does not assert
that the browser loaded the asset or when.

| Image / file prefix | Intrinsic size | Raw bytes | Source usage / declared loading |
|---|---:|---:|---|
| `20f2d6b5…webp` | 320 × 160 | 14,702 | FNKP logo, lazy |
| `21574107…webp` | 152 × 204 | 16,126 | UKSP logo srcset 152w, lazy |
| `2dc493e0…svg` | 184.2 × 100 | 653 | Decorative arrow, lazy |
| `4c47014f…webp` | 617 × 159 | 27,736 | IPDJ logo, lazy |
| `5cdc80c1…webp` | 298 × 421 | 37,746 | Shell logo (default loading), homepage logo (lazy) |
| `62cd82cd…webp` | 503 × 230 | 17,724 | CMF logo, lazy |
| `67a155fe…svg` | 227.6 × 260.2 | 2,459 | Martial artist illustration, lazy |
| `6a7fc0f9…svg` | 150 × 150.7 | 1,630 | No static image reference found |
| `6ba5226e…svg` | 200 × 200 | 621 | Decorative gradient, lazy |
| `79717934…webp` | 1200 × 801 | 10,842 | Schedule background srcset 1200w, lazy |
| `82a895de…webp` | 1799 × 1201 | 405,518 | Schedule background src/srcset 1799w, lazy |
| `91c788e0…svg` | 200 × 200 | 621 | Decorative gradient, lazy |
| `91fe4618…webp` | 820 × 615 | 42,110 | GymnoLixa src/srcset 820w, lazy |
| `95370456…webp` | 228 × 306 | 26,546 | UKSP logo src/srcset 228w, lazy |
| `98c91212…webp` | 410 × 308 | 39,372 | GymnoLixa srcset 410w, lazy |
| `d2d9fca1…jpg` | 1613 × 1210 | 503,422 | No static image reference found |
| `d2d9fca1…webp` | 1613 × 1210 | 1,127,394 | Hero src/srcset 1613w, eager + high |
| `d4b1ae05…webp` | 2000 × 1414 | 72,312 | Schedule/location, lazy; invalid 509w/1018w descriptors |
| `e161bbf4…webp` | 807 × 605 | 93,172 | Hero srcset 807w, eager + high |
| `e29c4648…webp` | 222 × 105 | 15,926 | JKA logo, lazy |
| `lcb-soft-devel.webp` | 400 × 250 | 11,364 | Footer MudImage; no explicit loading/priority |
| `favicon-akf.webp` | 280 × 280 | 35,894 | Shell favicon link; declares incorrect image/png type |

Observations:

- The hero JPEG and large WebP have identical decoded RGBA pixels and dimensions
  (decoded image hashes match); full RGB pixel equality was also checked. The JPEG
  is **623,972 bytes smaller** (55.35%) than the large WebP; using it instead of
  the current large image is a concrete optimization candidate. Confirm appearance
  and browser selection before removing/re-encoding either file. The 807px hero
  candidate is only 93,172 bytes, so viewport/DPR selection matters substantially.
- The other image variants have distinct content hashes. The 410w GymnoLixa variant
  is almost the same size as its 820w variant; the 1200w schedule background is far
  smaller than its 1799w version. Keep responsive variants where useful and review
  quality/encoding, not extensions alone.
- Both descriptors of `d4b1ae05…webp` point to the same actual 2000px-wide file.
  Review real responsive candidates rather than claiming smaller downloads.
- The two gradient SVGs have the same dimensions and length but are different
  byte contents; don't classify as exact duplicates. The sole exact byte-duplicate
  group across canonical files is the intentional `index.html`/`404.html` copy.
- All 14 native homepage image tags declare loading: 13 lazy, one eager/high.
  None of these 14 has width and height HTML attributes; existing CSS containers
  may still reserve space. Use the #30 layout-shift trace to confirm impact.
  The initial shell contains only its logo, so the hero is discovered through
  the Blazor-rendered markup, despite its high priority attribute.
- Unreferenced status is a lexical finding from the inspected Razor/shell
  sources, not proof that external links or runtime code never use those URLs.
  No image has been renamed, removed or re-encoded in this task.

Legacy #2 requested a buildable version with all images from the
`feature/clean-html` branch. The current successful publish contains 22
canonical images; the old issue's specific branch/content parity and interactive
rendering have not been verified. Leave #2 unchanged.

## 4. Dependencies and generated markup

Direct package references in `AKarateFelgueiras.csproj`: Microsoft.AspNetCore.Components.WebAssembly
10.0.1; Microsoft.AspNetCore.Components.WebAssembly.DevServer 10.0.1; MudBlazor 8.15.0.
`Program.cs` registers Mud services; `_Imports.razor` imports MudBlazor and its
services; shell links global Mud CSS and JS; layout contains MudPopoverProvider.

| MudBlazor payload | Raw bytes | Brotli bytes | Gzip bytes |
|---|---:|---:|---:|
| MudBlazor.min.css | 610,885 | 41,377 | 65,532 |
| MudBlazor.min.js | 75,407 | 14,181 | 16,503 |
| MudBlazor.6mfkcpkha1.wasm | 385,813 | 110,435 | 143,912 |
| **Direct total** | **1,072,105** | **165,993** | **225,947** |

The direct raw total is 7.85% of canonical output. Mud CSS is 99.46% of
the raw standalone CSS files (the homepage's own CSS is embedded in Razor).
These are measured asset sizes, not guaranteed removable bytes or savings
in first navigation. Cascading trimming, replacements and rendering behavior
must be measured separately.

| Source | Bytes | Lines | Mud component opening tags | Style attributes |
|---|---:|---:|---:|---:|
| `Pages/CustomPage.razor` | 237,779 | 7,085 | 6 | 426 |
| `Shared/CustomNavMenu.razor` | 8,425 | 140 | 35 | 29 |
| `Shared/CustomFooter.razor` | 1,482 | 26 | 6 | 5 |
| `Shared/CustomLayout.razor` | 143 | 8 | 1 | 0 |

Counts are lexical source measurements, not rendered DOM counts. The homepage
contains 168,331 bytes of embedded CSS (including whitespace), 266 div opening
tags, seven sections, 16 inline SVGs and no literal h1–h3 or main tags.
It embeds head/body markup in a component, repeats shell metadata, and includes
six media queries, viewport-based font sizing, global resets, and hundreds
of generated grid/ID rules (1,189 ID selector occurrences for 237 distinct IDs).
The app assembly is 480,021 raw bytes (37,887 Brotli / 75,063 Gzip), not just
the raw Razor source. FocusOnNavigate targets h1; verify actual headings and
navigation in the rendered page. The shell's `lang="en"` conflicts with
the Portuguese content. No standalone font files are published; source uses
system fonts. The shell also loads Google Analytics asynchronously and a
small download script; runtime starts before homepage content is rendered.

The source is a stronger reason to refactor the shared layout and homepage
than the assumption that converting everything to MudBlazor will help.
Prioritize semantic reusable Razor components and design tokens, preserve the
visual identity, and measure whether removing specific Mud features is worthwhile.

### Separate maintenance finding

Restore and publish both report NU1903 for
`Microsoft.Extensions.Validation` 10.0.1 (high severity), with advisory
[GHSA-rqwp-67g9-2w53](https://github.com/advisories/GHSA-rqwp-67g9-2w53).
This is a recorded CI warning, not a finding of an exploitable problem in the
deployed static site. Review the dependency graph/advisory and supported patched
versions in a separate dependency-maintenance PR; do not silently change the
baseline or suppress the warning. No package upgrade is included here.

## 5. Next investigations (#30, #38, #32)

1. Record a fresh mobile/desktop Lighthouse trace (multiple runs and consistent
   throttling/cache configuration). Baseline historical metrics: LCP 13.7s/3.1s,
   TBT 800ms/1120ms, CLS 0.2/0.141 (mobile/desktop). Identify the real LCP element,
   discovery/loading/render delay, long tasks and layout shifts. No new Lighthouse
   measurements are claimed in this issue.
2. Find the actual runtime/managed/ICU asset loading sequence and gzip/Brotli
   delivery in the network waterfall. Compare startup with the native runtime
   optimized workload in an isolated branch before considering AOT; AOT may
   increase transferred size. Do not select invariant globalization blindly:
   Portuguese formatting and culture behavior must continue to work.
3. Test early discovery of the real hero, correct image candidates, and explicit
   layout reservation. Confirm the smaller existing JPEG and ensure visual parity.
4. Replace generated inline CSS and markup incrementally; measure the nav/footer
   and Mud dependency removal separately from image changes. Keep shared component
   functionality, responsive behavior and accessibility.
5. For each optimization PR, re-run the script and report canonical size plus
   actual network/CPU metrics against this baseline. Keep GitHub Pages as the
   production platform, with no hosting, CMS, Shopify, authentication or DNS changes.

The baseline and script are committed for future comparisons because the Actions
artifact expires. They do not change production code, add runtime dependencies,
or establish a performance gain. Interactive browser validation and #30 remain
pending.
