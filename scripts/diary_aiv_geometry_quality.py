"""G2c.3 narrow synthetic 2D geometry quality, not an actual CRS adapter.

Integer millimetres in an invented local frame (no real geographic origin).
No I/O, reprojection, centroid, actual accuracy, identity or publication.
"""
from dataclasses import dataclass
import hashlib
import json

from scripts.diary_aiv_observation_model import assess, pin_ok, token

MAX_BYTES = 32768
MAX_VERTICES = 128
FRAME_LIMIT_MM = 1000000
MAX_GRID_MM = 1000
MAX_UNCERTAINTY_MM = 10000
SCHEMA = "synthetic-aiv-geometry-quality-v1"
SHAPES = {"point": "Point", "line": "LineString", "polygon": "Polygon"}
SEMANTICS = ("synthetic-site-asserted", "synthetic-reference-only", "synthetic-uncertain")


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    shape_valid_in_fixture: bool = False
    vertex_count: int = 0
    actual_crs_verified: bool = False
    actual_geometry_verified: bool = False
    actual_accuracy_verified: bool = False
    actual_site_verified: bool = False
    diary_link_verified: bool = False
    spatial_analysis_allowed: bool = False
    publication_allowed: bool = False


class Hold(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Hold(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate_key")
        result[key] = value
    return result


def nonfinite(_):
    raise Hold("nonfinite")


def keys(obj, names):
    need(type(obj) is dict and set(obj) == set(names.split()), "shape")


def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def point(p, bounds):
    need(type(p) is list and len(p) == 2
         and all(integer(v, -bound, bound) for v, bound in zip(p, bounds)), "coordinate")
    return tuple(p)


def vertices(geometry, layer, bounds):
    keys(geometry, "type coordinates")
    need(geometry["type"] == SHAPES[layer], "geometry_type")
    data = geometry["coordinates"]
    if layer == "point":
        return (point(data, bounds),)
    if layer == "polygon":
        # One shell only. Holes, multipart and implicit repair are unsupported.
        need(type(data) is list and len(data) == 1, "unsupported_polygon")
        data = data[0]
    need(type(data) is list and (2 if layer == "line" else 4) <= len(data) <= MAX_VERTICES,
         "vertex_cap_or_count")
    return tuple(point(p, bounds) for p in data)


def orient(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def on_segment(a, b, c):
    return orient(a, b, c) == 0 and all(min(x,y) <= z <= max(x,y) for x,y,z in zip(a,b,c))


def intersects(a, b, c, d):
    o1,o2,o3,o4 = orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
    if ((o1 > 0 > o2 or o2 > 0 > o1) and (o3 > 0 > o4 or o4 > 0 > o3)):
        return True
    return (on_segment(a,b,c) or on_segment(a,b,d) or on_segment(c,d,a) or on_segment(c,d,b))


def topology(v, layer):
    if layer == "point":
        return
    closed = layer == "polygon"
    need(not closed or v[0] == v[-1], "ring_not_closed")
    unique = v[:-1] if closed else v
    need(len(set(unique)) == len(unique), "repeated_vertex")
    edges = tuple(zip(v, v[1:]))
    # Adjacent edges may meet only at their shared endpoint. Reject collinear
    # reversal/overlap, but allow a straight continuation.
    for i, (a,b) in enumerate(edges):
        for j in range(i+1, len(edges)):
            c,d = edges[j]
            if j == i+1:
                need(not on_segment(a,b,d) and not on_segment(c,d,a), "adjacent_overlap")
            elif closed and i == 0 and j == len(edges)-1:
                need(not on_segment(a,b,c) and not on_segment(c,d,b), "adjacent_overlap")
            else:
                need(not intersects(a,b,c,d), "self_intersection")
    if closed:
        area2 = sum(a[0]*b[1]-b[0]*a[1] for a,b in edges)
        need(area2 != 0, "zero_area")


def evaluate(observation, observation_pin, packet, expected_pin):
    """Review a pinned synthetic geometry packet against a pinned G2c.1 node.

    Site/reference semantic assertion and precision fields are invented
    metadata, not trusted measurements. Only the artificial planar branch
    evaluates topology; a geographic label cannot establish a transform.
    """
    try:
        need(type(packet) is bytes and 0 < len(packet) <= MAX_BYTES
             and pin_ok(expected_pin) and sha(packet) == expected_pin, "packet_pin_or_cap")
        graph = assess(observation, observation_pin).graph
        need(graph is not None, "observation")
        obj = json.loads(packet.decode("utf-8"), object_pairs_hook=pairs, parse_constant=nonfinite)
        keys(obj, "schema observation_sha256 scope observation ref node_evidence_sha256 "
                  "semantics semantics_evidence_sha256 crs frame coordinate_order unit "
                  "grid_mm uncertainty_mm geometry")
        need(obj["schema"] == SCHEMA and obj["observation_sha256"] == graph.pin
             and obj["scope"] == graph.scope and obj["observation"] == graph.observation
             and pin_ok(obj["node_evidence_sha256"]) and pin_ok(obj["semantics_evidence_sha256"])
             and type(obj["semantics"]) is str and obj["semantics"] in SEMANTICS, "binding_or_semantics")
        ref = obj["ref"]
        keys(ref, "kind layer local_id")
        need(ref["kind"] == "geometry" and type(ref["layer"]) is str
             and ref["layer"] in SHAPES and token(ref["local_id"]), "ref")
        layer = ref["layer"]
        matches = [n for n in graph.nodes if (n.key.kind,n.key.layer,n.key.local_id)
                   == ("geometry",layer,ref["local_id"])]
        need(len(matches) == 1 and matches[0].evidence_sha256 == obj["node_evidence_sha256"]
             and matches[0].crs == obj["crs"], "node_or_crs_binding")
        crs = obj["crs"]
        if crs == "unknown":
            need(obj["frame"] == "synthetic-unknown" and obj["coordinate_order"] == "unknown"
                 and obj["unit"] == "unknown" and obj["grid_mm"] is None
                 and obj["uncertainty_mm"] is None and obj["geometry"] is None, "unknown_crs_claim")
            return Result("ABSTAIN", "unknown_crs")
        if crs == "EPSG:4326":
            # Never treat longitude/latitude as planar metres. Range only;
            # integer microdegrees in fixture convention, no actual locations.
            need(obj["frame"] == "synthetic-geographic" and obj["coordinate_order"] == "lon_lat"
                 and obj["unit"] == "microdegree" and obj["grid_mm"] is None
                 and obj["uncertainty_mm"] is None, "geographic_convention")
            vertices(obj["geometry"], layer, (180000000,90000000))
            return Result("ABSTAIN", "geographic_transform_unverified")
        need(crs == "EPSG:3006" and obj["frame"] == "synthetic-local-origin"
             and obj["coordinate_order"] == "xy" and obj["unit"] == "millimetre",
             "planar_convention")
        v = vertices(obj["geometry"], layer, (FRAME_LIMIT_MM,FRAME_LIMIT_MM))
        topology(v, layer)
        grid, accuracy = obj["grid_mm"], obj["uncertainty_mm"]
        need(grid is None or integer(grid,1,FRAME_LIMIT_MM), "grid_metadata")
        need(accuracy is None or integer(accuracy,0,FRAME_LIMIT_MM), "uncertainty_metadata")
        if grid is not None:
            need(all(x % grid == 0 and y % grid == 0 for x,y in v), "grid_mismatch")
        if obj["semantics"] != "synthetic-site-asserted":
            return Result("ABSTAIN", "reference_or_uncertain", True, len(v))
        if not any(r.child == matches[0].key for r in graph.relations):
            return Result("ABSTAIN", "unlinked_action", True, len(v))
        if grid is None or accuracy is None:
            return Result("ABSTAIN", "precision_or_uncertainty_unknown", True, len(v))
        if grid > MAX_GRID_MM or accuracy > MAX_UNCERTAINTY_MM:
            return Result("ABSTAIN", "precision_or_uncertainty_limit", True, len(v))
        return Result("SYNTHETIC_QUALITY_ONLY", "fixture_shape_and_claims", True, len(v))
    except Hold as exc:
        return Result("HOLD", str(exc))
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError,OverflowError):
        return Result("HOLD", "malformed")
