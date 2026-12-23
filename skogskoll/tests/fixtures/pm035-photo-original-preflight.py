"""Offline gate for exactly one proposed photo; never fetches or publishes.

Source size/SHA-1 are public, indexed source claims, not a rights attestation.
A successful future check would establish byte/dimension consistency only.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import stat

CATALOG_SHA256 = "b845de2e487918d630ca9175ce848738fc1702b8613f997eab0f07f1559a5fd9"
CANDIDATE = "bottnaryd-autumn"
EXPECTED_NAME = "Bottnaryds urskog 08.jpg"
EXPECTED_SIZE = 5_990_130
EXPECTED_SHA1 = "c545bf813077b7b6e704293be93ecc1007a08533"
EXPECTED_PIXELS = (6192, 4128)
MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 30_000_000
HOLD_FIELDS = ("imageBytesVerified", "visualReviewComplete", "otherRightsReviewed",
               "ownerApproved", "publicationAllowed", "photographerParticipationConfirmed")


def catalog_check(raw):
    if hashlib.sha256(raw).hexdigest() != CATALOG_SHA256:
        raise ValueError("catalog pin mismatch")
    row, = [r for r in json.loads(raw)["candidates"] if r["id"] == CANDIDATE]
    if (row["title"] != EXPECTED_NAME or
            (row["width"], row["height"]) != EXPECTED_PIXELS or
            row["sourceRevision"] != "https://commons.wikimedia.org/w/index.php?title=File:Bottnaryds_urskog_08.jpg&oldid=1095709143" or
            row["sourceFileRevisionDisplayed"] != "2024-10-14 18:39" or
            row["photographerCredit"] != "Nasko" or row["license"] != "CC-BY-4.0" or
            any(row[k] is not False for k in HOLD_FIELDS) or row["derivativeAsset"] is not None):
        raise ValueError("candidate contract drift")
    return row


def pinned_bytes(raw, size, sha1):
    if not 0 < size <= MAX_BYTES or len(raw) != size:
        raise ValueError("size mismatch")
    if hashlib.sha1(raw).hexdigest() != sha1:
        raise ValueError("source checksum mismatch")
    return hashlib.sha256(raw).hexdigest()


def read_original(directory):
    # No directory scanning, symlink following at the file or directory endpoint,
    # nonregular file or output writes. POSIX only; parent trust remains a caller
    # prerequisite. Size bound before read and exact byte pin afterward.
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise ValueError("required local filesystem guards unavailable")
    directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(EXPECTED_NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                     dir_fd=directory_fd)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size != EXPECTED_SIZE:
                raise ValueError("unexpected file type or size")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                raw = stream.read(EXPECTED_SIZE + 1)
                after = os.fstat(fd)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                    after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise ValueError("file changed while reading")
        finally:
            os.close(fd)
    finally:
        os.close(directory_fd)
    return raw


def check_jpeg(raw, dimensions):
    if (dimensions[0] <= 0 or dimensions[1] <= 0 or
            dimensions[0] * dimensions[1] > MAX_PIXELS):
        raise ValueError("dimensions outside budget")
    # Call only after a byte pin check. No EXIF values or image data emitted.
    from PIL import Image
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != "JPEG" or im.size != dimensions or getattr(im, "n_frames", 1) != 1:
            raise ValueError("image format or dimensions mismatch")
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        return {"format": im.format, "width": im.width, "height": im.height,
                "exif_present": bool(im.getexif())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--check-dir", type=Path)
    args = parser.parse_args()
    try:
        catalog_check(Path(__file__).with_name("pm035-photo-candidates.json").read_bytes())
        result = {"candidate": CANDIDATE, "source_size_claim": EXPECTED_SIZE,
                  "source_sha1_claim": EXPECTED_SHA1,
                  "original_bytes_verified": False, "publication_allowed": False,
                  "visual_review_complete": False, "status": "HOLD"}
        if args.check_dir is not None:
            raw = read_original(args.check_dir)
            result["sha256"] = pinned_bytes(raw, EXPECTED_SIZE, EXPECTED_SHA1)
            result["image"] = check_jpeg(raw, EXPECTED_PIXELS)
            result["original_bytes_verified"] = True
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, ImportError) as error:
        # Do not expose private paths, raw metadata or file contents in reports.
        print(json.dumps({"candidate": CANDIDATE, "status": "HOLD",
                          "original_bytes_verified": False,
                          "publication_allowed": False,
                          "failure_type": type(error).__name__}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
