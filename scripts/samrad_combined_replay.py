"""Synthetic-only combined replay composition; no filesystem/network/CLI.

This rehearses the ordering and fail-closed gates before a separately bound
real transport, host, schema and dependency contract. No activation authority.
"""
from datetime import datetime
import math

from .samrad_archive_receipt import decode, sha, canonical
from .samrad_compatibility_audit import (get_verified, OID, MAX_BLOB, REPOSITORY)
from .samrad_combined_reader import MAX_RAW_BYTES, MAX_HISTORY_BYTES, HISTORY
from .samrad_profile_cohort import validate_cohort, MAX_METADATA
from .samrad_history_audit import validate_bundle_pin
from .samrad_dual_profile_audit import aggregate_dual_profile, NATIVE_PROFILE, LEGACY_PROFILE
from .samrad_snapshot_reader import timestamp_name
from .samrad_archive_custody import PREFIX
from .samrad_history_parity import (project_positive_witnesses, project_bundle,
                                    compare_identity_support, _projection, MAX_IDENTITIES)
from .samrad_history_semantic import compare_native_semantics
from .samrad_history_links import compare_spatial_links

SYNTHETIC_SCOPE = sha(canonical({"synthetic": True}))
EXPECTED = {NATIVE_PROFILE: 21, LEGACY_PROFILE: 24}
PLANNED = ("data/latest.json", HISTORY)
MAX_NODES = 2_000_000
MAX_DEPTH = 64
MAX_SCALAR_BYTES = 64 * 1024 * 1024


def need(ok):
    if not ok:
        raise ValueError("combined_replay_hold")


def account(value, budget):
    """Count parsed JSON nodes/scalar bytes cumulatively, not an RSS estimate.

    No serialization or unbounded traversal stack. Decode/builder allocation
    may precede this check; hard process limits must independently apply.
    """
    def visit(v, depth):
        need(depth <= MAX_DEPTH)
        budget["nodes"] += 1
        need(budget["nodes"] <= MAX_NODES)
        if type(v) is dict:
            for k, item in v.items():
                need(type(k) is str)
                visit(k, depth + 1)
                visit(item, depth + 1)
        elif type(v) is list:
            for item in v:
                visit(item, depth + 1)
        elif type(v) is str:
            budget["scalar_bytes"] += len(v.encode("utf-8"))
        elif v is None or type(v) in (bool, int, float):
            need(type(v) is not float or math.isfinite(v))
            budget["scalar_bytes"] += len(str(v))
        else:
            need(False)
        need(budget["scalar_bytes"] <= MAX_SCALAR_BYTES)
    visit(value, 0)


def rehearsal(pins_raw, cohort_raw, bundle_pin_raw, context_raw, *,
              digests, fixture_reader, builder, schema_check, canonical_hash, usable_case_number):
    """Only synthetic year-2000 metadata and scope; injectable offline seams.

    Digest binding is structural evidence, not owner approval. Schema checker
    must return exact True; fixture callers may use a stub, never a real claim.
    """
    report = _report()
    try:
        need(type(digests) is tuple and len(digests) == 4)
        routes = validate_cohort(pins_raw, cohort_raw, approved_pins_sha256=digests[0],
                                 approved_cohort_sha256=digests[1])
        pins = decode(pins_raw)
        need(pins["main"] == "a"*40 and pins["protected_seed"] == "b"*40
             and pins["scope_hash"] == SYNTHETIC_SCOPE
             and len(routes) == 45 and all(path.startswith(PREFIX + "samrad_2000")
                                           for path in routes))
        need({p: sum(row["profile"] == p for row in routes.values())
              for p in EXPECTED} == EXPECTED)
        retained_pin = validate_bundle_pin(bundle_pin_raw, approved_bundle_sha256=digests[2],
                                pins_sha256=digests[0], cohort_sha256=digests[1])
        need(type(context_raw) is bytes and 0 < len(context_raw) <= MAX_METADATA
             and sha(context_raw) == digests[3])
        context = decode(context_raw)
        need(set(context) == {"synthetic", "prior_digests", "planned", "retained_sha256"}
             and context["synthetic"] is True and context["prior_digests"] == list(digests[:3])
             and isinstance(context["retained_sha256"], str)
             and len(context["retained_sha256"]) == 64)
        planned = context["planned"]
        need(type(planned) is list and tuple(e["path"] for e in planned) == PLANNED)
        for e in planned:
            need(set(e) == {"path", "blob", "bytes"} and isinstance(e["blob"], str)
                 and OID.fullmatch(e["blob"]) and type(e["bytes"]) is int
                 and 0 < e["bytes"] <= (MAX_HISTORY_BYTES if e["path"] == HISTORY else MAX_BLOB))
        roster = pins["archives"] + pins["legacy"] + [retained_pin] + planned
        need(len(roster) == len({e["path"] for e in roster}) == len({e["blob"] for e in roster}) == 50
             and sum(e["bytes"] for e in roster) <= MAX_RAW_BYTES)
        need(all(callable(f) for f in (fixture_reader, builder, schema_check, canonical_hash, usable_case_number)))

        return _pipeline(pins_raw, cohort_raw, digests, routes, roster, retained_pin, planned,
                         context["retained_sha256"], fixture_reader, builder, schema_check,
                         canonical_hash, usable_case_number, synthetic=True)
    except Exception:
        return report


