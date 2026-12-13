"""Synthetic-only response evidence primitive; no network or serving authority."""
import hashlib
import json
import math

def require(ok):
    if not ok:
        raise ValueError("response evidence rejected")

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result

def reject_constant(value):
    raise ValueError("nonfinite JSON")

def explicit_crs(sr):
    require(isinstance(sr, dict) and bool(sr))
    require(set(sr) <= {"wkid", "latestWkid"})
    require(all(type(v) is int and v == 4326 for v in sr.values()))
    return 4326

def ring_ok(ring):
    return (isinstance(ring, list) and len(ring) >= 4
            and all(isinstance(p, list) and len(p) == 2
                    and all(type(v) in (int, float) and math.isfinite(v) for v in p)
                    and -180 <= p[0] <= 180 and -90 <= p[1] <= 90 for p in ring)
            and ring[0] == ring[-1])

def inspect_response(payload, requested_format, expected_ids):
    require(type(payload) is bytes and requested_format in ("json", "geojson"))
    require(isinstance(expected_ids, list) and bool(expected_ids)
            and all(type(i) is int and i > 0 for i in expected_ids)
            and len(set(expected_ids)) == len(expected_ids))
    raw = json.loads(payload, object_pairs_hook=unique, parse_constant=reject_constant)
    require(isinstance(raw, dict) and "error" not in raw
            and raw.get("exceededTransferLimit", False) is False)
    rows = raw.get("features")
    require(isinstance(rows, list) and len(rows) == len(expected_ids))
    observed = None
    if requested_format == "json":
        require("type" not in raw and "crs" not in raw and raw.get("geometryType") == "esriGeometryPolygon")
        observed = explicit_crs(raw.get("spatialReference"))
    else:
        require(raw.get("type") == "FeatureCollection" and "crs" not in raw and "spatialReference" not in raw)
    ids = []
    for row in rows:
        require(isinstance(row, dict) and not {"crs", "spatialReference"}.intersection(row))
        g = row.get("geometry")
        require(isinstance(g, dict) and not {"crs", "spatialReference"}.intersection(g))
        if requested_format == "json":
            require("properties" not in row and "type" not in row and "id" not in row
                    and isinstance(row.get("attributes"), dict) and set(g) == {"rings"})
            key = row["attributes"].get("OBJECTID")
            rings = g["rings"]
        else:
            require(row.get("type") == "Feature" and "attributes" not in row
                    and isinstance(row.get("properties"), dict) and set(g) == {"type", "coordinates"}
                    and g["type"] == "Polygon")
            key = row["properties"].get("OBJECTID")
            require("id" not in row or (type(row["id"]) is int and row["id"] == key))
            rings = g["coordinates"]
        require(type(key) is int and key > 0)
        require(isinstance(rings, list) and bool(rings) and all(ring_ok(r) for r in rings))
        ids.append(key)
    require(sorted(ids) == sorted(expected_ids))
    return {"schema_version": 1, "response_format": requested_format,
            "requested_crs": 4326, "observed_crs": observed,
            "crs_evidence": "explicit_response_declaration" if observed else "contract_only",
            "response_sha256": hashlib.sha256(payload).hexdigest(),
            "id_set_sha256": hashlib.sha256(json.dumps(sorted(ids), separators=(",", ":")).encode()).hexdigest(),
            "feature_count": len(ids), "historical_crs_verified": False,
            "serving_approved": False, "source_attested": False}
