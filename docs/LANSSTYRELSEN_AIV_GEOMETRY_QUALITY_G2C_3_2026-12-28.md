# G2c.3 — synthetic geometry quality and spatial abstention

2026-12-28. Tested main `c94d6eeecf95def9438a5507007a3f5dd429d21b`, #2582 merged. Publication base 0520197d2fdad8a1b18835642d17e870d94a5f24 after #2583 (only additive central handover change; tested files unchanged). Owner-private acquisition and real AIV metadata remain HOLD. No real coordinates, geography, provider, private storage or customer access.

## Scope and input binding

Separate offline quality checker `scripts/diary_aiv_geometry_quality.py` / `tests/test_diary_aiv_geometry_quality.py` reuses exact [G2c.1](LANSSTYRELSEN_AIV_OBSERVATION_MODEL_G2C_1_2026-12-28.md) typed node/version binding. G2c.2 coverage and delta history remain independent, not automatically admitted by this checker. The supplied exact packet SHA-256 binds invented coordinates, explicit semantics and independently supplied evidence references to the pinned observation/scope/version/layer/local ID and node evidence hash. The G2c.1 graph must be a valid declared complete fixture. A digest/reference is not an authenticated source, measurement, independent review or actual coverage proof. No source field mapping, no auto join from name/local ID/GUID to another observation or diary. Existing G2b independent explicit case relationship remains held from actual use.

Three supported shape declarations: Point, LineString, Polygon (exactly one closed shell, no holes/multipart). Two-dimensional integers only, reject boolean/float, dimensions, out-of-bounds vertices, type/axis/unit/frame mismatches, malformed/duplicate JSON, unknown properties and wrong input pins. Artificial caps 32 KiB packet and 128 vertices incl. shell closure. Unsupported shape/repair is HOLD, not an assertion that the real provider's shape is invalid.

| CRS label in fixture | Convention | Outcome |
|---|---|---|
| EPSG:3006 | XY, integer millimetres in an invented local origin, +/-1,000,000 mm each axis; **not actual SWEREF coordinates** | Exact integer planar shape checks |
| EPSG:4326 | Explicit longitude/latitude integer microdegrees within +/-180/90 degrees | Range/shape-structure only; ABSTAIN without actual frame/transform evidence; no planar topology/length/area |
| unknown | No coordinates, coordinate convention, grid or uncertainty claims | ABSTAIN; contradictory claims HOLD |

No use of real CRS extent or coordinate transformations, geographic datum, axis inference, centroids, map markers, CRS correction or coordinate swap. The artificial coordinate scale/limits are not project production tolerances. The positive planar branch validates geometry in the invented frame only: distinct vertices, non-overlapping adjacent segments, no nonadjacent segment touch/cross/overlap, ring closure and nonzero signed area; either winding accepted, simple concave shell and straight line continuation permitted. Conservative simple-line rule also rejects closed/self-touching/backtracking lines; these can be legitimate real features, so unsupported in this fixture is not provider invalidity. No multipart, holes, curved or 3D geometry, spatial-index/GEOS certification or robust floating-point real CRS support.

## Accuracy, semantics and abstention

Coordinate grid spacing and stated positional uncertainty are separate optional synthetic metadata. Test-only ceilings: grid <=1,000 mm and stated uncertainty <=10,000 mm; exact integer grid alignment required. Grid precision does not establish positional accuracy; unknown/too-large values abstain (no default accuracy from rounding/decimal places). Negative, noninteger, out-of-bound or grid-inconsistent claims HOLD. A synthetic explicit site assertion and a typed action-parent relation are necessary even for positive synthetic quality, while reference-only, uncertain or unlinked objects abstain even if shape is valid. Valid geometry is not proof of a work site or that work was performed.

Result only bounded decision/reason, shape-valid-in-fixture flag and vertex count for evaluated planar shape. All actual CRS/geometry/accuracy/site/diary-link, spatial analysis and publication authority flags remain false. Geographic and unknown-CRS branches do not claim topology validity. No coordinate output, I/O, network, persistence, runtime/CI/customer integration. No alteration of existing source or raw data.

## Verification

16 local test methods cover invented point/line/shell, unknown CRS, geographic range-only and abstention, axis/unit/frame/CRS refusal, dimension/type/bounds, repeated/overlapping/crossing/touching lines, legitimate straight continuation, malformed/self-crossing/touching/zero-area rings, both windings/concavity, holes/multipart refusal, precision versus uncertainty, reference/uncertain/unlinked, exact scope/version/provenance pins, cap/malformed/partial/stale rejection and guarded no file/DNS/socket operations. 59 previous script/test blobs match exact tested main. Python 3.12.16; 268 diary + 69 nature + 54 Länsstyrelsen = 391/391 targeted local methods PASS; compile PASS. Not full hosted CI or real-source quality evidence.

## Next

G2c.4: thin synthetic integration of G2c.2 admitted complete observation receipt, G2c.3 exact per-geometry quality receipt and G2b independently reviewed scoped relationship; explicit version/key mapping, no inferred join, no fabricated location for unknown/reference/partial cases, no actual site or customer authority. Keep G2a.1b actual metadata separately HOLD until source route, applicable method/rights, private custody and explicit owner approval, then bounded real sample G3 with independent labels (case-link accuracy vs site accuracy, false-links, abstention and coverage); G4 production held. No requirement for further synthetic expansion before separately qualified metadata route if owner-private readiness becomes available. D2.2e.2/D2.5/Life2Taiga separate. No workflow/source registry/status/overview, private storage, production or cost change.
