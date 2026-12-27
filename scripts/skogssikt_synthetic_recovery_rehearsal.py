"""GD9.5b bounded synthetic recovery rehearsal; no provider, path or write API."""
import hashlib

from scripts import skogssikt_documented_storage_register as base
from scripts import skogssikt_recovery_priority as priority

# Literal synthetic fixtures, with pre-recorded independent expected hashes.
ANCHOR = (
    ("v1", 0, 43, "8daa222aaef522f4f9c030c640aeaa8889358289bfe923ebede63f2b51eea886"),
    ("v2", 24, 46, "b88fb5d1c6d0ecb6a2da8c0d3a7aefe24c14d23a3c95e55062ef0527b8359d2a"),
    ("v3", 48, 48, "2a21e14c4dbc5f5f85046248c1166ccf7effec11533043337904eec6d11a1b0a"),
)
PAYLOADS = (
    b"GD9.5b synthetic v1: accepted 0; records A\n",
    b"GD9.5b synthetic v2: accepted 24; records A B\n",
    b"GD9.5b synthetic v3: accepted 48; records A B C\n",
)
DOMAINS = ("primary", "backup")
VERSIONS = tuple(x[0] for x in ANCHOR)
SCENARIOS = ("clean", "lost_pointer", "stale_pointer", "corrupt_pointer",
             "corrupt_payload", "wrong_version", "stale_backup", "interior_gap",
             "both_unavailable", "backup_unavailable", "mixed_copies")


def _empty(classification):
    result = dict.fromkeys(base.AUTHORITY, False)
    result.update(decision="HOLD", classification=classification, fixture_only=True,
                  owner_approval=False, operation_allowed=False, actual_rpo="unknown",
                  actual_rto="unknown", independent_backup="unknown",
                  current_availability="unknown", fixture_history_complete=False,
                  verified_versions=[], missing_versions=[], materialized_versions=[],
                  domain_complete_count=0, pointer_state="unknown",
                  latest_verified_hour=None, contiguous_verified_hour=None,
                  fixture_tail_gap_hours=None, materialized_bytes=0)
    return result


def _match(raw, anchor):
    _, _, size, digest = anchor
    return type(raw) is bytes and len(raw) == size and hashlib.sha256(raw).hexdigest() == digest


def _recover(domains, pointer):
    """Fixed synthetic anchor only. Returns no materialized bytes for incomplete history."""
    result = _empty("invalid_fixture")
    if type(domains) is not dict or set(domains) != set(DOMAINS):
        return result, {}
    if pointer is not None and (type(pointer) is not str or len(pointer) > 16):
        return result, {}
    for d in DOMAINS:
        objects = domains[d]
        if objects is not None and (type(objects) is not dict or
                                     not set(objects) <= set(VERSIONS)):
            return result, {}
    pointer_state = ("missing" if pointer is None else "exact" if pointer == "v3"
                     else "stale" if pointer in VERSIONS else "invalid")
    verified = {}
    complete_domains = 0
    for d in DOMAINS:
        objects = domains[d]
        if objects is None:
            continue
        matches = 0
        for anchor in ANCHOR:
            version = anchor[0]
            raw = objects.get(version)
            if _match(raw, anchor):
                matches += 1
                # Copy only fixed exact synthetic bytes into separate memory.
                if version not in verified:
                    verified[version] = memoryview(raw).tobytes()
        complete_domains += matches == len(ANCHOR)
    valid = [v for v in VERSIONS if v in verified]
    missing = [v for v in VERSIONS if v not in verified]
    latest = max((hour for v, hour, _, _ in ANCHOR if v in verified), default=None)
    contiguous = None
    for v, hour, _, _ in ANCHOR:
        if v not in verified:
            break
        contiguous = hour
    result.update(classification="fixture_incomplete_quarantine",
                  verified_versions=valid, missing_versions=missing,
                  domain_complete_count=complete_domains, pointer_state=pointer_state,
                  latest_verified_hour=latest, contiguous_verified_hour=contiguous,
                  fixture_tail_gap_hours=None if contiguous is None else ANCHOR[-1][1] - contiguous)
    if missing:
        return result, {}
    # Rebuild full ordered history against the fixed anchor, not provider latest.
    rebuilt = {v: verified[v] for v in VERSIONS}
    if not all(_match(rebuilt[v], anchor) for anchor in ANCHOR for v in (anchor[0],)):
        return result, {}
    result.update(classification=("fixture_complete_two_logical_domains" if complete_domains == 2
                                  else "fixture_complete_one_logical_domain" if complete_domains == 1
                                  else "fixture_complete_union_only"),
                  fixture_history_complete=True, materialized_versions=list(rebuilt),
                  materialized_bytes=sum(map(len, rebuilt.values())))
    # Logical domains are scenario labels, not proof of independent administration.
    return result, rebuilt


def _scenario(name):
    if type(name) is not str or name not in SCENARIOS:
        raise ValueError("invalid_scenario")
    original = dict(zip(VERSIONS, PAYLOADS))
    domains = {d: dict(original) for d in DOMAINS}
    pointer = "v3"
    if name == "lost_pointer":
        pointer = None
    elif name == "stale_pointer":
        pointer = "v1"
    elif name == "corrupt_pointer":
        pointer = "nonsense"
    elif name == "corrupt_payload":
        # Same length, different hash; backup remains exact.
        domains["primary"]["v3"] = b"X" + PAYLOADS[2][1:]
    elif name == "wrong_version":
        domains["primary"]["v3"] = PAYLOADS[1]
    elif name == "stale_backup":
        domains["primary"] = None
        del domains["backup"]["v3"]
    elif name == "interior_gap":
        for d in DOMAINS:
            del domains[d]["v2"]
    elif name == "both_unavailable":
        domains = {d: None for d in DOMAINS}
    elif name == "backup_unavailable":
        domains["backup"] = None
    elif name == "mixed_copies":
        del domains["primary"]["v1"]
        del domains["backup"]["v3"]
    return domains, pointer


def rehearse(base_raw, extension_raw, proposal_raw, scenario):
    """Exact GD9.5a documentary trio and known scenario; returns sanitized fixture receipt."""
    plan = priority.inspect_recovery_proposal(base_raw, extension_raw, proposal_raw)
    if plan["classification"] != "documentary_recovery_proposal_for_review":
        return _empty("invalid_proposal_trio")
    try:
        domains, pointer = _scenario(scenario)
    except ValueError:
        return _empty("invalid_scenario")
    receipt, _ = _recover(domains, pointer)
    return receipt
