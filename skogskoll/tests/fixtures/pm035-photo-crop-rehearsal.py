"""Private synthetic rehearsal. No real image input, file output, or network."""
import hashlib
import io
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

CATALOG_SHA = "b845de2e487918d630ca9175ce848738fc1702b8613f997eab0f07f1559a5fd9"
CANDIDATE_ID = "bottnaryd-autumn"
EXPECTED_SIZE = (6192, 4128)
# Approximate 2x targets derived from the current fixture's width/padding/height
# declarations, not measured browser boxes or final production sizes.
TARGETS = ((572, 252), (712, 252), (1452, 500), (1200, 800))
HOLD_FIELDS = ("imageBytesVerified", "visualReviewComplete", "otherRightsReviewed",
               "ownerApproved", "publicationAllowed", "photographerParticipationConfirmed")


def select(raw):
    if hashlib.sha256(raw).hexdigest() != CATALOG_SHA:
        raise ValueError("catalog bytes changed")
    rows = json.loads(raw)["candidates"]
    selected, = [r for r in rows if r["id"] == CANDIDATE_ID]
    if (selected["width"], selected["height"]) != EXPECTED_SIZE:
        raise ValueError("unexpected source dimensions")
    if any(selected[k] is not False for k in HOLD_FIELDS) or selected["derivativeAsset"] is not None:
        raise ValueError("unexpected publication state")
    return selected


def make_synthetic():
    # Deterministic abstract color bands/lines, not an actual forest.
    with Image.new("RGB", EXPECTED_SIZE, "#315444") as image:
        draw = ImageDraw.Draw(image)
        for i in range(0, EXPECTED_SIZE[0], 193):
            draw.rectangle((i, 0, i + 72, EXPECTED_SIZE[1]), fill="#79955a")
        draw.rectangle((0, 0, EXPECTED_SIZE[0], 95), fill="#aeb6dd")
        draw.rectangle((0, EXPECTED_SIZE[1] - 95, EXPECTED_SIZE[0], EXPECTED_SIZE[1]), fill="#c6a674")
        exif = Image.Exif()
        exif[0x010E] = "SYNTHETIC PRIVATE DESCRIPTION"
        exif[0x013B] = "SYNTHETIC PRIVATE ARTIST"
        out = io.BytesIO()
        image.save(out, format="JPEG", quality=92, exif=exif, comment=b"PRIVATE TEST COMMENT")
        return out.getvalue()


def main():
    raw = Path(__file__).with_name("pm035-photo-candidates.json").read_bytes()
    selected = select(raw)
    for mutated in (raw[:-1], raw + b" ", raw.replace(b'"publicationAllowed": false', b'"publicationAllowed": true')):
        try:
            select(mutated)
        except ValueError:
            pass
        else:
            raise AssertionError("catalog drift accepted")
    source = make_synthetic()
    original_sha = hashlib.sha256(source).hexdigest()
    results = []
    with Image.open(io.BytesIO(source)) as img:
        assert img.format == "JPEG" and img.size == EXPECTED_SIZE
        assert img.getexif()[0x010E] == "SYNTHETIC PRIVATE DESCRIPTION"
        assert img.info["comment"] == b"PRIVATE TEST COMMENT"
        for target in TARGETS:
            with ImageOps.fit(img, target, method=Image.Resampling.LANCZOS) as crop:
                # New pixel-only image rather than reusing the source metadata dict.
                with Image.frombytes("RGB", target, crop.tobytes()) as clean:
                    b = io.BytesIO()
                    clean.save(b, format="JPEG", quality=83, optimize=True)
                    data = b.getvalue()
                    with Image.open(io.BytesIO(data)) as decoded:
                        decoded.load()
                        assert decoded.size == target and decoded.format == "JPEG"
                        assert not decoded.getexif()
                        assert not ({"exif", "comment", "icc_profile", "xmp", "photoshop"} & decoded.info.keys())
                    assert len(data) > 0
                    results.append({"dimensions": target, "bytes": len(data),
                                    "sha256": hashlib.sha256(data).hexdigest()})
    assert hashlib.sha256(source).hexdigest() == original_sha
    assert len({r["sha256"] for r in results}) == len(TARGETS)
    print(json.dumps({"candidate": selected["id"], "synthetic": True,
                      "catalog_drift_rejections": 3, "synthetic_source_sha256": original_sha,
                      "synthetic_crops": results, "source_unchanged": True,
                      "real_photos_loaded": 0, "publication_allowed": False,
                      "status": "HOLD"}, indent=2))


if __name__ == "__main__":
    main()
