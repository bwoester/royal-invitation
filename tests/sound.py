"""Autoplay and playback checks on a second, exclusively fictional build."""
from pathlib import Path
from shutil import copytree, which
from tempfile import TemporaryDirectory

from playwright.sync_api import expect

from fixture import Fixture, ROOT, wait_until


def locked(fixture, browser, options):
    # Exercise the actual audio-enabled build, including a failed authentication.
    requests = []
    for fragment in ("", "#" + "A" * 43):
        page = browser.new_page(**options)
        page.on("request", lambda r: requests.append(r.url) if "/audio/" in r.url else None)
        page.goto(fixture.url + fragment)
        page.evaluate("import('./album.js')")
        page.keyboard.press("ArrowRight")
        assert page.locator(".locked").count() == 1
        assert not requests and not page.locator(".sound").count()
        page.close()


def blocked(fixture, page, mobile, mute_first):
    # Native Chromium policy leaves the initial resume promise pending.
    fixture.watch(page)
    page.add_init_script(path=ROOT / "tests/listen.js")
    fixture.open(page)
    wait_until(page, "decoded.length === 5")
    assert page.evaluate("!played.length")
    toggle = page.locator(".sound")
    expect(toggle).to_have_attribute("aria-pressed", "true")
    if mute_first:
        if mobile:
            toggle.tap()
        else:
            toggle.press("Space")
        expect(toggle).to_have_attribute("aria-pressed", "false")
    if mobile:
        page.locator(".primary").tap()
    else:
        page.keyboard.press("ArrowRight")
    expect(page.locator(".memories").first).to_be_visible()
    if mute_first:
        assert page.evaluate("!played.length")
        page.reload()
        expect(toggle).to_have_attribute("aria-pressed", "false")
        page.keyboard.press("ArrowRight")
        assert page.evaluate("!played.length")
        toggle.click()
        wait_until(page, "played.length === 1 && played[0].loop && audible()")
    else:
        wait_until(page, "played.length === 2 && audible()")
        assert page.evaluate("played.map(a => a.buffer.file)") == ["music.mp3", "page.mp3"]
    page.close()


def playback(fixture, page, mobile):
    requests = []
    page.on("request", lambda r: requests.append(r.url) if "/audio/" in r.url else None)
    fixture.watch(page)
    page.add_init_script(path=ROOT / "tests/listen.js")
    fixture.open(page)
    toggle = page.get_by_role("button", name="Ton", exact=True)
    wait_until(page, "decoded.length === 5 && played.length === 1 && audible()")
    expect(toggle).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("""() => {
      const song = played[0]
      return song.loop && song.initialGain === 0 && song.buffer.duration >= 60 &&
        [0, 1].every(c => {
          const samples = song.buffer.getChannelData(c)
          return Math.abs(samples.at(-1) - samples[0]) < 0.005
        })
    }""")

    wait_until(page, "played[0].output.gain.value > .33")

    def forward():
        page.keyboard.press("ArrowRight")

    def cues():
        return page.evaluate("played.map(a => a.buffer.file.split('.')[0])")

    if mobile:
        page.locator(".primary").tap()
    else:
        forward()
    forward()  # seal
    forward()  # photo
    page.go_back()
    forward()
    assert cues() == ["music", "page", "seal"]
    assert page.evaluate("played.at(-1).stopped")
    forward()  # letter
    wait_until(page, "played[0].output.gain.value < .16")
    forward()  # map
    forward()  # fold
    page.locator(".sheet:first-child .link").first.evaluate("button => button.click()")
    assert cues() == ["music", "page", "seal", "page", "page", "fold"]
    page.go_back()  # close map, no turn
    assert page.evaluate("played.at(-1).stopped")
    page.go_forward()
    forward()  # swan
    forward()  # key
    page.keyboard.press("ArrowLeft")
    wait_until(page, "history.state.index === 4")
    assert cues()[6:] == ["fold", "page", "key", "page"]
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
    assert len(cues()) == 10
    forward()
    toggle.press("Enter")
    wait_until(page, "meter.context.state === 'suspended' && played.at(-1).stopped")
    page.evaluate("visibility(true); visibility(false)")
    page.go_back()
    assert page.evaluate("meter.context.state === 'suspended' && played.length === 11")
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
    page.add_init_script("""Object.defineProperty(window, 'sessionStorage', {
        get() { throw new DOMException('Storage disabled', 'SecurityError') }
      })
      const resume = AudioContext.prototype.resume
      AudioContext.prototype.resume = function () {
        AudioContext.prototype.resume = resume
        return Promise.reject(new Error('blocked'))
      }""")
    page.route("**/audio/page.mp3", lambda route: route.fulfill(status=404))
    page.route("**/audio/seal.mp3", lambda route: route.fulfill(body="invalid"))
    fixture.open(page)
    wait_until(page, "decoded.length === 3")
    assert page.evaluate("!played.length")
    page.locator(".primary").click()
    wait_until(page, "played.length === 1 && audible()")
    for _ in range(8):
        page.keyboard.press("ArrowRight")
    expect(page.locator(".end")).to_be_visible()
    assert page.evaluate("played.map(a => a.buffer.file)") == ["music.mp3", "fold.mp3", "key.mp3"]
    page.locator(".sound").click()
    wait_until(page, "meter.context.state === 'suspended'")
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
            restricted = browser.browser_type.launch(
                executable_path=which("chromium"), args=["--autoplay-policy=document-user-activation-required"])
            for width, height in [(360, 700), (1366, 900)]:
                mobile = width == 360
                options = dict(viewport=dict(width=width, height=height), is_mobile=mobile,
                               has_touch=mobile)
                locked(fixture, browser, options)
                playback(fixture, browser.new_page(**options), mobile)
                for mute_first in (True, False):
                    blocked(fixture, restricted.new_page(**options), mobile, mute_first)
                delayed(fixture, browser.new_page(**options))
                failures(fixture, browser.new_page(**options))
                print(width, "MP3, autoplay, gesture fallback, history, visibility, mute and failures OK")
            restricted.close()
            assert not fixture.errors
        finally:
            fixture.server.shutdown()
            fixture.server.server_close()
