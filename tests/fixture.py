"""Isolated fictional input, offline CLI and loopback Pages deployment."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import threading

from PIL import Image
import zxingcpp

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/fiktiv"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Fixture:
    def __init__(self, base):
        self.base = base
        self.project = base / "project"
        self.site = self.project / "site"
        self.public = self.project / "dist/royal-invitation"
        self.source = base / "input"
        self.links = []
        self.errors = []
        shutil.copytree(EXAMPLE, self.source)
        shutil.copytree(ROOT / "site", self.site, ignore=shutil.ignore_patterns("album.bin", "audio"))
        for name in ("build.sh", "pack.py"):
            shutil.copy(ROOT / name, self.project)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(
            Handler, directory=str(self.public.parent)))
        self.url = f"http://127.0.0.1:{self.server.server_port}/royal-invitation/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def pack(self, scenes=None):
        data = scenes or json.loads((EXAMPLE / "story.json").read_text())
        data[0]["metadata"] = "Fiktiver Probefuchs"
        (self.source / "story.json").write_text(json.dumps(data), encoding="utf-8")
        dest = self.base / f"private-{len(self.links)}"
        result = subprocess.run([sys.executable, "pack.py", self.source, dest],
                                cwd=self.project, capture_output=True, check=True)
        link = (dest / "link.txt").read_text()
        assert zxingcpp.read_barcode(Image.open(dest / "qr.png")).text == link
        assert link.startswith("https://bwoester.github.io/royal-invitation/#")
        key = link.split("#")[1]
        assert len(key) == 43 and key.encode() not in result.stdout + result.stderr
        self.links.append(key)
        package = (self.site / "album.bin").read_bytes()
        assert package == (dest / "album.bin").read_bytes()
        return package

    def build(self):
        subprocess.run(["sh", "build.sh"], cwd=self.project, check=True)

    def verify_files(self):
        files = [p for p in self.public.rglob("*") if p.is_file()]
        assert len(files) == 26
        private = [b"Fiktiver Probefuchs", b"Der Winterk", b"Lieblingsfuchs", b"Thronfolger",
                   b"story.json", self.links[0].encode(), b"private-canary"]
        for image in (self.source / "art").iterdir():
            private.extend([image.name.encode(), image.read_bytes()])
        for file in files:
            content = file.read_bytes()
            assert not any(token in content for token in private)

    def prepare(self):
        original = self.pack()
        self.original = original
        # Plant non-public inputs and stale output. None may reach the artifact.
        self.public.mkdir(parents=True)
        for file in ("site/story.json", "site/art/photo.jpg", "site/link.txt", "site/qr.png",
                     "dist/royal-invitation/stale.txt"):
            (self.project / file).write_bytes(b"private-canary")
        self.build()
        self.verify_files()
        assert (self.public / "album.bin").read_bytes() == original
        second = self.pack()
        assert self.links[0] != self.links[1] and original[4:16] != second[4:16]
        self.reject_invalid_input()
        print("CLI, QR, rotation, input checks and Pages allowlist OK")

    def reject_invalid_input(self):
        source = self.source
        example = json.loads((EXAMPLE / "story.json").read_text())
        invalid = self.base / "invalid"
        before = (self.site / "album.bin").read_bytes()

        def reject(folder, output):
            result = subprocess.run([sys.executable, "pack.py", folder, output],
                                    cwd=self.project, capture_output=True)
            assert result.returncode and b"private-canary" not in result.stderr + result.stdout
            assert (self.site / "album.bin").read_bytes() == before

        reject(source, self.project / "secret")
        reject(source, self.base / "private-0")
        reject(self.site, invalid)
        (source / "art/alias.webp").symlink_to(source / "art/pair.webp")
        for filename in ("../story.json", "/private-canary", "missing.webp", "alias.webp",
                         "C:\\private-canary.jpg", "https://example.invalid/private-canary"):
            example[1]["photos"][0]["image"]["file"] = filename
            (source / "story.json").write_text(json.dumps(example))
            reject(source, invalid)
        (source / "story.json").write_text('[{"id": "private-canary"}]')
        reject(source, invalid)
        assert not invalid.exists()
        shutil.copy(EXAMPLE / "story.json", source)

    def watch(self, page):
        def inspect(request):
            if request.url.startswith("data:"):
                return
            headers = request.headers
            wire = request.url + str(headers) + (request.post_data or "")
            if not request.url.startswith(self.url) or request.method != "GET":
                self.errors.append("Destination")
            # CSS subresources can refer to the public stylesheet itself.
            if headers.get("referer") not in (None, "", self.url + "album.css"):
                self.errors.append("Referrer")
            if request.url.endswith("story.json") or any(name in wire for name in self.private_names):
                self.errors.append("Content")
            if any(key in wire for key in self.links):
                self.errors.append("Fragment")

        self.private_names = [p.name for p in (EXAMPLE / "art").iterdir()]
        self.private_names += ["Fiktiver", "Thronfolger", "Lieblingsfuchs"]
        page.on("request", inspect)
        page.on("pageerror", lambda _: self.errors.append("Browser error"))
        page.on("response", lambda r: self.errors.append("HTTP error") if r.status >= 400 else None)
        page.on("console", lambda m: self.errors.append("Console leak")
                if any(k in m.text for k in self.links + self.private_names) else None)

    def open(self, page, scenes=None):
        if scenes:
            package = self.pack(scenes)
            page.route("**/album.bin", lambda route: route.fulfill(body=package))
            key = self.links[-1]
        else:
            key = self.links[0]
        page.goto(self.url + "#" + key)
        page.wait_for_selector(".cover")

    def locked(self, new_page):
        for fragment, altered in [("", False), ("#ungültig", False),
                                  ("#" + self.links[1], False), ("#" + self.links[0], True)]:
            page = new_page(360, 700)
            if altered:
                broken = bytearray(self.original)
                broken[23] ^= 1
                page.route("**/album.bin", lambda route: route.fulfill(body=bytes(broken)))
            page.goto(self.url + fragment)
            page.evaluate("import('./album.js')")
            assert page.locator(".locked").count() == 1
            assert not page.locator("img, .story, button").count()
            assert not any(name in page.content() for name in self.private_names)
            page.close()
        print("Missing, malformed and wrong key, modified ciphertext OK")


def wait_until(page, expression, arg=None):
    # Playwright's wait_for_function uses eval, disallowed by the site's CSP.
    for _ in range(120):
        if page.evaluate(expression, arg):
            return
        page.wait_for_timeout(50)
    raise TimeoutError()
