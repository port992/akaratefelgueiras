# AKF Website Revamp — GitHub Roadmap

Prepared 2026-12-28 · Repository: [port992/akaratefelgueiras](https://github.com/port992/akaratefelgueiras)
  
Companion to [PROJECT_HANDOVER.md](../PROJECT_HANDOVER.md).
  
**Status: task backlog registered in GitHub.** The repository has moved to `port992/akaratefelgueiras`. The GitHub integration was authorized on 2026-12-28; the master tracking issue is [#35](https://github.com/port992/akaratefelgueiras/issues/35). All 15 task issues are registered. Actual native milestone objects and assignments are pending (the connector does not expose a create-milestone operation).

## Roadmap overview

| Milestone | Scope | Initial status | Completion gate |
|---|---|---|---|
| M0 — Discovery and architecture | Inventory, baseline, diagnostics, handover | In progress | Baseline and evidence recorded; decisions versioned |
| M1 — Technical and visual foundation | Tokens, shared components, MudBlazor evaluation, deployment groundwork | Next | Accessible and responsive shared layout; measurements recorded |
| M2 — Institutional website | Rebuild homepage, preserve existing content and behaviour | Planned | Content parity and responsive regression checks |
| M3 — Static editorial platform | Build-time Markdown, listings and article detail | Planned | Valid static output, direct URLs and article metadata |
| M4 — Advertising and sponsorship | Optional article ad placements and campaigns | Planned | Non-intrusive, clearly labelled, stable slots; consent reviewed |
| M5 — Quality and release | SEO, accessibility, performance, CI/CD and publication | Planned | Release criteria met or exceptions explicitly approved |
| M6 — CMS and editorial authentication | Cost-free CMS selection and future implementation | Deferred | Separate approval of cost, security and editorial workflow |
| M7 — Headless Shopify | Public commerce integration | Deferred | Separate scope and budget approval |

No target dates or assignees have been agreed. Keep M6 and M7 out of current implementation; their order may change.

## Working agreement

- Production: GitHub Pages, custom domain `akaratefelgueiras.pt`. Docker/NGINX are local-test infrastructure only.
- Keep Blazor WebAssembly / .NET 10; preserve AKF colours and identity. Build native semantic Razor/HTML/CSS components where justified. MudBlazor removal is conditional on simplicity and measurement.
- Keep scope static until a future separately approved CMS or commerce phase. No new backend, database, authentication system or Shopify integration in M0–M5.
- Use small, reviewable feature branches and PRs referencing the issue number. Do not merge or deploy without explicit approval.
- Keep issue descriptions in English, consistent with the existing GitHub issues and Cline handover. The public website remains Portuguese (Portugal).
- Do not silently close or delete historical work. Adapt existing relevant issues by preserving their original descriptions under a historical-context heading.
- Track performance before/after changes. Record the test environment, build output, report links and metric medians where possible.

## Baseline (2026-12-21, user-reported Lighthouse results)

| Metric | Desktop | Mobile | Target |
|---|---:|---:|---:|
| Performance | 46 | 40 | ≥95 / ≥90 |
| Accessibility | 93 | 90 | ≥95 both |
| Best Practices | 100 | 100 | ≥95 both |
| SEO | 100 | 100 | ≥95 both |
| FCP | 0.3 s | 1.2 s | ≤1.8 s |
| LCP | 3.1 s | 13.7 s | ≤2.5 s |
| TBT | 1120 ms | 800 ms | ≤200 ms |
| CLS | 0.141 | 0.2 | ≤0.1 |
| Speed Index | 1.7 s | 7.0 s | Improve; reference ≤3.4 s |

[Desktop report](https://pagespeed.web.dev/analysis/https-akaratefelgueiras-pt/n6vvg6qcwxlm0x0hx8mlhh?form_factor=desktop). No CrUX field data was visible; these are lab results. Targets are quality goals, not verified production performance. Do not infer the LCP element or attribute TBT to MudBlazor without traces.

## Master tracking issue

**Title:** [Roadmap] AKF website revamp — M0–M7

Track tasks in the [master issue #35](https://github.com/port992/akaratefelgueiras/issues/35) and tick phases only when their acceptance criteria are met. M6 and M7 are deferred, not blocking the initial release.

## Issue backlog

Each heading includes the agreed issue scope and original registration action. Task IDs are stable planning references. The corresponding GitHub issues are in the register below.

| Task ID | Issue | Title |
|---|---|---|
| M0-01 | [#36](https://github.com/port992/akaratefelgueiras/issues/36) | [M0] Version the technical handover and revamp roadmap |
| M0-02 | [#30](https://github.com/port992/akaratefelgueiras/issues/30) | [M0] Diagnose Lighthouse performance on mobile and desktop |
| M0-03 | [#37](https://github.com/port992/akaratefelgueiras/issues/37) | [M0] Establish a reproducible Release artifact and asset baseline |
| M1-01 | [#3](https://github.com/port992/akaratefelgueiras/issues/3) | [M1] Extract and standardize AKF design tokens |
| M1-02 | [#38](https://github.com/port992/akaratefelgueiras/issues/38) | [M1] Rebuild shared layout, navigation and footer; evaluate MudBlazor removal |
| M1-03 | [#39](https://github.com/port992/akaratefelgueiras/issues/39) | [M1] Prepare official GitHub Pages CI/CD migration |
| M2-01 | [#32](https://github.com/port992/akaratefelgueiras/issues/32) | [M2] Rebuild the institutional homepage as semantic Razor sections |
| M2-02 | [#6](https://github.com/port992/akaratefelgueiras/issues/6) | [M2] Verify responsive rendering and institutional content parity |
| M3-01 | [#40](https://github.com/port992/akaratefelgueiras/issues/40) | [M3] Define Markdown article schema and build-time content generation |
| M3-02 | [#41](https://github.com/port992/akaratefelgueiras/issues/41) | [M3] Implement news listing, article pages and discoverability |
| M4-01 | [#42](https://github.com/port992/akaratefelgueiras/issues/42) | [M4] Implement optional article advertising and sponsorship |
| M5-01 | [#43](https://github.com/port992/akaratefelgueiras/issues/43) | [M5] Validate accessibility, SEO and performance against baseline |
| M5-02 | [#44](https://github.com/port992/akaratefelgueiras/issues/44) | [M5] Validate official Pages workflow and release the revamp |
| M6-01 | [#45](https://github.com/port992/akaratefelgueiras/issues/45) | [M6] Evaluate cost-free CMS and editorial authentication |
| M7-01 | [#46](https://github.com/port992/akaratefelgueiras/issues/46) | [M7] Scope the public Headless Shopify store |

### M0-01 — [M0] Version the technical handover and revamp roadmap

**Create new** · Priority: high · Dependencies: none.

Version the agreed handover and roadmap in the repository. Use a dedicated documentation branch (suggested `docs/akf-revamp-roadmap`) and a documentation-only PR targeting `main`.

Acceptance criteria:

- [ ] `PROJECT_HANDOVER.md` contains the complete agreed handover.
- [ ] Roadmap describes M0–M7, current scope and deferred work.
- [ ] Existing website, workflow and production settings are untouched.
- [ ] PR is reviewable; no production merge or deployment occurs without approval.

### M0-02 — [M0] Diagnose Lighthouse performance on mobile and desktop

**Update existing [#30](https://github.com/port992/akaratefelgueiras/issues/30)** · Priority: critical · Dependencies: none.

Replace the old assumption that conversion to MudBlazor solves performance. Preserve its original report/history. Start with mobile LCP 13.7 s, desktop TBT 1120 ms and CLS above target.

Acceptance criteria:

- [ ] Record original Lighthouse scores and metric values for both device profiles.
- [ ] Identify actual LCP elements and break down resource discovery, loading and render delay.
- [ ] Capture Opportunities/Diagnostics, long tasks or performance traces; investigate runtime startup, generated markup, CSS, JS, images and analytics.
- [ ] Identify sources of layout shifts.
- [ ] Record prioritized hypotheses and evidence before rewriting UI or enabling AOT.

### M0-03 — [M0] Establish a reproducible Release artifact and asset baseline

**Create new** · Priority: high · Dependencies: none.

Run an unchanged Release publish in a reproducible environment. Review existing asset paths and the oversized generated homepage.

Acceptance criteria:

- [ ] Document SDK version, command, commit and output directory.
- [ ] Record total published size and breakdown by WASM/assemblies, CSS, JS, fonts and images.
- [ ] Record compressed sizes where available; distinguish on-disk sizes from transferred bytes.
- [ ] Inventory images, dimensions, duplicates, priority and loading mode.
- [ ] Document current MudBlazor usage, dependencies and generated HTML/CSS issues.
- [ ] Preserve the baseline for later comparisons.

Review related legacy [#2](https://github.com/port992/akaratefelgueiras/issues/2); do not change its state until its original scope is reviewed.

### M1-01 — [M1] Extract and standardize AKF design tokens

**Update existing [#3](https://github.com/port992/akaratefelgueiras/issues/3)** · Dependencies: M0-03.

Preserve the historical design reference and current brand. Extract actual colours, typography, spacing, logos and breakpoints from the current site.

Acceptance criteria:

- [ ] Verify actual brand colours and logo variants against the live/source design.
- [ ] Centralize CSS variables and common styles without arbitrary brand changes.
- [ ] Set clear responsive and focus/interaction styles.
- [ ] Root language is `pt-PT`; use semantic layout foundations.
- [ ] Confirm visual consistency and contrast across desktop and mobile.

### M1-02 — [M1] Rebuild shared layout, navigation and footer; evaluate MudBlazor removal

**Create new** · Dependencies: M0-02, M0-03, M1-01.

Replace simple MudBlazor usage with native Razor/HTML/CSS where beneficial. Preserve menu destinations, accessibility, contact links and responsive behaviour.

Acceptance criteria:

- [ ] Header, navigation, footer and reusable base components are semantic, keyboard accessible and responsive.
- [ ] Compare published and transferred payloads and comparable Lighthouse results before/after.
- [ ] Remove provider imports, service registration, CSS/JS and package only when no longer used and tests pass.
- [ ] Document tradeoffs if retaining any MudBlazor dependencies.
- [ ] No changes to production during the evaluation.

### M1-03 — [M1] Prepare official GitHub Pages CI/CD migration

**Create new** · Dependencies: M0-01, M0-03.

Inspect the current workflow and actual GitHub Pages configuration. Plan official Actions artifact-based publication without activating the migration yet.

Acceptance criteria:

- [ ] Validate restore, build and static publication commands on the dedicated branch.
- [ ] Draft workflow with least-privilege Pages permissions and verified compatible Actions versions.
- [ ] Document custom domain, `base href="/"`, current fallback routing and Pages source transition.
- [ ] Test proposed artifact contents and prepare rollback; plan controlled migration in M5.
- [ ] Do not alter Pages settings, DNS, production workflow or publish without approval.

### M2-01 — [M2] Rebuild the institutional homepage as semantic Razor sections

**Update existing [#32](https://github.com/port992/akaratefelgueiras/issues/32)** · Dependencies: M1-01, M1-02.

Supersede the old instruction to convert all sections to MudBlazor. Preserve its original checklist and history. Replace generated markup with manageable components.

Acceptance criteria:

- [ ] Hero, mission/values, history, schedules/locations, activities, partners and contact sections preserve verified institutional content and imagery.
- [ ] Existing schedule download and all existing meaningful navigation anchors remain functional or have intentional documented redirects/replacements.
- [ ] Semantic headings and landmarks; unique, stable element IDs.
- [ ] Remove repetitive inline styles and generated markup where replaced.
- [ ] Reserve image dimensions, use suitable responsive image variants and prioritize actual LCP resource.
- [ ] Avoid invented content or claims; verify mobile and desktop layouts.

### M2-02 — [M2] Verify responsive rendering and institutional content parity

**Update existing [#6](https://github.com/port992/akaratefelgueiras/issues/6)** · Dependencies: M2-01.

Acceptance criteria:

- [ ] Review representative mobile, tablet and desktop viewports.
- [ ] No horizontal scrolling, clipping, overlap or layout instability.
- [ ] Menus, all links, schedules/downloads, contacts and keyboard navigation work.
- [ ] Visual checks confirm AKF identity and section content parity.
- [ ] Record regressions and before/after screenshots; fix regressions before release.

Legacy [#7](https://github.com/port992/akaratefelgueiras/issues/7) (animations and icons) remains unchanged; optional animation is not a revamp requirement. Consider only lightweight transitions respecting reduced-motion preferences.

### M3-01 — [M3] Define Markdown article schema and build-time content generation

**Create new** · Dependencies: M0-01, M1-01.

Keep content in `Content/News/{year}/{slug}.md`. Generate validated static catalogue and article content at build time. Keep public content models independent of the source so a future CMS can replace Markdown.

Acceptance criteria:

- [ ] Schema includes title, slug, description, publication date, author, category, image, optional sponsorship metadata.
- [ ] Validate unique slugs, metadata, assets and malformed content during build.
- [ ] Drafts and unpublished articles excluded from public artifacts.
- [ ] Generated catalog and article output included in static publish; avoid unnecessary runtime parsing.
- [ ] Decide separately whether and which Medium articles to migrate; no assumed bulk migration.

### M3-02 — [M3] Implement news listing, article pages and discoverability

**Create new** · Dependencies: M3-01, M2-01.

Acceptance criteria:

- [ ] Public list and individual article pages use stable Portuguese-friendly URLs.
- [ ] Recent news can be surfaced on the homepage without excessive loading.
- [ ] URLs work when opened directly and on refresh on GitHub Pages.
- [ ] Validate HTTP status and initial HTML for indexable article pages; do not rely solely on client-rendered metadata or 404 fallback for SEO.
- [ ] Unique titles/descriptions, canonical URLs, appropriate social metadata and sitemap entries.
- [ ] Accessible, responsive, clearly organised articles and images.

### M4-01 — [M4] Implement optional article advertising and sponsorship

**Create new** · Dependencies: M3-02.

Initial static configuration for direct sponsorships. No third-party ad network integration yet.

Acceptance criteria:

- [ ] Article placements optional and not intrusive; no ad overlay or homepage disruption.
- [ ] Configurable sponsor, placement, destination and campaign date range.
- [ ] Sponsored content clearly identified; empty/inactive slots do not render.
- [ ] Reserve space for active placements to avoid CLS.
- [ ] Review privacy/consent implications before enabling external tracking or personalised advertising.

### M5-01 — [M5] Validate accessibility, SEO and performance against baseline

**Create new** · Dependencies: M2-02, M3-02, M4-01.

Acceptance criteria:

- [ ] Run comparable mobile and desktop Release tests, ideally repeated runs with medians.
- [ ] Record baseline versus candidate for each metric, including LCP/TBT/CLS and payload size.
- [ ] Verify keyboard navigation, focus, contrast, language, headings, link names, responsive views and reduced-motion behaviour.
- [ ] Validate canonical URLs, metadata, sitemap, robots, article status codes and share previews.
- [ ] Review analytics/consent and advertising behaviour; no unapproved new tracking.
- [ ] Meet performance/quality targets or document measured limitations, proposed follow-up and explicit acceptance.

### M5-02 — [M5] Validate official Pages workflow and release the revamp

**Create new** · Dependencies: M1-03, M5-01.

Acceptance criteria:

- [ ] Review build artifacts, PR checks and rollback plan.
- [ ] Obtain explicit release approval; coordinate any required Pages source setting change.
- [ ] Preserve custom domain, HTTPS and root base path; keep existing deployment recoverable.
- [ ] Validate production homepage, deep links, assets, schedule download, news and sponsor placements.
- [ ] Run post-release Lighthouse and smoke checks; record release commit and results.

### M6-01 — [M6] Evaluate cost-free CMS and editorial authentication

**Create new, deferred** · Depends on explicit future phase approval.

Acceptance criteria for selection, not current implementation:

- [ ] No mandatory software, service, hosting or database fee; assess free-tier reliability and quotas.
- [ ] Directors can manage articles and images through a visual browser UI without programming or Git/GitHub knowledge.
- [ ] Individual accounts, role-based permissions, MFA, permission revocation and secure sessions.
- [ ] Draft/publish workflow, audit history where available, content export and tested backup/restore.
- [ ] Evaluate build-triggered publication versus public API; preserve static hosting if appropriate.
- [ ] Record candidates and tradeoffs (Strapi, Directus, Decap or alternatives); verify current terms when evaluating.
- [ ] Do not implement CMS or authentication in M0–M5.

### M7-01 — [M7] Scope the public Headless Shopify store

**Create new, deferred** · Depends on explicit future phase approval and budget.

Acceptance criteria for selection, not current implementation:

- [ ] Public product catalog, cart and checkout requirements agreed.
- [ ] Evaluate Storefront API and Shopify-hosted checkout; confirm permitted marginal cost and any recurring expenses.
- [ ] Separate commerce customers from CMS editorial identities.
- [ ] No private/admin Shopify credentials in browser-delivered code. Privileged operations require a secure server-side boundary.
- [ ] Identify backend need, commerce privacy/security and integration costs when scope is known.
- [ ] Do not implement Shopify in M0–M5.

## Existing issue reconciliation

Repository inventory at preparation time:

| Issue | Original title | Proposed action |
|---|---|---|
| #30 | Invest some time investigating improvements on mobile and desktop | Update as M0-02, keep original context |
| #3 | Adjust all the styling and add logos | Update as M1-01, keep original context |
| #32 | Convert sections to MudBlazor components | Update as M2-01; supersede original strategy without erasing history |
| #6 | Adjust mobile rendering | Update as M2-02, keep original context |
| #2 | Compile the webpage with the images | Reference from M0-03; verify separately before closing |
| #7 | Add animations and icons | Retain unchanged; optional work outside current scope |

The public milestones page showed zero open and zero closed milestones when inspected. Recheck before writing. There were 6 open standalone issues and no open PRs in the inspected issue listing. The default `main` branch was protected.

## Registration and next steps

- [x] Confirm repository access and check existing issues and branches.
- [x] Create central tracking issue #35; register eleven new work issues and update four existing ones, keeping historical context.
- [x] Create dedicated documentation branch and prepare the handover and roadmap for review.
- [ ] Create native GitHub milestones M0–M7 (no agreed dates) and associate all task issues, when the required capability is available.
- [ ] Review/approve the documentation PR before merging.
- [ ] Start M0 diagnostics with #30 and #37; no production changes without explicit approval.

