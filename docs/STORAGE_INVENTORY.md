## 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A: exakt read-only ARM-plan och offline-reducerare

[#1966](https://github.com/dahlinrobert-lgtm/Skog/pull/1966) mergad `8b1925c9ca4c479a9bc68a59af19bd47b9fb9f09` (head `c80de071d3c0484da0763b6b38759de0c3de0fb5`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961689) job 156245140004: 909/909 + 10/10 arkivtopologi, SDK 12.31.1/core 1.41.0; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961720) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961688) success.

Ny [PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md) med konkret fas A-förslag (ej godkänt/kört). Ett exakt befintligt konto + en befintlig container, privat pinad tenant/subscription/principal/nonce/UTC-fönster; max 8 ARM GET i fast ordning: account, blob service, container, lifecycle, role+deny assignments atScope på konto/container. ARM Storage 2025-06-01 och Auth 2022-04-01 kontrakt kontrollerade i Microsoft Learn. Föreslagen 25 s/request och 300 s total, en samtidig, 256 KiB/svar och 2 MiB totalt, ingen retry/redirect/pagination/discovery/data plane. Separat ägarbeslut om scope, identitet, körplats, verktyg, auth/preflight-budget, kostnad och rapport krävs. Ingen ny resurs eller ändring.

Ny offline-only `scripts/lantmateriet_azure_anchor_census_plan.py` + tests, återanvänder befintliga PM-027:s ARM-metadata normaliserare (exakta blobs oförändrade). Fast plan-/request-SHA bindning (ej autentisering), bounded JSON/strict prefix/ordning/UTC-fönster, exact resource-ID, scope metadata, count+flags; sanerad rapport, 404/403/429 m.m. unavailable, pagination/överbudget/duplicate rows/fel scope/response efter STOP nekas, okända metadata ej tolkade som false. Även alla 8 observerade svar = HOLD, ingen effektiv behörighets-, exakt WORM- eller oberoende restore-verifiering. Ingen CLI/HTTP/credential-dispatch eller autentiserad receipt i nya modulen; post-capture size cap är inte wire-limit. 18 nya testmetoder, 70/70 riktade lokala tester (inkl befintlig fake-CLI, capability och retained regression, 13.339 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory tests.test_lantmateriet_azure_anchor_capability_fixture tests.test_lantmateriet_azure_anchor_sdk_retained -q`. Workflow path+test tillagd utan reducering; hosted CI återstår.

**Nästa grind:** implementera separat inert bounded exekveringskandidat med verkligt wire-attempt/streaming/tidsbudget och autentiserad exakt en-use disposition före dispatch; därefter separat ägarbeslut om konkret privat tuple. Fas B role definitions/groups/PIM/conditions/deny/effective rights, fas C separat HEAD för exakt syntetisk blobversion med WORM-horisont, fas D oberoende admin/restore-domäner och separat syntetisk disposable pilot. Ingen verklig Azure, credentials, data, produktion, schedules, policy/role/delete eller cost-åtgärd utförd. HOLD kvar.

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-EXEC:** [#1971](https://github.com/dahlinrobert-lgtm/Skog/pull/1971) mergad `a136cbe5bdbb8195fe909c5d27f8d16fba1e2906` (konfliktlöst head `bb4059d562576c26d9a6bb36a916b7a13088bd66`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640371877) job 156258980559: 927/927 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640371881) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640371963) success. Ny inert `scripts/lantmateriet_azure_anchor_census_execution.py` + tests: publik fast syntetisk scope och Ed25519-testdisposition binder plan/revision/nonce/tid och budget; lokal create-only/fsync nonce-reservation före spawn, ingen retry. Exakt planerad requestdigest kontrolleras i varje direktbarn, fast bounded buffert och chunkad BytesIO, monoton per-request/total tidsbudget, terminate/kill/reap och stopp vid första fel. Befintlig reducerare, alltid HOLD. 44/44 riktade lokala tester (17 nya + 18 tidigare + 9 PM-027, 7.410 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd, hosted CI återstår. **Gräns:** ingen verklig ägarautentisering, kodattest, oberoende retention, nätverkswire, autentiserad transport eller hard deadline; local marker kan raderas/rollbackas, ingen Azure/creds/data/produktion/schedule/delete. Nästa: separat offline HTTP-wire-kandidat och autentiserad engångsdisposition, därefter separat ägarbeslut. Se [censusplan §7](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#7-offline-exekveringsrepetition-property-anchor-census-a-exec).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-WIRE:** [#1977](https://github.com/dahlinrobert-lgtm/Skog/pull/1977) mergad `034446195c951e7a15568d163210d73af07d741c` (head `f1ad94c190f06509aeb60983a3dfdb48abc11b4e`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642121551) job 156264433788: 944/944 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642121612) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642121689) success. Ny `scripts/lantmateriet_azure_anchor_census_wire.py` + tests: faktisk HTTP/1.1-byteöverföring över fast namnlöst AF_UNIX socketpair, inget nätverksconnect/DNS/TLS. Skild publik test-signaturdomän, gemensam lokal nonce-reservation och befintlig supervisor/reducerare (liten privat refactor, legacy bevarad). En exakt GET-sendall per barn, oberoende syntetisk förväntad request, fasta host/path/query/headers, ingen retry/redirect. Strict bounded headers 8 KiB/64 fält, Content-Length/JSON, 8 KiB recv/256 KiB body, exakt EOF; dubletter, 1xx, transfer-encoding, komprimering, truncation/trailing data nekas; icke-200 ingen body/följning. 59/59 lokala tester (15 nya + 44 tidigare, 24.690 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_wire tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd; hosted CI återstår. **Gräns:** trusted lokal peer och publik testnyckel; ingen faktisk HTTPS, owner auth, kodattest, oberoende retention, fjärrstädning/hård deadline, ingen riktig Azure/creds/data/produktion/schedule/delete. Alltid HOLD. Nästa: offline TLS/HTTPS terminalprofil och autentiserad ägardisposition före separat ägarbeslut. Se [censusplan §8](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#8-offline-http-wire-repetition-property-anchor-census-a-wire).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-TLS:** [#1980](https://github.com/dahlinrobert-lgtm/Skog/pull/1980) mergad `baddd56c9968ec054b0c270e6f5583d1fc9d4582` (head `a00b0eb2776d17533ec6b3b5500a50fdce02e666`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50643132474) job 156267631992: 959/959 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50643132485) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50643132482) success. Ny `scripts/lantmateriet_azure_anchor_census_tls.py` + tests: native TLS/HTTPS över namnlöst lokalt socketpair; separat test-signaturdomän, gemensam nonce-reservation, supervisor och HTTP-parser. Ephemeral syntetisk ECDSA root/intermediate/leaf, TLS>=1.2, strict chain/SAN, SNI, ALPN http/1.1, CN-fallback av. **Fynd:** lokal SSLContext hade extra ambient CA före fixture-root-load; ingen truständring, separat root-only PolicyBuilder/Store verifierar faktisk DER-leaf mot exakt fixture-leaf och förberedd intermediatekedja före HTTP. Native validering fortfarande obligatorisk; ingen bevisad faktisk intermediate-transcript eller produktions-trust. 200 kräver ren close_notify på båda sidor. 72/72 lokala tester (13 nya + 59 regression, 34.147 s), compile/YAML PASS, Python 3.12.16/OpenSSL 3.5.10/cryptography 50.0.0. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_tls tests.test_lantmateriet_azure_anchor_census_wire tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd; hosted CI återstår. **Gräns:** ingen riktig Azure/creds/data/produktion/schedule/delete, ingen owner auth, trusted clock/kodattest, revocation, riktig extern HTTPS/OS-egress eller oberoende retention. Alltid HOLD. Nästa: autentiserad ägardisposition med revisions-/identitetsbindning offline och verifierad trust-/körmiljö innan separat ägarbeslut om exakt read-only Azure-scope. Se [censusplan §9](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#9-offline-tlshttps-repetition-property-anchor-census-a-tls).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-OWNER:** [#1985](https://github.com/dahlinrobert-lgtm/Skog/pull/1985) mergad `7ffe04b54dc28711a72cbe44f4bb361ac926bff2` (head `03418a2990dcdc0c745dbf436f8afec5e667230d`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644625942) job 156272305791: 972/972 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644625850) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644625937) success. Ny `scripts/lantmateriet_azure_anchor_census_owner.py` + tests: F03/PM027-principer, två distinkta publika syntetiska Ed25519-rollnycklar, receipt binder fast issuer/subject/audience/challenge och exakt request; ägardisposition binder request + exakt signerad receipt och beslut. Plan/TLS-profile/revision/nonce/tid/budget/manifest, max 60 s scope. Sex fasta bounded package-källfiler SHA-256-identitetsmätning mot given signerad fixtureförväntan; inte Git-/runtime-/dependencyattest. Denial/fel roll/signatur/substitution/rebind/replay stoppar, befintlig TLS-fixture + nonce-reservation/supervisor/reducerare återanvänds, alltid HOLD. 84/84 lokala tester (12 nya + 72 regression, 28.444 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_owner tests.test_lantmateriet_azure_anchor_census_tls tests.test_lantmateriet_azure_anchor_census_wire tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd; hosted CI återstår. **Gräns:** ingen verklig F03/owner auth/issuer/identity, revisionattest, personoberoende, trusted time, durable challenge-consumption/extern retention, OS/runner-trust, faktisk Azure/creds/data/produktion/schedule/delete. Nästa: verifierad F03-receiptformat och faktisk revisions-/runner-/trustbindning, separat durable-checkpoint och uttryckligt ägarbeslut. Se [censusplan §10](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#10-offline-ägardispositionsrepetition-property-anchor-census-a-owner).


## 2026-12-20 – Separat retained scope-checkpoint före SDK-dispatch

[#1963](https://github.com/dahlinrobert-lgtm/Skog/pull/1963) mergad `6e3534e82d0db394036eadd806cfbada1a75cb8e` (konfliktlöst head `d3a0572b3b9e35a7b375b0ab225a1dc6eb3e10a1`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634979017) job 156242064874: 890/890 + 10/10 arkivtopologi, SDK 12.31.1/core 1.41.0; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634979010) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634979007) success.

Ny offline-only `scripts/lantmateriet_azure_anchor_sdk_retained.py` + motsvarande tester. Återanvänder #1963:s deadlinejournal och befintlig HeadAnchor som femte separat retained checkpoint (inte ny auktoritativ request-/resultat- eller datakälla). Betrodda kanoniska skilda icke-nestade parents; stabil provider-scope-katalog, nya domainseparerade journal/witness-ID för explicit fresh skyddad kandidat; äldre scope-journal-API nekar även tom skyddad pair, ingen adoption/migration. Liten refactor av befintlig scope-provision till gemensam exklusiv layout. Extern reservation skapas först, ingen reprovision om någon domän finns/är partiell. Extern flock hålls över journal/witness/provider-kedjan; unikt inode och distinkta stores krävs. Full semantisk validering av lokalt signerat journalprefix och vittneshistorik, exakt domänseparerad retained prefix-chain jämförs före admission och varje append. Lokal witness commit, extern retained CAS-append, verifiering och därefter lokal primärcommit; child startar först efter samtliga admission-commits, barnets exekveringskonfiguration får inget retained handle; test-factory får sökväg för read-only kontroll. Utfall lika strikt; ingen catch-up, repair, release eller retry.

19 nya testmetoder, 210/210 riktade lokala tester (191 tidigare + 19 nya, 54.602 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_sdk_retained tests.test_lantmateriet_azure_anchor_sdk_deadline tests.test_lantmateriet_azure_anchor_sdk_scope tests.test_lantmateriet_azure_anchor_sdk_generation tests.test_lantmateriet_azure_anchor_sdk_journal tests.test_lantmateriet_azure_anchor_sdk_wire tests.test_lantmateriet_remote_anchor_writer_rotation tests.test_lantmateriet_remote_anchor_provider_witness tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_supervisor_witness -q`. Testat CAS/rotation/omstart, actual SDK child observerar retained admission, två samtidiga processer, lost control ack + faktisk rollback av båda journalstores, samtliga fyra lokala stores efter success, enbart extern rollback, same-count fork, symlink/hardlink/inode-byte, borttagen lokal scope eller retained, partiell provision, äldre API, samt faktiska supervisor-processdödsfall efter extern admission/outcome-commit före primärcommit. Koordinerad rollback av alla fem kopior är explicit negativkontroll: EMPTY kan återuppstå, ingen redispatch. Workflow path+test tillagd utan reducering. Hosted CI återstår.

**Avgränsning:** fem lokala SQLite-filer i två logiskt skilda parents, inte faktisk fysisk/infrastrukturell WORM eller oberoende restore-/admin-domän. Skydd endast när betrodd extern kopia kvarstår och samarbetande skyddad entry point används; all-copy rollback, godtycklig direkt provider-API, alternativa roots/konfigurationer och hela reservationens förlust kvarstår. Ingen process-tree/remote quiescence eller ägarautentisering, ingen live Azure/creds/data/produktion/schedule/delete. Nästa: konkret exakt avgränsad read-only Azure censusplan för effektiv RBAC, Shared Key/SAS, WORM per exakt version, lifecycle/restore och separata domäner; ägarbeslut före verkliga anrop. Ingen molnpilot eller automatisk rotation innan oberoende retention, autentisering, fjärr-HOLD/cleanup och godkännande är verifierade.

## 2026-12-20 – Bevittnad scope-admission före direktbarnsdeadline för SDK

[#1958](https://github.com/dahlinrobert-lgtm/Skog/pull/1958) mergad `f75e25bad8953267077ebc2663c1040227680c8d` (konfliktlöst head `e9bc7ee6b42fda586f2461bd240b9ea0e77848c0`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633509832) job 156237460324: 871/871 + 10/10 arkivtopologi, SDK 12.31.1/core 1.41.0; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633509828) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633509825) success.

Ny offline-only `scripts/lantmateriet_azure_anchor_sdk_deadline.py` + motsvarande tester. Återanvänder exakt #1958:s scope, fyra stores och härledda ID (ingen ny journal/sanningskälla), #1955:s generation-policy/SDK-exekvering lyft till delad plan utan journalägande, #1932:s spawn/monoton deadline-princip och befintlig _reap terminate/kill. Ny opt-in DeadlineScopeSdkJournal kan läsa tidigare scopehistorik men accepterar inte ny admission om konsumerad; äldre API nekar nya deadline-records. Parent ensam journalägare, signed ADMISSION med exakt request/case/budget och witness commit före spawn; child kontrollerar providerinodes/scope, använder endast betrodd spawnbar test-fixture-factory med verklig SDK-terminaltransport (i testerna förbjudna nätverkssockets och requests). Båda providerlåsen täcker SDK-anrop och witness-first commit. Fast bounded shared bytes, ingen blocking receive, exakt worker outcome valideras endast efter observerad tidig process-exit/reap; signerat cleanup-bevis binder admission/request/resultat/pid/exit/tid/case. Parent kontrollerar retained provider-event före separat witnessed success OUTCOME. Vid osäkerhet stannar journalen PENDING_KEEP_HOLD, cleanup-diagnostik bara volatil om bekräftad reaping, inget provider-lock/outcome efter utebliven verifierad receipt. Ingen release, retry eller catch-up.

19 nya testmetoder, 191/191 riktade lokala tester (172 tidigare + 19 nya, 43.768 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_sdk_deadline tests.test_lantmateriet_azure_anchor_sdk_scope tests.test_lantmateriet_azure_anchor_sdk_generation tests.test_lantmateriet_azure_anchor_sdk_journal tests.test_lantmateriet_azure_anchor_sdk_wire tests.test_lantmateriet_remote_anchor_writer_rotation tests.test_lantmateriet_remote_anchor_provider_witness tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_supervisor_witness -q`. Testat faktisk spawn/CAS/rotation, child ser committed admission i båda stores innan SDK, deadline före SDK/efter faktisk control PUT/readback/efter providercommit/efter result, SIGTERM→SIGKILL, lost ack, partiellt/felaktigt/saknat resultat, barnkrasch och witness-ahead gap. Unconfirmed cleanup-gren injicerad efter verkligt reap (inte verkligt unreapable process), manipulerat cleanup, fel request/budget och legacy reopen. Workflow path+test tillagd utan reducering. Hosted CI för ny kandidat återstår.

**Avgränsning:** betrodd fixture factory, public synthetic keys och fast observation; ingen sandbox eller riktig nätverksisolering på OS-nivå, ingen live Azure, creds/data/produktion/schedule/delete. Monoton deadline omfattar spawn, join och workerresultat-validering men **inte** admission, separat cleanup grace, slutlig provider-/journalcommit; inga hårda realtidsgarantier, ingen process-tree/parent-death/remote quiescence. Direktbarnsåtertagning bevisar ej remote PUT-stopp. Koordinerad rollback/fullständig scope-radering/andra roots/legacy bypass kvar. Nästa: oberoende retained scope-/journalbevis och återställningshotmodell; separat ägargodkänd read-only Azure censusplan. HOLD kvar.

## 2026-12-20 – Gemensam lokal scope-HOLD för SDK-kedjan

[#1955](https://github.com/dahlinrobert-lgtm/Skog/pull/1955) mergad `9ad0f87ffd30d391cfe5271da84483388f016e65` (konfliktlöst head `d21cd6c974c973d7b2eb0f47763b70e9814bbeaf`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629079136) job 156223539729: 856/856 + 10/10 arkivtopologi, SDK 12.31.1/core 1.41.0; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629079148) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629079168) success.

Ny offline-only `scripts/lantmateriet_azure_anchor_sdk_scope.py` + motsvarande tester: en betrodd kanonisk fixture-parent och exakt providerbinding väljer samma scope-directory och fyra befintliga storetyper för alla samarbetande anropare. Härledda stabila journal-/witness-ID; ingen anropare får välja en ny journalplats eller identitet per försök. Återanvänder #1955:s GenerationSdkJournal och provider-policy utan ny parallell sanningskälla eller release. Explicit exklusiv provision av hela nya scope-directoryn; partiell provision, saknade stores och försök till omprovision av befintligt scope nekas. Omstart öppnar endast samma bevittnade journal, pending/verified/inkonsistent historik blockerar nya anrop före SDK. Även verifierad operation förblir HOLD; ingen release eller retry. Separata försök med nya signerade nonce/rotation, fel journalbinding, samma scope samtidiga processer (exakt en full kedja med sju SDK-anrop, andra noll), förlorat control PUT-svar (syntetisk blob avancerad men provider oförändrad), faktisk processdöd före SDK/efter control PUT/efter providercommit, borttagna stores, symlink, fel config, partiell provision och ensidig rollback testade. Koordinerad rollback av båda journalstores efter lost ack är explicit negativkontroll: EMPTY kan återuppstå, ingen redispatch i testet.

15 nya testmetoder, 172/172 riktade lokala tester (157 tidigare + 15 nya, 25.610 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_sdk_scope tests.test_lantmateriet_azure_anchor_sdk_generation tests.test_lantmateriet_azure_anchor_sdk_journal tests.test_lantmateriet_azure_anchor_sdk_wire tests.test_lantmateriet_remote_anchor_writer_rotation tests.test_lantmateriet_remote_anchor_provider_witness tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_supervisor_witness -q`. Workflow tillagd path+test utan reducering. Hosted CI för ny kandidat återstår.

**Avgränsning:** scope-HOLD gäller endast samarbetande anropare med identisk betrodd parent/providerkonfiguration och kvarvarande stores, inte annan parent, ny provideridentitet, fullständig scope-radering/koordinerad rollback, direkt legacy-API eller verklig Azure-broker-exklusivitet. Det är avsiktligt en engångsgrind för offline-kandidaten, inte en ny produktionslivscykel. Ingen distribuerad atomisk commit, fysisk WORM/retentionsbevis, process-tree/remote quiescence eller ägarautentisering. Ingen live Azure, creds/data/produktion/schedule/delete eller ny molnlagring. Nästa: direktbarnsdeadline och bekräftad cleanup integrerad med denna scope-admission före spawn, därefter separat ägargodkänd read-only censusplan; HOLD kvar.

## 2026-12-20 – Bevittnad generation/key-auktorisation genom exakt SDK-kedja offline

[#1947](https://github.com/dahlinrobert-lgtm/Skog/pull/1947) mergad `1645daec2cea65eb18ae26dd376549932c9ef073`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50627107855) job 156217398608: 831/831 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50627107905) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50627107863) success. Riktad lokal regression 157/157 (25 nya + 132 tidigare, 23.677 s): `python -m unittest tests.test_lantmateriet_azure_anchor_sdk_generation tests.test_lantmateriet_azure_anchor_sdk_journal tests.test_lantmateriet_azure_anchor_sdk_wire tests.test_lantmateriet_remote_anchor_writer_rotation tests.test_lantmateriet_remote_anchor_provider_witness tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_supervisor_witness -q`. SDK 12.31.1/core 1.41.0, compile/YAML-parse OK; ny hosted CI återstår.

Ny `scripts/lantmateriet_azure_anchor_sdk_generation.py` + `tests/test_lantmateriet_azure_anchor_sdk_generation.py`: återanvänder #1939:s befintliga WitnessedRotatingWriterService-policy och #1947:s WitnessedSupervisorJournal/SDK PUT+exact-version GET i fyra separata lokala fixture-stores, ny identitet. Liten refactor av SDK-journalen (hook för request decode och återanvändbar `_perform`, valfri kontroll före CAS) bibehåller legacy fixture-default. Signerad bounded bundle binder exakt provider-request-SHA, aktuell auktoriserad actor, generation/head/writer/event-count före/efter, retained prefix, ETag/version samt fast fixture-observation. Provider-policy `_apply_rotation` validerar aktuell writer eller fencer och possession-proof innan bevittnad admission och igen före SDK-kedjan; retired writer nekas även för ny begäran i aktuell generation. Exakta canonical state-bytes läses och CAS:as; båda providerlåsen hålls över sju SDK-anrop; provider-event i lokal transaktion commit först efter alla readbacks, sedan separat bevittnad journal-OUTCOME. Observation recheck före control PUT och efter readbacks. Reopen jämför retained prefix och exakt genomförd provider-request/observation/receipt-state mot autentiserad providerhistorik. Allt HOLD, ingen release/retry/catch-up. 25 nya fall inklusive faktisk SDK CAS/rotation/ny writer, fel actor/possession-proof/state/prefix/freshness, rotation mellan admission/dispatch, SQLite-låskontroll, byte/ETag/versionsfel, lost ack och riktiga processdödsfall efter control PUT, witness-ahead provider och provider-commit innan lokalt outcome; även återställning av hela providerparet med kvarvarande supervisorbevis. Ingen nätverksdispatch, verklig auth/credentials, produktion eller data.

Nästa steg: direktbarnsdeadline/cleanup, fortsatt HOLD vid cross-store gap även för nya journaler, samt konkret ägargodkänd read-only censusplan. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md). Ingen live Azure, creds/data/produktion/schedule/delete eller ny lagring.

## 2026-12-20 – Bevittnad engångsjournal för exakt SDK PUT och versionsbunden readback

[#1945](https://github.com/dahlinrobert-lgtm/Skog/pull/1945) mergad `021d56dad9983ea032be9a7ef948dfe0cc857409`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50620196723) job 156195878085: 804/804 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50620196780) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50620196681) success. Riktad lokal regression 153/153 (27 nya + 126 tidigare, 17.635 s): `python -m unittest tests.test_lantmateriet_azure_anchor_sdk_journal tests.test_lantmateriet_azure_anchor_sdk_wire tests.test_lantmateriet_azure_anchor_capability_fixture tests.test_lantmateriet_pinned_sdk_wire tests.test_lantmateriet_pinned_version_sdk_wire tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_provider_witness tests.test_lantmateriet_remote_anchor_supervisor_witness -q`. SDK 12.31.1/core 1.41.0, compile/YAML-parse OK, ny hosted CI återstår.

Ny `scripts/lantmateriet_azure_anchor_sdk_journal.py` + `tests/test_lantmateriet_azure_anchor_sdk_journal.py`: explicit fresh fixture, ny domän i befintlig WitnessedSupervisorJournal/HeadAnchor, två lokala SQLite-stores med witness-first admission före alla SDK-anrop. Signerad exakt request (scope 9768, ledger/nonce, föregångares version/ETag/SHA/byteantal, targetbytes max 512) med separat fixerad requester-nyckel. 7 wire-anrop vid komplett syntetisk kedja: exact-version föregångar-GET → create-only signed intent PUT → exakt intent-GET → control If-Match PUT → exakt control-GET → separat signerad observer-evidence create-only PUT → exakt outcome-GET → bevittnad lokal OUTCOME. Separata injicerade reader/writer klientobjekt, gemensam betrodd lokal transportfake; inte självständig cloud authority. GET en bounded range med exakt version-ID, If-Match, SHA/bytes, 206, response envelope och raw SDK response hook + SDK bytes/properties; inget latest-fallback. Vid fel/avbrott kvarstår PENDING_KEEP_HOLD, även vid exact readback OBSERVATION är diagnostiskt och release=false. Ingen recovery append, nytt anrop eller ny request på konsumerad journal. Faktiska processdödsfall före första SDK-action, efter intent/control PUT, efter outcome-readback, witness-ahead admission och efter komplett lokal commit; separat rollback av journal respektive witness, konkurrerande öppning, stale CAS, wrong bytes/version/ETag, saknat/short readback, lost response och late commit. Barnprocessernas wire-spår visar syntetiska försök, inte persistent extern provider. Ingen fysisk oberoende lagring/all-store rollback-resistens, verklig auth/clock/retention, remote quiescence, hard deadline eller liveintegration. Targetbytes binds exakt men generation/key-policy från #1939 ännu inte komponerad in i denna SDK-kedja; inga nya produktionsmoduler. Ingen publicering/release/delete.

Nästa steg: komponera exakt generation/key-policy, retained provider-prefix och direktbarnsdeadline med denna bevittnade SDK-kedja; konkret ägargodkänd read-only censusplan därefter. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md). Ingen live Azure, creds/data/produktion/schedule/delete eller ny lagring.

## 2026-12-20 – Kontrollblob och separat retained evidens: faktisk SDK-wire offline

[#1942](https://github.com/dahlinrobert-lgtm/Skog/pull/1942) mergad `b929c741931a0129e6b36365dde546aa0a21bc55`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615380302) job 156180869572: 783/783 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615380303) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615380305) success. Riktad lokal regression 107/107 (21 nya + 86 tidigare, 11.374 s): `python -m unittest tests.test_lantmateriet_azure_anchor_sdk_wire tests.test_lantmateriet_azure_anchor_capability_fixture tests.test_lantmateriet_pinned_sdk_wire tests.test_lantmateriet_pinned_version_sdk_wire tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_provider_witness -q`. SDK azure-storage-blob 12.31.1 / azure-core 1.41.0 i temporär dependency-katalog, samma som #1942 CI; compile/YAML-parse OK, nya hosted CI återstår.

Ny `scripts/lantmateriet_azure_anchor_sdk_wire.py` + `tests/test_lantmateriet_azure_anchor_sdk_wire.py`: explicit fixture-only `PutGate`, två fasta .invalid-containers, kontrollblob endast If-Match med explicit föregångar-ETag/version, retained intent/outcome endast If-None-Match: * (sekvens 1–16); max 8192 B body, actual route/headers/body kontrolleras före terminal fixture-dispatch, max ett anrop per gate. Bounded response 201 kräver stark ny ETag, ny fixture-version-ID och tom body; faktisk SDK-resultatmap måste överensstämma. 409 BlobAlreadyExists (create) / 412 ConditionNotMet särskiljs men fortsatt HOLD; annat/timeout/lost ack/late delivery/redirect/503/malformed eller divergent receipt = HOLD. Faktisk SDK i HTTP-transportfake, DNS/socket/requests blockerade; inga verkliga Azure-anrop. Negativtest avsaknad condition före forward, dubblerad header, fel route/body, stale CAS, återanvänt gate, exact version/ETag, ingen retry/redirect. Riktad SDK-regression inklusive tidigare versions-GET. `Receipt.sha256` avser skickade bytes, inte oberoende server-readback. Inte liveadapter, autentiserad receipt, WORM, durable one-shot eller samordnad chain/orchestrator; gate per lokal invocation, ny process/gate kan inte antas spärrad. Tidigare #1939/1942 bevaras.

Nästa steg: komponera signerad intent, retained evidence, wire PUT och durable one-shot/HOLD samt verifiera oberoende exact-version readback; förbered och ägargodkänn separat read-only Azure-census enligt [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md). Ingen live Azure, creds/data/produktion/schedule/delete eller ny lagring.

## 2026-12-20 – Azure-kapabilitetsmappning: single-blob CAS, separat retained evidens och blockerande gap

[#1939](https://github.com/dahlinrobert-lgtm/Skog/pull/1939) mergad `1605cd4696c913ccab8458ec8302352bd0b33156`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50614160054) job 156177014867: 759/759 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50614160025) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50614160085) success. `python -m unittest tests.test_lantmateriet_azure_anchor_capability_fixture tests.test_lantmateriet_remote_anchor_integrated_witness tests.test_lantmateriet_remote_anchor_provider_witness -q`: 68/68 lokalt (24 nya + 44 tidigare, 10.969 s); compile/YAML-parse OK. Ny hosted CI återstår.

Ny separat, rent minnesbaserad `scripts/lantmateriet_azure_anchor_capability_fixture.py` modellerar ett mutable versionsobjekt, create-only intent per sekvens och separat retained outcome, max 16 events; föregångarens exakta tillstånd/revision och generationsövergång binds. Båda deterministiska ordningarna i CAS/rotation-konkurrens, stale ETag, gammal writer, witness-ahead gap, fördröjt commit efter timeout, förlorat svar, GET ej kausalt receipt, versionförlust, rollback och broker-bypass testas. `MATCHED_FIXTURE_ONLY` är inte readiness/authorization; `HOLD` vid inkonsistens. Modellen är inte SDK/emulator, signerare, autentiserad receipt, fysisk WORM eller riktig concurrency, och har ingen liveintegration. Samordnad rollback av alla stores är uttrycklig negativkontroll.

Nästa steg: offline SDK-wire för kontrollblob/evidens och avgränsad read-only inventeringsplan. Azure-kapabiliteter är dokumenterade, inte verifierade i vårt konto. Ingen Azure/credentials/nätverkskörning/produktion/data/schedule/delete eller ny lagring. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Integrerad generation/key CAS med dubbla retained vittnen och direktbarnsdeadline

[#1935](https://github.com/dahlinrobert-lgtm/Skog/pull/1935) mergad; [GeoPackage PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50613194934) job 156174000054: 741/741 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50613194938) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50613194937) success. Ny regression 456/456 lokalt (18 nya, 438 tidigare); Python compile och YAML-parse OK; ny hosted CI återstår.

Fyra separata lokala SQLite-fixturefiler: provider/eventvittne och supervisorjournal/vittne. Exakta historieprefix binds vid admission och outcome; återställning av providerparet med kvarvarande supervisorutfall nekas. Ej fysiskt oberoende eller skydd mot samordnad återställning av samtliga stores. Ingen förändring av Azure-lagring eller retention. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

Nästa steg efter grön CI: offline konkret mappning av CAS, append/retention, separat rollback-domän och rollseparation till faktiska Azure-kapabiliteter; registrera öppna garantier och blockerande skillnader innan avgränsad ägargodkänd molnpilot. Ingen Azure/credentials/nätverkskörning/fastighetsdata/produktion/schemaändring eller delete authority här; ingen automatisk frigivning eller retry.

## 2026-12-20 – Fastighetsrotation: separat retained provider high-water (syntetisk fixture)

Ny explicit lokal SQLite provider/witness-pair (max 256 signerade provider events/2048 B frame, exakt digestprefix i separat HeadAnchor), DELETE/FULL och witness-ahead commit. 438/438 lokalt (26 nya); inget permanent lagringsingrepp, Azure, credentials, data, schedule eller delete. Enskild restore/fork nekas; coordinated rollback båda lokala stores utanför modellen, test utan dispatch. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Fastighetsrotation: bevittnad generation/key direct-child deadline (syntetisk fixture)

Återanvänder separat lokal SQLite provider, supervisorjournal max två signerade records (8192 B) och separat retained HeadAnchor, bounded shared result/cleanup/observation max 2048 B vardera. 412/412 lokalt (17 nya). Ingen permanent lagring, Azure, data, credentials, schedule eller delete. Direktbarn bekräftat i lokala testfall, ej remote quiescence eller fysisk rollback-proof lagring. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Fastighetsrotation: bevittnad generation/key supervisor (syntetisk fixture)

Återanvänder separat lokal SQLite provider, supervisorjournal max två signerade records (8192 B) och separat retained HeadAnchor, signed diagnostic max 2048 B. 395/395 lokalt; ren observation byte-identical, inga verkliga resurser/nycklar/data/schedule/delete. Ingen fysisk oberoende rollback-domän; synkron dispatch, direktbarnsdeadline ännu inte integrerad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Fastighetsrotation: atomisk writer key retirement (syntetisk fixture)

Separat lokal explicit provisionerad SQLite-historik med signerad generation/head/key och retirement, max 256 events/2048 B per frame; ingen migration av äldre fixture eller permanent lagringsändring. 379/379 lokalt inklusive verkliga crash/race/restart. Hela provider-store rollback kan förlora retirement, därför fortsatt HOLD och ingen release/delete, live Azure, credentials eller scheman. Oberoende witness/providerdomän återstår. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Fastighetsrotationsfixture: atomisk tjänstesidig generation fencing

Ny separat teststyrd SQLite provider-fixture, max 256 signerade request/receipt events (2048 B per frame), samma transaction för generation/head/replay, DELETE/FULL. Actual multiprocess/crash/restart och rollback-negativkontroll utan dispatch. Ingen permanent lagring, Azure-resurs, credentials, retention eller delete; ingen fysisk oberoende rollback-domän.

## 2026-12-20 – Fastighetsrotationsfixture: separat retained supervisor high-water-vittne

Återanvänder `HeadAnchor` i separat SQLite-fil utanför teststyrd supervisor-root; max två exakta journalprefix, anchor commit före supervisor commit, restore av en sida ger HOLD. Testbackup av båda sidor visar gränsen vid coordinated rollback (ingen dispatch). Ingen permanent lagring, Azure-resurs, credentials, retention eller delete; ingen fysiskt oberoende rollback-domän.

## 2026-12-20 – Fastighetsrotationsfixture: beständig supervisor admission/outcome

Ny `supervisor.sqlite` i exklusivt ny teststyrd TemporaryDirectory, max två signerade 8192 B records, befintlig worker-subdirectory med tre SQLite stores. DELETE/FULL, lokala crash/restart-test; inga permanenta resurser, Azure, credentials, retention eller delete. Ingen fysiskt oberoende rollback-domän.

## 2026-12-19 – Fastighetsrotationsfixture: direktprocessdeadline och diagnostisk cleanup

Ny exklusiv teststyrd TemporaryDirectory med tre befintliga SQLite-fixture stores; MAX_FRAME shared buffer och signerad cleanup-evidens endast i minne. Actual processblock/reap, ingen ny permanent lagring, Azure-resurs, credentials, retention eller delete. Ingen persistent supervisor-journal ännu.

## 2026-12-19 – Fastighetsrotationsfixture: separat signerad assessment ledger

GitHub Skog: `scripts/lantmateriet_remote_anchor_reconciliation.py`, `tests/test_lantmateriet_remote_anchor_reconciliation.py`. Ny teststyrd TemporaryDirectory `assessment.sqlite`, append-only bounded signed intent/original+fresh diagnostic, nonce/request replay guard; redan befintliga client/service/anchor fixture DBs öppnas read-only under avstämning. Faktiska processdödstester, inga mutationer av de tre befintliga stores och ingen release/deletion. Ingen ny permanent lagring, Azure-resurs, credentials, retention eller delete. Ingen fysiskt oberoende rollback-domän.

## 2026-12-19 – Fastighetsrotationsfixture: read-only signerad UNKNOWN-observation

GitHub Skog: `scripts/lantmateriet_remote_anchor_observation.py`, `tests/test_lantmateriet_remote_anchor_observation.py`. Befintliga teststyrda TemporaryDirectory `client.sqlite`, `service.sqlite`, `anchor.sqlite` öppnas rb och SQLite ro/query_only med exklusiva cooperating flock, sidecars nekas; signed observation bytes endast i processminne. Ingen ny permanent lagring, Azure-resurs, credentials, retention eller delete. Inga journalmutationer/automatiska release.

## 2026-12-19 – Fastighetsrotationsfixture: beständig remote-anchor request/outcome-journal

GitHub Skog: `scripts/lantmateriet_durable_remote_anchor.py`, `tests/test_lantmateriet_durable_remote_anchor.py`. Separata `client.sqlite`/`service.sqlite` i teststyrd TemporaryDirectory med bounded signed REQUEST/RECEIPT, pending HOLD, role/scope/key identity, DELETE/FULL. Befintlig local HeadAnchor `anchor.sqlite` kvar. Testkopior används endast för backup/restore och rensas. Ingen ny permanent lagring, Azure-resurs, credentials, retention eller delete. Ingen distribuerad rollback-domän eller produktion.

## 2026-12-19 – Fastighetsrotationsfixture: autentiserat syntetiskt remote-anchor CAS

GitHub Skog: `scripts/lantmateriet_remote_head_anchor.py`, `tests/test_lantmateriet_remote_head_anchor.py`. Teststyrd TemporaryDirectory med befintliga HeadAnchor SQLite fixture-roller och separat witness-prefix test. Replay-cache, klient-HOLD och clock watermark enbart processminne; ingen ny permanent lagring, socket, logg, Azure-resurs, credentials, retention eller delete. Durable service/klient nonce och UNKNOWN ledger återstår.

## 2026-12-19 – Fastighetsrotationsfixture: separat high-water anchor

GitHub Skog: `scripts/lantmateriet_reader_head_anchor.py`, `tests/test_lantmateriet_reader_head_anchor.py`. Separat lokal `anchor.sqlite` i teststyrd TemporaryDirectory med append-only bounded high-water digest-logg över witness PREPARE/CONFIRM/RECOVER, testkopior för actual backup/restore. Reader/head/activation kvar i separata lokala fixture-filer. Ingen ny permanent lagring, Azure-resurs, credentials, retention eller delete. Den tredje filen simulerar en oberoende rollback-domän, är inte fysisk eller distribuerad separation.

## 2026-12-19 – Fastighetsrotationsfixture: signerad pending-head recovery

GitHub Skog: `scripts/lantmateriet_head_recovery_intent.py`, `scripts/lantmateriet_reader_head_recovery.py`, `tests/test_lantmateriet_reader_head_recovery.py`. Opt-in separat nyckel i fixture identity samt recovery-tabell i separat lokal `head.sqlite` (canonical signerad RECOVER record i samma transaktion som checkpoint); reader/activation SQLite kvar i teststyrd TemporaryDirectory. Ingen ny permanent lagring, Azure, credentials eller deletion. Ingen garanti mot koordinerad rollback av båda domäner.

## 2026-12-19 – Fastighetsrotationsfixture: separat lokal head-witness

GitHub Skog: `scripts/lantmateriet_reader_head_witness.py`, `tests/test_lantmateriet_reader_head_witness.py`, explicit opt-in reader-journal high-water. Lokal teststyrd TemporaryDirectory: separat `head.sqlite` (DELETE rollback-journal vid transaktion) med canonical registry identity och PREPARE/CONFIRM head SHA/revision; `reader.sqlite` och `activation.sqlite` oförändrade separata fixture-roller. Testkopior används endast för backup/restore-negativtest och rensas av TemporaryDirectory. Ingen ny permanent lagring, credentials eller Azure-lifecycle; inte en produktionsmässigt oberoende rollback-proof storage domain.

## 2026-12-19 – Fastighetsrotationsfixture: signerad orphan-disposition

GitHub Skog: `scripts/lantmateriet_reader_orphan_resolution.py`, `tests/test_lantmateriet_reader_orphan_resolution.py`, opt-in utökning av befintlig temporär reader-journal. ORPHAN_ACK sparar endast syntetiska canonical intent/signatur/observationstid och exact reader-pins i samma temporära SQLite-testkatalog som #1889; ingen ny permanent lagringsplats, ny credential eller Azure-lifecycle. Fixture child-marker är 32 bytes temporärt delat processminne; ingen faktisk paketbyte-IPC eller fysisk gallring.

## 2026-12-19 – Fastighetsrotationsfixture: lokal reader-journal

| Plats | Innehåll | Status |
|---|---|---|
| GitHub Skog, `scripts/lantmateriet_durable_reader_fence.py`, `tests/test_lantmateriet_durable_reader_fence.py` | Explicit opt-in Linux synthetic reader reservation journal och processkraschtest | Ny PR; inga verkliga fastighetsuppgifter eller produktionscredentials |
| Lokal temporär testkatalog (teststyrd, ej permanent driftplats) | `readers.sqlite`, SQLite DELETE rollback-journal vid transaktion, separat befintlig `activation.sqlite`; exact syntetiska pins och append-only events | Testfixture, bortstädas av testets TemporaryDirectory; ingen kopia i Azure/OneDrive, ingen faktisk gallring eller ny produktionslagring |

Ingen faktisk Azure-container, lifecycle eller permanent läsarjournal provisionerad.

## 2026-12-13 – Sentinel V2 storage security inventory

PR #1360 merged at `3f8e60bdec8a20d9ec43d41adb72fc159804ce99`; CI [49039232381](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49039232381) log confirms 38 tests OK. User-supplied read-only Azure CLI output confirms existing `stskogkolldata` in Sweden Central, anonymous blob access disabled, nine private containers, Shared Key enabled, HTTPS only, TLS 1.2, public network enabled/default Allow, AzureServices bypass, no IP/VNet rules, versioning enabled and blob/container soft delete 14 days. Account-scope unconditional Storage Blob Data Contributor belongs to active `skogskoll-github-actions`; subscription Owner also observed. A new container in this account would inherit the broad service principal access. This is a bounded inventory, not a complete effective-access audit. No Azure changes made.

Recommend a separate Sentinel storage account (proposal only), with Shared Key disabled, dedicated narrowly scoped reader/writer, private container, create-only and independent readback. Review cost, inherited access, retention, network and infrastructure-control approval gates before provisioning; do not bypass disabled provisioning or reuse broad identity. Existing account unchanged. V1 unresolved; live STAC capture remains blocked pending storage and independent provenance. Next: review separate-account design and cost against control-plane gates.

## 2026-12-12 – Azure-reader readback och nationell geometricensus #2

[Verifierad read-only-körning #49031900794](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49031900794) använde existerande OIDC-reader på privat Azure-container `stskogkolldata/skogsstyrelsen-national-harvest`, prefix `analysis-exports/20261202T180727Z/`. Snapshot 133 809 objekt, JSON 319 998 857 byte, SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2` och canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325` verifierade. Inga skrivningar. Geometricensus färdig (8 invaliditeter), serving-benchmark blockerad; koordinat-CRS och avståndsenheter måste granskas före indexbenchmark. Artefakt #16640289553 (ett dygns retention). Utförda avverkningar har verifierad OneDrive-reserv men ännu ingen dokumenterat verifierad Azure-kopia. Se [protokoll](NATIONAL_HARVEST_AZURE_READER_BENCHMARK_20261212.md).

## 2026-12-12 – Första OneDrive-reserven av Skogsstyrelsens ZIP-leveranser verifierad

Lokal create-only-hämtning 2026-12-12T16:16:45.583958Z, katalog `Skogskoll/Skogsstyrelsen/harvest-backups/skogsstyrelsen-harvest-backup-20261212T161645Z/`. Båda officiella direkt-URL:erna under `https://geodpags.skogsstyrelsen.se/geodataport/data/` gav HTTP 200. Manifest `status=complete`, original ZIP bevarade, inga Azure-/databasskrivningar eller kundpublicering.

| ZIP | Byte | SHA-256 | Lager | Objekt |
|---|---:|---|---|---:|
| `sksAvverkAnm_gpkg.zip` | 72534184 | `584d4ea5d109fcd84d72032e19202c1e227b16c4f121c2543addcd072e5c5d22` | AvverkningsAnmalanYta | 134807 |
| `sksUtfordAvverk_gpkg.zip` | 2690834814 | `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5` | UtfordAvverkningYta | 1385498 |

Båda ZIP CRC och SQLite-integritetskontroller passerade; polygonlager EPSG:3006. OneDrive-listning visade rätt storlekar och manifest (5507 byte). Användaren laddade ned båda ZIP separat från OneDrive-webben och rapporterade PowerShell SizeMatch=True, HashMatch=True, Verified=True för båda; nedladdat manifest kontrollerat innehållsmässigt. Manifestets egen bytehash har inte jämförts. Connectorns råfilshämtning gav 403; verifieringen av ZIP bygger därför på användarens oberoende readback. Geografisk fullständighet och REST-paritet är inte bevisade. ZIP-reserven ersätter inte befintlig REST-historik. Detta avsnitt ersätter äldre statusuppgifter om ej hämtad backup.

**Nästa steg:** kontrollera aktuell OneDrive-kvot (tidigare 35/100 GB, ej aktuell mätning), planera manuell hämtning var 14:e dag med nästa observation 2026-12-26. Ingen schedule aktiverad. Bevara första originalbaslinjen. Utvärdera separat feature-delta/checkpoints med återanvändning av befintlig nationell full-/delta-arkitektur, stabila nycklar per lager, schema/CRS-kontroll, canonical hash och exakt återspelning. Frånvaro är observation, inte avverkning eller radering; partiella leveranser får aldrig ge borttagningar och första baslinjen får inte larma. Feature-delta återställer inte nödvändigtvis original-ZIP byte för byte; utvärdera separat förlustfri binär delta/deduplicering innan original kan ersättas. Mät faktisk deltastorlek på minst två daterade leveranser; inga original raderas. Separat read-only ZIP/REST-jämförelse ska beakta datum, scope, nycklar, CRS och fält; inga produktionsändringar eller Azure-skrivningar. Regional monitor förblir spärrad.

## 2026-12-12 – Status för planerad OneDrive-reserv av harvest-ZIP

OneDrive-destinationen `Skogskoll/Skogsstyrelsen/harvest-backups/<UTC-timestamp>/` är avsedd för original-ZIP:arna och manifest. Planerad ZIP har endast en lokal HTTP Range-verifiering (1 byte; Content-Range total 72 534 184 byte). Utförd ZIP är identifierad via officiell feed men inte hämtad. Ingen full ZIP eller OneDrive-backup finns ännu. Create-only-verktyget och runbook finns i PR #1301; efter merge krävs lokal Windows-körning och separat OneDrive-readback innan status kan sättas till verifierad.

## 2026-12-12 – Lokal create-only hämtare för Skogsstyrelsens ZIP-reserv tillagd

En lokal hämtare har skapats på branch `feat/local-harvest-zip-backup-20261212`. Avsedd destination är OneDrive `Skogskoll/Skogsstyrelsen/harvest-backups/<UTC-timestamp>/`. Verktyget behåller båda ursprungliga ZIP-filerna oförändrade och skriver manifest med HTTP-/filmetadata, byteantal, SHA-256 och GeoPackage-kontroller. Det skriver inte till Azure och skapar ingen schedule.

**Status:** kod och offline-tester finns på öppen PR; PR-CI ej verifierad, ingen fil hämtad och ingen OneDrive-backup skapad. Efter merge ska verktyget köras från lokal Windows och OneDrive-readback verifieras innan backupen registreras som komplett. Partiell katalog får inte betraktas som backup.

## 2026-12-12 – Korrigering: nationell Azure-analysexport verifierad

Den privata containern `stskogkolldata/skogsstyrelsen-national-harvest` finns i Sweden Central. Den daterade analyskopian under `analysis-exports/20261202T180727Z/` är verifierad: 133 809 features, JSON 319 998 857 byte, SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2` och canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. Separat GitHub OIDC-reader verifierade byte-for-byte-readback av JSON, manifest och restore-rapport. Workflow [#5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48963632766) rapporterade `status=verified` och `azure_writes=0`, eftersom exakt förväntat blob-set redan fanns.

Detta korrigerar äldre statusrader längre ned i inventeringen: container och dedikerade GitHub OIDC reader/writer-identiteter är etablerade och syntetiskt verifierade; den verkliga daterade analyskopian är nu också verifierad i Azure. Det är inte en livefeed eller en driftsatt produktionsläsare. Framtida tjänsteläsare ska få separat runtime-identitet och separat behörighetsgranskning. Se [NATIONAL_HARVEST_SERVICE_READER_SECURITY_REVIEW.md](NATIONAL_HARVEST_SERVICE_READER_SECURITY_REVIEW.md).

---

## 2026-12-12 – AZ-06 kompletterad: nationell avverkningsanalys verifierad i Azure

Manuell körning [Copy national harvest analysis export to Azure #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48963632766), `completed/success`, main commit `78a9d6831a40c8caa288261373387741ed05531d`.

| Fält | Verifierat värde |
|---|---|
| Konto / region | `stskogkolldata` / `swedencentral` |
| Container | `skogsstyrelsen-national-harvest` (private, public access None) |
| Prefix | `analysis-exports/20261202T180727Z/` |
| JSON-blob | `national-harvest.json` |
| JSON-storlek | 319 998 857 byte |
| JSON SHA-256 | `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2` |
| Post-/featureantal | 133 809 |
| Canonical SHA-256 | `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325` |
| Källsnapshot | `20261202T180727Z` (2026-12-02T18:07:27.261546Z) |
| Övriga blobbar | `export-manifest.json`, `restore-report.json` |
| Azure-readback | Separat OIDC-reader; byte-for-byte `cmp` passerade för alla tre blobbar |
| Upload | Hoppades över eftersom exakt förväntat blob-set redan fanns; `azure_writes=0` |
| Workflow output | `status=verified`, `reader_identity_used=true`, `byte_for_byte_readback=true` |
| Run | [#5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48963632766) |

Kopian är en privat, daterad analyskopia – inte ett nytt liveuttag, auktoritativt original, automatiserad tjänsteläsning eller kundpublicering. GitHub `data/national/` är fortsatt auktoritativt och OneDrive ZIP-reserven är separat och oförändrad. Ingen cleanup eller overwrite utfördes.

## 2026-12-12 – Skogsstyrelsens avverkningsanmälningar: CC0-granskning och Azure-grind

Den officiella geodatavillkorssidan anger CC0 1.0 som standard för Skogsstyrelsens producerade geodata om inget annat anges (sidan senast uppdaterad 2026-12-10). Den specifika produktbeskrivningen för **Yttre gränser för avverkningsanmälda områden** (2025-03-26) och aktuell ArcGIS MapServer-metadata visar ingen produktspecifik licensavvikelse. Licensgrinden för privat Azure-kopiering, historiskt bevarande och kommersiell återanvändning bedöms därför som godkänd enligt CC0.

Produktens publicerade fältlista innehåller inga namn eller personnummer, men geometri och ärendebeteckning kan vara indirekt identifierande. Dataskydd/indirekt identifiering och kundvisning hålls därför separata. Produktens aktiva vy är begränsad till anmälningar yngre än fem år och inte avverkade; Skogskolls snapshots är egna daterade observationer, inte ett officiellt historiskt register.

Detaljer, källor och avgränsningar finns i [rights-and-restrictions-matrix.md](rights-and-restrictions-matrix.md). En privat Azure-kopia har ännu inte laddats upp. Nästa steg är ett manuellt, create-only exportflöde till den befintliga privata containern med oberoende reader-readback, SHA-256, postantal och restore-kontroll. Ingen Git-historik eller originalfil tas bort.

---

# Komplettering 2026-12-12 – nationell analyskopia i OneDrive

En engångskopia av den fullständigt återställda nationella avverkningsdatan har lagts i OneDrive som manuell analys-/överföringskopia. Den är inte en automatiserad synkronisering, produktionskälla eller ersättning för GitHub-arkivet.

| Fält | Verifierat värde |
|---|---|
| OneDrive-sökväg | `Skogskoll/national-harvest-analysis/exports/national-harvest-analysis-20261202-github-artifact.zip` |
| OneDrive item ID | `FDA5CD345A37C354!s4b7c41ab07e64b5db675e7ab4b64fe39` |
| Paketstorlek | 103 771 805 byte |
| Paketets SHA-256 | `c6d40a95259fd342d91a3777070393a029f8d8d4995666b3df00d0a1879f76d3` |
| Innehåll | `national-harvest.json`, `export-manifest.json`, `restore-report.json` |
| JSON-storlek | 319 998 857 byte |
| JSON SHA-256 | `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2` |
| Poster | 133 809 |
| Canonical SHA-256 | `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325` |
| Källsnapshot | `20261202T180727Z` (`2026-12-02T18:07:27.261546Z`) |
| GitHub Actions-körning | [#48894190150](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48894190150) |
| GitHub artifact | [16579143541](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48894190150/artifacts/16579143541), 103 771 805 byte |
| Readback | OneDrive-filen hämtades tillbaka; storlek och SHA-256 matchade GitHub-artifacten; ZIP-test utan fel |

Kvotbild 2026-12-11 visade 35,0 GB av 100 GB använt (cirka 65 GB ledigt). Kvoten är endast avläst vid detta tillfälle.

**Lagringsroll:** OneDrive är avsett för manuella engångs-/lågfrekventa nedladdningar och tillfälliga analyskopior. Azure Blob Storage bör användas för framtida automatiserade läsflöden, åtkomst från tjänster och långlivade maskinhanterade dataarkiv. Nationell Azure-container och dedikerade GitHub OIDC-identiteter är etablerade och verifierade; den verkliga daterade analyskopian är verifierad enligt statusavsnittet 2026-12-12. Ett framtida upplägg ska använda containeravgränsad least-privilege RBAC med separata läs- och skrividentiteter; bred gemensam identitet ska inte återanvändas utan analys.

**Öppen åtkomst:** repot är publikt. Den tillfälliga Actions-artifacten kan laddas ned av personer med läsåtkomst till repot och är därför inte en privat transportkanal. Retention är en dag. Workflowet ska endast användas för material vars placering i ett publikt repo/artifact är godtagbar. Se GitHub Docs om artifactåtkomst och REST: https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts och https://docs.github.com/en/rest/actions/artifacts.

Originalarkivet i `data/national/` är fortsatt auktoritativt och har inte ändrats. OneDrive-kopian är ett separat derivat. Ingen Azure-skrivning, automatisk synkronisering, kundpublicering eller rättighetsändring har genomförts.

---


| 2026-12-02 | Schemalagd national-monitor run #23: test och nationell insamling passerade, men PR-publicering avvisades av GitHub eftersom `data/national/latest.json.gz` var 100.02 MB (>100.00 MB). Ingen ny data-PR publicerades; main-manifestet är fortsatt 2026-11-29. Azure national-container/identiteter och verklig payloadmigrering är fortfarande ej verifierade enligt designunderlaget. Nästa steg: rättighetsgrind och separat restore-verifierad payloadlagring innan workflow/publicering ändras. | [Actions #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46778745369); `docs/NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md`; `docs/NATIONAL_HARVEST_AZURE_IDENTITY_DESIGN.md` |

# Lagringsregister – vad finns var?

**Senast inventerat:** 2026-11-30  
**Status:** Första samlade inventering med kompletterande lokal miljö- och schemaläggningskontroll 2026-11-24. Inventeringen är fortfarande avgränsad; ej kontrollerade lagringsplatser är fortsatt markerade som ej inventerade. Poster märkta *bekräftad* bygger på känd sökväg eller verifierad projekt-/molnkonfiguration. *Delvis känd* betyder att projektet eller lagringen är känd men exakt sökväg/container ännu inte är dokumenterad. *Ej inventerad* betyder att platsen måste kontrolleras.

> **Syfte:** Detta är huvudregistret för var projekt, originaldata, historik, säkerhetskopior och arbetskopior lagras. Det ersätter inte källregistret i `data-platform/config/sources.yml` eller datakälledokumentationen i `docs/SKOGSKOLL_DATA_OVERVIEW.md`.

## 1. Lagringsprincip – önskat normalläge

| Plattform | Ska användas till | Ska normalt inte användas till |
|---|---|---|
| **GitHub** | Källkod, skript, tester, dokumentation, konfiguration, små manifest och scheman | Stora rådatafiler, rasterarkiv och frekventa stora snapshots |
| **Azure Blob Storage** | Automatiserade historiska arkiv, stora snapshots, rådata och långtidslagring för produktionsflöden | Aktiv kodutveckling |
| **OneDrive** | Originalfiler, manuella datauttag, större arbetsmaterial och överföring mellan dator och moln | Enda kopian av kritisk historik när Azure-arkivering är etablerad |
| **Datorns disk** | Klonade Git-repon, tillfällig bearbetning, cache och lokala arbetskopior | Enda kopian av data som ska bevaras |
| **USB-minne** | Frånkopplad backup/återställningskopia | Primär arbetsplats eller enda arkiv |

**Prioritering:** Molnet ska vara primär lagringsmiljö. GitHub ska bära kod och dokumentation; Azure ska bära automatiserade stora/historiska dataarkiv; OneDrive ska bära original och manuella arbetsfiler. Lokala kopior ska kunna återskapas från molnet så långt det är praktiskt möjligt.

## 2. Översikt – kända lagringsplatser

| ID | Projekt/innehåll | Plattform | Plats | Status | Kommentar |
|---|---|---|---|---|---|
| GH-01 | Skog / Skogskoll | GitHub | [dahlinrobert-lgtm/Skog](https://github.com/dahlinrobert-lgtm/Skog) | Bekräftad | Kod, workflows, dokumentation, källregister, vissa snapshots och analysresultat. Undvik att lägga till stora rådatafiler. |
| GH-02 | Mark – land market intelligence | GitHub | [dahlinrobert-lgtm/mark](https://github.com/dahlinrobert-lgtm/mark) | Bekräftad | Privat repo. Storleken i GitHub-metadata var cirka 404 MB den 2026-11-15; bör granskas för stora filer/historik. |
| GH-03 | Gräsmyr markpilot | GitHub | [dahlinrobert-lgtm/mark_gr-smyr](https://github.com/dahlinrobert-lgtm/mark_gr-smyr) | Bekräftad | Privat repo. |
| GH-04 | Älgdata Gräsmyr | GitHub | [dahlinrobert-lgtm/alg-grasmyr](https://github.com/dahlinrobert-lgtm/alg-grasmyr) | Bekräftad | Publikt repo med insamlingsflöden och dokumentation för älgdata. |
| GH-05 | NVR / viltolyckor | GitHub | [dahlinrobert-lgtm/bear-data](https://github.com/dahlinrobert-lgtm/bear-data) | Bekräftad | Privat repo. Kod, validering, tester och dokumentation för NVR. Stora original-CSV ska inte läggas i Git. |
| GH-06 | RTS-spel | GitHub | [dahlinrobert-lgtm/rts](https://github.com/dahlinrobert-lgtm/rts) | Bekräftad | Privat repo. |
| GH-07 | Luleå-data | GitHub | [dahlinrobert-lgtm/Lulea-data](https://github.com/dahlinrobert-lgtm/Lulea-data) | Bekräftad | Repo finns; innehåll och aktiv status behöver inventeras. |
| GH-08 | Luleå-data 2 | GitHub | [dahlinrobert-lgtm/Lulea-data2](https://github.com/dahlinrobert-lgtm/Lulea-data2) | Bekräftad | Repo finns; innehåll och aktiv status behöver inventeras. |
| GH-09 | Befolkningsanalys | GitHub | [dahlinrobert-lgtm/analys-befolkning](https://github.com/dahlinrobert-lgtm/analys-befolkning) | Bekräftad | Repo finns; innehåll och aktiv status behöver inventeras. |
| GH-10 | Ny befolkningsanalys | GitHub | [dahlinrobert-lgtm/ny-analys-av-befolkning](https://github.com/dahlinrobert-lgtm/ny-analys-av-befolkning) | Bekräftad | Repo finns; innehåll och aktiv status behöver inventeras. Repo-storlek cirka 9 MB enligt GitHub-metadata. |
| GH-11 | Länsstyrelsernas diarier – månadsvisa observationer | GitHub | `dahlinrobert-lgtm/Skog/data/lansstyrelsen-diary/` | Bekräftad | Två avgränsade Norrbottenpiloter publicerade 2026-11-16: oktober och september 2026, kategori B, totalt tolv immutabla snapshots och tolv manifestposter. Nollresultatsnapshots är 0-byte-filer med separata manifestposter. En separat nationell discovery-workflow finns i `main` efter merge av PR #406; den sparar endast diagnostikartefakter i 30 dagar och skriver inte till snapshotarkivet. Workflowen är ännu inte live-testad. Se `docs/lansstyrelsen-monthly-snapshot-architecture.md`. Fortfarande inte nationell täckning eller godkännande för kundvisning. |
| GH-12 | Viltdata – nationell avskjutningsstatistik snapshots | GitHub Actions artifacts | Workflow `.github/workflows/viltdata-kill-statistics-manual.yml`; runs [44394070179](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44394070179) och [44408345762](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44408345762); artifacts `14470426808` och `14475804318` | Två kompletta körningar live-verifierade 2026-11-18 | Snapshots `20261118T204420Z` och `20261118T220720Z`; båda omfattar 49 arter, 21 län, 550/550 statistikförfrågningar och 552 SHA-256-verifierade filer. Senaste artifact 423 705 byte, ZIP SHA-256 `31ef0b6ac7c16fa524adaa9f1e5ed9037f19bd3a9cb714bdea16e6ad8264e0b2`, retention till 2026-12-18 22:24:19 UTC. Tillfälliga granskningsunderlag, inte permanent historik/backup; Azure-skrivning och återläsning återstår. |

| GH-14 | Skog/Skogskoll – AI-projektledarens styrdokument | GitHub | `dahlinrobert-lgtm/Skog/docs/PROJECT_*.md` | Bekräftad i main 2026-11-18 (PR #431) | Sex dokument för regler/mandat, status, backlogg, roadmap, beslut och beroenden. Agenten är separat och ännu under implementation. |
| GH-15 | Skog/Skogskoll – AI-projektledaragent v1 | GitHub | `scripts/project_manager_agent.py`, `tests/test_project_manager_agent.py`, `.github/workflows/project-manager.yml`, `docs/PROJECT_MANAGER_AGENT.md` | Mergad i main 2026-11-18 (PR #432); manuell körning #5 verifierad | Read-only GitHub-inventering. Actions #44413951767: test- och inventory-jobb success; artifact #14479221503. Högst 3 sidor issues/PR och 50 workflowkörningar. Ingen schedule, LLM/API eller skrivbehörighet. |
| GH-13 | Viltdata – Azure-arkivverktyg | GitHub + Azure Blob | `scripts/viltdata_azure_archive.py`, `tests/test_viltdata_azure_archive.py`, `.github/workflows/viltdata-azure-archive.yml`; container `viltdata-kill-statistics` i `stskogkolldata` | Mergad i main 2026-11-18 (PR #427) | Manuell upload/audit/restore finns i main. PR-CI #476 och main-CI #483 passerade 322 tester vardera (8 arkivtester). Ingen riktig Viltdata-originaldata uppladdad. Upload kräver `rights_approved=true` (default false). Ingen schemaläggning. Azure live upload/audit/restore ej verifierade. Storage Account-region verifierad i Portal: `swedencentral` (Sweden Central). OIDC-tjänstehuvudnamnet `skogskoll-github-actions` har `Storage Blob Data Contributor` på Storage Account-scope (`This resource`), vilket är bredare än Viltdata-containern; samma identitet används av andra Skog-workflows. Rättighetsbedömning krävs före arkivering. |

### GitHub – lokal arbetskopia

| Projekt | Lokal sökväg | Status |
|---|---|---|
| Skog | `C:\Users\dahli\GitHub\Skog` | Bekräftad 2026-11-14 |
| Övriga repo-kloner | `C:\Users\dahli\GitHub\...` | Delvis känd – exakta kloner/sökvägar ska inventeras på datorn |

GitHub-repots storlek i API-metadata är en grov repoindikator, inte en fullständig inventering av enskilda filer, LFS-objekt eller externa artefakter.

## 3. OneDrive

| ID | Projekt/innehåll | Sökväg | Status | Kommentar |
|---|---|---|---|---|
| OD-01 | NVR viltolyckor – original och arbetsmaterial | `OneDrive\Skogskoll\viltolycka_NVR` | Bekräftad | OneDrive rapporterade cirka 4,16 GB för mappen vid inventeringen 2026-11-15; innehåller originalexport, arbetsfiler, historik, testarkiv och diagnostik. |
| OD-02 | NVR årsuppdelade arbetsfiler | `OneDrive\Skogskoll\viltolycka_NVR\working\split-2015-2026` | Bekräftad | Cirka 107,2 MB; 14 objekt enligt OneDrive-metadata. |
| OD-03 | NVR historiska legacy-snapshots | `OneDrive\Skogskoll\viltolycka_NVR\history\legacy-event-snapshots` | Bekräftad | Cirka 18,7 MB; 2 objekt vid inventeringen. 2019-staging hade tidigare ett Windows-behörighetsfel; kontrollera aktuell status innan flytt/radering. |
| OD-04 | Skogsstyrelsens skogliga grunddata/volymraster | `OneDrive\Skogskoll\Skogliga grunddata - Volym (omdrev 1, 2008-2016)` | Bekräftad | Cirka 2,77 GB; 20 objekt enligt OneDrive-metadata. |
| OD-05 | Skogsstyrelsens skogliga grunddata/volymraster | `OneDrive\Skogskoll\Skogliga grunddata - Volym (omdrev 2, 2018-2025)` | Bekräftad | Cirka 4,66 GB; 21 objekt enligt OneDrive-metadata. |
| OD-06 | Skogsstyrelsens skogliga grunddata/volymraster | `OneDrive\Skogskoll\Skogliga grunddata - Volym (omdrev 3, 2025-)` | Bekräftad | Cirka 503 MB; 9 objekt enligt OneDrive-metadata. |
| OD-07 | NVDB/Lastkajen – nationella vägnät | `OneDrive\Skogskoll\Lastkajen` | Bekräftad | 21 länsvisa GeoPackage-ZIP i `Länsfiler NVDB data`, totalt 10 677 114 317 byte. Read-only metadata-/schemakontroll av `NVDB_DK_O_111_Vagnummer`: 21/21 compatible, 456 444 features totalt, obligatoriska fält finns. Distribuerat geometristickprov 2026-11-16/17: 500 per län (10 500 totalt), EPSG:3006, LineString, samtliga giltiga; 0 null/tomma/ogiltiga/fel. Inspektionsskript `inspect_nvdb_geometry_national.py` och JSON-rapport `nvdb-geometry-national-sample-20261116.json` finns i samma OneDrive-mapp. Stickprovet verifierar inte samtliga features eller fullständig nätverkstäckning. Separat `uploaded gpkg file\Norrbottens_län.gpkg` (1 203 462 144 byte) finns; relationen till ZIP-originalet är inte verifierad. |
| OD-08 | OpenStreetMap Sverige – original och derivat | `OneDrive\Skogskoll\openstreetmap` | Bekräftad | Cirka 1,11 GB; innehåller Sverige-PBF cirka 955 MB samt filtrerade PBF-filer, fältinventeringar och manifest. |
| OD-09 | Lantmäteriet – adresser och ortnamn | `OneDrive\Skogskoll\lantmateriet` | Bekräftad | Cirka 228 MB; underkatalogerna `belagenhetsadresser` och `ortnamn`. Ortnamn-originalets ZIP `source-2026-11-13/ortnamn_se.zip` är 58 553 634 byte (SHA-256 `dced7cba816d84596dddb1c5721acfa1757967ff6dfab433fb1cfa2efc29718c`); extraherad `ortnamn_se.gpkg` är 156 000 256 byte (SHA-256 `3a3d26bc3ec95142f47208cc6afaff45a70e5ee04417f770d058777a5465a92d`). Read-only-kontroll 2026-11-30: 990 073 punkter, EPSG:3006, 290 kommunkoder, 13 detaljtyper, 0 ogiltiga/tomma geometrier. |
| OD-10 | Löpande lokala inventeringsrapporter | `OneDrive\Skogskoll\_inventory` | Bekräftad | Ny molnmapp skapad 2026-11-15 för JSON- och Markdownrapporter från PowerShell-skriptet. |
| OD-11 | Rovbase – originaluttag, kvalitetskontroll och valideringsskript | `OneDrive\Skogskoll\Rovbase` | Bekräftad 2026-11-18 | Originaluttaget `raw/rovbase_originaluttag_2026-11-18.zip` (65 735 567 byte; SHA-256 i kvalitetsrapporten) bevaras oförändrat. `quality/` innehåller Markdown-/JSON-rapport, ursprunglig och detaljerad årsvis fullständighets-CSV (162 art-årsrader), RT90-gransknings-CSV för 35 poster samt `validate_rovbase_geography.py`. `processed/` skapad men ännu tom i väntan på polygonvalidering. Totalt 15 561 poster i fyra artfiler. |

**NVR-regel:** Originalexporten ska bevaras oförändrad. GitHub innehåller kod, tester, dokumentation och manifest – inte den stora råexporten. SHA-256 och uttagsmetadata ska följa original och arkivkopior.

### OneDrive – verifierade detaljer i NVR-arbetsytan (2026-11-15)

Under `OneDrive\Skogskoll\viltolycka_NVR\working` finns bland annat `lulea-police-nvr` (cirka 47 MB), `nvdb-vagnummer` (cirka 185 MB), `ortnamn-deso-2025` (cirka 12 MB), `ortnamn-source` (cirka 156 MB), `split-2015-2026` (cirka 107 MB), samt separata restore-testmappar. Dessa är arbets-/testytor och ska inte automatiskt betraktas som auktoritativa arkiv.

I `history` finns `legacy-events-2015-2021`, `legacy-event-snapshots`, `runs` och `state`. Test- och restore-kopior ska hållas isär från produktionshistoriken.

**Storleksnotering:** OneDrive rapporterar mappstorlekar inklusive innehåll. Mappstorlekar ska inte summeras med alla underliggande filer en gång till. Storlekarna är ögonblicksbilder från inventeringsdatum och kan ändras.


## 4. Azure Blob Storage

| ID | Projekt/innehåll | Konto/region | Container | Status | Kommentar |
|---|---|---|---|---|---|
| AZ-01 | Kungjort – råarkiv | `stskogkolldata` / Sweden Central | `kungjort-raw` | Bekräftad | Privat container. JSONL.GZ-arkiv har migrerats med SHA-256-verifiering och återstartssäker överföring. |
| AZ-02 | Kungjort – ändringar | `stskogkolldata` / Sweden Central | `kungjort-changes` | Bekräftad | Privat container för förändrings-/deltaarkiv. |
| AZ-03 | Kungjort – metadata och tillstånd | `stskogkolldata` / Sweden Central | `metadata` | Bekräftad | Privat container; bland annat kontroll-/state-metadata. |
| AZ-04 | Viltdata – avskjutningsstatistik | `stskogkolldata` / `swedencentral` (Sweden Central, verifierad i Azure Portal) | `viltdata-kill-statistics` | Container skapad; syntetisk write/readback verifierad | GitHub Actions #44401688469 skapade containern och skrev/läste syntetisk payload + manifest. 235 bytes, SHA-256 `3e5aaf7b3ce1607252a07b3bf1b7959d0c556f805aff3847666aa29a4a325063`. OIDC-identiteten kunde skapa container och skriva/läsa blobbar. RBAC verifierad i Azure Portal: `skogskoll-github-actions` har `Storage Blob Data Contributor` på Storage Account-scope (`This resource`), inte endast container-scope. Identiteten delas med andra Skog-workflows. Upload/audit/restore är ännu inte live-verifierade; inga Viltdata-original har laddats upp. Senaste kompletta snapshot är `20261118T220720Z`, temporärt GitHub Actions-artifact `14475804318`. Rättighetsbedömning krävs före historisk arkivering. Se `docs/viltdata-azure-storage.md`. |
| AZ-05 | Gemensam konto-/kostnadskonfiguration | `stskogkolldata` / `swedencentral` | Hela Storage Account | Verifierad i Azure Portal 2026-11-23 | Pay-As-You-Go-prenumeration aktiv; månadsbudget 200 SEK med aviseringar 50/75/90 %. Blobversionering behåller alla versioner; soft delete 14 dagar för blobbar/behållare; permanent borttagning avstängd. Azure Backup, point-in-time restore, Change Feed och immutability avstängda. LRS, TLS 1.2. Se `docs/azure-storage-operations.md`. |

**Övriga Azure-flöden:** Se respektive käll-/flödesdokumentation för polis-/viltolyckedata, backfill, audit och restore. Denna inventering av containrar och prefix är inte en fullständig inventering av varje blob. Lägg inte in hemligheter, SAS-token, connection strings eller credentials här.

## 5. Lokal dator och USB

| ID | Innehåll | Plats | Status | Åtgärd |
|---|---|---|---|---|
| PC-01 | Skog-repo | `C:\Users\dahli\GitHub\Skog` | Bekräftad | Lokal utvecklingskopia. |
| PC-02 | Lokalt inventeringsskript | `scripts/inventory-local-storage.ps1` i Skog-repot | Bekräftad | Read-only inventering av valda rötter och valfritt USB. Rapporter sparas som standard i OneDrive `Skogskoll\_inventory` om OneDrive-synkroten finns. |
| PC-03 | GitHub-kloner på datorn | `C:\\Users\\dahli\\GitHub` | Bekräftad 2026-11-15 | Lokal inventering: 8 523 filer, cirka 2,396 GB. Omfattar samtliga filer under GitHub-katalogen, inte bara Skog-repot. |
| PC-04 | OneDrive-synkad Skogskoll | `C:\\Users\\dahli\\OneDrive\\Skogskoll` | Bekräftad 2026-11-15 | Lokal inventering: 385 filer, cirka 26,052 GB. Avser den lokalt synkade/åtkomliga mappens innehåll vid inventeringstillfället. |
| USB-01 | Flyttbar enhet D: | `D:\\` | Bekräftad som flyttbar enhet 2026-11-15 | Lokal inventering: 1 295 filer, cirka 3,211 GB. Volymnamn, fysisk enhetstyp och backupinnehåll behöver fortfarande identifieras innan den kan klassas som verifierad USB-backup. |
| PC-05 | Övriga diskar, nedladdningar och temporära data utanför ovanstående rötter | Datorns övriga diskar | Ej inventerad | Den första körningen omfattade endast GitHub, OneDrive\\Skogskoll och den detekterade flyttbara enheten D:. |

**Viktigt:** En lokal fil eller USB-kopia räknas inte som säkerhetskopia förrän den är identifierad, går att läsa och har jämförts med en känd originalkopia (helst SHA-256 för viktiga arkiv).

### Lokal inventering – verifierad baslinje 2026-11-15

PowerShell-körningen på datorn ROBERT slutfördes utan fel och skapade JSON- och Markdownrapporter i `OneDrive\\Skogskoll\\_inventory`. Sammanfattningen var:

| Inventerad rot | Antal filer | Storlek |
|---|---:|---:|
| `C:\\Users\\dahli\\GitHub` | 8 523 | 2,396 GB |
| `C:\\Users\\dahli\\OneDrive\\Skogskoll` | 385 | 26,052 GB |
| `D:\\` (detekterad flyttbar enhet) | 1 295 | 3,211 GB |
| **Totalt** | **10 203** | **31,659 GB** |

Detta var första baslinjen (`baseline`), med 0 inventeringsfel. Rapporten är en inventering av dessa tre lokala rötter – den är inte en fullständig inventering av hela datorn eller av allt innehåll i OneDrive-molnet. JSON-rapporten innehåller filmetadata per fil; SHA-256 var inte aktiverat. Fördelningen på första katalognivå visar att GitHub består av `Skog` (3 776 filer, cirka 1,504 GB) och `bear-data` (4 747 filer, cirka 1,069 GB). På D: är `skogskoll` och `X-JOBB` de klart största katalogerna. Inventeringen visar filstorlek och sökväg, men bevisar inte att kopior är identiska eller att någon av dem är en fungerande backup.

## 6. Vad som ska uppdateras när lagring ändras

Varje ny eller ändrad datamängd ska få en rad i detta register. Uppdateringen ska ske i samma arbetsmoment/PR som inför den nya lagringsplatsen, inte lämnas till ett senare tillfälle.

För varje post dokumenteras:
- **Vad:** projekt, datamängd, filtyp eller arkiv.
- **Var:** plattform, konto/repo, container, mapp och prefix.
- **Roll:** original, råarkiv, historik, bearbetad data, kod, arbetskopia eller backup.
- **Status:** aktiv, planerad, flyttad, ersatt, avvecklad eller behöver verifieras.
- **Ägare/ansvar:** projekt eller pipeline som använder lagringen.
- **Senast verifierad:** datum då platsen faktiskt kontrollerades.
- **Integritet:** manifest/checksumma när det är relevant.
- **Kopior:** var ytterligare kopior finns och vilken som är auktoritativ.

### Livscykelregler

1. **Ny lagring:** lägg till en ny ID-rad och ange om det är original eller kopia.
2. **Flytt:** ändra inte bara sökvägen. Markera den gamla platsen som flyttad/avvecklad och dokumentera ny plats samt flyttdatum.
3. **Ändring/ny version:** behåll historiken och ange versions-/snapshotprincip. Skriv inte över ett historiskt original.
4. **Radering:** ta inte bort registerposten. Markera den som avvecklad/raderad, ange datum och om arkivkopia finns.
5. **Backup:** ange separat var backupen finns, när den senast verifierades och hur återställning testats.
6. **Osäker plats:** märk *ej inventerad* eller *delvis känd* – gissa aldrig en sökväg.

## 7. Lokal inventering – användning

Skriptet `scripts/inventory-local-storage.ps1` är read-only och skapar en tidsstämplad JSON-rapport samt en kort Markdownrapport. Standardläget inventerar GitHub-kloner under `$HOME\GitHub` och `Skogskoll` under OneDrive-synkroten om de finns. USB-enheter kan inkluderas uttryckligen.

Exempel i PowerShell från Skog-repots rot:

```powershell
.\scripts\inventory-local-storage.ps1 -IncludeRemovableDrives
```

För en begränsad inventering av särskilda mappar:

```powershell
.\scripts\inventory-local-storage.ps1 -Roots @('C:\Users\dahli\GitHub','D:\Skogskoll') -OutputDirectory 'C:\Temp\storage-inventory'
```

Rapporter sparas som standard i OneDrive `Skogskoll\_inventory` när OneDrive-synkroten hittas, annars i `$HOME\storage-inventory`. Skriptet jämför med föregående rapport och klassar nya, ändrade och saknade filer. SHA-256 är avstängt som standard för att undvika onödig belastning. Aktivera endast vid behov och använd storleksgräns:

```powershell
.\scripts\inventory-local-storage.ps1 -IncludeRemovableDrives -HashFiles -MaxHashBytes 268435456
```

Installera daglig körning efter att Skog-repot har uppdaterats lokalt:

```powershell
.\scripts\install-local-storage-inventory-task.ps1
```

Standardtid är 21:00 lokal tid. Den aktuella installeraren skapar en bakgrundsuppgift med Windows-kontots lösenord (inte PIN) så att den kan köras även när användaren är utloggad. Lösenordet efterfrågas lokalt vid installation och sparas av Windows Task Scheduler som skyddade uppgiftsuppgifter; det skrivs inte till skript eller GitHub. Uppgiften har `WakeToRun`, `StartWhenAvailable` och tillåts köras på batteri. Väckt körning ur viloläge/hibernate kräver dessutom att Windows väckningstimers är aktiverade och att BIOS/UEFI/hårdvaran stöder väckning. En helt avstängd dator kan inte startas av Windows Schemaläggaren.

**OneDrive-begränsning:** OneDrive-synkklienten kör normalt inte i en utloggad session. Bakgrundsuppgiften skriver rapporterna till den lokala OneDrive-synkroniserade mappen (med profilbaserad sökvägsreserv om miljövariabeln saknas); uppladdningen till molnet sker först när OneDrive-klienten startar vid nästa inloggning. USB inventeras bara om minnet är anslutet och har en enhetsbokstav vid körningen. Ta bort schemaläggningen med `Unregister-ScheduledTask -TaskName 'Skogskoll - local storage inventory' -Confirm:$false`.

Rapporten kan innehålla personliga sökvägar och filnamn. Granska den innan den laddas upp till GitHub eller delas. Lägg inte råa inventeringslistor med privata filer i ett publikt repo.

### 7.7 Fail-closed-skydd – implementation mergad 2026-11-24

PR [#600](https://github.com/dahlinrobert-lgtm/Skog/pull/600) är mergad till `main` i commit `670b8dd5cfad60f7a1eb0a26ef1c91e2921bb599`. Skriptet använder rapportformat schema `2.0` och redovisar inventeringsstatus, jämförelsestatus, rotstatus samt antal rötter, kataloger, filer och fel.

- En rot markeras `complete`, `partial` eller `failed`; enumereringsfel samlas i rapporten.
- Saknade rötter behålls i scope i stället för att filtreras bort.
- Förändringsjämförelse görs endast när aktuell inventering är komplett, föregående rapport är komplett schema 2.0 och rotuppsättningen är identisk.
- Första körningen blir en tyst baseline. Äldre schema 1-rapporter jämförs inte och skapar inte historiska `missing`-händelser.
- Vid ofullständig inventering, oläsbar föregående rapport eller ändrat scope undertrycks diffen.
- Windows PowerShell 5.1-parsning och regressionstester passerade i [GitHub Actions run 45486453158](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45486453158).

**Begränsningar som kvarstår:** regressionstesterna täcker baseline, komplett jämförelse, ändrat scope och saknad rot. Ett separat ACL-test med nekad åtkomst till en underkatalog är ännu inte implementerat. JSON-rapporten saknar dator-/användaridentitetsfält, men rapporterna innehåller fortfarande fullständiga lokala filsökvägar; Markdownrapporten innehåller även datornamn. Rårapporter ska därför fortsatt hållas lokalt och granskas innan eventuell delning. Detta är inte en integritets-/anonymiseringslösning.

**Driftsättning:** den befintliga Task Scheduler-aktiviteten, dess dagliga 21:00-schema, removable-drive-inställning och SHA-256-inställning ändrades inte av PR #600. Den nya koden är ännu inte verifierad genom en manuell körning på användarens dator. Före byte av lokalt skript ska befintlig rapportmapp och skriptversion bevaras. Kör först manuellt och kontrollera schema 2.0, rotstatusar och felantal; aktivera inte SHA-256 och ändra inte schemaläggningen som del av denna uppgift.

## 8. Uppdateringsmodell och begränsningar

Detta dokument är den centrala manuella katalogen. Följande automatisering kan byggas stegvis:

- **GitHub:** workflow kan regelbundet läsa repo-/filmetadata och kontrollera att registrerade projekt och sökvägar finns. Ändringar i Git-repon kan också trigga validering.
- **Azure:** automatisk inventering av containers, blob-prefix, storlek, senaste ändring och metadata kräver en särskild read-only-identitet/roll. Den får inte kunna radera data.
- **OneDrive:** automatisk inventering kräver Microsoft Graph-åtkomst och avgränsade läsrättigheter till valda projektmappar.
- **Dator/USB:** GitHub Actions kan inte se datorns lokala diskar eller en USB-sticka. Det kräver ett lokalt PowerShell-inventeringsskript eller en schemalagd lokal körning som skickar en begränsad rapport till molnet.

**Nuvarande automationsstatus:** GitHub-, Azure-, OneDrive-, PC- och USB-platser är ännu inte samtliga kopplade till en automatisk inventering. Dokumentet ska därför inte beskrivas som automatiskt synkroniserat förrän dessa anslutningar är installerade och testade.

## 9. Ändringslogg

| Datum | Ändring |
|---|---|
| 2026-11-18 | Viltdata: manuell workflow live-verifierad. Nationell snapshot `20261118T204420Z` omfattar 49 arter, 21 län och 550/550 lyckade förfrågningar; 552 filer SHA-256-kontrollerade. Artifact ID `14470426808` med retention till 2026-12-18. Endast temporärt granskningsunderlag; Azure-lagring/återläsning återstår. |
| 2026-11-15 | Första samlade inventeringen skapad. Kända GitHub-repon, NVR-mappar i OneDrive, Kungjort-containrar i Azure samt känd lokal Skog-sökväg registrerade. |
| 2026-11-15 | OneDrive inventerat via Microsoft Graph: Skogskoll-roten, NVR, historik/arbetsytor, Omdrev 1–3, Lastkajen, OpenStreetMap och Lantmäteriet dokumenterade med rapporterade storlekar. Read-only PowerShell-skript med förändringsdetektion och installerare för daglig lokal/USB-inventering tillagda. OneDrive-mappen `_inventory` skapad. |
| 2026-11-16 | NVDB/Lastkajen: OneDrive-mappen `Lastkajen/Länsfiler NVDB data` inventerad via Microsoft Graph; 21 länsvisa GeoPackage-ZIP, 10 677 114 317 byte. Lager-/schema-/CRS-kontroll är ännu inte genomförd. Separat uppladdad Norrbotten-GPKG dokumenterad som oavstämd kopia. |
| 2026-11-16 | Länsstyrelsernas diarier: första verifierade publicerade pilotbaslinjen i Skog-repot. Körning #16 gav sex avstämda kategori B-intervall för Norrbotten oktober 2026; sex snapshotfiler och sex manifestposter publicerades i `data/lansstyrelsen-diary/`. Tre filer innehåller observationer och tre motsvarar explicita nollresultat. Endast avgränsad pilot; inte nationell täckning eller kundvisningsgodkännande. |
| 2026-11-16 | Bakgrundsinstalleraren uppdaterad för lösenordsbaserad Task Scheduler-körning vid utloggning, `WakeToRun`, missade körningar och profilbaserad OneDrive-sökväg. OneDrive-molnsynkronisering sker dock först när klienten körs efter nästa inloggning; hibernate-väckning kräver aktiverade väckningstimers och hårdvarustöd. |
| 2026-11-15 | Första lokala PowerShell-baslinjen verifierad på datorn ROBERT: 8 523 filer i GitHub (2,396 GB), 385 filer i OneDrive\\Skogskoll (26,052 GB) och 1 295 filer på flyttbar enhet D: (3,211 GB). Totalt 10 203 filer, 0 fel. D: är verifierad som flyttbar enhet men måste identifieras fysiskt innan den dokumenteras som USB-backup. JSON-granskningen visar dessutom Lastkajen 11,119 GB/24 filer och flera NVR-kopior på D:. SHA-256 saknas i baslinjen, så innehållslikhet är inte verifierad. |

---
**Arbetsregel för framtida ändringar:** När vi i ett arbetsflöde skapar, flyttar, byter namn på, ersätter eller raderar en viktig fil-/dataplats ska vi samtidigt uppdatera `docs/STORAGE_INVENTORY.md` och ändringsloggen.

## Ändringslogg

| Datum | Ändring | Underlag |
|---|---|---|
| 2026-12-19 | Syntetisk tillfällig signerad assessment SQLite-ledger; ingen ny permanent lagring | `tests/test_lantmateriet_remote_anchor_reconciliation.py` |
| 2026-12-19 | Syntetisk read-only UNKNOWN-observation; inga nya permanenta filer eller mutationer | `tests/test_lantmateriet_remote_anchor_observation.py` |
| 2026-12-19 | Syntetiska tillfälliga remote-anchor klient/service SQLite-journaler; ingen ny permanent lagring | `tests/test_lantmateriet_durable_remote_anchor.py` |
| 2026-12-19 | Autentiserat syntetiskt remote-anchor CAS; replay-cache i processminne, ingen ny permanent lagring | `tests/test_lantmateriet_remote_head_anchor.py` |
| 2026-12-19 | Syntetisk lokal tredje anchor för parvis rollback, ingen ny permanent lagring | `tests/test_lantmateriet_reader_head_anchor.py` |
| 2026-12-19 | Syntetisk signerad pending-head recovery, ingen ny permanent lagring | `tests/test_lantmateriet_reader_head_recovery.py` |
| 2026-12-19 | Dokumenterat separat temporär SQLite head-witness och syntetiska backup/restore-kopior; ingen ny permanent lagring. | Separat property high-water witness PR; lokala tester 187/187 |
| 2026-12-19 | Dokumenterat opt-in syntetisk signerad orphan-disposition i befintlig temporär reader-journal; ingen ny permanent lagring. | Separat property orphan-resolution PR; lokala tester 173/173 |
| 2026-12-19 | Dokumenterat temporär syntetisk SQLite reader-journal, exact pins och crash/reopen-fixture; ingen ny produktionslagringsplats. | Separat property reader-journal PR; lokala tester 162/162 |
| 2026-11-17 | GH-11 uppdaterad från en till två verifierade Norrbottenpiloter (12 snapshots/manifestposter). Dokumenterat separat nationell discovery-workflow som endast lagrar tillfälliga diagnostikartefakter och inte skriver till snapshotarkivet. | GitHub Actions #16 och #17; PR #406 |
| 2026-11-17 | PR #406 mergad: nationell discovery-workflow finns nu i `main`. Den är manuell och diagnostik-only med 30 dagars artifact-retention; ingen snapshot-/manifestpublicering eller schemaläggning. Livebeteende och länsvalidering återstår. | PR #406; `.github/workflows/lansstyrelsen-national-diary-discovery.yml` |
| 2026-11-17 | NVDB/Lastkajen: read-only metadata-/schemainventering och geometristickprov verifierade för samtliga 21 länsarkiv. 456 444 metadatafeatures; 10 500 stickprovsgeometrier (500/län), EPSG:3006, LineString, samtliga giltiga och utan null/tomma/ogiltiga geometrier eller stickprovsfel. Inspektionsskript och JSON-rapport registrerade under OD-07. Fullständig geometri-/täckningsvalidering återstår. | Lokal read-only-körning; `inspect_nvdb_geometry_national.py`; `nvdb-geometry-national-sample-20261116.json` |
| 2026-11-18 | Rovbase-uttaget arkiverat i OneDrive `Skogskoll/Rovbase/raw`; `quality/` innehåller initial datakvalitetsrapport och JSON-resultat. `processed/` skapad men lämnas tom tills kvalitets- och koordinatvalidering är klar. | Rovbase originaluttag mottaget 2026-11-18; `ROVBASE_DATA_QUALITY_INITIAL.md` |
| 2026-11-18 | Rovbase: årsvis fullständighetsanalys utökad med procentandelar för sex kvalitetsvariabler (162 art-årsrader); originalarkivets SHA-256 dokumenterad. Ett read-only Python-skript för kommun-/länsvalidering mot befintligt Lantmäteriet-GPKG har lagts i `quality/`. Själva polygonkörningen återstår eftersom GPKG-binäret inte varit tillgängligt i denna körmiljö. | Rovbase kvalitetsrapport, `validate_rovbase_geography.py`, OneDrive kommunlager |


| 2026-11-18 | Rovbase: första geografiska körningen mot befintligt Lantmäteriet-GPKG slutfördes (15 561 poster). Den initiala granskningskön dominerades av ett systematiskt genitiv-s-problem i kommunnamnsmatchningen. `validate_rovbase_geography.py` uppdaterades i OneDrive med begränsad genitiv-s-ekvivalens; sex riktade normaliseringstester passerade. Korrigerad full körning återstår. Originalarkiv och första körutdata bevaras. | OneDrive `Skogskoll/Rovbase/quality/geographic-validation-2026-11-18/`; uppdaterat valideringsskript |
| 2026-11-18 | Viltdata registrerad i källregistret som pilot efter verifierad manuell nationell snapshot. GH-12 uppdaterad med körnings-ID, snapshot-ID, artifact-ID, storlek, SHA-256 och utgångsdatum. Rättigheter och permanent Azure-lagring är fortsatt ej bedömda/verifierade. | GitHub Actions #44394070179; snapshot 20261118T204420Z; artifact 14470426808 |
| 2026-11-18 | Viltdata: separat container `viltdata-kill-statistics` skapad via GitHub OIDC. Syntetisk payload och manifest uppladdade och återlästa; SHA-256/235 bytes verifierade. Azure CLI visade `westus2`, men Storage Account-resursens faktiska region och exakt RBAC-roll/scope måste fortfarande kontrolleras i Azure Portal. Inga källdata uppladdade. | GitHub Actions #44401688469; artifact 14474565285; `docs/viltdata-azure-storage.md` |


| 2026-11-18 | Viltdata: separat Azure-arkivverktyg för kompletta snapshots, djup audit och restore utvecklat i `feat/viltdata-azure-snapshot-archive`. Workflowen är manuell och upload kräver explicit rättighetsbekräftelse. PR/CI och liveverifiering återstår; inga källdata har laddats upp. | Branch `feat/viltdata-azure-snapshot-archive`; `scripts/viltdata_azure_archive.py`; workflow `.github/workflows/viltdata-azure-archive.yml` |


| 2026-11-18 | Viltdata: PR #427 mergad. Immutable upload, audit och restore finns i main. Fortsatt manuell drift; upload spärrad bakom `rights_approved=false` som standard. Inga källdata uppladdade; rättigheter och Azure-region/RBAC återstår. | PR #427, merge commit `7f4077b53ccb2d9d8308daa278d7fcb6674e79ee`; GH-13 |

| 2026-11-18 | Viltdata Azure: Storage Account `stskogkolldata`-region verifierad i Azure Portal som `swedencentral` (Sweden Central). IAM visar `skogskoll-github-actions` med `Storage Blob Data Contributor` på Storage Account-scope (`This resource`); identiteten delas med andra Skog-flöden, så scope ska inte ändras utan konsekvensanalys. | Användarens Azure Portal-skärmbilder; `docs/viltdata-azure-storage.md` |


| 2026-11-18 | AI-projektledarens sex styrdokument skapade i separat branch. Ingen ny extern lagringsplats eller datamängd; GitHub används för projektets styrdokument. | Branch `feature/ai-project-manager-foundation`; PR inväntar skapande/granskning |

| 2026-11-18 | Viltdata: andra kompletta nationella snapshotet verifierat. Snapshot `20261118T220720Z`, 49 arter, 21 län, 550/550 statistikförfrågningar, 552 rå-/metadatafiler SHA-256-verifierade och 73 255 datapunkter. Artifact ID `14475804318`, 423 705 byte, ZIP-SHA-256 `31ef0b6ac7c16fa524adaa9f1e5ed9037f19bd3a9cb714bdea16e6ad8264e0b2`, retention till 2026-12-18 22:24:19 UTC. | GitHub Actions #44408345762; manifest SHA-256 `ed7937c8f83657b51af98f88566cce675555d0a4d017111f3fb7a24ecdc72088` |
| 2026-11-18 | AI-projektledarens agent v1 mergad och liveverifierad: read-only inventering, tester och manuell artifactkörning #5. Artifact #14479221503, 31 063 byte; ingen ny extern datalagring utöver tidsbegränsat Actions-artifact. | PR #432; Actions #44413951767 |


## Planerad lagring – AI-projektledare v2b (ej aktiv)

| ID | Innehåll | Planerad plats | Beslut | Status |
|---|---|---|---|---|
| GH-16 | Projektledaragentens inventeringshistorik | Privat Skog-repo, separat branch `project-manager-history`, kataloger per `run_id` | Användaren har valt Git-branch och indefinite retention 2026-11-19 | **Planerad, ej skapad/aktiverad.** Ingen historikdata finns sparad där. Kräver separat persistence-jobb, begränsad skrivbehörighet, branchskydd, syntetisk verifiering och separat godkännande före aktivering. |

Indefinite retention betyder att ingen automatisk gallring eller tidsbaserad radering ska byggas in. Årlig manuell översyn rekommenderas, men innebär inte automatisk radering. Denna planerade post får inte beskrivas som aktiv lagring förrän branch, skydd och readback/restore har verifierats.


| 2026-11-23 | Gemensam Azure-konfiguration dokumenterad: aktiv Pay-As-You-Go-prenumeration, 200 SEK månadsbudget med 50/75/90 %-aviseringar, blobversionering och 14 dagars soft delete. Azure Monitor visade cirka 755–770 MiB och 310 transaktioner under vald 24-timmarsperiod. | `docs/azure-storage-operations.md`; användarens Azure Portal-skärmbilder |


## 7. Lokal utvecklingsmiljö och daglig inventering – verifierat 2026-11-24

Denna komplettering bygger på användarens read-only PowerShell-utdata, lokal Git-status och statisk granskning av `scripts/inventory-local-storage.ps1` från aktuell `main`. Ingen lokal inventeringsrapport har hämtats eller publicerats i GitHub i denna kontroll.

### 7.1 Utvecklingsmiljö

| Komponent | Verifierat läge |
|---|---|
| Windows | Windows 10 Home enligt produktfältet; OS build 26200 |
| Windows PowerShell | 5.1.26100.9818; `pwsh` hittades inte i PATH |
| Git | 2.56.0.windows.4 |
| Python huvudmiljö | Python 3.12.10, global installation |
| Python extra installation | Python 3.15.2, separat global installation |
| Node.js / npm | Båda hittades i PATH |
| GIS-kommandon | `ogr2ogr`, `gdalinfo` och `qgis` hittades inte i PATH; installation utanför PATH är inte utesluten |
| R | `Rscript` hittades inte i PATH |

Python 3.12 hade 42 installerade paket vid kontrollen. De åtta direkta beroendena i Skogs `requirements.txt` var installerade inom angivna versionsintervall; `pip check` rapporterade inga trasiga beroenden och `pip install --dry-run --no-index -r requirements.txt` visade samtliga krav som redan uppfyllda. Centrala paket inkluderar GeoPandas 1.2.0, Shapely 2.1.2, Pyogrio 0.13.0, PyProj 3.7.2, Pandas 3.1.1, NumPy 2.5.4, DuckDB 2.0.0 och Playwright 1.65.2.

Python 3.15 hade 8 installerade paket och klarade sin egen `pip check`, men kunde inte uppfylla Skogs fullständiga `requirements.txt` i lokal no-index-kontroll: Shapely saknades. Python 3.15 är därför inte verifierad som Skogs utvecklingsmiljö. Ingen `.venv`, `venv`, `env` eller `conda`-katalog hittades i Skogs projektträd. Endast `requirements.txt` hittades bland de kontrollerade vanliga beroendefilerna.

### 7.2 Lokala Git-projekt och arbetskataloger

| Repo | Lokal branch vid kontroll | Spårade filer | Ospårade poster |
|---|---|---|---:|
| Skog | `main`, synkroniserad med `origin/main` | Inga spårade ändringar rapporterade | 34 |
| bear-data | `audit/nvr-rt90-coordinate-recovery`, spårade origin-branch | Inga spårade ändringar rapporterade | 15 |

De ospårade posterna inkluderar lokala analysprogram, CSV/JSON-resultat, datauttag, cachekataloger och backupfiler. De har inte automatiskt klassats som skräp och får inte raderas eller läggas till i Git utan separat granskning. Det fanns ingen aktiv PowerShell-jobbpost i den aktuella sessionen.

### 7.3 Avgränsad lokal filinventering

| Område | Observerat innehåll | Omfattning |
|---|---|---:|
| `Skog/data` | 466 GZ, 2 576 JSON, 44 JSONL, 3 ZIP, 1 Parquet, 5 CSV, 8 NPZ, 3 MD och 1 GeoJSON | 3 107 filer, cirka 702,86 MiB |
| `Skog/data-platform` | YAML, Python, JSON, Markdown och en Python-bytecodefil | 11 filer |
| `road_network_endpoint_analysis` | CSV | 3 filer, cirka 9,08 MiB |
| `data/viltdata` | Ospårad lokal katalog | 2 154 filer, cirka 4,95 MiB |
| `data/police_events/external_import` | Ospårad lokal katalog | 1 fil, cirka 14,43 MiB |

Storlekarna kommer från PowerShells `Length / 1MB` och är avrundade. Sökningen var begränsad till angivna projektkataloger och är inte en fullständig diskinventering. Filinnehåll öppnades inte.

### 7.4 Befintlig Windows-schemaläggning

Aktiviteten `Skogskoll - local storage inventory` finns redan registrerad i Windows Task Scheduler.

| Egenskap | Verifierat värde |
|---|---|
| Status | Ready |
| Trigger | Dagligen, var 1 dag |
| Start | 2026-11-16 kl. 21:00 lokal tid |
| Körprogram | `powershell.exe` |
| Skript | `scripts/inventory-local-storage.ps1` |
| Senaste kontrollerade körning | 2026-11-23 21:00:01 |
| Senaste resultatkod | 0 |
| Missade körningar | 0 |
| Nästa körning vid kontrollen | 2026-11-24 21:00 |
| Anpassade rötter/output | Nej |
| Flyttbara diskar | Ja, `-IncludeRemovableDrives` |
| SHA-256 | Nej, `-HashFiles` används inte |

Skriptets standardrötter är GitHub-kloner under användarprofilen och `Skogskoll` under OneDrive-synkroten när den hittas. Om ingen OneDrive-rot hittas används lokal fallback under hemkatalogen. Standardutdata placeras i `Skogskoll\\_inventory` under OneDrive när OneDrive-roten finns, annars `storage-inventory` under hemkatalogen. Den faktiska aktuella outputkatalogen och de senaste rapporterna har ännu inte lästs/verifierats i denna komplettering.

### 7.5 Kodgranskning och åtgärdade risker

De ursprungliga riskerna i den äldre inventeraren har hanterats i PR #600, #603 och #604:

1. Enumereringsfel fångas och redovisas per rot; nekad underkatalogåtkomst ger partiell status i stället för att döljas.
2. Förändringsdiffar undertrycks om aktuell inventering inte är komplett.
3. Jämförelse kräver komplett föregående rapport och identisk rotuppsättning. Saknad eller ändrad rot får inte skapa falska `missing`-händelser.
4. Rapportschema 2.1 använder stabila SHA-256-baserade `root_id`-värden och `relative_path`; absoluta lokala sökvägar och datornamn skrivs inte ut i JSON/Markdown.
5. SHA-256-filhashning är fortsatt avstängd i den schemalagda aktiviteten. Resultatkod 0 är inte i sig bevis på fullständig inventering eller filintegritet.

**Kvarvarande integritetsbegränsning:** `root_id` är pseudonymisering, inte anonymisering. Värdet är deterministiskt för samma normaliserade rot och kan därför länkas mellan rapporter. Relativa sökvägar, filnamn och katalogstruktur finns kvar och kan avslöja information. Rapporter ska fortsatt hållas lokalt och inte laddas upp/publiceras utan separat granskning.

**Skyddsprincip:** partiell eller scope-inkompatibel inventering får aldrig skapa borttagnings-/`missing`-slutsatser. Tidigare rapporter ska bevaras. Inga lokala filer, schemalagda aktiviteter eller inventeringsinställningar ändras av GitHub-implementationen.

### 7.6 Projektledaruppföljning

- Issue [#597 – Härda lokal lagringsinventering mot partiella körningar och falska missing-händelser](https://github.com/dahlinrobert-lgtm/Skog/issues/597) stängdes automatiskt när implementationen mergades.
- Skog är aktivt i projektledarens repo-register. Den befintliga read-only collectorn hämtar öppna issues/PR; den stängda issue #597 är inte längre en öppen arbetsuppgift.
- Ingen separat UI-komponent behövs för arbetskort. Projektledarens dashboard visar öppna arbetsuppgifter från collectorns publicerade snapshot. Livevisning av denna specifika ändring är inte verifierad här.

**Dokumentationsstatus:** implementationen är mergad och main-CI:s Windows PowerShell 5.1-parsning/regressionstest har passerat. Lokal driftsättning och efterföljande schemalagd verifiering återstår.

### 7.7 Rapportschema 2.1 – integritetsminimering och jämförelse

PR [#604](https://github.com/dahlinrobert-lgtm/Skog/pull/604) mergades 2026-11-24 i commit `a08163a8bee42848ed27d76c381103105fed9d7d`.

- JSON och Markdown använder `root_id` i stället för lokala rotvägar; filposter använder `relative_path` i stället för absoluta sökvägar.
- Datornamn tas inte med i Markdownrapporten. JSON-/Markdownrapporterna innehåller fortfarande filnamn och relativa katalogvägar.
- `root_id` är SHA-256 av rotens gemener-normaliserade absoluta sökväg. Det är en deterministisk pseudonym, inte anonymisering.
- Jämförelse kräver schema 2.1, komplett föregående rapport, komplett aktuell inventering och identiskt root-ID-set. Schema 2.0 och äldre är inte jämförbara; första 2.1-körningen blir tyst baseline.
- Regressionstesterna kontrollerar att absoluta testvägar/datornamn inte förekommer i rapporterna, att komplett jämförelse upptäcker tillagda filer och att scope-/åtkomstfel undertrycker diffen.

**Lokal status:** schema 2.1 är ännu inte installerat/verifierat på användarens Windows-dator. Före lokal uppdatering ska befintligt skript och hela faktiska rapportkatalogen säkerhetskopieras separat. Rapportkatalogens verkliga sökväg måste först fastställas; tidigare backupinstruktion får inte antas ha kopierat rapporterna korrekt. Ändra inte Task Scheduler och aktivera inte `-HashFiles`.


## Nationellt avverkningsarkiv – lagringsinventering (2026-11-28)

| ID | Innehåll | Plattform | Plats | Status | Kommentar |
|---|---|---|---|---|---|
| GH-17 | Skogsstyrelsen – nationella avverkningsanmälningar | GitHub | `dahlinrobert-lgtm/Skog/data/national/` | Bekräftad, storleksrisk | Efter PR #733 finns `latest.json.gz` (104 609 986 byte) och daterade snapshots 20261024 (99 824 572 byte), 20261101 (96 754 321 byte) och 20261128 (104 609 996 byte). Nuvarande filer omfattar cirka 387 MiB. GitHub varnade för filer över 50 MiB; båda senaste filerna ligger cirka 242 KiB under hård gräns 100 MiB. GitHub API rapporterade repo-storlek 671 115 KB vid inventeringen. Git-historiken kan innehålla ytterligare versioner av den ändrade latest-filen. Den dedikerade privata Azure-containern `skogsstyrelsen-national-harvest`, containeravgränsad OIDC-reader/writer och syntetisk WORM-/restore-kedja är etablerade och verifierade. Den daterade nationella analyskopian av snapshot 20261202T180727Z är verifierad i Azure enligt statusavsnittet 2026-12-12; detta är inte en löpande livefeed eller produktionsmässig tjänsteläsare. Produktspecifik CC0-granskning bedömer licensgrinden som godkänd, medan dataskydd/kundvisning hålls separat. |

**Bedömning och åtgärd:** GH-17 är en befintlig lagringsplats som behöver migreringsplan, inte en plats som ska raderas omedelbart. Målbilden i avsnitt 1 är Azure Blob Storage för stora/historiska snapshots och GitHub för kod samt små manifest/pekare. Före payloadflytt ska den befintliga containerns aktuella policy/inventering och separata writer-/reader-RBAC läsas av. Därefter ska en manuell, create-only upload följas av oberoende reader-readback, SHA-256/byte count, manifest-/postantal-audit och restore-test. En-dagars olåst WORM är inte ett permanent retentionbeslut. Den befintliga gemensamma identiteten `skogskoll-github-actions` har bred Storage Account-scope och ska inte återanvändas/ändras utan separat konsekvensanalys. Behåll alla befintliga Git-filer och historik tills Azure-arkivet är verifierat och övergången godkänd. Rättigheter till historisk lagring och kundvisning är separata bedömningar.

| Datum | Ändring | Underlag |
|---|---|---|
| 2026-11-28 | GH-17 registrerad: nationellt avverkningsarkiv i GitHub med fyra stora gzip-filer, cirka 387 MiB i aktuell trädyta. Senaste filer cirka 99,76 MiB vardera och nära GitHubs hårda 100 MiB-gräns. Azure-målbild och migreringsgrind dokumenterade; ingen flytt eller radering utförd. | PR #733; Actions #10; GitHub repository metadata; GitHub dokumentation om filstorlek |


| 2026-11-28 | Nationellt avverkningsarkiv: dokumenterad designgranskning av fulla snapshots, befintliga feature-deltan/checkpoints, innehållsadresserad deduplicering och databasalternativ. Rekommenderar återanvändning av befintligt deltaformat och framtida Azure Blob-arkiv med små manifest/pekare efter read-only benchmark, rättighets- och RBAC-grind. Ingen lagringsplats, container, identitet eller data har ändrats. | Branch `docs/national-harvest-delta-storage-design`; `docs/NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md` |


| 2026-11-28 | Read-only-audit av nationellt avverkningsarkiv: 3/3 daterade snapshots giltiga, 2 fulla + 1 delta, 133 468 features; senaste rekonstruerade tillstånd matchar latest och 0 auditfel. Deltat är 96 754 321 byte mot föregående fullsnapshot 99 824 572 byte (cirka 3,1 % mindre); fortsatt Git-lagringsrisk kvarstår. PR #739/#740 mergade; fail-closed-återspelning testad i CI. Ingen lagringsmigrering eller Azure-ändring utförd. | Actions #5, #11 och #618; PR #739 och #740 |


| 2026-11-28 | Konsumentinventering av GH-17: producent scripts/monitor_national.py, publiceringsworkflow .github/workflows/national-monitor.yml, read-only-audit scripts/audit_national_archive.py samt tester identifierade. Ingen intern runtime-konsument i webb-/kundgränssnitt hittades i repots indexerade main. Separata pilotflöden data/latest.json och AFO-dashboarden alg-grasmyr är inte beroenden. Externa repos/kloner är ej täckta. Ingen publicering eller lagring ändrad. | GitHub code search på main, 2026-11-28 |


### AZ-06 – Nationellt avverkningsarkiv (container, syntetisk Azure-pilot och daterad analyskopia verifierade)

Container `skogsstyrelsen-national-harvest` finns i Storage Account `stskogkolldata`, Resource Group `rg-skogskoll-data`, region `swedencentral`. Den är privat (public access None). Dedikerad GitHub OIDC-reader har container-scope `Storage Blob Data Reader`; dedikerad OIDC-writer har separat container-scope custom role. Reader-smoketest #3 verifierade listning och nekad upload. Writer-smoketest #1 verifierade syntetisk upload/readback och nekad delete. Syntetisk kedja #3 verifierade manifest-/SHA-256-audit, byte-for-byte restore och server-side overwrite-denial med `BlobImmutableDueToPolicy`; reader-inventering #6 såg exakt de dokumenterade syntetiska objekten. Container-level time-based WORM är 1 dag och olåst; overwrite-skydd under retention är verifierat, delete-skydd ingår inte i olåst policy och writer-delete-denial är RBAC. En separat villkorad auto-lock-grind anger tidigaste datum 2026-12-28; ingen låsning får antas ha skett utan en ny verifierad körning.

**Viktig avgränsning (status 2026-12-12):** Den daterade nationella analyskopian är uppladdad och verifierad med oberoende reader-readback enligt workflow #5. Detta verifierar just den daterade analyskopian, inte en automatiserad arkivpipeline, löpande liveinsamling eller en runtime för kundtjänsten. Permanent retention, dataskydd/indirekt identifiering och kundvisning är separata grindar. Använd inte den gemensamma Storage Account-scope-identiteten `skogskoll-github-actions` för detta arkiv eller framtida kundruntime.

| 2026-11-28 | Implementationen av `data/national/latest-manifest.json` för det nationella avverkningsarkivet är mergad via PR #769 (merge commit `b6d16687fac23a268d20751efcb3e45d796e715a`). Manifestet innehåller nationellt scope, kompletthets-/inventeringsbevis, snapshot- och latest-referenser, byteantal och SHA-256 utan featurepayload. Ingen körning efter merge har ännu skapat/liveverifierat manifestfilen; PM-adaptern är ännu inte ansluten. | Skog PR #769 |


## 2026-11-29 – GH-17: uppmätt latest-state efter PM-027 inventory #64

PM-027 inventory #64 rapporterade manifestets `latest_complete_state.bytes=104600699` för `data/national/latest.json.gz`, vilket motsvarar 99,755 MiB. Mot GitHubs hårda 100 MiB-gräns (104 857 600 byte) återstår endast 256 901 byte (0,245 MiB). Senaste daterade snapshot är för närvarande ett delta på 46 183 byte. Detta bekräftar att storleksrisken kvarstår och marginalen är mycket liten.

PM-029 inventorykadens innebär cirka 4 315 insamlingskörningar per genomsnittsmånad. Att läsa tillbaka 104,6 MB latest-state i varje inventory skulle överföra cirka 451 GB/månad; payloadintegritet ska därför kontrolleras i en separat, lågfrekvent read-only-arkivaudit, inte i PM-collectorn.

Planerad auditförbättring: kontrollera manifestets byteantal och SHA-256 mot faktiska komprimerade latest- och snapshotfiler i befintlig `scripts/audit_national_archive.py`, med separat push-trigger efter publicerade `data/national/**`-ändringar. Ingen sådan kontroll eller workflow-trigger är implementerad ännu. Ingen Azure-migrering eller överföring av riktig källdata har skett.

## 8. PM-031 – backup- och återställningskontroll (2026-11-30)

Denna komplettering är en read-only inventering av dokumenterade skydd och återställningstester. Den innebär inte att någon ny backup har skapats eller att någon restore har körts i denna arbetsomgång.

| Dataklass/system | Auktoritativ plats / backup | Verifierad återställning | Kvarstående risk |
|---|---|---|---|
| NVR original och historik | OneDrive som produktionsplats; USB-backup 2026-11-13; Google Drive-kopia 2026-11-10 | USB-paket 44 filer / 909 928 362 byte verifierat och återställt till separat katalog; Google Drive-kopia 22 filer / 712 774 943 byte verifierad efter nedladdning | Ingen bekräftad återkommande backupkadens; Google Drive-kopian är äldre än USB-paketet. Se privata `bear-data/docs/nvr-production-baseline-and-operations.md`. |
| Polisens råarkiv | Azure Blob `police-events` med manifest och run-segment | End-to-end restore passerade 2026-11-11, run [43050217200](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43050217200); kvartalsvis workflow finns | Senaste dokumenterade restore-resultat är 2026-11-11; nästa schemalagda körning 2027-01-01 05:17 UTC. |
| Viltdata | Azure Blob-container `viltdata-kill-statistics` skapad; endast syntetisk payload/manifest | Syntetisk write/readback SHA-256-verifierad | Ingen källdata uppladdad; ingen live-restore. Rättighetsgrind kvarstår. |
| Skog-kod och Git-historik | GitHub-repot `dahlinrobert-lgtm/Skog`; lokal klon finns enligt tidigare inventering | GitHub ruleset för `main` aktivt: branch deletion och non-fast-forward blockerade, PR krävs | Ingen oberoende full repo-backup/restore verifierad. Ruleset är inte backup; PR kräver 0 godkännanden. |
| Projektledarhistorik | Privat repo `skogskoll-project-manager-history` | Aktiva rulesets på `main` blockerar deletion/non-fast-forward och kräver PR | Ingen oberoende full repo-backup/restore verifierad; PR-regeln kräver 0 godkännanden. |
| Nationellt avverkningsarkiv | GitHub `data/national/` | Read-only arkivaudit av snapshots dokumenterad separat | Cirka 387 MiB i aktuell trädyta och latest nära 100 MiB-gränsen; separat Azure-arkiv inte etablerat. Bevara nuvarande filer/historik. |
| Azure Storage Account-skydd | Blobversionering; 14 dagars soft delete för blobbar/containrar | Portalinställningar verifierade 2026-11-23 | Azure Backup, point-in-time restore, Change Feed och immutability avstängda. Versions-/soft-delete-skydd ersätter inte extern backup. |

**Första prioriterade test:** återanvänd det befintliga read-only workflowet `.github/workflows/police-events-azure-restore.yml`. Det kontrollerar manifest, blobmetadata, komprimerad och rå SHA-256, byteantal och poster innan återställd JSONL-artifact publiceras. Workflowet kan startas manuellt eller körs kvartalsvis. Ingen dispatch har gjorts i denna inventering.

**Skyddsregel:** inga befintliga original, snapshots, Git-historik, blobbar eller backupkopior får gallras eller skrivas över som del av PM-031. Partiella/failed inventeringar får inte tolkas som saknade data.


## 2026-12-20 – PROPERTY-HARVEST-HISTORY-REBASELINE (ändringslogg)

GitHub: befintliga `scripts/property_snapshot_match.py`, `tests/test_property_snapshot_match.py`, `.github/workflows/lantmateriet-gpkg-tests.yml`, `scripts/ci_gpkg_checkout.py` och `tests/test_ci_gpkg_checkout.py` uppdaterade endast för offline-fixture-proposal, pair-verifiering och testprofil. Se [handoff-plan](PROPERTY_HARVEST_SEARCH_RESUME_20261219.md). Testet skapar en tillfällig SQLite-fil i unik TemporaryDirectory och återläser två gamla syntetiska checkpoints samt eventuellt atomärt committat transition/genesis-par; testfilen städas av testets kontext, inga beständiga fixturefiler eller nya lagringsplatser registreras. Ingen verklig fastighetsdata, Azure, kostnad, retention-/behörighetsändring, schema eller produktionslagring. HOLD kvar.


## 2026-12-20 – PROPERTY-HARVEST-LINKED-HISTORY-ROTATION (ändringslogg)

GitHub: befintliga `tests/test_property_snapshot_match.py`, `.github/workflows/lantmateriet-gpkg-tests.yml`, `scripts/ci_gpkg_checkout.py` och `tests/test_ci_gpkg_checkout.py` uppdaterade endast för offline-testkomposition/CI-profil. Se [handoff-plan](PROPERTY_HARVEST_SEARCH_RESUME_20261219.md). Temporär SQLite i unik TemporaryDirectory innehåller syntetisk old history och eventuellt verifierat transition/genesis/binding-triplet; testkontext städar filen, inga nya beständiga lagringsplatser eller realdata. Minnesbaserad fake CAS separat från SQLite, ingen distribuerad transaktionsgaranti, ingen verklig Azure/retention/behörighetsändring. HOLD kvar.


## 2026-12-20 – PROPERTY-HARVEST-BODEN-PILOT-DECISION (ändringslogg)

Endast befintliga plan-/handover-dokument i GitHub uppdaterade. [Boden-inputplan §6](PROPERTY_BODEN_P0_INPUT_PLAN_20261219.md#6-beslutsgrind-117a--efter-verifierad-offlinekedja) anger historiska redan erhållna ZIP-kandidater och separat föreslagen staging/work, utan att förväxla dem med aktuell custody, tilldelad kvot eller godkänd dataväg. Inga filer/data flyttade, skapade i Azure, hydratiserade, nedladdade, uppladdade eller öppnade. Ingen ny beständig lagringsplats, ändrad policy eller kostnad. P0/P1 HOLD.

## 2026-12-20 – Daglig inventering som gemensam statuskälla (OD-10/PC-02)

**Inventering först – ägarbeslut 2026-12-20:** Den befintliga dagliga lagringsinventeringen OD-10/PC-02 är första källan för frågor om var filer finns. Sök senaste daterade rapport i redan godkänd OneDrive-anslutning och kontrollera genereringstid, scope, kompletthet och metadata. Den 20 december observerades dagens JSON- och MD-rapport via OneDrive-sökning (20:00 UTC); JSON-hämtning gav transportfel och MD gav ingen läsbar text. Innehållet och de tre kandidaternas tillgänglighet är därför okända, inte saknade. Schema 2.1 i inventeringsskriptet registrerar inte lokal residency/offline/recall-attribut. Molnlistning eller logisk filstorlek är inte bevis på fysiskt lokala bytes, identitet, QA eller retention. Nästa: återanvänd befintlig daglig inventering, planera liten privat metadata-only läsbar statusöverlämning med explicit freshness/scope/unknown och verifiera attributklassificering offline innan införande. Ingen ny schemalagd körning, andra datakällor, filhydrering eller publik råinventering. Fråga ägaren först efter dokumenterad blockerare och endast om ett faktiskt beslut/åtkomst behövs, inte för rutinmässig filstatus. 

### Avgränsad förbättringsplan (inte implementerad)

1. Utvecklingschatt börjar med detta register och senaste rapport från befintlig inventering, inte gamla chattuppgifter. Kontrollera även att avsedd rot ingick, rapporten är komplett och inte äldre än 36 timmar (föreslagen initial gräns; justeras först efter mätning av faktisk sync/kadens). Vid misslyckad läsning: unknown och tydlig blockerare, inte absent. Ingen ny skanning.
2. Offline-fixture: utöka befintlig metadatahantering med filattribut (offline/recall-on-open/recall-on-data-access, reparse/pinning som kontext), fast lokal volym, varning vid oklara eller motsägande värden; aldrig inferera residency enbart från filsize eller molnstatus. Utför inga innehållsläsningar/hashes/hydreringar för klassificering. Separat beslut och verifiering krävs före ändringar i schemalagd drift.
3. Planera ett litet privat statusdokument från samma inventering, endast tillåtna datasetalias, observationstid, scope/completeness, candidate_count och explicit residency/status/orsak. Ingen rå sökväg, namn, personuppgift, hash eller råinventering i publika repo; i publikt register endast schema, instruktioner och sanerad status efter lämplig granskning. Inte ny sanningskälla, inget extra schemajobb. Testa stale, partial, missing, duplicate, cloud-only, unknown och rapportläsningsfel; status är inte integritets- eller backupattest.
4. Först efter verifierad privat läsbarhet i en ny utvecklingschatt och separat införandebeslut: använd statusen för avgränsad pilotplan. Faktiska filer och produktionsmiljö kvar på HOLD.


## 2026-12-20 – PROPERTY-INVENTORY-RESIDENCY-FIXTURE

**Uppföljning 2026-12-20 – PROPERTY-INVENTORY-RESIDENCY-FIXTURE:** [#2032](https://github.com/dahlinrobert-lgtm/Skog/pull/2032) verifierad mergad `cb164f8141fff6cd0a208adb9ce78a2f09650cc4`; observerad PR-head [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50684310077) success, ingen ny Windows-inventeringskörning verifierad. Befintlig OD-10/PC-02 och Windows-workflow återanvänds. Ny inert `scripts/inventory-local-storage-residency-candidate.ps1` med 36 syntetiska fall i `scripts/test_inventory_local_storage_residency.ps1`, inkopplad enbart från befintlig testentrypoint; båda path triggers och parse-listor utökade utan borttagningar. Ren funktion tar enbart numeriskt attribut, källkontext och fixed-local-volume boolean. Strict fail-closed unknown; positivt local_candidate_hint är aldrig bevis på fysiskt lokala bytes, remote/virtual och not_fully_local är olika hints, pin/unpin är inte hydration, 0x40000 tolkas endast med uttryckligen verifierad enumeration-kontext (EA-ambiguity). Ingen filöppning, scan, hash, hydrering, nätverk eller nya scheman. Scanner, installer, schema 2.1, comparison och retention oförändrade. Lokal YAML-/statisk kontroll PASS; PowerShell saknas i aktuell exekveringsmiljö, 36 fall är **inte lokalt körda**; [befintlig Windows CI](../.github/workflows/validate-storage-inventory-scripts.yml) måste verifiera 5.1 parse, faktiskt test och regression samt pwsh parse. Se [lagringsinventering](STORAGE_INVENTORY.md). Nästa först efter grön CI: syntetisk in-memory statusprojektion från tids-/scope-/kompletthetsbunden inventering, därefter separat verifiering av faktisk Windows-attributkälla (inte FileInfo antagande), opt-in kandidat och privat läsbarhet i ny chatt före separat införandebeslut. Tre Bodenfilers faktiska lokala tillgång fortfarande unknown; P0/P1 HOLD, F03/custody/rights/kvotgrindar oförändrade. Ingen produktionsåtgärd eller verklig pilot.

### Kandidatens klassificeringskontrakt

Bygger på [Microsofts Win32-attributkonstanter](https://learn.microsoft.com/en-us/windows/win32/fileio/file-attribute-constants). Ingen kod som hämtar attribut eller volyminformation ingår i denna kandidat; det är inparametrar från syntetiska fixtures. Den dokumenterade enumeration-kontexten för 0x40000 får inte antas från PowerShell FileInfo.Attributes. Saknad/annan kontext, volym ej styrkt fixed-local, typfel, okända bitar, directory/device, NORMAL blandat med andra flags och konflikt mellan pin/unpin ger unknown. Avsiktligt konservativt även för reparse/sparse/compressed/encrypted/pin/unpin utan recall/offline. Positivt lokalt hint kan fortfarande vara ofullständigt eller stale; det är aldrig en garanti eller läsmandat.

| Status | Tolkning |
|---|---|
| local_candidate_hint | Vanliga attribut i deklarerad directory-enumeration på deklarerad fast lokal volym; behöver aktuell verklig verifiering |
| remote_or_virtual_hint | Recall-on-open i rätt kontext; inte exakt provider eller cloud-only-bevis |
| not_fully_local_hint | Recall-on-data-access/offline; åtminstone risk för saknade lokala bytes, inte ett definitivt lokalt/molnsvärde |
| unknown | Kontext/attribut/volym otillräckliga eller specialfall; inte absent |

Alla utfall har physical_residency_verified=false och file_read_authorized=false. Fast allowlist status/reason/flags; inga godtyckliga indata i resultat. Ingen verklig attributinsamling eller uppdatering av installerat script. Senare projection ska använda bara datasetalias och status/evidens; schema-/versionsmigrering, gamla baseline/consumer-kontrakt och no-hydration måste verifieras separat. Ingen ny sanningskälla eller Task Scheduler-jobb.

**Publiceringspreflight:** bas `cb164f8141fff6cd0a208adb9ce78a2f09650cc4`; initial HOLD vid saknad observerad PR #901-metadata, read-only omhämtning lyckades. Ny REVIEW: 33 observerade öppna PR, 33 äldre överlapp endast central handover, ingen aktuell överlapp, auktoritativ census ej verifierad. Bedömning unik tilläggssektion på färsk main; inga befintliga rader ersatta i handover. AI-REVIEW issue-sökning utan träff; full incoming-/gransknings-PR-census ej verifierad. Ny kontroll före publicering och merge; ingen reservation eller merge. Befintliga Windows-testfall kvar; endast trigger/parse-list utökade och anrop till den nya syntetiska testfilen i befintlig testentrypoint. Ingen extra workflow/job.


## 2026-12-20 – PROPERTY-INVENTORY-STATUS-PROJECTION

**Uppföljning 2026-12-20 – PROPERTY-INVENTORY-STATUS-PROJECTION:** [#2034](https://github.com/dahlinrobert-lgtm/Skog/pull/2034) verifierad mergad `72b746ad485f94ec9214ce1db865acc5eea77f48`; [Windows inventory CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50685030613) och [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50685030736) success på PR-head. Nästa kandidat återanvänder verifierad residency-hint och befintlig PC-02 schema 2.1: ren `scripts/inventory-local-storage-status-candidate.ps1`, 38 syntetiska fall i `scripts/test_inventory_local_storage_status.ps1`, endast befintlig testentrypoint/Windows CI. In-memory privat rapport + fasta alias och exakta root/path-bindningar + separat syntetiskt attributunderlag bundet till observationstid/radens storlek och ändringstid (ej autentisering/integritet), injicerad UTC-referenstid. 36h inklusiv freshness, future/partial/hash/error/unsupported/count-mismatch/duplicate/scope/binding/evidence-fel fail-closed. Obevisad scope = unknown; 0 träff inom scope = unknown/candidate_not_observed (inte absent). Legacy 2.1 utan residency-observation = unknown även vid exakt träff. Output allowlist bara tids-/scope-/statusmetadata, 3 alias, count och konstanta orsaker/false-flags; inga raw paths, root-ID, bytes, namn, hashes eller exceptiontext. Ingen läsmandat eller fysisk residency-attest. Inga verkliga rapporter, datafiler, I/O, Azure, hash, hydration, schema-/Task Scheduler- eller scannerändringar. Lokal YAML-/statisk kontroll PASS; PowerShell saknas, 38 testfall och tidigare regression **inte körda lokalt**; hosted Windows CI återstår. Se [lagringsinventering](STORAGE_INVENTORY.md). Nästa först efter verifierad CI: verifiera faktisk Windows-attributkälla, metadata-only opt-in adapter/reducer och schema-/konsumentkompatibilitet; därefter separat beslut för lokal införing samt liten privat rapport läsbar i ny chatt. Alla tre realdata-kandidater fortsatt unknown, P0/P1 HOLD; F03, custody, rättigheter och kvotgrindar kvar.

### Inert statuskontrakt (syntetisk kandidat, ej införande)

- Samma dagliga schema 2.1-rapport (read-only, komplett, discovery complete, hash av, inga rapport-/rootfel, högst 64 roots och 100000 rows) är källa. Validera antal per root, globala counts, root membership, Windows-case-insensitive unika radidentiteter och godtagbar relativ sökväg (endast jämförelse, ingen resolver/öppning). Avvisa framtida/ogiltiga tider, tid äldre än föreslagna 36h; exakt 36h godtas. Referenstid injiceras, inget verkligt clock-/freshnessbevis. Redan avkodade objekt är input; ingen parser/ingestion/transportgräns mäts här.
- Privat, uttryckligt vald bindningslista för exakt tre alias `boden_property`, `planned_harvest`, `completed_harvest`. Case-insensitive exakt root-ID/relative-path lookup, inte sökord eller filstorlek som filidentitet; upprepade alias/radidentiteter/targets nekas. Bindning är ännu syntetisk, inte faktisk godkänd filpin. Inga verkliga privata paths i repo. Scope-not-covered = null count; relevant komplett root men ingen match = 0 count och unknown (inte saknad data). Träff = 1 count; utan attributunderlag eller mismatch unknown. Syntetiska observationsrader måste ha exakt case-preserving radidentitet, samma timestamp, row size, last_write_time; detta är metadata-korrelation inte kryptografisk integritet, autenticitet eller fysisk residency. No extra collection, no follow-up reads. Juridiskt/data-/operatörsmandat separat.
- `status-candidate-1` returnerar exakt report_state/reason/observed_at_utc/max_age_hours/schema_version/datasets och två alltid false proof/access-flags; varje dataset endast alias/candidate_count/scope_covered/status/reason och samma false-flags. `metadata_ready` betyder bara att deklarerade rapport-/bindningsstrukturer passerat, inte att filerna är lokala eller att alla alias har styrkt scope. `scope_covered=false` betyder täckning ej styrkt. Stale/partial/duplicate/invalid rapport eller indata får global unknown, inga positiva hints. Rapportläsfel representeras av null report, aldrig absent. Exceptiontext aldrig i output. 4096-teckens fixturekontroll, fast tre alias, ingen rå rapport i output.
- Befintlig classifier återanvänds oförändrad. Källattribut och fast volym ännu inte hämtade från riktig Windows. Ingen utvecklingschatt får använda denna fixture som faktiskt statusunderlag. Inga privata rapporter publiceras i GitHub och ingen scheduler eller OneDrive-file-write i denna PR. Schema 2.1 jämförelse oförändrad. Nästa: verifiera verklig metadata-källa och opt-in inkoppling på syntetiskt OS-underlag och liten privat rapportgräns, därefter separat införandebeslut.

**Avgränsad dokumentation / ägarbeslut:** Tidigare HOLD vid #2035 och #2038 (central handover-överlapp). Robert godkände uttryckligen avgränsad dokumentation för just denna inventeringskandidat utan ändring av AI_HANDOVER.md i denna PR; samordnad central komplettering senare. Ny bas `2280c2ceea46186d4feb1e7dbd2fad19caa2137c`; alla nio jämförda avsedda befintliga och skyddade filer oförändrade mot ursprunglig bas `72b746ad485f94ec9214ce1db865acc5eea77f48`. Ny preflight REVIEW: 33 observerade öppna PR, inga filöverlapp, inga HOLD, auktoritativ census ej verifierad. AI-REVIEW issue-sökning utan träff; full incoming-/gransknings-PR-census ej verifierad. Ägarbeslutet gäller endast dokumentationsscope, inte merge, införande eller säkerhetsgrindar. Ny kontroll före publicering och merge.


## 2026-12-20 – PROPERTY-INVENTORY-NATIVE-DIRECTORY-FIXTURE

**Uppföljning 2026-12-20 – PROPERTY-INVENTORY-NATIVE-DIRECTORY-FIXTURE:** [#2041](https://github.com/dahlinrobert-lgtm/Skog/pull/2041) verifierad mergad `b97be51eaf30538385793b3d65a84882549420e1`; [Windows inventory CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50687363365) success för PR-head `053b5e762c218495177c70e7236a86c5c2517d3e`, 38 syntetiska statusfall i befintlig testentrypoint + tidigare regression. Ägarbeslutets avgränsade dokumentation finns i STORAGE_INVENTORY/Boden-input/harvest-resume, ingen produktionsinkoppling. Ny Windows-hosted CI-only fixture `scripts/inventory-native-directory-fixture.cs` + `scripts/test_inventory_native_directory_fixture.ps1`, en separat teststep i befintligt job. Intern genererad katalog i runner-temp (fast volym, metadata-kontroll av ancestry och öppnat directory-handle, inga externa path-parametrar), tre skapade syntetiska filer med 0/3/7 bytes och fast last-write timestamp. Win32 CreateFileW enbart katalog med FILE_LIST_DIRECTORY, BACKUP_SEMANTICS/OPEN_REPARSE_POINT, GetFileInformationByHandleEx FileFullDirectoryRestartInfo(15)/FileFullDirectoryInfo(14), 64KiB aligned buffert, högst 4 native anrop för enumeration (inkl EOF), max 16 rader, bounded checked offsets/UTF16, dubbletter/okända namn/avvikande attrs/size/time stoppar. 11 parserfall, 3 faktiska syntetiska katalogobservationer, 3 statusprojektioner (ordinary hints/missing/annan källa). Ingen child-filhandle i observation; setup skapar och tidsätter syntetiska filer, cleanup endast fasta filnamn och icke-rekursiv katalog. Inga verkliga data/rapport/OneDrive, Azure, hash, hydration, scheduler, scanner, schema 2.1, produktionspolicy eller läsmandat ändrade. Ingen verifiering av verkliga cloud provider recall/EA-semantik, reparse-race/adversarial filesystem eller hard OS deadline; enbart disponibel betrodd CI-fixture. Återanvänder #2034/#2041 classifier/status med false proof/access-flags, ingen ny runtime/authority. Lokal YAML-/statisk kontroll PASS; PowerShell/C# compiler saknas här, hosted compile/11 parserfall/3 observationer/3 projektioner och regression återstår. Se [lagringsinventering](STORAGE_INVENTORY.md). Nästa först efter grön CI: separat syntetisk opt-in adapter/reducer med schema-/konsumentkompatibilitet, no-hydration och privat rapportgräns, därefter separat införandebeslut och läsbarhet i ny chatt. Faktisk residency för tre Boden-kandidater fortsatt unknown, P0/P1 HOLD, F03/custody/rättigheter/kvoter oförändrade.

### Windows API- och testgräns

- Källor: [GetFileInformationByHandleEx](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getfileinformationbyhandleex), [FILE_FULL_DIR_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_full_dir_info), [GetVolumePathNameW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getvolumepathnamew). FileFullDirectoryInfo returnerar katalogmetadata; fixture validerar faktiska ordinarie archive/normal-attribut, EOF-storlek och last-write för tre syntetiska poster. Det innebär inte att FileInfo.Attributes kan märkas directory_enumeration eller att 0x40000 kan tolkas utan kontext i verklig miljö. Specialflaggor i riktig miljö förblir ej verifierade.
- Ingen godtycklig fil- eller katalog-parameter. GITHUB_ACTIONS och RUNNER_TEMP är avgränsning till avsedd testmiljö, inte autentiserad attest. Endast drive-letter path, fixed-drive/volume, kontrollerad ancestry och ny GUID-katalog, handle-attribut kontrolleras; ingen adversarial race-garanti. Setup skriver tre fixturefiler och sätter deras timestamp; observation öppnar endast katalognivå och läser metadata (inte filinnehåll). End-of-enumeration krävs, inget retry vid fel, högst fyra enumerationsanrop och 64KiB buffert; ingen wall-clock hard timeout för Win32-anrop. Ingen rekursiv diskstädning.
- In-memory parser med 68-byte FileName-offset enligt dokumenterad struktur, aligned offsets, strikt UTF16, avgränsat namn och count; 10 mutationer och ett positivt syntetiskt buffertfall. Native test kräver 3 matchande exakta fixture-namn, storlekar, timestamp och ordinary attributes. Ingen ny kod i befintlig scanner/installer. Testet matar sedan metadata i befintlig classifier och statusprojektion; endast testalias och syntetisk root/tid, ingen privat rapport, output proof/read authority false även vid local_candidate_hint.
- Det här bevisar endast att ordinarie metadata kan hämtas ur ett ägt syntetiskt Windows-katalogfixture när CI går grönt. Faktisk OneDrive-/molnplaceholder, korrekt volym-/providerkontext, sammanhållning med verklig schema 2.1-rapport och opt-in drift behöver separat verifiering. Ingen aktivering av daglig körning. Inget ytterligare schemajobb.

**Publiceringspreflight efter #2040:** Första kandidaten HOLD pga aktuell central handover-överlapp med #2040. #2040 verifierad mergad `46781789e71a712d3917cd64ab16bc9e968f4c74`; ny bas samma commit. Tio avsedda befintliga och skyddade filer verifierat oförändrade mot föregående bas `379beb09acdc19b2cb20728458c1a5a3892ccb83`; central handover återinläst och unik sektion tillagd utan ersättning av befintliga rader. Ny census REVIEW på 33 observerade PR, 33 äldre överlapp endast central handover, ingen aktuell överlapp eller HOLD; auktoritativ census ej verifierad. AI-REVIEW issue-sökning utan träff; full incoming-/gransknings-PR-census ej verifierad. Robert bad fortsätta; avgränsad syntetisk testkandidat med central dokumentation nu, ingen runtime- eller schemaläggningsändring, ingen merge. Ny kontroll före publicering och merge.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-ADAPTER-CANDIDATE.** [#2043](https://github.com/dahlinrobert-lgtm/Skog/pull/2043) verifierad mergad `7240f4d56f581fe3932fcea8c10c7321c4fe2972`; [PR Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50688512605) och [main Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50688617197) success, inklusive regression, native fixture och båda parse-stegen. Ny inert `scripts/inventory-local-storage-adapter-candidate.ps1` återanvänder befintlig statusprojektion och classifier; strikt boolean opt-in, default disabled, separat in-memory batch med max 3 evidensrader, explicit observationstid inom föreslaget inklusivt 0–300 s före samma report-generation. Tidsfönstret är en syntetisk testpolicy, inte pålitlig klocka, autentisering eller bevis på oförändrad fil. Ingen stämpling av äldre evidens, inga fil-/nätverksanrop eller outputskrivning. Legacy schema 2.1 oförändrat, saknad batch ger unknown. Samma befintliga outputformat/statusgräns, ingen fysisk residency eller read authority. 13 avsedda native adapterfall (inklusive disabled/type, tidsgräns, duplicate, mismatch, legacy, stale, oförändrad report) samt ett kompatibilitetsprov på faktisk syntetisk scanner-rapport i befintliga Windows-teststeg. Ingen lokal PowerShell-runtime; Hosted CI återstår. Inga ändringar av scanner, installer, scheduler, data, OneDrive, Azure, kostnader eller kundvisning. Tre verkliga Boden-kandidater fortsatt unknown, P0/P1 HOLD. Nästa: verifiera Windows CI och privat, liten konsumentöverlämning offline; separat ägarbeslut om införing, faktisk privat tillgänglighet och godkänd pilot. Ägaren godkände denna avgränsade PR utan AI_HANDOVER.md (aktiv #2046); central överlämning kompletteras senare.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-PRIVATE-HANDOFF-CANDIDATE.** [#2051](https://github.com/dahlinrobert-lgtm/Skog/pull/2051) verifierad mergad `5eec4b2bbd876c8a71a72677981d71b0ba23a8b7`; [PR Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50693888289) och [main Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50694062847) success. Ny offline-only Python stdlib-konsument `scripts/inventory_status_handoff.py`: enbart redan projicerade status-candidate-1 UTF-8 bytes (max 8192), tre fasta alias, exakta fält/orsaker/statuskombinationer, duplicate-key rejection, explicit UTC-referenstid, exakt inklusiv 36h även sjunde decimalen; ny sanerad läsvy inventory-handoff-candidate-1, aldrig fysisk residency, read authority eller pilot authority. Saknad/ogiltig/gammal/framtida rapport = unknown, inga privata fält eller exceptions återges. Detta är en konsument, inte ny sanningskälla eller autentisering/transport. Ingen ny scanner, schedule, datahämtning eller molnändring. 9/9 lokala testmetoder (inkl 17 semantiska mutationer); compile PASS; befintlig Windows inventory CI utökas med samma Python-test och 3 syntetiska PowerShell-till-Python replays (native parity, stale, legacy unknown), hosted CI återstår. Python förutsätts tillgängligt på befintlig runner; ingen ny installation eller ny workflow. Se [handoff-kontrakt](PROPERTY_INVENTORY_PRIVATE_HANDOFF_CANDIDATE_20261221.md). Nästa efter grön CI: separat ägardisposition för privat transport/läsbarhet i ny chatt och införande av metadataadapter i befintliga OD-10/PC-02 (ingen automatisk aktivering). Tre verkliga Boden-kandidater fortsatt unknown, P0/P1 HOLD; F03, custody, rättigheter och kvotgrindar kvar. Inga privata rapporter lästa eller publicerade.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-ONEDRIVE-TRANSPORT-PLAN.** [#2053](https://github.com/dahlinrobert-lgtm/Skog/pull/2053) mergad i `8a230e905ded3802c59c40f7c8c6361e9c94d0a2`; [main Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50841218726), snapshot och customer UI success. Robert valde förberedelse av befintlig privat OneDrive-transport. Ny [inert plan](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md) för separat godkänd create-only syntetisk canary, privat exakt ID och byte-/digest-readback i redan behörig ny chatt, utan rårapport, delning eller ny scanning. Befintlig konsument 10/10 lokala tester PASS, 792-byte all-unknown syntetisk payload offline PASS. Verklig transport ännu ej testad eller godkänd; föreslagen 24h retention/cleanup kräver beslut. Ingen OneDrive-, Azure-, scheduler-, scanner-, kod- eller produktionsändring. OD-10/PC-02 enda sanningskälla; tre verkliga dataset fortsatt unknown, separat adapteropt-in och P0a/P0b-beslut, P0/P1 och Azure rotation HOLD.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-ONEDRIVE-TRANSPORT-RESULT.** [#2057](https://github.com/dahlinrobert-lgtm/Skog/pull/2057) mergad. Ägaren visade privat katalog och testfil. Syntetisk create-only upload 792 bytes, 4 metadatakontroller, 44,54 s PASS. Separat chatt rapporterade ETag-avvikelse och stabil CTag/version; bevarad råbytesreferens otillgänglig vid separat godkänt försök (DNS gaierror). Ägarförmedlad bifogad syntetisk fil verifierad lokalt: exakt 792 bytes och ursprunglig SHA-256 match, befintlig main-konsument PASS med tre unknown och inga behörighetsflaggor. Se [transportplanens uppföljning](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md). Automatisk transport fortfarande HOLD; reservväg är verifierad endast för syntetisk payload, ingen ny källa eller verklig status. Nästa: offline versions-/transportbeslutsmatris, separat ownerbeslut före ny transport, adapteropt-in eller exakt testfil-cleanup. Tre riktiga datasets unknown, P0/P1, Azure rotation HOLD. Ingen data/permissions/OneDrive/Azure/produktion ändrad i denna PR.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-TRANSPORT-EVIDENCE-CANDIDATE.** #2063 mergad i `8987c872bed9eedfa599a655b97693a37094a570`, PR/main customer UI CI success. Ny inert `scripts/inventory_transport_evidence.py` skiljer exact revision/bytes, ETag drift med stabil CTag/version och faktisk digestmatch (requires_metadata_review), owner_attachment_only samt blockerad evidens. Strikt identitet, opaque tags, storlek/digest, explicit UTC/befintlig statuskonsument, private scope och source kind; caller inputs är inte attest. Alla operativa beslut HOLD och alla authority-/transportflaggor false; inget bevis om metadata-only orsak, verklig transport eller fysisk residency. 12 nya + 10 befintliga testmetoder PASS lokalt, compile/YAML parse PASS, befintlig Windows CI utökad med offline teststeg/pathfilter, hosted återstår. [Detaljer](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md). Ingen live-aktivering, ny OneDrive-läsning, scanner, schedule, data, Azure eller produktionsändring. Nästa efter grön CI: separat ownerdisposition för byteåtkomst/privat reservväg, cleanup och senare adapteropt-in; faktiska data unknown, P0/P1 och rotation HOLD.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-INLINE-RECEIPT-CANDIDATE.** #2066 mergad i `9c55a04ecc5c8e5bf06177d8c1fc394f96d25d90`, PR/main Windows CI success. Ny inert inline-receipt-funktion i befintlig transportmatris: kräver oberoende document_id, exakt request/receipt-identitet och version/CTag, strikt kanonisk Base64 (max 8192 decoded bytes), digest, befintlig statuskonsument och privat scope. Referens-only/ambiguous/text-only = HOLD utan URI-följning eller textrekonstruktion. Alla authority-/transportflaggor false; ingen verifierad connector-byteåtkomst eller DNS-lösning. 11 nya + 22 tidigare testmetoder PASS lokalt, compile PASS; befintlig Windows CI, ingen workflowändring; hosted återstår. [Detaljer](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md). Ingen ny live-hämtning, scanner, schedule, data, OneDrive/Azure/produktionsändring. Nästa: endast separat ownerbeslut om inline-kontroll om förutsättningarna kan styrkas, annars ägarförmedlad reservväg eller separat transportval; cleanup, adapteropt-in, faktiska dataset unknown, P0/P1/rotation HOLD.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNER-STATUS-ONE-SHOT-PLAN.** #2068 mergad i `77b88acdbe31d74f89984f7f3048fc95c0e92b04`, PR/main Windows CI success. Inline-transport finns offline men ej verifierbar som connectorläge; ingen blind DNS-retry. Rekommenderad temporär [ägarlokal metadata-only one-shot](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md): exakt en färsk redan producerad lokal schema 2.1-rapport (föreslagen max 16 MiB/100k poster/120s), entydiga privata bindings och befintlig in-memory adapter utan observation batch, max 8192 sanerade bytes + digest privat ägaröverlämning. Ingen ny scanner, child-file read, hydration, datumförnyelse eller verklig residencybevis; endast report-scope/count om komplett och färsk, datasetstatus unknown. Exakt kommando, lokal åtkomst, eventuell output och cleanup kräver separat ägarbeslut; ingen faktisk läsning i denna docs-PR. Automatisk transport HOLD, verklig filstatus unknown; separat custody/rättigheter/F03/resursgrindar före P0a/P0b, P0/P1 och rotation HOLD.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNER-REPORT-READER-RECEIPT.** #2071 verifierad mergad i `cfafb340660ae651dfc928adcb32ee0786643210`. Inert Windows reader/receipt-kandidat: exakt lokal `.json`, fast volym, attribute-only kontroll av root/ancestors och rapport före content-access, öppna utan reparse-follow/med no-recall, ett bounded ReadFile <=16 MiB, handle-identitets-/metadataomkontroll; därefter befintlig adapter med null observation batch, strikt UTF-8/BOM, högst 100k rader/64 roots, endast fast metadata-ready schema med tre unknown och max 8192 UTF-8 no-BOM bytes + SHA-256/Base64 i minnet. Avslag ger HOLD utan bytes. Syntetisk Windows CI-fixture staged, befintliga 33 Python-handoff/transporttest PASS lokalt, YAML parse PASS; Windows runtime/kompilering ej lokalt tillgänglig. Inte leverantörsoberoende no-hydration-bevis, inte hård deadline, inte strikt trust/JSON-provenance; verklig körning kräver separat kontrollerad direct-child supervisor, kodpinning, privat custody, explicit ägarbeslut. Ingen riktig rapport läst, ingen OneDrive/schedule/Azure/produktionsändring. Transport, P0/P1 och rotation HOLD. [Detaljer](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md).


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNER-WATCHDOG.** #2073 verifierad merge `3052e38c9f9e7b72bff47c17bdec9d9d6cd5c41f`, [PR Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50857701958), [main Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50863210247); PR/main UI success. Inert direct-child fixture-supervisor Python: max 120s acceptansfönster före spawn, reserverad cleanup, bounded stdout 12288 bytes, stderr måste vara tom, zero exit + EOF + byte-count/canonical Base64/SHA-256 + befintlig konsument + tre unknown innan receipt får lämna minnet; timeout/fel => HOLD utan bytes. Ingen real-data entrypoint, inga retries/network/filesystem discovery. 12 nya testmetoder PASS lokalt, 1 Windows-only integration SKIP; 33 tidigare Python PASS, compile/YAML PASS. Windows syntetisk fixture emitterar receipt först efter egen cleanup; consumer körs i parent. Hard OS-deadline/process-tree/cleanup är ej bevisad (Popen/kernel/descendants, Add-Type compiler), därför ingen riktig reportkörning. Nästa: pinad, privat owner-worker/launcher och custody/strikt input-parse/cleanup-review, därefter separat engångsgodkännande. OneDrive/P0/P1/rotation HOLD. [Detaljer](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md).


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNER-PINNED-WORKER.** #2075 verifierad mergad i `3949c936c799f531a9a7f11e97378597f84ed89e`, [PR Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50864189560), [main Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50865109219), UI/snapshot PR/main success. Inert pinad worker: fem exakta Git-blob SHA-256, strikt avgränsad privat request (duplicate/case keys, tre aliases/bindings, path scope, explicit UTC), bounded stdin <=131072, public fixed PowerShell bootstrap i argv utan privata uppgifter, worker rechecks exact pins before compile/dot-source from verified memory, existing reader/receipt and consumer. Ingen CLI/real entrypoint, no download/retry. 9 nya + 12 watchdog + 33 tidigare Python PASS lokalt; 2 Windows-only integration SKIP, compile/YAML PASS. Hosted Windows återstår. Code acquisition/custody, launcher/runtime pins, strict actual report parser (legacy ConvertFrom-Json), no-hydration/hard process tree/deadline/cleanup och explicit owner permission ej verifierade. Nästa: slutför faktisk owner-local preflight/strict report parse och exact reviewed command, separat engångsgodkännande. OneDrive/P0/P1/rotation HOLD. [Detaljer](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md).


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNER-STRICT-REPORT-JSON.** #2076 verifierad mergad i `a28c6e2e96308243d5b8f268c1d95f721e5712e5`, [PR Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50868448160), [main Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50869299435), PR UI/snapshot success, main UI success och snapshot pågick vid kontroll. Native reader oförändrad, separat in-memory lexical C# guard i samma assembly före legacy ConvertFrom-Json: object root, strict JSON scanner subset, reject duplicate/case/escaped key collision, invalid escapes/unpaired surrogates, fractional/exponent/out-of-Int64 numbers, max depth16/128 keys per object/100k array/32768 string/2M nodes/16MiB existing byte bound; no output/input I/O. Receipt HOLD vid avslag, två reviderade SHA-256 pins, befintlig Windows fixture utökad med parser- och receipt-denials, pinned worker native fixture provar ambiguous otherwise-valid report. 55 befintliga Python testmetoder PASS lokalt, 2 Windows-only integration SKIP, compile PASS (Python), C#/PS ej lokalt körverifierad. Ingen ny workflow. Strict lexical syntax är inte autentiserad provenance, fysisk residency, full schema/OS containment/hard deadline eller ägarauktorisation. Nästa: specificera code/runtime custody och exact bounded owner-local command samt separat ägarbeslut; actual report read HOLD, OneDrive/P0/P1/rotation HOLD. [Detaljer](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md).


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNER-REVIEWED-BUNDLE.** #2077 merged `261e857ab3c24148fe165f427b0abe18a360f750`, [PR Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50870110608), [main Windows CI success](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50870797638), UI/snapshot PR/main success. Owner chose preparation of separate exact public-code acquisition, not execution. Inert helper pins eight public code blobs (59,697 bytes total, exact length + SHA-256 per file), fixed immutable #2077 revision, max eight explicit GETs, no explicit retry/redirect/default credentials/proxy/cookies, 120s cancellation (not hard OS deadline), verify all in memory before create-only fixed non-OneDrive directory. Separate code-only preflight reads exact eight files and hashes two explicitly selected local runtime executables without executing them; observed runtime hashes are not trusted pins. No report path/input or authority, no private paths/hashes in repository, no acquisition performed. 57 Python tests passed locally, 3 Windows-only skipped; new Windows synthetic fixture/import/parse pending CI. No scheduler, production, OneDrive or Azure change. Next: review merged helper bytes and exact bootstrap acquisition separately, confirm host execution policy allows legitimate loading (no override/bypass/unblock), then independent code/runtime custody and report one-shot approval. Actual file availability unknown; automated transport, P0a/P0b and rotation HOLD. [Details](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md).


**Uppföljning 2026-12-21 – WINDOWS-OWNER-EXECUTION-READINESS (HOLD).** #2080 merged and PR/main Windows, UI, snapshot success; owner reports all five PowerShell execution-policy scopes Undefined, effective Restricted. No helper load/acquisition or report read. #2081 merged `af68589f989ab3f35c7f9bd530cf97d2a24eccee`, Sentinel PR Windows parallel and aggregate success; detailed trace/toolchain provenance and native handle fixture remain FTPS-owned. Shared [Windows owner execution readiness](WINDOWS_OWNER_EXECUTION_READINESS.md) defines common qualification/custody gates and independent per-workstream authority. No policy change, bypass, unblock, alternate loading, runtime installation, distribution, or script reconstruction. Future purpose-built native implementation requires separate design and owner approval under normal OS controls, not a way to invoke blocked code. Reuse FTPS native handle/supervision evidence after qualified; then inventory-specific synthetic strict-reader/receipt parity before any separate real report consent. No duplicate launcher/workflow, no new owner command. Automated OneDrive transport, actual report availability (unknown), Boden P0a/P0b and Azure rotation HOLD. Existing pins, schedules and data unchanged.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-COVERAGE-PARITY-MATRIX.** #2082 merged `b3d9d8ff4706c99e3d1f288ef901a89ab8cedde3`, PR/main UI success (documentation-only path). #2083 owns shared native bounded synthetic reader; no competing native implementation. Add fixed CI-only in-memory mode to existing synthetic PS fixture, 3^3=27 combinations of exactly three aliases (scope not covered => null/false/unknown; scope covered but candidate not observed => 0/true/unknown; candidate observed without residency evidence => 1/true/unknown). Unrelated complete empty root keeps valid schema even when all target scopes uncovered. Existing strict JSON/receipt/consumer unchanged; hosted Python test checks actual producer byte count, SHA-256, exact decoded schema/values, no raw identities or file read authority, canonical order, exact seventh UTC digit and stale rejection on one tick past 36h. Independent local Python reference matrix all 27 PASS; 11 handoff test methods PASS + 1 hosted-only SKIP, other existing local tests 47 PASS + 3 hosted-only SKIP (58 PASS total; 4 Windows-only SKIP); py_compile PASS. Existing workflow paths and pins unchanged; no file reader called in matrix mode, no native handle evidence asserted, no user command, new Windows cross-runtime execution pending. Next: verify hosted matrix and FTPS #2083 native fixture, then review shared reader/supervision before inventory-specific integration. Automated OneDrive and real report, P0a/P0b and Azure rotation HOLD; actual file availability unknown. No production, private data, policy change, runtime acquisition or provider calls.
 Reconciled on fresh `487d3f081334a771c9d667cefa1a563c499b62fc` after #2083 merge: [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50893646759) success, Windows parallel and aggregate succeeded, serial skipped; exact new native fixture log/provenance/supervision remains FTPS-owned. 25 observed open PRs, 11 historical central-only overlaps, no active scope overlap, census completeness unverified. Local handoff 11 PASS + 1 Windows-only SKIP rerun on unchanged test inputs. No automatic merge.

**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-SUPERVISED-COVERAGE-PARITY.** #2084 merged `d6410373696b286ea5a57f2dd628914a88f48177`, [PR Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50894656028) and [main Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50895266720) success, PR UI/snapshot and main UI success. Main Windows job 157101513123 log confirms test_inventory_coverage_matrix_actual_producer and oracle both ok, Ran 12 tests; no real report. Extend only existing watchdog tests: 27 scope/observed combinations with exact synthetic public receipts via bounded stdin and short flushed stdout writes of a fixed synthetic Python child, compare receipt bytes/seal and no authority; reject modeled exact #2083 public native success-receipt shape both bare and correctly sealed, reject extra native evidence field, reject late stdout or stderr after a complete valid receipt. No changes to supervisor/pinned worker/production code, pins, native implementation, workflow or scheduler. Local watchdog 15 PASS + 1 Windows-only SKIP, total suite 61 PASS + 4 Windows-only SKIP, py_compile PASS. Existing watchdog direct-child/retained-buffer checks are not a hard OS deadline, full process-tree containment, native trust or permission. #2086 merged `f823c4a4bb074495782c6563dac27f5e1552f3ff`; [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50895598907) success, Windows parallel and aggregate succeeded, serial skipped. Windows job 157102753120 log explicitly reports ready success/nonzero, ready stall killed, empty jobs confirmed, handles closed, binary SHA-256 observed, hard OS deadline and provenance held. Shared Job/reader composition remains FTPS-owned. Reuse after separate qualification rather than introducing duplicate supervisor. Automated transport, actual report availability unknown, P0a/P0b and Azure rotation HOLD. No real file, provider, policy, runtime, OneDrive or Azure change.

Reconciled after verified #2087 merge on `0aaac9865f75b1f3f5ba4123da663159f67b574f`: 24 observed open PRs, 9 older overlaps solely central handover, no active target overlap or missing observed list; census completeness unverified. Local watchdog 15 PASS + 1 Windows-only SKIP rerun; existing source pins unchanged. After unrelated #2085 merge, refreshed base `d2e8a0330aff62ef35ad213c60d0c0102d92ee15`: 23 observed open PRs, 9 older central-only overlaps, no active target overlap, all candidate base blobs unchanged. No automatic merge.

**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-OWNED-READ-PARITY.** #2088 merged `6c64a269a26c34af67c94541ed33144399321976`, [PR Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50899404827) and [main Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50900147562) success; main job 157118240549 log confirms all three added watchdog tests ok, Ran 16 tests, PR UI/snapshot and main UI success. Existing 27-case in-memory mode unchanged in behavior. Add separate hosted-only exclusive synthetic read parity mode to existing PS fixture: each of 27 cases creates its own unique disposable directory and two fixed CREATE_NEW report files (plain UTF-8 / UTF-8 BOM), uses the existing exact C# reader, compares all raw bytes against the synthetic producer's in-memory bytes, then checks identical sanitized receipt count/digest/base64; only returns parity flag after both reads and nonrecursive owned file/directory cleanup. Python existing independent oracle and actual consumer assertions replay all returned receipts, exact canonical aliases, null/0/1 semantics, no file access authority and exact timestamp/stale boundary retained. New 54 actual synthetic reads pending Windows CI, no native FTPS Job/reader integration claimed. 61 local test methods PASS + 5 Windows-only SKIP, Python compile PASS. #2089 owns common native reader/Job composition, no duplicate reader/supervisor; use the existing inventory reference as parity target only after common primitive qualified. No production code, runtime pins, workflow, scheduler, policy, actual report, OneDrive, Azure, provider or private data changed. Hard OS deadline, full process-tree/egress isolation, publisher provenance and actual file availability unverified. Automated transport, actual report read, P0a/P0b and Azure rotation HOLD.

Reconciled after verified #2089 and #2090 merge on `361ec97bda688f61d748ba4a2c3a4665029fb297`: [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50900460558) success, Windows parallel and aggregate succeeded; job 157119442628 confirms read exit zero, second job refused, fixed 4096 bytes, empty jobs, closed handles and cleanup; native hard OS deadline and provenance held. 23 observed open PRs, 9 older overlaps solely central handover, no active target overlap or missing observed list; census completeness unverified. Local handoff 11 PASS + 2 Windows-only SKIP rerun, source pins unchanged. No automatic merge.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-SUPERVISED-OWNED-READ-PARITY.** #2091 merged `7abfb1bec4d82b077b2b313876579634be91e069`; [PR Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50904748336) and [main Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50905335761) success; jobs 157133943687 and 157135986386 both log `test_inventory_coverage_matrix_exact_owned_reads ... ok` and 13 handoff tests. Thus all 54 owned synthetic report reads across 27 coverage states and plain/BOM are verified on hosted Windows. Next reference-composition candidate extends the same fixture with three fixed hosted-only cases (uncovered, mixed, observed), no report-path input, each reads two freshly owned files using the existing C# reader, compares bytes and receipt with the in-memory reference, and emits the actual file-derived sanitized receipt only after cleanup. Existing Python watchdog supervises each direct child separately (30-second acceptance window, no stderr, bounded stdout, zero exit and EOF required), validates the seal and existing strict consumer; independent expected payload checks null/0/1, unknown status, no authorization and stale replay rejection. Existing full 27-case matrix retained. No shared native reader/Job duplicated; this reference composition is not qualification of the FTPS native Job path. Local Python regression 61 PASS, 6 Windows-only SKIP, compile PASS; new Windows composition pending CI. Preflight REVIEW: 23 observed open PRs, nine older overlaps only central handover, no observed active overlap or missing known list, completeness unverified; unique append only, no automatic merge. No production code, runtime pins, workflow, scheduler, policy, actual report, private data, OneDrive, Azure or provider change. Native provenance, process-tree and hard OS deadline, isolation and actual data availability remain unverified. Owner execution and automatic transport, Boden P0a/P0b and Azure rotation HOLD. Next after Windows CI: evaluate shared native reader/Job compatibility, still requiring separate approval before any owner report read.

Reconciled after #2092 merged on `d515cc4b737d71bf176edb9bb3984107ff5cfc91`: [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50906117456) success; Windows job 157138857583 logs `Native Windows path fixture: ancestor_metadata=true identity_reopen=true hardlink_rejected=true fixed_empty_files=true fixture_bytes_read=0 cleanup=true` and physical residency/provenance held. This is path/identity evidence only and not integrated into the inventory reference reader. All five #2092 changes preserved. Existing inventory source input hashes unchanged; local regressions rerun 61 PASS, 6 Windows-only SKIP, compile PASS. Preflight REVIEW: 23 observed open PRs, 9 older handover-only overlaps, no active target overlap or missing known list; completeness not authoritative. No auto-merge. Owner report execution and operational HOLD unchanged.


**Uppföljning 2026-12-21 – PROPERTY-INVENTORY-SUPERVISED-IDENTITY-PARITY.** #2093 merged `d86c81168eb641c223f597e4ea2008e989e92d1d`; [PR Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50907282025) and [main Windows](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50908884530) success; main job 157148132233 confirms `test_supervised_owned_report_read ... ok`, 17 watchdog tests. [Snapshot rerun](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50907282024) success, worker 0 job 157146106322 confirms previously failing synchronized sampling test now ok and 1280 tests OK; no sampling thresholds changed. #2092 common native path fixture remains a fixed empty-file metadata rehearsal, not a callable report reader; #2089 common Job composition remains fixed-pattern only. Do not fork either implementation or promote their receipts to inventory authority. New reference acceptance candidate adds one fixed hosted-only hardlink case (mixed coverage) to existing exact C# reader / watchdog fixture. For each of plain UTF-8 / BOM: exact positive read of freshly owned valid report, CREATE_NEW-owned same-directory hardlink (no Force, no external paths), require sanitized reader rejection through original and alias, remove alias, verify exact positive bytes and receipt again; single sanitized file-derived receipt only after owned cleanup. Four denied read attempts, four positive reads, independent strict consumer, seal and stale replay assertions. New local negative test rejects exact successful #2092 metadata-only receipt direct, sealed and attached to candidate. No proof of runtime read-call interception on rejection; C# existing metadata guard is unchanged. No shared native reader/Job integration claimed, nor real cloud placeholder, physical residency, provenance or hard OS deadline proof. Local regression 62 PASS, 7 Windows-only SKIP, compile PASS; new hosted identity case pending CI. Preflight REVIEW: 23 observed open PRs, nine older overlaps only central handover, no observed current overlap or missing known list; completeness unverified. Separate branch, unique append, no auto-merge. No production code, policy, workflow, runtime pins, real report, OneDrive, Azure, provider, or scheduled inventory changed. Owner execution, private transport, actual availability, P0a/P0b and Azure rotation HOLD. Next compare reusable common native path/reader/Job composition as it becomes available, preserving independent inventory receipt semantics and no operational authority.
