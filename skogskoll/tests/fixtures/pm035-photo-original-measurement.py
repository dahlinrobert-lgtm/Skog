"""Private actual-original test. No network, derived file output or publication.
Run only with the separately approved Bottnaryd original in a trusted directory.
The report is numeric metadata, not visual/browser acceptance or rights authority.
"""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import io
import json
from pathlib import Path
from PIL import Image, ImageOps, __version__ as pillow_version

BASE = Path(__file__).parent
GATE_PIN = "4afafaa2a715728d0de922ca6866913e260eeeaf5713270c02747ef9bca488a8"
SOURCE_SHA256 = "eb70d38e8a0a1c780cda3261ce00cb7fa5774d2f24073efa8f4837bd40dab4b4"
PROFILES = (("narrow", 572, 252), ("mobile", 712, 252), ("desktop", 1452, 500))
FOCUS = (("top", 0.0), ("center", 0.5), ("bottom", 1.0))
MAX_VARIANTS = 21
MAX_DERIVED_BYTES = 2 * 1024 * 1024
EXPECTED = (6192, 4128)


def load_gate():
    path = BASE / "pm035-photo-original-preflight.py"
    if hashlib.sha256(path.read_bytes()).hexdigest() != GATE_PIN:
        raise ValueError("gate changed")
    spec = spec_from_file_location("photo_preflight", path)
    gate = module_from_spec(spec)
    spec.loader.exec_module(gate)
    return gate


def targets():
    for name, width, banner in PROFILES:
        for label, h in (("banner", banner), ("2:1", width // 2)):
            for position, y in FOCUS:
                yield name, label, position, (width, h), y
        # Full source framing, rounded raster height; resize (no crop).
        yield name, "3:2", "full", (width, round(width * 2 / 3)), 0.5


def measurements(source):
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("observed original pin mismatch")
    rows = []
    with Image.open(io.BytesIO(source)) as img:
        img.load()
        if (img.mode != "RGB" or img.size != EXPECTED or
                img.getexif().get(274, 1) != 1):
            raise ValueError("unexpected source mode, size or orientation")
        icc_present = bool(img.info.get("icc_profile"))
        for profile, ratio, focus, size, y in targets():
            if len(rows) >= MAX_VARIANTS:
                raise ValueError("variant budget exceeded")
            if ratio == "3:2":
                crop = img.resize(size, resample=Image.Resampling.LANCZOS)
                retained = 1.0
                first, last = 0.0, 100.0
            else:
                crop = ImageOps.fit(img, size, method=Image.Resampling.LANCZOS,
                                    centering=(0.5, y))
                retained = (EXPECTED[0] * size[1] / size[0]) / EXPECTED[1]
                first = (1 - retained) * y * 100
                last = first + retained * 100
            with crop:
                # A pixel-only encoded test, not a production asset. No EXIF/ICC copy.
                with Image.frombytes("RGB", size, crop.tobytes()) as clean:
                    buf = io.BytesIO()
                    clean.save(buf, format="JPEG", quality=83, optimize=True)
                    data = buf.getvalue()
                    if not 0 < len(data) <= MAX_DERIVED_BYTES:
                        raise ValueError("encoded output budget exceeded")
                    with Image.open(io.BytesIO(data)) as decoded:
                        decoded.load()
                        if (decoded.format != "JPEG" or decoded.size != size or
                                decoded.getexif() or
                                {"exif", "comment", "icc_profile", "xmp", "photoshop"} & decoded.info.keys()):
                            raise ValueError("copy integrity/metadata gate failed")
                    rows.append({"profile": profile, "ratio": ratio, "focus": focus,
                                 "pixels": list(size), "encoded_bytes": len(data),
                                 "retained_area_pct": round(retained * 100, 2),
                                 "source_y_pct": [round(first, 2), round(last, 2)],
                                 "test_output_sha256": hashlib.sha256(data).hexdigest()})
    if len(rows) != MAX_VARIANTS or len({r["test_output_sha256"] for r in rows}) != MAX_VARIANTS:
        raise ValueError("incomplete or duplicate variant set")
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("source changed")
    return {"candidate": "bottnaryd-autumn", "status": "HOLD",
            "source_sha256": SOURCE_SHA256, "source_unchanged": True,
            "original_bytes_verified": True, "source_icc_present": icc_present,
            "pillow_version": pillow_version, "jpeg_quality": 83,
            "actual_copies_in_memory": len(rows), "copies_written": 0,
            "publication_allowed": False, "browser_cases_executed": 0,
            "visual_acceptance": False, "measurements": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-dir", type=Path, required=True)
    arg = parser.parse_args()
    try:
        gate = load_gate()
        gate.catalog_check((BASE / "pm035-photo-candidates.json").read_bytes())
        raw = gate.read_original(arg.check_dir)
        gate.pinned_bytes(raw, gate.EXPECTED_SIZE, gate.EXPECTED_SHA1)
        gate.check_jpeg(raw, gate.EXPECTED_PIXELS)
        print(json.dumps(measurements(raw), indent=2, sort_keys=True))
    except (OSError, ValueError, ImportError) as error:
        print(json.dumps({"candidate": "bottnaryd-autumn", "status": "HOLD",
                          "publication_allowed": False, "failure_type": type(error).__name__}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
