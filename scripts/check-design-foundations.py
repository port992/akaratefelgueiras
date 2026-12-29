#!/usr/bin/env python3
"""Compare two local Release wwwroot trees (no deployment or analytics requests).

Dependencies: playwright==1.62.0, Pillow==13.0.0, installed Chrome/Chromium.
Use --chrome to select the runner's browser. Screenshots are diagnostic artifacts;
pixel differences are reported, not a permanent ban on intentional redesigns.
"""
import argparse
import functools
import http.server
import hashlib
import io
import re
import json
from pathlib import Path
import threading
from urllib.parse import urlsplit

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright


SECTIONS = ["home", "missao-valores", "a-historia", "horarios-locais",
            "saiba-mais", "parceiros", "contacto"]
PROFILES = {"mobile": (412, 823), "desktop": (1350, 940)}
PAIRS = [
    ("--akf-color-text", "--akf-color-white"),
    ("--akf-color-slate", "--akf-color-surface"),
    ("--akf-color-on-primary", "--akf-color-primary"),
    ("--akf-color-link", "--akf-color-white"),
    ("--akf-color-link", "--akf-color-surface"),
    ("--akf-color-nav-text", "--akf-color-surface"),
    ("--akf-color-focus-light", "--akf-color-focus-dark"),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def serve(root):
    handler = functools.partial(QuietHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def luminance(color):
    color = color.strip().lstrip("#")
    assert len(color) == 6, color
    values = [int(color[n:n+2], 16) / 255 for n in (0, 2, 4)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values]
    return sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))


def contrast(a, b):
    lo, hi = sorted((luminance(a), luminance(b)))
    return (hi + .05) / (lo + .05)


