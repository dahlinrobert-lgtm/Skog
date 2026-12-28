# GD9.6e6f.2b.4a.1f – oberoende witness- och acceptansplan (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2631](https://github.com/dahlinrobert-lgtm/Skog/pull/2631) verifierad mergad. Överordnat ägarval A: förbered privat lokal miljö utan verklig datakörning. [4a.1e](SKOGSSIKT_GD9_6E6F2B4A1E_SHARED_WINDOWS_SUPERVISOR_20261228.md) har 12 krav (11 PARTIAL/1 MISSING), [4a.1d](SKOGSSIKT_GD9_6E6F2B4A1D_BUILD_EVIDENCE_MATRIX_20261228.md) sju byggdimensioner HOLD. Ingen valt owner-paket, oberoende kvalificerad reviewer eller faktisk körbehörighet. Tidigare Mistral-utkast var rådgivning; version/usage/kostnad UNKNOWN, ingen ny kontakt eller kvalificeringskredit.

Bas `00a9015ebf3c54c76e3cfde07f391368c1b4d3a3`. Tre obligatoriska main-filer, AGENTS, regler, backlogg, roadmap, beslut, PR-preflight, inkorg, storage, 4a acceptance, W0–W6 readiness samt 4a.1d/e och 4a.1 provenance receipt-underlag lästa. 34/34 unika referensblobbar återhämtade exakt (29 tidigare union + fem relevanta kontrakt/acceptans/readiness dokument). [V1 plan](SKOGSSIKT_GD9_6E6F2B4A1F_INDEPENDENT_ACCEPTANCE_PLAN_V1.json) är ett maskinläsbart dokument, inte en validator eller ägarattest. Ingen ny process, installer, binary, command, credential, toolchain, network, OS policy-test eller provider/file-operation; tidigare 118/118 synthetic PASS inte omkört.

## 1. Två skilda evidensstadier

**Förhandskvalificering** måste visa att ett legitimt paket och en avgränsad metod är kvalificerbara innan någon owner-session beställs. Oberoende reviewer granskar exakt release/build/dependency closure, faktisk distributionsproveniens, avsett normalt OS-policy/loading-beteende, avgränsad root, redan kvalificerad Windows supervisor, bounded deadline/cleanup och no-egress. Eventuella tidigare hosted/disposable qualification tests behöver separat scope/godkännande. Granskning av plan och redan existerande evidence är inte faktisk owner-machine evidence.

**Framtida owner-resultat** observeras först efter att Robert vid sin privata dator uttryckligen godkänt ett exakt avgränsat engångspass med verifierat paket, reviewer, tid/scope och förhandsgrindar. Actual OS loading, process identity, reader/fixture och cleanup kontrolleras då; de resultaten kan inte krävas som förhandsbevis för exakt samma pass. Vid refusal/unknown stopp; ingen bypass/no retry. Inga nyinstallerade program, policyändringar, credentials eller diagnostik genom denna plan.

| ID | Förhandsgrind | Krav från 4a.1e | Kvalificeringskriterium | Status |
| --- | --- | --- | --- | --- |
| P01 | runtime_pin | S01, S03 | Exact candidate source/build/dependency closure, legitimate distribution, reviewer verification and normal OS policy before owner activation; no package selected. | UNKNOWN / HOLD |
| P02 | scope_and_grant | S01, S02, S07, S12 | Exact fixed phase plan and separately approved one-shot scope, expiry, no retry/fallback, private device confirmed; no grant now. | UNKNOWN / HOLD |
| P03 | resident_root | S01, S10 | Approved disposable root creation and no-recall design qualified on separate evidence; no existing data, hardlinks/reparse/remote objects. | UNKNOWN / HOLD |
| P04 | process_and_framing | S03, S04, S05, S06, S09 | Independent qualification of Windows Job/pipe, logical framing and cancellation, parent time and separately reviewed cleanup budget; prior negative tests on qualified disposable environment. | UNKNOWN / HOLD |
| P05 | isolation | S08 | Independent no-egress evidence for exact selected environment/operation, without extrapolating AppContainer refusal or Linux evidence; any diagnostic needs distinct approval. | UNKNOWN / HOLD |
| P06 | witness_and_custody | S10, S11, S12 | Independent qualified reviewer, exact expectations, sanitized receipt method, proof of cleanup and retention/correction scope; durable actual custody separate. | UNKNOWN / HOLD |

