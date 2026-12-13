"""Synthetic-only bounded polygon+holes representation parity (not full topology validation)."""
import json
from scripts.harvest_crs_response_evidence import inspect_response, require, unique, reject_constant
from scripts.harvest_crs_ring_equivalence import canonical_ring

MAX_RINGS = 8
MAX_VERTICES = 2048

def area2(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))

def edges(ring):
    return list(zip(ring[:-1],ring[1:]))

def orientation(a,b,c):
    v=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    return (v>0)-(v<0)

def intersects(a,b,c,d):
    # Reject touching as well as proper intersection (fail closed for boundary ambiguity).
    def on(p,q,r):
        return min(p[0],r[0])<=q[0]<=max(p[0],r[0]) and min(p[1],r[1])<=q[1]<=max(p[1],r[1])
    o1,o2,o3,o4=orientation(a,b,c),orientation(a,b,d),orientation(c,d,a),orientation(c,d,b)
    return ((o1==0 and on(a,c,b)) or (o2==0 and on(a,d,b)) or
            (o3==0 and on(c,a,d)) or (o4==0 and on(c,b,d)) or
            (o1*o2<0 and o3*o4<0))

def simple(ring):
    es=edges(ring)
    n=len(es)
    for i,(a,b) in enumerate(es):
        require(a!=b)
        for j in range(i+1,n):
            if (j==i+1) or (i==0 and j==n-1):
                continue
            c,d=es[j]
            require(not intersects(a,b,c,d))

def strictly_inside(point,ring):
    x,y=point
    inside=False
    for a,b in edges(ring):
        require(not (orientation(a,b,point)==0 and
                     min(a[0],b[0])<=x<=max(a[0],b[0]) and
                     min(a[1],b[1])<=y<=max(a[1],b[1])))
        if (a[1]>y)!=(b[1]>y) and x < a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]):
            inside=not inside
    return inside

def no_boundary_contact(a,b):
    for x,y in edges(a):
        for u,v in edges(b):
            require(not intersects(x,y,u,v))

def validate_and_canonicalize(rings):
    require(isinstance(rings,list) and 1<=len(rings)<=MAX_RINGS)
    normalized=[]
    for ring in rings:
        require(isinstance(ring,list) and len(ring)<=MAX_VERTICES)
        core=canonical_ring(ring)
        r=list(core)+[core[0]]
        require(abs(area2(list(core)))>0)
        simple(r)
        normalized.append((core,r))
    exterior=normalized[0][1]
    holes=[r for _,r in normalized[1:]]
    for hole in holes:
        no_boundary_contact(exterior,hole)
        require(strictly_inside(hole[0],exterior))
    for i,hole in enumerate(holes):
        for other in holes[i+1:]:
            no_boundary_contact(hole,other)
            require(not strictly_inside(hole[0],other))
            require(not strictly_inside(other[0],hole))
    return (normalized[0][0],tuple(sorted(core for core,_ in normalized[1:])))

def compare_polygon_holes(esri_bytes,geojson_bytes,expected_ids):
    a=inspect_response(esri_bytes,"json",expected_ids)
    b=inspect_response(geojson_bytes,"geojson",expected_ids)
    require(a["observed_crs"]==4326 and b["observed_crs"] is None
            and a["id_set_sha256"]==b["id_set_sha256"]
            and a["feature_count"]==b["feature_count"])
    esri=json.loads(esri_bytes,object_pairs_hook=unique,parse_constant=reject_constant)
    geo=json.loads(geojson_bytes,object_pairs_hook=unique,parse_constant=reject_constant)
    x={row["attributes"]["OBJECTID"]:validate_and_canonicalize(row["geometry"]["rings"]) for row in esri["features"]}
    y={row["properties"]["OBJECTID"]:validate_and_canonicalize(row["geometry"]["coordinates"]) for row in geo["features"]}
    require(x==y)
    return {"schema_version":1,"comparison":"bounded_simple_polygon_holes_exact_vertices",
            "feature_count":a["feature_count"],"id_set_sha256":a["id_set_sha256"],
            "esri_response_sha256":a["response_sha256"],"geojson_response_sha256":b["response_sha256"],
            "coordinates_equivalent":True,"coordinate_tolerance":0,
            "source_attested":False,"historical_crs_verified":False,"serving_approved":False}
