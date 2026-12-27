"""LST-P1b fixed documentary register inspector; no real-data or release gate.

Only the committed JSON is read. No collector, payload, network, customer or
storage operation. Structural checks are not source-field validation.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

REGISTER = Path(__file__).resolve().parents[1] / "docs/LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json"
REGISTER_SHA256 = "94e3fc1ae4b56adc961ff4e210e0ecc263adee5a664d8d006c54a050520ac90a"
MAX_BYTES = 65536
MAIN = "04d941b746e6f56f32da8f7f14e4e1a6b127b82e"
VIEW_COUNTS = {"diary_state": 21, "diary_snapshot": 13, "diary_detail": 17,
               "life_archive": 13, "life_geojson": 9}
PRODUCT_VIEWS = {"diary": ("diary_state", "diary_snapshot", "diary_detail"),
                 "life2taiga": ("life_archive", "life_geojson")}
GATES = frozenset(("authority", "custody", "scope", "coverage", "identity", "dates",
                   "geography", "semantics", "privacy", "freshness", "continuity", "release"))
TYPES = frozenset(("string", "string_or_integer", "date_text", "utc_timestamp", "date_interval",
                   "integer", "number", "digest", "object", "array", "arcgis_polygon", "geojson_polygon"))
BASES = frozenset(("identity_input", "collector_generated", "source_projection",
                   "source_passthrough", "metadata_required"))
MISSING = frozenset(("reject_identity", "hold_scope", "unknown", "exclude_spatial"))
LANES = frozenset(("internal", "restricted", "derived_candidate"))
EVIDENCE = frozenset((*VIEW_COUNTS, "diary_history", "life_history", "diary_rights",
                      "life_rights", "p1a", "d24", "d22b"))
CUSTOMER = {
    "diary": frozenset(("source_label", "scope_freshness", "observation_date", "source_date_label",
                        "decision_date_label", "derived_case_category", "mapped_source_status",
                        "verified_county", "verified_municipality", "uncertain_unlinked_status")),
    "life2taiga": frozenset(("source_label", "scope_freshness", "observation_date",
                            "derived_action_category", "verified_county", "verified_source_area",
                            "approved_derived_polygon", "uncertain_unlinked_status")),
}


def _require(condition, label):
    if not condition:
        raise ValueError(label)


def _keys(value, keys, label):
    _require(type(value) is dict and set(value) == set(keys.split()), label)


def _text(value):
    return type(value) is str and 0 < len(value) <= 1200 and value == value.strip()


def _unique(values, expected, label):
    _require(type(values) is list and all(type(v) is str for v in values), label)
    _require(len(values) == len(set(values)) and set(values) == set(expected), label)


def _pairs(items):
    result = {}
    for key, value in items:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _validate(body):
    _keys(body, "schema id evidence_main scope evidence products views", "root")
    _require(type(body["schema"]) is int and body["schema"] == 1
             and body["id"] == "lst-p1b-field-quality-register-v1"
             and body["evidence_main"] == MAIN and body["scope"] == "documentary_only", "schema")
    _require(type(body["evidence"]) is dict and set(body["evidence"]) == EVIDENCE, "evidence IDs")
    for name, row in body["evidence"].items():
        _keys(row, "path git_blob kind", "evidence")
        path, digest = row["path"], row["git_blob"]
        _require(_text(path) and re.fullmatch(r"(?:scripts|docs)/[A-Za-z0-9_./-]+", path)
                 and ".." not in path.split("/") and "//" not in path
                 and type(digest) is str and re.fullmatch(r"[0-9a-f]{40}", digest), "evidence pin")
        kind = ("collector_code" if name in VIEW_COUNTS else
                "historical_metadata" if name.endswith("_history") else
                "historical_rights" if name.endswith("_rights") else
                "documentary" if name == "p1a" else "synthetic")
        _require(row["kind"] == kind, "evidence kind")
    _require(type(body["products"]) is dict and set(body["products"]) == set(PRODUCT_VIEWS), "products")
    _require(type(body["views"]) is dict and set(body["views"]) == set(VIEW_COUNTS), "views")
    for product, row in body["products"].items():
        _keys(row, "views rights_evidence rights_status history proposed_customer_fields current_freshness "
              "current_coverage current_custody freshness_limit gates decision", "product")
        _unique(row["views"], PRODUCT_VIEWS[product], "product views")
        _unique(row["proposed_customer_fields"], CUSTOMER[product], "customer field allowlist")
        stem = "diary" if product == "diary" else "life"
        rights = ("historical_favorable_bounded_method_and_privacy_unresolved" if stem == "diary"
                  else "layer_owner_and_terms_unresolved")
        _require(row["rights_evidence"] == stem + "_rights" and row["rights_status"] == rights, "rights")
        _require(all(row[k] == "unknown" for k in ("current_freshness", "current_coverage", "current_custody"))
                 and row["freshness_limit"] is None and row["decision"] == "HOLD", "current authority")
        hist = row["history"]
        _keys(hist, "evidence kind successful_output_commits file_entries distinct_blobs unique_metadata_bytes "
              "utc_gap_dates failed_diagnostic_date", "history")
        expected = ((20, 60, 60, 702678205, ["2026-12-15"], "2026-12-16") if stem == "diary"
                    else (27, 81, 79, 10140964, ["2026-12-01", "2026-12-14"], None))
        numeric = tuple(hist[k] for k in ("successful_output_commits", "file_entries", "distinct_blobs",
                                         "unique_metadata_bytes"))
        _require(all(type(v) is int for v in numeric) and numeric == expected[:4]
                 and hist["utc_gap_dates"] == expected[4] and hist["failed_diagnostic_date"] == expected[5]
                 and hist["evidence"] == stem + "_history"
                 and hist["kind"] == "historical_git_metadata_only", "historical scope")
        gates = row["gates"]
        _require(type(gates) is list and len(gates) == len(GATES), "gate count")
        ids = []
        allowed_evidence = {"p1a", stem + "_history", stem + "_rights"}
        if stem == "diary":
            allowed_evidence |= {"d24", "d22b"}
        for gate in gates:
            _keys(gate, "id condition evidence current", "gate")
            ids.append(gate["id"])
            refs = gate["evidence"]
            _require(_text(gate["condition"]) and gate["current"] == "unknown"
                     and type(refs) is list and all(type(x) is str for x in refs)
                     and len(refs) == len(set(refs)) and "p1a" in refs
                     and set(refs) <= allowed_evidence, "gate evidence")
            if gate["id"] in {"authority", "privacy", "release"}:
                _require(stem + "_rights" in refs, "rights gate scope")
            if gate["id"] in {"custody", "coverage", "freshness"}:
                _require(stem + "_history" in refs, "history gate scope")
        _unique(ids, GATES, "gate IDs")
    for view, row in body["views"].items():
        _keys(row, "product evidence fields", "view")
        _require(row["product"] in PRODUCT_VIEWS and view in PRODUCT_VIEWS[row["product"]]
                 and row["evidence"] == view, "view scope")
        fields = row["fields"]
        _require(type(fields) is list and len(fields) == VIEW_COUNTS[view], "field count")
        seen = set()
        for field in fields:
            _keys(field, "path expected_type basis on_missing display_lane current_population check", "field")
            path = field["path"]
            _require(_text(path) and path not in seen and _text(field["check"]), "field identity")
            seen.add(path)
            _require(field["expected_type"] in TYPES and field["basis"] in BASES
                     and field["on_missing"] in MISSING and field["display_lane"] in LANES
                     and field["current_population"] == "unknown", "field status")
            if ("sender_recipient" in path or "Avsändare/mottagare" in path
                    or path in {"columns", "links", "public_case_url", "features[].attributes", "features[].properties"}):
                _require(field["display_lane"] == "restricted", "restricted field")
            if view == "diary_detail":
                _require(field["display_lane"] != "derived_candidate", "detail customer leak")
            if field["basis"] == "metadata_required":
                _require(view == "life_archive", "metadata field scope")
    return body


def decode(raw):
    """Fixed identity only. A changed register needs a new review/version/pin."""
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "register bounds")
    _require(hashlib.sha256(raw).hexdigest() == REGISTER_SHA256, "register pin")
    return _validate(json.loads(raw, object_pairs_hook=_pairs,
                                parse_constant=lambda value: _require(False, "nonfinite JSON")))


def report():
    """Summarize documentary inventory; never evaluate real release eligibility."""
    with REGISTER.open("rb") as stream:
        body = decode(stream.read(MAX_BYTES + 1))
    products = {}
    for product, row in body["products"].items():
        fields = [f for view in row["views"] for f in body["views"][view]["fields"]]
        products[product] = {
            "views": len(row["views"]), "fields": len(fields),
            "field_lanes": dict(Counter(f["display_lane"] for f in fields)),
            "actual_population_unknown": len(fields),
            "proposed_customer_fields": len(row["proposed_customer_fields"]),
            "unresolved_gates": len(row["gates"]), "decision": "HOLD",
        }
    return {"scope": "documentary_only", "register_sha256": REGISTER_SHA256,
            "products": products, "decision": "HOLD",
            "source_access_allowed": False, "private_access_allowed": False,
            "real_data_evaluation_allowed": False, "production_allowed": False,
            "customer_display_allowed": False, "notifications_allowed": False}
