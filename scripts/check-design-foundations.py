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
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from urllib.parse import parse_qs, urlsplit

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


EXPECTED_SESSIONS = [
    ("Monday", "TraditionalKarate", "19:15", "20:45", "escola-secundaria"),
    ("Tuesday", "KarateKids", "19:00", "20:00", "horus"),
    ("Tuesday", "SelfDefense", "20:00", "21:00", "horus"),
    ("Wednesday", "KarateKids", "19:00", "20:00", "gymnolixa"),
    ("Wednesday", "TraditionalKarate", "19:15", "20:45", "escola-secundaria"),
    ("Thursday", "TraditionalKarate", "19:00", "20:00", "escola-vila-cova"),
    ("Friday", "KarateKids", "19:00", "20:00", "horus"),
    ("Saturday", "KarateKids", "10:30", "11:30", "gymnolixa"),
    ("Saturday", "TraditionalKarate", "17:00", "18:30", "escola-vila-cova"),
]
EXPECTED_LOCATIONS = {
    "escola-secundaria": "Escola Secundária de Felgueiras",
    "horus": "Ginásio Hórus",
    "gymnolixa": "Ginásio GymnoLixa",
    "escola-vila-cova": "Antiga Escola Primária de Vila Cova da Lixa",
}
EXPECTED_LOCALITIES = {
    "Felgueiras": {"escola-secundaria", "horus"},
    "Lixa": {"gymnolixa", "escola-vila-cova"},
}
EXPECTED_MAP_POINTS = {
    "escola-secundaria": ("ChIJhYFmKr7rJA0R2PzzAFcv0oY", "0xd24ebbe2a668185%3A0x86d22f5700f3fcd8"),
    "horus": ("ChIJ-V61GpbrJA0RxOX4KGejLZU", "0xd24eb961ab55ef9%3A0x952da36728f8e5c4"),
    "gymnolixa": ("ChIJwfMv69rrJA0RQYdBbgvRQ_U", "0xd24ebdaeb2ff3c1%3A0xf543d10b6e418741"),
    "escola-vila-cova": (None, "0xd24eaeacc7856f7%3A0x21688974e1a4ae43"),
}


def schedule_snapshot(page):
    result = page.evaluate("""() => {
        const root = document.querySelector('#horarios-locais');
        const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        const sessions = [...root.querySelectorAll('.schedule-session')];
        const cards = [...root.querySelectorAll('.training-locality')];
        const text = [...root.querySelectorAll('.schedule-session strong,.schedule-session-time span,.schedule-session-location span,.locality-name')];
        const controls = [...root.querySelectorAll('button,select')];
        const clipped = text.some(e => {
            const range=document.createRange(); range.selectNodeContents(e);
            const b=e.getBoundingClientRect();
            return [...range.getClientRects()].some(r=>r.left<b.left-1 || r.right>b.right+1 || r.top<b.top-2 || r.bottom>b.bottom+2);
        });
        return {
            section:rect(root), title:root.querySelector('h2').innerText.trim(),
            label:root.getAttribute('aria-labelledby'), focusTarget:root.tabIndex===-1,
            subheadings:[...root.querySelectorAll('h3')].map(e=>e.innerText.trim()),
            sessions:sessions.map(e=>[
                e.closest('.schedule-day').dataset.day,e.dataset.discipline,
                ...[...e.querySelectorAll('time')].map(t=>t.dateTime),e.dataset.location]),
            sessionLocations:sessions.map(e=>e.querySelector('.schedule-session-location span').innerText.trim()),
            days:[...root.querySelectorAll('.schedule-day h4')].map(e=>e.innerText.trim()),
            localities:cards.map(e=>[e.dataset.locality,e.querySelector('.locality-name').innerText.trim()]),
            columns:getComputedStyle(root.querySelector('.schedule-week')).gridTemplateColumns.split(' ').length,
            locationColumns:getComputedStyle(root.querySelector('.location-grid')).gridTemplateColumns.split(' ').length,
            allCollapsed:cards.every(e=>{
                const b=e.querySelector('button');const p=document.getElementById(b.getAttribute('aria-controls'));
                return b.getAttribute('aria-expanded')==='false' && p?.hidden;
            }),
            venuesMounted:root.querySelectorAll('.training-location').length,
            iframes:root.querySelectorAll('iframe').length,
            originalArt:!!root.querySelector('img[src*="d4b1ae05e7965609cea6a1edfbe62e69"]'),
            icons:root.querySelectorAll('.training-icon').length,
            iconShapes:new Set([...root.querySelectorAll('.training-icon')].map(e=>[...e.querySelectorAll('path')].map(p=>p.getAttribute('d')).join('|'))).size,
            iconColor:getComputedStyle(root.querySelector('.training-icon')).color,
            iconDecorative:[...root.querySelectorAll('.training-icon')].every(e=>e.getAttribute('aria-hidden')==='true' && e.getAttribute('focusable')==='false' && e.querySelector('path[d]')),
            background:getComputedStyle(root).backgroundColor,
            minTextSize:Math.min(...text.map(e=>parseFloat(getComputedStyle(e).fontSize))),
            minControlHeight:Math.min(...controls.map(e=>e.getBoundingClientRect().height)),
            clipped, overflow:root.scrollWidth>root.clientWidth || document.documentElement.scrollWidth>document.documentElement.clientWidth
        };
    }""")
    width = page.viewport_size["width"]
    assert result["title"] == "Horários e locais de treino" and result["label"] == "horarios-locais-title" and result["focusTarget"], result
    assert result["subheadings"] == ["Horários", "Locais de treino"], result
    assert result["sessions"] == [list(s) for s in EXPECTED_SESSIONS], result
    assert result["sessionLocations"] == [EXPECTED_LOCATIONS[s[-1]] for s in EXPECTED_SESSIONS], result
    assert result["localities"] == [[city, city] for city in EXPECTED_LOCALITIES], result
    assert result["days"] == ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"], result
    assert result["columns"] == (6 if width >= 1200 else 3 if width >= 800 else 2 if width >= 560 else 1), result
    assert result["locationColumns"] == 1, result
    assert result["allCollapsed"] and result["iframes"] == 0 and result["venuesMounted"] == 0 and not result["originalArt"], result
    assert result["icons"] == 29 and result["iconShapes"] == 4 and result["iconDecorative"], result
    assert result["iconColor"] == result["background"] == "rgb(227, 4, 23)", result
    assert result["minTextSize"] >= 16 and result["minControlHeight"] >= 44 and not result["clipped"] and not result["overflow"], result
    return result


def is_pdf_resource(path):
    name = path.rsplit("/", 1)[-1]
    return (name.startswith(("Peach", "Pdf.Peach.", "MimeKit.Core.", "System.Security.Cryptography.Pkcs."))
            and name.endswith(".wasm")) or name in {
        "LiberationSans-Regular.woff", "LiberationSans-Bold.woff", "schedule-download.js"
    }


def verify_pdf_timetable_grid(target, expected, days, discipline_names):
    # Inspect the actual PDF word coordinates, not only the extracted text:
    # each lesson must be in the correct venue row and day column.
    xml = ET.fromstring(subprocess.check_output(["pdftotext", "-bbox", str(target), "-"]))
    pages = xml.findall(".//{*}page")
    assert len(pages) == 1
    page = pages[0]
    assert float(page.attrib["width"]) > float(page.attrib["height"]), page.attrib
    words = [(w.text or "", float(w.attrib["xMin"]), float(w.attrib["yMin"]),
              float(w.attrib["xMax"]), float(w.attrib["yMax"])) for w in page.findall(".//{*}word")]
    assert all(w[3] <= float(page.attrib["width"]) - 35 for w in words), words
    headers = []
    for label in days.values():
        hits = [w for w in words if w[0] == label]
        assert len(hits) == 1, (label, hits, words)
        headers.append(hits[0])
    centers = [(w[1] + w[3]) / 2 for w in headers]
    assert centers == sorted(centers) and len(set(centers)) == len(centers), headers
    assert max(w[2] for w in headers) - min(w[2] for w in headers) <= 2, headers
    header_bottom = max(w[4] for w in headers)
    edges = [centers[0] - (centers[1] - centers[0]) / 2]
    edges.extend((a + b) / 2 for a, b in zip(centers, centers[1:]))
    edges.append(float(page.attrib["width"]))
    body = [w for w in words if w[2] > header_bottom]
    def order(items):
        return sorted(items, key=lambda w: (round(w[2], 1), w[1]))
    def normalized(items):
        text = " ".join(w[0] for w in order(items))
        return re.sub(r"\s*[–−-]\s*", "–", text).strip()

    expected_venues = [venue for venue in EXPECTED_LOCATIONS if any(s[-1] == venue for s in expected)]
    labels = order([w for w in body if (w[1] + w[3]) / 2 < edges[0]])
    assert normalized(labels) == " ".join(EXPECTED_LOCATIONS[v] for v in expected_venues), labels
    row_starts = []
    offset = 0
    for venue in expected_venues:
        row_starts.append(labels[offset][2] - 4)
        offset += len(EXPECTED_LOCATIONS[venue].split())
    row_ends = row_starts[1:] + [float(page.attrib["height"])]
    for venue, top, bottom in zip(expected_venues, row_starts, row_ends):
        for i, day in enumerate(days):
            cell = [w for w in body if top <= w[2] < bottom
                    and edges[i] <= (w[1] + w[3]) / 2 < edges[i + 1]]
            sessions = sorted((s for s in expected if s[0] == day and s[-1] == venue),
                              key=lambda s: s[2])
            wanted = " ".join(f"{s[2]}–{s[3]} {discipline_names[s[1]]}" for s in sessions) or "—"
            assert normalized(cell) == wanted, (venue, day, wanted, normalized(cell), cell)
    return {"days": list(days.values()), "venues": [EXPECTED_LOCATIONS[v] for v in expected_venues],
            "landscape": True, "cellsVerified": len(days) * len(expected_venues)}


