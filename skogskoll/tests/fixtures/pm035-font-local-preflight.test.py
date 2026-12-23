"""Manual regression for the PM-035 private font preflight. Optional exact local pair."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import tempfile

spec = importlib.util.spec_from_file_location("font_preflight", Path(__file__).with_name("pm035-font-local-preflight.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def reject(call):
    try:
        call()
    except (ValueError, OSError):
        return
    raise AssertionError("invalid input accepted")


def flipped(data):
    return bytes([data[0] ^ 1]) + data[1:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-dir", type=Path)
    args = parser.parse_args()
    css, html = m.local_sources()
    report = m.plan(css, html)
    assert report["assetBytesVerified"] is False
    assert report["specimenRequiredCodepoints"] == 63
    assert report["fontDistributionApproved"] is False and report["release"] == "HOLD"
    content = b"example"
    pin = (len(content), hashlib.sha256(content).hexdigest(),
           hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest())
    assert m.verify_pin(content, pin) == content
    cases = [
        lambda: m.plan(flipped(css), html), lambda: m.plan(css, flipped(html)),
        lambda: m.plan(css[:-1], html), lambda: m.plan(css, html[:-1]),
        lambda: m.verify_pin(flipped(content), pin),
        lambda: m.verify_pin(content, (pin[0], pin[1], "0" * 40)),
        lambda: m.verify_pin(None, pin),
        lambda: m.check_bundle(css, html, b"", b""),
    ]
    for case in cases:
        reject(case)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        f = folder / "test.bin"
        f.write_bytes(content)
        assert m.read_pin(f, pin) == content
        reject(lambda: m.read_pin(folder, pin))
        reject(lambda: m.read_pin(folder / "missing", pin))
    print("PASS: plan and bounded read; 10/10 source/pin/absent-input rejection cases; HOLD.")
    if args.local_dir:
        font, license_bytes = m.local_pair(args.local_dir)
        result = m.check_bundle(css, html, font, license_bytes)
        assert result["assetBytesVerified"] is True and result["coveredSpecimenCodepoints"] == 63
        assert result["actualBrowserRuns"] == 0 and result["fontDistributionApproved"] is False
        assert result["release"] == "HOLD"
        cases = [
            (flipped(font), license_bytes), (font[:-1], license_bytes), (font + b"x", license_bytes),
            (font, flipped(license_bytes)), (font, license_bytes[:-1]), (font, b""),
            (license_bytes, font), (b"", license_bytes)
        ]
        for f, l in cases:
            reject(lambda: m.check_bundle(css, html, f, l))
        print("PASS: exact local font and license, 63/63 specimen codepoints, 8/8 byte mutation cases; HOLD.")


if __name__ == "__main__":
    main()
