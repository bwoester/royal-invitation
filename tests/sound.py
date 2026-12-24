"""Opt-in and playback checks on a second, exclusively fictional build."""
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from playwright.sync_api import expect

from fixture import Fixture, ROOT, wait_until


def playback(fixture, page, mobile):
    requests = []
    page.on("request", lambda r: requests.append(r.url) if "/audio/" in r.url else None)
    fixture.watch(page)
    page.add_init_script(path=ROOT / "tests/listen.js")
    fixture.open(page)
    toggle = page.get_by_role("button", name="Ton", exact=True)
    expect(toggle).to_have_attribute("aria-pressed", "false")
    page.keyboard.press("ArrowRight")
    assert not requests
    if mobile:
        toggle.tap()
    else:
        toggle.press("Space")
    wait_until(page, "decoded.length === 5 && played.length === 1 && audible()")
    expect(toggle).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("""() => {
      const song = played[0]
      return song.loop && song.buffer.duration >= 60 &&
        [0, 1].every(c => {
          const samples = song.buffer.getChannelData(c)
          return Math.abs(samples.at(-1) - samples[0]) < 0.005
        })
    }""")

    def forward():
        page.keyboard.press("ArrowRight")

    def cues():
        return page.evaluate("played.map(a => a.buffer.file.split('.')[0])")

    forward()  # seal
    forward()  # photo
    page.go_back()
    forward()
    assert cues() == ["music", "seal"]
    assert page.evaluate("played.at(-1).stopped")
    forward()  # letter
    wait_until(page, "played[0].output.gain.value < .16")
    forward()  # map
    forward()  # fold
    page.locator(".sheet:first-child .link").first.evaluate("button => button.click()")
    assert cues() == ["music", "seal", "page", "page", "fold"]
    page.go_back()  # close map, no turn
    assert page.evaluate("played.at(-1).stopped")
    page.go_forward()
    forward()  # swan
    forward()  # key
    page.keyboard.press("ArrowLeft")
    wait_until(page, "history.state.index === 4")
    assert cues()[5:] == ["fold", "page", "key", "page"]
    assert page.evaluate("played.slice(1, -1).every(a => a.stopped)")

    # Headless Chromium keeps even background tabs visible.
    page.evaluate("""() => {
      window.visibility = hidden => {
        Object.defineProperty(document, 'hidden', {configurable: true, value: hidden})
        document.dispatchEvent(new Event('visibilitychange'))
      }
      visibility(true)
    }""")
    wait_until(page, "meter.context.state === 'suspended' && played.at(-1).stopped")
    forward()
    page.evaluate("visibility(false)")
    wait_until(page, "meter.context.state === 'running' && audible()")
    wait_until(page, "played[0].output.gain.value > .30")
    assert len(cues()) == 9
    forward()
    toggle.press("Enter")
    wait_until(page, "meter.context.state === 'suspended' && played.at(-1).stopped")
    page.evaluate("visibility(true); visibility(false)")
    page.go_back()
    assert page.evaluate("meter.context.state === 'suspended' && played.length === 10")
    assert len(requests) == len(set(requests)) == 5
    page.close()


def delayed(fixture, page):
    # Finish downloads only after moving on and switching off.
    page.add_init_script("""const fetchFile = window.fetch
      const gate = new Promise(resolve => window.release = resolve)
      window.fetch = async (...args) => {
        const response = await fetchFile(...args)
        if (response.url.includes('/audio/')) await gate
        return response
      }""")
    page.add_init_script(path=ROOT / "tests/listen.js")
    fixture.open(page)
    toggle = page.locator(".sound")
    with page.expect_request("**/audio/seal.mp3"):
        toggle.click()
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    toggle.click()
    page.evaluate("release()")
    wait_until(page, "decoded.length === 5")
    assert page.evaluate("played.length === 0")
    toggle.click()
    wait_until(page, "played.length === 1 && played[0].loop && audible()")
    page.evaluate("document.querySelector('.sound').click(); document.querySelector('.sound').click()")
    wait_until(page, "meter.context.state === 'running'")
    assert page.evaluate("played.length === 1")
    page.close()


def failures(fixture, page):
    page.add_init_script(path=ROOT / "tests/listen.js")
    page.add_init_script("""const resume = AudioContext.prototype.resume
      AudioContext.prototype.resume = function () {
        AudioContext.prototype.resume = resume
        return Promise.reject(new Error('blocked'))
      }""")
    page.route("**/audio/page.mp3", lambda route: route.fulfill(status=404))
    page.route("**/audio/seal.mp3", lambda route: route.fulfill(body="invalid"))
    fixture.open(page)
    toggle = page.locator(".sound")
    toggle.click()
    expect(toggle).to_have_attribute("aria-pressed", "false")
    page.keyboard.press("ArrowRight")
    toggle.click()
    wait_until(page, "decoded.length === 3 && audible()")
    for _ in range(8):
        page.keyboard.press("ArrowRight")
    expect(page.locator(".end")).to_be_visible()
    assert page.evaluate("played.map(a => a.buffer.file)") == ["music.mp3", "fold.mp3", "key.mp3"]
    page.close()


def check_sound(browser):
    with TemporaryDirectory() as folder:
        fixture = Fixture(Path(folder))
        try:
            fixture.pack()
            copytree(ROOT / "site/audio", fixture.site / "audio")
            (fixture.site / "audio/other.mp3").write_bytes(b"private-canary")
            fixture.build()
            expected = {"music.mp3", "page.mp3", "seal.mp3", "fold.mp3", "key.mp3"}
            assert {p.name for p in (fixture.public / "audio").iterdir()} == expected
            for width, height in [(360, 700), (1366, 900)]:
                mobile = width == 360
                options = dict(viewport=dict(width=width, height=height), is_mobile=mobile,
                               has_touch=mobile)
                playback(fixture, browser.new_page(**options), mobile)
                delayed(fixture, browser.new_page(**options))
                failures(fixture, browser.new_page(**options))
                print(width, "MP3, history, visibility, mute and failures OK")
            assert not fixture.errors
        finally:
            fixture.server.shutdown()
            fixture.server.server_close()
