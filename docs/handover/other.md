# Övriga källor och projektspår — överlämning

**Migrerat startankare (historisk evidens, inte en ny statusattest).** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. Läs aktuell main, berörda PR och runbook; äldre eller ofullständigt ankare ersätter inte färsk verifiering.

## Startankare — Routing

Använd källstatus/dataöversikt, backlog och relevant runbook för exempelvis NVR, trafik, ortnamn, polis och nya källor. Skapa separat permanent fil först i samordnad index-PR.

- [Exakt befintligt handoveravsnitt (bascommit)](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L55-L60): Daily snapshot priority — Kungjort avslut och driftcensus (2026-12-30).
- [Källstatus](../SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](../SKOGSKOLL_DATA_OVERVIEW.md), [backlog](../PROJECT_BACKLOG.md).

## Fortsatt dokumentation

Lägg en kort daterad revision här med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner. Ändra inte andra arbetsområdens filer eller det centrala indexet rutinmässigt.

## 2026-12-31 — MRR-001 Bergsstaten/SGU mineral rights feasibility

- Investigation base `0aab20b862e0726b7a3235ec71ccbff8eb065f1b`; refreshed publication base `b3ed73e41e81bf579d9cc7e611c10c745de832a6`; [candidate feasibility and next gate](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md). Official product and catalogue document daily delivery, CC0, 13 collections and separate application/decision/validity/extraction date semantics. No actual feature or runner transport verified.
- HOLD: no activated source, data collection, customer publication or schedule. First candidate scope is four metal/industrial mineral exploration collections; identity stability, completeness, privacy, pagination and cost remain unknown.
- Next: MRR-002 bounded metadata-only runner probe after separate owner approval; then separate minimized identity/date pilot decision. No central index or source status mutation. Review branch `docs/sgu-mineral-rights-feasibility-001-refresh`; actual PR/head via GitHub review metadata.


## 2026-12-31 — MRR-002a offline metadata probe contract

