"""PM-035 B15c.1 source-only acceptance planner. Never starts or controls a browser."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Callable

BASE = "d178cfad8a8edb8406397a09ce7c05980c3b59f3"
WORK_ID = "PM035-B15C1-SYMBOL-ACCEPTANCE"
PINS = {
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B10-A3-kandidat.svg': '7421254fc4e3068bd3255d443f8d411e7841e68294ae190fb9c4e7fb77909574',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B10-H4-kandidat.svg': '38ccf04f004511107aa06bb721188632dec7e475c8c0749b159e9012c8214d9b',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B11-B1-kandidat.svg': '0bf56ad6eb617d482cf4326934b176e380fb6396dde94cc8dfd6b45f5655e17b',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B14-C2-kandidat.svg': 'cb9731dea19d656840cfb0271ceb92c580d4237ed4dac5004d6d2d5b2393e814',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B14-D2-kandidat.svg': '2ad5ef883c95b6b90dd7d41aa872f3ac00ef302bbbe64602b8aa69fcba724413',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B14-E2-kandidat.svg': '7530b75235c48e9d8b32a1a9c113f6313f28755155526a4ed8abdc5bc268b969',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B14-F2-kandidat.svg': 'c8fe792b61c278ef76d73449427c7517db75f4a48bbed436f3db28dc781145a0',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B14-G2-kandidat.svg': '4aff64f19458012590d38b223abe066d3313c8b948ecbab6978cddc1392408ab',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/assets/Skogssikt-PM035-B14-I2-kandidat.svg': 'f93da33f843fbcfc7d5f8b879d0435e21715f97700bd53ef9606cae969377d06',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/index.html': 'ef6fd2738cbe056a1caa0c2585d20cf1438ca420e23c8e211cb2d754774aa1df',
    'skogskoll/tests/fixtures/pm035-b15b-symbols/test_fixture.py': '7b2a6a23ef7f2ea87a872e11251f97c82497a39394731f22e3b8bf2e49765b9e',
    'skogskoll/tests/fixtures/pm035-browser-acceptance.cjs': 'd6ecea4429e41a9ce43db0650d492aa4db975f1048d1211bfcb67a2cc14e3e7d',
    'skogskoll/tests/fixtures/pm035-component-font-acceptance.cjs': '8ecd2fecfba5565173f2034edae118d92eaf8c000fb441067ad134c5a0c735df',
}
# Reuse the five existing viewport/text-scale profiles; DPR is a proposed
# explicit input for this new matrix, not a change to the original matrices.
PROFILES = (
    ("mobile-320", 320, 640, 1, 1, "stacked"),
    ("mobile-390", 390, 844, 1, 2, "stacked"),
    ("tablet-768", 768, 1024, 1, 1, "two-column"),
    ("desktop-1440", 1440, 900, 1, 1, "two-column"),
    ("text-stress-390", 390, 844, 2, 2, "stacked"),
)
CHECKS = (
    ("viewport-reflow", "Measure viewport, expected column count and document overflow <= 1 CSS px. Check all rows reachable by normal vertical scroll, no clipping or overlap; do not require all content above the fold."),
    ("image-load-and-size", "Exactly 16 visible fixture img elements when scrolled into view. Each must load, natural size 36x24, correct 36x24 or 72x48 CSS envelope, approved relative path, pixelated rendering; collect DPR and actual CSS size."),
    ("category-and-label", "Seven events in each of flow and legend, two descriptions only in description section. Adjacent visible motif text and decorative empty img alt; inspect reading order and accessible names without duplicate icon announcement."),
    ("status-and-geometry", "All 16 source/status strings visible and separately readable. Independent example geometry and explicit warning visible, no category-only proof of status, no tree descriptions counted as events."),
    ("text-scale-and-contrast", "Record actual applied text scale (2x for stress profile, not DPR). No truncated/clipped labels, vertical scroll works. Measure rendered text/background contrast and note unmeasured icon portions; report failures, do not infer full accessibility."),
    ("isolation-trace", "Need independently enforced no-egress plus complete request/console trace. Only exact fixture and nine local assets authorized; no off-scope URLs, network fetch, script or production access. Missing trace or load/CSP failure is not PASS."),
)
MOTIFS = (
    ("A3", "Avverkningsanmälan", "not performed/completed"),
    ("B1", "Utförd avverkning", "not proof of completion; not generic timber alone"),
    ("C2", "Samråd", "not approval or decision"),
    ("D2", "Naturvårdsbränning", "not active forest fire"),
    ("E2", "Satellitobservation", "not confirmed change"),
    ("F2", "Björk", "not event or other tree alone"),
    ("G2", "Blandskog", "not event or quantitative composition"),
    ("H4", "Skyddat naturområde", "not actual boundary, prohibition or permit"),
    ("I2", "Myndighetsärende", "not decision or permit"),
)
BACKGROUNDS = (("white", "#ffffff", False), ("light-ground", "#dce8d1", False), ("water", "#b9d1da", False), ("grayscale", "#e1e1e1", True))
GATES = (
    "explicit-owner-execution-approval-and-exact-fixture-revision",
    "independently-reviewed-disposable-host-and-browser-provenance",
    "externally-enforced-no-egress-and-bounded-local-transport",
    "process-deadline-and-resource-limit-reviewed",
    "capture-plan-approved-no-real-data",
    "host-HOLD-B2b.2b.5d-resolved-before-actual-run",
)

def verify_sources(read: Callable[[str], bytes]) -> dict[str, str]:
    """Identity check only; no authorization and no browser or network calls."""
    actual = {}
    for rel, expected in PINS.items():
        data = read(rel)
        if not isinstance(data, bytes):
            raise ValueError(f"{rel}: bytes required")
        found = hashlib.sha256(data).hexdigest()
        if found != expected:
            raise ValueError(f"{rel}: source pin mismatch")
        actual[rel] = found
    return actual

def read_local(root: Path, rel: str) -> bytes:
    if rel not in PINS:
        raise ValueError("unapproved source")
    root = root.resolve(strict=True)
    p = root
    for part in Path(rel).parts:
        p = p / part
        if p.is_symlink():
            raise ValueError("symlink not allowed")
    if not p.is_file():
        raise ValueError("regular source required")
    return p.read_bytes()

def matrix():
    rows = []
    for profile, width, height, text_scale, dpr, layout in PROFILES:
        for check, criteria in CHECKS:
            rows.append({"case_id": f"{profile}/{check}", "profile": profile, "check": check,
                         "width": width, "height": height, "text_scale": text_scale, "device_scale_factor": dpr,
                         "expected_layout": layout, "criteria": criteria, "status": "NOT_RUN"})
    return rows

def human_matrix():
    # 72 stimulus cells, NOT 72 participants or completed tests.
    return [{"case_id": f"{id}/{scale}x/{bg}", "candidate": id, "motif": name,
             "scale": scale, "bg": bg, "background_hex": color, "grayscale_presentation_only": gray,
             "semantic_risk": risk, "protocol": "uncued category identification then labelled source/status interpretation; record confusion and unreadability",
             "status": "NOT_RUN"}
            for id, name, risk in MOTIFS for scale in (1, 2) for bg, color, gray in BACKGROUNDS]

def acceptance_plan(read: Callable[[str], bytes]):
    checked = verify_sources(read)
    return {
        "work_id": WORK_ID, "base_commit": BASE, "source_pins": checked,
        "existing_matrices": {"browser_cases": 25, "font_component_units": 10, "unchanged": True, "actual_results_not_inferred": True},
        "browser_cases": matrix(), "human_stimulus_cells": human_matrix(),
        "external_gate_requirements": list(GATES),
        "actual_browser_runs": 0, "human_observations": 0,
        "owner_execution_approval": False, "actual_host": "HOLD",
        "human_sample_size_and_threshold": "PENDING_OWNER_REVIEW",
        "visual_acceptance": False, "release": "HOLD",
    }

def classify_mock(results):
    """Pure synthetic transport rehearsal only. Never accepts actual results or authorizes execution."""
    if type(results) is not list:
        raise ValueError("list required")
    expected = [r["case_id"] for r in matrix()]
    seen = {}
    for row in results:
        if type(row) is not dict or set(row) != {"case_id", "mock_result"}:
            raise ValueError("exact mock schema required")
        cid, result = row["case_id"], row["mock_result"]
        if type(cid) is not str or cid not in expected or cid in seen:
            raise ValueError("unknown or duplicate case")
        if type(result) is not str or result not in ("MOCK_PASS", "MOCK_FAIL"):
            raise ValueError("mock result only; actual results forbidden")
        seen[cid] = result
    if set(seen) != set(expected):
        raise ValueError("incomplete matrix")
    return {"mode": "SYNTHETIC_ONLY", "mock_pass": sum(v == "MOCK_PASS" for v in seen.values()),
            "mock_fail": sum(v == "MOCK_FAIL" for v in seen.values()),
            "actual_browser_runs": 0, "human_observations": 0, "visual_acceptance": False,
            "actual_host": "HOLD", "release": "HOLD"}

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[4]
    print(json.dumps(acceptance_plan(lambda rel: read_local(root, rel)), ensure_ascii=False, indent=2))
