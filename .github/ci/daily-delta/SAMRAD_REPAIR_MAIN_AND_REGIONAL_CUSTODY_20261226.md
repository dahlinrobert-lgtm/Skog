# PM-033 — Samråd main verification and regional custody (2026-12-26)

#2367 merged at `007fe87071fe1c19fa0838b1ef66fc98acd986a1`; read back on that commit and refreshed main `ea4792c4439b434231368602ae258bdf5fcdf8c1`. All five expected data paths have their qualified exact Git blobs:

| Path | Git blob |
|---|---|
| data/samrad_latest.json | f3f1b5b096e0819e23288e52c571fc3015acb3e2 |
| data/samrad_latest_manifest.json | 8f626962713061e24ab882ebdf98db52c06d2526 |
| data/samrad_snapshots/samrad_20261223T140529Z.json.gz | aa7e92d850e868b51147b7a59671c6bceefed4d4 |
| data/harvest_event_bundle.json | a9e0305a33a979a2335246e72318576fbd40c3ca |
| docs/data/harvest_event_bundle.json | a9e0305a33a979a2335246e72318576fbd40c3ca |

45/45 original gzip paths, sizes and blob IDs on main exactly match protected history `c317e0c953b3cc877ea6b668e19b912c1d47a4bb`; no extra original paths. #2368 one-shot remains retired; #2370 preservation audit is on main. The PR inventory run 51869904382 passed. Prior independently validated hosted rebuilt bundle retained exactly. This closes the repository data correction, not proof of daily production collection or customer-serving deployment. Pages run 51871505175 on the merge commit was cancelled; newer main Pages run 51871625896 and customer UI run 51871627344 were in progress at review. Check latest deployment separately; no rerun triggered.

## Existing regional protected history

Read nontruncated Git trees and ruleset 28587593, Protect-regional-monitor-history: active, targets refs/heads/regional-monitor-history exactly, deletion and non_fast_forward blocked, no bypass actors returned. Branch head `501b7e115bed2cefdc765f8a4518ee6a11a6114e` contains 917 timestamped archive paths (459 planned/monitor JSON, 458 completed gzip), 321,320,267 bytes. All 917 match path, blob and size at open #1169 head `945066c5ab619dae9aef3975dae9f0cb15d51dc0`; includes all 52 PR archive additions, 8,339,322 bytes. No duplicate archival copy required for these. Ruleset prevents branch deletion/force-push, not ordinary commits that mutate file contents; independent append-only writer/receipt enforcement remains necessary. Metadata inventory is not byte-level replay of all 917 or proof of source completeness.

## Gräsmyr separate custody

#634 head `eee73d2f7e9cad706b88cacf023ef57b93ee6287` has 770 dated snapshot paths; 768 already exact on main and the protected regional branch, two absent on both. Preserve separately without treating a different observation scope as regional or merging its old derived bundles:

- data/snapshots/20261127T215603Z.json — 757,985 bytes; 6ba8d061f37a236b27024d56ab3e6b50ccbb4595
- data/snapshots/completed_20261127T215618Z.geojson.gz — 4,620,628 bytes; a8f3e8b552a661c82380d284c8baaabef47ff26f

Proposed, not executed: owner-approved dedicated `grasmyr-monitor-history` ref anchored at exact #634 head (no new commit or duplicate blob), independently verify tree, protect against deletion and non-fast-forward with no bypass, then separately qualify scope and payload/readback. Branch was absent at review. Do not mix scopes, merge old derived bundle copies, delete original branches or infer that all payloads are complete.

## Next operational decision

#737 remains open and exact audited head c99d16d8805956e1b975a534235f111be5f8b2f5 unchanged. #2370 proved exact original/latest pair and semantic bundle superset; now validated on main. Owner may separately approve closing #737 as superseded, retaining original branch (no merge/deletion). Keep #1169 and #634 open pending separate derived-data disposition, even though regional archive objects are protected. Next prioritize existing Samråd producer-path durable custody and daily receipt wiring (no duplicate source fetch), then owner-approved one-canary qualification before scheduling any change. Regional exact-layer timeout HOLD unchanged. No new source requests, manual runs, production writer, schedule, ruleset, branch protection, source credential or archive mutation performed by this documentation change.