- Base `6b725a62390f9bff69f66c0f03a1887761604bbf`, [MRR-001 #2750](https://github.com/dahlinrobert-lgtm/Skog/pull/2750) verified merged. [MRR-002a evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-002a--offline-transport-and-schema-contract-2026-12-31): exact four queryables stems rechecked; isolated fixed seven-path transport, bounded response body, strict date/identity metadata checks, stop and no retry; 15/15 local synthetic tests and compile PASS.
- No live data or source runner call, no CLI/workflow/schedule/activation, no production or customer change. Soft deadline plus socket inactivity timeout is not hard wall-clock enforcement; body cap not wire cap. MRR-002b: pinned manual runner and owner approval gate, host timeout and offline verification; separate explicit approval before dispatch. MRR-003 onwards remain HOLD.
- Review branch `test/sgu-mrr002a-metadata-contract`; actual PR/head via GitHub review metadata.


## 2026-12-31 — MRR-002b owner-gated manual runner candidate

- Base `7672eee2ff9a0e76d248a6adcb02b622ae4c9c17`, [#2751](https://github.com/dahlinrobert-lgtm/Skog/pull/2751) verified merged. [MRR-002b evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-002b--pinned-manual-host-and-approval-contract-2026-12-31): new isolated workflow and exact code-byte pins, owner/main/first-attempt/approval SHA gate before checkout, cleaned child environment, 235s TERM + 5s kill, five-minute job, strict flushed aggregate rows. 26/26 local tests incl 11 new, compile/YAML PASS. PR tests fake-only.
- No actual dispatch or real SGU data. Body cap isn't wire cap; hosted enforcement and costs unknown; owner gate does not prevent multiple fresh dispatches. Next MRR-002c: after merge/hosted offline evidence, present exact commit and obtain separate owner one-shot approval before manual start; no retry. Source status/production/customer integration unchanged and MRR-003 onwards HOLD.
- Review branch `test/sgu-mrr002b-pinned-manual-probe`; actual PR/head via GitHub review metadata.


## 2026-12-31 — MRR-002c approved attempt HOLD before SGU access

- Base `5b0ec54ecd18786741031c7b3d0ebb69d5a14433`, [#2754](https://github.com/dahlinrobert-lgtm/Skog/pull/2754) merged; [PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52968613883) offline 26 tests success. [Manual #2 run 52970363621](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52970363621): owner gate and pinned checkout/hash passed, Python 3.12 assertion failed on ubuntu-26.04; exact installed Python version not recorded. Source probe skipped, 0/7 SGU GETs. [Evidence and next gate](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-002c--approved-one-shot-stopped-before-source-access-2026-12-31).
- HOLD host-version mismatch, not SGU failure; prior approval consumed, no rerun or actual data. Next MRR-002d explicit host/interpreter qualification in PR-only offline tests, no relaxed version or source gate; separate fresh exact owner approval only after verified hosted evidence. No workflow/source/production/customer change. Review branch `docs/sgu-mrr002c-host-version-hold`; actual PR/head via review metadata.


## 2026-12-31 — MRR-002d fixed host qualification candidate

- Base `25a75588d4c7250c3908a9bd4d397976d4bfd5b1`, [#2757](https://github.com/dahlinrobert-lgtm/Skog/pull/2757) verified merged. [MRR-002d evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-002d--fixed-hostinterpreter-qualification-candidate-2026-12-31): both jobs ubuntu-24.04 candidate and same exact system Python 3.12 gate, existing code pins, clean env, local offline timeout rehearsal. Source/runner bytes unchanged; all prior gates retained. 29/29 local tests (3 new); local /usr/bin/python3 3.13.5 intentionally HOLD, mutated pin HOLD, Bash/YAML/compile PASS.
- No live requests/dispatch; positive hosted qualification (image, version, 29 tests, manual job skipped) remains required, then merge and distinct owner approval for MRR-002e. No actual source data, customer or production change. Review branch `test/sgu-mrr002d-fixed-host-qualification`; actual PR/head via review metadata.


## 2026-12-31 — MRR-002e actual SGU metadata-only PASS

- Base `86a6c11efda34f9a6f47c2a1c878d30b955e4498`, [#2759](https://github.com/dahlinrobert-lgtm/Skog/pull/2759) merged, [PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52971490270) ubuntu-24.04/Python 3.12.3, offline 29/29 PASS. [Approved manual run #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52972832070) metadata job 164012741721 success, exact approved SHA and pins, 7/7 HTTP 200/PASS with terminal PASS/source_activation=false, 13 collections including required four, 19 declared conformance classes, 66,798 response-body bytes. Four queryables schemas confirm permitid string and documented layer-specific dates. [Exact aggregate evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-002e--actual-sgu-metadata-only-transport-pass-2026-12-31).
- Metadata transport verified only; no real features, identity stability, counts, geometry, storage cost or complete baseline. Approval consumed, no rerun. Next MRR-003a offline count-only documentary/contract study and bounded synthetic plan, separately approved real count probe only if supported without features. No schedule, source activation or customer change. Review branch `docs/sgu-mrr002e-real-metadata-pass`; actual PR/head via review metadata.


## 2026-12-31 — MRR-003a count-only feasibility HOLD / synthetic contract PASS

- Base `ea84befbf1b1061c826d0fab763cc7b95dc9e88d`, [#2762](https://github.com/dahlinrobert-lgtm/Skog/pull/2762) verified merged. [Study and evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-003a--documentary-count-only-assessment-and-synthetic-hold-contract-2026-12-31): OGC Core count optional, limit=0 not guaranteed; exact SGU OpenAPI parameters not retrieved through documentary web route. Actual count-only method HOLD, no /items or ZIP requests.
- Inert count fixture contract: fixed four layers, zero distinct from unknown, fail closed on partial/malformed/feature-bearing responses, no total unique permits, no source activation. 7/7 new offline tests and compile PASS, existing suite not rerun locally. No workflow or source/production/customer changes.
- Next MRR-003b: verify exact provider documentation or organize separate owner decision on SGU clarification; consider documented bulk delivery metadata route without ZIP download. Real count or feature access requires separate explicit approval; no guessed fallback. Review branch `test/sgu-mrr003a-count-only-hold`; actual PR/head via review metadata.


## 2026-12-31 — MRR-003b product OpenAPI observed / bulk metadata candidate

- Base `f98182962bf8af814a8b2a206d6aad614c5de6c5`, [#2764](https://github.com/dahlinrobert-lgtm/Skog/pull/2764) verified merged; [PR CI 52974525889](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52974525889) success, worker 0 exact 7 count tests ok. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-003b--product-openapi-observed-nominate-bulk-metadata-only-alternative-2026-12-31): SGU-specific rendered Swagger 1.0.1 OAS3 read, limit minimum 1, conflicting defaults 10/50000, no documented explicit count-only operation; raw OpenAPI bytes not independently captured. Live count HOLD, no /items execution.
- Documented nationwide GeoPackage ZIP candidate; product daily cadence not proof of archive freshness. Prefer bulk metadata evaluation for potential full baseline. Inert exact-scope synthetic HEAD receipt, length/validator classification only, fail closed, no download/source activation. 7 new + 7 retained local contract tests PASS, compile PASS. No real HEAD/ZIP, workflow, storage, production or customer changes.
- Next MRR-003c: pin separate manual-only one exact HEAD candidate, fake tests and bounded host qualification; only then obtain distinct exact main revision owner approval for single request, five-minute job, no extra paid resources, no body read, redirect, retry, GET or Range. Subsequent actual ZIP acquisition requires independent limits/privacy/rights/custody and approval. Review branch `test/sgu-mrr003b-bulk-metadata-candidate`; actual PR/head via review metadata.


## 2026-12-31 — MRR-003c separately pinned HEAD-only candidate

- Base `09bf35369e0ffde35409c5421cd43850a9b655b1`, [#2768](https://github.com/dahlinrobert-lgtm/Skog/pull/2768) verified merged; [PR CI 52977438814](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52977438814) success, worker 1 exact 7 bulk metadata tests ok. [Candidate evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-003c--separately-pinned-manual-bulk-head-candidate-2026-12-31): manual-only distinct owner/main/attempt/SHA gate, exact host/path/method, pinned runner/contract, bounded 16 KiB application header parser, zero post-header application reads, sanitized metadata only, fixed host and external timeout; TLS/kernel buffering not wire cap.
- 18/18 local bulk tests (11 new), compile/YAML/bash PASS; unapproved CLI attempted=0 HOLD, local fixed system Python 3.13.5 correctly rejects, positive host qualification still requires hosted Ubuntu 24.04/Python 3.12.x. No SGU request, ZIP/GET/Range, scheduler, storage, production or customer change; existing workflows unchanged.
- Next MRR-003d after hosted qualification and merge: ask for separate exact-current-main owner approval for single manual HEAD, five-minute job, no extra paid resources; no retry or fallback. A successful response is not package/size/rights/completeness approval; independent package admission gates remain. Review branch `test/sgu-mrr003c-pinned-bulk-head`; actual PR/head via review metadata.


## 2026-12-31 — MRR-003d dispatch revision drift HOLD

- Base `a72d01b66e1ffd103a2c568848b1479dc769bf55`, [#2771](https://github.com/dahlinrobert-lgtm/Skog/pull/2771) merged; [PR CI 52983149417](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52983149417) Ubuntu 24.04 / Python 3.12.3, both pins/host check PASS, 18/18 tests PASS, live skipped. [Manual run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52984929722) owner gate HOLD exit 2: approved main 8332965fefa3b831b1923ad59d0b1269eae2ac9e vs actual a72d01b66e1ffd103a2c568848b1479dc769bf55; checkout, host check and HEAD execution skipped. Six SGU blobs unchanged; unrelated Samrad changes. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-003d--owner-approved-dispatch-stopped-before-checkout-2026-12-31).
- Zero source requests, not source failure; size unknown. No retry or gate relaxation, no new source/production/customer change. Next MRR-003e after merge: coordinate quiet main dispatch window and fresh exact-current-main owner approval before any single HEAD; if drift persists, separate scoped immutable approval design review. No ZIP until independent package admission gates. Review branch `docs/sgu-mrr003d-revision-drift-hold`; actual PR/head via review metadata.


## 2026-12-31 — MRR-003e actual bulk HEAD metadata PASS

- Base `9ba0a649a0ddbbdf35c5b99ea3b57bbae97f0593`, [#2775](https://github.com/dahlinrobert-lgtm/Skog/pull/2775) merged; exact owner-approved execution SHA `b23ae3e5bd5173e90eb1457e6e3565427d62d619`. [Manual run #3 52986095280](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52986095280) bulk_head job 164056902002 success, offline skipped; owner gate, checkout, Ubuntu 24.04/Python 3.12.3, both pins and host check PASS. Terminal sanitized receipt attempted=1, HTTP 200, reported_bytes=2,583,429 (2.58 MB), strong ETag kind, Last-Modified present, application_body_read=0, source_activation=false, download_authorized=false. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-003e--actual-bulk-head-metadata-pass-2026-12-31).
- Actual HEAD metadata PASS only, previous drift HOLD retained, approval consumed, no rerun. No ZIP payload, feature objects, completeness, freshness, actual storage/cost or customer/production changes. Count-only API HOLD.
- Next MRR-004a offline package admission/custody/privacy/rights and bounded compressed/decompressed limits design, then separate owner decision for any actual ZIP GET; no source activation, publication, false deletion or initial historical alarm. Review branch `docs/sgu-mrr003e-real-bulk-head-pass`; actual PR/head via review metadata.


## 2026-12-31 — MRR-004a synthetic package envelope

- Base `b0e45af685a3e67fcad61e4099b0d9f6718edfbe`, [#2778](https://github.com/dahlinrobert-lgtm/Skog/pull/2778) verified merged. Retained HEAD 2,583,429 bytes only; no new source request, ZIP bytes or live owner approval. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004a--offline-synthetic-package-envelope-2026-12-31).
- Inert byte-only ZIP envelope: 10 MiB input, 128 MiB total/member, 64 members, 100:1 declared ratio, safe root names/single exact GPKG, restricted flags/types, bounded member reads, CRC/size and GPKG header check. 38/38 local SGU tests (13 new), compile PASS. Proposed limits and ancillary file extensions conservative and unqualified against actual SGU ZIP. No full ZIP/SQLite validity, security isolation or live data admission. No workflow/source/storage/customer changes.
- Next MRR-004b: strengthen synthetic ZIP and read-only GeoPackage fixture integrity/schema/CRS/count checks; qualify resource and private custody boundaries. Actual GET HOLD until distinct owner approval after rights/privacy, exact custody and transport qualification, no public artifact/raw fields, false deletes or first-baseline historical alarms. Review branch `test/sgu-mrr004a-package-envelope`; actual PR/head via review metadata.


## 2026-12-31 — MRR-004b strict synthetic ZIP/GeoPackage profile

- [#2779](https://github.com/dahlinrobert-lgtm/Skog/pull/2779) verified merged at `6e0421ec6143f5302017e5cbbc48917c68f43a92`; [CI 52988476444](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52988476444) success, worker 1 retained all 13 new tests ok. Refreshed base `6f22f4d0bcf37c9407dc0401a1c8b2e979fa625b`, unrelated algdata handover change only. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004b--strict-synthetic-zip-and-read-only-geopackage-profile-2026-12-31).
- Synthetic stricter contiguous ZIP local/central/deflate/size/CRC checks plus prior envelope unchanged; 4 MiB synthetic uncompressed profile. Real generated in-memory SQLite fixture with GPKG core metadata, page/integrity/FK/SQL restrictions, exact synthetic schema, four fixed candidate layers, declared EPSG:3006 and POLYGON metadata, counts 0/1/2/3; 55/55 local SGU tests (17 new), compile PASS. No verified actual GPKG layout, geometry/date/value validation, host isolation or real data approval. New hosted CI pending.
- Next MRR-004b2: isolated synthetic host resource qualification and private custody decision before real schema census/GET; rights/privacy/transport/owner approval remain independent. Actual GET, count API, source activation, storage and customer gates HOLD. No false deletes or first-baseline historical alarms. Review branch `test/sgu-mrr004b-synthetic-gpkg-profile`; actual PR/head via review metadata.


## 2026-12-31 — MRR-004b2 synthetic Linux process resource qualification

- [#2783](https://github.com/dahlinrobert-lgtm/Skog/pull/2783) merged at `e19ea7a156c8bc77c182c7b605c9253feb98a3b3`; [CI 52993664168](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52993664168) success, worker 0 job 164082361400 all 17 previous new tests ok. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004b2--synthetic-linux-process-resource-qualification-2026-12-31).
- Local synthetic-only Linux prlimit worker: 256 MiB virtual address space (not RSS), 10 s CPU, 15 s parent wall deadline, regular-file size=0, core=0, 32 fds, 4096-byte capped receipt, minimal env, temp mode 0700. Actual inherited limits checked, oversized allocation and 1-byte file growth rejected, generated GPKG fixture PASS; 66/66 local SGU tests (11 new), compile PASS; candidate hosted CI pending. No hard aggregate disk/network/filesystem/custody sandbox, no real data, actual source/production/customer changes or workflow.
- Next MRR-004c private owner-controlled non-synced custody choice/verification, privacy/rights and bounded real transport/host plan; if private host inaccessible retain HOLD and prepare offline preflight only. No real ZIP GET without distinct approval; no actual baseline, data publication, false deletes or first-baseline alarms. Review branch `test/sgu-mrr004b2-synthetic-host-limits`; actual PR/head via review metadata.

- Refresh after [#2786](https://github.com/dahlinrobert-lgtm/Skog/pull/2786) verified merged at `9cd410c0bf216951b786dea6a1966400efbfc507`: old [#2785 CI 53010906920](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53010906920) failed existing Samrad runtime observation, all 11 new SGU tests ok. Shared fix's ordinary/benchmark/GeoPackage CI success. Updated candidate against corrected main; SGU code/tests unchanged, isolated local replay 66/66 plus direct host receipt PASS. Fresh hosted CI required before merge; MRR-004c private custody/rights/transport and actual acquisition stay HOLD. [Refresh evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004b2--refresh-after-shared-snapshot-ci-correction-2786-2026-12-31).


## 2026-12-31 — MRR-004c private custody and bounded acquisition decision plan (HOLD)

- [#2785](https://github.com/dahlinrobert-lgtm/Skog/pull/2785) verified merged at `edaedfc7fc4f7cb3942d3132f2953643c2479344`; [CI 53041182248](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53041182248) all four workers + final test success, worker 3 retained all 11 new SGU tests ok. Synthetic Linux process qualification only. [Plan and checklist](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004c--private-custody-and-bounded-acquisition-decision-plan-2026-12-31).
- MRR-004c1: owner chooses A private non-synced owner PC (recommended), B separately qualified private host, or C offline-only if unavailable. Private path/access/capacity, rights/privacy, retention/recovery and selected OS/runtime remain unverified. No work PC, public CI, sync, actual archive or private inventory. Windows not qualified by Linux prlimit tests.
- MRR-004c2: plan inert fake transport and bounded create-only staging tests, then selected private host synthetic qualification; proposed existing limits retained, not verified or authorized. MRR-004d separate exact one-shot GET approval only after all gates; actual parsing/census, complete baseline, delta/date semantics and daily collection later. No live source request or operational change; all actual acquisition, publication and data/production gates HOLD.


## 2026-12-31 — MRR-004c2a synthetic transfer/staging only

- [#2796](https://github.com/dahlinrobert-lgtm/Skog/pull/2796) verified merged at `51e19830c6255ef2ef834b4a3ec63cb4a7a66969`. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004c2a--synthetic-response-and-create-only-staging-rehearsal-2026-12-31).
- New inert generated-response parser and create-only disposable staging with exact bounded length/write, independent bounded readback/hash, sanitized receipt. 80/80 local SGU tests (14 new), compile PASS, hosted pending. No socket/TLS/HTTP adapter, CLI, extraction, real file input, source network request, storage/production/customer change or baseline replacement. Cooperative deadline and fake framing only, not a hard host/wire limit; actual attempted=0 and all authorization flags false.
- Next MRR-004c2b independent synthetic disk-writing resource supervisor/host plan and qualification; MRR-004c1 private custody/rights/retention remains unverified. No actual GET without distinct exact approved private environment, bounds, scope and owner authorization. All live/data/publication gates HOLD.


## 2026-12-31 — MRR-004c2b synthetic bounded writer and daily-delta direction

- [#2797](https://github.com/dahlinrobert-lgtm/Skog/pull/2797) verified merged at `7f361d898873e6cb5d3df1617cf57d08297634ea`; [CI 53044167253](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53044167253) success, worker 2 all 14 transfer tests ok. [Evidence and delta plan](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-004c2b--independent-synthetic-disk-writing-child-and-readback-2026-12-31).
- Separate Linux fixed synthetic 10 MiB worker with inherited per-file FSIZE, AS 256 MiB (not RSS), CPU 10 s, bounded 15 s child supervisor; one-byte over-cap rejected, parent independently verifies expected file/size/hash. 90/90 local SGU tests (10 new), compile and direct CLI PASS; hosted pending. No hard aggregate disk/RSS or private custody proof, no hard blocked parent I/O deadline, real data or source traffic. Prior no-write host qualification unchanged.
- Owner confirms complete national first batch, then daily **local delta** against last complete accepted baseline; ZIP may still need full daily acquisition. First baseline no historical alerts; added/changed/absent only with qualified keys/schema/scope and complete evidence; failed/incomplete day HOLD, no false deletes; preserve provenance and legal dates separately, immutable history and replay. Actual delta engine not implemented yet; synthetic delta contract planned under MRR-006, may prepare offline before live if private host inaccessible.
- Next MRR-004c2c actual private host aggregate disk/RSS/transport qualification plan; MRR-004c1 owner choice/privacy/retention remains HOLD. All actual acquisition/parsing, daily schedule and customer publication gates HOLD.


## 2026-12-31 — MRR-006a1 synthetic daily delta and exact replay

- [#2799](https://github.com/dahlinrobert-lgtm/Skog/pull/2799) verified merged at `4384a47c4bb9f11494a5c4851d41c00775d92614`; [CI 53045512775](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53045512775) success, worker 0 all 10 writer tests ok. [Synthetic delta evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-006a1--first-synthetic-baseline-daily-delta-and-exact-reconstruction-2026-12-31).
- New in-memory synthetic baseline/delta/replay with fixed fictional namespaces/IDs/date/status/geometry tokens, strict scope/count/duplicate/date guards, baseline no events, identical same-day replay, unchanged/add/update/absence, gap count, pinned target SHA and deterministic reconstruction with tamper rejection. 102/102 local SGU tests (12 new), compile PASS, hosted pending. No legal removal inference/customer events, live source, durable store, actual data/schema or production changes. Synthetic fixture completeness not independently proven actual completeness.
- Next MRR-006a2 matched full-vs-delta capacity and checkpoint/replay measurement; immutable commits/recovery later. MRR-004c1/c2c actual private environment, rights/retention, aggregate disk/RSS remain HOLD; actual one-shot GET requires independent approval and MRR-005 real schema and key/date semantics before production. Full daily ZIP may still be necessary; retain original evidence, no false deletes or initial historical alarms.


## 2026-12-31 — MRR-006a2 matched synthetic capacity and checkpoints

- [#2803](https://github.com/dahlinrobert-lgtm/Skog/pull/2803) verified merged at `77bcda317d9dc59d52fc8a4190213c1923b69ce6`; [CI 53047520432](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53047520432) success, worker 2 all 12 delta tests ok. [Evidence, byte counts and result receipt](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-006a2--matched-synthetic-capacity-checkpoints-and-verified-repack-2026-12-31).
- Two 800-row initial fictional cohorts, 45 attempts each (42 admitted, 2 HOLD, 1 replay), matched gzip frames and common pinned anchor; full versus delta-only, 7/30-accepted-observation checkpoints. Every original attempt restored exactly, checkpoint7 archive repacked to checkpoint30 from verified replay, old archive unchanged. 30-checkpoint totals 186,727 / 294,200 bytes vs full 1,603,710 / 1,640,248; max patch chain 29 vs 6 with interval 7. Both retained archives counted separately, no deletion. 110/110 local SGU tests (8 new), compile/full two-cohort run PASS; hosted pending. Generated normalized data only, no timing/actual storage/network or real SGU estimates.
- Next MRR-006a3 synthetic immutable append/CAS and interrupted-commit recovery; no operational checkpoint/retention/promotion decision. Private custody/rights and actual host/GET/real schema remain HOLD; no real source calls or customer/production changes.


## 2026-12-31 — MRR-006a3 synthetic commit/CAS and local process-exit recovery

- [#2807](https://github.com/dahlinrobert-lgtm/Skog/pull/2807) verified merged at `cd3ce607239dea791f989af82da9318725396dda`; [CI 53048580545](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53048580545) success, worker 2 all 8 capacity tests ok. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-006a3--disposable-synthetic-appendcas-and-interrupted-commit-recovery-2026-12-31).
- Disposable SQLite append-only attempt/chain and separate latest accepted pointer, caller prefix/predecessor pins, BEGIN IMMEDIATE / DELETE/FULL, frame and CAS meta update in one transaction, complete replay audit. Exact latest transaction retry no duplicate. 120/120 local SGU tests (10 new), compile PASS, five actual abrupt child exits across checkpoint/hold commit boundaries; before commit previous prefix recovered, after commit exact retry recognized, HOLD preserves accepted state. Hosted pending. Not power-loss/disk-full/multi-host/actual-custody proof; no external durable witness.
- Next MRR-006a4 checkpoint-tail versus full history audit, synthetic peak staging/restore cost; no operational retention/interval choice. Private custody/rights and actual host/GET/real schema remain HOLD; no real source calls or customer/production changes.


## 2026-12-31 — MRR-006a4 checkpoint-tail recovery with separate full audit

- [#2808](https://github.com/dahlinrobert-lgtm/Skog/pull/2808) verified merged at `6e4dd7b6df03ac6ce2e68e42ffd25e655447b9ee`; [CI 53049603909](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53049603909) success, worker 2 all 10 commit tests ok. [Evidence, limits and exact measurement receipt](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-006a4--pinned-synthetic-checkpoint-tail-recovery-and-sampled-storage-2026-12-31).
- Synthetic full-audited separately pinned manifest and bounded tail recovery verify exact target/accepted bytes, but do not certify earlier prefix or current pointer; missing/corrupt prefix still fails full audit. 128/128 local SGU tests (8 new), compile and direct measurement PASS; hosted pending. 120 fictional initial rows / 35 attempts: checkpoint7/30 final DB 106,496/86,016 bytes, sampled DB+journal max 119,328/98,840; full 35 vs tail 4/2 frames. Fixture only, no hard quota or operational interval/retention decision. Manifest pin not durable external custody.
- Next MRR-006a5 synthetic end-to-end evidence composition and readiness gate; then actual private-environment/rights/host/GET/schema gates followed by real baseline/delta qualification. No source traffic, production, scheduling, customer publication or actual-data authority; HOLD unchanged.


## 2026-12-31 — MRR-006a5 synthetic full daily chain and independent handoff

- [#2811](https://github.com/dahlinrobert-lgtm/Skog/pull/2811) verified merged at `4562f85eb0ba1b97fd70eb8b6ebfe491eefb610a`; [CI 53050729185](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53050729185) success, worker 2 all 8 tail tests ok. [Evidence](../SGU_MINERAL_RIGHTS_FEASIBILITY_20261231.md#mrr-006a5--synthetic-end-to-end-admission-delta-cas-and-recovery-evidence-2026-12-31).
- Generated exact ZIP/HTTP-like receipt, separate synthetic approval pin binding scope/day/response/observation/prior head/prefix; repeat fake transfer and exact package verification before CAS. Transport failure no append; semantic HOLD retained without accepted pointer advance. Full audit and tail readback, exact pinned handoff and COMMIT_REPLAY after uncertain commit; 140/140 local SGU tests (12 new), compile PASS, hosted pending. No new schema, authenticated owner authority, durable external receipt, actual GPKG/host/custody or production proof.
- Next MRR-004c1 owner private route/access decision (A private non-synced PC, B nominated qualified private host, C offline HOLD), then MRR-004c2c actual selected-host synthetic qualification/rights, separately authorized MRR-004d GET, MRR-005 real schema, MRR-006b real baseline/delta and MRR-007 separately gated daily schedule/customer release. Actual source, processing, storage, activation/publication HOLD unchanged.