def verify_schedule_interactions(page, map_requests, pdf_requests, profile, output):
    root = page.locator("#horarios-locais")
    # Scrolling to the cards, without opening any, must not request Maps.
    root.locator(".location-grid").scroll_into_view_if_needed()
    assert root.locator("iframe").count() == 0 and not map_requests
    assert not pdf_requests, pdf_requests
    assert root.locator(".schedule-session").count() == len(EXPECTED_SESSIONS)
    modality = root.get_by_label("Modalidade", exact=True)
    locality = root.get_by_label("Localidade", exact=True)
    assert locality.locator("option").evaluate_all(
        "options => options.map(o => [o.value, o.textContent.trim()])"
    ) == [["", "Todas as localidades"], ["Felgueiras", "Felgueiras"], ["Lixa", "Lixa"]]
    # Check every combination, including the empty Lixa / Defesa Pessoal case.
    for city, venues in [("", set(EXPECTED_LOCATIONS)), *EXPECTED_LOCALITIES.items()]:
        locality.select_option(city)
        for discipline in ("", "TraditionalKarate", "KarateKids", "SelfDefense"):
            modality.select_option(discipline)
            expected = [list(s) for s in EXPECTED_SESSIONS
                        if s[-1] in venues and (not discipline or s[1] == discipline)]
            page.wait_for_function("""expected => {
                const sessions = [...document.querySelectorAll('#horarios-locais .schedule-session')];
                const rows = sessions.map(e => [
                    e.closest('.schedule-day').dataset.day, e.dataset.discipline,
                    ...[...e.querySelectorAll('time')].map(t => t.dateTime), e.dataset.location
                ]);
                return JSON.stringify(rows) === JSON.stringify(expected);
            }""", arg=expected)
            assert root.locator(".training-locality").count() == 2
            assert root.locator(".training-location").count() == 0 and not map_requests
            if not expected:
                root.get_by_text("Não existem treinos para os filtros selecionados.").wait_for(state="visible")
                assert root.get_by_role("button", name="Descarregar horários (PDF)").is_disabled()
            else:
                assert not root.get_by_role("button", name="Descarregar horários (PDF)").is_disabled()
    modality.select_option("")
    locality.select_option("")
    page.wait_for_function("document.querySelectorAll('#horarios-locais .schedule-session').length === 9")

    urls = []
    opened = []
    for city, venues in EXPECTED_LOCALITIES.items():
        group = root.locator(f'.training-locality[data-locality="{city}"]')
        toggle = group.get_by_role("button", name=city, exact=True)
        assert toggle.get_attribute("aria-expanded") == "false"
        assert group.locator("iframe").count() == 0
        request_start = len(map_requests)
        toggle.focus()
        page.keyboard.press("Enter")
        group.locator("iframe").nth(len(venues) - 1).wait_for(state="attached")
        assert toggle.get_attribute("aria-expanded") == "true"
        assert group.locator(".training-location").count() == len(venues)
        assert set(group.locator(".training-location").evaluate_all(
            "cards => cards.map(e => e.dataset.location)"
        )) == venues
        assert root.locator("iframe").count() == len(urls) + len(venues)
        panel = group.locator(".locality-panel")
        assert panel.evaluate("e => getComputedStyle(e).gridTemplateColumns.split(' ').length") == (
            2 if page.viewport_size["width"] >= 760 else 1
        )
        group_urls = []
        for location_id in EXPECTED_LOCATIONS:
            if location_id not in venues:
                continue
            place_id, feature_id = EXPECTED_MAP_POINTS[location_id]
            card = group.locator(f'.training-location[data-location="{location_id}"]')
            assert card.get_by_role("heading", name=EXPECTED_LOCATIONS[location_id], exact=True).is_visible()
            assert card.locator(".location-address").inner_text().strip()
            if location_id == "escola-vila-cova":
                assert card.locator(".location-address").inner_text().strip() == "Rua da Boavista 160, Vila Cova da Lixa"
            assert card.locator(".location-reference-note").count() == 0
            iframe = card.locator("iframe")
            iframe.scroll_into_view_if_needed()
            card.frame_locator("iframe").get_by_text("Isolated CI map fixture").wait_for(state="visible")
            assert iframe.get_attribute("loading") == "lazy" and iframe.get_attribute("title")
            src = iframe.get_attribute("src")
            assert feature_id in src
            group_urls.append(src)
            link = card.get_by_role("link", name="Obter direções")
            destination = urlsplit(link.get_attribute("href"))
            params = parse_qs(destination.query)
            assert destination.scheme == "https" and destination.netloc == "www.google.com"
            assert destination.path == "/maps/dir/" and params["api"] == ["1"]
            assert link.get_attribute("target") == "_blank"
            if place_id is not None:
                assert params["destination_place_id"] == [place_id]
            else:
                assert params["destination"] == ["Rua da Boavista 160, Vila Cova da Lixa"]
                assert "destination_place_id" not in params
            assert iframe.evaluate("e => e.getBoundingClientRect().width <= e.parentElement.clientWidth + 1"), location_id
            assert card.evaluate("""e => {
                const b=e.getBoundingClientRect();
                return b.left >= 0 && b.right <= innerWidth + 1 && e.scrollWidth <= e.clientWidth + 1;
            }"""), location_id
        new_requests = map_requests[request_start:]
        assert len(new_requests) == len(venues) and set(new_requests) == set(group_urls), new_requests
        urls.extend(group_urls)
        group.screenshot(path=str(output / f"locations-{city.lower()}-{profile}.png"), animations="disabled")
        opened.append((group, toggle, len(venues)))
    # Expanding the second locality must not collapse or reload the first one.
    assert root.locator("iframe").count() == len(EXPECTED_MAP_POINTS)
    remaining = len(EXPECTED_MAP_POINTS)
    for group, toggle, count in opened:
        toggle.focus()
        page.keyboard.press("Enter")
        group.locator("iframe").first.wait_for(state="detached")
        assert toggle.get_attribute("aria-expanded") == "false"
        assert group.locator(".training-location").count() == 0
        remaining -= count
        assert root.locator("iframe").count() == remaining
    assert len(map_requests) == len(urls) == len(EXPECTED_MAP_POINTS)

    # The real browser must download a PDF generated by C# (not Chrome printing).
    assert not pdf_requests, pdf_requests
    discipline_names = {"TraditionalKarate": "Karaté Tradicional", "KarateKids": "Karaté Kids",
                        "SelfDefense": "Defesa Pessoal"}
    days = dict(zip(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"),
                    ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado")))
    downloads = []
    for city, discipline in [("", ""), ("Lixa", ""), ("Felgueiras", "KarateKids"), ("Lixa", "TraditionalKarate")]:
        locality.select_option(city)
        modality.select_option(discipline)
        expected = [s for s in EXPECTED_SESSIONS
                    if (not city or s[-1] in EXPECTED_LOCALITIES[city])
                    and (not discipline or s[1] == discipline)]
        page.wait_for_function(
            "count => document.querySelectorAll('#horarios-locais .schedule-session').length === count",
            arg=len(expected))
        button = root.get_by_role("button", name="Descarregar horários (PDF)", exact=True)
        button.scroll_into_view_if_needed()
        assert button.evaluate("e => {const b=e.getBoundingClientRect();return b.height>=44 && b.width>=44 && b.left>=0 && b.right<=innerWidth;}"), "PDF CTA is clipped or too small"
        console_errors = []
        page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
        try:
            with page.expect_download(timeout=90000) as ready:
                button.click()
            download = ready.value
        except Exception:
            print("PDF_DIAGNOSTIC", root.locator(".schedule-export-status").all_text_contents(), console_errors, pdf_requests, flush=True)
            raise
        name = "AKF-Horarios" + (f"-{city}" if city else "") + (f"-{discipline}" if discipline else "") + ".pdf"
        assert download.suggested_filename == name, download.suggested_filename
        target = output / f"{profile}-{name}"
        download.save_as(str(target))
        assert target.read_bytes().startswith(b"%PDF")
        # Always retain a rendered preview, even if a geometry assertion fails.
        subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", "120",
                        "-png", "-singlefile", str(target), str(target.with_suffix(""))], check=True)
        assert "PDF gerado com sucesso." in root.locator(".schedule-export-status").inner_text()
        info = subprocess.check_output(["pdfinfo", str(target)], text=True)
        assert re.search(r"^Pages:\s+1\s*$", info, re.MULTILINE), info
        assert "(A4)" in info, info
        size = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts", info, re.MULTILINE)
        assert size and float(size[1]) > float(size[2]), info
        raw = subprocess.check_output(["pdftotext", "-raw", str(target), "-"], text=True)
        normalized = re.sub(r"\s+", " ", raw).strip()
        normalized = re.sub(r"\s*[–−-]\s*", "–", normalized)
        assert "Associação de Karaté de Felgueiras" in normalized, normalized
        assert f"Localidade: {city or 'Todas as localidades'}" in normalized, normalized
        assert f"Modalidade: {discipline_names.get(discipline, 'Todas as modalidades')}" in normalized, normalized
        assert f"Total: {len(expected)} treinos" in normalized, normalized
        rows = normalized.split("Local de treino", 1)[1]
        assert Counter(re.findall(r"\b\d{2}:\d{2}–\d{2}:\d{2}\b", rows)) == Counter(
            f"{s[2]}–{s[3]}" for s in expected), normalized
        for venue in set(EXPECTED_LOCATIONS) - {s[-1] for s in expected}:
            assert EXPECTED_LOCATIONS[venue] not in rows, normalized
        grid = verify_pdf_timetable_grid(target, expected, days, discipline_names)
        downloads.append({"file": target.name, "sessions": len(expected), "bytes": target.stat().st_size,
                          "grid": grid})
    assert any("PeachPDF." in request for request in pdf_requests), pdf_requests
    assert any("LiberationSans-Regular.woff" in request for request in pdf_requests), pdf_requests
    assert any("schedule-download.js" in request for request in pdf_requests), pdf_requests
    return {"filtersVerified": True, "mapRequestsBeforeInteraction": 0,
            "mapRequestsAfterLocalityExpansion": len(urls), "independentLocalityPanels": True,
            "mapFramesRemovedOnCollapse": True, "mapNetworkFixture": True,
            "pdfVerified": True, "pdfRequestsBeforeExport": 0, "pdfDownloads": downloads,
            "pdfResourceRequests": pdf_requests}


def verify_anchor_alignment(page, section):
    """Check the final native scroll position, not merely target visibility."""
    page.wait_for_function("""id => {
        const target = document.getElementById(id);
        const header = document.querySelector('.akf-site-header');
        return location.hash === '#' + id && document.activeElement === target &&
               Math.abs(target.getBoundingClientRect().top - header.getBoundingClientRect().bottom) <= 1.5;
    }""", arg=section, timeout=10000)
    result = page.evaluate("""id => {
        const section = document.getElementById(id).getBoundingClientRect();
        const header = document.querySelector('.akf-site-header').getBoundingClientRect();
        return {targetTop: section.top, headerBottom: header.bottom,
                gap: section.top - header.bottom, viewportHeight: innerHeight};
    }""", section)
    assert abs(result["gap"]) <= 1.5, (section, result)
    return result


def click_section_link(page, nav, section):
    """Exercise actual menu clicks as well as the existing keyboard checks."""
    menu = nav.locator(".akf-menu-toggle")
    if section != "home" and menu.is_visible() and menu.get_attribute("aria-expanded") == "false":
        menu.click()
        page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'true'")
    nav.locator(f'a[href="/#{section}"]').click()
    alignment = verify_anchor_alignment(page, section)
    if menu.is_visible():
        page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'false'")
    return alignment


