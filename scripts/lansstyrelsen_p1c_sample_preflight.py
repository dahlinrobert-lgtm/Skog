"""Fixed documentary P1c sample plan and inert synthetic ranking rehearsal.

Does not read historical payloads, classify titles, call providers, establish
custody, or implement an actual-data sampling/admission path.
"""
from collections import Counter
import hashlib
import hmac
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PLAN = "docs/LANSSTYRELSEN_NATURE_P1C_SAMPLE_PREFLIGHT_V1.json"
LIFE = "docs/LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A2_MANIFEST_2026-12-27.json"
DIARY = "docs/LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_MANIFEST_2026-12-27.json"
PINS = {
    PLAN: "64c6f3620ed38f86193308fb801d6bc93e9d57f4d8cb1c264ca501766ae241c4",
    LIFE: "2fb4f2cc8c8f1177ba9cacb343d471129801923841439e54c33027df3c365f7a",
    DIARY: "69a8892520b7e424cb13964c8fe9e900dd128a5705aaa78ff9560418cef44ca8",
}
GIT_PINS = {LIFE: "c15c1998626d4476f1f2d6ec0271202470c7b220",
            DIARY: "0cb7cd7e3fa1eac046c429ebdcdb5dd2825fd144"}
SOURCES = {"life2taiga": LIFE, "diary": DIARY}
STRATA = {"life2taiga": ("geometry_object", "geometry_null_or_missing", "geometry_nonobject", "geometry_indeterminate"),
          "diary": ("nature_only", "water_only", "both", "unknown_or_other")}
GATES = ("scope_and_owner", "rights_and_purpose", "privacy_and_minimization",
         "route_hard_limits", "exact_raw_identity", "private_create_only_readback",
         "decoded_parser_bounds", "frame_identity_and_coverage", "independent_metric_review", "separate_release")
MAX_DOC_BYTES = 65536
MAX_SYNTHETIC_ROWS = 256
PER_STRATUM = 8
SYNTHETIC_KEY = b"explicitly-invented-lst-p1c-v1-never-use-for-real-data"


def _require(ok, label):
    if not ok:
        raise ValueError(label)


def _keys(row, keys, label):
    _require(type(row) is dict and set(row) == set(keys.split()), label)


def _pairs(items):
    output = {}
    for key, value in items:
        _require(key not in output, "duplicate JSON key")
        output[key] = value
    return output


def decode(raw, path):
    _require(path in PINS and type(raw) is bytes and 0 < len(raw) <= MAX_DOC_BYTES
             and hashlib.sha256(raw).hexdigest() == PINS[path], "document pin or bounds")
    if path in GIT_PINS:
        git_hash = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        _require(git_hash == GIT_PINS[path], "document Git blob pin")
    return json.loads(raw, object_pairs_hook=_pairs)


def read_pinned(path):
    _require(path in PINS, "unrecognized documentary path")
    with (ROOT / path).open("rb") as stream:
        return decode(stream.read(MAX_DOC_BYTES + 1), path)


