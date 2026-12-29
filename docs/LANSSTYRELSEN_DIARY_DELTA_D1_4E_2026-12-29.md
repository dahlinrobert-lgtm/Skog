# D1.4e — independent diary checkpoint and custody route decision (2026-12-29)

#2653 verified merged at `a091243ca3c5695b7e228a7cf7b3dae3844e3aee`; three authoritative main documents reviewed. Evidence main `3d0d4676665633ca639b2c5f6928e8e76deeadd1`. This is a documentary design and reuse decision, **not an implementation, provider selection, operational approval or cost quote**. Owner B offline/no new authority contact. D1.4d has 39/39 focused synthetic tests; resetting its in-memory witness can defeat rollback detection. P0.3c and D1.4c are retained unchanged.

## 1. Reuse existing storage and shared authorities

Use [GD9.2a storage roles](SKOGSSIKT_STORAGE_ROLE_AND_CUSTODY_PLAN_20261227.md) and [GD9.5c recovery review](SKOGSSIKT_GD9_5C_RECOVERY_GATE_REVIEW_20261227.md) as the shared contract; do not introduce a parallel storage policy. The latter records 6 routes × 16 requirements, 90 unknown and 6 owner dispositions not granted, zero verified current passes. A diary witness must satisfy the applicable exact-route gates, not inherit a pass from another dataset or synthetic roundtrip.

| Existing route | Documentary role now | Why no independent checkpoint pass |
| --- | --- | --- |
| Owner private PC | Offline fixture and existing owner-local work | Same host/admin/restore domain may roll back together; currently unavailable |
| OneDrive | Preserve source-specific originals, passive manual archive/reserve | No current atomic version readback, independent administration or recoverability proof |
| Google Drive | Existing approved synthetic test scope only | GD9.3b hard wire/deadline/atomic version identity and independence gaps; no real witness grant |
| Existing Azure | Conditional documentary candidate for later machine-readable witness, not selected | Effective access, immutable/monotonic generation semantics, protected admin/restore separation, retention, capacity, rights and cost unverified |
| GitHub | Code/docs and approved synthetic evidence pins | Git history by itself does not establish trustworthy current head, independent administration or rollback resistance; no linkable real record hashes in public repo |
| Cross-environment | Possible separate control domain after explicit qualification | Logical domain labels, separate container/account names or backups alone do not prove independent failure/admin domain; no selected route |

**Recommendation:** no new service and no migration. If a later separate decision requires evaluating an existing Azure resource, first resolve the same PM027 effective access (including shared keys, inherited roles and admin/restore paths), retained authority, retention, region and full cost gates for the exact diary purpose. Historical owner-reported settings and unrelated source permissions are not current qualification. [PM027 retail runbook](PM027_REWETTING_CUSTODY_RETAIL_OWNER_RUNBOOK_20261218.md) explicitly closed the price track as **cost unknown/documented blocker** after #1776; P01–P10 remain open, G5–G7 NO-GO. Do not reopen that decision, query pricing, change credentials/roles, or provision a disposable resource here. No new provider spend was initiated; actual recurring incremental cost is unknown, not zero.

Reuse the *design* from [PM027 ACK lineage](PM027_REWETTING_CUSTODY_ACK_LINEAGE_REHEARSAL_20261218.md) and [external generation](PM027_REWETTING_CUSTODY_GENERATION_REHEARSAL_20261218.md): separately retained expected generation, domain-separated authenticated intent, atomic conditional reserve, exact readback, sealed pending state and loss refusal. Those fixtures already establish local conditional claim and negative controls for all-domain rollback; the external witness is in-memory and not real independent custody. Do not clone the full PM027 protocol or transfer its approval. Review implementation seams before adapting a diary-specific test.

## 2. Proposed exact mapping contract (no real inventory inferred)

D1.4d archive inventory covers complete file hashes, lengths and roles (original, active, retained, quarantine) and logical catalog/anchor, not the physical SQLite file digest and not real field or copy membership. D1.4c per-lane binding is synthetic metadata, not content SHA. Add a separate **proposed relation** between a catalog generation and an exact member/copy, not a second privacy policy or a replacement for the existing archive catalog:

- generation identity, immutable manifest/catalog digest, archive anchor, artifact relative identity, role, byte length and digest;
- exact record/member selector and canonical source/scope/coverage receipt; distinguish full, delta and derived membership, including exact base chain;
- full P0.1 UseKey and P0.3c scoped Target (no alias-only joins), current privacy generation, full graph/vector pin, applicable decision/evidence receipt and single copy lane;
- exact canonical *lane payload* digest/length, derivation/producer receipt, version and dependency lineage. A whole ZIP or segment digest cannot stand in for a member or derived payload digest.

