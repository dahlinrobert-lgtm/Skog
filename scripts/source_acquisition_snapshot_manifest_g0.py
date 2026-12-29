"""G0-only synthetic snapshot manifest intake; no I/O or authority.

Untrusted claimed metadata only. G1-G5, witness validation, resolution and
actual provenance are deliberately not implemented. Bytes are caller supplied.
"""
from dataclasses import dataclass
import json
import re

SCHEMA = "skogssikt_snapshot_manifest_claims_fixture_v1"
SCOPE = "synthetic_only.invalid"
MAX_BYTES = 65536
MAX_DEPTH = 12
MAX_RECORDS = 128
MAX_PACKAGES = 32
MAX_EDGES = 128
MAX_STRING = 512
FIELDS = json.loads("{\"packet\":[\"schema_version\",\"fixture_scope\",\"snapshot\",\"trust_claims\",\"index_claims\",\"package_claims\",\"dependency_edges\",\"roots\",\"policy\",\"witness_observations\",\"transport_plan\"],\"snapshot\":[\"snapshot_id\",\"channel\",\"repository\",\"architecture\",\"immutable_identity_kind\",\"immutable_identity_value\",\"observed_at_utc_epoch\",\"object_roster\"],\"object\":[\"object_id\",\"snapshot_id\",\"object_role\",\"exact_name\",\"claimed_size_bytes\",\"claimed_sha256\",\"signature_object_id\"],\"trust_claim\":[\"trust_policy_id\",\"signer_full_fingerprint\",\"anchor_reference\",\"valid_from_utc_epoch\",\"valid_until_utc_epoch\",\"revocation_status\"],\"index_claim\":[\"index_object_id\",\"snapshot_id\",\"claimed_sha256\",\"signature_object_id\",\"signer_full_fingerprint\",\"entry_ids\"],\"package_claim\":[\"entry_id\",\"snapshot_id\",\"index_object_id\",\"name\",\"epoch\",\"upstream_version\",\"pkgrel\",\"architecture\",\"archive_object_id\",\"claimed_sha256\",\"signature_object_id\",\"source_identity\",\"provides\",\"conflicts\",\"replaces\",\"dependency_specs\"],\"dependency_spec\":[\"edge_id\",\"from_entry_id\",\"raw_spec\",\"dependency_kind\",\"target_name\",\"relation\",\"version_constraint\"],\"resolved_edge\":[\"edge_id\",\"from_entry_id\",\"target_entry_id\",\"resolution_kind\",\"raw_spec\",\"selected_provider\",\"rejected_candidates\",\"version_semantics_reference\",\"resolution_witness_id\"],\"witness\":[\"witness_id\",\"fixture_scope\",\"role\",\"subject_object_id\",\"snapshot_id\",\"bound_sha256\",\"signer_full_fingerprint\",\"policy_id\",\"observation_kind\",\"result\",\"observed_at_utc_epoch\"],\"transport_plan\":[\"exact_object_roster\",\"allowed_destinations\",\"max_requests\",\"hard_wire_cap_bytes\",\"body_cap_bytes\",\"deadline_ms\",\"disk_cap_bytes\",\"process_cap\",\"kill_reap_cleanup_budget_ms\",\"cost_cap_minor_units\",\"grant_id\",\"grant_expiry_utc_epoch\"]}")

@dataclass(frozen=True)
class Result:
    classification: str
    reason: str
    decision: str = "HOLD"
    actual_index_verified: bool = False
    actual_package_verified: bool = False
    actual_graph_resolved: bool = False
    actual_build_qualified: bool = False
    actual_runtime_qualified: bool = False
    authenticated_provenance: bool = False
    custody_verified: bool = False
    live_acquisition_allowed: bool = False
    download_allowed: bool = False
    install_allowed: bool = False
    build_allowed: bool = False
    owner_execution_allowed: bool = False
    publication_allowed: bool = False
    provider_access_allowed: bool = False
    private_data_allowed: bool = False
    external_review_allowed: bool = False
    actual_external_metadata_allowed: bool = False
    actual_signature_verification_allowed: bool = False

class _Reject(ValueError):
    pass

def _need(condition, reason="HOLD_SCHEMA"):
    if not condition:
        raise _Reject(reason)

def _pairs(items):
    result = {}
    for key, value in items:
        _need(key not in result)
        result[key] = value
    return result

def _int(text):
    _need(len(text) <= 20, "HOLD_LIMIT")
    return int(text)

def _noninteger(_):
    raise _Reject("HOLD_SCHEMA")