def capture(browser, root, profile, label, output):
    server = serve(root)
    width, height = PROFILES[profile]
    origin = f"http://127.0.0.1:{server.server_port}"
    context = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=1, reduced_motion="reduce",
                                  locale="pt-PT")
    errors = []
    map_requests = []
    pdf_requests = []
    try:
        # Keep test traffic local: the site must render without third-party
        # telemetry, and no visit is counted in production analytics.
        def handle_route(route):
            url = urlsplit(route.request.url)
            if is_pdf_resource(url.path):
                pdf_requests.append(url.path)
            if url.scheme == "https" and url.netloc == "www.google.com" and url.path == "/maps/embed":
                map_requests.append(route.request.url)
                route.fulfill(status=200, content_type="text/html",
                              body="<html><body>Isolated CI map fixture</body></html>")
            elif route.request.url.startswith(origin + "/") or url.scheme in ("data", "blob"):
                route.continue_()
            else:
                route.abort()
        context.route("**/*", handle_route)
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
          schedule: !![...document.querySelectorAll('button')].find(e => e.textContent.includes('Transferir Horários') || e.textContent.includes('Descarregar horários (PDF)')),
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
            result["anchorAlignment"] = {}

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
            mission_link = nav.locator('a[href="/#missao-valores"]')
            mission_link.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("location.hash === '#missao-valores' && document.activeElement.id === 'missao-valores'", timeout=10000)
            result["anchorAlignment"]["missao-valores"] = verify_anchor_alignment(page, "missao-valores")
            result["missionKeyboardNavigation"] = True
            if profile == "mobile":
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'false'")
                menu.focus()
                page.keyboard.press("Enter")
                page.wait_for_function("document.querySelector('.akf-menu-toggle').getAttribute('aria-expanded') === 'true'")
            history_link = nav.locator('a[href="/#a-historia"]')
            history_link.focus()
            page.keyboard.press("Enter")
            page.wait_for_function("location.hash === '#a-historia' && document.activeElement.id === 'a-historia'", timeout=10000)
            result["anchorAlignment"]["a-historia"] = verify_anchor_alignment(page, "a-historia")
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
            result["anchorAlignment"]["horarios-locais"] = verify_anchor_alignment(page, "horarios-locais")
            result["keyboardNavigation"] = True
            result["scheduleInteractions"] = verify_schedule_interactions(page, map_requests, pdf_requests, profile, output)
            result["scheduleTargetVisible"] = True
            # Verify the remaining actual menu links on both viewport profiles.
            # Returning home from a lower section also covers upward navigation.
            for section in ("saiba-mais", "parceiros", "home", "contacto"):
                result["anchorAlignment"][section] = click_section_link(page, nav, section)
            assert set(result["anchorAlignment"]) == set(SECTIONS)
            try:
                result["contactInteractions"] = verify_contact_interactions(page, profile, output)
            except Exception:
                # The form below uses synthetic test data; keep enough state
                # in the CI log and artifact to diagnose a validation or click failure.
                diagnostics = page.evaluate("""() => {
                    const root = document.querySelector('#contacto');
                    return {
                        contactVisible:!!root,
                        blazorError:document.querySelector('.blazor-error-boundary')?.innerText,
                        activeElement:document.activeElement?.outerHTML,
                        validation:[...document.querySelectorAll('#contacto .validation-message')].map(e=>e.innerText),
                        fields:[...document.querySelectorAll('#contacto input,#contacto select,#contacto textarea')]
                            .map(e=>({id:e.id,value:e.value,valid:e.validity.valid,ariaInvalid:e.getAttribute('aria-invalid')})),
                        contactText:root?.innerText
                    };
                }""")
                print("CONTACT_FAILURE", profile, json.dumps(diagnostics, ensure_ascii=False), flush=True)
                print("CONTACT_PAGE_ERRORS", json.dumps(errors, ensure_ascii=False), flush=True)
                page.screenshot(path=str(output / f"contact-failure-{profile}.png"), full_page=True, animations="disabled")
                raise
            assert len(map_requests) == 4, map_requests
            # PDFs are generated from live, filtered data; legacy assets stay intact.
            assert result["scheduleInteractions"]["pdfVerified"]
            # The rest of the original navigation and footer checks still apply.
            
            assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
            assert page.locator("footer img").count() == 0
            footer_link = page.locator("footer").get_by_role("link", name="port992.net", exact=True)
            page.keyboard.press("Tab")
            footer_link.focus()
            page.wait_for_function("document.activeElement?.classList.contains('akf-footer-brand')")
            assert footer_link.evaluate("e => getComputedStyle(e).outlineStyle !== 'none'")
            result["footerBrandKeyboardFocus"] = True
            if profile == "desktop":
                # On a tall monitor the final section would otherwise hit the
                # document's maximum scroll offset before it reaches the header.
                page.set_viewport_size({"width": width, "height": 1600})
                click_section_link(page, nav, "parceiros")
                result["tallViewportContactAlignment"] = click_section_link(page, nav, "contacto")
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
            "mobile-edge": (767, 900, 1), "tablet-edge": (768, 900, 1), "tablet": (800, 1024, 1), "desktop": (1350, 940, 1),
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


def history_snapshot(page, shared_font):
    """Check editorial content, semantic structure, readable type and responsive layout."""
    result = page.evaluate("""async shared => {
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
      const watermark = root.querySelector('.history-watermark');
      const kanji = watermark.querySelector('.history-watermark-kanji');
      const inner = root.querySelector('.history-inner');
      const kanjiStyle = getComputedStyle(kanji);
      const watermarkStyle = getComputedStyle(watermark);
      const family = shared ? "AKF Section Kanji" : "AKF History Kanji";
      const fontPath = shared ? '/fonts/akf-section-kanji.woff2' : '/fonts/akf-history-kanji.woff2';
      const descriptor = '400 64px "' + family + '"';
      const loaded = await document.fonts.load(descriptor, '松涛館');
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
              document.fonts.check(descriptor, '松涛館'),
          writingMode: kanjiStyle.writingMode,
          orientation: kanjiStyle.textOrientation,
          color: kanjiStyle.color,
          layer: rect(watermark),
          glyphBox: rect(kanji),
          fontRequests: performance.getEntriesByType('resource').filter(
              e => e.name.endsWith(fontPath)
          ).length
        },
        textColors: [...new Set(texts.map(e => getComputedStyle(e).color))],
        historyOverflow: root.scrollWidth > root.clientWidth,
        sectionWithinViewport: bounds.left >= -1 && bounds.right <= innerWidth + 1
      };
    }""", shared_font)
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
    assert ("AKF Section Kanji" if shared_font else "AKF History Kanji") in watermark["family"] and watermark["fontLoaded"], watermark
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


def capture_section_aligned(page, selector, path):
    # A preceding section's height may change its fractional paint origin.
    # Snap the paint position, without changing its normal document flow.
    section = page.locator(selector)
    previous = section.get_attribute("style")
    rect = section.evaluate("""e => {
        const y = e.getBoundingClientRect().top + window.scrollY;
        e.style.position = 'relative';
        e.style.top = (Math.round(y) - y) + 'px';
        const n = e.getBoundingClientRect();
        return {x:n.x+window.scrollX,y:n.y+window.scrollY,width:n.width,height:n.height};
    }""")
    try:
        assert abs(rect["y"] - round(rect["y"])) <= 1/64, rect
        with Image.open(io.BytesIO(page.screenshot(full_page=True, animations="disabled"))) as image:
            crop_section(image, rect, path)
    finally:
        section.evaluate("""(e,previous) => {
            if (previous === null) e.removeAttribute('style');
            else e.setAttribute('style', previous);
        }""", previous)


def capture_history_aligned(page, path):
    capture_section_aligned(page, "#a-historia", path)


def verify_watermark_pixels(path, result):
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        color = tuple(int(c) for c in re.findall(r"\d+", result["watermark"]["color"]))
        count = next((count for count, value in rgb.getcolors(1 << 24) if value == color), 0)
        fraction = count / (rgb.width * rgb.height)
        # Exact watermark-colour pixels must occupy a visible part of the screenshot.
        assert fraction >= .005, (path, fraction)
        result["watermark"]["painted_pixels_percent"] = round(fraction * 100, 4)


def verify_mission_watermark_pixels(path,result):
    # The watermark now sits behind the text, not underneath the photograph.
    # Measure painted pixels in that layer only, so photo colours cannot
    # satisfy the glyph visibility check.
    box,section=result["copy"],result["section"]
    with Image.open(path) as image:
        relative=(round(box["x"]-section["x"]),round(box["y"]-section["y"]),
                  round(box["x"]-section["x"]+box["width"]),
                  round(box["y"]-section["y"]+box["height"]))
        crop=path.with_name(path.stem+"-watermark.png")
        image.crop(relative).save(crop)
    verify_watermark_pixels(crop,result)