def _report():
    return {"status": "HOLD", "execution_status": "HOLD", "reason": "metadata_hold",
              "attempted_reads": 0, "native_replayed": 0, "legacy_witnesses": 0,
              "profile": None, "identity": None, "semantic": None, "links": None,
              "data_read_authorized": False, "publication_authorized": False,
              "absence_authorized": False, "baseline_authorized": False,
              "event_authorized": False, "runner_attested": False,
              "real_replay_resource_fit": "NOT_QUALIFIED"}


def _pipeline(pins_raw, cohort_raw, digests, routes, roster, retained_pin, planned,
              retained_sha256, fixture_reader, builder, schema_check,
              canonical_hash, usable_case_number, *, synthetic):
    """Common gate sequence; callers must authenticate their own metadata first."""
    report = _report()
    budget = {"nodes": 0, "scalar_bytes": 0}
    try:
        def read(entry):
            n = report["attempted_reads"]
            need(n < len(roster) and entry == roster[n])
            report["attempted_reads"] += 1
            return fixture_reader(entry)

        native = []
        sets = {p: [set(), set(), set()] for p in EXPECTED}
        seen = set()

        def witness(profile, payload):
            path = PREFIX + timestamp_name(payload["checked_at"])
            need(path not in seen and routes[path]["profile"] == profile)
            seen.add(path)
            account(payload, budget)
            p = project_positive_witnesses((payload,), canonical_hash=canonical_hash,
                                          usable_case_number=usable_case_number)
            for target, label in zip(sets[profile], ("versions", "events", "links"), strict=True):
                target.update(getattr(p, label))
                need(len(target) <= MAX_IDENTITIES)
            if profile == NATIVE_PROFILE:
                native.append((path, payload))
            else:
                report["legacy_witnesses"] += 1

        report["reason"] = "profile_hold"
        profile = aggregate_dual_profile(pins_raw, cohort_raw, approved_pins_sha256=digests[0],
            approved_cohort_sha256=digests[1], reader_factory=lambda: read, observe_qualified=witness)
        report["profile"] = profile
        need(profile["status"] == "PASS_PROFILE_DIAGNOSTIC_ONLY" and len(native) == 21
             and report["legacy_witnesses"] == 24 and seen == set(routes)
             and report["attempted_reads"] == 47)
        report["reason"] = "retained_or_identity_hold"
        raw = get_verified(retained_pin, read)
        need(sha(raw) == retained_sha256)
        retained = decode(raw)
        account(retained, budget)
        need(schema_check(retained) is True)
        identity = compare_identity_support(_projection(*sets[NATIVE_PROFILE]),
                  _projection(*sets[LEGACY_PROFILE]), project_bundle(retained))
        report["identity"] = identity
        need(identity["status"] == "PASS_IDENTITY_SUPPORT_ONLY"
             and report["attempted_reads"] == 48)
        # No removal or reinterpretation of retained legacy-only rows.
        # Full semantic comparison below must still hold if such rows differ.
        report["reason"] = "planned_context_hold"
        latest, history = [decode(get_verified(e, read)) for e in planned]
        account(latest, budget)
        account(history, budget)
        need(report["attempted_reads"] == 50 and isinstance(latest.get("checked_at"), str))
        if synthetic:
            need(latest["checked_at"].startswith("2000-") and
                 datetime.fromisoformat(latest["checked_at"].replace("Z", "+00:00")).year == 2000)
        report["reason"] = "builder_or_schema_hold"
        report["native_replayed"] = len(native)
        replay = builder(latest, history, samrad=None, samrad_snapshots=native)
        account(replay, budget)
        need(schema_check(replay) is True)
        report["reason"] = "semantic_hold"
        report["semantic"] = compare_native_semantics(replay, retained)
        need(report["semantic"]["status"] == "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY")
        report["reason"] = "links_hold"
        report["links"] = compare_spatial_links(replay, retained)
        need(report["links"]["status"] == "PASS_SCOPED_LINK_SUPPORT_ONLY")
        report.update(status="PASS_SYNTHETIC_COMPOSITION_ONLY" if synthetic else "PASS_STAGED_EXACT_COMPOSITION_ONLY",
                      reason="all_scoped_gates_pass",
                      parsed_budget=budget)
    except Exception:
        pass
    return report