def capture(browser, root, profile, label, output):
    server = serve(root)
    width, height = PROFILES[profile]
    origin = f"http://127.0.0.1:{server.server_port}"
    context = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=1, reduced_motion="reduce",
                                  locale="pt-PT")
    errors = []
    try:
        # Keep test traffic local: the site must render without third-party
        # telemetry, and no visit is counted in production analytics.
        context.route("**/*", lambda route: route.continue_()
                      if route.request.url.startswith(origin + "/")
                      or urlsplit(route.request.url).scheme in ("data", "blob")
                      else route.abort())
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(origin + "/", wait_until="domcontentloaded")
        page.locator("#contacto").wait_for(state="attached", timeout=60000)
        page.locator(".akf-site-header, .mud-appbar").wait_for(state="visible", timeout=15000)
        # Compare completed content, not the loading shell or which lazy image
        # happened to be fetched by the screenshot operation.
        page.evaluate("""async () => {
          for (const img of document.images) img.loading = 'eager';
          await Promise.all([...document.images].map(img => img.decode().catch(() => {})));
          await document.fonts.ready;
          window.scrollTo({top: 0, behavior: 'instant'});
        }""")
        page.wait_for_timeout(500)

        result = page.evaluate("""ids => ({
          lang: document.documentElement.lang,
          heads: document.querySelectorAll('head').length,
          bodies: document.querySelectorAll('body').length,
          sectionRects: Object.fromEntries(ids.map(id => {
            const r = document.getElementById(id).getBoundingClientRect();
            return [id, {x: r.x, y: r.y, width: r.width, height: r.height}];
          })),
          mainSections: document.querySelectorAll('main#main-content section').length,
          footer: !!document.querySelector('footer'),
          nav: (() => { const s = getComputedStyle(document.querySelector('.akf-site-header, .mud-appbar'));
            return {color: s.color, background: s.backgroundColor, position: s.position}; })(),
          rootFont: getComputedStyle(document.documentElement).fontSize,
          hero: (() => { const e = document.querySelector('#home img[fetchpriority=high]');
            const r = e.getBoundingClientRect();
            return {width: r.width, height: r.height, loaded: e.complete && e.naturalWidth > 0}; })(),
          logo: [...document.images].some(i => i.getAttribute('src')?.includes('5cdc80c184087119d255cf9f629e95e8.webp') && i.naturalWidth > 0),
          schedule: !![...document.querySelectorAll('button')].find(e => e.textContent.includes('Transferir Horários')),
          text: ids.map(id => document.getElementById(id).innerText.trim()),
        })""", SECTIONS)
        assert result["hero"]["loaded"] and result["logo"] and result["schedule"], result
        assert not errors, errors
        screenshot = output / f"{profile}-{label}.png"
        page.screenshot(path=str(screenshot), full_page=True, animations="disabled")

        if label == "candidate":
            assert result["lang"] == "pt-PT"
            assert result["heads"] == result["bodies"] == 1
            assert result["mainSections"] == len(SECTIONS) and result["footer"]
            values = page.evaluate("""names => Object.fromEntries(names.map(name => [
                name, getComputedStyle(document.documentElement).getPropertyValue(name).trim()
            ]))""", sorted({name for pair in PAIRS for name in pair}))
            ratios = {f"{a} / {b}": round(contrast(values[a], values[b]), 2) for a, b in PAIRS}
            assert all(value >= 4.5 for value in ratios.values()), ratios
            result["contrast"] = ratios

            # First keyboard action reveals the skip link; verify it targets
            # main. Test the actual keyboard behavior as well as geometry.
            page.keyboard.press("Tab")
            skip = page.locator(".akf-skip-link")
            assert skip.evaluate("e => e === document.activeElement")
            assert skip.evaluate("e => e.getBoundingClientRect().top >= 0")
            assert skip.get_attribute("href") == "#main-content"
            page.screenshot(path=str(output / f"{profile}-focus.png"), animations="disabled")
            page.keyboard.press("Enter")
            page.wait_for_function("document.activeElement.id === 'main-content'", timeout=10000)
            result["skipFocusedMain"] = True
            # Run navigation checks against freshly
            # rendered page state and avoid an active skip link in screenshots.
            page.goto(origin + "/", wait_until="domcontentloaded")
            page.locator("#contacto").wait_for(state="attached", timeout=60000)
            nav = page.locator(".akf-site-header")
            nav.locator('nav[aria-label="Navegação principal"]').wait_for(state="attached")
            menu = nav.locator(".akf-menu-toggle")
            blog = nav.locator(".akf-blog-toggle")
            if profile == "mobile":
                menu.focus()
                page.keyboard.press("Enter")
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'true'")
            else:
                assert not menu.is_visible()
            for section in SECTIONS[1:]:
                nav.locator(f'a[href="/#{section}"]').wait_for(state="visible", timeout=10000)
            result["navigationVisible"] = True

            blog.focus()
            page.keyboard.press("Enter")
            for title in ("Época 25/26", "Karaté Kids"):
                nav.get_by_role("link", name=title).wait_for(state="visible", timeout=10000)
            page.screenshot(path=str(output / f"{profile}-menu.png"), animations="disabled")
            page.keyboard.press("Escape")
            page.wait_for_function("document.querySelector('.akf-blog-toggle').getAttribute('aria-expanded') === 'false'")
            assert blog.evaluate("e => e === document.activeElement")
            if profile == "mobile":
                page.keyboard.press("Escape")
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'false'")
                assert menu.evaluate("e => e === document.activeElement")
                assert not nav.locator('a[href="/#contacto"]').is_visible()
                page.keyboard.press("Enter")
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'true'")
            history_link = nav.locator('a[href="/#a-historia"]')
            history_link.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("location.hash === '#a-historia' && document.activeElement.id === 'a-historia'", timeout=10000)
            assert page.evaluate("""() => {
                const r = document.getElementById('a-historia').getBoundingClientRect();
                const h = document.querySelector('.akf-site-header').getBoundingClientRect();
                return r.top >= h.bottom - 2 && r.top < innerHeight;
            }""")
            result["historyKeyboardNavigation"] = True
            if profile == "mobile":
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'false'")
                menu.focus()
                page.keyboard.press("Enter")
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'true'")
            schedule_link = nav.locator('a[href="/#horarios-locais"]')
            schedule_link.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("location.hash === '#horarios-locais'", timeout=10000)
            page.wait_for_function("document.activeElement.id === 'horarios-locais'", timeout=10000)
            if profile == "mobile":
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'false'")
            assert page.evaluate("""() => {
                const r = document.getElementById('horarios-locais').getBoundingClientRect();
                const h = document.querySelector('.akf-site-header').getBoundingClientRect();
                return r.top >= h.bottom - 2 && r.top < innerHeight;
            }""")
            result["keyboardNavigation"] = True
            button = page.get_by_role("button", name="Transferir Horários")
            button.scroll_into_view_if_needed()
            assert button.evaluate("""e => {
                const b = e.getBoundingClientRect();
                const range = document.createRange();
                range.selectNodeContents(e);
                const t = range.getBoundingClientRect();
                return b.height >= 44 && b.width >= 44 &&
                    b.left >= 0 && b.right <= innerWidth &&
                    t.left >= b.left && t.right <= b.right &&
                    t.top >= b.top && t.bottom <= b.bottom;
            }"""), "Schedule CTA is clipped or too small"
            result["scheduleTargetVisible"] = True
            with page.expect_download(timeout=15000) as download_info:
                button.click()
            download = download_info.value
            assert download.suggested_filename == "horarios.pdf", download.suggested_filename
            assert hashlib.sha256(Path(download.path()).read_bytes()).digest() == hashlib.sha256((root / "akaratefelgueiras/horarios.pdf").read_bytes()).digest()
            result["scheduleDownloadVerified"] = True
            assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert not page.locator("footer img").evaluate("e => !e.width || !e.height")
            assert not errors, errors
        # Compare normalized user-visible copy, but do not store it in evidence.
        text_content = result.pop("text")
        return result, text_content, screenshot
    finally:
        context.close()
        server.shutdown()
        server.server_close()