def mission_snapshot(page, candidate):
    """Check that the redesigned panel retains the source text and photograph."""
    result = page.evaluate("""async candidate => {
      const root = document.getElementById('missao-valores');
      const rect = e => {
        const r = e.getBoundingClientRect();
        return {x:r.x,y:r.y,width:r.width,height:r.height};
      };
      const title = root.querySelector('h2');
      const image = root.querySelector('img[alt="Imagem Ginásio GymnoLixa"]');
      const panel = root.querySelector('.mission-panel');
      const oldCopy = [...root.querySelectorAll('.mission-copy-line')].filter(e => e.querySelector('strong'));
      const paragraphs = candidate ? [...root.querySelectorAll('.mission-item p')] : oldCopy;
      const ids = [root.id, ...[...root.querySelectorAll('[id]')].map(e => e.id)];
      const result = {
        section: rect(root), panel: rect(panel), photo: rect(image), heading: rect(title),
        nodes: root.querySelectorAll('*').length + 1,
        title: title.innerText.trim(),
        h2Count: root.querySelectorAll('h2').length,
        headingId: title.id, labelledBy: root.getAttribute('aria-labelledby'),
        focusTarget: root.tabIndex === -1,
        duplicateIds: ids.length - new Set(ids).size,
        inlineStyles: root.querySelectorAll('[style]').length + (root.hasAttribute('style') ? 1 : 0),
        paragraphs: paragraphs.map(p => p.innerText.trim().replace(/^(Missão|Valores):\\s*/, '')),
        minTextSize: Math.min(...paragraphs.map(p => parseFloat(getComputedStyle(p).fontSize))),
        image: {src: image.getAttribute('src'), srcset: image.getAttribute('srcset'),
                alt: image.getAttribute('alt'), loaded: image.complete && image.naturalWidth > 0,
                width: image.getAttribute('width'), height: image.getAttribute('height')}
      };
      if (!candidate) return result;
      const watermark = root.querySelector('.mission-watermark');
      const kanji = root.querySelector('.mission-watermark-kanji');
      const copy = root.querySelector('.mission-copy');
      const content = root.querySelector('.mission-content');
      const figure = root.querySelector('.mission-photo');
      const headings = [...root.querySelectorAll('h3')];
      const texts = [...headings, ...paragraphs];
      const bounds = root.getBoundingClientRect();
      const clipped = [title,...texts].some(e => {
        const range = document.createRange();
        range.selectNodeContents(e);
        const box = e.getBoundingClientRect();
        return [...range.getClientRects()].some(r =>
            r.left < Math.max(bounds.left, box.left) - 1 ||
            r.right > Math.min(bounds.right, box.right) + 1 ||
            r.top < box.top - 2 || r.bottom > box.bottom + 2);
      });
      const descriptor = '400 64px "AKF Section Kanji"';
      const loaded = await document.fonts.load(descriptor, '空手');
      await document.fonts.ready;
      const wm = getComputedStyle(watermark);
      const ks = getComputedStyle(kanji);
      return {...result,
        headings: headings.map(h => h.innerText.trim()), copy: rect(copy), figure: rect(figure),
        content: rect(content), clipped,
        background: getComputedStyle(panel).backgroundColor,
        textColors: [...new Set(texts.map(e => getComputedStyle(e).color))],
        headingColor: getComputedStyle(title).color, sectionColor: getComputedStyle(root).backgroundColor,
        overflow: root.scrollWidth > root.clientWidth ||
                  document.documentElement.scrollWidth > document.documentElement.clientWidth,
        watermark: {text:kanji.textContent.trim(), hidden:watermark.getAttribute('aria-hidden') === 'true',
          pointerEvents:wm.pointerEvents, position:wm.position, zIndex:Number(wm.zIndex),
          contentZIndex:Number(getComputedStyle(root.querySelector(".mission-item")).zIndex),
          family:ks.fontFamily, color:ks.color, writingMode:ks.writingMode, orientation:ks.textOrientation,
          layer:rect(watermark), glyphBox:rect(kanji),
          fontLoaded:loaded.length === 1 && loaded[0].status === 'loaded' &&
              document.fonts.check(descriptor, '空手'),
          fontRequests:performance.getEntriesByType('resource').filter(
              e => e.name.endsWith('/fonts/akf-section-kanji.woff2')).length}
      };
    }""", candidate)
    assert result["h2Count"] == 1 and result["headingId"] == result["labelledBy"] == "missao-valores-title", result
    assert result["title"] == "Missão e valores" and result["focusTarget"], result
    assert result["inlineStyles"] == result["duplicateIds"] == 0, result
    assert result["image"]["loaded"] and len(result["paragraphs"]) == 2, result
    if not candidate:
        return result
    assert result["headings"] == ["Missão", "Valores"], result
    assert result["minTextSize"] >= 16 and not result["clipped"] and not result["overflow"], result
    assert abs(result["photo"]["width"] / result["photo"]["height"] - 4/3) < .02, result
    # The body remains readable on both the panel and the actual pale glyphs.
    def hex_color(value):
        return "".join(f"{int(p):02x}" for p in re.findall(r"\d+", value))
    wm = result["watermark"]
    result["minContrast"] = round(min(contrast(hex_color(bg),hex_color(c))
        for bg in (result["background"],wm["color"]) for c in result["textColors"]),2)
    result["headingContrast"] = round(contrast(hex_color(result["sectionColor"]),hex_color(result["headingColor"])),2)
    assert result["minContrast"] >= 4.5 and result["headingContrast"] >= 4.5, result
    assert wm["text"] == "空手" and wm["hidden"] and wm["pointerEvents"] == "none", wm
    assert wm["position"] == "absolute" and wm["contentZIndex"] > wm["zIndex"], wm
    assert "AKF Section Kanji" in wm["family"] and wm["fontLoaded"] and wm["fontRequests"] == 1, wm
    layer,glyph = wm["layer"],wm["glyphBox"]
    assert all(abs(result["copy"][k] - layer[k]) <= 1 for k in ("x","y","width","height")), wm
    assert glyph["width"] <= layer["width"]+1 and glyph["height"] <= layer["height"]+1, wm
    assert abs(glyph["x"]+glyph["width"]/2-layer["x"]-layer["width"]/2) <= 1, wm
    assert abs(glyph["y"]+glyph["height"]/2-layer["y"]-layer["height"]/2) <= 1, wm
    photo,copy,panel = result["figure"],result["copy"],result["panel"]
    for box in (photo,copy):
        assert box["x"] >= panel["x"] and box["x"]+box["width"] <= panel["x"]+panel["width"]+1, result
        assert box["y"] >= panel["y"] and box["y"]+box["height"] <= panel["y"]+panel["height"]+1, result
    width = page.viewport_size["width"]
    if width >= 960:
        assert wm["writingMode"] == "horizontal-tb" and glyph["width"] > glyph["height"], wm
        assert photo["x"]+photo["width"] <= copy["x"]+1, result
        result["direction"] = "horizontal"
    else:
        assert wm["writingMode"] == "vertical-rl" and wm["orientation"] == "upright" and glyph["height"] > glyph["width"], wm
        assert photo["y"]+photo["height"] <= copy["y"]+1, result
        result["direction"] = "vertical"
    return result


def compare_shifted_history(before, after):
    """A preceding section may change fractional Y. Compare in section-local
    geometry, allowing only the one-pixel raster rounding of an unchanged section."""
    a,b = before["section"],after["section"]
    shift = b["y"] - a["y"]
    def delta(r,s):
        return max(abs(r[k]-s[k]+(shift if k=="y" else 0))
                   for k in ("x","y","width","height"))
    assert delta(a,b) <= 1
    assert before["narrative"] == after["narrative"] and before["milestones"] == after["milestones"]
    assert all(delta(r,s) <= 1 for r,s in zip(before["milestoneRects"],after["milestoneRects"]))
    old,new = before["watermark"],after["watermark"]
    assert all(old[k] == new[k] for k in ("text","orientation","writingMode","color","hidden","position"))
    assert delta(old["layer"],new["layer"]) <= 1 and delta(old["glyphBox"],new["glyphBox"]) <= 1
    assert abs(old["painted_pixels_percent"] - new["painted_pixels_percent"]) < 1


def activities_snapshot(page, include_fiscal=True, rui_dan=6):
    result = page.evaluate("""() => {
        const root = document.querySelector('#saiba-mais');
        const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        const cards = [...root.querySelectorAll('article')];
        const groups = [...root.querySelectorAll('.technical-group')];
        const fiscal = root.querySelector('.fiscal-council-member');
        const treasurer = root.querySelector('.executive-members li:last-child');
        const text = [...root.querySelectorAll('h2,h3,h4,h5,p,.team-member-name,.team-member-dan,.team-member-grade,.executive-role,.executive-name')];
        const clipped = text.some(e => {
            const range = document.createRange(); range.selectNodeContents(e);
            const b = e.getBoundingClientRect();
            return [...range.getClientRects()].some(r=>r.left<b.left-1 || r.right>b.right+1 || r.top<b.top-2 || r.bottom>b.bottom+2);
        });
        return {
            section:rect(root), title:root.querySelector('h2').innerText.trim(),
            label:root.getAttribute('aria-labelledby'), focusTarget:root.tabIndex===-1,
            headings:cards.map(e=>e.querySelector('h3').innerText.trim()),
            teamHeadings:[...cards[0].querySelectorAll('h4')].map(e=>e.innerText.trim()),
            groups:groups.map(g=>({
                tptd:g.dataset.tptd, title:g.querySelector('h5').innerText.trim(),
                members:[...g.querySelectorAll('.team-member')].map(e=>[
                    e.querySelector('.team-member-name').innerText.trim(),
                    e.querySelector('.team-member-dan').innerText.trim(),
                    e.querySelector('.team-member-grade')?.innerText.trim() ?? null])
            })),
            executiveIntroduction:root.querySelector('.executive-board > p').innerText.trim(),
            executive:[...root.querySelectorAll('.executive-members li')].map(e=>[
                e.querySelector('.executive-role').innerText.trim(), e.querySelector('.executive-name').innerText.trim()]),
            fiscal:fiscal ? [fiscal.querySelector('.executive-role').innerText.trim(),
                fiscal.querySelector('.executive-name').innerText.trim()] : null,
            fiscalAfterExecutive:fiscal ? fiscal.previousElementSibling===treasurer.parentElement &&
                fiscal.getBoundingClientRect().top>=treasurer.getBoundingClientRect().bottom : null,
            paths:[...root.querySelectorAll('.approach-paths h4')].map(e=>e.innerText.trim()),
            copy:root.innerText.trim(), cards:cards.map(rect),
            teamColumns:getComputedStyle(root.querySelector('.team-layout')).gridTemplateColumns.split(' ').length,
            technicalColumns:getComputedStyle(root.querySelector('.technical-groups')).gridTemplateColumns.split(' ').length,
            executiveColumns:getComputedStyle(root.querySelector('.executive-members')).gridTemplateColumns.split(' ').length,
            lowerColumns:getComputedStyle(root.querySelector('.activities-grid')).gridTemplateColumns.split(' ').length,
            minTextSize:Math.min(...text.map(e=>parseFloat(getComputedStyle(e).fontSize))),
            clipped, allVisible:text.every(e=>e.getBoundingClientRect().width>0 && e.getBoundingClientRect().height>0),
            inlineStyles:root.querySelectorAll('[style]').length+(root.hasAttribute('style')?1:0),
            background:getComputedStyle(root).backgroundColor,
            overflow:root.scrollWidth>root.clientWidth || document.documentElement.scrollWidth>document.documentElement.clientWidth
        };
    }""")
    width = page.viewport_size["width"]
    assert result["title"] == "Saiba mais" and result["label"] == "saiba-mais-title" and result["focusTarget"], result
    assert result["headings"] == ["A nossa equipa", "Os nossos atletas", "A nossa abordagem"], result
    assert result["teamHeadings"] == ["Conselho Técnico", "Direção executiva"], result
    assert result["groups"] == [
        {"tptd":"true","title":"Treinadores com TPTD","members":[
            ["Rui Brochado",f"{rui_dan}.º Dan","Grau II"],["Márcio Teixeira","3.º Dan","Grau I"],
            ["Isabel Teixeira","3.º Dan","Grau I"],["Luis Brochado","2.º Dan","Grau I"],
            ["Lara Sousa","2.º Dan","Grau I"],["António Teixeira","1.º Dan","Grau I"]]},
        {"tptd":"false","title":"Restantes membros do Conselho Técnico","members":[
            ["Adrião Costa","4.º Dan",None],["Carlos Rodrigues","1.º Dan",None],
            ["Rafael Teixeira","1.º Dan",None],["Manuel Barbosa","1.º Dan",None],
            ["Luis Teixeira","1.º Dan",None]]}
    ], result
    assert result["executiveIntroduction"] == "A direção executiva assegura a gestão da associação.", result
    assert result["executive"] == [["Presidente","Eng. Márcio Teixeira"],
        ["Secretário","Eng. Luis Brochado"],["Tesoureiro","Dr. Rafael Teixeira"]], result
    if include_fiscal:
        assert result["fiscal"] == ["Presidente do Conselho Fiscal","Sensei Rui Brochado"], result
        assert result["fiscalAfterExecutive"], result
    else:
        assert result["fiscal"] is None and result["fiscalAfterExecutive"] is None, result
    assert result["paths"] == ["Karaté tradicional","Competição","Tradição e competição"], result
    for phrase in ("desde o cinto branco até ao cinto negro",
                   "perseverança, a resiliência", "transporte para as provas do calendário desportivo",
                   "de acordo com a disponibilidade e o número de atletas inscritos", "melhoria contínua",
                   "horizonte inatingível", "Acompanhamento especializado", "filosofia da JKA"):
        assert phrase in result["copy"], (width, phrase, result["copy"])
    assert result["teamColumns"] == (2 if width >= 1100 else 1), result
    assert result["technicalColumns"] == (2 if width >= 760 else 1), result
    assert result["executiveColumns"] == (3 if 760 <= width < 1100 else 1), result
    assert result["lowerColumns"] == (2 if width >= 960 else 1), result
    team, athletes, approach = result["cards"]
    assert team["y"] + team["height"] <= athletes["y"] and abs(team["x"] - athletes["x"]) <= 1, result
    if width >= 960:
        assert abs(athletes["y"] - approach["y"]) <= 1 and abs(athletes["width"] - approach["width"]) <= 1, result
        assert athletes["x"] + athletes["width"] < approach["x"], result
        assert abs(team["x"] + team["width"] - approach["x"] - approach["width"]) <= 1, result
    else:
        assert athletes["y"] + athletes["height"] <= approach["y"], result
        assert abs(team["width"] - athletes["width"]) <= 1 and abs(team["width"] - approach["width"]) <= 1, result
    assert result["minTextSize"] >= 16 and result["allVisible"], result
    assert not result["clipped"] and not result["overflow"] and result["inlineStyles"] == 0, result
    assert result["background"] == "rgb(39, 50, 74)", result
    return result


