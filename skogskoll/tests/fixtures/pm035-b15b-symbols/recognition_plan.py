"""B15c.3 source-only recognition allocation and synthetic scoring rehearsal.

No participant recruitment, real responses, browser, network or approval capability.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Callable

BASE = "50eacafac787db6f5e57aa7e04ead883190b884e"
WORK_ID = "PM035-B15C3-RECOGNITION-PLAN"
PARENT_SHA256 = "19378a3c894a6d4ac4a41d2e3a3094a7574e15feb7df2ecc9309506ac1961f47"

def verify_parent(data: bytes):
    if type(data) is not bytes or hashlib.sha256(data).hexdigest() != PARENT_SHA256:
        raise ValueError("parent B15c.1 plan identity mismatch")

# Local, pinned existing source only. No handler for actual observations.
_parent_path = Path(__file__).with_name("acceptance_plan.py")
if _parent_path.is_symlink() or not _parent_path.is_file():
    raise ValueError("regular parent plan required")
verify_parent(_parent_path.read_bytes())
import acceptance_plan as parent
if Path(parent.__file__).resolve() != _parent_path.resolve():
    raise ValueError("unexpected parent module")

MOTIF_IDS = tuple(x[0] for x in parent.MOTIFS)
CONDITIONS = tuple((size, bg[0]) for size in (1, 2) for bg in parent.BACKGROUNDS)
# Proposed pilot thresholds: pending owner approval, not statistical guarantees.
PROPOSED_GATES = {"min_correct_per_motif": 13, "min_correct_per_motif_per_size": 6,
                  "max_unreadable_per_motif": 2, "max_labelled_critical_confusions_per_motif": 0,
                  "max_labelled_unsure_per_motif": 0}

def schedule():
    """16 proposed allocation slots, one uncued presentation of each motif per slot."""
    cells = {c["case_id"]: c for c in parent.human_matrix()}
    if len(cells) != 72 or len(MOTIF_IDS) != 9 or len(CONDITIONS) != 8:
        raise ValueError("parent matrix shape")
    rows = []
    for block in (0, 1):
        for slot in range(8):
            ordered = [(slot + block + position) % 9 for position in range(9)]
            for position, motif_index in enumerate(ordered, start=1):
                condition = ((slot + motif_index) if block == 0 else
                             (3 * slot + 5 * motif_index + 1)) % 8
                candidate = MOTIF_IDS[motif_index]
                scale, bg = CONDITIONS[condition]
                cell_id = f"{candidate}/{scale}x/{bg}"
                if cell_id not in cells:
                    raise ValueError("unknown parent cell")
                rows.append({"slot_id": f"SYNTHETIC-SLOT-{block * 8 + slot + 1:02d}", "block": block + 1,
                             "uncued_position": position, "cell_id": cell_id, "candidate": candidate,
                             "scale": scale, "background": bg, "status": "NOT_RUN"})
    if set(Counter(r["cell_id"] for r in rows).values()) != {2} or len(rows) != 144:
        raise ValueError("unbalanced assignment")
    return rows

def plan(read: Callable[[str], bytes]):
    """Verify upstream public sources and emit the proposed allocation only."""
    pins = parent.verify_sources(read)
    rows = schedule()
    return {"work_id": WORK_ID, "base_commit": BASE, "parent_plan_sha256": PARENT_SHA256,
            "upstream_source_pins": pins, "planned_slots": 16, "planned_stimulus_cells": 72,
            "planned_assignments": 144, "assignments": rows,
            "phase_order": ["all-nine-uncued", "all-nine-labelled-status"],
            "participant_count": 0, "human_observations": 0, "actual_browser_runs": 0,
            "proposed_screening_gates": dict(PROPOSED_GATES),
            "owner_protocol_approved": False, "actual_host": "HOLD",
            "visual_acceptance": False, "release": "HOLD"}

def score_mock(rows):
    """Only complete strict synthetic receipts; never a human study importer."""
    if type(rows) is not list:
        raise ValueError("list required")
    assigned = {(r["slot_id"], r["cell_id"]): r for r in schedule()}
    seen = set()
    counts = {id: Counter({"total": 0, "correct": 0, "correct_1x": 0, "correct_2x": 0,
                           "wrong_category": 0, "uncued_unsure": 0, "unreadable": 0,
                           "labelled_critical": 0, "labelled_unsure": 0}) for id in MOTIF_IDS}
    confusion = {id: Counter() for id in MOTIF_IDS}
    for r in rows:
        if type(r) is not dict or set(r) != {"slot_id", "cell_id", "mock_category_choice", "mock_interpretation", "mock_readability"}:
            raise ValueError("exact synthetic schema required; extra fields denied")
        if any(type(v) is not str for v in r.values()):
            raise ValueError("string enums only")
        key = (r["slot_id"], r["cell_id"])
        if key in seen or key not in assigned:
            raise ValueError("duplicate or unassigned stimulus")
        choice = r["mock_category_choice"]
        interpretation = r["mock_interpretation"]
        readability = r["mock_readability"]
        if choice not in (*(f"MOCK_{i}" for i in MOTIF_IDS), "MOCK_UNSURE"):
            raise ValueError("mock category only")
        if interpretation not in ("MOCK_SAFE", "MOCK_CRITICAL_CONFUSION", "MOCK_UNSURE"):
            raise ValueError("mock interpretation only")
        if readability not in ("MOCK_READABLE", "MOCK_UNREADABLE"):
            raise ValueError("mock readability only")
        a = assigned[key]
        id = a["candidate"]
        c = counts[id]
        c["total"] += 1
        confusion[id][choice] += 1
        if choice == f"MOCK_{id}":
            c["correct"] += 1
            c[f"correct_{a['scale']}x"] += 1
        elif choice == "MOCK_UNSURE":
            c["uncued_unsure"] += 1
        else:
            c["wrong_category"] += 1
        c["unreadable"] += readability == "MOCK_UNREADABLE"
        c["labelled_critical"] += interpretation == "MOCK_CRITICAL_CONFUSION"
        c["labelled_unsure"] += interpretation == "MOCK_UNSURE"
        seen.add(key)
    if seen != set(assigned):
        raise ValueError("incomplete synthetic assignment; missing not scored as wrong")
    by_motif = {}
    for id, c in counts.items():
        criteria = (c["correct"] >= PROPOSED_GATES["min_correct_per_motif"] and
                    min(c["correct_1x"], c["correct_2x"]) >= PROPOSED_GATES["min_correct_per_motif_per_size"] and
                    c["unreadable"] <= PROPOSED_GATES["max_unreadable_per_motif"] and
                    c["labelled_critical"] <= PROPOSED_GATES["max_labelled_critical_confusions_per_motif"] and
                    c["labelled_unsure"] <= PROPOSED_GATES["max_labelled_unsure_per_motif"])
        by_motif[id] = {**c, "mock_confusion_counts": dict(confusion[id]),
                       "screening": "MOCK_MEETS_PROPOSAL" if criteria else "MOCK_REWORK"}
    return {"mode": "SYNTHETIC_ONLY", "mock_assignments": len(seen), "by_motif": by_motif,
            "human_observations": 0, "actual_browser_runs": 0, "participant_count": 0,
            "owner_protocol_approved": False, "visual_acceptance": False, "actual_host": "HOLD", "release": "HOLD"}

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[4]
    print(json.dumps(plan(lambda rel: parent.read_local(root, rel)), ensure_ascii=False, indent=2))