Use existing six lanes normalized/index/derived/cache/export/backup; raw/log denied. Permit many-to-many only with explicit distinct membership rows and complete independent expected roster; reject duplicate identity, omitted/extra membership, foreign scope, missing coverage/decision, ambiguous linkage or unknown representation. Identical bytes do not establish same purpose, target or privacy generation. Unmapped or quarantined artifacts remain preserved but never admitted; even a complete catalog is not proof of mapping coverage. Incomplete source observations, absence, baseline and failed collection never trigger deletion or notices. Existing P0.3c restriction/expiry and transitive upstream checks still apply; P0.5 publication admission separate. See [review-only contract JSON](LANSSTYRELSEN_DIARY_DELTA_D1_4E_CONTRACT_V1.json); it contains requirements, not real members or grants.

## 3. Proposed independently retained state protocol

An independent trusted store must authenticate the enrolled scope, policy/version, exact roster/graph, generation, predecessor, archive/custody/primary heads, expected successor, intent digest and fresh challenge. No secrets in repo, no guessable title hashes as public receipts; a hash of a linkable record is not automatic anonymization. Separate authentication keys and effective admin/restore control, independently protected freshness/monotonic counter, bounded reads/writes and authenticated readback required; HMAC alone does not prove independence or freshness. Require immutable, retained history and verified recovery procedure. No bootstrap from observed data.

| State / boundary | Required behavior |
| --- | --- |
| Unenrolled or missing trusted witness | HOLD. Explicit enrollment against independent pinned evidence and separate qualified owner disposition; never use observed local state as genesis |
| Confirmed | Exact independently authenticated fresh head, exact full catalog, privacy/copy mapping, current graph and current permissions; metadata-only review |
| Prepare | Conditional reserve of exact predecessor and nominated successor/intent durably before any local mutation; one winner; pending blocks *all* scopes, also on lost response |
| Apply | Hold witness reservation then custody→primary→archive cooperating locks; verify exact plan; use existing transaction/compaction semantics; preserve originals; no independent local mutation or permission inferred |
| Confirm | Reconcile only exact expected successor through authenticated fresh witness readback/CAS and exact local audits; previous state stays pending, third state HOLD; confirmation response loss stays HOLD until read-only exact proof, no implicit repeat |
| Loss, rollback, restore, key rotation | Lost/stale/divergent witness or uncertain pending HOLD; no automatic reset/re-enroll/repair/adopt/retry. Recover expected current head from separately retained, independently authenticated records and reviewed recovery proof; otherwise stop. Key rotation must bind authorized predecessor and successor with continuity and revoke old replay path; never grant from local copies |

Local locks are cooperative, not distributed transactions. Crash after witness reserve but before local apply must remain pending; after local apply but before confirmation no admission. After confirmation but before acknowledgement, fresh exact authenticated readback is necessary, not assumed commit. Actual external side effect still needs atomic visibility/handoff; no unlock-then-publish or automatic physical cleanup. Independent witness failure may deny availability intentionally; RPO/RTO not demonstrated. Store only minimized scope-bound evidence after purpose, retention, privacy and rights review; no diary contents in witness by design.

## 4. Acceptance and next sequence

D1.4e is a route inventory and design gate, not a verified durable authority. All six routes HOLD; no actual restoration, retention alteration, source collection, diagnostic API, private access, payment, workflow, runtime or customer publication. Source status and data overview unchanged because no source, data or architecture was activated.

D1.4e.1: first read exact PM027 generation/lineage and D1.4d/P0.3c implementation and tests. Reuse the existing seams, not a parallel custody stack. If coverage is missing, perform **one bounded offline synthetic** test candidate for persisted exact pending/confirmed across process restart, complete synthetic membership per lane, missing/rolled-back witness and all-domain rollback negative control. Acceptance: exact one winner, old/third/partial head refusal, lost reserve/commit/acknowledgement HOLD, no auto-enrollment, receipt replay/wrong scope/key/digest denial, missing/duplicate/unmapped member denial, six lanes and raw/log refusal, no physical restoration or deletion, original history preserved. A local persisted test on one machine cannot prove independent real custody. If exact equivalent coverage already exists, record reuse and avoid redundant tests.

Then D1.5 consolidate savings/coverage and readiness from D1.1–D1.4, distinguish measured synthetic from actual unknown, retain real restore/cleanup HOLD until exact source-specific GD9, shared P0.6/privacy and separately approved provider/independence proofs. No arbitrary additional prerequisite PR count. P0.6A harvest pilot remains HOLD; D2.2e.5d collection, pause activation, actual browser/map, P1c/G3/G4/private AIV, Life2Taiga, D2.5b2 independent gold/scoring and customer release remain blocked/paused as previously. No authority contact or automatic merge.

## Evidence pins and validation scope

The contract JSON records 11 documentary Git blob pins at the evidence main. These are provenance identifiers, not operational authenticity. Check route cardinality, all-HOLD/authority flags, exact lane sets, unique mapping keys and pin equality; no executable product code or runtime suite changed or run in D1.4e. Nine documentary structure/consistency checks passed (route identities, all HOLD, inherited 96-gate counts, authority/cost flags, lane sets, unique mapping keys, checkpoint refusal flags, 11 pins, prior handover preservation). Publication base refreshed to `136ef0bf64673033d7380202b4fffdf0477dcc92` after unrelated public toolchain-origin documentation and additive handover only; source status and data overview blob identities unchanged. Readback and mergeability checked separately before publication.