PARTNER_LOGOS = [
    ["IPDJ", "4c47014fa82eac20af853cdd9c4000f0.webp", 617, 159],
    ["FNKP", "20f2d6b51af1d3f9b778607ec44e986e.webp", 320, 160],
    ["Câmara Municipal de Felgueiras", "62cd82cda2a48a75f32f866c0d398a48.webp", 503, 230],
    ["JKA", "e29c4648041d6430fb7374098ecb92a0.webp", 222, 105],
    ["UKSP", "953704569063fc59c9908e432ebf8208.webp", 228, 306],
]


def partners_snapshot(page):
    """The reduced-motion layout displays every original logo in a static grid."""
    result = page.evaluate("""() => {
        const root = document.querySelector('#parceiros');
        const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        const primary = root.querySelector('.partners-list-primary');
        const clone = root.querySelector('.partners-list-clone');
        const imgs = [...primary.querySelectorAll('img')];
        return {
            section:rect(root), title:root.querySelector('h2').innerText.trim(),
            label:root.getAttribute('aria-labelledby'), focusTarget:root.tabIndex===-1,
            logos:imgs.map(e=>[e.alt,e.getAttribute('src').split('/').pop(),
                +e.getAttribute('width'),+e.getAttribute('height')]),
            originalLoaded:imgs.every(e=>e.complete && e.naturalWidth>0),
            originalLazy:imgs.every(e=>e.dataset.originalLoading==='lazy' || e.loading==='lazy'),
            contain:imgs.every(e=>getComputedStyle(e).objectFit==='contain'),
            cloneHidden:clone.getAttribute('aria-hidden')==='true' &&
                getComputedStyle(clone).display==='none' && [...clone.querySelectorAll('img')].every(e=>e.alt===''),
            copies:clone.querySelectorAll('img').length,
            controlHidden:getComputedStyle(root.querySelector('.partners-pause')).display==='none',
            animation:getComputedStyle(root.querySelector('.partners-track')).animationName,
            background:getComputedStyle(root).backgroundColor,
            surface:getComputedStyle(root.querySelector('.partners-viewport')).backgroundColor,
            inlineStyles:root.querySelectorAll('[style]').length+(root.hasAttribute('style')?1:0),
            overflow:root.scrollWidth>root.clientWidth || document.documentElement.scrollWidth>document.documentElement.clientWidth,
            allVisible:imgs.every(e=>{
                const b=e.getBoundingClientRect(),r=primary.getBoundingClientRect();
                return b.width>0 && b.height>0 && b.left>=r.left-1 && b.right<=r.right+1
                    && b.top>=r.top-1 && b.bottom<=r.bottom+1;
            })
        };
    }""")
    assert result["title"] == "Parceiros" and result["label"] == "parceiros-title" and result["focusTarget"], result
    assert result["logos"] == PARTNER_LOGOS and result["copies"] == len(PARTNER_LOGOS), result
    assert result["originalLoaded"] and result["originalLazy"] and result["contain"], result
    assert result["cloneHidden"] and result["controlHidden"] and result["animation"] == "none", result
    assert result["background"] == "rgb(227, 4, 23)" and result["surface"] == "rgb(255, 255, 255)", result
    assert not result["overflow"] and result["allVisible"] and result["inlineStyles"] == 0, result
    return result


def verify_partners_motion(page, output, width):
    """Check actual motion, the loop seam, manual pause, hover and reduced motion."""
    page.emulate_media(reduced_motion="no-preference")
    section = page.locator("#parceiros")
    section.scroll_into_view_if_needed()
    page.mouse.move(0, 0)
    page.evaluate("""async () => {
        const imgs = [...document.querySelectorAll('#parceiros img')];
        for (const e of imgs) { e.dataset.originalLoading ||= e.loading; e.loading='eager'; }
        await Promise.all(imgs.map(e=>e.decode()));
    }""")
    track = page.locator("#partners-track")
    button = page.get_by_role("button", name="Pausar carrossel")
    assert button.is_visible()
    state = track.evaluate("""e => {
        const style=getComputedStyle(e), groups=[...e.children], a=groups[0].getBoundingClientRect(), b=groups[1].getBoundingClientRect();
        return {duration:style.animationDuration, timing:style.animationTimingFunction,
            iterations:style.animationIterationCount, playState:style.animationPlayState,
            width:a.width, cloneWidth:b.width, spacing:b.left-a.right, trackWidth:e.getBoundingClientRect().width,
            viewport:e.parentElement.clientWidth, cloneHidden:groups[1].getAttribute('aria-hidden')==='true',
            matching:[...groups[0].querySelectorAll('img')].every((img,i)=>
                img.getAttribute('src')===groups[1].querySelectorAll('img')[i].getAttribute('src'))};
    }""")
    assert state["duration"]=="50s" and state["timing"]=="linear" and state["iterations"]=="infinite" and state["playState"]=="running", state
    assert abs(state["width"]-state["cloneWidth"])<=1 and abs(state["spacing"])<=1, state
    assert abs(state["trackWidth"]-2*state["width"])<=1 and state["width"]>=state["viewport"], state
    assert state["cloneHidden"] and state["matching"], state
    transform = "() => new DOMMatrixReadOnly(getComputedStyle(document.querySelector('#partners-track')).transform).m41"
    x = page.evaluate(transform)
    page.wait_for_function("(x) => Math.abs(new DOMMatrixReadOnly(getComputedStyle(document.querySelector('#partners-track')).transform).m41-x)>1",
                           arg=x, timeout=5000)
    button.click()
    page.get_by_role("button", name="Retomar carrossel").wait_for(state="visible")
    page.wait_for_function("getComputedStyle(document.querySelector('#partners-track')).animationPlayState==='paused'")
    paused_x=page.evaluate(transform)
    page.wait_for_timeout(250)
    assert abs(page.evaluate(transform)-paused_x)<0.5
    seam = track.evaluate("""e => {
        const animation=e.getAnimations()[0], duration=animation.effect.getTiming().duration;
        animation.currentTime=duration-1;
        const end=e.children[1].getBoundingClientRect().left;
        animation.currentTime=0;
        const start=e.children[0].getBoundingClientRect().left;
        return {end,start,viewport:e.parentElement.getBoundingClientRect().left};
    }""")
    assert abs(seam["end"]-seam["start"])<=1 and abs(seam["start"]-seam["viewport"])<=1, seam
    # Stable image of the normal-motion carousel's starting frame.
    section.screenshot(path=str(output/f"partners-motion-{width}.png"), animations="allow")
    page.get_by_role("button", name="Retomar carrossel").press("Enter")
    page.wait_for_function("getComputedStyle(document.querySelector('#partners-track')).animationPlayState==='running'")
    x = page.evaluate(transform)
    page.wait_for_function("(x) => Math.abs(new DOMMatrixReadOnly(getComputedStyle(document.querySelector('#partners-track')).transform).m41-x)>1",
                           arg=x, timeout=5000)
    if page.evaluate("matchMedia('(hover: hover)').matches"):
        page.locator(".partners-viewport").hover()
        page.wait_for_function("getComputedStyle(document.querySelector('#partners-track')).animationPlayState==='paused'")
        page.mouse.move(0, 0)
        page.wait_for_function("getComputedStyle(document.querySelector('#partners-track')).animationPlayState==='running'")
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_function("getComputedStyle(document.querySelector('#partners-track')).animationName==='none'")
    partners_snapshot(page)
    return {**state, "seam":seam, "pauseAndResume":True, "reducedMotion":True}


