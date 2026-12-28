"""G2c.1 synthetic normalized AIV observation graph, never a provider parser.

No I/O, actual source field mapping, cross-run continuity, geocoding or admission.
A caller-supplied pin binds only the invented input bytes.
"""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import re

MAX_BYTES = 262144
MAX_ROWS = 512
SCHEMA = "synthetic-aiv-observation-v1"
SOURCE = "synthetic-aiv"
KINDS = ("project", "initiative", "action", "geometry")
LAYERS = {"project": ("project",), "initiative": ("initiative",),
          "action": ("action",), "geometry": ("point", "line", "polygon")}
PARENTS = {"initiative": "project", "action": "initiative", "geometry": "action"}
STATUSES = ("unknown", "reported_planned", "reported_complete")
CRS = ("unknown", "EPSG:3006", "EPSG:4326")


@dataclass(frozen=True, order=True)
class Key:
    source: str
    scope: str
    observation: str
    kind: str
    layer: str
    local_id: str


@dataclass(frozen=True)
class Node:
    key: Key
    evidence_sha256: str
    status: str | None
    reported_completion_date: str | None
    crs: str | None


@dataclass(frozen=True)
class Relation:
    child: Key
    parent: Key
    evidence_sha256: str


@dataclass(frozen=True)
class Graph:
    scope: str
    observation: str
    observed_at: str
    pin: str
    nodes: tuple[Node, ...]
    relations: tuple[Relation, ...]
    unlinked: tuple[Key, ...]


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    graph: Graph | None = None
    source_schema_verified: bool = False
    stable_identity_verified: bool = False
    actual_coverage_verified: bool = False
    actual_work_verified: bool = False
    actual_geometry_verified: bool = False
    diary_link_verified: bool = False
    admission_allowed: bool = False
    publication_allowed: bool = False
    alerts_allowed: bool = False


class Hold(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise Hold(reason)


def token(value):
    return type(value) is str and re.fullmatch(r"synthetic-[a-z0-9-]{1,48}", value) is not None


def pin_ok(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate_json_key")
        result[key] = value
    return result


def nonfinite(_):
    raise Hold("nonfinite")


def keys(obj, names):
    need(type(obj) is dict and set(obj) == set(names.split()), "shape")


def stamp(value, fmt, pattern):
    need(type(value) is str and re.fullmatch(pattern, value) is not None, "date")
    try:
        datetime.strptime(value, fmt)
    except ValueError:
        raise Hold("date") from None


def local_key(ref, scope, observation):
    keys(ref, "kind layer local_id")
    kind, layer, local_id = ref["kind"], ref["layer"], ref["local_id"]
    need(type(kind) is str and kind in KINDS and type(layer) is str
         and layer in LAYERS[kind] and token(local_id), "identity")
    return Key(SOURCE, scope, observation, kind, layer, local_id)


def assess(raw, expected_pin):
    """Return a graph only for a complete *declared synthetic* observation.

    Node IDs are version-local and typed even if their spelling equals another
    node's. Relation evidence hashes are unverified fixture references, not
    authenticated evidence or inferred links. No coverage proof or state change.
    """
    try:
        need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES
             and pin_ok(expected_pin) and sha(raw) == expected_pin, "bounds_or_pin")
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=nonfinite)
        keys(obj, "schema source scope observation observed_at complete nodes relations")
        need(obj["schema"] == SCHEMA and obj["source"] == SOURCE
             and token(obj["scope"]) and token(obj["observation"]), "scope")
        scope, observation = obj["scope"], obj["observation"]
        stamp(obj["observed_at"], "%Y-%m-%dT%H:%M:%SZ",
              r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
        need(type(obj["complete"]) is bool and obj["complete"], "incomplete")
        nr, rr = obj["nodes"], obj["relations"]
        need(type(nr) is list and type(rr) is list
             and len(nr) + len(rr) <= MAX_ROWS, "row_cap")
        nodes = {}
        for row in nr:
            keys(row, "ref evidence_sha256 status reported_completion_date crs")
            k = local_key(row["ref"], scope, observation)
            need(k not in nodes and pin_ok(row["evidence_sha256"]), "node_identity_or_evidence")
            status, date, crs = row["status"], row["reported_completion_date"], row["crs"]
            if k.kind == "action":
                need(type(status) is str and status in STATUSES and crs is None, "action_semantics")
                # A reported date and reported status are distinct fields;
                # no status is inferred from a date, including an unknown status.
                if date is not None:
                    stamp(date, "%Y-%m-%d", r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
            elif k.kind == "geometry":
                need(status is None and date is None and type(crs) is str
                     and crs in CRS, "geometry_semantics")
            else:
                need(status is None and date is None and crs is None, "entity_semantics")
            nodes[k] = Node(k, row["evidence_sha256"], status, date, crs)
        relations = {}
        for row in rr:
            keys(row, "child parent assertion evidence_sha256")
            child = local_key(row["child"], scope, observation)
            parent = local_key(row["parent"], scope, observation)
            need(child in nodes and parent in nodes and PARENTS.get(child.kind) == parent.kind
                 and row["assertion"] == "synthetic-explicit-parent"
                 and pin_ok(row["evidence_sha256"]) and child not in relations,
                 "relation_or_conflict")
            relations[child] = Relation(child, parent, row["evidence_sha256"])
        graph = Graph(scope, observation, obj["observed_at"], expected_pin,
                      tuple(nodes[k] for k in sorted(nodes)),
                      tuple(relations[k] for k in sorted(relations)),
                      tuple(sorted(k for k in nodes if k.kind in PARENTS and k not in relations)))
        return Result("SYNTHETIC_MODEL_ONLY", "declared_graph", graph)
    except Hold as exc:
        return Result("HOLD", str(exc))
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        return Result("HOLD", "malformed")
