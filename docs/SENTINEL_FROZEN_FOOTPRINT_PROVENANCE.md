# Sentinel frozen footprint provenance — run #14

Run [#14](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49035474404) stopped at positive_parity, polygon 1, known_scene_footprint_mismatch / frozen_geometry_unavailable. No complete report was produced. PR #1345 is merged.

Offline inspection of artifact 16221532782 matched the pinned report SHA-256 4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96. Scene-record counts by polygon: 52, 34, 30, 50, 66. All 232 records contain geometry digests and bbox; none contain a geometry object. Counts are records, not unique scenes across polygons. Current compact_item stores bbox, digest and coverage metrics but not footprint geometry. canonical_sha256 sorts JSON keys, not coordinate order. Bbox and digest cannot establish topological equality.

Reproduce with python -m scripts.audit_sentinel_frozen_footprints --archive <downloaded ZIP>. This reports field presence only. No CDSE calls, raster, Azure writes or source modifications.

Next: investigate whether an independently preserved original STAC response exists with a matching digest. If unavailable, retain the old evidence and design a separately versioned prospective control baseline; do not substitute current geometry for historical geometry. No live pilot retry or digest bypass pending review.
