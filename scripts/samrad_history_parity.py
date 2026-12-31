"""Offline S3d.4a identity-support comparison; no I/O, event creation or authority.

Callers must separately authenticate exact archive membership, payload profile,
scope, retained bundle identity and resource bounds. This module is not a
reader or production parity claim. Legacy positive witnesses remain separate.
"""
from dataclasses import dataclass
import re

SOURCE = "skogsstyrelsen.samrad"
LAYERS = ("points", "lines", "areas")
EVENT_PREFIX = "samrad-case:"
HEX64 = re.compile(r"[0-9a-f]{64}")
EVENT = re.compile(r"samrad-case:[0-9a-f]{20}")
MAX_IDENTITIES = 250_000


def need(ok):
    if not ok:
        raise ValueError("identity projection HOLD")


@dataclass(frozen=True)
class Projection:
    versions: frozenset
    events: frozenset
    links: frozenset


def _projection(versions, events, links):
    need(all(len(x) <= MAX_IDENTITIES for x in (versions, events, links)))
    for v in versions:
        need(isinstance(v, tuple) and len(v) == 3 and v == _version(v[1], v[2]))
    need(all(isinstance(e, str) and EVENT.fullmatch(e) for e in events))
    need(all(isinstance(link, tuple) and len(link) == 2 for link in links))
    ids = {x[0] for x in versions}
    need(len(ids) == len(versions))
    need(all(event in events and obs in ids for event, obs in links))
    need({event for event, _ in links} == events)
    need({obs for _, obs in links} == ids)
    return Projection(frozenset(versions), frozenset(events), frozenset(links))


def _version(record, hash_value):
    need(isinstance(record, str) and any(record.startswith(x + ":") and len(record) > len(x) + 1
                                          for x in LAYERS))
    need(isinstance(hash_value, str) and HEX64.fullmatch(hash_value))
    return (f"obs:{SOURCE}:{record}:{hash_value[:16]}", record, hash_value)


def project_positive_witnesses(payloads, *, canonical_hash, usable_case_number):
    """Project already qualified rows using the actual event builder's identity helpers.

    Use separately for native and legacy. No source runs, geometry, event
    status, first/last timestamps, absence, baseline or publication inferred.
    Only in-memory identity/version/link support; never log this projection.
    """
    versions, events, links = set(), set(), set()
    for payload in payloads:
        need(isinstance(payload, dict) and payload.get("source_id") == SOURCE)
        layers = payload.get("layers")
        need(isinstance(layers, dict) and set(layers) == set(LAYERS))
        for layer in LAYERS:
            features = layers[layer].get("features")
            need(isinstance(features, list))
            seen = set()
            for feature in features:
                need(isinstance(feature, dict))
                props = feature.get("properties") or {}
                need(isinstance(props, dict))
                oid = feature.get("id")
                if oid in (None, ""):
                    oid = props.get("ObjectId")
                if oid in (None, ""):
                    oid = props.get("OBJECTID")
                need(type(oid) in (str, int) and oid != "")
                record = f"{layer}:{oid}"
                need(record not in seen)
                seen.add(record)
                version = _version(record, canonical_hash(feature))
                case = usable_case_number(props.get("Beteckn"))
                uuid = str(props.get("UUID") or "").strip()
                group = (f"case:{case.casefold()}" if case else f"uuid:{uuid.casefold()}"
                         if uuid else f"feature:{record}")
                event = EVENT_PREFIX + canonical_hash(group)[:20]
                need(EVENT.fullmatch(event))
                versions.add(version)
                events.add(event)
                links.add((event, version[0]))
                need(all(len(x) <= MAX_IDENTITIES for x in (versions, events, links)))
    return _projection(versions, events, links)


def project_bundle(bundle):
    """Project existing builder output, not raw records; unrelated sources excluded.

    Require each Samråd observation id to match its full content hash, and
    each Samråd evidence edge to join existing Samråd event and observation.
    """
    need(isinstance(bundle, dict))
    for key in ("observations", "events", "evidence"):
        need(isinstance(bundle.get(key), list))
    versions, events, links = set(), set(), set()
    for row in bundle["observations"]:
        need(isinstance(row, dict))
        if row.get("source_id") != SOURCE:
            need(not str(row.get("observation_id", "")).startswith(f"obs:{SOURCE}:"))
            continue
        content = row.get("content_hash")
        need(isinstance(content, str) and content.startswith("sha256:"))
        v = _version(row.get("source_record_id"), content[7:])
        need(row.get("observation_id") == v[0] and v not in versions)
        versions.add(v)
        need(len(versions) <= MAX_IDENTITIES)
    for row in bundle["events"]:
        need(isinstance(row, dict))
        eid = row.get("event_id")
        if not isinstance(eid, str) or not eid.startswith(EVENT_PREFIX):
            need(row.get("event_type") != "forest_consultation")
            continue
        need(EVENT.fullmatch(eid) and row.get("event_type") == "forest_consultation"
             and eid not in events)
        events.add(eid)
        need(len(events) <= MAX_IDENTITIES)
    for row in bundle["evidence"]:
        need(isinstance(row, dict))
        e, o = row.get("event_id"), row.get("observation_id")
        if not (str(e).startswith(EVENT_PREFIX) or str(o).startswith(f"obs:{SOURCE}:")):
            continue
        need(isinstance(e, str) and isinstance(o, str) and (e, o) not in links)
        links.add((e, o))
        need(len(links) <= MAX_IDENTITIES)
    return _projection(versions, events, links)


def compare_identity_support(native, legacy, retained):
    """Count exact native support and separate legacy evidence, never drop history.

    No legacy additions inferred as events. Retained-only identities that are
    not positively witnessed by either cohort remain unexplained HOLD, not
    removal candidates. Even exact support is NOT full event parity.
    """
    report = {"status": "HOLD", "reason": "identity_projection_invalid",
              "counts": {}, "runner_attested": False, "source_total_reconciled": False,
              "absence_authorized": False, "baseline_authorized": False,
              "event_authorized": False, "publication_authorized": False}
    try:
        for projection in (native, legacy, retained):
            need(type(projection) is Projection)
            _projection(projection.versions, projection.events, projection.links)
        # Truncated observation IDs must not refer to different full hashes.
        combined = native.versions | legacy.versions | retained.versions
        need(len({x[0] for x in combined}) == len(combined))
        counts = {}
        for label in ("versions", "events", "links"):
            n, l, r = (getattr(p, label) for p in (native, legacy, retained))
            counts[label] = {"native": len(n), "legacy_positive": len(l), "retained": len(r),
                             "native_missing_from_retained": len(n - r),
                             "retained_legacy_only_supported": len((r - n) & l),
                             "retained_unexplained": len(r - n - l),
                             "legacy_only_not_in_retained": len(l - n - r)}
        report["counts"] = counts
        if any(c["native_missing_from_retained"] or c["retained_unexplained"] for c in counts.values()):
            report["reason"] = "native_missing_or_retained_unexplained"
        else:
            report["status"] = "PASS_IDENTITY_SUPPORT_ONLY"
            report["reason"] = "native_supported_retained_explained"
    except Exception:
        pass
    return report