def verify_hero_preload(browser, root):
    """Verify early responsive discovery and reuse without relying on Lighthouse's score.

    A fresh context with the Blazor loader blocked must still fetch exactly
    one hero variant; a normal cold navigation must select and reuse it.
    """
    server = serve(root)
    origin = f"http://127.0.0.1:{server.server_port}"
    evidence = {}
    def is_hero(url):
        return urlsplit(url).path.startswith("/akaratefelgueiras/optimized/dojo-")
    try:
        for profile, (width, height, dpr) in {
            "small-mobile": (375, 812, 1), "mobile-hidpi": (412, 823, 2),
            "tablet": (800, 1024, 1), "desktop": (1350, 940, 1),
            "wide-hidpi": (1600, 1000, 2),
        }.items():
            requested = {}
            for blocked in (True, False):
                context = browser.new_context(viewport={"width": width, "height": height},
                                              device_scale_factor=dpr, reduced_motion="reduce",
                                              locale="pt-PT")
                try:
                    context.route("**/*", lambda route: route.abort() if (
                        not route.request.url.startswith(origin + "/") and
                        urlsplit(route.request.url).scheme not in ("data", "blob") or
                        blocked and urlsplit(route.request.url).path == "/_framework/blazor.webassembly.js"
                    ) else route.continue_())
                    page = context.new_page()
                    requests = []
                    page.on("request", lambda request: requests.append(request.url) if is_hero(request.url) else None)
                    page.goto(origin + "/", wait_until="domcontentloaded")
                    preload = page.locator('link[rel="preload"][as="image"][imagesrcset]')
                    assert preload.count() == 1, "Missing or ambiguous responsive hero preload"
                    assert preload.get_attribute("fetchpriority") == "high"
                    page.wait_for_function("""() => performance.getEntriesByType('resource').some(
                        e => e.name.includes('/akaratefelgueiras/optimized/dojo-') && e.responseEnd > 0)""", timeout=15000)
                    if blocked:
                        assert page.locator("#home").count() == 0, "Blazor unexpectedly started"
                        assert len(requests) == 1, (profile, requests)
                        requested["before_blazor"] = requests[0]
                    else:
                        page.locator("#contacto").wait_for(state="attached", timeout=60000)
                        hero = page.locator('#home img[fetchpriority="high"]')
                        assert page.locator("#home .hero-image").count() == 1
                        assert page.locator("#home .hero-slider-controls").count() == 0
                        assert preload.get_attribute("imagesrcset") == hero.get_attribute("srcset")
                        assert preload.get_attribute("imagesizes") == hero.get_attribute("sizes")
                        assert hero.get_attribute("loading") == "eager"
                        current = hero.evaluate("async e => { await e.decode(); return e.currentSrc; }")
                        assert is_hero(current), (profile, current)
                        assert current == requested["before_blazor"], (profile, current, requested)
                        assert requests == [current], (profile, requests, current)
                        requested["rendered_hero"] = current
                finally:
                    context.close()
            evidence[profile] = {"viewport": [width, height], "dpr": dpr,
                                 "early_and_reused": True,
                                 "image": urlsplit(requested["rendered_hero"]).path}
            print("HERO_PRELOAD", profile, json.dumps(evidence[profile]), flush=True)
    finally:
        server.shutdown()
        server.server_close()
    return evidence


