# GD9.6e6f.2b.4a.1g2b.4b.4b.6 – synthetic N11 catalog/recipe identity and diagnostic gap candidate

Base main `bab9bc0a0f1fdabed26771037f3234dcb5a506a6`, [#2689](https://github.com/dahlinrobert-lgtm/Skog/pull/2689) verified merged. [Joint review](SKOGSSIKT_GD9_6E6F2B4A1G2B4B4B5_SNAPSHOT_MANIFEST_JOINT_REVIEW_20261230.md) remains historical 14 COVERED / 7 PARTIAL / 1 NOT_RUN; this is a bounded additive update, not a V1 revision. Reuse shared source-acquisition namespace, no provider-specific reader. No source download or actual qualification.

## N11 candidate

- Revalidate original G3 inputs exactly; not a claimed result. Separate fictional catalog and Git-recipe-not-real JSON packet, strict exact keys/scope, same complete snapshot identity and ordered all-selected-entry roster, exact entry ID/name/epoch/upstream version/pkgrel/architecture/source claim against G3 immutable-index claims. Match strict JSON structural identity (no bool/int equivalence, no normalization or version comparator). Catalog binds SHA-256 roster of all exact G3 inputs, including archive pairs and witnesses, and exact separately supplied recipe bytes by `fixture-recipe-content-sha256` reference. This is a content-addressed fictional byte reference, deliberately **not an actual immutable Git commit, source tree, trusted catalog, build recipe parser, source-to-binary proof or independently authenticated reviewer**. Rebound digest alone cannot hide mismatching versions/identities against G3. All actual flags false and terminal HOLD, positive SYNTHETIC_IDENTITY_PASS / FIXTURE_CATALOG_RECIPE_IDENTITY_ONLY.
- Same G0–G3 aggregate 64 KiB, 128 dictionary records, depth 12 per packet, 32 package limit and 512-byte string cap. Input bytes only, no Git/file/network I/O, package manager or external callback. Missing/extra/reordered/duplicate entries, mismatched source/name/epoch/version/pkgrel/arch, wrong content reference, changed bytes, predecessor/snapshot mismatch, malformed packets and scope/actual-authority injection denied. Fixed fictional ISL-shaped case uses `fixture-isl`; catalog/index 1.0 versus recipe 2.0, with correct recomputed recipe digest → HOLD_IDENTITY. Both catalog/recipe agreeing on wrong version against pinned G3 also denied. No actual source-provenance promotion.

## Diagnostic reconciliation (no change to V1 or earlier validators)

The first failed gate is kept as observable diagnostic; alternate reasons are not relabelled as V1 exact expected values. Explicit regression observations in new test file:

| V1 case | Original expected | New targeted fixture observations | Disposition |
|---|---|---|---|
| N03 | HOLD_SNAPSHOT | Rebound repo/channel/arch mismatch → HOLD_INDEX; original mixed snapshot/arch in G0 → HOLD_SNAPSHOT | PARTIAL: first failing index gate, no taxonomy change |
| N04 | HOLD_INDEX | Absent index bytes → HOLD_SCHEMA; wrong signature subject → HOLD_TRUST; byte mismatch previously HOLD_INDEX | PARTIAL: parser/trust distinction |
| N06 | HOLD_PACKAGE | Absent index member → HOLD_INDEX; empty package pairs → HOLD_LIMIT; changed archive bytes previously HOLD_PACKAGE and coverage mismatch HOLD_TRUST | PARTIAL: predecessor/parser/trust distinctions |
| N11 | HOLD_IDENTITY | Version mismatch with rehashed recipe; catalog and recipe agreeing against G3 claims both → HOLD_IDENTITY | COVERED in narrow fictional scope |
| N15 | HOLD_TRANSPORT | Original all-null policy only; actual transport caps, expiry and grant enforcement not qualified | PARTIAL, actual HOLD |
| N16 | HOLD_INDEPENDENCE | Original fictional role checks only; builder/reviewer and runtime independence not qualified | PARTIAL, actual HOLD |
| N17 | HOLD_SCOPE | Actual-like scope → HOLD_SCOPE; URL as source identity → HOLD_SCHEMA; actual policy attempt → HOLD_AUTHORITY | PARTIAL: explicit earliest-gate reasons |
| N19 | HOLD_AUTHORITY | Injection into complete synthetic G3 witness → HOLD_EVIDENCE; G0 policy injection previously HOLD_AUTHORITY | PARTIAL: actual flags false, no equivalence claim |

Updated joint synthetic disposition **15 COVERED / 7 PARTIAL / 0 NOT_RUN**, all 22 addressed as synthetic cases, not passed 22/22. No unresolved entirely untested synthetic case; five partial diagnosis rows intentionally retained as V1 exact-reason gaps, N15/N16 material actual prerequisites. Revisit taxonomy only by separately reviewed decision, not a prerequisite for documentary 4b.4c nomination; physical transfer and actual build/runtime remain blocked. No authority change.

## Verification

New tested Git blobs `67735f1824610c1c341cbdf67253c3dcc597a84a` (scripts/source_acquisition_snapshot_manifest_source_identity.py) and `0566e3f5e3df6a845254c315bdb343747d0202f8` (tests/test_source_acquisition_snapshot_manifest_source_identity.py). 11/11 existing materialized Git blobs verified (V1 + five source/test pairs), 44/44 V1 reference pins matched connector responses. Isolated `python -m unittest discover -s tests -p 'test_source_acquisition_*.py'` → 133/133 local methods PASS (17 new: 12 identity, five diagnosis; 116 unchanged). `python -m py_compile scripts/source_acquisition_snapshot_manifest_source_identity.py tests/test_source_acquisition_snapshot_manifest_source_identity.py` → PASS. Actual cryptography, recipe-origin and signature trust not tested. No dedicated hosted test selection or Actions dispatch.

## Next – 4b.4c documentary source/trust/transport nomination

Prepare concrete authenticated immutable snapshot/source and signature-policy evidence requirements using the common transport and preservation contract, not an actual provider selection by inference. Explicitly identify credible candidate and unknowns, exact bounded owner approval proposal before any public metadata or private/local access; no guessed actual URL, keys, quota, spend, source versions or grant. If insufficient, HOLD rather than additional unconstrained discovery. G4/G5 actual remain HOLD: B01–B07 5 PARTIAL/2 MISSING, six UNKNOWN/eight NOT_RUN, actual selections and hard wire/kill-reap/cleanup caps null; 4a.1g2c, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7, 032 HOLD. PM035 actual host qualification pause unaffected. N1 historical baseline pins unchanged. No actual provider/private data/storage access, real metadata/download/install/build/runtime/workflow/source/policy or production change; no extra paid resource initiated (billing/usage unknown). Three mandatory main status docs, AGENTS, project rules/backlog/roadmap/decisions, PR preflight/storage/inbox fetched. 23 observed open PR sets, nine older central-handover-only REVIEW, no active target overlap at initial review; not atomic or authoritative census. Unique appended handover, no auto-merge.

## Publication refresh


Publication refresh after parallel main advance: current main `ed4dfc425c2f11221679c3107fb7cbe75ba8c520`; original tested candidate `07ac735391bd2c46b5e81cef9d4064b936b891cc` preserved. Only mandatory handover changed among reviewed references; entire refreshed handover (including new parallel Älgdata entry) retained. 44/44 exact contract reference pins matched again, unchanged 11 local reference blobs, 133/133 local methods rerun PASS, py_compile PASS, exact new source/test SHA unchanged. No actual provider/private data/runtime, workflow or extra paid resource changes; no auto-merge.
