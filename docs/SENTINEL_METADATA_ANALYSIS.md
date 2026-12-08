## Live acquisition-group report #6 – verified

The metadata-only live run [#6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095) completed successfully on main commit `b18e0b5b7af094a3c37d15624465f04a58ce1644`. The report artifact [16221532782](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095/artifacts/16221532782) contains five complete event inventories: 256 Sentinel-1 GRD items and 232 Sentinel-2 L2A items. All 488 item footprints are measured; 451 acquisition groups are measured and each has 100% union coverage of its event polygon. The two individually partial Sentinel-1 footprints for event 6151317 (16.8197% and 80.6916%) belong to one four-item group whose union covers 100% of the event polygon.

All item IDs are unique within each event/collection; group counts and item totals reconcile; no invalid geometries were reported. Safety counters are all safe: metadata-only true, asset/raster requests zero, archive modification false, Azure writes zero, customer publication false.

**Interpretation boundary:** footprint union is not pixel-level cloud/shadow/snow screening and does not detect forest change. This five-event sample is not national validation. A Shapely 2.2.0 deprecation warning remains for `shapely.ops.transform`.
# Sentinel metadata inventory – temporal analysis

## Scope and provenance

This analysis uses only the existing metadata-only report from [Sentinel planned-harvest STAC metadata pilot #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48141787069). The source artifact is [sentinel-planned-harvest-stac-metadata-report](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48141787069/artifacts/16208180239), artifact SHA-256 `7f72809beeafc3d8f3614a71e07e827cf5ea48415da280a46d908aba9e457742`.

The analysis is offline. It does not call STAC, download assets or rasters, modify the archive, write to Azure, or publish customer data. Source snapshot: `20261202T180727Z`; source state SHA-256: `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.

The five-event sample has 256 Sentinel-1 GRD item records and 232 Sentinel-2 L2A item records. All 488 records contain an acquisition timestamp. The analysis counts unique UTC calendar dates per collection and computes the gaps between consecutive unique dates.

## Temporal availability

| Event ID | Municipality | Event area (ha) | S1 items | S1 unique dates | S1 median / max gap (days) | S2 items | S2 unique dates | S2 median / max gap (days) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 6151317 | 2580 | 0.8 | 57 | 45 | 1 / 3 | 52 | 40 | 1 / 2 |
| 5244702 | 2580 | 2.4 | 29 | 24 | 2 / 3 | 34 | 34 | 2 / 2 |
| 6532729 | 2580 | 9.2 | 59 | 48 | 1 / 2 | 30 | 23 | 1.5 / 3 |
| 5208910 | 2582 | 1.7 | 55 | 46 | 1 / 2 | 50 | 40 | 1 / 2 |
| 6527135 | 2582 | 6.4 | 56 | 47 | 1 / 2 | 66 | 25 | 1.5 / 3 |

**Interpretation:** both collections provide repeated observations throughout each selected 57-day search window. Sentinel-1 has a maximum gap of three days between unique acquisition dates in this sample. Sentinel-2 has a maximum gap of three days. This describes catalogue acquisition dates, not proof that every acquisition is usable over the event polygon.

## Sentinel-2 scene cloud metadata

All 232 Sentinel-2 items have numeric `eo:cloud_cover` metadata.

- Median scene cloud cover across all items: **68.8%**.
- At or below 20%: **47 / 232**.
- At or below 40%: **74 / 232**.
- At or below 60%: **107 / 232**.

These are scene-level cloud percentages. They do **not** measure cloud cover over the small event polygon. They are useful for initial catalogue triage only; they cannot establish whether the event area itself is optically clear.

## Spatial coverage limitation

The source report retains each STAC item's bbox and a SHA-256 hash of its geometry, but not the geometry coordinates. Consequently, this report cannot support an exact intersection-area or event-polygon coverage calculation. STAC `intersects` establishes that the returned item footprint intersects the event geometry, not that it covers the entire event polygon.

The metadata-only probe now calculates, while each STAC item geometry is available in memory, the intersection area and percentage of the event polygon covered by that item. Areas are measured after transforming both geometries to equal-area CRS EPSG:6933. The report retains the event polygon area, intersection area, coverage percentage, a status/reason code and the existing item geometry hash; raw geometry coordinates are not retained. Missing, invalid, empty, non-polygon or failed-intersection geometries are marked unavailable rather than repaired silently or treated as full coverage. A valid footprint with no overlap is a measured zero-percent result.

The existing live artifact predates these metrics. The new implementation has not yet been live-verified; a fresh metadata-only run is required after separate approval.

## Time-anchor limitation

Each search window is based on `Inkomdatum + 42 days`, with a window from 14 days before through 42 days after that provisional anchor. This is a pilot search heuristic, not a verified planned or actual felling date. The acquisition-date patterns therefore do not establish before/after timing relative to the real harvest.

## Reproducible analyzer

`scripts/analyze_sentinel_metadata_inventory.py` validates that the source report is complete, both collections are present, item counts and stable IDs reconcile, and all safety counters retain their expected values. It produces an offline JSON summary with acquisition cadence and scene-level cloud statistics. Regression tests are in `tests/test_analyze_sentinel_metadata_inventory.py`.

Example:

```bash
python -m scripts.analyze_sentinel_metadata_inventory \
  --input sentinel-planned-harvest-stac-report.json \
  --output sentinel-metadata-analysis.json
```

The analyzer reports item-footprint coverage summaries when the source report contains the new derived metrics. For older reports it explicitly records coverage as not assessed/not reported. It does not infer pixel-level forest change or actual harvesting.


## Acquisition groups and union footprint coverage

The metadata probe now derives acquisition-group coverage while STAC item geometries are available in memory. This addresses an important limitation of per-item coverage: two adjacent or overlapping Sentinel scenes can jointly cover an event polygon even when neither scene covers it alone.

- Sentinel-1 GRD items are grouped only when UTC acquisition date, platform, orbit direction and relative orbit are available and agree; instrument mode and polarization are retained as additional grouping metadata. If orbit identity is missing, the item remains its own group rather than being combined on date alone.
- Sentinel-2 L2A items are grouped by exact acquisition timestamp and platform, allowing adjacent tiles from the same acquisition to be assessed together.
- Footprints are unioned in EPSG:6933 before intersection with the event polygon. The report retains group metadata, item counts and derived union area/coverage only; raw item geometries are not persisted.
- If any item geometry in a group is missing or invalid, the group is marked unavailable rather than reporting a potentially misleading partial union.
- Group coverage remains metadata geometry only. It does not establish pixel validity, cloud/shadow/snow conditions, or forest change.

The offline analyzer reports group counts, measured/unavailable counts and median union coverage when the group fields exist. Older artifacts remain readable and are not assigned invented group results. Synthetic regression tests cover two partial Sentinel-1 slices whose union covers the event polygon and ensure different relative orbits are never merged into one group.

This is preparatory metadata work for retrospective detection calibration; it does not change the provisional Inkomdatum + 42 days anchor, trigger a live query, download assets/rasters, or create alerts.

## Acquisition-group union coverage – implementation merged

PR [#1153](https://github.com/dahlinrobert-lgtm/Skog/pull/1153) merged into main on 2026-12-08 (merge commit 2978061d6e70a59730d81c142c219a765a3226d9). The metadata probe now computes union footprint coverage per conservative acquisition group.

- Sentinel-1 GRD grouping requires matching UTC acquisition date, platform, orbit direction and relative orbit. Items without orbit identity are kept separate. Instrument mode and polarizations are retained as metadata.
- Sentinel-2 L2A grouping uses exact acquisition timestamp and platform.
- Footprints are unioned in EPSG:6933 while item geometries are in memory. Only derived group metrics and safe metadata are persisted; raw geometry coordinates are not.
- A group with missing or invalid item geometry is unavailable, rather than reporting a potentially misleading partial union.
- The offline analyzer validates group count/structure and summarizes measured/unavailable group coverage. Synthetic tests cover complementary partial Sentinel-1 footprints and separation of different relative orbits.

**Verification boundary:** PR merge and all three merge-commit checks are verified successful: build #48167702458, test #48167705060 and customer-ui-tests #48167705229. No new metadata-only live run has validated these group metrics. Existing live artifact #5 predates this implementation. The work remains metadata-only and does not establish pixel validity or forest change.
