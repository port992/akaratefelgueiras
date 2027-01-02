#!/usr/bin/env python3
"""Exercise the multi-slide Hero in an isolated Release, never in production."""
import argparse
import json
from pathlib import Path
import shutil
from urllib.parse import urlsplit


def prepare(root):
    # This is an isolated git archive. Copy existing images to test-only URLs
    # so requests from other page components cannot hide eager slide loading.
    assets = root / "wwwroot/akaratefelgueiras"
    shutil.copyfile(assets / "91fe4618ee42ca7c857aa17245af8834.webp",
                    assets / "hero-slider-fixture-2.webp")
    # A separate URL for the mobile source verifies picture selection without
    # adding any production asset or depending on the browser cache.
    shutil.copyfile(assets / "91fe4618ee42ca7c857aa17245af8834.webp",
                    assets / "hero-slider-fixture-2-mobile.webp")
    shutil.copyfile(assets / "79717934caf58111364b93f4960bff72.webp",
                    assets / "hero-slider-fixture-3.webp")
    (root / "Components/Home/HeroSliderFixtureContent.cs").write_text('''namespace AKarateFelgueiras.Components.Home;

internal static class HeroSliderFixtureContent
{
    internal static IReadOnlyList<HeroSlide> Slides { get; } = new HeroSlide[]
    {
        HeroContent.Slides[0],
        new("akaratefelgueiras/hero-slider-fixture-2.webp", "Fotografia de teste 2", 820, 615,
            MobileSourceSet: "akaratefelgueiras/hero-slider-fixture-2-mobile.webp"),
        new("akaratefelgueiras/hero-slider-fixture-3.webp", "Fotografia de teste 3", 1200, 801)
    };
}
''')
    page = root / "Pages/CustomPage.razor"
    text = page.read_text()
    assert text.count("<HeroSection />") == 1
    page.write_text(text.replace("<HeroSection />", '<HeroSection Slides="HeroSliderFixtureContent.Slides" />'))