def _depth(text):
    # Bound nesting before json.loads creates a nested object. Quoted and
    # escaped brackets do not count; JSON syntax itself is checked by decoder.
    depth = 0
    quoted = escaped = False
    for ch in text:
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch in "[{":
            depth += 1
            _need(depth <= MAX_DEPTH, "HOLD_LIMIT")
        elif ch in "]}":
            depth -= 1
            _need(depth >= 0)
    _need(depth == 0 and not quoted)

def _bounded(value):
    stack = [value]
    records = 0
    while stack:
        item = stack.pop()
        if type(item) is dict:
            records += 1
            _need(records <= MAX_RECORDS, "HOLD_LIMIT")
            stack.extend(item.keys())
            stack.extend(item.values())
        elif type(item) is list:
            stack.extend(item)
        elif type(item) is str:
            _need(len(item.encode("utf-8", "strict")) <= MAX_STRING, "HOLD_LIMIT")
        else:
            _need(item is None or type(item) in (bool, int))

def _keys(x, kind):
    _need(type(x) is dict and set(x) == set(FIELDS[kind]))

def _list(x, limit=MAX_RECORDS):
    _need(type(x) is list)
    _need(len(x) <= limit, "HOLD_LIMIT")

def _natural(x, maximum=2**63-1):
    _need(type(x) is int and 0 <= x <= maximum)

def _token(x):
    _need(type(x) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}", x) is not None)

def _fixture(x):
    _token(x)
    _need(x.startswith("fixture-"), "HOLD_SCOPE")

def _ids(x, limit=MAX_RECORDS):
    _list(x, limit)
    for value in x:
        _fixture(value)
    _need(len(set(x)) == len(x))

def _hash(x):
    _need(type(x) is str and re.fullmatch(r"[0-9a-f]{64}", x) is not None)

