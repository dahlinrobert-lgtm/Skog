"""D2.5b1f: owner-side advisory scope only. No independent gold or dispatch."""
import json

from scripts import diary_nature_title_d25_review_intake as intake


def _derive(primary_raw, advisory_raw, packet, packet_sha, rubric_sha, draft_rows):
    """Both receipts already supplied; validate again before deriving scope."""
    ids = [row["id"] for row in packet["cases"]]
    intake.require(len(ids) == len(set(ids)), "duplicate packet IDs")
    intake.require(intake.sha(primary_raw) != intake.sha(advisory_raw), "same receipt")
    first = intake.validate_review(primary_raw, packet_sha, ids, rubric_sha)
    second = intake.validate_review(advisory_raw, packet_sha, ids, rubric_sha)
    required = set(intake.discrepancies(first, draft_rows))
    supplemental = set(intake.discrepancies(second, draft_rows))
    pair_diff = {a["id"] for a, b in zip(first["rows"], second["rows"])
                 if intake.semantic(a) != intake.semantic(b)}
    review_class = {row["id"] for review in (first, second)
                    for row in review["rows"] if row["disposition"] == "REVIEW"}
    selected = required | supplemental | pair_diff | review_class
    ordered = lambda subset: [i for i in ids if i in subset]
    # The third reviewer sees only title/ID, not why a particular row was selected.
    packet_out = {"schema": 1, "id": "synthetic-d25-advisory-subset-v1",
                  "cases": [{"id": row["id"], "title": row["title"]}
                            for row in packet["cases"] if row["id"] in selected]}
    packet_bytes = (json.dumps(packet_out, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    draft_bytes = json.dumps(draft_rows, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
    owner = {"primary_receipt_sha256": intake.sha(primary_raw),
             "advisory_receipt_sha256": intake.sha(advisory_raw),
             "draft_rows_sha256": intake.sha(draft_bytes),
             "source_packet_sha256": packet_sha, "rubric_sha256": rubric_sha,
             "primary_required_ids": ordered(required),
             "supplemental_ids": ordered(selected - required),
             "advisory_subset_ids": ordered(selected),
             "review_class_ids": ordered(review_class),
             "subset_sha256": intake.sha(packet_bytes),
             "full_independent_coverage_required": len(ids),
             "independent_accepted": 0, "decision": "HOLD",
             "dispatch_allowed": False, "gold_frozen": False,
             "inference_count": 0, "scoring_allowed": False, "production_allowed": False}
    return owner, packet_bytes


def prepare_advisory_scope(primary_raw, advisory_raw):
    """Pinned two-review lane. Returns in-memory title-only subset and owner receipt.

    This is not a D2.5b0 adjudication receipt; supplemental rows cannot be
    silently inserted into that exact dispute schema. No filesystem write,
    network, model invocation or evidence qualification is performed here.
    """
    raw, packet = intake._packet()
    ids = [r["id"] for r in packet["cases"]]
    packet_sha = intake.sha(raw)
    for review in (primary_raw, advisory_raw):
        intake.validate_review(review, packet_sha, ids, intake.RUBRIC_SHA)
    pre = intake.pre
    draft = pre.decode(pre.read_pinned(pre.LABELS), pre.LABELS)
    pre.validate_packet(packet, draft)
    return _derive(primary_raw, advisory_raw, packet, packet_sha, intake.RUBRIC_SHA,
                   draft["cases"])
