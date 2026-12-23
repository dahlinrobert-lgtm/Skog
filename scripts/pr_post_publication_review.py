"""Offline advisory post-publication recheck, never an authorization or lock.

Expected PR identity/scope comes from the independently retained publication
receipt. The caller collects a fresh census; this does not authenticate it.
"""
import argparse
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

from scripts import pr_conflict_preflight as preflight


def evaluate(packet, now):
    preflight.require(type(packet) is dict and set(packet) == {"expected", "snapshot"},
                      "invalid packet")
    expected = packet["expected"]
    preflight.require(type(expected) is dict and set(expected) == {
        "number", "head_sha", "base_sha", "candidate_paths", "created_at"
    }, "invalid receipt fields")
    number = expected["number"]
    preflight.require(type(number) is int and number > 0, "invalid own PR number")
    head = preflight.sha(expected["head_sha"])
    base = preflight.sha(expected["base_sha"])
    scope = preflight.paths(expected["candidate_paths"])
    created = preflight.timestamp(expected["created_at"])
    snapshot = packet["snapshot"]
    # Validate the original full inventory before excluding anything.
    initial = preflight.evaluate(snapshot, now)
    observed = preflight.timestamp(snapshot["captured_at"])
    holds = []
    if snapshot["base_sha"] != base:
        holds.append("receipt_base_mismatch")
    if set(snapshot["candidate_paths"]) != scope:
        holds.append("receipt_scope_mismatch")
    if observed < created or created > now:
        holds.append("snapshot_predates_publication")
    own = next((p for p in snapshot["open_prs"] if p["number"] == number), None)
    if own is None:
        holds.append("own_pr_not_observed")
    elif (own["head_sha"] != head or own["files"] is None
          or set(own["files"]) != scope
          or preflight.timestamp(own["updated_at"]) < created):
        holds.append("own_pr_receipt_mismatch")
    if holds:
        # Keep all reported overlaps available when identity is uncertain.
        result = initial
        result["holds"] = holds + result["holds"]
        result["decision"] = "HOLD"
        result["own_pr_excluded"] = False
    else:
        filtered = dict(snapshot, open_prs=[p for p in snapshot["open_prs"]
                                           if p["number"] != number])
        result = preflight.evaluate(filtered, now)
        result["own_pr_excluded"] = True
    result.update(own_pr_number=number, decision_is_advisory=True,
                  observed_total_open_prs=len(snapshot["open_prs"]),
                  merge_authorized=False, publication_authorized=False)
    return result


def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        preflight.require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def _invalid_constant(value):
    raise ValueError("invalid JSON constant")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--at", help="explicit UTC seconds for offline replay only")
    args = parser.parse_args()
    try:
        preflight.require(args.packet.stat().st_size <= 16 * 1024 * 1024, "packet too large")
        packet = json.loads(args.packet.read_text(encoding="utf-8"),
                            object_pairs_hook=_unique_pairs, parse_constant=_invalid_constant)
        result = evaluate(packet, preflight.timestamp(args.at) if args.at
                          else datetime.now(timezone.utc))
    except (OSError, ValueError, TypeError) as error:
        print(json.dumps({"decision": "HOLD", "error": str(error),
                          "publication_authorized": False, "merge_authorized": False}),
              file=sys.stderr)
        return 3
    print(json.dumps(result, indent=2))
    return {"READY_FOR_REVIEW": 0, "REVIEW": 2, "HOLD": 3}[result["decision"]]


if __name__ == "__main__":
    sys.exit(main())