def validate(root, chrome, output):
    # Load these dependencies only for the browser test, not fixture preparation.
    from playwright.sync_api import sync_playwright, expect
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location("design", Path(__file__).with_name("check-design-foundations.py"))
    design = module_from_spec(spec)
    spec.loader.exec_module(design)
    output.mkdir(parents=True, exist_ok=True)
    evidence = {}
    server = design.serve(root)
    origin = f"http://127.0.0.1:{server.server_port}"
    paths = {i: f"/akaratefelgueiras/hero-slider-fixture-{i}.webp" for i in (2, 3)}
    mobile_path = "/akaratefelgueiras/hero-slider-fixture-2-mobile.webp"
    tracked_paths = {*paths.values(), mobile_path}
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=chrome, headless=True,
                                                  args=["--disable-dev-shm-usage"])
            try:
                for width, height in ((320, 780), (412, 823), (767, 900), (768, 900), (900, 1000), (1350, 940), (1600, 1000)):
                    second_path = mobile_path if width < 768 else paths[2]
                    context = browser.new_context(viewport={"width": width, "height": height},
                                                  device_scale_factor=1, reduced_motion="reduce",
                                                  locale="pt-PT")
                    try:
                        context.route("**/*", lambda route: route.continue_()
                                      if route.request.url.startswith(origin + "/")
                                      or urlsplit(route.request.url).scheme in ("data", "blob") else route.abort())
                        page = context.new_page()
                        errors, requests = [], []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        page.on("request", lambda r: requests.append(urlsplit(r.url).path)
                                if urlsplit(r.url).path in tracked_paths else None)
                        page.goto(origin + "/", wait_until="domcontentloaded")
                        hero = page.locator("#home")
                        hero.wait_for(state="visible", timeout=60000)
                        previous = hero.get_by_role("button", name="Imagem anterior")
                        following = hero.get_by_role("button", name="Imagem seguinte")
                        status = hero.get_by_role("status")
                        image = hero.locator(".hero-image")
                        controls = hero.locator(".hero-slider-controls")
                        expect(previous).to_be_visible()
                        expect(following).to_be_visible()
                        expect(status).to_have_text("Imagem 1 de 3")
                        expect(image).to_have_count(1)
                        expect(image).to_have_attribute("fetchpriority", "high")
                        image.evaluate("async e => await e.decode()")
                        assert not requests, (width, requests)
                        # A full-width mobile photograph may put navigation below
                        # the fold. Verify hit-testing after normal scrolling.
                        controls.scroll_into_view_if_needed()
                        start = hero.evaluate("""e => {
                          const rect = q => {
                            const r = e.querySelector(q).getBoundingClientRect();
                            return {x:r.x+window.scrollX,y:r.y+window.scrollY,width:r.width,height:r.height};
                          };
                          const b = e.getBoundingClientRect();
                          const c = e.querySelector('.hero-slider-controls').getBoundingClientRect();
                          const overlaps = q => {
                            const r = e.querySelector(q).getBoundingClientRect();
                            return c.left < r.right && c.right > r.left && c.top < r.bottom && c.bottom > r.top;
                          };
                          return {
                            rects: [rect('.hero-photo-frame'), rect('.hero-image'), rect('h1'), rect('.hero-subtitle')],
                            section: {x:b.x+window.scrollX,y:b.y+window.scrollY,width:b.width,height:b.height},
                            controls: {x:c.x,y:c.y,width:c.width,height:c.height},
                            contained: c.left >= b.left && c.right <= b.right && c.top >= b.top && c.bottom <= b.bottom,
                            overlapsText: overlaps('h1') || overlaps('.hero-subtitle'),
                            overlapsLogo: overlaps('.hero-logo'),
                            horizontalOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth
                          };
                        }""")
                        assert start["contained"] and not start["overlapsText"] and not start["horizontalOverflow"], (width, start)
                        if width < 768:
                            assert not start["overlapsLogo"], (width, start)
                        for button in (previous, following):
                            assert button.evaluate("""e => {
                              const r=e.getBoundingClientRect();
                              const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
                              return r.width>=44 && r.height>=44 && (hit===e || e.contains(hit));
                            }"""), (width, "Control clipped or covered")
                        # Native keyboard controls keep focus across slide changes.
                        previous.focus()
                        page.keyboard.press("Tab")
                        expect(following).to_be_focused()
                        page.keyboard.press("Enter")
                        expect(status).to_have_text("Imagem 2 de 3")
                        expect(following).to_be_focused()
                        expect(image).to_have_attribute("alt", "Fotografia de teste 2")
                        expect(hero.locator("picture source")).to_have_count(1)
                        expect(image).to_have_attribute("fetchpriority", "auto")
                        assert image.evaluate("async e=>{await e.decode();return new URL(e.currentSrc).pathname;}") == second_path
                        assert requests == [second_path], (width, requests)
                        # Third slide loads only on its own activation.
                        following.click()
                        expect(status).to_have_text("Imagem 3 de 3")
                        assert image.evaluate("async e=>{await e.decode();return new URL(e.currentSrc).pathname;}") == paths[3]
                        assert requests == [second_path, paths[3]], (width, requests)
                        # Check wrap-around in both directions and the return to the original.
                        following.click()
                        expect(status).to_have_text("Imagem 1 de 3")
                        expect(image).to_have_attribute("fetchpriority", "high")
                        expect(image).to_have_attribute("alt", "Imagem Dojo Escola Secundária de Felgueiras")
                        previous.click()
                        expect(status).to_have_text("Imagem 3 de 3")
                        previous.click()
                        expect(status).to_have_text("Imagem 2 de 3")
                        image.evaluate("async e=>await e.decode()")
                        final = hero.evaluate("""e => {
                          const rect = q => {
                            const r = e.querySelector(q).getBoundingClientRect();
                            return {x:r.x+window.scrollX,y:r.y+window.scrollY,width:r.width,height:r.height};
                          };
                          const r=e.getBoundingClientRect();
                          return {rects:[rect('.hero-photo-frame'),rect('.hero-image'),rect('h1'),rect('.hero-subtitle')],
                                  section:{x:r.x+window.scrollX,y:r.y+window.scrollY,width:r.width,height:r.height}};
                        }""")
                        assert start["rects"] == final["rects"] and start["section"] == final["section"], (width, start, final)
                        expect(image).to_have_count(1)
                        assert not errors, (width, errors)
                        hero.screenshot(path=str(output / f"hero-slider-{width}-fixture.png"), animations="disabled")
                        evidence[str(width)] = {"viewport": [width, height], "geometry": start,
                                                "keyboard": True, "wrap_around": True,
                                                "initial_other_slide_requests": 0, "on_demand": True,
                                                "second_slide_source": second_path,
                                                "image_count": 1}
                        print("HERO_SLIDER", width, json.dumps(evidence[str(width)]), flush=True)
                    finally:
                        context.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
    (output / "hero-slider-check.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", type=Path)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--chrome")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.prepare)
    else:
        if not (args.root and args.chrome and args.output):
            parser.error("--root, --chrome and --output are required for browser validation")
        validate(args.root.resolve(), args.chrome, args.output)

