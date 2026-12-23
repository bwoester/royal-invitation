"""Offline album packer. Never accept or print a key."""
import argparse
import base64
import io
import json
import os
from pathlib import Path, PureWindowsPath
import secrets
import sys
import tempfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from PIL import Image
import qrcode

ROOT = Path(__file__).resolve().parent
BASE = "https://bwoester.github.io/royal-invitation/"
HEADER = b"RIA1"
REQUIRED = {
    "cover": ("subtitle", "caption"),
    "memories": ("prompt",),
    "letter": ("text", "signature"),
    "map": ("text", "fold"),
    "tickets": ("show", "genre", "place", "day", "text"),
    "photo": ("caption", "text"),
    "end": ("caption", "text"),
}


def require(condition):
    if not condition:
        raise ValueError("Invalid album")


def read_file(root, name):
    # Reject alternate separators, Windows drives and symlinks in any component.
    require(isinstance(name, str) and not PureWindowsPath(name).drive and "\\" not in name)
    path = root
    for part in name.split("/"):
        require(part not in ("", ".", "..") and ":" not in part)
        path = path / part
        require(not path.is_symlink())
    require(path.is_file() and path.resolve().is_relative_to(root))
    return path.read_bytes()


def strings(obj, *fields):
    for field in fields:
        require(isinstance(obj[field], str) and obj[field].strip())


def point(coords):
    require(isinstance(coords, list) and len(coords) == 2)
    require(all(type(n) in (float, int) and 0 <= n <= 100 for n in coords))


def payload(root):
    scenes = json.loads(read_file(root, "story.json").decode("utf-8"))
    require(isinstance(scenes, list) and scenes)
    ids = set()
    images = {}

    def add_image(image):
        strings(image, "file", "alt")
        point(image.get("focus", [50, 50]))
        name = image["file"]
        if name in images:
            return
        data = read_file(root, "art/" + name)
        with Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as img:
            img.load()
            mime = Image.MIME[img.format]
        images[name] = f"data:{mime};base64," + base64.b64encode(data).decode("ascii")

    for scene in scenes:
        kind = scene["type"]
        strings(scene, "id", "title", "next", *REQUIRED[kind])
        require(scene["id"] not in ids)
        ids.add(scene["id"])
        if kind in ("cover", "photo", "map", "tickets") or "image" in scene:
            add_image(scene["image"])
        if kind == "memories":
            photos = scene["photos"]
            require(isinstance(photos, list) and photos)
            if len(photos) > 1:
                strings(scene, "more")
            for photo in photos:
                strings(photo, "label", "text")
                add_image(photo["image"])
        if kind == "end":
            plan = scene["plan"]
            require(isinstance(plan, list) and plan)
            require(all(isinstance(x, str) and x.strip() for x in plan))
        if "object" in scene:
            target = scene["object"]
            require(target["icon"] == {"tickets": "key", "map": "swan"}[kind])
            strings(target, "label")
            point(target["position"])
            if kind == "map":
                strings(scene, "hint")
        if "handwriting" in scene:
            writing = scene["handwriting"]
            strings(writing, "text")
            strokes = writing["strokes"]
            require(isinstance(strokes, list) and strokes)
            require(all(isinstance(x, str) and x.strip() for x in strokes))

    return json.dumps({"scenes": scenes, "images": images}, ensure_ascii=False,
                      allow_nan=False, separators=(",", ":")).encode("utf-8")


def pack(source, destination):
    source = source.resolve(strict=True)
    destination = destination.resolve()
    require(source.is_dir() and not destination.exists())
    for directory in (source, destination):
        require(not directory.is_relative_to(ROOT))
    require(not destination.is_relative_to(source))
    plaintext = payload(source)
    key = AESGCM.generate_key(bit_length=256)
    iv = secrets.token_bytes(12)
    package = HEADER + iv + AESGCM(key).encrypt(iv, plaintext, HEADER)
    link = BASE + "#" + base64.urlsafe_b64encode(key).decode("ascii").rstrip("=")

    # Keep a matching backup. Do not replace the publishable file until the
    # private outputs have all been created successfully.
    destination.mkdir(mode=0o700)
    (destination / "link.txt").write_text(link, encoding="ascii")
    qrcode.make(link).save(destination / "qr.png")
    (destination / "album.bin").write_bytes(package)
    site = ROOT / "site"
    require(not site.is_symlink())
    with tempfile.NamedTemporaryFile(dir=site, delete=False) as tmp:
        tmp.write(package)
    os.replace(tmp.name, site / "album.bin")


def main():
    parser = argparse.ArgumentParser(description="Album lokal verschlüsseln")
    parser.add_argument("source", type=Path, help="Externer Eingabeordner")
    parser.add_argument("destination", type=Path, help="Neuer externer Ausgabeordner")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        pack(args.source, args.destination)
    except Exception:
        # Filesystem, JSON and image errors may contain private values.
        sys.exit("Paket nicht erstellt. Ordner, Pfade, Szenenfelder und Bilder prüfen.")
    print("Paket erstellt. Link, QR-Code und Sicherung liegen im privaten Ausgabeordner.")


if __name__ == "__main__":
    main()
