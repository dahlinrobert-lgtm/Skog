# G2c.2 — synthetic AIV coverage, exact snapshot reconstruction and delta storage

2026-12-28. Reviewed main `5571f2592c0310bd0631efbd3c2bbbb62a6c9a41`; #2581 verified merged. Independent offline work while actual AIV metadata route remains HOLD. No real data/private storage/production authority.

## Design

Reuse the [G2c.1 observation graph](LANSSTYRELSEN_AIV_OBSERVATION_MODEL_G2C_1_2026-12-28.md), [nature coverage](../scripts/nature_snapshot_coverage_rehearsal.py), and [D1 delta](../scripts/diary_delta_storage_rehearsal.py) principles. This is a separate **synthetic** model, not an actual AIV source page or field contract.

- Independently supplied plan and attempt pins: fixed scope/observation/time, exact raw fixture SHA-256, ordered six synthetic layer units (project, initiative, action, point, line, polygon), planned page member counts including explicit zero-count layers (one successful empty page per zero-count layer). Page receipts bind plan pin, layer, ordinal, result and terminal marker. Membership is SHA-256 of exact typed G2c.1 node/relation projections; relation membership belongs to child's layer. This is an invented normalized membership universe, not actual ArcGIS pagination or an external count proof.
- Complete requires declared model validity **and** exact successful terminal page coverage, counts and per-layer union matching the graph. Duplicate/mismatched/forged pins, wrong layer/member, counts or terminal errors HOLD (reject the attempted archive construction rather than change existing state). Missing or explicitly failed valid pages quarantine; invalid/incomplete normalized model quarantines bounded exact raw bytes under its supplied plan but does not validate raw scope/record identity. No admission of invalid/partial graph.
- Immutable archive candidate: fixed 512-byte chunks of exact original **fixture JSON** indexed by SHA-256, preserving byte order and length, plan, page receipts and disposition for every attempt. Same block bytes may share storage, not object identity. Limits 32 attempts, 256 KiB raw per attempt, 512 combined projected memberships and 64 pages per attempt. Scope/observation/time progression is strict; duplicates/reordered attempts reject. Restore verifies block digests, expected independent ordered plan/attempt pins, exact raw lengths and full re-pack equality; rejects corruption, orphan/duplicate block, reordered refs and changed verdict. Exact source/projection bytes reconstructed, deterministic coverage verdict replayed; no durable transaction, cloud transfer, external authenticity, resource or real-wire cap claimed. Previous complete, partial and failed originals remain present; latest-complete pointer ignores quarantined attempts. Pure in-memory, not an append-only filesystem/process crash implementation. No first-baseline historical alerts, no removal inferred from a missing/empty/failed observation.
- Cross-version identities are NOT inferred from ID spelling, equivalent bytes, or geography. Only separately pinned explicit synthetic continuity between exact adjacent complete observation pins and exact typed node keys permits comparing reported status/date/CRS labels (field-name result only). Conflicting kind/layer, missing/stale/partial or mismatched receipt abstains. No real identity verification or actual change, geometry movement, relation change, absence/deletion or event semantics. Future real mapping must independently establish stable identity and relation semantics before even modeled changes; no auto diary linkage. All actual flags false.
- `scripts/diary_aiv_snapshot_delta.py` / `tests/test_diary_aiv_snapshot_delta.py`: 14 test methods cover exact replay/dedup, missing/failed/empty and multipage coverage, undercount, pins, model quarantine, strict history, corruption/orphan/verdict rejection, explicit continuity and abstention, original whitespace and no I/O, reproducible storage comparison. External pins in tests are caller fixtures, not independently authenticated source evidence. No live adapter.

## Storage comparison (small artificial corpus, not measured provider storage)

16 fixed observations of the six-node/five-relation invented graph. Status changes on every fourth fixture; no geometry coordinates or actual rows. Exactly restore every attempt. Both serialized comparison envelopes include plan/page receipts, dispositions and expected ordered pins. Binary payload bytes represented as base64 in JSON; gzip uses default compression, mtime=0. Run from repository root with `PYTHONPATH=tests:. python -c 'from test_diary_aiv_snapshot_delta import benchmark; print(benchmark())'`.

| Metric | Whole snapshots | Block-deduplicated |
|---|---:|---:|
| Raw payload bytes only | 46,735 | 15,278 |
| JSON envelope bytes | 98,262 | 65,224 |
| gzip envelope bytes | 12,216 | 13,820 |

31 unique blocks for 96 refs. Payload reduction about 67.3%, serialized JSON reduction about 33.6%, **gzip delta is about 13.1% larger** in this small corpus. No universal savings, no billing or throughput prediction. For V1 do not replace the full compressed baseline on this result; retain exact reconstruction contract and compare on diverse representative data after separate authorized sample and actual capacity/restore review. Block alignment shifts may reduce savings. Compression envelope is a benchmark, not an admitted on-disk format.

## Verification and next

57 earlier script/test blobs match exact reviewed main. Python 3.12.16; 14 new targeted methods; 252 diary + 69 nature + 54 Länsstyrelsen = 375/375 targeted local methods PASS on final files; compile PASS. Not full hosted CI or real-source validation. No changes to workflows, registry, status/overview, live route, rights, private storage, permissions, production or cost.

Next G2c.3 independent synthetic geometry-quality contract: geometry type / CRS / coordinate semantics, validity and provenance, precision/uncertainty and abstention; no real coordinates, geography, customer publication or case linking. G2a.1b remains separate HOLD pending source route/method/rights, private destination and scoped owner approval; G3 real sample and G4 production held. D2.2e.2/D2.5/Life2Taiga separate.