def _fingerprint(x):
    _need(type(x) is str and re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", x) is not None)

def _enum(x, allowed):
    _need(type(x) is str and x in allowed)

def _record_ids(records, key):
    ids = [r[key] for r in records]
    _need(len(set(ids)) == len(ids))

def _obj(o, snapshot):
    _keys(o, "object")
    for field in ("object_id", "snapshot_id", "exact_name"):
        _fixture(o[field])
    # Fixture-only basenames, no path or reserved filesystem names. Reject
    # trailing dot, consecutive dots and case-folded duplicate object names.
    _need(not o["exact_name"].endswith(".") and ".." not in o["exact_name"])
    _need(o["snapshot_id"] == snapshot, "HOLD_SNAPSHOT")
    _enum(o["object_role"], ("index", "archive", "signature"))
    _natural(o["claimed_size_bytes"])
    _hash(o["claimed_sha256"])
    if o["signature_object_id"] is not None:
        _fixture(o["signature_object_id"])

def _trust(t):
    _keys(t, "trust_claim")
    _fixture(t["trust_policy_id"])
    _fixture(t["anchor_reference"])
    _fingerprint(t["signer_full_fingerprint"])
    _natural(t["valid_from_utc_epoch"])
    _natural(t["valid_until_utc_epoch"])
    _need(t["valid_from_utc_epoch"] <= t["valid_until_utc_epoch"])
    # These are claims, never evidence of trust; G1 not implemented.
    _enum(t["revocation_status"], ("unknown", "claimed_current", "claimed_revoked"))

def _index(i, snapshot):
    _keys(i, "index_claim")
    for field in ("index_object_id", "snapshot_id", "signature_object_id"):
        _fixture(i[field])
    _need(i["snapshot_id"] == snapshot, "HOLD_SNAPSHOT")
    _hash(i["claimed_sha256"])
    _fingerprint(i["signer_full_fingerprint"])
    _ids(i["entry_ids"], MAX_PACKAGES)

def _dep(e, entry):
    _keys(e, "dependency_spec")
    for field in ("edge_id", "from_entry_id", "target_name"):
        _fixture(e[field])
    _need(e["from_entry_id"] == entry)
    _enum(e["dependency_kind"], ("runtime", "optional", "build", "source"))
    _enum(e["relation"], ("any", "=", ">", "<", ">=", "<="))
    v = e["version_constraint"]
    if e["relation"] == "any":
        _need(v is None)
        raw = e["target_name"]
    else:
        _token(v)
        raw = e["target_name"] + e["relation"] + v
    # Narrow canonical synthetic input grammar only, no version comparison.
    _need(type(e["raw_spec"]) is str and e["raw_spec"] == raw)

def _package(p, snapshot, arch):
    _keys(p, "package_claim")
    for field in ("entry_id", "snapshot_id", "index_object_id", "name",
                  "archive_object_id", "signature_object_id", "source_identity"):
        _fixture(p[field])
    _need(p["snapshot_id"] == snapshot and p["architecture"] == arch, "HOLD_SNAPSHOT")
    _natural(p["epoch"])
    _token(p["upstream_version"])
    _token(p["pkgrel"])
    _hash(p["claimed_sha256"])
    for field in ("provides", "conflicts", "replaces"):
        _ids(p[field])
    _list(p["dependency_specs"], MAX_EDGES)
    for e in p["dependency_specs"]:
        _dep(e, p["entry_id"])

def _validate(p):
    _keys(p, "packet")
    _need(p["schema_version"] == SCHEMA, "HOLD_SCHEMA")
    _need(p["fixture_scope"] == SCOPE, "HOLD_SCOPE")
    # G0 supports only claims. No witness/graph admission, no actual transport
    # plan. The exact policy shape is a local synthetic profile of V1.
    _need(type(p["policy"]) is dict and set(p["policy"]) == {"profile"}
          and p["policy"]["profile"] == "claims_only", "HOLD_AUTHORITY")
    _list(p["witness_observations"])
    _need(not p["witness_observations"], "HOLD_EVIDENCE")
    _list(p["dependency_edges"], MAX_EDGES)
    _need(not p["dependency_edges"], "HOLD_EVIDENCE")
    t = p["transport_plan"]
    _keys(t, "transport_plan")
    _need(all(v is None for v in t.values()), "HOLD_TRANSPORT")
    s = p["snapshot"]
    _keys(s, "snapshot")
    for field in ("snapshot_id", "channel", "repository", "architecture",
                  "immutable_identity_value"):
        _fixture(s[field])
    _need(s["channel"] == "fixture-channel" and s["repository"] == "fixture-repo"
          and s["architecture"] == "fixture-x86_64", "HOLD_SCOPE")
    _need(s["immutable_identity_kind"] == "fixture-opaque-id", "HOLD_SCOPE")
    _natural(s["observed_at_utc_epoch"])
    _list(s["object_roster"])
    for o in s["object_roster"]:
        _obj(o, s["snapshot_id"])
    _record_ids(s["object_roster"], "object_id")
    names = [o["exact_name"].casefold() for o in s["object_roster"]]
    _need(len(set(names)) == len(names))
    for field, validator, key in (
        ("trust_claims", _trust, "trust_policy_id"),
        ("index_claims", lambda i: _index(i, s["snapshot_id"]), "index_object_id"),
        ("package_claims", lambda q: _package(q, s["snapshot_id"], s["architecture"]), "entry_id"),
    ):
        _list(p[field], MAX_PACKAGES if field == "package_claims" else MAX_RECORDS)
        for record in p[field]:
            validator(record)
        _record_ids(p[field], key)
    edges = [e for q in p["package_claims"] for e in q["dependency_specs"]]
    _need(len(edges) <= MAX_EDGES, "HOLD_LIMIT")
    _record_ids(edges, "edge_id")
    _ids(p["roots"], MAX_PACKAGES)
    # Unique primary IDs across namespaces except index claims, whose ID
    # deliberately references an object. Referential truth belongs to G1-G3.
    primary = [o["object_id"] for o in s["object_roster"]]
    primary += [t["trust_policy_id"] for t in p["trust_claims"]]
    primary += [q["entry_id"] for q in p["package_claims"]]
    primary += [e["edge_id"] for e in edges]
    primary.append(s["snapshot_id"])
    _need(len(set(primary)) == len(primary))

def inspect_claims(packet_bytes):
    """Classify a bounded synthetic claims packet, always operational HOLD."""
    try:
        _need(type(packet_bytes) is bytes)
        _need(len(packet_bytes) <= MAX_BYTES, "HOLD_LIMIT")
        text = packet_bytes.decode("utf-8", "strict")
        _depth(text)
        value = json.loads(text, object_pairs_hook=_pairs, parse_int=_int,
                           parse_float=_noninteger, parse_constant=_noninteger)
        _bounded(value)
        _validate(value)
    except _Reject as e:
        return Result("REJECTED", str(e))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        return Result("REJECTED", "HOLD_SCHEMA")
    return Result("SYNTHETIC_G0_PASS", "CLAIMED_METADATA_ONLY")