HISTORY_MILESTONES = [
    ["1979", "As origens", "1979-01-09"],
    ["1986", "Uma nova etapa", "1986"],
    ["1995", "O nascimento da AKF", "1995-06-15"],
    ["Hoje", "A continuidade de um legado", None],
]
HISTORY_FACTS = (
    "9 de janeiro de 1979",
    "sucessivas mudanças de treinador e alguma intermitência na prática e nos treinos",
    "Em 1986, inicia-se uma nova etapa com o surgimento do Shotokan Karate-do Felgueiras (SKF).",
    "A posterior dissolução do SKF deu origem a vários clubes de karaté",
    "15 de junho de 1995",
    "Rui Filipe Brochado, José Duarte Pereira e José Luiz Mariño",
    "linha JKA",
)


def history_snapshot(page, candidate):
    """Check editorial content, semantic structure, readable type and responsive layout."""
    result = page.evaluate("""async candidate => {
      const root = document.getElementById('a-historia');
      const rect = e => {
        const r = e.getBoundingClientRect();
        return {x:r.x, y:r.y, width:r.width, height:r.height};
      };
      const ids = [root.id, ...[...root.querySelectorAll('[id]')].map(e => e.id)];
      const result = {
        section: rect(root),
        nodes: root.querySelectorAll('*').length + 1,
        inlineStyles: root.querySelectorAll('[style]').length + (root.hasAttribute('style') ? 1 : 0),
        duplicateIds: ids.length - new Set(ids).size
      };
      if (!candidate) return result;
      const watermark = root.querySelector('.history-watermark');
      const kanji = watermark.querySelector('.history-watermark-kanji');
      const inner = root.querySelector('.history-inner');
      const kanjiStyle = getComputedStyle(kanji);
      const watermarkStyle = getComputedStyle(watermark);
      const loaded = await document.fonts.load('400 64px "AKF History Kanji"', '松涛館');
      await document.fonts.ready;
      const title = root.querySelector('h2');
      const timeline = root.querySelector('ol');
      const milestones = [...timeline.querySelectorAll(':scope > li')];
      const narrative = [...root.querySelectorAll('.history-narrative > p')];
      const texts = [...narrative, ...milestones.flatMap(e => [...e.querySelectorAll('p,h3,.timeline-date')]), title];
      const bounds = root.getBoundingClientRect();
      const clipped = texts.some(e => {
        const range = document.createRange();
        range.selectNodeContents(e);
        const box = e.getBoundingClientRect();
        return [...range.getClientRects()].some(r =>
            r.left < Math.max(bounds.left, box.left) - 1 ||
            r.right > Math.min(bounds.right, box.right) + 1 ||
            r.top < box.top - 2 || r.bottom > box.bottom + 2);
      });
      return {...result,
        title: title.innerText.trim(),
        h2Count: root.querySelectorAll('h2').length,
        headingId: title.id,
        labelledBy: root.getAttribute('aria-labelledby'),
        focusTarget: root.tabIndex === -1,
        timelineLabel: timeline.getAttribute('aria-label'),
        narrative: narrative.map(e => e.innerText.trim()),
        milestones: milestones.map(e => [
            e.querySelector('.timeline-date').innerText.trim(),
            e.querySelector('h3').innerText.trim(),
            e.querySelector('time')?.getAttribute('datetime') ?? null]),
        milestoneRects: milestones.map(rect),
        minTextSize: Math.min(...texts.map(e => parseFloat(getComputedStyle(e).fontSize))),
        clipped,
        background: getComputedStyle(root).backgroundColor,
        watermark: {
          text: kanji.textContent.trim(),
          hidden: watermark.getAttribute('aria-hidden') === 'true',
          pointerEvents: watermarkStyle.pointerEvents,
          position: watermarkStyle.position,
          zIndex: Number(watermarkStyle.zIndex),
          contentZIndex: Number(getComputedStyle(inner).zIndex),
          family: kanjiStyle.fontFamily,
          fontLoaded: loaded.length === 1 && loaded[0].status === 'loaded' &&
              document.fonts.check('400 64px "AKF History Kanji"', '松涛館'),
          writingMode: kanjiStyle.writingMode,
          orientation: kanjiStyle.textOrientation,
          color: kanjiStyle.color,
          layer: rect(watermark),
          glyphBox: rect(kanji),
          fontRequests: performance.getEntriesByType('resource').filter(
              e => e.name.endsWith('/fonts/akf-history-kanji.woff2')
          ).length
        },
        textColors: [...new Set(texts.map(e => getComputedStyle(e).color))],
        historyOverflow: root.scrollWidth > root.clientWidth,
        sectionWithinViewport: bounds.left >= -1 && bounds.right <= innerWidth + 1
      };
    }""", candidate)
    if candidate:
        assert result["title"] == "A nossa história", result
        assert result["h2Count"] == 1 and result["headingId"] == result["labelledBy"] == "a-historia-title", result
        assert result["focusTarget"] and result["timelineLabel"] == "Marcos históricos", result
        assert result["milestones"] == HISTORY_MILESTONES, result
        assert len(result["narrative"]) == 4, result
        assert all(fact in " ".join(result["narrative"]) for fact in HISTORY_FACTS), result
        assert result["inlineStyles"] == result["duplicateIds"] == 0, result
        assert result["minTextSize"] >= 16, result
        assert not result["clipped"] and not result["historyOverflow"] and result["sectionWithinViewport"], result
        # The actual computed text and background colors, not just tokens.
        def hex_color(value):
            parts = re.findall(r"\d+", value)
            assert len(parts) == 3, value
            return "".join(f"{int(p):02x}" for p in parts)
        watermark = result["watermark"]
        result["minContrast"] = round(min(contrast(hex_color(bg), hex_color(c))
                                          for c in result["textColors"]
                                          for bg in (result["background"], watermark["color"])), 2)
        assert result["minContrast"] >= 4.5, result
        assert watermark["text"] == "松涛館" and watermark["hidden"], watermark
        assert watermark["pointerEvents"] == "none" and watermark["position"] == "absolute", watermark
        assert watermark["contentZIndex"] > watermark["zIndex"], watermark
        assert "AKF History Kanji" in watermark["family"] and watermark["fontLoaded"], watermark
        assert watermark["fontRequests"] == 1, watermark
        # The decorative layer neither affects layout nor spills out of the section.
        assert all(abs(result["section"][key] - watermark["layer"][key]) <= 1
                   for key in ("x", "y", "width", "height")), watermark
        layer, glyph = watermark["layer"], watermark["glyphBox"]
        assert glyph["width"] <= layer["width"] + 1 and glyph["height"] <= layer["height"] + 1, watermark
        assert abs(glyph["x"] + glyph["width"]/2 - (layer["x"] + layer["width"]/2)) <= 1, watermark
        assert abs(glyph["y"] + glyph["height"]/2 - (layer["y"] + layer["height"]/2)) <= 1, watermark
        rects = result["milestoneRects"]
        width = page.viewport_size["width"]
        if width >= 960:
            assert watermark["writingMode"] == "horizontal-tb" and glyph["width"] > glyph["height"], watermark
        else:
            assert watermark["writingMode"] == "vertical-rl" and watermark["orientation"] == "upright" and glyph["height"] > glyph["width"], watermark
        if width >= 960:
            assert all(abs(r["y"] - rects[0]["y"]) <= 1 for r in rects), result
            assert all(a["x"] < b["x"] for a, b in zip(rects, rects[1:])), result
        else:
            assert all(abs(r["x"] - rects[0]["x"]) <= 1 for r in rects), result
            assert all(a["y"] + a["height"] <= b["y"] + 1 for a, b in zip(rects, rects[1:])), result
        result["direction"] = "horizontal" if width >= 960 else "vertical"
    return result


