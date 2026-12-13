"""Conservative synthetic-only 2D ring equivalence, not topology or CRS attestation."""
import json
from scripts.harvest_crs_response_evidence import inspect_response, require, unique, reject_constant

def canonical_ring(ring):
    require(isinstance(ring, list) and len(ring) >= 4
            and ring[0] == ring[-1])
    points = tuple(tuple(p) for p in ring[:-1])
    require(len(set(points)) == len(points) and len(points) >= 3)
    candidates = []
    for ordered in (points, points[::-1]):
        for offset in range(len(points)):
            candidates.append(ordered[offset:] + ordered[:offset])
    return min(candidates)

def canonical_polygon(rings):
    require(isinstance(rings, list) and len(rings) == 1)
    # Strictly one simple exterior ring. Multi-ring/hole cases are deferred and fail closed.
    return canonical_ring(rings[0])

def compare_ring_equivalence(esri_bytes, geojson_bytes, expected_ids):
    a = inspect_response(esri_bytes, "json", expected_ids)
    b = inspect_response(geojson_bytes, "geojson", expected_ids)
    require(a["observed_crs"] == 4326 and b["observed_crs"] is None
            and a["id_set_sha256"] == b["id_set_sha256"]
            and a["feature_count"] == b["feature_count"])
    esri = json.loads(esri_bytes, object_pairs_hook=unique, parse_constant=reject_constant)
    geo = json.loads(geojson_bytes, object_pairs_hook=unique, parse_constant=reject_constant)
    x = {r["attributes"]["OBJECTID"]: canonical_polygon(r["geometry"]["rings"]) for r in esri["features"]}
    y = {r["properties"]["OBJECTID"]: canonical_polygon(r["geometry"]["coordinates"]) for r in geo["features"]}
    require(x == y)
    return {"schema_version": 1, "comparison": "exact_vertices_single_ring_rotation_and_reversal",
            "feature_count": a["feature_count"], "id_set_sha256": a["id_set_sha256"],
            "esri_response_sha256": a["response_sha256"],
            "geojson_response_sha256": b["response_sha256"],
            "coordinates_equivalent": True, "coordinate_tolerance": 0,
            "source_attested": False, "historical_crs_verified": False, "serving_approved": False}