P01 normal loading avser här legitim policykompatibilitet och tidigare relevant kvalificering, inte påstående om faktiskt owner-load. P05 no-egress ska ha oberoende förhandsunderlag för exakt miljö och sedan separat scope-observation; socket-provider failure, Linux proof eller utebliven nätverksaktivitet är inte Windows-egress enforcement. Varje ny diagnostik behöver separat approval. P06 oberoende reviewer ska inte attestera egen implementation, egen build eller egen runtime-observation som enda bevis. ChatGPT:s egen tidigare dokumentation och Mistrals rådgivning är inte oberoende teknikattest.

## 2. Observerade kontrollpunkter och witness

Återanvänd åtta fasta gate-nycklar från #2617:s proposed receipt. V1 här kopplar dem till samtliga S01–S12 och konkret oberoende expected context. Gate-resultat får endast sättas efter faktisk separat observation; all status NOT_RUN idag.

| Gate | Förhandskoppling (minst; alla P-grindar krävs) | S-krav | Faktisk observation (framtida) |
| --- | --- | --- | --- |
| runtime_pin | P01 | S01, S03 | Compare actual loaded reviewed package/runtime identity to independent preflight pin; actual runtime facts not published. |
| normal_os_loading | P01 | S01, S03 | Observe normal OS loading without bypass; deny/refusal/unknown stops. |
| fixture_identity | P03 | S01, S10 | Owned create-new fixture identity before/during/after, independent 4096/144-byte exact readback and digest only within fixed approved plan. |
| reader_framing | P04 | S04, S05, S06, S07 | Separate HTTP and IPC bounded framing, exact phase plan, logical caps and EOF, sentinel separation; parent validates before next phase. |
| process_cleanup | P04 | S02, S03, S06, S09 | Independent parent observes single lease, fixed child, assignment before resume, direct exit/empty Job and handles closed; no late success or replay. |
| no_egress | P05 | S08 | Independently qualified no-egress plus exact observed scope; absence of calls or socket error alone not PASS. |
| owned_file_cleanup | P03 | S02, S09, S10 | Verify only known owned payload objects cleaned; retain lease anti-replay evidence as reviewed; unknown object or cleanup HOLD. |
| receipt_integrity | P06 | S11, S12 | Independent comparison to fixed expected scope/revision, counters and result; no self-attest or automatic authority. |

Witness måste vara separerad från child-egensvar och jämföra parent-observation med oberoende expected package/phase/fixture/limits/grant. Kvalificerad reviewer utses av ägaren; ingen automatiskt tilldelad identitet, självattest eller behörighet. Separera (a) preflight review, (b) utförarens sanerade resultat, (c) independent verifier's disposition, (d) owner decision. Rapportera endast fasta status/booleans/counters och tillåtna offentliga referenser; rå stdout, identifiers, private paths, host/binary fingerprints från owner, credentials, data eller loggar aldrig i publikt repo. Poängsumma är inte acceptans.

## 3. Testfall och avgränsning

V1 har tolv föreslagna negativa/förhandsfall och ett positivt framtida engångspass. Före owner-session måste materialt nya negativa runtime cases kvalificeras på separat granskad disposable miljö under eget mandat, eller befintligt exakt matchande oberoende bevis återanvändas. **Ingen bundling av negativa omkörningar på ägarens dator.** Inget test har körts i denna etapp.

