# PM-033 — owner-approved targeted Samråd repair preparation

#2357 merged at dd00f3d73b444cb213cbd94b851ac85ad3615234. Owner approved
preparing repair with already-collected data while on work computer.
Fresh nontruncated Git tree: protected seed remains
c317e0c953b3cc877ea6b668e19b912c1d47a4bb; 45 paths, current main 44,
all shared blob identities match. The only missing main path is
data/samrad_snapshots/samrad_20261223T140529Z.json.gz,
aa7e92d850e868b51147b7a59671c6bceefed4d4, 400414 bytes.
45/45 previously preserved local public original gzip copies verified
against fresh Git tree sizes and blob identities (18,038,753 bytes).
Review #737 still open at c99d16d8805956e1b975a534235f111be5f8b2f5.
The reviewed Dec 23 latest pair passed the actual check in #2357; main
pair still mismatches. Pin inputs and reuse exact original Git objects;
no raw originals or production latest paths changed in this preparation.

## Why production data is not updated yet

Current builder imports Shapely and pyproj and uses existing JSON Schema
validation. Local default Python lacks Shapely and pyproj; system Python
has pyproj but no Shapely. Existing versions/cached dependencies were
checked without installation. Do not substitute an approximate geometry
engine, copy stale derived bundles from #737, or refresh pointers with an
old derived event bundle. No new dependency installation or network
request in this PR. No new access to user computer.

New read-only review rebuild candidate pins exact public main builder,
planned latest and notification history, current latest pair and old
derived bundles, schema/validator, receipt dependencies, exact protected
45 original Git objects and exact #737 Dec 23 pair. In temporary workspace
build fresh baseline with 44 originals, then candidate with 45 and the
coherent exact pair. Uses existing builder unmodified, schema validation
via builder, two repeated candidate builds must be byte-identical.
Compares regenerated baseline and candidate: no lost source-run,
observation, event or chain IDs, exact planned source runs/observations/
events unchanged; relationship changes measured. Existing published
bundle comparison is diagnostic (possibly stale); all changed/lost IDs
require review before any publication decision. The newest Dec 23
observation must appear, 21 eligible Samråd source runs, source totals
not reconciled. The 24 legacy archived originals are retained, not upgraded
to eligible observations. No gap filling; no change/deletion inference.
Candidate emits only derived review bundle and compact aggregate receipt
with actual package versions, hashes, counts and publication_authorized=false.
Original archives are read-only inputs; no remote writes. Candidate script
compilation PASS, pin census actual PASS, but full rebuild NOT executed
locally due to missing real geometry dependency. No claim that guard or
output has passed the hosted rebuild.

## Proposed next one-shot, not activated

Separate approval: one standard ubuntu-24.04 job max 8 minutes,
manual main only, attempt 1, pinned read-only checkout, no persisted
credentials, exact three source refs plus approved current candidate.
Install ONLY three existing builder dependencies (existing requirements
ranges: Shapely, pyproj, jsonschema and their resolver dependencies,
binary wheels from PyPI, disposable venv, bounded 120 s, no retries).
No Azure/other dependency, no forestry/provider data calls or private data.
Existing local builder runs with PROJ_NETWORK=OFF and 210 s wall bound.
These conditions are not a general egress sandbox. One review-only public
data-derived artifact (bundle + aggregate receipt, one-day retention),
no raw originals, no PR/production/branch write. Sparse checkout transfer
overhead not guaranteed. Source inputs reused from public Git only.
Pin exact dependency versions in receipt for reproducibility; bounds are
not a fully locked dependency set. One explicit user dispatch after fresh
preflight; no automatic retry; retire activation after result.

If hosted result passes, retrieve and independently verify artifact hash,
schema/evidence, exact base inputs and unchanged current source pins.
Review all old-bundle differences. Only then prepare a targeted review PR
adding original Dec 23 blob, matching latest pair and identical new derived
bundle copies (no new source call). #737 overlaps those exact data paths;
owner must approve supersession/handling separately, keep old PR/branch
and run history until replacement verified. No automatic closure or merge.
No customer notification or release approval. If any evidence,
artifact access, pins or build fails, HOLD and report, no partial refresh.

Regional collection stays paused while owner on work computer; no actual
Samråd source access or scheduled workflow change.
