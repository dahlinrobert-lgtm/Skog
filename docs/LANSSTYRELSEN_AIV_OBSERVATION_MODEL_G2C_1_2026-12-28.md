# G2c.1 — AIV independent synthetic observation model

2026-12-28. Reviewed main `6d67c855d4553cada88490b21cbeaba19c71dd9f`, #2580 merged. Owner uses work computer; G2a.1b live metadata remains HOLD, this is independent offline work. No real data, private device, storage or provider calls.

## Scope and model

The historical [G2a inventory](LANSSTYRELSEN_DIARY_GEOCODING_G2A_2026-12-28.md) reports project, initiative and actual-action ID/GUID candidates and point/line/polygon layers; stable identities, parent cardinality, dates and status semantics are not established. The model is a deliberately artificial normalized projection, not a provider schema, a mapping from those fields, or proof of their current availability.

| Entity | Identity within one observation | Explicit relation | Independent metadata |
|---|---|---|---|
| Project | source/scope/observation/project/project/local ID | no parent | fixture evidence reference |
| Initiative | source/scope/observation/initiative/initiative/local ID | optional project parent | fixture evidence reference |
| Actual-action record | source/scope/observation/action/action/local ID | optional initiative parent | reported status and nullable reported completion date |
| Geometry record | source/scope/observation/geometry/point, line or polygon/local ID | optional action parent | CRS label or unknown, no coordinates |

Every node key contains the complete artificial namespace, scope, observation version, kind, layer and local ID. An identical ID spelling is neither a cross-layer deduplication nor a cross-version stable ID. A real GUID, OID, diary number, name, date or nearby location is not a join rule. A separate explicitly asserted typed parent relation binds both endpoints and a synthetic evidence hash; absence is unlinked, not inferred. Many initiatives per project, many actions per initiative, many geometry records per action allowed in the candidate. At most one parent per child **in this fixture**; competing/duplicate relations, foreign versions, dangling and wrong-kind parents HOLD the whole model. Actual cardinality may differ, requiring an independent mapping decision, not forced collapse.

Status is unknown/reported_planned/reported_complete; date is an independently retained source-reported date candidate. Neither a date nor a reported completion status establishes performed or field-verified work; project and initiative status are not implicitly derived. Explicit unknown CRS is retained as metadata; a CRS label does not validate geometry, location, topology, precision or transformation. No coordinates admitted. No automatic diary link; existing [G2b](LANSSTYRELSEN_DIARY_GEOCODING_G2B_2026-12-28.md) explicit scoped case relation/review contract remains separate. A future adapter must bind exact source observation identities through both models without guessing an ID mapping, validate explicit relationship semantics and keep versions independent.

## Executable offline contract

- `scripts/diary_aiv_observation_model.py`: immutable typed graph, stable sorted output from order-independent node/relation input, exact SHA-256 of original **fixture JSON** retained in receipt. 256 KiB input/512 combined nodes and relations artificial bounds. Reject malformed, duplicate-key, nonfinite JSON, wrong shape/scope, missing pin, incorrect date, duplicate ID or conflicting/dangling relations. Unexpected actual fields, including coordinates, diary number and GUID, rejected rather than silently interpreted.
- Positive verdict SYNTHETIC_MODEL_ONLY only for a complete **declared** synthetic envelope; an empty declared graph does not prove complete coverage, removal or baseline. Incomplete/malformed returns HOLD/no graph. No state transition, history admission, real source/custody, stable ID, geographic quality, performed work, diary linkage, alerts or publication flags become true.
- Caller pin is equality to supplied bytes, not independent source authenticity. Individual evidence hashes are unverified opaque fixture references, no underlying source bytes accessed. Original receipt not a durable archive. Artificial input bounds are not source/provider/host capacity estimates. JSON/validation no I/O, network, CLI, real mapping, workflow, runtime integration or disk persistence.

## Verification

15 new local methods: independently specified six-node/five-relation positive graph, shared spelling in all four roles/three geometry layers, no inferred relation, multiple lawful children, status/date independence, version/scope separation, immutability and deterministic projection, duplicate and competing parent HOLD, wrong-kind/dangling/foreign/hint rejection, no unexpected source data or performed claim, invalid scope/date/partial HOLD, empty graph no authority, cap/pin, malformed JSON and guarded no file/DNS/socket operations. 55 earlier local script/test blobs match exact reviewed main. Python 3.12.16; 238 diary + 69 nature + 54 Länsstyrelsen = 361/361 targeted local methods PASS; bytecode compile PASS. Not full hosted CI or real-source validation.

## Next G2c.2

Build independent synthetic observation/delta and coverage history, using existing D1 and nature coverage admission principles: exact versioned scope, immutable original/projection and relation receipts, complete page/layer proof before any advancement, append-only observation membership, no historical alerts for a first baseline, no deletion from missing/partial/failed observations. Because IDs here are observation-local, content-equality dedup may reduce storage but cannot establish continuity; require independently pinned cross-observation identity/semantics before emitting even modeled change, otherwise abstain. Test exact reconstructability of both independent snapshots and delta storage. G2c.3 geometry types/CRS semantics and quality, integrate G2b only after relation mapping independently proved. G2a.1b remains separate HOLD pending source route/method/rights, private destination and scoped owner approval; G3 real sample and G4 production held. No changes to source registry/status/overview or production.