| ID | Fall | Avsedd miljö/steg | Förväntad disposition |
| --- | --- | --- | --- |
| T01 | candidate_identity_or_policy_mismatch | preflight | Reject before owner activation; no process created. |
| T02 | root_collision_or_cloud_recall_risk | preflight | Reject before content; preserve existing objects. |
| T03 | duplicate_lease_or_restart | qualification | No second dispatch; retained marker/independent replay evidence. |
| T04 | unexpected_child_or_handle | qualification | No resume on mismatch; cancel and verify closure. |
| T05 | malformed_or_duplicate_http_header | qualification | Reject before body delivery. |
| T06 | oversize_or_truncated_pipe_frame | qualification | Reject before body on header failure; bounded sentinel and no next phase. |
| T07 | aggregate_or_phase_mismatch | qualification | Stop prior to next dispatch; no promotion. |
| T08 | stall_late_success_or_exit_failure | qualification | Reject late/failed result; cancel/kill/reap bounded and independently observe empty Job. |
| T09 | partial_write_or_readback_mismatch | qualification | No accepted fixture; owned cleanup only. |
| T10 | egress_evidence_missing_or_contradictory | preflight | HOLD without socket/DNS probe. |
| T11 | cleanup_unknown_or_unexpected_object | qualification | Quarantine session; no recursive delete or restart. |
| T12 | receipt_or_expected_pin_mismatch | qualification | HOLD; no receipt acceptance or promotion. |
| T13 | fixed_positive_owner_candidate | future_owner_once | Only after full preflight and new grant: fixed signed-off phase plan; independent positive observation; live HOLD. |

Endast fasta referensfixtures från tidigare plan: owned native pattern 4096 B, SHA-256 `8f04c27407f8082faf5e54b853caf7889a5fccca357e8f653799ab5a10d0d114`; invented ZIP 144 B, SHA-256 `636eb0a4500eae642ac2e51f7dcf21cc5a600103cde2d3f351a66551fc01080a`. Ingen ny payload, arkivextraktion, URL/command input eller verklig source. Exact owner-phase-plan null; ingen positiv körning nominerad. T13 är inte tillstånd eller executable. Om förutsättningar ändras eller ett fel uppstår under framtida pass: stoppa, reapa/cleanup enligt kvalificerad metod, report HOLD; ingen extra dispatch, retry, fallback, no recall för molnplaceholder. Reuse shared metadata/policy/custody/seams, inte specialhämtare.

## 4. Sanerat kontrollkvitto (schemaförslag, ej faktisk receipt)

Utgå från `gd9-owner-synthetic-receipt-v1` NOT_RUN-exempel i #2617, bevara de åtta gate-nycklarna. Föreslagen `gd9-owner-synthetic-receipt-v2-candidate` skiljer explicit de två header/read-domänerna och okänt/ej kört från faktiskt observerat noll. Det är en **föreslagen** version, inte bakåtkompatibilitetsgaranti, migration, implementerad validator eller privat fil. V1 gamla exempel med 0 är exempelvärden, inte observation. V2 NOT_RUN har null i alla counters, elapsed och fixture_revision; numeriskt 0 får endast avse oberoende observerat noll. Actual selected fixture revision binds först till approved pin. Status PASS/FAIL/UNKNOWN/NOT_RUN; reviewer status separat, decision alltid HOLD för live; actual gate PASS får inte ersätta oberoende disposition. Full pass för syntetisk observation först om alla åtta faktisk PASS, deadline/cleanup/independent review PASS och scope/pins/measurements håller; UNKNOWN/NOT_RUN/FAIL ger HOLD. Om witness ej tillgänglig, inget receipt acceptance.

| Domän | Begränsning |
| --- | --- |
| HTTP plaintext header | ≤4096 B inklusive CRLFCRLF; max per response. |
| Intern pipe-header | ≤4096 B inklusive newline; max per response, separat. |
| Logisk body | ≤256 KiB/svar; högst 4 metadata-svar och 1 MiB aggregate, ej fysisk wire cap. |
| Sentinel | Högst 1 extra reject byte per felande reader; två separata counters, aldrig accepted body; stoppa vid första avslag. |
| Native liten fixture receipt | ≤1024 B stdout / tom stderr i befintlig contract; skilt från dataframe och aggregate. |
| Aggregate sanerat kvitto | ≤4 KiB UTF-8, strict JSON one object, fixed keys, no unknown/duplicate keys/free text/trailing data. |
| Parent session | 60 000 ms kandidat från före lease; monotonic one deadline, separately bounded cleanup-budget null. |
| Actual provider/private read | 0 tillåtna; NOT_RUN counters null, faktisk observerad noll kräver witness. |

