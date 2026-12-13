"""Synthetic/offline geometry binding; no public output or serving approval."""
import hashlib
import json
import math
import shapely
import pyproj
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from .harvest_projection_study import project_polygon, ProjectionRejected
from .harvest_derived_test_envelope import build_envelope
from .harvest_quarantine_contract import REASONS

def derive(*, source_bytes, expected_sha256, snapshot_id):
    if hashlib.sha256(source_bytes).hexdigest() != expected_sha256:
        raise ValueError("source hash mismatch")
    features = json.loads(source_bytes)["cutting_notifications"]["features"]
    ids, accepted, rejected, digests = [], [], [], {}
    geod = pyproj.Geod(ellps="WGS84")
    for feature in features:
        props = feature.get("properties") or {}
        ident = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
        if ident in (None, ""):
            raise ValueError("missing source identity")
        ident = str(ident)
        ids.append(ident)
        raw = feature.get("geometry")
        phase = "source_geometry_error"
        try:
            geom = shape(raw)
            if not geom.is_valid:
                raise ProjectionRejected("invalid_source")
            phase = "unexpected_projection_error"
            projected = project_polygon(raw, source_crs="EPSG:4326")
            phase = "reference_area_error"
            parts = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
            area = sum(abs(geod.geometry_area_perimeter(orient(p, sign=1))[0]) for p in parts)
            if not math.isfinite(area) or area <= 0:
                raise ProjectionRejected("nonpositive_reference_area")
            if not math.isfinite(projected.area) or not all(
                math.isfinite(v) for xy in shapely.get_coordinates(projected) for v in xy
            ):
                raise ProjectionRejected("projected_nonfinite_bounds")
            digest = hashlib.sha256(shapely.to_wkb(projected, byte_order=1, output_dimension=2)).hexdigest()
        except ProjectionRejected as exc:
            code = str(exc)
            rejected.append((ident, code if code in REASONS else phase))
        except Exception:
            raise ValueError("experimental geometry derivation failed") from None
        else:
            accepted.append(ident)
            digests[ident] = digest
    envelope = build_envelope(source_bytes=source_bytes, expected_sha256=expected_sha256,
        snapshot_id=snapshot_id, source_ids=ids, projected_ids=accepted, quarantined=rejected)
    envelope["geometry_binding_version"] = "projected-wkb-le-2d/v1"
    envelope["private_geometry_digests"] = sorted(digests.items())
    envelope["runtime"] = {"shapely": shapely.__version__, "geos": shapely.geos_version_string,
        "pyproj": pyproj.__version__, "proj": pyproj.proj_version_str}
    return envelope