def contact_snapshot(page):
    result = page.evaluate("""async () => {
        const root = document.getElementById('contacto');
        const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        const illustration = root.querySelector('.contact-illustration');
        illustration.dataset.originalLoading ||= illustration.loading;
        illustration.loading = 'eager';
        await illustration.decode();
        const facebook = root.querySelector('.contact-link[href="https://www.facebook.com/akarate.felgueiras"] svg');
        const facebookPath = facebook?.querySelector('path');
        const panels = [...root.querySelectorAll('.contact-details,.contact-form-panel')];
        const fields = [...root.querySelectorAll('input,select,textarea')];
        const contained = e => {const r=e.getBoundingClientRect();return r.left >= 0 && r.right <= innerWidth+1;};
        return {
            section:rect(root), title:root.querySelector('h2').innerText.trim(),
            labelled:root.getAttribute('aria-labelledby')===root.querySelector('h2').id,
            links:[...root.querySelectorAll('.contact-link')].map(e=>[e.innerText.trim(),e.getAttribute('href')]),
            icons:root.querySelectorAll('.contact-icon svg[aria-hidden="true"]').length,
            facebook:{viewBox:facebook.getAttribute('viewBox'), shapes:facebook.children.length,
                      fill:getComputedStyle(facebookPath).fill, stroke:getComputedStyle(facebookPath).stroke,
                      color:getComputedStyle(facebook).color, rect:rect(facebook),
                      hidden:facebook.getAttribute('aria-hidden'), focusable:facebook.getAttribute('focusable')},
            illustration:{src:illustration.getAttribute('src'),loading:illustration.dataset.originalLoading,
                          width:illustration.naturalWidth,alt:illustration.alt},
            panels:panels.map(rect), fields:fields.map(e=>({id:e.id, label:e.labels[0]?.innerText,
                required:e.required,height:rect(e).height,font:parseFloat(getComputedStyle(e).fontSize),
                describedBy:e.getAttribute('aria-describedby').split(' ').every(id=>!!document.getElementById(id))})),
            // Playwright's screenshot caret restoration may leave style=""
            // on inputs/textarea. Only nonempty CSS declarations are inline styling.
            inlineStyles:[root,...root.querySelectorAll('[style]')].filter(e=>e.style.length>0)
                .map(e=>({element:e.id||e.tagName,style:e.style.cssText})),
            contained:[root,...panels,...fields,...root.querySelectorAll('.contact-link,button')].every(contained),
            overflow:root.scrollWidth>root.clientWidth+1,
            viewport:innerWidth
        };
    }""")
    assert result["title"] == "Contacto" and result["labelled"], result
    assert result["icons"] == 5 and not result["inlineStyles"], result
    facebook = result["facebook"]
    assert facebook["viewBox"] == "0 0 24 24" and facebook["shapes"] == 1, result
    assert facebook["fill"] == facebook["color"] == "rgb(31, 42, 71)" and facebook["stroke"] == "none", result
    assert facebook["rect"]["width"] == facebook["rect"]["height"] == 24, result
    assert facebook["hidden"] == "true" and facebook["focusable"] == "false", result
    expected = [
        ("E-mail", "akfelgueiras@gmail.com", "mailto:akfelgueiras@gmail.com"),
        ("Telefone", "+351 913 925 934", "tel:+351913925934"),
        ("Instagram", "akarate.felgueiras", "https://www.instagram.com/akarate.felgueiras"),
        ("Facebook", "akarate.felgueiras", "https://www.facebook.com/akarate.felgueiras"),
        ("Blog", "linktr.ee/akarate.felgueiras", "https://linktr.ee/akarate.felgueiras"),
    ]
    assert len(result["links"]) == len(expected), result
    for (copy, href), (label, value, target) in zip(result["links"], expected):
        assert label in copy and value in copy and href == target, result
    assert result["illustration"]["src"].endswith("67a155fec0f0fbe4033b836e703fe251.svg"), result
    assert result["illustration"]["width"] > 0 and result["illustration"]["loading"] == "lazy" and result["illustration"]["alt"] == "", result
    assert [field["label"] for field in result["fields"]] == ["Nome", "E-mail", "Assunto", "Mensagem"], result
    assert all(field["required"] and field["height"] >= 44 and field["font"] >= 16 and field["describedBy"]
               for field in result["fields"]), result
    assert result["contained"] and not result["overflow"], result
    left, right = result["panels"]
    if result["viewport"] >= 800:
        assert abs(left["y"] - right["y"]) <= 1 and left["x"] + left["width"] <= right["x"], result
    else:
        assert left["y"] + left["height"] <= right["y"], result
    return result


def verify_contact_interactions(page, profile, output):
    contact = page.locator("#contacto")
    form = contact.locator("form")
    prepare = form.get_by_role("button", name="Preparar e-mail")
    requests = []
    page.on("request", lambda request: requests.append((request.method, request.url)))
    prepare.focus()
    page.keyboard.press("Enter")
    contact.get_by_text("Introduz o teu nome.", exact=True).wait_for(state="visible")
    contact.get_by_text("Introduz o teu endereço de e-mail.", exact=True).wait_for(state="visible")
    contact.get_by_text("Seleciona um assunto.", exact=True).wait_for(state="visible")
    contact.get_by_text("Escreve a tua mensagem.", exact=True).wait_for(state="visible")
    assert not contact.locator('.contact-actions').count()
    form.get_by_label("Nome", exact=True).fill("Teste AKF")
    form.get_by_label("E-mail", exact=True).fill("invalido")
    form.get_by_label("Assunto", exact=True).select_option("Inscrições")
    form.get_by_label("Mensagem", exact=True).fill("Curta")
    prepare.click()
    contact.get_by_text("Introduz um endereço de e-mail válido.", exact=True).first.wait_for(state="visible")
    contact.get_by_text("A mensagem deve ter entre 10 e 1000 caracteres.", exact=True).wait_for(state="visible")
    email, message = "akf-test@example.invalid", "Olá! Gostaria de saber mais.\nHorários & inscrições? #1, 100%."
    form.get_by_label("E-mail", exact=True).fill(email)
    form.get_by_label("Mensagem", exact=True).fill(message)
    # Live field binding must clear validation while the textarea still has
    # focus: no blur, artificial second click, or retry may be needed to submit.
    page.wait_for_function("""() =>
        document.activeElement?.id === 'contact-message' &&
        !document.querySelector('#contacto .validation-message') &&
        !document.querySelector('#contacto [aria-invalid="true"]')""")
    prepare.click()
    open_email = contact.get_by_role("link", name="Abrir aplicação de e-mail")
    open_email.wait_for(state="visible", timeout=10000)
    assert not form.count()
    assert "ainda não foi enviada" in contact.inner_text()
    draft = urlsplit(open_email.get_attribute("href"))
    query = parse_qs(draft.query, strict_parsing=True)
    assert draft.scheme == "mailto" and draft.path == "akfelgueiras@gmail.com", draft
    assert query == {"subject": ["AKF — Inscrições"],
                     "body": ["Nome: Teste AKF\r\nE-mail: " + email + "\r\n\r\n" + message.replace("\n", "\r\n")]}, query
    page.wait_for_function("document.activeElement.textContent.trim() === 'Mensagem preparada'")
    contact.screenshot(path=str(output / f"contact-draft-{profile}.png"), animations="disabled")
    contact.get_by_role("button", name="Editar mensagem").click()
    form.wait_for(state="visible")
    assert form.get_by_label("Nome", exact=True).input_value() == "Teste AKF"
    assert form.get_by_label("E-mail", exact=True).input_value() == email
    assert form.get_by_label("Assunto", exact=True).input_value() == "Inscrições"
    assert form.get_by_label("Mensagem", exact=True).input_value() == message
    assert not open_email.count()
    assert not any(method != "GET" or "verifalia" in url or email in url for method, url in requests), requests
    assert page.evaluate("""email => ![localStorage,sessionStorage].some(storage =>
        JSON.stringify(Object.entries(storage)).includes(email))""", email)
    # Do not click the mailto link: the test verifies the exact draft URI and
    # never opens a mail client or sends an actual message.
    return {"requiredValidation": True, "formatValidation": True,
            "validationClearsBeforeBlur": True, "encodedDraftVerified": True,
            "editPreservesFields": True, "noSubmissionRequest": True}


def footer_snapshot(page):
    result = page.evaluate("""() => {
        const footer = document.querySelector('footer.akf-site-footer');
        const copyright = footer.querySelector('.akf-footer-copyright');
        const credit = footer.querySelector('.akf-footer-credit');
        const link = footer.querySelector('.akf-footer-brand');
        const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        const contained = e => {const r=e.getBoundingClientRect();return r.left>=0 && r.right<=innerWidth+1;};
        const style = getComputedStyle(footer);
        return {
            section:rect(footer), copyright:copyright.innerText.trim(), credit:credit.querySelector('span').innerText.trim(),
            copyrightRect:rect(copyright), creditRect:rect(credit), link:rect(link),
            href:link.getAttribute('href'), rel:link.rel, target:link.target,
            linkText:link.innerText.trim(), imageCount:footer.querySelectorAll('img').length,
            linkColor:getComputedStyle(link).color,
            linkDecoration:getComputedStyle(link).textDecorationLine,
            color:style.color, background:style.backgroundColor,
            font:parseFloat(style.fontSize), viewport:innerWidth,
            contained:[footer,copyright,credit,link].every(contained),
            overflow:footer.scrollWidth>footer.clientWidth+1,
            inlineStyles:[footer,...footer.querySelectorAll('[style]')].filter(e=>e.style.length>0).length,
            footerCount:document.querySelectorAll('footer').length
        };
    }""")
    assert re.fullmatch(r"© 2023\s*–\s*\d{4}\s+Associação de Karaté de Felgueiras", result["copyright"]), result
    assert result["credit"] == "Desenvolvido por", result
    assert result["href"] == "https://port992.net/" and result["target"] == "_blank", result
    assert {"noopener", "noreferrer"}.issubset(result["rel"].split()), result
    assert result["linkText"] == "port992.net" and result["imageCount"] == 0, result
    assert result["linkColor"] == "rgb(255, 255, 255)" and "underline" in result["linkDecoration"], result
    assert result["contained"] and not result["overflow"] and result["footerCount"] == 1, result
    assert not result["inlineStyles"] and result["font"] >= 14 and result["link"]["height"] >= 44, result
    assert result["color"] == "rgb(255, 255, 255)" and result["background"] == "rgb(31, 42, 71)", result
    assert contrast("#ffffff", "#1f2a47") >= 4.5
    copyright, credit = result["copyrightRect"], result["creditRect"]
    if result["viewport"] >= 760:
        assert copyright["x"] + copyright["width"] <= credit["x"] + 1, result
    else:
        assert copyright["y"] + copyright["height"] <= credit["y"] + 1, result
    return result


