"""Offline experimental projection; not a serving or repair approval."""
import math
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform

VERSION = "harvest-projection-study/v1"

def project_polygon(raw, *, source_crs):
    if source_crs != "EPSG:4326":
        raise ValueError("explicit EPSG:4326 required")
    geom = shape(raw)
    if geom.geom_type not in ("Polygon", "MultiPolygon") or geom.is_empty or geom.has_z:
        raise ValueError("nonempty two-dimensional polygon required")
    bounds = geom.bounds
    if not all(math.isfinite(v) for v in bounds) or not (
        10 <= bounds[0] <= bounds[2] <= 25 and 54 <= bounds[1] <= bounds[3] <= 70
    ):
        raise ValueError("outside reviewed Swedish geographic envelope")
    if not geom.is_valid:
        raise ValueError("invalid source geometry requires separate review")
    transformer = Transformer.from_crs(4326, 3006, always_xy=True)
    projected = transform(lambda x, y: transformer.transform(x, y, errcheck=True), geom)
    if projected.is_empty or not projected.is_valid or not all(
        math.isfinite(v) for v in projected.bounds
    ) or projected.area <= 0:
        raise ValueError("invalid projected geometry")
    return projected