def validate(plan, manifests):
    _keys(plan, "schema id evidence_main scope order products common sample gates gate_status decision", "plan")
    _require(type(plan["schema"]) is int and plan["schema"] == 1
             and plan["id"] == "lst-p1c-preflight-historical-sample-v1"
             and plan["evidence_main"] == "96252b332a7df6c372242f388b30185482459105"
             and plan["scope"] == "documentary_synthetic_only"
             and plan["order"] == ["life2taiga", "diary"]
             and plan["decision"] == "HOLD" and plan["gate_status"] == "unknown"
             and plan["gates"] == list(GATES), "plan scope")
    _require(type(plan["products"]) is dict and set(plan["products"]) == set(SOURCES)
             and type(manifests) is dict and set(manifests) == set(SOURCES), "product scope")
    common = plan["common"]
    _keys(common, "mode independent_owner_approval_per_product current_authorization actual_attempt_budget "
          "actual_raw_byte_budget actual_wire_byte_budget actual_deadline_seconds approved_transport "
          "approved_private_destination approved_retention independent_reviewer actual_expected_frame_rows "
          "source_freshness_limit decision", "common")
    _require(common["mode"] == "historical_only" and common["independent_owner_approval_per_product"] is True
             and common["current_authorization"] is False
             and type(common["actual_attempt_budget"]) is int and common["actual_attempt_budget"] == 0
             and type(common["actual_raw_byte_budget"]) is int and common["actual_raw_byte_budget"] == 0
             and common["decision"] == "HOLD", "authority")
    _require(all(common[key] is None for key in ("actual_wire_byte_budget", "actual_deadline_seconds",
              "approved_transport", "approved_private_destination", "approved_retention",
              "independent_reviewer", "actual_expected_frame_rows", "source_freshness_limit")), "unqualified controls")
    sample = plan["sample"]
    _keys(sample, "algorithm per_stratum_proposed_max per_product_proposed_max seed_commitment_required_before_decode "
          "actual_key_commitment synthetic_frame_max no_refill unknown_stratum_retained frame_conflict unknown_counts", "sample")
    _require(sample["algorithm"] == "domain_separated_hmac_sha256_rank_without_replacement"
             and type(sample["per_stratum_proposed_max"]) is int and sample["per_stratum_proposed_max"] == PER_STRATUM
             and type(sample["per_product_proposed_max"]) is int and sample["per_product_proposed_max"] == 32
             and sample["seed_commitment_required_before_decode"] is True and sample["actual_key_commitment"] is None
             and type(sample["synthetic_frame_max"]) is int and sample["synthetic_frame_max"] == MAX_SYNTHETIC_ROWS
             and sample["no_refill"] is True and sample["unknown_stratum_retained"] is True
             and sample["frame_conflict"] == sample["unknown_counts"] == "HOLD", "sampling proposal")
    for product, row in plan["products"].items():
        _keys(row, "manifest candidate excluded_siblings candidate_role rights_evidence rights_status frame_kind strata "
              "proposed_max_decoded_bytes proposed_max_frame_rows proposed_max_attempts_per_separate_future_grant "
              "proposed_max_exact_raw_bytes_per_separate_future_grant current_content_count production_decision", "product")
        pin = row["manifest"]
        _keys(pin, "path sha256 git_blob", "manifest pin")
        path = SOURCES[product]
        _require(pin == {"path": path, "sha256": PINS[path], "git_blob": GIT_PINS[path]}, "manifest scope")
        old = manifests[product]
        _require(old["raw_payloads_retrieved"] is False and len(old["records"]) == (27 if product == "life2taiga" else 20),
                 "metadata only")
        # Earliest exact successful metadata record already predeclared by C1c.0.
        first = old["records"][0]
        obj = first["files"][0]
        expected_path = "current.json.gz" if product == "life2taiga" else "state.json"
        _require(obj["path"] == expected_path and obj["mode"] == "100644" and obj["type"] == "blob", "object type")
        expected = {"run_id": first["run_id"], "run_observed_at": first["observed_at"], "commit": first["commit"],
                    "path": obj["path"], "git_blob": obj["sha"], "advertised_raw_bytes": obj["size"]}
        _keys(row["candidate"], "run_id run_observed_at commit path git_blob advertised_raw_bytes", "candidate")
        _require(row["candidate"] == expected and type(row["candidate"]["advertised_raw_bytes"]) is int
                 and row["excluded_siblings"] == [x["path"] for x in first["files"][1:]],
                 "candidate or sibling scope")
        size = 360207 if product == "life2taiga" else 7990770
        _require(obj["size"] == size and type(row["proposed_max_exact_raw_bytes_per_separate_future_grant"]) is int
                 and row["proposed_max_exact_raw_bytes_per_separate_future_grant"] == size
                 and type(row["proposed_max_attempts_per_separate_future_grant"]) is int
                 and row["proposed_max_attempts_per_separate_future_grant"] == 1
                 and type(row["proposed_max_frame_rows"]) is int and row["proposed_max_frame_rows"] == 10000
                 and type(row["proposed_max_decoded_bytes"]) is int
                 and row["proposed_max_decoded_bytes"] == (16777216 if product == "life2taiga" else size)
                 and row["strata"] == list(STRATA[product]) and row["current_content_count"] is None
                 and row["production_decision"] == "HOLD", "proposal bounds/status")
        role = ("identity_canary_then_separately_approved_content_frame" if product == "life2taiga"
                else "separate_state_only_candidate_after_life_decision")
        rights = ("docs/source-rights-reviews/2026-11-29-life2taiga.md" if product == "life2taiga"
                  else "docs/LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md")
        status = ("layer_owner_and_terms_unresolved" if product == "life2taiga"
                  else "historical_favorable_bounded_method_and_privacy_unresolved")
        kind = ("archive_feature_rows_not_geojson" if product == "life2taiga"
                else "materialized_scoped_case_state_not_run_result")
        _require(row["candidate_role"] == role and row["rights_evidence"] == rights
                 and row["rights_status"] == status and row["frame_kind"] == kind, "product separation")
    return plan


def report():
    plan = validate(read_pinned(PLAN), {p: read_pinned(path) for p, path in SOURCES.items()})
    return {"scope": plan["scope"], "decision": "HOLD", "actual_attempts": 0, "actual_raw_bytes": 0,
            "candidate_metadata_bytes": {p: r["candidate"]["advertised_raw_bytes"] for p, r in plan["products"].items()},
            "gates_unresolved_per_product": len(GATES), "proposed_manual_sample_max_per_product": 32,
            "actual_frame_counts": None, "source_access_allowed": False, "private_access_allowed": False,
            "actual_payload_allowed": False, "production_allowed": False, "notifications_allowed": False}


def synthetic_rank(product, rows, declared_count, complete):
    """Pure selection on explicitly invented IDs only; not a real-data selector.

    All frame rows are validated before ranking. No replacement, no refill,
    no inference from a missing/empty/partial frame. Outputs synthetic IDs only.
    """
    _require(product in STRATA and type(rows) is list and type(declared_count) is int
             and 0 <= declared_count <= MAX_SYNTHETIC_ROWS and len(rows) == declared_count
             and complete is True, "synthetic frame incomplete or bounds")
    buckets = {stratum: [] for stratum in STRATA[product]}
    seen = set()
    for row in rows:
        _require(type(row) is tuple and len(row) == 2, "synthetic row")
        token, stratum = row
        _require(type(token) is str and re.fullmatch(r"SYN-[0-9]{4}", token)
                 and token not in seen and type(stratum) is str and stratum in buckets, "synthetic identity/stratum")
        seen.add(token)
        buckets[stratum].append(token)
    def ranked(stratum, tokens):
        def rank(token):
            domain = f"lst-p1c-v1|{product}|{stratum}|{token}".encode("ascii")
            return hmac.new(SYNTHETIC_KEY, domain, hashlib.sha256).digest(), token
        return sorted(tokens, key=rank)[:PER_STRATUM]
    selected = {name: ranked(name, items) for name, items in buckets.items()}
    return {"scope": "synthetic_only", "decision": "HOLD", "frame_counts": {n: len(v) for n, v in buckets.items()},
            "selected": selected, "selected_count": sum(map(len, selected.values())),
            "not_assessable": [name for name, items in buckets.items() if not items],
            "actual_sample_allowed": False, "production_allowed": False}