def verify_mobile_hero(page):
    result = page.evaluate("""() => {
        const root = document.querySelector('#home');
        const el = q => root.querySelector(q);
        const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
        const title=el('h1'), subtitle=el('.hero-subtitle'), photo=el('.hero-photo-frame');
        const image=el('.hero-image'), logo=el('.hero-logo');
        const canvas=el('.hero-canvas'), copy=el('.hero-copy'), art=el('.hero-art');
        const style = e => getComputedStyle(e);
        const fade=getComputedStyle(canvas,'::after');
        const clipped = [title,subtitle].some(e => {
            const range=document.createRange(); range.selectNodeContents(e);
            const b=e.getBoundingClientRect();
            return [...range.getClientRects()].some(r=>r.left<b.left-1 || r.right>b.right+1 || r.top<b.top-2 || r.bottom>b.bottom+2);
        });
        return {section:rect(root),title:rect(title),subtitle:rect(subtitle),
            logo:rect(logo),photo:rect(photo),image:rect(image),copy:rect(copy),
            logoZ:Number(style(logo).zIndex),artZ:Number(style(art).zIndex),copyZ:Number(style(copy).zIndex),
            viewportHeight:innerHeight,
            headerHeight:document.querySelector('.akf-site-header').getBoundingClientRect().height,
            photoMinHeight:parseFloat(style(photo).minHeight),
            titleFont:parseFloat(style(title).fontSize),subtitleFont:parseFloat(style(subtitle).fontSize),
            titleColor:style(title).color,subtitleColor:style(subtitle).color,background:style(root).backgroundColor,
            fade:fade.backgroundImage,fadePointerEvents:fade.pointerEvents,
            fadeZ:Number(fade.zIndex),fadeHeight:parseFloat(fade.height),
            fadeRise:-parseFloat(fade.marginBlockStart),
            fadeWidth:parseFloat(fade.width),fadeGridRow:fade.gridRowStart,
            oldGradientsHidden:[...root.querySelectorAll('.hero-gradient')].every(e=>style(e).display==='none'),
            fit:style(image).objectFit,loaded:image.complete && image.naturalWidth>0,
            clipped,overflow:root.scrollWidth>root.clientWidth || document.documentElement.scrollWidth>document.documentElement.clientWidth};
    }""")
    assert result["titleFont"] >= 28 and result["subtitleFont"] >= 16, result
    assert result["titleColor"] == "rgb(39, 50, 74)" and result["subtitleColor"] == "rgb(227, 4, 23)", result
    assert result["background"] == "rgb(250, 250, 250)", result
    assert not result["clipped"] and not result["overflow"] and result["loaded"], result
    logo,title,subtitle,photo = (result[k] for k in ("logo","title","subtitle","photo"))
    section = result["section"]
    assert 158 <= logo["height"] <= 182, result
    assert section["height"] + result["headerHeight"] >= result["viewportHeight"] - 1, result
    # Photograph starts at the logo's midpoint and the logo remains in front.
    assert abs(photo["y"]-(logo["y"]+logo["height"]/2)) <= 1, result
    assert result["logoZ"] > result["copyZ"] > result["fadeZ"] > result["artZ"], result
    assert photo["y"] <= title["y"] and logo["y"]+logo["height"] <= title["y"], result
    assert title["y"]+title["height"] <= subtitle["y"] and subtitle["y"]+subtitle["height"] <= photo["y"]+photo["height"]+1, result
    assert abs(photo["y"]+photo["height"]-section["y"]-section["height"]) <= 1, result
    assert abs(photo["width"]-section["width"]) <= 1 and photo["height"] >= result["photoMinHeight"]-1, result
    # At common portrait phone sizes the image must exceed the previous 4:3
    # frame. Narrow/short viewports may scroll without clipping any content.
    if section["width"] <= 480 and result["viewportHeight"] >= 780:
        assert photo["height"] > photo["width"]*3/4, result
        assert subtitle["y"]+subtitle["height"] <= result["viewportHeight"]+1, result
    assert photo == result["image"] and result["fit"] == "cover", result
    assert result["oldGradientsHidden"] and "linear-gradient(to top" in result["fade"] and result["fadePointerEvents"] == "none", result
    # The fade covers the actual copy row and rises smoothly above it.
    assert result["fadeGridRow"] == "3" and result["fadeRise"] >= 96, result
    assert abs(result["fadeWidth"]-section["width"]) <= 1, result
    assert abs(result["fadeHeight"]-result["copy"]["height"]-result["fadeRise"]) <= 1, result
    assert "rgba(0, 0, 0, 0) 100%" in result["fade"] or "transparent 100%" in result["fade"], result
    return result


def compare_translated_snapshot(before, after, shift):
    """Only the known Hero height change may translate downstream sections."""
    def compare(a, b):
        if isinstance(a, dict) and isinstance(b, dict):
            assert a.keys() == b.keys(), (a,b)
            if set(a) == {"x","y","width","height"}:
                assert all(abs(a[k]-b[k]+(shift if k=="y" else 0)) <= 1 for k in a), (a,b,shift)
            else:
                for k in a:
                    compare(a[k],b[k])
        elif isinstance(a, list) and isinstance(b, list):
            assert len(a) == len(b), (a,b)
            for x,y in zip(a,b):
                compare(x,y)
        else:
            assert a == b, (a,b)
    compare(before,after)


