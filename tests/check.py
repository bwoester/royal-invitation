"""Browser checks for the example album served from dist/."""
import json
import sys
import subprocess
import wave
from pathlib import Path
from shutil import copy, copytree, which
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

from fixture import EXAMPLE, Fixture, ROOT, wait_until
from sound import check_sound

# Avoid printing URLs from Playwright exceptions (including their fragments).
def report_failure(kind, error, traceback):
    while traceback:
        frame = traceback.tb_frame
        if frame.f_code.co_filename in (__file__, str(ROOT / "tests/fixture.py"), str(ROOT / "tests/sound.py")):
            print(frame.f_code.co_name, traceback.tb_lineno, file=sys.stderr)
        traceback = traceback.tb_next
    print(kind.__name__, file=sys.stderr)


sys.excepthook = report_failure


def check(page, width, height, reduced):
    tag = f"{width}x{height}" + ("-still" if reduced else "")
    page.set_viewport_size(dict(width=width, height=height))
    fixture.open(page)
    page.wait_for_selector("h1")
    page.evaluate("document.fonts.ready")
    page.set_default_timeout(5000)

    def click(selector):
        page.locator(".sheet:not([inert]) " + selector).tap()

    def capture(name):
        page.evaluate("Promise.all(Array.from(document.images, img => img.decode()))")
        expect(page.locator(".previous")).to_have_count(0)
        page.wait_for_timeout(50 if reduced else 600)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        page.screenshot(path=OUT / f"{tag}-{name}.png", full_page=True)

    def resize_and_tap(selector):
        page.set_viewport_size(dict(width=728, height=360))
        target = page.locator(selector)
        # Measure the actual touch area after the map and page unfold.
        target.evaluate("""el => Promise.all(document.getAnimations()
            .filter(a => ['turn','unfold'].includes(a.animationName))
            .map(a => a.finished))""")
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        assert min(box["width"], box["height"]) >= 44
        click(selector)
        page.set_viewport_size(dict(width=width, height=height))

    capture("cover")
    if width <= 412:
        assert page.evaluate("document.documentElement.scrollHeight <= innerHeight")
        expect(page.locator(".primary")).to_be_in_viewport(ratio=1)
    has_audio = any((fixture.public / "audio").glob("*.*"))
    if not has_audio:
        expect(page.locator(".sound")).to_have_count(0)
    click(".primary")
    capture("envelope")
    seal = page.get_by_role("button", name="Siegel öffnen")
    box = seal.bounding_box()
    assert 44 <= box["width"] <= width * 0.25
    for target in [".prompt", ".tl", ".flap"]:
        bounds = page.locator(target).bounding_box()
        page.touchscreen.tap(bounds["x"] + bounds["width"]/2, bounds["y"] + bounds["height"]/2)
        expect(seal).to_be_visible()
    # Inside the square bounding box but outside the round wax.
    page.touchscreen.tap(box["x"] + 3, box["y"] + 3)
    expect(seal).to_be_visible()
    page.locator("h1").focus()
    page.keyboard.press("Tab")
    expect(seal).to_be_focused()
    assert seal.evaluate("el => getComputedStyle(el).outlineStyle == 'solid'")
    for _ in range(2):
        page.touchscreen.tap(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
    if not reduced:
        assert page.evaluate("document.getAnimations().some(a => a.animationName === 'lift-wax')")
        assert not page.evaluate("document.getAnimations().some(a => a.animationName === 'turn')")
    capture("couple")
    expect(page.locator(".counter")).to_have_text("1 / 2")
    assert page.locator("img").evaluate("i => i.src.startsWith('data:image/')")
    click(".back")
    expect(page.locator(".reverse")).to_be_visible()
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    expect(page.locator(".previous")).to_have_count(0)
    click(".primary")
    page.reload()
    expect(page.locator(".memories")).to_be_visible()
    assert page.evaluate("location.hash.length === 44")
    capture("family")
    expect(page.locator(".story")).to_contain_text("Thronfolger")
    click(".back")
    expect(page.locator(".story")).to_contain_text("See")
    click(".primary")
    expect(page.locator(".counter")).to_have_text("2 / 2")
    page.evaluate("""() => {
        window.timing = {}
        for (const type of ['animationstart', 'animationend']) {
            document.addEventListener(type, event => {
                const key = event.animationName + (type === 'animationstart' ? 'Start' : 'End')
                timing[key] ??= performance.now()
            })
        }
    }""")
    click(".primary")
    paths = page.locator(".signature path")
    expect(page.locator(".signature")).to_have_text("Dein Lieblingsfuchs")
    if reduced:
        assert paths.first.evaluate("p => !p.getAnimations().length")
    else:
        expect(page.locator(".previous")).to_have_count(0)
        assert paths.first.evaluate("p => getComputedStyle(p).strokeDashoffset") == "1px"
        # A long letter can put the signature below the fold.
        if paths.first.evaluate("p => p.ownerSVGElement.getBoundingClientRect().bottom > innerHeight"):
            page.locator(".signature").scroll_into_view_if_needed()
            page.evaluate("timing.visible = performance.now()")
        page.wait_for_timeout(3000)
        assert paths.first.evaluate("p => getComputedStyle(p).strokeDashoffset") == "1px"
        wait_until(page, "parseFloat(getComputedStyle(document.querySelector('.signature path')).strokeDashoffset) < 0.00001")
        assert paths.last.evaluate("p => getComputedStyle(p).strokeDashoffset") == "1px"
        capture("writing")
        page.evaluate("Promise.all(document.getAnimations().map(a => a.finished))")
    if not reduced:
        wait_until(page, "!!timing.writeStart")
        delay = page.evaluate("timing.writeStart - (timing.visible ?? timing.shadeEnd)")
        assert 3500 < delay < 4500
        print(tag, "signature delay in view:", round(delay), "ms")
    capture("letter")
    click(".primary")
    capture("fold")
    click(".fold")
    pen = page.locator(".pen")
    assert pen.get_attribute("d") == page.locator("path[mask]").get_attribute("d")
    if not reduced:
        assert not page.evaluate("document.getAnimations().some(a => a.animationName === 'turn')")
        assert page.evaluate("document.getAnimations().filter(a => a.animationName === 'crease').length") == 2
        assert pen.evaluate("p => getComputedStyle(p).strokeDashoffset") == "1px"
        page.evaluate("Promise.all(document.getAnimations().map(a => a.finished))")
    assert pen.evaluate("p => getComputedStyle(p).strokeDashoffset") == "0px"
    if not reduced:
        wait_until(page, "!!timing.routeEnd")
        timing = page.evaluate("timing")
        assert timing["routeStart"] >= timing["unfoldEnd"]
        print(tag, "unfold and route:", round(timing["unfoldEnd"] - timing["unfoldStart"]),
              round(timing["routeEnd"] - timing["routeStart"]), "ms")
    capture("map")
    page.get_by_text("Tipp", exact=True).tap()
    expect(page.get_by_role("status")).to_contain_text("See")
    page.get_by_text("Überspringen").tap()
    expect(page.locator(".ticket")).to_have_count(2)
    expect(page.locator(".previous")).to_have_count(0)
    page.go_back()
    resize_and_tap(".swan")
    expect(page.locator(".ticket")).to_have_count(2)
    assert "Hotel" not in page.locator("body").inner_text()
    key = page.locator(".key")
    box = key.bounding_box()
    assert min(box["height"], box["width"]) >= 44
    assert key.evaluate("el => getComputedStyle(el,'::after').opacity") == ("1" if reduced else "0")
    capture("tickets")
    if not reduced:
        wait_until(page, "getComputedStyle(document.querySelector('.key'),'::after').opacity > .85")
        page.screenshot(path=OUT / f"{tag}-spark.png", full_page=True)
    page.keyboard.press("Tab")
    expect(key).to_be_focused()
    assert key.evaluate("el => getComputedStyle(el).outlineStyle == 'solid'")
    page.screenshot(path=OUT / f"{tag}-focus.png", full_page=True)
    page.keyboard.press("Enter")
    expect(page.locator(".photo")).to_be_visible()
    click(".back")
    expect(key).to_be_visible()
    expect(page.locator(".previous")).to_have_count(0)
    resize_and_tap(".key")
    expect(page.locator(".photo .caption")).to_contain_text("Zahnbürste")
    capture("encore")
    click(".primary")
    capture("end")
    expect(page.locator(".notice")).to_contain_text("Jeder")
    assert page.evaluate("!localStorage.length && !sessionStorage.length")
    assert page.evaluate("Array.from(document.images).every(i => i.src.startsWith('data:image/'))")
    page.evaluate("() => { navigator.share = async ({url}) => window.shared = url }")
    click(".share")
    assert page.evaluate("window.shared === location.href && location.hash.length === 44")
    page.evaluate("() => { navigator.share = undefined; navigator.clipboard.writeText = async url => window.copied = url }")
    click(".share")
    assert page.evaluate("window.copied === location.href && location.hash.length === 44")
    page.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error() } }")
    click(".share")
    assert page.locator("input").evaluate("el => el.value === location.href")
    click(".end .link")
    expect(page.locator(".cover")).to_be_visible()
    print(tag, "OK")


