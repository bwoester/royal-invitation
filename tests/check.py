"""Browser checks for the example album served from dist/."""
import json
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright, expect

URL = "http://127.0.0.1:3000/royal-invitation/#beispiel"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "screenshots"
OUT.mkdir(exist_ok=True)


def check(page, width, height):
    page.set_viewport_size(dict(width=width, height=height))
    page.goto(URL)
    page.wait_for_selector("h1")
    page.evaluate("document.fonts.ready")
    page.set_default_timeout(5000)

    def click(selector):
        page.locator(selector).tap()

    def capture(name):
        page.evaluate("Promise.all(Array.from(document.images, img => img.decode()))")
        page.wait_for_timeout(600 if width == 412 else 50)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        page.screenshot(path=OUT / f"{width}-{name}.png", full_page=True)

    def resize_and_tap(selector):
        page.set_viewport_size(dict(width=728, height=360))
        target = page.locator(selector)
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        assert min(box["width"], box["height"]) >= 44
        click(selector)
        page.set_viewport_size(dict(width=width, height=height))

    capture("cover")
    click(".primary")
    capture("envelope")
    click(".reverse")
    capture("couple")
    click(".back")
    expect(page.locator(".reverse")).to_be_visible()
    page.keyboard.press("ArrowRight")
    click(".primary")
    click(".reverse")
    capture("family")
    click(".primary")
    if width == 412:
        page.wait_for_timeout(2400)
    capture("letter")
    click(".primary")
    capture("fold")
    click(".fold")
    if width == 412:
        page.wait_for_timeout(2300)
    capture("map")
    page.get_by_text("Tipp", exact=True).tap()
    expect(page.get_by_role("status")).to_contain_text("See")
    page.get_by_text("Überspringen").tap()
    expect(page.locator(".ticket")).to_have_count(2)
    page.go_back()
    resize_and_tap(".swan")
    expect(page.locator(".ticket")).to_have_count(2)
    assert "Hotel" not in page.locator("body").inner_text()
    if width == 412:
        page.wait_for_timeout(2050)
    capture("tickets")
    resize_and_tap(".key")
    expect(page.locator(".caption")).to_contain_text("Zahnbürste")
    capture("encore")
    click(".primary")
    capture("end")
    page.evaluate("() => { navigator.share = async ({url}) => window.shared = url }")
    click(".share")
    assert page.evaluate("window.shared") == URL
    page.evaluate("() => { navigator.share = undefined; navigator.clipboard.writeText = async url => window.copied = url }")
    click(".share")
    assert page.evaluate("window.copied") == URL
    page.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error() } }")
    click(".share")
    expect(page.locator("input")).to_have_value(URL)
    click(".end .link")
    expect(page.locator(".cover")).to_be_visible()
    print(width, "OK")


def variants(page):
    scenes = json.loads((ROOT / "site/story.json").read_text())
    photos = scenes[1]["photos"]
    photos[0]["image"]["file"] = "map.webp"
    photos[1]["image"]["file"] = "hotel.webp"
    photos[0]["text"] *= 12
    photos[1]["text"] = "Ja!"
    photos.append(photos[1])
    scenes[2], scenes[1] = scenes[1], scenes[2]
    scenes[1]["text"] *= 5
    del scenes[3]["object"], scenes[4]["object"]
    page.route("**/story.json", lambda route: route.fulfill(json=scenes))
    page.goto(URL)
    page.wait_for_selector("h1")

    def forward():
        page.keyboard.press("ArrowRight")

    forward()
    expect(page.locator(".letter")).to_be_visible()
    assert page.evaluate("document.body.scrollHeight > innerHeight * 2")
    forward()
    for i in range(3):
        forward()
        image = page.locator(".illustration")
        image.evaluate("img => img.decode()")
        assert image.evaluate("img => Math.abs(img.width/img.height - img.naturalWidth/img.naturalHeight) < 0.02")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if i == 0:
            assert page.evaluate("document.body.scrollHeight > innerHeight * 2")
        forward()
    expect(page.locator(".fold")).to_be_visible()
    forward()
    forward()
    expect(page.locator(".tickets .primary")).to_be_visible()
    forward()
    expect(page.locator(".photo")).to_be_visible()
    print("variants OK")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    errors = []
    for width, height in [(360, 800), (412, 915), (1366, 900)]:
        page = browser.new_page(has_touch=True, reduced_motion="no-preference" if width == 412 else "reduce")
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        check(page, width, height)
        page.close()
    variants(browser.new_page(viewport=dict(width=360, height=640), reduced_motion="reduce"))
    assert not errors, errors
    browser.close()
