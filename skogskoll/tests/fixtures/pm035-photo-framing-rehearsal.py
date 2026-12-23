"""Private photo-framing geometry comparison, synthetic only; no release authority."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

CATALOG_PIN = "b845de2e487918d630ca9175ce848738fc1702b8613f997eab0f07f1559a5fd9"
SOURCE = (6192, 4128)
# Previous provisional 2x targets, not measured browser boxes.
PROFILES = (("narrow", 572, 252), ("mobile", 712, 252), ("desktop", 1452, 500))
ASPECT_OPTION = Fraction(2, 1)


def crop_fraction(source, output):
    if (len(source) != 2 or len(output) != 2 or
            any(type(n) is not int or n <= 0 for n in (*source, *output))):
        raise ValueError("invalid pixel dimensions")
    src_ratio = Fraction(*source)
    dst_ratio = Fraction(*output)
    return min(src_ratio / dst_ratio, dst_ratio / src_ratio)


def report():
    raw = Path(__file__).with_name("pm035-photo-candidates.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CATALOG_PIN:
        raise ValueError("catalog drift")
    row, = [r for r in json.loads(raw)["candidates"] if r["id"] == "bottnaryd-autumn"]
    if (row["width"], row["height"]) != SOURCE or row["publicationAllowed"] is not False:
        raise ValueError("candidate drift")
    profiles = []
    # Abstract horizontal bands are a diagnostic pattern, not a nature photograph.
    # Source ratio 3:2, reduced size for deterministic pixel test.
    with Image.new("RGB", (600, 400), "white") as src:
        draw = ImageDraw.Draw(src)
        draw.rectangle((0, 0, 599, 99), fill="red")
        draw.rectangle((0, 100, 599, 299), fill="green")
        draw.rectangle((0, 300, 599, 399), fill="blue")
        source_pin = hashlib.sha256(src.tobytes()).hexdigest()
        # Validate a top, centre and bottom position actually shifts crop contents.
        focal_signatures = {}
        for label, y in (("top", 0.0), ("centre", 0.5), ("bottom", 1.0)):
            with ImageOps.fit(src, (300, 150), method=Image.Resampling.NEAREST,
                              centering=(0.5, y)) as im:
                focal_signatures[label] = hashlib.sha256(im.tobytes()).hexdigest()
        assert len(set(focal_signatures.values())) == 3
        assert hashlib.sha256(src.tobytes()).hexdigest() == source_pin
        for profile, width, height in PROFILES:
            alternative = width // 2
            old = crop_fraction(SOURCE, (width, height))
            new = crop_fraction(SOURCE, (width, alternative))
            assert new == Fraction(3, 4) and new > old
            profiles.append({"profile": profile,
                             "previous_pixels": [width, height],
                             "option_pixels": [width, alternative],
                             "previous_retained_pct": round(float(old) * 100, 2),
                             "option_retained_pct": round(float(new) * 100, 2),
                             "additional_css_height_at_2x": (alternative - height) / 2})
    for invalid in [(0, 1), (-1, 1), (2, True), (2,)]:
        try:
            crop_fraction(SOURCE, invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid dimensions accepted")
    assert crop_fraction(SOURCE, SOURCE) == 1
    assert crop_fraction(SOURCE, (600, 900)) == Fraction(4, 9)
    return {"candidate": row["id"], "synthetic": True,
            "source_dimensions": list(SOURCE), "profiles": profiles,
            "focal_position_pixel_probes": len(focal_signatures),
            "invalid_dimensions_rejected": 4,
            "source_unchanged": True, "real_photos_loaded": 0,
            "publication_allowed": False, "status": "HOLD"}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
