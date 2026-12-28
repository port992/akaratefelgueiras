# M0-02 — Lighthouse production diagnostics (issue #30)

**Measured:** 2026-12-28 · **Status:** pre-revamp lab baseline, after security patch #50.
This is a diagnosis, not an optimization or a field Core Web Vitals result.

## 1. Provenance and repeatability

- URL: https://akaratefelgueiras.pt/
- Production source: 882b6fc5545378bd2c38f29f467b57ffd72426e0 (merged PR #50),
  .NET 10.0.16 / SDK 10.0.116, [successful Pages deployment 52395578447](https://github.com/port992/akaratefelgueiras/actions/runs/52395578447).
- Production artifact ID 18090329537, 13,599,941 ZIP bytes; SHA-256
  6d1ebe444552a3950af7e4cb7b9898f57ae3b98ef4d7b6a84edb9b5a97be7609.
  ZIP verified. Live decoded _framework/dotnet.js and all four before/after
  diagnostic samples match the published file SHA-256
  788244762934c607cb9aa079c16f654ea3506bf18e2b007d8a8a4ff4ed30c3c7.
  This ties the samples to the deployed bootloader, not independently to every HTTP resource.
- [Diagnostic run 52396000999](https://github.com/port992/akaratefelgueiras/actions/runs/52396000999):
  [mobile job](https://github.com/port992/akaratefelgueiras/actions/runs/52396000999/job/162072211463),
  [desktop job](https://github.com/port992/akaratefelgueiras/actions/runs/52396000999/job/162072210935).
  Both successful, before any app change.
- Lighthouse 13.9.1, Chrome 159.0.8154.58, Node 24.24.0, Ubuntu 26.04 runner image
  20261214.36.1 (Linux/X64, 4 logical CPUs). Independent runner per profile, three
  sequential fresh Lighthouse navigations with storage reset. Simulated throttling:
  mobile 150 ms RTT, 1638.4 kbps, 4x CPU, 412 × 823 @ 1.75 DPR;
  desktop 40 ms RTT, 10240 kbps, 1x CPU, 1350 × 940 @ 1 DPR.
  Environment and benchmark indices are recorded; runner hardware, Chrome
  and transitive npm dependencies can change.
- [RELEASE_BASELINE.md](RELEASE_BASELINE.md) is historical (pre-patch). Patched
  artifact: 199 files / 20,732,873 total bytes (+4,621), 79 canonical files /
  13,656,240 bytes (+2,613). Images and MudBlazor static CSS are unchanged.

Manual reproduction: GitHub Actions → **Lighthouse production diagnostics** →
**Run workflow**. Audits the live site only; does not deploy the branch or a preview.
Download/extract the two ZIP artifacts to lighthouse-mobile/ and lighthouse-desktop/
under a common directory. Run from a checkout containing this documentation:

    python scripts/summarize-lighthouse.py /path/to/extracted-artifacts --output /tmp/lighthouse-summary.json

The [compact evidence](lighthouse-summary.json) includes individual metrics,
timestamps, boot hashes, raw report/trace/log hashes, network groups, selected
requests, LCP phases, long tasks, layout-shift events and opportunities.
The raw ZIPs were verified against GitHub SHA-256 metadata:

| Artifact | ID | ZIP bytes | SHA-256 |
|---|---:|---:|---|
| lighthouse-mobile | 18092636784 | 3,469,075 | 260b8235c0688ed191623be9c23356f38f00a34af81cde5fd0c9bd592d4f8cd4 |
| lighthouse-desktop | 18091554112 | 3,385,901 | 16f51356a13cf6c94d5506d6e26f1121074e392510ca7fbf21a9a3851643e576 |

Raw reports, screenshots, traces and devtools logs expire after seven days;
the compact evidence is retained in Git and omits query strings, screenshots,
full page snippets and raw analytics events. Extraction is Python stdlib only.

## 2. Lab metrics

Times in milliseconds; transfer bytes include network overhead as reported by
Lighthouse, not the complete release folder. Median is per metric, not a synthetic
run. No INP inferred from TBT. Small-sample lab measurements, not CrUX p75.

| Profile / run | Score | FCP | LCP | TBT | CLS | SI | Transfer bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mobile 1 | 42 | 1367 | 13128 | 4011 | 0.000 | 4453 | 3,826,592 |
| Mobile 2 | 29 | 10325 | 14636 | 1765 | 0.000 | 10325 | 3,826,734 |
| Mobile 3 | 19 | 10387 | 14977 | 1765 | 0.200 | 10387 | 3,826,738 |
| **Mobile median** | **29** | **10325** | **14636** | **1765** | **0.000** | **10325** | **3,826,734** |
| Desktop 1 | 49 | 418 | 3252 | 751 | 0.141 | 1232 | 4,770,480 |
| Desktop 2 | 52 | 2241 | 3209 | 288 | 0.141 | 2241 | 4,770,581 |
| Desktop 3 | 52 | 2260 | 3219 | 288 | 0.141 | 2260 | 4,770,618 |
| **Desktop median** | **52** | **2241** | **3219** | **288** | **0.141** | **2241** | **4,770,581** |

Targets: LCP ≤ 2500 ms, TBT ≤ 200 ms, CLS ≤ 0.1. Mobile CLS median hides the
0.2 sample; require every repeat to meet CLS target before calling it fixed.
User-reported original PSI (desktop/mobile): score 46/40, FCP 300/1200 ms,
LCP 3100/13700 ms, TBT 1120/800 ms, CLS 0.141/0.2, SI 1700/7000 ms.
Different test environments: do not infer regression/improvement from these
deltas. Mobile FCP/score and TBT vary materially despite virtually identical
transfer, so inspect repeated runs and traces rather than rely on one score.

## 3. LCP: image discovery behind WASM startup

All six LCP elements are the hero image, alt **Imagem Dojo Escola Secundária de
Felgueiras**, selector:

    div#sfbdRrdvhv3Ijz2z > div#t0AzYrfHFydBWGSC > div#RcQrFCTompv043nZ > img

All six: eager yes, high priority yes, discoverable in initial document **no**.
Initial HTML contains the loading logo and Blazor boot script, not the hero.
An eager/high-priority image created after WASM startup cannot be discovered by
the HTML preload scanner beforehand.

Representative runs (median simulated LCP for each profile), observed trace phases
in ms, **not the simulated LCP timeline**:

| Observed phase | Mobile 2 | Desktop 3 |
|---|---:|---:|
| TTFB | 24.4 | 18.6 |
| Resource load delay | 1201.1 | 921.0 |
| Resource load duration | 9.6 | 11.9 |
| Element render delay | 106.0 | 233.8 |
| Observed LCP, rounded | 1341 | 1185 |
| Simulated LCP (lab metric) | 14636 | 3219 |

Observed discovery delay ranges 1201–1802 ms mobile and 918–1423 ms desktop;
download itself is 7–10 ms mobile and 12–53 ms desktop on the fast runner
network. Simulated timing is much higher: mobile 2 simulated resource delay
8260 ms and duration 4950 ms, desktop 3 1401/1620 ms. Do not equate observed
network timings with simulated user experience.

Representative waterfall relative to navigation (observed times, ms):

| Request | Mobile 2 start → end | Desktop 3 start → end |
|---|---:|---:|
| dotnet.js | 90 → 96 | 55 → 60 |
| dotnet.native.brtyf2p7t5.wasm | 115 → 247 | 74 → 188 |
| Hero | 1225 → 1234 | 939 → 951 |

Mobile consistently requests e161bbf4f05e189caf839f9e901ae17a.webp (807w,
93,172 raw bytes, ~93.4 KB transferred); desktop d2d9fca1d86d3b22425d4c58a58d674d.webp
(1613w, 1,127,394 raw bytes, ~1.128 MB transferred). Previous inventory
identified pixel-identical decoded JPEG of larger hero (503,422 bytes,
623,972 bytes smaller); test it or re-encode at visually validated quality.
Do not preload both variants. Correct intrinsic widths and sizes, test
DPR/viewport selection: previous inventory identified other invalid srcset
descriptors. Early discovery/preloading is a hypothesis; it is not sufficient
if the UI cannot render until Blazor initializes.

## 4. Transfer, main thread and opportunities

Representative median-LCP runs, mutually exclusive network groups:

| Resource group | Mobile 2 requests / bytes | Desktop 3 requests / bytes |
|---|---:|---:|
| Framework | 47 / 3,151,593 | 47 / 3,151,435 |
| MudBlazor static CSS and JS | 2 / 86,620 | 2 / 86,628 |
| Images | 14 / 361,325 | 9 / 1,305,581 |
| Other first-party | 5 / 40,868 | 5 / 40,855 |
| Third-party | 2 / 186,328 | 2 / 186,119 |
| **Total** | **70 / 3,826,734** | **65 / 4,770,618** |

Within framework (mobile 2): native runtime 1,198,528 transferred / 3,002,854 raw
bytes; MudBlazor managed WASM 142,222 / 385,813; ICU EFIGS 197,433 / 550,832.
Only EFIGS downloaded in these six runs; all three shards in release folder
are not initial payload. A globalization change must preserve Portuguese culture,
date/number formatting and other supported locales. No evidence that this requires
invariant mode.

- Median main-thread work 5544 ms mobile / 1174 ms desktop; bootup-time audit
  4509 / 948 ms. Script evaluation group median ~4486 / 957 ms.
  Longest native JS task dotnet.native.bbiwzaak48.js ranges 1545–1786 ms
  mobile and 650–670 ms desktop; next documented task attributed to / is
  633–804 ms mobile / 121–139 ms desktop. Attribution is not a function-level
  .NET profile. Investigate startup and rendered tree, not simply network.
- Unused CSS opportunity ~96 KB each profile. MudBlazor: mobile representative
  run 68,881 of 69,633 transfer-byte estimate (98.92%); desktop 68,792 of
  69,633 (98.79%). Generated inline styles account for ~27.3 KB of 33.7 KB
  estimated CSS bytes. Coverage is initial navigation only; menu/dialog/responsive
  states might need those rules. The managed assembly and JS have additional
  costs; measure a build where components are replaced, rather than assuming
  savings from deleting the CSS alone.
- DOM 561 elements mobile / 541 desktop; max depth 17, max children 15.
  Historical source inventory records ~237 KB generated Razor and hundreds of
  inline styles. Simplifying markup and CSS is a hypothesis, not proof that DOM
  size alone is the primary LCP cause.
- Unused JS opportunity ~123 KB; Google Tag Manager script contributes roughly
  78 KB of estimated unused JS and ~186 KB transfer, 68–108 ms observed
  main-thread attribution mobile / 51–97 ms desktop. Analytics requests are
  present; review initialization/consent and defer non-critical telemetry if
  appropriate without losing required functionality. Do not remove analytics
  or introduce ads during diagnostic work.
- Mobile render-blocking audit estimates FCP savings 150–450 ms across runs,
  zero estimated LCP savings; MudBlazor CSS and app CSS listed. Desktop
  estimates zero. Image delivery audit estimates ~224 KB mobile and ~1.06 MB
  desktop reduction in representative runs. Estimates are modelled
  opportunities, not additive or guaranteed savings.

## 5. CLS: loading shell transition, plus unsized image

Desktop 3/3 runs have a single main-frame layout-shift event without recent
input, score 0.140824. Mobile run 3 has one such event with score 0.199992;
the other two runs show zero. Lighthouse attributes shifted element to body.
Trace impacted rectangles (x, y, width, height; viewport-clipped):

| Profile | Before | After |
|---|---|---|
| Desktop | [0,188,1335,283] | [0,0,1335,940] |
| Mobile run 3 | [0,165,412,282] | [0,0,412,823] |

Old position matches 20vh; height matches loading logo's 298 × 421 aspect ratio
at approximately 200 px width. Source .loading-logo has margin:20vh auto 0 auto;
max-width:200px; width:50vw. The shifted full body and proximity to the LCP
candidate (desktop run 2 ~64 ms, mobile run 3 ~25 ms) strongly suggest the startup
loading-shell → real-page geometry transition. This is a trace-supported
hypothesis, not a controlled before/after causal experiment yet.
On mobile run 3 Lighthouse also flags footer's unsized img.mud-image
(Logo LCB Soft Develop) as possible contributor. Reserve intrinsic dimensions/
aspect ratios for all media; stabilize the initial shell's geometry and verify
shift events disappear in repeat tests rather than masking the symptom behind a spinner.

## 6. Prioritized hypotheses / next work

| Priority | Evidence and proposal | Validate |
|---|---|---|
| P0 | Stabilize shell + shared layout (#3 / shared-layout issue); body shift reproducible desktop and intermittent mobile. | CLS ≤ 0.1 every repeat; preserve responsive layout, nav and logo. |
| P0 | Discover responsive hero during initial HTML parsing; evaluate minimal static shell/critical content within GitHub Pages constraints. | Earlier request relative to WASM, correct candidate, no duplicate preload, LCP and FCP improvement. |
| P0 | Reduce desktop hero and other incorrectly sized images (#32). | Compare actual transferred bytes, intrinsic dimensions, DPR rendering and visual quality. |
| P1 | Incrementally replace simple MudBlazor layout components and reduce generated markup (#3 / shared-layout issue). | Build/inventory + Lighthouse before/after; nav, keyboard, dialogs, footer and content parity. Retain components where value exceeds measured cost. |
| P1 | Profile runtime startup, inspect trimming and workloads; test deferred features and culture-safe data loading. | TBT, long tasks, transferred framework bytes and functionality. Keep AOT off until controlled A/B proves a net benefit. |
| P2 | Evaluate telemetry load order and consent; reserve future ad slots to avoid new shifts. | Repeat traces; maintain required analytics and privacy behavior. No ads or CMS added now. |

M0 is evidence collection. Next stage starts with design tokens (#3), then shared
layout and institutional homepage (#32), using these hypotheses as acceptance/
measurement criteria. Keep existing color identity, Blazor WASM, static GitHub
Pages hosting and no paid infrastructure. Measure each change separately where
practical, after publication to the same URL or document any preview environment
separately. No app, dependency, AOT, hosting or analytics configuration was changed
by this PR. No manual interaction or visual parity test was performed; those belong
in implementation PRs.