def long_letter(page):
    scenes = json.loads((EXAMPLE / "story.json").read_text())
    scenes[2]["text"] *= 4
    fixture.open(page, scenes)
    for _ in range(4):
        page.keyboard.press("ArrowRight")
    svg = page.locator(".signature svg")
    expect(svg).to_have_count(1)
    expect(page.locator(".previous")).to_have_count(0)
    assert svg.evaluate("s => s.getBoundingClientRect().top > innerHeight")
    page.wait_for_timeout(5100)
    first = page.locator(".signature path").first
    assert first.evaluate("p => getComputedStyle(p).strokeDashoffset === '1px'")
    svg.scroll_into_view_if_needed()
    page.wait_for_timeout(3000)
    assert first.evaluate("p => getComputedStyle(p).strokeDashoffset === '1px'")
    wait_until(page, "parseFloat(getComputedStyle(document.querySelector('.signature path')).strokeDashoffset) < 0.00001")
    page.close()
    print("long letter visibility OK")


def interruptions(page):
    fixture.open(page)
    page.evaluate("document.fonts.ready")
    for _ in range(4):
        page.keyboard.press("ArrowRight")
    expect(page.locator(".sheet:not([inert]) .letter")).to_be_visible()
    # Leave during the reading delay, then reverse while still turning.
    page.wait_for_timeout(1100)
    page.keyboard.press("ArrowRight")
    expect(page.locator(".leaving .letter")).to_have_count(1)
    page.keyboard.press("ArrowLeft")
    expect(page.locator(".returning .letter")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(page.locator(".previous")).to_have_count(0)
    assert page.locator(".signature").count() == 1
    assert page.locator(".signature path").first.evaluate(
        "p => p.getAnimations().length === 1 && getComputedStyle(p).strokeDashoffset === '1px'")
    # Cancel an in-flight turn without waiting for animationend.
    page.keyboard.press("ArrowRight")
    page.emulate_media(reduced_motion="reduce")
    expect(page.locator(".previous")).to_have_count(0)
    page.keyboard.press("ArrowLeft")
    expect(page.locator(".letter")).to_be_visible()
    assert page.locator(".signature path").evaluate_all(
        "paths => paths.every(p => getComputedStyle(p).strokeDashoffset === '0px')")
    assert not page.evaluate("document.getAnimations().length")
    page.close()
    print("rapid turns and motion preference change OK")


def variants(page):
    scenes = json.loads((EXAMPLE / "story.json").read_text())
    photos = scenes[1]["photos"]
    photos[0]["image"]["file"] = "map.webp"
    photos[1]["image"]["file"] = "hotel.webp"
    photos[0]["text"] *= 12
    photos[1]["text"] = "Ja!"
    photos.append(photos[1])
    scenes[2], scenes[1] = scenes[1], scenes[2]
    scenes[1]["text"] *= 5
    scenes[1]["signature"] = "Dein kleiner Winterbote"
    del scenes[3]["object"], scenes[3]["route"], scenes[4]["object"]
    fixture.open(page, scenes)
    page.wait_for_selector("h1")

    def forward():
        page.keyboard.press("ArrowRight")

    forward()
    expect(page.locator(".letter")).to_be_visible()
    expect(page.locator(".signature")).to_have_text("Dein kleiner Winterbote")
    expect(page.locator(".signature svg")).to_have_count(0)
    assert page.evaluate("document.body.scrollHeight > innerHeight * 2")
    forward()
    forward()
    for i in range(3):
        image = page.locator(".illustration")
        image.evaluate("img => img.decode()")
        assert image.evaluate("img => Math.abs(img.width/img.height - img.naturalWidth/img.naturalHeight) < 0.02")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if i == 0:
            assert page.evaluate("document.body.scrollHeight > innerHeight * 2")
        forward()
    expect(page.locator(".fold")).to_be_visible()
    forward()
    expect(page.locator(".pen")).to_have_count(0)
    forward()
    expect(page.locator(".tickets .primary")).to_be_visible()
    forward()
    expect(page.locator(".photo")).to_be_visible()
    print("variants OK")


def swipe(page, dx, dy=0):
    # Dispatch browser-level touches so default vertical panning is exercised.
    client = page.context.new_cdp_session(page)
    box = page.locator(".memories .illustration").bounding_box()
    for i in range(9):
        x = box["x"] + box["width"] / 2 + dx * (i / 8 - 0.5)
        y = box["y"] + box["height"] / 2 + dy * (i / 8 - 0.5)
        client.send("Input.dispatchTouchEvent", {
            "type": "touchMove" if i else "touchStart",
            "touchPoints": [{"x": x, "y": y}],
        })
    # Stop moving before lifting the finger to avoid a momentum fling.
    page.wait_for_timeout(160)
    client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    client.detach()
    # Let Chromium finish its gesture before the next simulated tap.
    page.wait_for_timeout(400)


def memories(page, count):
    scenes = json.loads((EXAMPLE / "story.json").read_text())
    photos = scenes[1]["photos"]
    scenes[1]["photos"] = (photos * count)[:count]
    fixture.open(page, scenes)
    page.locator(".primary").tap()
    page.locator(".reverse").tap()

    def opened(number):
        expect(page.locator(".counter")).to_have_text(f"{number} / {count}")
        expect(page.locator(".story")).to_be_visible()
        expect(page.locator(".reverse")).to_have_count(0)
        page.locator(".illustration").evaluate("img => img.decode()")

    opened(1)
    swipe(page, 110)
    opened(1)
    if count > 1:
        swipe(page, 4, -120)
        wait_until(page, "scrollY > 0")
        opened(1)
        page.evaluate("window.scrollTo(0,0)")
        swipe(page, -110)
        opened(2)
        swipe(page, 110)
        opened(1)
        for n in range(2, count + 1):
            page.locator(".primary").tap()
            opened(n)
    swipe(page, -110)
    opened(count)
    page.locator(".primary").evaluate("el => el.scrollIntoView({block:'center'})")
    page.wait_for_timeout(350)
    page.locator(".primary").tap()
    expect(page.locator(".letter")).to_be_visible()
    for n in range(count, 0, -1):
        page.go_back()
        opened(n)
    print(count, "photos OK")


def audio(page):
    # Use a separate build with silent WAVs. Nothing gets added to site/.
    with TemporaryDirectory() as folder:
        project = Path(folder)
        copy(ROOT / "build.sh", project)
        copytree(fixture.site, project / "site", ignore=lambda path, names: ["audio"])
        media = project / "site/audio"
        media.mkdir(exist_ok=True)
        for cue in ("music", "page", "key", "seal"):
            with wave.open(str(media / f"{cue}.wav"), "wb") as track:
                track.setparams((1, 2, 8000, 0, "NONE", "NONE"))
                track.writeframes(bytes(16000))
        subprocess.run(["sh", "build.sh"], cwd=project, check=True)
        build = project / "dist/royal-invitation"
        page.route("**/audio.js", lambda route: route.fulfill(path=build / "audio.js"))
        page.route("**/audio/*.wav", lambda route: route.fulfill(path=build / "audio" / route.request.url.split("/")[-1]))
        page.add_init_script(path=ROOT / "tests/listen.js")
        files = []
        page.on("request", lambda r: files.append(r.url) if "/audio/" in r.url else None)
        fixture.open(page)
        page.evaluate("document.fonts.ready")
        toggle = page.locator(".sound")
        wait_until(page, "decoded.length === 4 && played.some(a => a.loop)")
        assert len(files) == 4
        page.locator(".primary").tap()
        for selector, cue in [(".reverse", "seal"), (".primary", "page"), (".key", "key")]:
            if cue == "page":
                page.keyboard.press("ArrowRight")  # second photo, no page turn
                assert page.evaluate("played.length === 3")
            if cue == "key":
                for _ in range(3):
                    page.keyboard.press("ArrowRight")
            page.locator(selector).tap()
            wait_until(page, "cue => played.some(a => a.buffer.file === cue + '.wav')", arg=cue)
        toggle.tap()
        wait_until(page, "played[0].context.state === 'suspended' && played.slice(1).every(a => a.stopped)")
        page.locator(".primary").tap()
        expect(page.locator(".end")).to_be_visible()
        wait_until(page, "played[0].context.state === 'suspended' && played.slice(1).every(a => a.stopped)")
        print("audio OK")


with TemporaryDirectory() as folder, sync_playwright() as pw:
    fixture = Fixture(Path(folder))
    fixture.prepare()
    OUT = Path(folder) / "screenshots"
    OUT.mkdir()
    browser = pw.chromium.launch(executable_path=which("chromium"),
                                 args=["--autoplay-policy=no-user-gesture-required"])

    def new_page(width, height, reduced=True):
        page = browser.new_page(viewport=dict(width=width, height=height), is_mobile=width < 525,
                                has_touch=True, reduced_motion="reduce" if reduced else "no-preference")
        page.set_default_timeout(6000)
        fixture.watch(page)
        return page

    fixture.locked(new_page)
    long_letter(new_page(360, 700, False))
    interruptions(new_page(412, 820, False))
    audio(new_page(412, 820))
    for width, height in [(360, 700), (412, 820)]:
        for count in (1, 7):
            page = new_page(width, height)
            memories(page, count)
            page.close()
        page = new_page(width, height)
        fixture.open(page)
        page.evaluate("document.fonts.ready")
        page.wait_for_selector(".cover")
        page.locator(".cover .caption").evaluate("el => el.style.fontSize = '15.6cqw'")
        assert page.evaluate("document.documentElement.scrollHeight > innerHeight")
        page.locator(".primary").tap()
        expect(page.locator(".reverse")).to_be_visible()
        page.close()

    variants(new_page(360, 640))
    for width, height, reduced in [(360, 700, True), (412, 820, True), (1366, 900, True),
                                    (360, 700, False), (412, 820, False)]:
        page = new_page(width, height, reduced)
        check(page, width, height, reduced)
        page.close()
    check_sound(browser)
    browser.close()
    fixture.server.shutdown()
    fixture.server.server_close()
    if fixture.errors:
        print('Unexpected events:', set(fixture.errors))
    assert not fixture.errors
    print("Network and console checks OK")
