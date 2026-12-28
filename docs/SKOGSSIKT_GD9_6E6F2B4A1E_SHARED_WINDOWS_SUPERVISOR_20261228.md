# GD9.6e6f.2b.4a.1e – gemensamt native Windows-supervisorkontrakt (HOLD)

2026-12-28 · INFRA-ONEDRIVE-ACCESS-001. [#2627](https://github.com/dahlinrobert-lgtm/Skog/pull/2627) verifierad mergad. Ägarens A-val avser förberedelse utan verklig datakörning. [4a.1d proveniensmatris](SKOGSSIKT_GD9_6E6F2B4A1D_BUILD_EVIDENCE_MATRIX_20261228.md) har fem PARTIAL/två MISSING, samtliga HOLD, inget godkänt owner-paket eller oberoende reviewer. Den sanerade Mistral-dispositionen #2624 är rådgivning; ingen ny konsultkontakt, usage/version/kostnad fortfarande okänd.

Repo-bas `0a66cde7fb81a0bcf5b3cb5be9d4ef54976036a5`. Tre obligatoriska main-filer, AGENTS, projektregler, backlogg, roadmap, beslut, PR-preflight, inkorg, storage, W0–W6 readiness, 4a acceptance, 2b.4 qualification och [2b.3b](SKOGSSIKT_GD9_6E6F2B3B_SHARED_SUPERVISED_HTTPS_20261228.md) lästa. 28/28 exakta 4a.1d Git-blobbar reread, 14 scoped evidence referenser i [kontrakt V1](SKOGSSIKT_GD9_6E6F2B4A1E_SHARED_WINDOWS_SUPERVISOR_V1.json) (13 av dessa i samma matris samt matrisen själv). Detta är endast dokumentärt gränssnitt, inte körbar implementation, ny programvara, SBOM, runtime eller authority. #2610:s tidigare 118/118 synthetic PASS inte omkört.

## 1. Befintliga seams och föreslagen bindning

En gemensam protocol/policy/custody-kedja, med plattformsspecifik process- och I/O-bindning. **Ingen parallell HTTP-client, ny collector/downloader, generell launcher, alternativ interpreter eller policy-bypass.** Återanvänd verifierad kontraktssemantik; förutsätt inte att POSIX processkod är portabel till Windows.

| Lager | Exakt befintlig seam | Vad som återstår på Windows |
| --- | --- | --- |
| Source scope/identity | `source_acquisition_metadata_mappers` + `source_acquisition_transport_rehearsal._stage` + `source_acquisition_policy_rehearsal.review_pin/review_transfer` (E03–E05 och prior stage binding i pin-matris) | Samma planoberoende stage/pin/rights kontroll, ingen generell live-URL eller vidarebefordrad credential. |
| HTTP plaintext | AIV `_header_fields/_read_response/_exchange_request` (E01) | Bind bounded parser till kvalificerad native I/O. Befintlig Sentinel `HTTPConnection.getresponse()/read(size)` (E11) räcker inte för pre-buffer header och exact EOF/trailing proof. |
| Parent IPC | AIV POSIX `_exchange_frame/_read/_lease` (E02) | Semantisk parity för bounded Windows pipe, cancellation, EOF, one-shot lease. POSIX select/fcntl är inte Windows. |
| Process | Fixed Windows Job fixture E06, guarded composition E08, parent evidence E07/E13 | Exact process/handles, suspended assignment före resume, inga oväntade barn, bounded kill/reap/empty Job; bind till bounded IPC utan generellt command input. |
| Custody | E01/E03 disposable create-only/readback och E08/E09 fixed owned path | No-recall/residency/identity, actual independent readback och owned cleanup; ingen faktisk private durable receipt här. |
| Trust/egress | E01/E03 fixture TLS trust och E10 AppContainer observation | In-memory synthetic only; no-egress bevis separat. Faktisk systemtrust/identity/egress och privat lagring först 4a.3. |

E06:s fixed Job har active process limit one och inherit-list för en ready event; den är inte den gemensamma TLS/pipe-supervisorn. E07:s 1024-byte native stdout JSON med tom stderr är inte en pipe-body transport. E02 skickar stderr till DEVNULL, så observerad tystnad kan inte tolkas som verifierat tom stderr. E03 worker läser hela den lokala syntetiska TLS-bodyn innan den skriver pipe-header/body; både worker-plaintext och parent-pipe måste separat begränsas. Ingen påstådd ny Windows-paritet. E11:s spawn+small receipt observerar direct child; den styrker inte hard process-tree bound.

## 2. Kontraktets gränser och fasordning

| Domän | Kandidatgräns / status |
| --- | --- |
| HTTP plaintext header | 4096 B inklusive CRLFCRLF; läs/validera före leverans av body. |
| Intern pipe-header | 4096 B inklusive newline; parent verifierar före body. |
| Metadata logical body | 256 KiB/svar; högst fyra metadata-svar och 1 MiB aggregate. Samma logical body jämförd inom två läslager, inte dubbelräknad som provider bytes. |
| Reject sentinel | Högst ett extra byte per felande/bounded reader vid gränsen; separat reject-observation, ej accepterad body; stäng fasen omedelbart, ingen ny dispatch. |
| Befintlig native receipt | ≤1024 B stdout och tom stderr i E07, separat från dataframe. |
| Föreslagen aggregate receipt | ≤4096 B sanitized, fast schema och independent witness i 4a.1f, inte en body eller tillgänglig storage. |
| Session | 60 000 ms kandidat från före lease attempt, en monotonic parent deadline, inget nytt 60s per child. Setup/cancellation/fsync/parsing/cleanup hard enforcement inte styrkt. |
| Kill/reap/cleanup | Separat budget fortfarande null; ingen omtolkning av tidigare one-second POSIX cleanup eller Windows fixed fixture waits till full OS guarantee. |
| Fysisk wire/TLS/kernel | Hard cap null; logiska läsgränser är inte fysiska transportgränser. |
| Verkliga requests/owner sessions | 0 tillåtna / 0 godkända. |

Föreslagen konceptuell ordning (inte godkänd exekveringsplan): preflight → lease → fixed child → worker HTTP header/body → parent pipe header/body → exit/reap → stage validation → nästa fixed phase **endast** när föregående fullständigt godtagbar → independent create-only fixture/readback → owned cleanup → independent sanitized receipt → terminal HOLD för live. Före nästa fas krävs verifierad tidigare stängning och återstående gemensam deadline. Lease-consumption får inte raderas på ett sätt som möjliggör omkörning; marker retention i resident owned scope måste själv kvalificeras. På första avslag, drift, timeout, okänd process eller cleanup-fel: ingen ytterligare dispatch, ingen fallback, ingen delvis godkänd pin. Separat kill/reap observerar process, Job och stängda handles; endast exakt egna payloads får städas, aldrig privata filer eller okända kataloger.

De tidigare fixed GitHub/STAC-profilerna innehöll 6 respektive 4 **syntetiska total exchanges**; de är inte den framtida 4 metadata GET-granten. 4a.2 exakt owner-phase-plan kvar null: endast de redan pinnade 4096-byte owned file och 144-byte invented ZIP, eventuell in-memory framing, inga riktiga requests, sockets, DNS, certifikatimport, credential eller archive extraction; profile/operation/scope måste bindas separat före samtycke. 144-byte ZIP:s befintliga SHA-256 är `636eb0a4500eae642ac2e51f7dcf21cc5a600103cde2d3f351a66551fc01080a`; ingen ny fixture eller body hämtad/räknad här.

## 3. Tolv krav med evidens och gap

### S01 – preflight_and_identity (PARTIAL / HOLD)

- Referenser: E07, E08, E14 i V1.
- Föreslaget kontrakt: Fixed reviewed runtime and source/fixture pins, trusted resident owned root, no existing private input. Verify provenance and W0-W4 before separately approved owner session; no chosen executable.
- Saknad kvalificering: Exact package, trusted source-to-binary, policy, normal OS-loading, qualified reviewer.

### S02 – single_lease (PARTIAL / HOLD)

- Referenser: E02, E03 i V1.
- Föreslaget kontrakt: Retain one-shot semantics: consume before first attempted dispatch, serialize, no retry/fallback, fail closed on ambiguity or collision. Marker only in approved owned scope; cleanup payload not replay state prematurely.
- Saknad kvalificering: Windows-specific create-only lease/identity and crash/restart custody; POSIX flock not Windows.

### S03 – fixed_process (PARTIAL / HOLD)

- Referenser: E06, E07, E13 i V1.
- Föreslaget kontrakt: Bind fixed reviewed child to session/phase; suspended creation, assign Job before resume, restricted inherited handles, independent process identity, no arbitrary executable/URL/command. No unexpected descendants.
- Saknad kvalificering: Windows fixture has one ready event, no approved shared pipe/TLS binding, no qualified package.

### S04 – http_plaintext (PARTIAL / HOLD)

- Referenser: E01, E03, E04, E11 i V1.
- Föreslaget kontrakt: Read header through CRLFCRLF within logical 4096 bytes before any body delivery; strict ASCII/closed framing, length and source-specific status/type. Reject malformed, duplicated fields, transfer coding, truncation or trailing bytes. Separate 256 KiB logical body limit and ≤1 reject sentinel at boundary per failed read layer.
- Saknad kvalificering: Native HTTPConnection getresponse/read(size) cannot prove exact pre-buffer header/trailing-byte bounds; physical wire not bounded.

### S05 – internal_pipe (PARTIAL / HOLD)

- Referenser: E02, E03, E06, E07 i V1.
- Föreslaget kontrakt: Parent independently bounds newline-delimited internal frame header to 4096 bytes; validates exact stage url/status/headers/auth/cookie shape before body. Per-stage body cap and aggregate; count reject sentinel separately and stop on first rejection. Pipe bytes are not additional provider body.
- Saknad kvalificering: POSIX select/os.read and fcntl are not Windows; Windows bounded cancellable pipe/EOF and separate stderr evidence not qualified.

### S06 – budget_and_deadline (PARTIAL / HOLD)

- Referenser: E02, E03, E04, E06, E11 i V1.
- Föreslaget kontrakt: One parent monotonic 60 s candidate session deadline starts before lease attempt and includes all subsequent work to final acceptance, no fresh budget per child; 4 metadata responses, 256 KiB each, 1 MiB logical aggregate. Outer timeout must reject late success, terminate/reap; cleanup limit is separate and not yet set.
- Saknad kvalificering: Prior child local 60s and fixture waits not proof of shared hard deadline; spawn, storage, parsing and actual cancellation not proven.

### S07 – source_validation_and_phase (PARTIAL / HOLD)

- Referenser: E03, E04, E05 i V1.
- Föreslaget kontrakt: Reuse exact stage and source metadata mappers; parent validates expected phase + independently expected plan before next dispatch; complete evidence before transfer. Different native source adapter semantics stay separate.
- Saknad kvalificering: Windows binding and actual stage response/identity not proved; synthetic 6/4 profiles are not four approved live GETs.

### S08 – no_egress_and_auth (PARTIAL / HOLD)

- Referenser: E01, E03, E05, E10 i V1.
- Föreslaget kontrakt: 4a.2 in-memory synthetic only, no sockets/DNS/system CA/actual auth. Marker flags derived from actual fixed synthetic request, not caller assertion. Actual system trust/credential/egress and original redirect target separately gated in 4a.3/2c.
- Saknad kvalificering: No-egress enforcement unqualified; no socket-provider error or omission of network activity may be promoted.

### S09 – kill_reap_and_cleanup (PARTIAL / HOLD)

- Referenser: E02, E06, E07, E13 i V1.
- Föreslaget kontrakt: On all terminal failures cancel, terminate/reap direct child or assigned Job, observe empty Job and closed handles, independently confirm owned cleanup; never recursively delete unknown objects. Unknown cleanup quarantines session, no subsequent phase.
- Saknad kvalificering: Actual total kill/reap/cleanup budget null; prior fixture waits are not hard process-tree guarantee, POSIX direct kill does not prove process-group cleanup.

### S10 – fixture_custody (PARTIAL / HOLD)

- Referenser: E01, E03, E07, E08, E09 i V1.
- Föreslaget kontrakt: Only 4096-byte fixed owned fixture and pinned 144-byte invented ZIP; create-new, exact handle identity and independent readback/digest; no recall, overwrite or actual archive extraction. Disposable stage cleanup before positive synthetic observation.
- Saknad kvalificering: Windows durable/ephemeral semantics, resident owned root, no-recall and identity before/during/after remain unqualified.

### S11 – witness_and_receipt (PARTIAL / HOLD)

- Referenser: E06, E07, E13, E14 i V1.
- Föreslaget kontrakt: Separate native stdout receipt ≤1024 bytes with empty stderr for its existing fixture; private internal pipe header ≤4096 bytes; proposed aggregate sanitized receipt ≤4096 bytes under independent parent observations. Distinguish NOT_RUN from measured zero. No raw fields, provider IDs or private paths.
- Saknad kvalificering: Independent reviewer unassigned and aggregate schema/witness acceptance plan not yet a qualified runtime; POSIX DEVNULL does not establish empty stderr.

### S12 – operational_separation (MISSING / HOLD)

- Referenser: E03, E05, E14 i V1.
- Föreslaget kontrakt: All receipts HOLD for live even on synthetic consistency. Separate explicit grants for owner session, actual HTTPS trust/egress/runtime/private custody, metadata, original and archive. No fallback or automatic promotion.
- Saknad kvalificering: No eligible selected owner package, actual transport or private destination qualified.

11 PARTIAL och 1 MISSING beskriver **dokumentärt stöd**, inte runtime-resultat. Samtliga 12 operativa krav HOLD. Q1–Q6/W0–W5 och B01–B07 förblir HOLD; ingen kandidat/reviewer, no-egress, hard deadline eller live custody verifierad. Gäller även ett framtida synthetic consistency PASS. Windows normal OS-policy/AV, source-to-binary, distribution och faktisk loaded dependencies måste kvalificeras innan separat owner-pass. Ingen bypass, inga real source calls. No-recall (W2 molnplaceholder/residency) är separat från no-retry.

## 4. Återanvändning för flera datakällor

Samma fas-, scope-, budget-, cancellation-, witness- och custody-principer, med source-specific mappers och faktisk kontraktssemantik: GitHub och STAC exakta identifierare/digest; ArcGIS coverage/version om tillgänglig (unknown är inte bytepin); Azure/OneDrive/Drive object/version/conditional/digest-specific; FTPS/local använder egna native protocol/path seams, **inte** påtvingad HTTP framing. Inga universal credentials, ny connector, migration eller rättigheter genom detta dokument. Faktisk source authority, metadata semantik, P0 purpose/minimization/privacy, kommersiell användning och kundvisning hålls separat. Ingen operation på OneDrive, Drive, Azure, Library eller privata PC.

## 5. Kontroller och nästa steg

Statisk dokumentkontroll: 28/28 tidigare Git pins matchar, 14 scoped ref identities, 13/13 ad hoc JavaScript parity-/strukturkontroller och 13/13 valda negativa mutationer upptäckta (ref hash, unknown ref, falsk complete, header/body cap, reject sentinel, stderr, cleanup budget, hard wire, live requests, owner plan, phase order, execution authority). JSON roundtrip PASS. Kontrollerna är lokal dokumentgranskning av kandidatdata, inte ny validator, runtime-test, hard-bound evidence, eller kvalificeringsattest. Ingen code/test suite, binärhämtning eller build.

**Nästa 4a.1f:** separat independent witness-/acceptansplan: prevs. qualification vs actual owner result; bind exact preflight evidence refs, scope, candidate package, qualified reviewer, reviewed bounded kill/reap/cleanup method, fixed negative/positive fixture observations, no-recall/no-retry, separately evidenced no-egress, bounded logical counters and NOT_RUN vs observed zero; define aggregate receipt utan råpayload, privata paths eller credentials. Ingen körning till dess. 4a.2 separat scoped owner synthetic grant bara när kvalificerat; 4a.3 actual HTTPS systemtrust/identity/egress/private custody separat, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD. Tidigare grant consumed, historical expiry reported 2027-01-04 19:28:35 Swedish, availability unknown; ingen omkörning, retention change eller forcering. Ingen ny kostnad, workflow-/policy-/data-status-/production-/kundändring.

## 6. Publiceringskontroll

Initialt 25 observerade öppna PR, 23 med samma state/head/updated som tidigare direkt granskade file sets; nio äldre central-only REVIEW. #2628 och #2629 öppna med aktuellt central AI_HANDOVER overlap, därför kandidatbranch utan central skrivning/PR tills terminal verifierad och ny preflight. Inbox main directory: tidigare UTKAST/README, inga observerade öppna AI-REVIEW title-issues. Census ej atomärt lås, ingen auto-merge.

Efter #2628, #2629 och #2630 verifierat mergade: ny publiceringsbas `9a041700f7ed9564c87863b0ef343967910beee0`. Compare och omkontroll visar oberoende privacy/diary files samt additiv central uppdatering, samtliga 29 unika referensblobbar (28 inherited + matrix JSON) återlästa exakt, tre obligatoriska main-filer återlästa. 23 observerade öppna PR med direkt state/head/fillista; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp. Unik central append, full prior main retained. Ingen auto-merge.
