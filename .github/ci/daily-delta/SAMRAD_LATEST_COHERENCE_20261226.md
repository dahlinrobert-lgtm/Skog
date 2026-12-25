# PM-033 — Samråd actual latest coherence and repair preflight

Owner on work computer: regional local metadata observation deferred.
#2356 merged. No employer workstation/network execution, new source requests,
private data/credentials, hosted manual run or production changes here.

Pinned current main a446972bf12567671882c227ee65fd001bfd23eb; protected
samrad-monitor-history c317e0c953b3cc877ea6b668e19b912c1d47a4bb.
Nontruncated trees: protected 45 original dated paths; main 44, exact
shared blob identities and no conflicts; daily rebuildable review branch
c99d16d8805956e1b975a534235f111be5f8b2f5 has 31 dated paths (14 missing
from seed), monthly review branch cd978abae868fac7da1eddbdeeb306c5428302d8
has 30 (15 missing); no extras or conflicting bytes in either. These are
retained paths, not daily source completeness or run history claims.

## Actual pointer mismatch found

| Ref | Manifest observation (UTC) | Latest JSON observation (UTC) | Pair |
|---|---|---|---|
| main | Nov 27 16:50:48 | Dec 2 04:30:14 | HOLD — different observations |
| daily review #737 | Dec 23 14:05:29 | Dec 23 14:05:29 | PASS — coherent archived original |
| monthly review | Nov 27 16:50:48 | not independently read here | manifest same as main |

Read both actual manifests from immutable revisions and verified Git blob
hashes, exact compressed snapshot sizes/SHA-256 and original Git blob
identities using the already-preserved local seed copies. Used existing
samrad_archive_receipt.validate_payload on both: all three layers exhausted,
counts reconcile, 21 scoped features (0 point, 9 line, 12 area), no geometry
errors, source_total_reconciled=false. Both manifests individually match
their referenced archived original. Re-rendered exact collector
atomic_write_json serialization from each gzip (including indentation/newline):
main manifest's expected latest blob 21eaa0fad44b1bd099150fb693fd480e1ae51e98
does NOT match actual main latest blob 1095859ed39d534fa88c494bb477086bbed687b2.
The actual main latest was independently identified as the Dec 2 original
(990f73e4842f88c9260b8cf91e69152a8c287ebf) by exact re-rendered Git blob
identity. This is inconsistent pair status, not proof customer output lied
or that metadata is missing at source.

The Dec 23 review pair exactly matches protected original
data/samrad_snapshots/samrad_20261223T140529Z.json.gz,
Git blob aa7e92d850e868b51147b7a59671c6bceefed4d4, 400414 compressed bytes,
SHA-256 1a7b353fe620451ee8650f37b5eec5e43ec2d023f10d18829a602e10f3dec317.
Expected manifest blob 8f626962713061e24ab882ebdf98db52c06d2526,
latest JSON f3f1b5b096e0819e23288e52c571fc3015acb3e2.
This is the newest retained original in the protected seed, not proof of
current source coverage. The complete historical archive stays immutable;
no retroactive receipt admission or activation.

## Pair gate and proposed repair

New read-only check in daily-delta reuses existing receipt payload guard.
Actual main case returned HOLD/exit 1, actual Dec 23 review case PASS/exit 0;
compile PASS. Only aggregate outputs committed; no new raw source objects.
Script reads bounded manifest and gzip, exact independently supplied
Git identities, required manifest/path/time, byte SHA-256, structural scope
and count validation, then re-renders JSON and compares expected latest blob.
It does not authenticate input pins, prove source totals, qualify a new
receipt, or write latest pointers. Exact latest Git blob metadata was read
from both public refs, not merely inferred from timestamp.
Reproduce from repository root with PYTHONPATH=. and the independently
retrieved manifest and original gzip, e.g.:

```sh
PYTHONPATH=. python .github/ci/daily-delta/samrad_latest_pair_check.py \
  --manifest /path/to/dec23-manifest.json --archive-dir /path/to/originals \
  --manifest-blob 8f626962713061e24ab882ebdf98db52c06d2526 \
  --snapshot-blob aa7e92d850e868b51147b7a59671c6bceefed4d4 \
  --latest-blob f3f1b5b096e0819e23288e52c571fc3015acb3e2
```

Open #737 contains exactly five changed paths, including missing original,
two latest files and two derived harvest event bundles. Review branch
is incomplete relative to protected seed and its derived bundle was generated
Dec 23, while main's was generated Dec 8; generated_at alone is not adequate
for choosing derived content. Do not blanket merge, close, force-update
or reuse the old derived bundle. Separate owner approval required to
prepare targeted consolidation: fresh main, preserve all 45 original
identities, add only the absent Dec 23 blob already in protected history,
reuse exact coherent pair, rebuild derived event bundles from fresh main
plus complete protected history with existing builder (no new source call),
qualify complete inputs and check both copies equal. Handle any active #737
overlap explicitly with owner (supersede only after verified replacement;
preserve branch/run evidence, no automatic closure/deletion). No customer
release or notification, no legacy receipts fabricated. If builder cannot
be safely reproduced or scope changes, HOLD. This actual coherence gate
should be called by BOTH existing collector routes before future publication;
daily workflow push paths currently can trigger collection on changes to
collector/workflow, so leave those untouched until separately approved.

Subsequently plan independent expected-head/receipt authority for real
production writer. Isolated synthetic remote qualification already exists;
do not repeat that exercise or claim production identity. Daily and monthly
writers must preserve complete originals, share serialization for archive
writes, and advance latest only after qualified persistence and readback.
Regional endpoint remains HOLD; no attempt on work computer.
