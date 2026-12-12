"""Offline experimental projection; not a serving or repair approval."""
import math
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform

VERSION = "harvest-projection-study/v1"

class ProjectionRejected(ValueError):
    """Fixed diagnostic codes; never include source values."""
    pass

def project_polygon(raw, *, source_crs):
    if source_crs != "EPSG:4326":
        raise ProjectionRejected("source_crs")
    geom = shape(raw)
    if geom.geom_type not in ("Polygon", "MultiPolygon") or geom.is_empty or geom.has_z:
        raise ProjectionRejected("geometry_type_dimension")
    bounds = geom.bounds
    if not all(math.isfinite(v) for v in bounds) or not (
        10 <= bounds[0] <= bounds[2] <= 25 and 54 <= bounds[1] <= bounds[3] <= 70
    ):
        raise ProjectionRejected("geographic_envelope")
    if not geom.is_valid:
        raise ProjectionRejected("invalid_source")
    try:
        transformer = Transformer.from_crs(4326, 3006, always_xy=True)
        projected = transform(lambda x, y: transformer.transform(x, y, errcheck=True), geom)
    except Exception:
        raise ProjectionRejected("transformation_error") from None
    validate_projected(projected)
    return projected


def validate_projected(projected):
    """Preserve the original rejection order; report only fixed codes."""
    if projected.is_empty:
        raise ProjectionRejected("projected_empty")
    if not projected.is_valid:
        raise ProjectionRejected("projected_invalid_topology")
    if not all(math.isfinite(v) for v in projected.bounds):
        raise ProjectionRejected("projected_nonfinite_bounds")
    if projected.area <= 0:
        raise ProjectionRejected("projected_nonpositive_area")
