"""B15c.3a-R: source-only presentation order and neutral scenario rehearsal.

The older schedule remains immutable. No participant/runtime/data admission.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

BASE = "7962d3da09b84fa95414af3cb44eaffda8ca9dbb"
REVISION = "B15c.3a-R"
OLD_SHA256 = "a77aa3cad5d2973637d55a80d09b7d0b12e283b9a828e4baf8d8cc38abef99c8"

def verify_legacy(data):
    if type(data) is not bytes or hashlib.sha256(data).hexdigest() != OLD_SHA256:
        raise ValueError("recognition plan drift")

old_path = Path(__file__).with_name("recognition_plan.py")
if old_path.is_symlink() or not old_path.is_file():
    raise ValueError("regular legacy source required")
verify_legacy(old_path.read_bytes())
import recognition_plan as old
if Path(old.__file__).resolve() != old_path.resolve():
    raise ValueError("unexpected legacy module")

# Fixed candidate order obtained by offline search (no solver dependency).
# Every position in each block has all 8 size/background combinations.
# Not randomized participant assignment or statistical independence.
ORDER = (
    (
        (2, 0, 7, 3, 5, 8, 1, 6, 4),
        (7, 1, 2, 5, 6, 0, 3, 4, 8),
        (5, 4, 0, 2, 1, 3, 8, 7, 6),
        (8, 6, 1, 7, 5, 3, 4, 0, 2),
        (1, 3, 5, 4, 0, 6, 2, 8, 7),
        (4, 0, 3, 8, 1, 7, 6, 2, 5),
        (6, 5, 8, 3, 4, 1, 7, 2, 0),
        (7, 5, 6, 0, 2, 4, 1, 3, 8),
    ),
    (
        (5, 3, 4, 1, 2, 8, 0, 6, 7),
        (0, 2, 3, 8, 7, 6, 5, 4, 1),
        (4, 8, 2, 5, 6, 0, 7, 1, 3),
        (3, 7, 8, 1, 4, 2, 6, 5, 0),
        (8, 4, 7, 0, 3, 5, 2, 1, 6),
        (3, 2, 6, 7, 8, 0, 4, 5, 1),
        (1, 8, 5, 6, 3, 2, 0, 7, 4),
        (0, 6, 5, 4, 7, 1, 8, 3, 2),
    ),
)

NEUTRAL_UNCUED = "Vad tror du att symbolen betyder?"
NEUTRAL_LABELLED = "Vad kan du utläsa av symbolen och texten? Vad vet du fortfarande inte?"
# Separate proposed synthetic prompts after the two primary phases; answers
# are reviewer-only targets, never participant cues. No images or live data.
SCENARIOS = (
    ("S01", ("A3",), "Vad föreställer de olika delarna?", "axe recognition; standing tree"),
    ("S02", ("H4",), "Vad föreställer de olika delarna?", "hand recognition; tree"),
    ("S03", ("A3", "B1"), "Vad har hänt i de här två fiktiva fallen, och vad är fortfarande okänt?", "planned versus reported completed; icon alone not proof"),
    ("S04", ("C2", "I2"), "Vad kan du säga om ärendenas status och vad återstår?", "consultation and authority case are not approval/decision"),
    ("S05", ("H4",), "Vilken information om området kan du utläsa här, och vad saknas?", "symbol alone is not exact area boundary"),
    ("S06", ("D2",), "Vad visar den fiktiva uppgiften och vad är okänt?", "conservation burn not active wildfire"),
    ("S07", ("E2",), "Vad visar den fiktiva uppgiften och vad är okänt?", "satellite observation not confirmed change"),
    ("S08", ("F2", "G2"), "Vad beskriver symbolerna och vad kan du inte dra slutsats om?", "tree description not event or exact mix"),
)

def diagnostics(rows):
    by_position = Counter((r["block"], r["uncued_position"], r["scale"], r["background"]) for r in rows)
    motif_position = Counter((r["candidate"], r["uncued_position"]) for r in rows)
    cell_position = Counter((r["cell_id"], r["uncued_position"]) for r in rows)
    return {
        "position_sizes": [[sum(r["uncued_position"] == p and r["scale"] == s for r in rows) for s in (1, 2)] for p in range(1, 10)],
        "block_position_condition_coverage": len(by_position),
        "block_position_condition_max": max(by_position.values()),
        "motif_positions_covered": len(motif_position),
        "motif_position_max": max(motif_position.values()),
        "motif_positions_at_three": sum(v == 3 for v in motif_position.values()),
        "same_position_cell_repeats": sum(v - 1 for v in cell_position.values()),
    }

def schedule(order=ORDER):
    historical = old.schedule()
    slots = sorted({r["slot_id"] for r in historical})
    if type(order) is not tuple or len(order) != 2 or any(type(b) is not tuple or len(b) != 8 for b in order):
        raise ValueError("two exact blocks required")
    table = {(r["slot_id"], r["candidate"]): r for r in historical}
    revised = []
    for b, block in enumerate(order):
        for s, row in enumerate(block):
            if type(row) is not tuple or len(row) != 9 or any(type(x) is not int for x in row) or set(row) != set(range(9)):
                raise ValueError("nine unique motif indices required")
            slot = slots[b * 8 + s]
            for p, ix in enumerate(row, start=1):
                revised.append({**table[slot, old.MOTIF_IDS[ix]], "uncued_position": p})
    # Explicit checks on the joint distribution, not just marginal totals.
    d = diagnostics(revised)
    if (len(revised) != 144 or d["position_sizes"] != [[8, 8]] * 9
            or d["block_position_condition_coverage"] != 144 or d["block_position_condition_max"] != 1
            or d["motif_positions_covered"] != 81 or d["motif_position_max"] > 3
            or d["motif_positions_at_three"] > 2 or d["same_position_cell_repeats"] > 1):
        raise ValueError("order balance outside proposed limits")
    return revised

def plan(read):
    inherited = old.plan(read)
    revised = schedule()
    return {**inherited, "work_id": "PM035-B15C3A-R", "base_commit": BASE, "revision": REVISION,
            "legacy_recognition_sha256": OLD_SHA256, "assignments": revised,
            "historical_diagnostics": diagnostics(old.schedule()), "revised_diagnostics": diagnostics(revised),
            "neutral_uncued": NEUTRAL_UNCUED, "neutral_labelled": NEUTRAL_LABELLED,
            "proposed_scenarios": [{"id": a, "motifs": b, "question": c, "reviewer_only_target": d,
                                    "status": "NOT_RUN"} for a,b,c,d in SCENARIOS],
            "scenario_observations": 0, "participant_randomization_approved": False,
            "free_text_collection_allowed": False, "threshold_role": "PROPOSED_TRIAGE_ONLY"}

def score_mock(rows, revision):
    if revision != REVISION:
        raise ValueError("explicit revised mock revision required")
    # Allocation identity unchanged, only order. Legacy refuses actual/partial
    # responses, extra fields and non-MOCK enums.
    schedule()
    return {**old.score_mock(rows), "revision": REVISION, "threshold_role": "PROPOSED_TRIAGE_ONLY",
            "scenario_observations": 0}

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[4]
    print(json.dumps(plan(lambda rel: old.parent.read_local(root, rel)), ensure_ascii=False, indent=2))
