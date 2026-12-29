"""D2.5b1a: exact two-file, create-only reviewer handoff rehearsal.

No reviewer contact, receipt ingestion, draft label reads or inference.
Only trusted local disposable paths; not a transfer/security sandbox.
"""
import argparse
import json
from pathlib import Path

from scripts import diary_nature_title_d25_review_intake as intake

PACKET_NAME = "diary_nature_title_d25_review_packet.json"
RUBRIC_NAME = "LANSSTYRELSEN_DIARY_D2_5_REVIEWER_RUBRIC.md"


def _bounded(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError("regular file required")
    with path.open("rb") as f:
        raw = f.read(intake.pre.MAX_BYTES + 1)
    if not 0 < len(raw) <= intake.pre.MAX_BYTES:
        raise ValueError("file bounds")
    return raw


def _exact_inputs():
    # Existing title-only validator: deliberately never calls stage_pinned_receipt.
    raw, packet = intake._packet()
    rubric = _bounded(intake.pre.ROOT / intake.RUBRIC)
    if intake.sha(rubric) != intake.RUBRIC_SHA:
        raise ValueError("rubric pin")
    return {PACKET_NAME: raw, RUBRIC_NAME: rubric}, len(packet["cases"])


def verify_handoff(directory):
    expected, cases = _exact_inputs()
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError("handoff directory")
    if set(p.name for p in directory.iterdir()) != set(expected):
        raise ValueError("exact two-file roster")
    for name, raw in expected.items():
        if _bounded(directory / name) != raw:
            raise ValueError("handoff byte mismatch")
    # Owner receipt only, not a third artifact in reviewer directory.
    return {"files": [{"name": name, "bytes": len(raw), "sha256": intake.sha(raw)}
                      for name, raw in expected.items()],
            "cases": cases, "review_received": False, "inference_count": 0,
            "decision": "HOLD", "dispatch_allowed": False,
            "independence_verified": False, "gold_frozen": False,
            "scoring_allowed": False, "production_allowed": False}


def prepare_handoff(directory):
    """Validate before creating; no existing directories, overwrite or cleanup."""
    expected, _ = _exact_inputs()
    if not isinstance(directory, Path) or not directory.is_absolute():
        raise ValueError("absolute new fixture path required")
    directory.mkdir(mode=0o700, exist_ok=False)
    for name, raw in expected.items():
        with (directory / name).open("xb") as f:
            f.write(raw)
    # On error incomplete directory stays unqualified; never send it.
    return verify_handoff(directory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", type=Path, required=True,
                        help="absolute new local output directory; never dispatches")
    args = parser.parse_args()
    print(json.dumps(prepare_handoff(args.prepare), ensure_ascii=False))