def verify_home_section_parity(browser, roots, output):
    """Check all six comparison widths and the three extra responsive edges."""
    servers = {label: serve(root) for label, root in roots.items()}
    keys = ("section", "title", "subtitle", "logo", "image")
    evidence = {"hero": {}, "mission": {}, "history": {}, "schedule": {}, "activities": {}, "partners": {}, "partners_motion": {}, "contact": {}, "footer": {}}
    try:
        for width, height in ((360, 780), (412, 823), (640, 900), (768, 1000), (900, 1000),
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
                        const images = [...document.querySelectorAll('#home img, #missao-valores img, #parceiros img')]
                            .filter(e=>!e.closest('[aria-hidden="true"]'));
                        for (const e of images) {
                            if (e.closest('#parceiros')) e.dataset.originalLoading = e.loading;
                            e.loading = 'eager';
                        }
                        await Promise.all(images.map(e => e.decode()));
                        await document.fonts.ready;
                        window.scrollTo({top: 0, behavior:'instant'});
                    }""")
                    page.wait_for_timeout(150)
                    hero = page.evaluate("""() => {
                      const root = document.getElementById('home');
                      const rect = e => {const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height};};
                      return {text:root.innerText.trim(),nodes:root.querySelectorAll('*').length+1,
                        section:rect(root), ariaLabelledBy:root.getAttribute('aria-labelledby'),
                        h1Count:document.querySelectorAll('h1').length,h1Id:root.querySelector('h1')?.id,
                        inlineStyles:root.querySelectorAll('[style]').length+(root.hasAttribute('style')?1:0),
                        horizontalOverflow:document.documentElement.scrollWidth>document.documentElement.clientWidth,
                        title:rect(root.querySelector('h1')),subtitle:rect(root.querySelector('.hero-subtitle')),
                        logo:rect(root.querySelector('img[src$="5cdc80c184087119d255cf9f629e95e8.webp"]')),
                        image:rect(root.querySelector('img[fetchpriority="high"]'))};
                    }""")
                    assert not errors, (width,label,errors)
                    assert hero["h1Count"] == 1 and hero["h1Id"] == hero["ariaLabelledBy"] == "home-title", hero
                    assert hero["inlineStyles"] == 0 and not hero["horizontalOverflow"], hero
                    if label == "candidate" and width < 768:
                        hero["mobileLayout"] = verify_mobile_hero(page)
                    mission = mission_snapshot(page, True)
                    history = history_snapshot(page, True)
                    if label == "candidate":
                        contact = contact_snapshot(page)
                        evidence["contact"][str(width)] = contact
                        footer = footer_snapshot(page)
                        evidence["footer"][str(width)] = footer
                    with Image.open(io.BytesIO(page.screenshot(full_page=True, animations="disabled"))) as image:
                        if label == "candidate":
                            crop_section(image,contact["section"],output/f"contact-{width}-candidate.png")
                            crop_section(image,footer["section"],output/f"footer-{width}-candidate.png")
                        for name,result in (("hero",hero),("mission",mission),("history",history)):
                            crop_section(image,result["section"],output/f"{name}-{width}-{label}.png")
                        schedule = schedule_snapshot(page)
                        evidence["schedule"].setdefault(str(width), {})[label] = schedule
                        crop_section(image,schedule["section"],output/f"schedule-{width}-{label}.png")
                        activities = activities_snapshot(page)
                        evidence["activities"].setdefault(str(width), {})[label] = activities
                        crop_section(image,activities["section"],output/f"activities-{width}-{label}.png")
                        partners = partners_snapshot(page)
                        evidence["partners"].setdefault(str(width),{})[label] = partners
                        crop_section(image,partners["section"],output/f"partners-{width}-{label}.png")
                    verify_mission_watermark_pixels(output/f"mission-{width}-{label}.png",mission)
                    verify_watermark_pixels(output/f"history-{width}-{label}.png",history)
                    capture_history_aligned(page, output/f"history-{width}-{label}-aligned.png")
                    if width < 768:
                        for name, selector in (("mission","#missao-valores"),("schedule","#horarios-locais"),
                                               ("activities","#saiba-mais"),("partners","#parceiros")):
                            capture_section_aligned(page, selector, output/f"{name}-{width}-{label}-aligned.png")
                    entries[label] = hero
                    evidence["mission"].setdefault(str(width),{})[label] = mission
                    evidence["history"].setdefault(str(width),{})[label] = history
                    if label == "candidate" and width == 360:
                        for extra_width,extra_height in ((320,780),(959,1000),(960,1000)):
                            page.set_viewport_size({"width":extra_width,"height":extra_height})
                            # Let responsive srcset selection settle before asking
                            # the browser to decode the new candidate.
                            page.wait_for_timeout(150)
                            page.wait_for_function("""() =>
                                [...document.querySelectorAll('#home img,#missao-valores img')]
                                  .filter(e=>!e.closest('[aria-hidden="true"]')).every(e => e.complete && e.naturalWidth > 0)""", timeout=15000)
                            page.evaluate("""async () => {
                                await Promise.all([...document.querySelectorAll('#home img,#missao-valores img')].filter(e=>!e.closest('[aria-hidden="true"]')).map(e => e.decode()));
                                window.scrollTo({top:0,behavior:'instant'});
                            }""")
                            page.wait_for_timeout(100)
                            for name, result in (("mission",mission_snapshot(page,True)),("history",history_snapshot(page,True))):
                                evidence[name][str(extra_width)] = {"candidate":result}
                                with Image.open(io.BytesIO(page.screenshot(full_page=True,animations="disabled"))) as image:
                                    crop_section(image,result["section"],output/f"{name}-{extra_width}-candidate.png")
                                verify = verify_mission_watermark_pixels if name == "mission" else verify_watermark_pixels
                                verify(output/f"{name}-{extra_width}-candidate.png",result)
                                print(name.upper()+"_LAYOUT",extra_width,json.dumps(result,ensure_ascii=False),flush=True)
                            schedule = schedule_snapshot(page)
                            evidence["schedule"][str(extra_width)] = {"candidate":schedule}
                            activities = activities_snapshot(page)
                            evidence["activities"][str(extra_width)] = {"candidate":activities}
                            page.evaluate("""async () => {
                                await Promise.all([...document.querySelectorAll('#parceiros .partners-list-primary img')].map(e=>e.decode()));
                            }""")
                            partners = partners_snapshot(page)
                            evidence["partners"][str(extra_width)] = {"candidate":partners}
                            contact = contact_snapshot(page)
                            evidence["contact"][str(extra_width)] = contact
                            footer = footer_snapshot(page)
                            evidence["footer"][str(extra_width)] = footer
                            with Image.open(io.BytesIO(page.screenshot(full_page=True, animations="disabled"))) as image:
                                crop_section(image,contact["section"],output/f"contact-{extra_width}-candidate.png")
                                crop_section(image,footer["section"],output/f"footer-{extra_width}-candidate.png")
                                crop_section(image,schedule["section"],output/f"schedule-{extra_width}-candidate.png")
                                crop_section(image,activities["section"],output/f"activities-{extra_width}-candidate.png")
                                crop_section(image,partners["section"],output/f"partners-{extra_width}-candidate.png")
                    if label == "candidate" and width == 360:
                        for extra_width, extra_height in ((320,568),(320,900),(375,812),(390,844),(480,900),(767,900)):
                            page.set_viewport_size({"width":extra_width,"height":extra_height})
                            page.locator("#home .hero-image").evaluate("async e=>await e.decode()")
                            page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
                            page.wait_for_timeout(100)
                            result = verify_mobile_hero(page)
                            page.locator("#home").screenshot(path=str(output/f"hero-{extra_width}x{extra_height}-candidate.png"), animations="disabled")
                            evidence["hero"][f"{extra_width}x{extra_height}"] = {"mobileLayout":result}
                    if label == "candidate" and width in (412,1350):
                        evidence["partners_motion"][str(width)] = verify_partners_motion(page, output, width)
                    assert not errors, (width,label,errors)
                finally:
                    context.close()
            before,after = entries["baseline"],entries["candidate"]
            shift = after["section"]["height"] - before["section"]["height"] if width < 768 else 0
            suffix = "-aligned" if width < 768 else ""
            def unchanged_visual(name):
                return compare_images(output/f"{name}-{width}-baseline{suffix}.png",
                                      output/f"{name}-{width}-candidate{suffix}.png")
            schedule_pair = evidence["schedule"][str(width)]
            compare_translated_snapshot(schedule_pair["baseline"], schedule_pair["candidate"], shift)
            schedule_pair["visual"] = unchanged_visual("schedule")
            assert schedule_pair["visual"]["changed_pixels_percent"] is not None and schedule_pair["visual"]["changed_pixels_percent"] <= 1.0, (width,schedule_pair["visual"])
            activities_pair = evidence["activities"][str(width)]
            compare_translated_snapshot(activities_pair["baseline"], activities_pair["candidate"], shift)
            activities_pair["visual"] = unchanged_visual("activities")
            assert activities_pair["visual"]["changed_pixels_percent"] is not None and activities_pair["visual"]["changed_pixels_percent"] <= 1.0, (width,activities_pair["visual"])
            partners_pair = evidence["partners"][str(width)]
            compare_translated_snapshot(partners_pair["baseline"], partners_pair["candidate"], shift)
            partners_pair["visual"] = unchanged_visual("partners")
            assert partners_pair["visual"]["changed_pixels_percent"] is not None and partners_pair["visual"]["changed_pixels_percent"] <= 1.0, (width,partners_pair["visual"])
            mission_pair = evidence["mission"][str(width)]
            base,candidate = mission_pair["baseline"],mission_pair["candidate"]
            assert base["paragraphs"] == candidate["paragraphs"], (width,"Mission editorial content changed")
            assert base["image"] == candidate["image"], (width,"Original mission image changed")
            mission_pair["visual"] = unchanged_visual("mission")
            compare_translated_snapshot({k:base[k] for k in ("section","panel","photo","heading","copy","figure","content")},
                                        {k:candidate[k] for k in ("section","panel","photo","heading","copy","figure","content")}, shift)
            assert mission_pair["visual"]["changed_pixels_percent"] is not None and mission_pair["visual"]["changed_pixels_percent"] <= 1.0, (width,mission_pair["visual"])
            print("MISSION_LAYOUT",width,json.dumps(mission_pair,ensure_ascii=False),flush=True)
            history_pair = evidence["history"][str(width)]
            compare_shifted_history(history_pair["baseline"],history_pair["candidate"])
            compare_translated_snapshot(history_pair["baseline"]["section"],history_pair["candidate"]["section"],shift)
            history_pair["raw_visual"] = compare_shifted_images(output/f"history-{width}-baseline.png",output/f"history-{width}-candidate.png")
            history_diff = compare_images(output/f"history-{width}-baseline-aligned.png",output/f"history-{width}-candidate-aligned.png")
            assert history_diff["changed_pixels_percent"] is not None and history_diff["changed_pixels_percent"] <= 1.0,(width,history_diff)
            history_pair["visual"] = history_diff
            print("HISTORY_LAYOUT",width,json.dumps(history_pair,ensure_ascii=False),flush=True)
            before,after = entries["baseline"],entries["candidate"]
            same_copy = re.sub(r"\s+"," ",before.pop("text")).strip() == re.sub(r"\s+"," ",after.pop("text")).strip()
            max_delta = max(abs(before[k][v]-after[k][v]) for k in keys for v in ("x","y","width","height"))
            diff = compare_images(output/f"hero-{width}-baseline.png",output/f"hero-{width}-candidate.png")
            entry = {"viewport":[width,height],"same_copy":same_copy,"max_geometry_delta_px":round(max_delta,4),
                     "visual":diff,"baseline":before,"candidate":after}
            evidence["hero"][str(width)] = entry
            assert same_copy, (width,entry)
            if width >= 768:
                assert max_delta <= 2,(width,entry)
                assert diff["changed_pixels_percent"] is not None and diff["changed_pixels_percent"] <= 1.0,(width,diff)
            else:
                assert after["mobileLayout"]["photo"]["width"] >= before["section"]["width"]-1, entry
            print("HERO_PARITY",width,json.dumps(entry,ensure_ascii=False),flush=True)
    finally:
        for server in servers.values():
            server.shutdown()
            server.server_close()
    return evidence


def compare_shifted_images(before,after):
    # A fractional vertical translation may change rounding by one raster row.
    # Compare the overlapping region at the best of the three possible offsets.
    with Image.open(before) as a, Image.open(after) as b:
        assert a.width == b.width and abs(a.height-b.height) <= 1,(a.size,b.size)
        a,b = a.convert("RGB"),b.convert("RGB")
        candidates=[]
        for dy in (-1,0,1):
            ay,by=max(dy,0),max(-dy,0)
            h=min(a.height-ay,b.height-by)
            diff=ImageChops.difference(a.crop((0,ay,a.width,ay+h)),b.crop((0,by,b.width,by+h)))
            mask=diff.convert("L").point(lambda x:255 if x>8 else 0)
            candidates.append((100*mask.histogram()[255]/(a.width*h),dy))
        fraction,dy=min(candidates)
        return {"changed_pixels_percent":round(fraction,4),"raster_offset_y":dy,
                "before":a.size,"after":b.size}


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
    def asset_hashes(root):
        return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in root.rglob("*") if p.is_file()
                and p.suffix.lower() in {".webp", ".png", ".jpg", ".jpeg", ".svg", ".pdf", ".gif", ".avif", ".ico"}}
    base_assets, candidate_assets = asset_hashes(args.before), asset_hashes(args.after)
    # The mobile redesign reuses all original assets byte-for-byte.
    logo_path = "akaratefelgueiras/port992-logo.webp"
    logo_hash = "89ed1eb681c890c6eefd14fd81393910e2880c2ea0714922e0a4aaa4530907e4"
    assert candidate_assets == base_assets and candidate_assets.get(logo_path) == logo_hash, "Unexpected asset changes or missing Port992 wordmark"
    evidence["preserved_assets"] = len(base_assets)
    evidence["port992_wordmark_sha256"] = logo_hash
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chrome, headless=True,
                                              args=["--disable-dev-shm-usage"])
        try:
            evidence["startup_preload"] = verify_hero_preload(browser, args.after.resolve())
            parity = verify_home_section_parity(browser, {"baseline": args.before.resolve(), "candidate": args.after.resolve()}, args.output)
            evidence["hero_parity"] = parity["hero"]
            evidence["mission_layout"] = parity["mission"]
            evidence["history_layout"] = parity["history"]
            evidence["schedule_layout"] = parity["schedule"]
            evidence["activities_layout"] = parity["activities"]
            evidence["partners_layout"] = parity["partners"]
            evidence["partners_motion"] = parity["partners_motion"]
            evidence["contact_layout"] = parity["contact"]
            evidence["footer_layout"] = parity["footer"]
            (args.output / "design-layout-check.json").write_text(json.dumps(evidence, indent=2) + "\n")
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
                # The Hero redesign changes layout, never institutional copy.
                assert not evidence[profile]["visible_copy_changed_sections"], evidence[profile]
                normalize = lambda value: re.sub(r"\s+", " ", value).strip()
                assert "+351 912 391 417" not in normalize(" ".join(new_text)), profile
                assert "+351 913 925 934" in normalize(new_text[-1]), profile
                old_rects, new_rects = base["sectionRects"], candidate["sectionRects"]
                deltas = {}
                shift = new_rects["home"]["height"] - old_rects["home"]["height"] if profile == "mobile" else 0
                for name in SECTIONS:
                    a, b = old_rects[name], new_rects[name]
                    if name == "home" and profile == "mobile":
                        assert abs(a["x"]-b["x"]) <= 1 and abs(a["width"]-b["width"]) <= 1 and abs(a["y"]-b["y"]) <= 1, (a,b)
                    else:
                        compare_translated_snapshot(a,b,shift)
                    deltas[name] = max(abs(a["x"] - b["x"]), abs(a["width"] - b["width"]),
                                       abs(a["height"] - b["height"]), abs(a["y"] - b["y"]))
                evidence[profile]["expected_downstream_shift_px"] = shift
                evidence[profile]["section_geometry_delta_px"] = deltas
                print(profile, json.dumps(evidence[profile], ensure_ascii=False), flush=True)

        finally:
            browser.close()
    (args.output / "design-check.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()