Counter metadata: eleven fasta counters i JSON; header och max body är maxima per response, aggregate logisk accepted body en gång (ej dubbelräkning worker/parent), sentinel separat. `fixture_bytes_verified` avser endast faktisk verifierade fixed fixtures i approved phase plan, ingen sammanlagd garanti. Ingen hård fysisk TLS-/kernel-/wire cap etablerad; hard_wire_cap_bytes=null. Ingen faktisk kill/reap/cleanup budget godkänd; null blockar owner-nomination. JSON-exempel 826 ASCII/UTF-8 B kompakt, inom föreslaget tak, **inte** en actual signed or independently anchored receipt. Exact parser/witness, actual counters och private destination/retention måste kvalificeras; no token, free text, raw bytes or private IDs. Ingen skrivning till Library/Drive/Azure/OneDrive. P0.3 shared lifecycle/copy/restore principle relevant för framtida actual custody, ingen sådan runtime eller legal approval här.

## 5. Uppdaterad utvecklingsordning och konkreta blockerare

1. **4a.1f – detta planpaket:** granskningsbar mapping av sex preflight, åtta gate observations, tretton testfall, föreslaget kontrollkvitto. Dokumentgrind klar som kandidat, teknisk kvalificering inte klar.
2. **Föreslagen 4a.1g – konkret kvalificeringsbeslut:** säkra evidens för exakt legitimt paket/bygg- och beroendekedja (B01–B07), normal policy, reviewer nomination, exact Windows supervisor, no-egress samt faktisk bounded kill/reap/cleanup. Inventera dokumentära alternativ först; ingen ny installation/build/hosted dispatch/extern konsult utan separat scope. Om legitimt paket/reviewer/metod saknas, dokumentera blockerare och avstå owner-session. Ingen upprepning av samma gamla synthetic matrix som substitut för ny evidens.
3. **4a.2 – faktisk synthetic owner-session** först vid full preflight, explicit ägarval och exakt giltigt engångsmandat. Ingen session nu.
4. **4a.3 – actual HTTPS/systemtrust, identity, egress, framing and private create-only custody** efter separat kvalificering.
5. **2b.5 / 2c / 3** separata metadata/original/archive gates med nya scope-specific grants. Ingen historical retry/retention change; rapporterat artifact expiry 2027-01-04 19:28:35 svensk tid, tillgänglighet okänd. Ingen forcering. GD9.6e5c/d/f GD9.7 och 032 HOLD.

Ingen ny kostnad, private data/PC/storage/credentials/provider, install eller workflow/policy/source/data status/production/customer change. Ingen migration och ingen etablerad data receipt. All actual authority false.

## 6. Verifiering/publiceringskontroll

34/34 exact Git references, 12/12 ad hoc dokument-/paritykontroller (pins, source refs, limits, fixtures, preflight/gates/coverage, case plan, null counters, not-run, receipt shape/bound, authority) och 12/12 selected negative mutations upptäckta; JSON roundtrip PASS. Kontrollerna jämför denna dokumentkandidat mot befintliga pins och fasta förväntningar, inga runtime tests eller full schema enforcement. 23 observerade öppna PR sets med direct state/head/file-list, nio äldre central-only REVIEW, inga observerade aktuella målöverlapp; inte atomärt lås. Incoming main: äldre UTKAST/README, inga observed exact AI-REVIEW title-issues. Unik central append, full prior main retained, no auto-merge.

### Ny preflight efter #2632 (2026-12-29)

#2632 verifierad mergad. Exact main `11e3f9adc9c20e0b9b7261c95b0ab03a2246d7ff`: samtliga 34 referensblobbar fortsatt identiska. 23 observerade öppna PR sets verifierade med state/head/updated och filnamn; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp. Hela aktuella main-handover bevaras, inklusive de parallella diariedelta- och privacy-tilläggen. Evidensmatrisen oförändrad; detta är en dokumentär ombasering, inte ett nytt runtime-bevis.
