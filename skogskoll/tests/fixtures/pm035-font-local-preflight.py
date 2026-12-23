"""PM-035 private, read-only font preflight. Never acquires, publishes or installs fonts."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import stat
from html.parser import HTMLParser

ROOT = Path(__file__).parent
FONT = "SourceSans3[wght].ttf"
LICENSE = "OFL.txt"
FONT_PIN = (646340, "042fe2cc0b933e328410d7acbd0aa6a1873dca5aef81875f4bc214b08825c7b9",
            "d259aa494fe7117141a2752a998a52c172bbd42b")
LICENSE_PIN = (4579, "09746787287a289323b0ec3cff4d1a4a801331b82b7207c1e186f5d26619a392",
               "50ee76cf00fbfe42fb7c74a9b95c9508dec5bb8f")
CSS_PIN = (6139, "a8d184f3feb83a28770e4a6136b17577dd914691b40afe559bc02831611086ee",
           "6b90b63bdbbbec1230b61fde9b79074a92c3c560")
HTML_PIN = (11731, "dcd62e7b47eb2ad3c8d4526fcf9ebbb8589a1d38eb41eb75ea4c81bec75fe3f3",
            "fb8b6d744f2c8fca187b41e8687a87cfb6900ec0")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def verify_pin(data, pin):
    size, sha256, git_sha = pin
    need(isinstance(data, bytes) and len(data) == size, "byte length mismatch")
    need(hashlib.sha256(data).hexdigest() == sha256, "SHA-256 mismatch")
    need(hashlib.sha1(f"blob {size}\0".encode() + data).hexdigest() == git_sha,
         "Git blob mismatch")
    return data


def read_pin(path, pin):
    path = Path(path)
    expected = pin[0]
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_size == expected,
         "not an exact-size regular file")
    # Read bounded bytes only; refuse final symlink where supported.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        actual = os.fstat(stream.fileno())
        need(stat.S_ISREG(actual.st_mode) and actual.st_size == expected,
             "opened file is not exact-size regular file")
        need((actual.st_dev, actual.st_ino) == (info.st_dev, info.st_ino), "file changed before open")
        data = stream.read(expected + 1)
    return verify_pin(data, pin)


class SpecimenText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.body = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.body = True
        if self.body:
            self.text.extend(value for key, value in attrs
                             if key in {"aria-label", "placeholder", "title", "alt"} and value)

    def handle_endtag(self, tag):
        if tag == "body":
            self.body = False

    def handle_data(self, data):
        if self.body:
            self.text.append(data)


def specimen_points(css, html):
    verify_pin(css, CSS_PIN)
    verify_pin(html, HTML_PIN)
    need(b'--skog-font: "Source Sans 3", system-ui, sans-serif;' in css, "family drift")
    need(b"--skog-weight-body: 400;" in css and b"--skog-weight-heading: 500;" in css, "weight drift")
    need(b"@font-face" not in css and b"url(" not in css, "unexpected asset loading")
    parser = SpecimenText()
    parser.feed(html.decode("utf-8"))
    parser.close()
    text = " ".join(parser.text) + " ÅÄÖåäö 0123456789 Skogssikt"
    points = {ord(c) for c in text if not c.isspace()} | {32}
    need(len(points) == 63, "unexpected specimen codepoint set")
    return points


def plan(css, html):
    points = specimen_points(css, html)
    return {
        "workId": "PM-035-V1-VISUAL-PROTOTYPE",
        "scope": "private offline preparation; not a distribution authorization",
        "family": "Source Sans 3", "proposedWeights": [400, 500],
        "proposedFormat": "unmodified original variable TTF",
        "font": {"name": FONT, "bytes": FONT_PIN[0], "sha256": FONT_PIN[1], "gitBlob": FONT_PIN[2]},
        "license": {"name": LICENSE, "bytes": LICENSE_PIN[0], "sha256": LICENSE_PIN[1], "gitBlob": LICENSE_PIN[2]},
        "totalPayloadBytes": FONT_PIN[0] + LICENSE_PIN[0],
        "specimenRequiredCodepoints": len(points),
        "fontDisplayProposal": "swap", "thirdPartyRuntimeRequest": False,
        "assetBytesVerified": False, "actualBrowserRuns": 0, "fontDistributionApproved": False,
        "release": "HOLD"
    }


def check_bundle(css, html, font, license_bytes):
    report = plan(css, html)
    # Pin both exact original byte streams BEFORE calling any font parser.
    verify_pin(font, FONT_PIN)
    verify_pin(license_bytes, LICENSE_PIN)
    need(font[:4] == b"\x00\x01\x00\x00", "unexpected SFNT signature")
    # Already installed parser only; no automatic dependency acquisition.
    from fontTools import __version__ as fonttools_version
    from fontTools.ttLib import TTFont
    points = specimen_points(css, html)
    with TTFont(io.BytesIO(font), lazy=False) as parsed:
        names = parsed["name"]
        need(names.getDebugName(16) == "Source Sans 3", "font family mismatch")
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in parsed["fvar"].axes]
        need(axes == [("wght", 200.0, 200.0, 900.0)], "axis mismatch")
        cmap = parsed.getBestCmap()
        need(all(cmap.get(p) not in (None, ".notdef") for p in points), "missing specimen glyph")
        need(parsed["OS/2"].fsType == 0, "unexpected embedding field")
        report.update({
            "assetBytesVerified": True, "coveredSpecimenCodepoints": len(points),
            "axis": {"tag": "wght", "min": 200, "default": 200, "max": 900},
            "fontVersion": names.getDebugName(5), "fontToolsVersion": fonttools_version,
            "embeddingField": parsed["OS/2"].fsType,
        })
    return report


def local_sources():
    return (read_pin(ROOT / "pm035-design-system.css", CSS_PIN),
            read_pin(ROOT / "pm035-design-system.html", HTML_PIN))


def local_pair(directory):
    directory = Path(directory)
    need(directory.is_dir() and not directory.is_symlink(), "private directory required")
    return read_pin(directory / FONT, FONT_PIN), read_pin(directory / LICENSE, LICENSE_PIN)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="source only, no font access")
    mode.add_argument("--check-dir", type=Path, help="read two exact files in a private local directory")
    args = parser.parse_args()
    try:
        css, html = local_sources()
        result = plan(css, html) if args.plan else check_bundle(css, html, *local_pair(args.check_dir))
    except (OSError, ValueError, ImportError) as exc:
        print(json.dumps({"release": "HOLD", "verified": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