def crop_section(image, section, path):
    image.crop((round(section['x']), round(section['y']),
                round(section['x'] + section['width']),
                round(section['y'] + section['height']))).save(path)


def verify_watermark_pixels(path, result):
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        color = tuple(int(c) for c in re.findall(r"\d+", result["watermark"]["color"]))
        count = next((count for count, value in rgb.getcolors(1 << 24) if value == color), 0)
        fraction = count / (rgb.width * rgb.height)
        # Exact navy pixels must occupy a visible part of the screenshot.
        assert fraction >= .005, (path, fraction)
        result["watermark"]["painted_pixels_percent"] = round(fraction * 100, 4)


def verify_home_section_parity(browser, roots, output):
    """Compare migrated sections at all five legacy layout ranges, plus wide desktop."""
    servers = {label: serve(root) for label, root in roots.items()}
    sections = {
        "hero": ("section", "title", "subtitle", "logo", "image"),
        "mission": ("section", "title", "photo", "arrow", "missionCopy", "valuesCopy", "panel"),
    }
    evidence = {name: {} for name in sections}
    evidence["history"] = {}
    try:
        for width, height in ((360, 780), (412, 823), (640, 900), (900, 1000),
                              (1350, 940), (1600, 1000)):
            entries = {}
            for label, server in servers.items():
                origin = f"http://127.0.0.1:{server.server_port}"
                context = browser.new_context(viewport={"width": width, "height": height},
                                              device_scale_factor=1, reduced_motion="reduce", locale="pt-PT")
                try:
                    context.route("**/*", lambda route: route.continue_()
                                  if route.request.url.startswith(origin + "/")
                                  or urlsplit(route.request.url).scheme in ("data", "blob") else route.abort())
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(origin + "/", wait_until="domcontentloaded")
                    page.locator("#missao-valores").wait_for(state="visible", timeout=60000)
                    page.evaluate("""async () => {
                        const images = [...document.querySelectorAll('#home img, #missao-valores img')];
                        for (const e of images) e.loading = 'eager';
                        await Promise.all(images.map(e => e.decode()));
                        await document.fonts.ready;
                        window.scrollTo({top: 0, behavior: 'instant'});
                    }""")
                    page.wait_for_timeout(150)
                    entry = page.evaluate("""() => {
                      const hero = document.getElementById('home');
                      const mission = document.getElementById('missao-valores');
                      const findText = (root, phrase) => [...root.querySelectorAll('p,h1,h2')]
                        .find(e => e.textContent.trim().startsWith(phrase));
                      const rect = e => {
                        const r = e.getBoundingClientRect();
                        return {x:r.x, y:r.y, width:r.width, height:r.height};
                      };
                      const common = root => ({
                        text: root.innerText.trim(),
                        nodes: root.querySelectorAll('*').length + 1,
                        ariaLabelledBy: root.getAttribute('aria-labelledby'),
                        section: rect(root),
                        inlineStyles: root.querySelectorAll('[style]').length + (root.hasAttribute('style') ? 1 : 0),
                        horizontalOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth
                      });
                      const missionIds = [mission.id, ...[...mission.querySelectorAll('[id]')].map(e => e.id)];
                      return {
                        hero: {...common(hero),
                          h1Count: document.querySelectorAll('h1').length, h1Id: hero.querySelector('h1')?.id,
                          title: rect(findText(hero, 'Associação de Karaté de Felgueiras')),
                          subtitle: rect(findText(hero, 'Karaté-do Shotokan')),
                          logo: rect(hero.querySelector('img[src$="5cdc80c184087119d255cf9f629e95e8.webp"]')),
                          image: rect(hero.querySelector('img[fetchpriority="high"]'))},
                        mission: {...common(mission),
                          h2Count: mission.querySelectorAll('h2').length, h2Id: mission.querySelector('h2')?.id,
                          duplicateIds: missionIds.length - new Set(missionIds).size,
                          title: rect(findText(mission, 'Missão e valores')),
                          photo: rect(mission.querySelector('img[alt="Imagem Ginásio GymnoLixa"]')),
                          arrow: rect(mission.querySelector('img[src$="2dc493e0a801ee5194a44420e7a2f164.svg"]')),
                          missionCopy: rect(findText(mission, 'Missão:')),
                          valuesCopy: rect(findText(mission, 'Valores:')),
                          panel: rect(mission.querySelector('.mission-panel, #BEBfkLKd1IX9Tlnj'))}
                      };
                    }""")
                    assert not errors, (width, label, errors)
                    if label == "candidate":
                        hero, mission = entry["hero"], entry["mission"]
                        assert hero["h1Count"] == 1 and hero["h1Id"] == hero["ariaLabelledBy"] == "home-title", hero
                        assert mission["h2Count"] == 1 and mission["h2Id"] == mission["ariaLabelledBy"] == "missao-valores-title", mission
                        assert mission["duplicateIds"] == 0, mission
                        for result in entry.values():
                            assert result["inlineStyles"] == 0, result
                            assert not result["horizontalOverflow"], result
                    history = history_snapshot(page, True)
                    evidence["history"].setdefault(str(width), {})[label] = history
                    with Image.open(io.BytesIO(page.screenshot(full_page=True, animations="disabled"))) as image:
                        for name, result in entry.items():
                            crop_section(image, result["section"], output / f"{name}-{width}-{label}.png")
                        crop_section(image, history["section"], output / f"history-{width}-{label}.png")
                    verify_watermark_pixels(output / f"history-{width}-{label}.png", history)
                    entries[label] = entry
                    # Check the new breakpoint on both sides and the smallest
                    # supported history layout without another Blazor startup.
                    if label == "candidate" and width == 360:
                        for extra_width, extra_height in ((320, 780), (959, 1000), (960, 1000)):
                            page.set_viewport_size({"width": extra_width, "height": extra_height})
                            page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
                            page.wait_for_timeout(100)
                            extra = history_snapshot(page, True)
                            evidence["history"][str(extra_width)] = {"candidate": extra}
                            with Image.open(io.BytesIO(page.screenshot(full_page=True, animations="disabled"))) as image:
                                crop_section(image, extra["section"], output / f"history-{extra_width}-candidate.png")
                            verify_watermark_pixels(output / f"history-{extra_width}-candidate.png", extra)
                            print("HISTORY_LAYOUT", extra_width, json.dumps(extra, ensure_ascii=False), flush=True)
                finally:
                    context.close()
            history_pair = evidence["history"][str(width)]
            for key in ("section", "narrative", "milestones", "milestoneRects", "watermark"):
                assert history_pair["baseline"][key] == history_pair["candidate"][key], (width, key)
            history_diff = compare_images(output / f"history-{width}-baseline.png",
                                          output / f"history-{width}-candidate.png")
            assert history_diff["changed_pixels_percent"] is not None and history_diff["changed_pixels_percent"] <= 1.0, (width, history_diff)
            history_pair["visual"] = history_diff
            print("HISTORY_LAYOUT", width, json.dumps(history_pair, ensure_ascii=False), flush=True)
            for name, geometry_keys in sections.items():
                before, after = entries["baseline"][name], entries["candidate"][name]
                same_copy = re.sub(r"\s+", " ", before.pop("text")).strip() == re.sub(r"\s+", " ", after.pop("text")).strip()
                max_delta = max(abs(before[k][v] - after[k][v]) for k in geometry_keys
                                for v in ("x", "y", "width", "height"))
                diff = compare_images(output / f"{name}-{width}-baseline.png", output / f"{name}-{width}-candidate.png")
                entry = {"viewport": [width, height], "same_copy": same_copy,
                         "max_geometry_delta_px": round(max_delta, 4), "visual": diff,
                         "baseline": before, "candidate": after}
                evidence[name][str(width)] = entry
                print(f"{name.upper()}_PARITY", width, json.dumps(entry, ensure_ascii=False), flush=True)
                assert same_copy, (width, name, "Visible copy changed")
                assert max_delta <= 2, (width, name, "Geometry changed", max_delta)
                assert diff["changed_pixels_percent"] is not None and diff["changed_pixels_percent"] <= 1.0, (width, name, "Visual difference", diff)
    finally:
        for server in servers.values():
            server.shutdown()
            server.server_close()
    return evidence


