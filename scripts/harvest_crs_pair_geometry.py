"""Strict synthetic-only exact 2D polygon representation parity. No source attestation."""
import json
from scripts.harvest_crs_response_evidence import inspect_response, require, unique, reject_constant

def normalized_polygon(rings):
    require(isinstance(rings, list) and bool(rings))
    out=[]
    for ring in rings:
        require(isinstance(ring,list) and len(ring)>=4)
        vertices=tuple((p[0],p[1]) for p in ring)
        require(len(set(vertices[:-1]))>=3 and vertices[0]==vertices[-1])
        out.append(vertices)
    require(len(set(out))==len(out))
    return tuple(out)

def pair_responses(esri_bytes, geojson_bytes, expected_ids):
    a=inspect_response(esri_bytes,"json",expected_ids)
    b=inspect_response(geojson_bytes,"geojson",expected_ids)
    require(a["observed_crs"]==4326 and b["observed_crs"] is None
            and a["id_set_sha256"]==b["id_set_sha256"]
            and a["feature_count"]==b["feature_count"])
    esri=json.loads(esri_bytes,object_pairs_hook=unique,parse_constant=reject_constant)
    geo=json.loads(geojson_bytes,object_pairs_hook=unique,parse_constant=reject_constant)
    x={r["attributes"]["OBJECTID"]:normalized_polygon(r["geometry"]["rings"]) for r in esri["features"]}
    y={r["properties"]["OBJECTID"]:normalized_polygon(r["geometry"]["coordinates"]) for r in geo["features"]}
    require(x==y)
    return {"schema_version":1,"comparison":"exact_ordered_2d_polygon_coordinates",
            "feature_count":a["feature_count"],"id_set_sha256":a["id_set_sha256"],
            "esri_response_sha256":a["response_sha256"],"geojson_response_sha256":b["response_sha256"],
            "coordinates_match":True,"crs_evidence":"paired_explicit_and_contract",
            "source_attested":False,"historical_crs_verified":False,"serving_approved":False}
