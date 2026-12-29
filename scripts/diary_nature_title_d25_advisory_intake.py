"""D2.5b1g: exact targeted advisory receipt intake, not adjudication."""
import re

from scripts import diary_nature_title_d25_advisory_scope as scope
from scripts import diary_nature_title_d25_review_intake as intake


def validate_subset_receipt(receipt_raw, subset_raw, expected_subset_sha, rubric_sha):
    """Validate against owner-derived bytes, never the reviewer's claimed pin alone."""
    intake.require(intake.sha(subset_raw) == expected_subset_sha, "owner subset pin")
    packet = intake.decode(subset_raw)
    intake.keys(packet, "schema id cases")
    intake.require(type(packet["schema"]) is int and packet["schema"] == 1
                   and packet["id"] == "synthetic-d25-advisory-subset-v1"
                   and type(packet["cases"]) is list
                   and 0 < len(packet["cases"]) <= 96, "advisory subset schema")
    ids = []
    for row in packet["cases"]:
        intake.keys(row, "id title")
        intake.require(type(row["id"]) is str
                       and re.fullmatch(r"J(?:00[1-9]|0[1-8][0-9]|09[0-6])", row["id"])
                       and intake.string(row["title"], 512), "advisory title row")
        ids.append(row["id"])
    intake.require(ids == sorted(set(ids)), "advisory ordered unique IDs")
    review = intake.validate_review(receipt_raw, expected_subset_sha, ids, rubric_sha)
    return {"receipt_sha256": intake.sha(receipt_raw), "subset_sha256": expected_subset_sha,
            "rows": len(review["rows"]), "structural_pass": True,
            "scope": "advisory_only", "independent_accepted": 0,
            "decision": "HOLD", "gold_frozen": False, "inference_count": 0,
            "scoring_allowed": False, "production_allowed": False}


def stage_advisory_receipt(receipt_raw, primary_raw, advisory_raw, owner_subset_raw):
    """Recreate pinned owner scope; exact saved subset must match before intake."""
    owner, subset = scope.prepare_advisory_scope(primary_raw, advisory_raw)
    intake.require(type(owner_subset_raw) is bytes and owner_subset_raw == subset,
                   "owner subset differs from pinned inputs")
    return validate_subset_receipt(receipt_raw, subset, owner["subset_sha256"], intake.RUBRIC_SHA)