def compare_images(before, after):
    with Image.open(before) as a, Image.open(after) as b:
        if a.size != b.size:
            return {"before": a.size, "after": b.size, "changed_pixels_percent": None}
        diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
        mask = diff.convert("L").point(lambda x: 255 if x > 8 else 0)
        changed = mask.histogram()[255]
        return {"dimensions": a.size, "changed_pixels_percent": round(100 * changed / (a.width * a.height), 4)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--chrome", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    evidence = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chrome, headless=True,
                                              args=["--disable-dev-shm-usage"])
        try:
            for profile in PROFILES:
                base, old_text, old_img = capture(browser, args.before.resolve(), profile, "baseline", args.output)
                candidate, new_text, new_img = capture(browser, args.after.resolve(), profile, "candidate", args.output)
                evidence[profile] = {
                    "baseline": base, "candidate": candidate,
                    "institutional_copy_matches": old_text == new_text,
                    "normalized_institutional_copy_matches": [
                        re.sub(r"\s+", " ", x).strip().casefold() for x in old_text
                    ] == [
                        re.sub(r"\s+", " ", x).strip().casefold() for x in new_text
                    ],
                    "visible_copy_changed_sections": [section for section, old, new in zip(SECTIONS, old_text, new_text) if old != new],
                    "visual_comparison": compare_images(old_img, new_img),
                }
                # The single-slide Hero must preserve every section's copy and geometry.
                assert evidence[profile]["visible_copy_changed_sections"] == [], evidence[profile]
                old_rects, new_rects = base["sectionRects"], candidate["sectionRects"]
                deltas = {name: max(abs(old_rects[name][axis] - new_rects[name][axis])
                                   for axis in ("x", "y", "width", "height"))
                          for name in SECTIONS}
                assert max(deltas.values()) <= 2, (profile, deltas)
                evidence[profile]["section_geometry_delta_px"] = deltas
                print(profile, json.dumps(evidence[profile], ensure_ascii=False), flush=True)
            evidence["startup_preload"] = verify_hero_preload(browser, args.after.resolve())
            parity = verify_home_section_parity(browser, {"baseline": args.before.resolve(), "candidate": args.after.resolve()}, args.output)
            evidence["hero_parity"] = parity["hero"]
            evidence["mission_parity"] = parity["mission"]
            evidence["history_layout"] = parity["history"]
        finally:
            browser.close()
    (args.output / "design-check.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
