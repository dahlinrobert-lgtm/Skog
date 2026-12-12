# Sentinel frozen footprint provenance — run #14

Run [#14](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49035474404) stopped at positive_parity, polygon 1, known_scene_footprint_mismatch / frozen_geometry_unavailable. No complete report was produced. PR #1345 is merged.

Offline inspection of artifact 16221532782 matched the pinned report SHA-256 4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96. Scene-record counts by polygon: 52, 34, 30, 50, 66. All 232 records contain geometry digests and bbox; none contain a geometry object. Counts are records, not unique scenes across polygons. Current compact_item stores bbox, digest and coverage metrics but not footprint geometry. canonical_sha256 sorts JSON keys, not coordinate order. Bbox and digest cannot establish topological equality.

Reproduce with python -m scripts.audit_sentinel_frozen_footprints --archive <downloaded ZIP>. This reports field presence only. No CDSE calls, raster, Azure writes or source modifications.

Next: investigate whether an independently preserved original STAC response exists with a matching digest. If unavailable, retain the old evidence and design a separately versioned prospective control baseline; do not substitute current geometry for historical geometry. No live pilot retry or digest bypass pending review.

## Historical candidate search after PR #1347

Offline downloaded and recursively inspected JSON in artifacts 16219341026, 16221532782, 16545289921, 16635479166, 16639775802 and 16641256541. No Polygon/MultiPolygon coordinate objects were found in any of these six JSON reports. The first known Sentinel-2 item of polygon 1 has the same exact item ID and geometry digest in pilot #5 and #6, but neither retains its geometry. Producer compact_item at original run #6 commit b18e0b5b7af094a3c37d15624465f04a58ce1644 confirms omission. This is a bounded search, not proof that no other copy exists.

Recommended next gate: separately versioned prospective metadata-only control baseline, retaining exact returned footprint geometry, canonical digest, acquisition time, collection, item ID and source provenance. Require GET/POST identity and geometry parity, valid geometry and full pagination accounting; preserve old digest mismatch as unresolved, never overwrite historical reports. Establish baseline separately from extended window evaluation; no raster or production access. Design and synthetic tests before any manual live capture.
