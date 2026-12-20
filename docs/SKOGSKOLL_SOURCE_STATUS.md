## 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A: exakt read-only ARM-plan och offline-reducerare

[#1966](https://github.com/dahlinrobert-lgtm/Skog/pull/1966) mergad `8b1925c9ca4c479a9bc68a59af19bd47b9fb9f09` (head `c80de071d3c0484da0763b6b38759de0c3de0fb5`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961689) job 156245140004: 909/909 + 10/10 arkivtopologi, SDK 12.31.1/core 1.41.0; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961720) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961688) success.

Ny [PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md) med konkret fas A-förslag (ej godkänt/kört). Ett exakt befintligt konto + en befintlig container, privat pinad tenant/subscription/principal/nonce/UTC-fönster; max 8 ARM GET i fast ordning: account, blob service, container, lifecycle, role+deny assignments atScope på konto/container. ARM Storage 2025-06-01 och Auth 2022-04-01 kontrakt kontrollerade i Microsoft Learn. Föreslagen 25 s/request och 300 s total, en samtidig, 256 KiB/svar och 2 MiB totalt, ingen retry/redirect/pagination/discovery/data plane. Separat ägarbeslut om scope, identitet, körplats, verktyg, auth/preflight-budget, kostnad och rapport krävs. Ingen ny resurs eller ändring.

Ny offline-only `scripts/lantmateriet_azure_anchor_census_plan.py` + tests, återanvänder befintliga PM-027:s ARM-metadata normaliserare (exakta blobs oförändrade). Fast plan-/request-SHA bindning (ej autentisering), bounded JSON/strict prefix/ordning/UTC-fönster, exact resource-ID, scope metadata, count+flags; sanerad rapport, 404/403/429 m.m. unavailable, pagination/överbudget/duplicate rows/fel scope/response efter STOP nekas, okända metadata ej tolkade som false. Även alla 8 observerade svar = HOLD, ingen effektiv behörighets-, exakt WORM- eller oberoende restore-verifiering. Ingen CLI/HTTP/credential-dispatch eller autentiserad receipt i nya modulen; post-capture size cap är inte wire-limit. 18 nya testmetoder, 70/70 riktade lokala tester (inkl befintlig fake-CLI, capability och retained regression, 13.339 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory tests.test_lantmateriet_azure_anchor_capability_fixture tests.test_lantmateriet_azure_anchor_sdk_retained -q`. Workflow path+test tillagd utan reducering; hosted CI återstår.

**Nästa grind:** implementera separat inert bounded exekveringskandidat med verkligt wire-attempt/streaming/tidsbudget och autentiserad exakt en-use disposition före dispatch; därefter separat ägarbeslut om konkret privat tuple. Fas B role definitions/groups/PIM/conditions/deny/effective rights, fas C separat HEAD för exakt syntetisk blobversion med WORM-horisont, fas D oberoende admin/restore-domäner och separat syntetisk disposable pilot. Ingen verklig Azure, credentials, data, produktion, schedules, policy/role/delete eller cost-åtgärd utförd. HOLD kvar.

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-EXEC:** [#1971](https://github.com/dahlinrobert-lgtm/Skog/pull/1971) mergad `a136cbe5bdbb8195fe909c5d27f8d16fba1e2906` (konfliktlöst head `bb4059d562576c26d9a6bb36a916b7a13088bd66`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640371877) job 156258980559: 927/927 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640371881) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640371963) success. Ny inert `scripts/lantmateriet_azure_anchor_census_execution.py` + tests: publik fast syntetisk scope och Ed25519-testdisposition binder plan/revision/nonce/tid och budget; lokal create-only/fsync nonce-reservation före spawn, ingen retry. Exakt planerad requestdigest kontrolleras i varje direktbarn, fast bounded buffert och chunkad BytesIO, monoton per-request/total tidsbudget, terminate/kill/reap och stopp vid första fel. Befintlig reducerare, alltid HOLD. 44/44 riktade lokala tester (17 nya + 18 tidigare + 9 PM-027, 7.410 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd, hosted CI återstår. **Gräns:** ingen verklig ägarautentisering, kodattest, oberoende retention, nätverkswire, autentiserad transport eller hard deadline; local marker kan raderas/rollbackas, ingen Azure/creds/data/produktion/schedule/delete. Nästa: separat offline HTTP-wire-kandidat och autentiserad engångsdisposition, därefter separat ägarbeslut. Se [censusplan §7](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#7-offline-exekveringsrepetition-property-anchor-census-a-exec).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-WIRE:** [#1977](https://github.com/dahlinrobert-lgtm/Skog/pull/1977) mergad `034446195c951e7a15568d163210d73af07d741c` (head `f1ad94c190f06509aeb60983a3dfdb48abc11b4e`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642121551) job 156264433788: 944/944 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642121612) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642121689) success. Ny `scripts/lantmateriet_azure_anchor_census_wire.py` + tests: faktisk HTTP/1.1-byteöverföring över fast namnlöst AF_UNIX socketpair, inget nätverksconnect/DNS/TLS. Skild publik test-signaturdomän, gemensam lokal nonce-reservation och befintlig supervisor/reducerare (liten privat refactor, legacy bevarad). En exakt GET-sendall per barn, oberoende syntetisk förväntad request, fasta host/path/query/headers, ingen retry/redirect. Strict bounded headers 8 KiB/64 fält, Content-Length/JSON, 8 KiB recv/256 KiB body, exakt EOF; dubletter, 1xx, transfer-encoding, komprimering, truncation/trailing data nekas; icke-200 ingen body/följning. 59/59 lokala tester (15 nya + 44 tidigare, 24.690 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_wire tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd; hosted CI återstår. **Gräns:** trusted lokal peer och publik testnyckel; ingen faktisk HTTPS, owner auth, kodattest, oberoende retention, fjärrstädning/hård deadline, ingen riktig Azure/creds/data/produktion/schedule/delete. Alltid HOLD. Nästa: offline TLS/HTTPS terminalprofil och autentiserad ägardisposition före separat ägarbeslut. Se [censusplan §8](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#8-offline-http-wire-repetition-property-anchor-census-a-wire).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-TLS:** [#1980](https://github.com/dahlinrobert-lgtm/Skog/pull/1980) mergad `baddd56c9968ec054b0c270e6f5583d1fc9d4582` (head `a00b0eb2776d17533ec6b3b5500a50fdce02e666`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50643132474) job 156267631992: 959/959 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50643132485) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50643132482) success. Ny `scripts/lantmateriet_azure_anchor_census_tls.py` + tests: native TLS/HTTPS över namnlöst lokalt socketpair; separat test-signaturdomän, gemensam nonce-reservation, supervisor och HTTP-parser. Ephemeral syntetisk ECDSA root/intermediate/leaf, TLS>=1.2, strict chain/SAN, SNI, ALPN http/1.1, CN-fallback av. **Fynd:** lokal SSLContext hade extra ambient CA före fixture-root-load; ingen truständring, separat root-only PolicyBuilder/Store verifierar faktisk DER-leaf mot exakt fixture-leaf och förberedd intermediatekedja före HTTP. Native validering fortfarande obligatorisk; ingen bevisad faktisk intermediate-transcript eller produktions-trust. 200 kräver ren close_notify på båda sidor. 72/72 lokala tester (13 nya + 59 regression, 34.147 s), compile/YAML PASS, Python 3.12.16/OpenSSL 3.5.10/cryptography 50.0.0. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_tls tests.test_lantmateriet_azure_anchor_census_wire tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd; hosted CI återstår. **Gräns:** ingen riktig Azure/creds/data/produktion/schedule/delete, ingen owner auth, trusted clock/kodattest, revocation, riktig extern HTTPS/OS-egress eller oberoende retention. Alltid HOLD. Nästa: autentiserad ägardisposition med revisions-/identitetsbindning offline och verifierad trust-/körmiljö innan separat ägarbeslut om exakt read-only Azure-scope. Se [censusplan §9](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#9-offline-tlshttps-repetition-property-anchor-census-a-tls).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-OWNER:** [#1985](https://github.com/dahlinrobert-lgtm/Skog/pull/1985) mergad `7ffe04b54dc28711a72cbe44f4bb361ac926bff2` (head `03418a2990dcdc0c745dbf436f8afec5e667230d`); [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644625942) job 156272305791: 972/972 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644625850) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644625937) success. Ny `scripts/lantmateriet_azure_anchor_census_owner.py` + tests: F03/PM027-principer, två distinkta publika syntetiska Ed25519-rollnycklar, receipt binder fast issuer/subject/audience/challenge och exakt request; ägardisposition binder request + exakt signerad receipt och beslut. Plan/TLS-profile/revision/nonce/tid/budget/manifest, max 60 s scope. Sex fasta bounded package-källfiler SHA-256-identitetsmätning mot given signerad fixtureförväntan; inte Git-/runtime-/dependencyattest. Denial/fel roll/signatur/substitution/rebind/replay stoppar, befintlig TLS-fixture + nonce-reservation/supervisor/reducerare återanvänds, alltid HOLD. 84/84 lokala tester (12 nya + 72 regression, 28.444 s), compile/YAML PASS. Kommando: `python -m unittest tests.test_lantmateriet_azure_anchor_census_owner tests.test_lantmateriet_azure_anchor_census_tls tests.test_lantmateriet_azure_anchor_census_wire tests.test_lantmateriet_azure_anchor_census_execution tests.test_lantmateriet_azure_anchor_census_plan tests.test_rewetting_pilot_azure_custody_inventory -q`. Workflow path+test tillagd; hosted CI återstår. **Gräns:** ingen verklig F03/owner auth/issuer/identity, revisionattest, personoberoende, trusted time, durable challenge-consumption/extern retention, OS/runner-trust, faktisk Azure/creds/data/produktion/schedule/delete. Nästa: verifierad F03-receiptformat och faktisk revisions-/runner-/trustbindning, separat durable-checkpoint och uttryckligt ägarbeslut. Se [censusplan §10](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#10-offline-ägardispositionsrepetition-property-anchor-census-a-owner).

**Uppföljning 2026-12-20 – PROPERTY-ANCHOR-CENSUS-A-CHALLENGE:** [#1989](https://github.com/dahlinrobert-lgtm/Skog/pull/1989) mergad `0917bfcfc15a46efb7bc8d0f599ec9ff00b43d7a`, head `e77f3c56ac38dc3aa8b82e91e5c21a1c8647c911`; [GeoPackage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647421661) 984/984 + 10/10 + 1/1; [Snapshot #2086](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647421693), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647421694), [fyrvägsparitet #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647421683) alla success; compare rålogg reported_parity_all_four=true för tidigare workflow-SHA. F03 källgranskning på control `bee37df54dc3416d3c6e339ef95f50afb2bef9fa` visar att MSAL-status och Model B:s syntetiska ledgerbeslut inte är signerad ARM-receipt. Ny lokal create-only/fsync challenge-markör via samma reservationsprimitiv, signerad verifierar-/ägardisposition krävs före konsumtion, separat scope-marker därefter; samma challenge med annan giltigt signerad scope-nonce stoppas. Partial marker, fsync-fel, simulerat avbrott och samtidig konkurrens stoppar utan retry. 89/89 offline (17 owner + 72 övriga, 34.417 s), nio checkout/paritetskontrakt gröna, compile/YAML PASS. Ny explicit workflow-/fallback-hash med 78 moduler/989 förväntade tester, äldre profiler bevarade; ny hosted CI ej verifierad. Alltid HOLD: samma lokala trustdomän/rollback, ej atomisk tvåmarkörstransaktion, ingen verklig F03-receipt, trusted clock, oberoende retention, Azure/credentials/data/production. Se [censusplan §11](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#11-offline-challenge-konsumtion-property-anchor-census-a-challenge).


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

Ny separat opt-in offline-fixture `scripts/lantmateriet_remote_anchor_integrated_witness.py` komponerar exakt witnessed provider med generation-writer deadline och separat retained supervisorjournal/vittne. Fyra separata lokala SQLite-filer/identiteter; signerad ADMISSION binder exakt provider-eventprefix, barnets `dispatch_at_prefix` jämför under båda providerlåsen innan CAS; ett alternativt signerat prefix med samma head/generation accepteras inte. Efter bekräftad reaping binds aktuellt providerprefix i signerad OUTCOME även för cleanup-only; status/reopen och oberoende signerad read-only observation verifierar prefix och tidigare checkpoints. Inkonsekvens, witness-ahead gap eller obekräftat utfall lämnar HOLD utan retry, release eller repair. Faktiska spawn/processdöd, deadline, rotation, single-store restore, koordinerad provider-pair restore mot kvarvarande supervisorutfall, same-head fork, supervisor/witness-rollback och signerad manipulation täcks. Legacy-default kvar; fasta syntetiska roller/nycklar och testtid. Ingen fysisk oberoende lagring/all-store rollback-resistens, extern quiescence eller process-tree/hela journaloperationens hard deadline bevisad.

Nästa steg efter grön CI: offline konkret mappning av CAS, append/retention, separat rollback-domän och rollseparation till faktiska Azure-kapabiliteter; registrera öppna garantier och blockerande skillnader innan avgränsad ägargodkänd molnpilot. Ingen Azure/credentials/nätverkskörning/fastighetsdata/produktion/schemaändring eller delete authority här; ingen automatisk frigivning eller retry.

## 2026-12-20 – Separat retained provider high-water för signerad generation/key historik

[#1932](https://github.com/dahlinrobert-lgtm/Skog/pull/1932) mergad `9ac53fb5d44007d5d5fcff9be536d9f2d3630aed`; PR [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557710026) job 156000821345: 715/715 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557710118) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557710158) success. Ny separat offline-fixture `scripts/lantmateriet_remote_anchor_provider_witness.py`: exact signed provider-prefix med separat retained HeadAnchor, atomisk lokal CAS/rotation samt witness-ahead commit. 26 nya lokala tester; riktade 47/47; 438/438 samlad lokal regression (26 nya + 412 tidigare, 84.144 s); compile/YAML OK. Hosted CI för ny PR återstår. Ingen live Azure, riktiga data/credentials, produktion, scheman eller release/delete-authority. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Bevittnad generation/key CAS med direktbarnsdeadline och signerad cleanup

[#1930](https://github.com/dahlinrobert-lgtm/Skog/pull/1930) mergad `dc8d12b74ca8f0e5637bb4cf45bd680bc6744b4e`; PR [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50556766481) job 155997854965: 698/698 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50556766477) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50556766452) success. Ny separat offline-fixture `scripts/lantmateriet_remote_anchor_generation_deadline.py`: bevittnad engångsadmission före en spawned direktbarnsprocess för exakt generation/key CAS, separat signerad cleanup och observation. 17/17 nya lokala tester; 412/412 samlad lokal regression (17 nya + 395 tidigare, 93.106 s); compile/YAML OK. Hosted CI för ny PR återstår. Ingen live Azure, riktiga data/credentials, produktion, scheman eller release/delete-authority. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Bevittnad one-shot generation/key supervisor och signerad read-only observation

[#1926](https://github.com/dahlinrobert-lgtm/Skog/pull/1926) mergad `e4051938fa3a73b8a73143da9a1e17a17ae260b3`; PR [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555303388) job 155993276209: 682/682 + 10/10 arkivtopologi, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555303389) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555303460) success. Ny separat offline-fixture `scripts/lantmateriet_remote_anchor_generation_supervisor.py`: exakt signerad generation/key CAS admission under journal + retained witness före en synkron dispatch, signerad diagnostik efteråt. 395/395 lokalt (16 nya + 379 regression, 70.150 s; riktade 74/74), compile/YAML OK. Hosted CI för ny PR återstår. Ingen live Azure, riktiga data, credentials, produktion, schedule eller release/delete-authority. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Atomisk generationsbunden skrivnyckelrotation för syntetisk remote anchor CAS

[#1923](https://github.com/dahlinrobert-lgtm/Skog/pull/1923) mergad `af1bae26139de2f07e354bf328c7b57fba3dd560`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553890605) job 155988888023: 661/661 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553890569) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553890609) gröna. Ny separat offline-fixture `scripts/lantmateriet_remote_anchor_writer_rotation.py` med atomisk generation/key/head CAS, oberoende fencer och nytt nyckelinnehavsbevis. 379/379 lokala tester (21 nya, 358 regression; riktade 42/42), compile/YAML OK. Hosted CI för nya PR återstår. Ingen live Azure, riktiga fastighetsdata, produktionsintegration, credentials, scheman eller delete-/release-authority. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Atomisk tjänstesidig generation fencing för syntetisk anchor CAS

[#1921](https://github.com/dahlinrobert-lgtm/Skog/pull/1921) mergad `8e50d18fe7a545836841a4a9033ec0ec1199c5e8`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553093356) job 155986351020: 640/640 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553093325) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553093382) success. Explicit separat offline provider-fixture: generation, exact head CAS och signerad request/receipt replayhistorik under samma SQLite BEGIN IMMEDIATE/DELETE/FULL transaction; FENCE ökar generation exakt +1 utan att ändra head, CAS kräver exakt generation och predecessor. Alla receipts KEEP_HOLD, ingen release. 358/358 lokal regression (21 nya, 68.942 s), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Separat retained high-water-vittne för supervisor admission/outcome

[#1918](https://github.com/dahlinrobert-lgtm/Skog/pull/1918) mergad `4232602fdc8e7f37b7df839dd46ef00e5a93b3a8`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50552198243) job 155983570939: 621/621 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50552198171) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50552198209) success. Explicit offline WitnessedSupervisorJournal återanvänder befintliga SupervisorJournal och HeadAnchor, separat witness-path utanför supervisor-root, exact full signed journal prefix inklusive admission och outcome, anchor commit före journal commit; mismatch = HOLD, ingen catch-up eller återförsök. 337/337 lokal regression (19 nya, 77.582 s), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-20 – Beständig one-shot supervisor-admission och outcome med HOLD över omstart

[#1916](https://github.com/dahlinrobert-lgtm/Skog/pull/1916) mergad `e160d59808111c53fd9e96559a6b79ddeaa4f109`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50550780842) job 155979212809: 603/603 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50550780952) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50550780850) success. Ny explicit offline one-shot supervisor SQLite-ledger, durable ADMISSION före spawn, exakt signerad OUTCOME endast från samma invocation, ingen återstart/omkörning eller release. 318/318 lokal regression (18 nya, 71.379 s), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Hård direktprocessdeadline för syntetisk remote-anchor CAS med fortsatt HOLD

[#1912](https://github.com/dahlinrobert-lgtm/Skog/pull/1912) mergad `827a0e82ecb335bf853e995cb7151dca710964e7`; [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50549926981) job 155976517185: 588/588 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50549926917) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50549926898) success. Ny explicit offline one-shot direct-child CAS fixture, återanvänder durable client/service/HeadAnchor och befintlig terminate/kill/reap. 300/300 lokal regression (15 nya), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Separat signerad remote-anchor avstämningsgrind med bestående HOLD

[#1909](https://github.com/dahlinrobert-lgtm/Skog/pull/1909) mergad `9ddd3bb39f1386530f384e523d75d12359fad6e6`; [GeoPackage CI #235](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50548006414) job 155970521255: 569/569 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50548006503) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50548006419) success. Separat syntetisk signerad assessment intent, fjärde Ed25519-nyckel, exakt aktuell APPLIED receipt diagnostic och färsk oberoende observation av oförändrade journaler under tre exklusiva lokala flock. Append-only separat SQLite assessment ledger, durable nonce/request replay-guard, endast RECORD_VERIFIED_APPLIED_KEEP_HOLD. Ingen mutation av client/service/anchor, release, retry eller deletion. 285/285 lokal regression (19 nya), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Oberoende signerad read-only observation av remote-anchor UNKNOWN

[#1906](https://github.com/dahlinrobert-lgtm/Skog/pull/1906) mergad `5a1a018c77d8f61a67caa9ad711d5222411ae2d8`; [GeoPackage CI #234](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50547212752) job 155967979910: 551/551 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50547212742) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50547212775) success. Ny explicit offline read-only observation av exakt pending client request, service journal och anchor under tre exklusiva lokala flock; separat Ed25519 observer, scope/journal-IDs/request SHA/challenge nonce, max 30 s, signerad journalhistorik-digest och aktuell anchor. Alla klassifikationer HOLD, ingen release/deletion/dispatch. 266/266 lokal regression (18 nya), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Beständig syntetisk remote-anchor request/outcome-journal

[#1902](https://github.com/dahlinrobert-lgtm/Skog/pull/1902) mergad `8dc0640e81e3a41d65dd8b7e141c9c779bef1636`; [GeoPackage CI #233](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546419398) job 155965493492: 532/532 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546419440) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546419395) success. Explicit opt-in offline SQLite request/outcome journals för klient och service, signerad REQUEST före dispatch/provider action och RECEIPT efter verifierat resultat. Pending blockerar reopen/action; nonces och clock watermark återläses från append-only signerade records. 248/248 lokal regression (19 nya), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Autentiserat syntetiskt remote-anchor CAS byte-kontrakt

[#1899](https://github.com/dahlinrobert-lgtm/Skog/pull/1899) mergad `570ed8a531d4cf058d88036ac40d6427f7b6d55f`; [GeoPackage CI #231](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544948233) job 155960953047: 513/513 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544948221) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544948206) success. Separat offline signed byte-kontrakt för VERIFY/CAS mot befintlig lokalt durable HeadAnchor: separata Ed25519 requester/service nycklar, exact scope/issuer/audience, nonce/request SHA, capped canonical frames, fresh max 30 s, cooperative elapsed 2 s. En concurrent CAS-vinnare; osäkerhet, timeout, ogiltigt eller återspelat svar och konflikt ger sticky klient-HOLD utan retry. 229/229 lokal regression (19 nya), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Separat syntetisk high-water anchor för samordnad journalrollback

[#1896](https://github.com/dahlinrobert-lgtm/Skog/pull/1896) mergad `a00500d856e4bdf53c8c9c19b3252c3a37d334b8`; [GeoPackage CI #230](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544156490) job 155958440643: 500/500 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544156530) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544156502) success. Ny explicit opt-in offline lokal tredje anchor med separat identity och append-only bounded CAS av SHA-chain över hela witness-historiken inklusive signed RECOVER record. Anchor commit före witness commit; varje mismatch, saknad/äldre anchor, samordnad äldre eller same-revision divergent journal+witness och osäker anchor/witness split-commit blockerar. 210/210 lokal regression (13 nya), compile/YAML OK, hosted CI väntar. Ingen Azure, data, credentials, produktion, retention eller schedule ändrad. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Signerad lokal recovery av exakt icke-frisläppande journal-head

[#1894](https://github.com/dahlinrobert-lgtm/Skog/pull/1894) mergad `f890494d4ed9878d01fd060969244dfcdead829a`; [GeoPackage CI #229](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543243621), job 155955611174: 490/490 + 10/10 arkivtopologi; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543243633) och [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543243618) success. Ny offline-only opt-in recovery med separat Ed25519-nyckel, exakt pending före/efter head, exklusiva lokala witness/journal-lås, nytt observationstest vid dispatch och max 60 s signerad intent. Endast verifierad START/ADMIT efter commit kan bekräftas; övriga, även exakt BEFORE, kvarstår i HOLD. Ingen reader-release, pointerändring, deletion eller produktionsauktoritet. 197/197 lokala tester (10 nya), compile/YAML OK; full hosted CI väntar. Ingen Azure, data, credentials, retention, produktion eller scheman ändrade. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: lokal high-water witness

#1891 mergad, [476/476 GeoPackage + 10 arkivtopologi](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50542095160), UI/Snapshot success. Explicit opt-in separat trusted lokal SQLite witness, SHA-chain full reader journal + durable PREPARE före journal commit/CONFIRM efter. Äldre giltig journal, same-revision divergent history, äldre witness och faktisk split-commit processdöd ger HOLD/nekad reopen; ingen catch-up. 187/187 lokalt (14 nya); hosted CI väntar. Ingen skyddsgaranti mot samordnad rollback av båda, hostile code eller distribuerad Azure-fence. Ingen Azure/credentials/data/retention/produktion/schedule ändrad. Nästa separat signerad pending-witness reconciliation. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: separat signerad lokal orphan-disposition

#1889 mergad, [465/465 GeoPackage + 10 arkivtopologi](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541203157), UI/Snapshot success. Explicit opt-in reader-journal med separat signer, trusted direct-child confirmed reap + fixed shared marker, Linux flock och exact omedelbart föregående single-admission session. Append-only ORPHAN_ACK frigör endast exakt reader reservation, replay/expiry/stale/other reference/HOLD skydd kvar. 173/173 lokalt (11 nya), extra authority/legacy-test OK; hosted CI väntar. Ingen generell OS-/remote-attest, rollback-/replacement-/distributed fence eller delete authority. Ingen Azure/credentials/data/retention/produktion/schedule ändrad. Nästa journal-high-water witness/rollback detection. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: beständiga lokala läsarreservationer

#1886 mergad, [452/452 GeoPackage + 10 arkivtopologi](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50540307712), UI/Snapshot success. Explicit opt-in Linux SQLite reader-journal med append-only exact pin ADMIT före body-read, own-session RELEASE, exclusive cooperating flock, durable HOLD. Verklig processdöd före body/efter full bytes: orphan kvar efter reopen och två fake CAS, ingen TTL-release eller delete authority. 162/162 lokalt (13 nya); hosted CI väntar. Trusted local inode/fresh census, ingen rollback-/replacement-/distributed fence eller provider retention proof. Ingen Azure/credentials/data/retention/produktion/schedule ändrad. Nästa separat signerad orphan disposition. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: gemensam lokal fence

#1883 mergad, [440/440 GeoPackage + 10 arkivtopologi](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534383778), UI/Snapshot success. Ny trusted enprocess-fixture: exact reader-admission och lease under samma Lock som signerad fake CAS och retention census/recheck; två rotationer med pågående gammal läsning, reader release/ABA, pending/UNKNOWN och fel ger fail-closed HOLD. 149/149 lokalt (12 nya); hosted CI väntar. In-memory reader registry, ingen restart-/distributed fence, faktisk retention-/inventory-attest eller delete authority. Ingen Azure/credentials/data/retention/produktion/schedule ändrad. Nästa durable local lease journal/crash recovery. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: full-byte läsarresurser (offline)

#1880 mergad, [433/433 GeoPackage + 10 arkivtopologi](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50533921491), UI/Snapshot success. Ny syntetisk 1/2/4 cohort med existing version/response/read-budget/full-byte capture och exact active reader; sampled RSS-grind och deadline/confirmed cleanup. 136/136 + 1/1 lokalt; hosted CI väntar. 4-worker observerad samtidig RSS 549 175 296 byte i bred regression, inte fysisk RAM/peak/drift; generated range/QA fixture, ej verklig SDK-wire eller GPKG i denna kohort. Ingen Azure/credentials/data/retention/produktion/schedule ändrad. Nästa: local reader/activation/retention fence. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: versionsbevaring (offline)

#1876 mergad, [421/421 GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50532600069), UI/Snapshot success. Ny skrivskyddad exact-version kandidatplan för en kommun: active/predecessor/reader/staging/release/rollback/audit/backup/recovery skyddade; ofullständig census eller unresolved activation ger HOLD. Enbart gammal explicit retired orefererad paketversion kan föreslås; alla manifest behålls. Färsk recheck av census/revision/grace/kandidatset, aldrig delete-autorisation. 130/130 riktade lokala tester (12 nya); hosted CI väntar. Trusted synthetic input, ej verklig inventory, retention, distribuerad fence eller godkänd gallringsregel. Ingen förändring av Azure, data, rättigheter, produktion eller scheman. Se [rotationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: signerad lokal disposition

#1871 mergad, [409/409 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50530868950), UI/Snapshot success. Ny offline-only opt-in SQLite-fenced fixture med separat resolution-key, färsk full-byte target-observation, append-only signerat ACK_VERIFIED_TARGET och spärr mot försenad fake-dispatch. 118/118 lokalt, hosted CI väntar. Legacy, predecessor/absence/oklar evidens förblir HOLD. Ingen verklig remote-fencing/quiescence, ownerauth, rollback-proof ledger eller liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: skrivskyddad reconciliation

#1868 mergad, [397/397 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50530104377), UI/Snapshot success. Ny offline-only skrivskyddad observation av PENDING/UNKNOWN med reautentiserad originalrequest, exakt ledger-reservation, två pointer-observationer samt full-byte verifiering av pinnad målversion. 106/106 lokalt, hosted CI väntar. Observation bevisar varken kausal commit/noncommit eller ger release; HOLD kvar. Nästa separat signerad disposition och quiescence/fencing. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: signerad engångsaktivering

#1866 mergad, [385/385 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50529217436), UI/Snapshot success. Ny offline-only Ed25519-signerad exakt custody-intent och lokal beständig engångsreservation före första storage-read; pending/UNKNOWN spärrar nästa leverans för samma kommun/scope. 94/94 lokalt inklusive verkliga lokala processavbrott; hosted CI väntar. Ingen verklig ägarauth, rollback-proof ledger, liveaktivering eller retention. Nästa read-only reconciliation. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: versionsmedveten full-byte läsgrind

#1863 mergad, [373/373 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50515879978), UI/Snapshot success. Ny offline-only active reader: oberoende pointer SHA/ETag + exact version custody, full bytes efter QA/manifest/digest, ingen latest-fallback; påbörjad pinnad läsning kan slutföras vid rotation om historiska versioner finns kvar. 82/82 lokalt, 3 actual SDK/geometry-metoder väntar CI. Ingen liveaktivering. Auth/reconciliation, retention och sammanfogad resurs/deadline återstår. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: version-specifik SDK-wire-grind

#1858 mergad, [361/361 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50514831399), UI/Snapshot success. Ny offline-only exact versionid URL/response-version/ETag/range-grind och version-bound SHA receipt för paket/manifest; 73/73 lokalt, 6 actual SDK-wire-metoder väntar CI. Ingen mutable latest-fallback, full-byte downstream reader/retention/auth/unknown reconciliation återstår. Ingen liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: version-custody mellan QA och CAS

#1855 mergad, [347/347 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50513483990), UI/Snapshot success. CI-observerad parent+worker RSS 136 105 984/162 496 512/213 221 376 bytes för 1/2/4 arbetare. Ny offline-only custody-grind för scope/name/version-ID/ETag/SHA/bytes och exakt QA/manifest-pin i CAS-pointer; 67/67 lokalt, 2 nya verkliga syntetiska geometry QA-metoder väntar CI. Ingen latest-fallback. Retention/immutability, version-aware SDK/läsare och auth/reconciliation återstår. Ingen liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: samtidiga syntetiska paket och RSS

#1853 mergad, [338/338 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50512595172), UI/Snapshot success. Ny offline-only Linux cohort rehearsal, 1/2/4 distinkta 74 293 248-byte paket; observerad kombinerad parent+worker RSS 46 379 008/65 679 360/101 736 448 bytes. Blockerad worker avbruten, frisk receipt verifierat; 55/55 lokalt, full CI väntar. RSS-summa kan dubbelräkna delade sidor, endast sampled overlap, ej full lifecycle/cgroup/PSS eller Azure-driftkapacitet. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: separat worker-supervisor

#1849 mergad, [327/327 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50510785544), UI/Snapshot success. Ny offline-only spawn-supervisor över samma syntetiska läsbudget/response guard: deadline, terminate/kill och bekräftad exit innan godkänt receipt. 46/46 lokalt, blockerad read/close avbruten cirka 2 s, SIGTERM-ignore cirka 2,5 s; ingen process-träd-/OS-isolering eller faktisk SDK-blockering verifierad. Full CI väntar. Ingen liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: response envelope och tidsbudget

#1848 mergad, [313/313 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50509439741), UI/Snapshot success. Faktisk SDK-simulering 74 293 248 bytes via 72 anrop, Python peak 10 774 354 bytes. Ny offline-only response guard med begränsade headers/body, 64 KiB read, EOF och kooperativ monotonic deadline. 35/35 lokalt, fyra faktiska SDK-testmetoder väntar CI. Ingen hard-block cancellation/real parser/liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: streaming/läsbudget

#1846 mergad, [300/300 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50508193244), UI/Snapshot success. Ny offline-only läsbudget med 1 MiB range SHA-streaming, request/reserved-byte/range-retry-grind; 25/25 lokala core+budget, syntetiska 74 293 248 bytes via 72 anrop och Python peak 1 049 825 bytes. Fyra nya faktisk SDK-budgettester väntar CI. Ingen liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: faktisk SDK-wire-rehearsal

#1844 mergad, [290/290 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50507261360), UI/Snapshot success. Ny nätverksfri faktisk SDK-wire-suite (10 tester väntar CI); källkod på 12.31.1 visar intern GET-body retry-loop utöver pipeline options. Lokalt 16/16 core, compile/YAML OK. Ingen liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: isolerat SDK-kontrakt

#1841 mergad, [277/277 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50505613254), UI/Snapshot success. Ny offline-only SDK-kandidat med conditional GET, create/update CAS och explicita no-retry-parametrar; 13 nya fake/QA-kedjetestmetoder väntar CI. Lokalt 16/16 befintliga core-tests, compile/YAML OK. Ingen liveaktivering; faktisk SDK-wire/retry, custody och approval/reconciliation återstår. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: strikt versionsgrind

#1839 mergad, GeoPackage CI [261/261](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504857192) inklusive hela syntetiska QA/CAS-kedjan, Snapshot/UI och main push success. Ny separat strict opt-in med exact approved manifest/QA/package och predecessor SHA/ETag, en transport-write, unknown HOLD, 16/16 lokala fake-tester. Ingen Azure-adapter/liveaktivering kopplad; transport/approval/custody/reconciliation kvar. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Fastighetsrotation: syntetisk QA/publiceringskedja

#1837 mergad, GeoPackage CI [251/251](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504018593), Snapshot/UI och main push success. Ny test-only kedja med schemaenlig syntetisk GPKG/WKB, befintlig QA/import/CAS och shared fake; 1/1 lokalt strukturtest, nio fulla kedjetester väntar CI. Ingen liveaktivering. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md) för kvarvarande exact-approved-manifest/predecessor-gate.

## 2026-12-19 – Korrigerad Azure kommunpekar-evidens

Historisk syntetisk [ETag probe #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48642434768) återfunnen och loggverifierad: create/retry, CAS, stale ETag-avvisning, konkurrerande write bevarad och syntetisk pekare återställd. Tre syntetiska objekt, ingen aktiv verklig kommunversion. #1836 CI 244/244 GeoPackage, Snapshot/UI success. Grupp-1 live-evidens saknas fortsatt i avgränsad census. Ny offline QA-kandidat complete=false, sju lokala mocktester, ingen Azure/rotation/kundändring. Se [gemensam plan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md).

## 2026-12-19 – Avverknings- och fastighetsflöden i gemensam MVP-plan

[Repo-only avstämning](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md): 27-gruppers kommunrotation planerad, Boden grupp 1, Azure immutable version/CAS/komplett nationell release ej verifierad i ordinarie drift. Planerad nationell archive schedule dag 1/16; inventory #118 och faktiska [16-dec loggar](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49844495706) visar fail-closed 135117/135120 och tre olösta ID, ingen ny snapshot-PR, senaste kompletta 2-dec 133809 (privat Azure-analyskopia, servinggrind kvar). Utförd månadsserie Gräsmyr 10 km; nationell tidigare verifierad 12-dec ZIP-reserv är inte återkommande komplett nationell snapshot/aktiv Azure-kopia. PM-033-C partial. Inga nya källanrop, rättighets-/kund-/retention-/driftändringar.

## 2026-12-14 – Satellitdata 2.0: metadata mottagen, offlinevalidator staged

Projektägaren har levererat Satmosaik_2_0.zip (450980 byte, SHA-256 `6e6928cf1d920e0c057f1f5383dd818d234fd280bce35a617a9fce940723755d`). Lokal inventering av originalet visar 22 årsvisa CSV-textfiler 2004–2025, 3747 rader, 16 kolumner, samt ett inre mosaik2025.zip med årsvisa filer. WKID saknas för 434 rader 2005–2006; 2004 anger EPSG:2400, senare år EPSG:3006. Ingen CRS- eller tidszonsgissning. Indexluckor rapporteras från 1 till max, inte som bevis för saknade pixlar.

Ny offlinevalidator: `python scripts/validate_satmosaik_metadata.py /path/to/Satmosaik_2_0.zip`. Syntetiska tester: `python -m unittest discover -s tests -p test_validate_satmosaik_metadata.py`. Validatorn är staged, inte ännu körverifierad. Originalarkivet publiceras inte; metadataåterpubliceringens licensomfattning behöver kontrolleras. Nästa steg: kör tester och validator mot originalet, jämför rapport och dokumentera verifierat resultat innan datumtolkare. Ingen rasteråtkomst, Azure-write eller kundpublicering; separat pixelgodkännande kvarstår.

## 2026-12-14 – Satellitdata 2.0: CC0-besked och väntande datumindex

Skogsstyrelsens kundtjänst uppger i mejl återgivet av projektägaren att datasetet är CC0-licensierat av Lantmäteriet. ImageYear/ProductionDate-tolkningen bekräftas; Mission är endast övergripande datakälla. År/index-till-datum-textfil utlovad men ej mottagen; framtida datumband övervägs utan fast tid. 2026 års mosaik väntas sannolikt först 2027. Se [besked, licensomfattning och nästa steg](SATELLITDATA_CC0_DATE_MAPPING_2026-12-14.md). Detta uppdaterar tidigare väntande licens- och semantikstatus, inte teknisk åtkomst. Nästa steg: invänta filen, bevara original och hash, validera schema, täckning och datumsemantik offline. Pixelpilot kräver fortsatt separat uttryckligt godkännande. Ingen rasterhämtning, Azure-write, produktion eller kundpublicering; Copernicus-spåret oförändrat.

## 2026-12-13 – Sentinel V2 historisk kohort verifierad offline

[Run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49038364802) från main `2ae0c9969dc110bb1ec8b22750c7736f2e09e247` verifierades mot både jobblogg och arkivartefakt `16643912283`: fem ursprungliga polygoner, fem matchande SHA-256 för avverkningsgeometrier, fem bevarade historiska scenhashar och noll STAC-anrop. Nätverksisolerad Python-replay lyckades. V1-footprintavvikelsen är fortsatt **olöst**; historiska hashars existens bevisar inte aktuell scengeometris likhet. Nästa steg är syntetisk V2-sammanfogning, därefter separat granskning av skyddad lagring och autentiserad körningsproveniens före någon ny livepilot. Inga raster, Azure-skrivningar eller produktionslarm.

## 2026-12-12 – Sentinel pilot #12 och verifierad footprintdiagnostik

[Run #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49034754781) stoppade fail-closed vid positive_parity, polygon 1, reason known_scene_footprint_mismatch. Scen-ID-paritet passerade; minst en aktuell footprint-digest avvek från fryst digest. Ingen komplett rapport. [PR #1344](https://github.com/dahlinrobert-lgtm/Skog/pull/1344) mergad (de6e14a3a204b3908d6c758826c707cb20bc115b), Sentinel CI 49035296221 och Snapshot storage 49035296181 godkända. Ny sanerad footprintklassificering ändrar inte digestgrinden. Historisk rågeometri kan saknas; digest ensam bevisar inte geometrisk likhet. Nästa steg: ny manuell metadata-only pilot från main med confirm_metadata_only=true; granska footprint_class. Vid saknad historisk geometri utred verifierbar historisk källa innan normalisering. Inga raster, kundlarm eller Azure-skrivningar.

## 2026-12-12 – Sentinel geographic pilot #8 och verifierad diagnostikmerge

[Run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49033150916) stoppade fail-closed vid `positive_parity`, polygonindex 1, med ValueError. Arkiv/kohort och katalogkontrakt passerade; exakt underorsak och geografisk täckning är fortfarande okända. [PR #1342](https://github.com/dahlinrobert-lgtm/Skog/pull/1342) är mergad (c257ffeb0b092efd526354aaeb4b76334a47937d), med godkänd Sentinel offline-CI 49034543906 och Snapshot storage 49034543864. Kod och tester klassificerar positiva kontrollens fel med fasta sanerade reason-koder; ingen rå geometri, identifierare eller payload loggas. Inga fullständighetskrav har sänkts. PR #1339/#1340 ersattes på grund av samtidiga dokumentkonflikter.

Nästa steg: ny manuell Sentinel extended geographic metadata pilot från main med confirm_metadata_only=true; granska phase/reason/polygon_index vid fel, annars fullständiga mogna 42/90/180/360-dagarsfönster. Ingen rasterhämtning, produktionsmonitor, kundlarm eller Azure-skrivning.

## 2026-12-12 – Sentinel extended geographic #6: sanerad stegdiagnostik efter ValueError

[Manuell pilot #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49032506049) kördes efter merge av [PR #1334](https://github.com/dahlinrobert-lgtm/Skog/pull/1334) på main 297da959ddf71f97b89dc305f455100c77c90a91. GitHub-artefakten 16221532782 hämtades korrekt; alltså är föregående HTTP 401 åtgärdad i livekörningen. Geografisk Python-probe körde därefter cirka 102 sekunder och stoppade fail-closed med enbart `{"status":"failed_closed","error_type":"ValueError"}`. Ingen komplett geografisk rapport skapades eller laddades upp. Den exakta ValueError-grinden är **ännu inte identifierad**, och varken scenbrist eller lyckad GET/POST-paritet får hävdas.

På separat branch `fix/sentinel-geographic-sanitized-failure-stage` har read-only-koden instrumenterats med en strikt fast lista av sanerade steg: frozen_report, checked_cohort, catalogue_preflight, catalogue_contract, window_plan, positive_parity, segment_inventory, inventory_completeness, screen_windows, create_only_output. Vid fel skrivs endast status, ursprunglig undantagstyp, fast steglabel och i aktuella fempolygonsteg polygonindex 1–5. Ursprungliga undantagsmeddelanden, geometrier, URLs, request-/response-bodies, event-/scen-ID och stacktraces exponeras inte. Syntetiska säkerhetstester tillagda; **CI, merge och ny manuell körning återstår**. Ingen ändring av inventeringens sökfrågor, fullständighetsgrindar, tidsfönster, budgetar eller safe output-kontrakt. Ingen produktionsmonitor, pixelhämtning, larm, Azure- eller arkivskrivning.

**Nästa konkreta steg:** verifiera PR-CI och merga; starta därefter en **helt ny** manuell `Sentinel extended geographic metadata pilot` från `main` med `confirm_metadata_only=true`. Vid fel granskas sanerad `phase`/`error_type`/`polygon_index` och endast den identifierade grinden felsöks. Vid fullständig framgång granskas samma fem polygoners mogna 42/90/180/360-dagarsfönster utan att dra slutsats om verklig avverkning.

## 2026-12-12 – Nationell planerad avverkning: Azure reader-only census verifierad

[Benchmark #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49031900794) `completed/success` innebar läsning från privat Azure-analyskopia av snapshot `20261202T180727Z`, 133 809 objekt, verifierade SHA-256/manifest/restore. Aggregerad rapport: 8 ogiltiga geometrier, inga saknade eller dubbla objekt-ID. **`census_complete_benchmark_blocked` / `not_run`** betyder att spatial jämförelse inte genomförts. Koordinatintervall motsvarar sannolikt grader, medan serving-scriptets meterbaserade CRS-antagande inte är verifierat; granskning av exportens CRS är nödvändig. Se [benchmarkprotokoll](NATIONAL_HARVEST_AZURE_READER_BENCHMARK_20261212.md). Ingen ny källa, livehämtning eller Azure-skrivning.

## 2026-12-12 – Sentinel extended geographic #4: HTTP 401 före STAC, workflow-tokenfix föreslagen

[Manuell pilot #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49031993957) på main 805282b7ed07082a172de8f05599218d7989d38e misslyckades under hämtningen av den frysta originalartefakten 16221532782: `gh: Bad credentials (HTTP 401)`. Python-beroenden installerades; geografiskt probe-steg kördes inte och ingen resultatartefakt skapades. GitHub Actions-workflowet på main innehåller felaktigt escape-prefix `\` framför tre expressions (`github.token`, `github.repository`, `runner.temp`); samma hämtning i tidigare verifierat frozen CLI replay-workflow saknar dessa prefix. Separat gren `fix/sentinel-geographic-artifact-token-401` föreslår borttagning av exakt tre prefix och en regressionstest som spärrar dem. Inga STAC-anrop eller geodataanalys genomfördes i misslyckad körning. CI/merge och ny manuell metadata-only-körning återstår. Fail-closed och read-only-begränsningar oförändrade; ingen produktion, raster/asset, Azure eller kundpublicering. Nästa steg: verifiera CI, merga PR och starta en **ny** workflow_dispatch på main med `confirm_metadata_only=true`, granska artefaktens faktiska fullständighet och de mogna 42/90/180/360-dagarsfönstren innan slutsatser.

## 2026-12-12 – Sentinel: fryst CLI-replay verifierad, geografisk metadatautökning under test

PR #1330 mergad (a721e6bb4afc6c9797e9d9160ad8bdce43641fb8). Manuell [Sentinel frozen CLI replay #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49030906211) verifierades success: exakt originalartifakt #16221532782 och rapport-SHA256 `4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96`; reproducerade 71 par för 3 av 5 polygoner; create-only och ändrad-digest avvisades. Ny resultatartifakt [#16641256541](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49030906211/artifacts/16641256541) finns. Detta verifierar endast den gamla 14/42-dagarsrapporten, inte de längre fönstren eller faktisk avverkning.

Main-manifest `data/national/latest-manifest.json` kontrollerad: snapshot `20261202T180727Z`, källstate-SHA256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, identiskt med fryst rapport. Separat gren `feat/sentinel-geographic-window-inventory` tillför manuellt gated, read-only STAC Sentinel-2-metadatautökning. Fem ursprungliga polygoner måste återställas från verifierat arkiv med matchande snapshot, state-hash, event-ID och geometridigest innan nätanrop. Körning kräver aktuell CDSE STAC-värd, katalogpreflight med annonserad GET/POST, geografisk positiv GET/POST-kontroll för känd scen per polygon, uppdelning i högst 30 dagars segment, komplett paginering (högst 10 sidor/segment), totalt högst 200 logiska STAC-förfrågningar, täckning/moln/samma MGRS och analys av mogna före 14/30/60 respektive efter 42/90/180/360 dagar. Endast aggregerat resultat utan rågeometrier, event-ID eller STAC item-ID får skrivas create-only när hela inventeringen är klar. Fel och ofullständighet ska stoppa körningen; inga nollresultat från ofullständiga sökningar. Nya tester/CI och verklig geografisk körning är **inte verifierade ännu**. Nästa steg: granska CI och eventuella kontraktsfel, merga efter godkännande, starta manuell metadata-only-pilot och kontrollera komplett resultat innan pixelbeslut. Ingen raster-/assetnedladdning, produktionsmonitor, arkivändring, Azure-skrivning, larm eller kundpublicering.

## 2026-12-12 – Sentinel tidsfönster och fryst CLI-verifiering

PR #1327 mergad, CI 49030147421 och 49030147448 success. Före 14/30/60, efter 42/90/180/360 dagar; slutdagen måste ha passerat. Separat PR tillför manuellt gated read-only replay av artifact 16221532782, exakt JSON-digest, förväntade 71 par/3 polygoner, create-only och negativ digestkontroll. Live replay ännu ej körd. Nästa steg: verifiera replay, därefter geografisk GET/POST med segmentering och fullständighetsgrind. Ingen STAC, pixel, produktion eller molnändring.

## 2026-12-12 – Reproducerbar offline-screening för fryst fempolygonrapport

Separat PR tillför `scripts/analyze_sentinel_pair_screen.py`, syntetiskt regressionstest och offline-CI. CLI kräver exakt dokumenterad JSON SHA-256, komplett metadata-only rapport, snapshot 20261202T180727Z och fem event; output create-only, endast datum, molnmetadata, räknare och itemhashar. Samma kvalitetsgränser som tidigare, UTC-datum inom ursprungsfönster, strikt före/efter och samma MGRS. CI och körning av ny kod mot originalartifact återstår. Nästa steg: verifiera reproduktion av 71 kombinationer/3 polygoner, därefter separat geografisk GET/POST-kontroll och längre förefönster för polygon 1/4. Ingen ny STAC, pixel, produktion eller cloud-write.

## 2026-12-12 – Fem planerade polygoner: första offline-screening av Sentinel-2-par

Efter merge av PR #1319 analyserades tidigare verifierad [metadataartifact #16221532782](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095/artifacts/16221532782), JSON SHA256 `4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96`, snapshot `20261202T180727Z`. 232 Sentinel-2-poster, fem polygoner i rapportordning. Explorativ offline-screening: uppmätt footprint >=99.99%, scene cloud 0–20%, samma grid_code, strikt före/efter provisoriskt Inkomdatum+42 dagar (ankardagen utesluten). Före/efter/par per polygon: 0/11/0, 2/1/2, 3/3/9, 0/5/0, 13/9/60. Tre av fem har kandidatpar, totalt 71 kombinationer, inte 71 oberoende observationer. Ingen ny STAC-fråga eller pixelhämtning. Molnmetadata gäller scen, ankare är inte avverkningsdatum; ingen slutsats om faktisk förändring. Nästa steg: reproducerbar testad offline-paranalys och separat manuellt gated GET/POST-geografisk kontroll på samma frysta kohort, utvärdera längre föreperiod för polygon 1 och 4 utan att ändra ursprungsrapporten. Ingen produktionsmonitor, kundpublicering eller cloud-write; arkivpilot 8/9.

## 2026-12-12 – Sentinel historiska årskontroller #6 verifierade; nästa steg geografisk metadata för fem planerade polygoner

Efter merge av [PR #1318](https://github.com/dahlinrobert-lgtm/Skog/pull/1318) (main commit `dddc38da14a00914b63e147da1504f68a8bb123b`) genomfördes manuell [Sentinel STAC historical year controls #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49026936737): `completed/success`; offline-regressionstester **7/7**, live metadata-only **13/13** tillåtna Item Search inklusive känt ID-uppslag. [Verifierad artifact #16639775802](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49026936737/artifacts/16639775802), ZIP-SHA256 `f0cbd4a1c7e99e11be3c8be668ef75522da099449b88776f7c8a46267c2544b3`, JSON `status=complete`, `historical_anchor_year=2019`, `temporal_positive_control_status=matched`.

Den *retrospektiva utförda avverkningens* fönster ±90 dagar 2019, helåren **2018, 2019, 2020** och **juni 2024** gav vardera **GET 1/POST 1** i första sidan (HTTP 200 FeatureCollection och `has_next_link=true`); sökgränsen var `limit=1`, därför är dessa **inte totalantal**. Känd scen ±1 sekund gav GET 50/POST 50, båda med `next` och verifierad exakt referensmatch för scen-ID, datum och footprint. Alla sex frågevarianter var **utan geografiskt filter**: detta bekräftar historisk **katalogtillgång**, inte täckning i Sverige eller inom någon planerad avverkningspolygon och inte skogsförändring. Tidigare 2013-urval var före Sentinel-2-perioden och får inte tolkas som kataloglucka.

Säkerhetskontroller: inga assets, raster, quicklooks, pagination, redirects, råa event-ID/geometrier/request- eller response-bodies i artifact; inga arkiv-, Azure- eller kundskrivningar. Post-merge [Snapshot storage tests](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49026551762) och Customer UI tests lyckades. Dokumentation och detaljerad gränsdragning: [historisk årskontroll #6](SENTINEL_STAC_HISTORICAL_YEAR_CONTROLS_RESULT_2026-12-12.md).

**Nästa konkreta steg:** en **separat, manuellt gated, read-only fempolygonpilot för planerade avverkningsanmälningar** med källsnapshot, stabilt urval/ID-hashar, giltiga geometrier och kontrollerade före/efter-fönster. Validera GET/POST med spatialt filter och positiva tids-/geografikontroller; logga endast aggregerad/sanerad metadata, täckning, `has_next`, metodparitet och felorsaker. Ingen pixel-/asset-/rasterhämtning eller automatisk skogsförändringsklassificering förrän separat beslut. Regional monitor fortsatt stoppad, inga produktionslarm, första baslinjen får inte ge historiska larm, ofullständiga körningar får inte ge falska borttagningar; arkivpilot fortsatt 8/9.

## 2026-12-12 – Sentinel historical year controls #2 failed_closed: urval #6 är från 2013, korrigerings-PR

[Sentinel historical year controls #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49021476214) på mergad PR #1317 (merge 215a45a7e66c46ec69f1d4bc18033e57bddcecd6): offline-tester 5/5 success, livejobbet failure med `status=failed_closed`, exit 2 i diagnostiksteget. Inga results/artifact laddades upp. Feltypen utelämnades från stdout; därför kan det exakta undantaget **inte** verifieras ur den gamla loggen. Tidigare dokumenterad 12-polygonskohort ger dock **sample index 6 = 2013-08-05** och **index 9 = 2019-07-21**. `run_historical_year_controls` avvisar uttryckligen anchorår före 2016, innan STAC-preflight. Detta är en stark kodbaserad förklaring till `failed_closed`, inte evidens för CDSE-driftproblem. Den historiska 2013-kontrollens tidigare 0 träffar säger inget om Sentinel-2:s tillgängliga tidsperiod och absolut inget om skogsförändring.

På separat branch korrigeras manuellt workflow och CLI-default från urval 6 till **9 (2019)**. Fail-closed-grinden för för-Sentinel-2-år behålls. Vid ny failure dokumenteras endast sanerad feltyp; okänt requestantal rapporteras `null`, inte falskt 0. Sanerad report-artifact laddas upp även vid misslyckad körning efter säkerhetsvalidering. Två kompletterande regressionstester täcker 2013-avvisning före nätverk och CLI-default/failure. Se [granskningsunderlaget](SENTINEL_STAC_HISTORICAL_YEAR_CONTROLS_FAILURE_2026-12-12.md). **CI, merge och ny livekörning återstår.** Efter merge: starta ett helt nytt manuellt `Sentinel STAC historical year controls` på main med `confirm_metadata_only=true`, granska 2018/2019/2020, juni 2024 och known-acquisition innan fem planerade polygoners före/efter-metadata. Ingen pixelåtkomst/asset/raster, produktionsmonitor eller kundpublicering. Arkivpilot kvar 8/9.

## 2026-12-12 – Sentinel tidspositiv kontroll #2: juni 2024 och känd scen ger träffar, historiskt urval 0

PR [#1316](https://github.com/dahlinrobert-lgtm/Skog/pull/1316) mergad, merge commit 811d8cb4831024bf08f60bc48b9ef09e563fba14. [Temporal positive control #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49020438022): offline och live completed/success, granskad artifact 16635479166 SHA256 e9eebe318ce27ee5572d102214ee1dbd387712ec170ff7ce457242c9e7f74141. Sentinel-2 L2A, samma GET/POST utan spatialt filter: retrospektiv utförd-avverkning ±90 dagar 0/0 FeatureCollection, ingen next; juni 2024 1/1 med next; känd scens ±1 sekund 50/50 med next samt positivt känd-item-match i båda metoderna (exakt ID, acquisition-datum, footprint). Exakt ID lookup fungerade (1 item). Totalt 7/7 metadata-only Item Search, inga pixel-/asset-/raster-/quicklook-/pagination-/redirect-anrop eller arkiv-/Azure-/kundskrivningar. **Bevisar inte** att äldre bilder saknas, att ingen avverkning skett eller att planerade polygoner är verifierade. Orsaken till historiskt 0 är ännu okänd (datum/täckning/index).

På separat branch utvecklat ett bounded årsvis metadata-only test: ursprungligt ±90 d, föregående/ankarets/nästa kalenderår, juni 2024 samt känd scen; 13 Item Search inklusive ID-lookup, fyra/fem syntetiska tester samt manuellt gated workflow. [Metod och bevis](SENTINEL_STAC_HISTORICAL_YEAR_CONTROLS_2026-12-12.md). Fokuserade CI och faktisk live-diagnostik återstår. Nästa steg: granska PR/CI, merge, manuellt dispatcha `.github/workflows/sentinel-stac-historical-year-controls.yml` med `confirm_metadata_only=true`, läs artifact och avgör historiskt katalogläge före fempolygonanalys. Regional monitor förblir spärrad; ingen kund-/pixelfunktion. Nationell arkivpilot fortsatt 8/9.

## 2026-12-12 – Sentinel scope isolation #2 verifierad: 0 träffar redan utan geometri; tidskontroll-PR

PR #1315 mergad, merge commit 378759b84b14ca3ccd0977850f2e2d8dd3a3b0c3. Live [scope isolation #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49019670723) har båda jobben completed/success; nedladdad och granskad artifact 16636680401 SHA256 a0d92e2cd5cf3b860010dc6ba96cb689b021b9352ddc4011bf9b37c2b50d311e. GET/POST gav för alla tre filtervarianterna (endast datum, datum+bbox, datum+DP2m-intersects) HTTP 200 application/geo+json FeatureCollection **0 träffar**, inga rel=next, 6/6 Item Search. Det retrospektiva urvalet avser **utförd avverkning**, inte de fem planerade polygonerna. Tomt svar redan med endast datum gör ytterligare geometriförenkling olämplig som första felsökningsåtgärd. Ingen negativ skogs- eller scenbedömning kan dras. Säkerhet: metadata-only, inga assets/pixlar, arkiv-/Azure-skrivningar eller kundpubliceringar.

Ny separat PR inför sju-anrops metadata-only tidskontroll (exakt känd-item lookup, historiskt urvalsfönster, juni 2024 och den kända scenens acquisition ±1s med positiv intern itemkontroll), fyra offline-tester och manuellt workflow. Se [metod och rapport](SENTINEL_STAC_TEMPORAL_POSITIVE_CONTROL_2026-12-12.md). **Ny livekörning är ej gjord och CI återstår.** Efter godkänd merge: starta manuellt `.github/workflows/sentinel-stac-temporal-positive-control.yml` på main med `confirm_metadata_only=true`, granska artifactens GET/POST och matchningsstatus innan fortsatt fempolygonplanering. Regional produktion spärrad; ingen pixelanalys eller kundsignal; arkivpilot 8/9.

## 2026-12-12 – Sentinel geographic size series #28 granskad; scope-isolation föreslagen

Livekörning [Sentinel STAC geographic size series #28](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49018707990) slutfördes med båda jobben success. Artifact 16635342314, SHA-256 1785b19f10d03d8316923a560fdd5535a6f2b5f83235661fa3c2d3a624125272 verifierad via nedladdad rapport. Positiv ID-fri STAC-kontroll: GET och POST matched, vardera 11 features, referensitem/datetime/footprint matchar; inga rel=next. Ursprungsgeometri 704 koordinater: GET RemoteDisconnected, POST HTML/icke-JSON. 2 m Douglas–Peucker 104 koordinater: giltig FeatureCollection men 0 features, areaförändring −0,322542 %, symmetrisk differens 1,276425 %. 1 m precision-grid 680 koordinater: GET/POST icke-JSON, areaförändring +0,048317 %, symmetrisk differens 0,574446 %. Grova förenklingar 100/500/2000 m förlorar >50 % area; ej godkända. Rapportstatus complete betyder att 15 tester registrerades, inte att geografisk målkatalog är verifierad. Inga assets/raster/quicklook, inga arkiv/Azure-/kundskrivningar.

Separat PR tillför ett manuellt, bounded metadata-only workflow med 6 Item Search (GET/POST för datetime-only, WGS84 bbox, DP 2 m intersects med samma datum, limit=1), syntetiska tester och [metod/status](SENTINEL_STAC_SCOPE_ISOLATION_2026-12-12.md). **Detta sample är retrospektivt utförd-avverkning, inte de fem planerade polygonerna.** Inget testresultat får tolkas som no_imagery eller no_change. Nästa steg: CI, merge, explicit manuell workflow_dispatch confirm_metadata_only=true; granska artifact före fempolygonanalys. Arkivpilot kvar 8/9 och separat daterad jämförelse väntar. Regional monitor förblir spärrad; ingen pixel- eller produktionsintegration.

## 2026-12-12 – Arkivpilot 8/9 verifierad; Sentinel-frågan återupptagen

PR #1313 mergad (merge SHA be9b794a7835019647a23799756245e07b65e92b). Användarens lokala Python 3.12 Windows-test efter merge: 7/7 OK; Snapshot storage och Customer UI-granskningar rapporterades completed/success. Fristående nationell read-only-återställningskontroll från 2026-12-12: status verified, exit 0, 200,1616598 sek, 134807 planerade + 1385498 utförda referensrader, båda referenshashar matchade. Därmed arkivpilot 8/9; steg 9 kräver två olika daterade leveranser. Ingen ny fullskalig kontroll behövs.

Sentinel-2/Sentinel-1 kan ännu **inte** verifierat besvara om en planerad avverkningspolygon har fått observerad skogsförändring. Fem-event STAC metadata-only-körning #6 gav 488 items/451 acquisition-grupper med footprint-union 100 % för fem polygoner – inte pixlar. Senare geografiska GET/POST-försök hade HTML/transportproblem. PR #1274 har två finare geometrikandidater för metadata-only liveprov, men dokumenterat liveutfall saknas. Läs [docs/SENTINEL_PLANNED_HARVEST_NEXT_GATE_2026-12-12.md](SENTINEL_PLANNED_HARVEST_NEXT_GATE_2026-12-12.md). Nästa steg: manuellt starta `.github/workflows/sentinel-stac-geographic-size-series.yml` med `confirm_metadata_only=true`, granska hela sanerade artifacten. Utan verifierad geografisk paritet och fullständighet får vi inte tolka nollträff som frånvaro. Därefter före/efter-pairing på fem polygoner och separat uttryckligt beslut om eventuell pixelpilot. Ingen asset/raster/Azure/produktion/kundvisning och regional monitor fortsatt spärrad.

## 2026-12-12 – Fullskalig fristående restore verifierad; Windows-testfix

PR #1312 mergad. Användarens lokala read-only restore-audit: status verified, exit 0, 200.1616598 s, observation 2026-12-12T16:16:45.583958Z. Planerade 134807 rader, referens SHA256 `f7b71e3ceb3a025faa1828713fdb11e091b8fd544478a2280686e1c1aef94e41`; utförda 1385498 rader, referens `1629591b6c7b8da4014f57508ccc4f7f29ed9aecaede2b5aa615bc534f340cfb`. Båda matchar baslinjen; totalt 1520305 målrader. Syntetiska tester: 1 OK, 4 WinError 32 vid TEMP-städning. Testfixture stänger nu SQLite explicit med closing och transaktionscontext; kompletterande test för partial samt oförändrad/geometri/attribut/återkommande referens. Omtest återstår. Status 7/9, nästa steg efter merge: `python -m unittest discover -s tests -p "test_harvest_disk_restore.py" -v` (7 tester). Ingen omkörning av fullskalig audit behövs eftersom produktions-/auditkod är oförändrad. Därefter daterad jämförelse preliminärt 2026-12-26. Original bevaras, monitor spärrad; ej ZIP-byteåterställning.

## 2026-12-12 – Fullskalig noll-delta godkänd; separat restore-audit

Användarens Windows-körning efter PR #1311: status complete, samma observation 2026-12-12T16:16:45.583958Z som bas och mål. Planerade 134807 rader, 0 nya payloads, 10641408 byte; utförda 1385498 rader, 0 nya payloads, 109408256 byte. Referenshashar matchar dokumenterad baslinje. Totalt 120049664 byte. Lokal delta `skog-payload-delta-zero-20261212-201957-125` i TEMP; behåll baslinje och original. PR #1312 inför separat read-only logisk restore-audit utan mål-SQLite och fem syntetiska tester; CI och fullskalig separat verifiering återstår. Nästa steg: godkänd CI och merge, kör `python scripts/harvest_disk_restore.py --base-dir <baseline> --delta-dir <delta>` lokalt, därefter jämför två daterade leveranser (preliminärt 2026-12-26). Ingen ZIP-byteåterställning eller produktionsintegration; monitor fortsatt spärrad.

## 2026-12-12 – Första OneDrive-reserven av Skogsstyrelsens ZIP-leveranser verifierad

Lokal create-only-hämtning 2026-12-12T16:16:45.583958Z, katalog `Skogskoll/Skogsstyrelsen/harvest-backups/skogsstyrelsen-harvest-backup-20261212T161645Z/`. Båda officiella direkt-URL:erna under `https://geodpags.skogsstyrelsen.se/geodataport/data/` gav HTTP 200. Manifest `status=complete`, original ZIP bevarade, inga Azure-/databasskrivningar eller kundpublicering.

| ZIP | Byte | SHA-256 | Lager | Objekt |
|---|---:|---|---|---:|
| `sksAvverkAnm_gpkg.zip` | 72534184 | `584d4ea5d109fcd84d72032e19202c1e227b16c4f121c2543addcd072e5c5d22` | AvverkningsAnmalanYta | 134807 |
| `sksUtfordAvverk_gpkg.zip` | 2690834814 | `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5` | UtfordAvverkningYta | 1385498 |

Båda ZIP CRC och SQLite-integritetskontroller passerade; polygonlager EPSG:3006. OneDrive-listning visade rätt storlekar och manifest (5507 byte). Användaren laddade ned båda ZIP separat från OneDrive-webben och rapporterade PowerShell SizeMatch=True, HashMatch=True, Verified=True för båda; nedladdat manifest kontrollerat innehållsmässigt. Manifestets egen bytehash har inte jämförts. Connectorns råfilshämtning gav 403; verifieringen av ZIP bygger därför på användarens oberoende readback. Geografisk fullständighet och REST-paritet är inte bevisade. ZIP-reserven ersätter inte befintlig REST-historik. Detta avsnitt ersätter äldre statusuppgifter om ej hämtad backup.

**Nästa steg:** kontrollera aktuell OneDrive-kvot (tidigare 35/100 GB, ej aktuell mätning), planera manuell hämtning var 14:e dag med nästa observation 2026-12-26. Ingen schedule aktiverad. Bevara första originalbaslinjen. Utvärdera separat feature-delta/checkpoints med återanvändning av befintlig nationell full-/delta-arkitektur, stabila nycklar per lager, schema/CRS-kontroll, canonical hash och exakt återspelning. Frånvaro är observation, inte avverkning eller radering; partiella leveranser får aldrig ge borttagningar och första baslinjen får inte larma. Feature-delta återställer inte nödvändigtvis original-ZIP byte för byte; utvärdera separat förlustfri binär delta/deduplicering innan original kan ersättas. Mät faktisk deltastorlek på minst två daterade leveranser; inga original raderas. Separat read-only ZIP/REST-jämförelse ska beakta datum, scope, nycklar, CRS och fält; inga produktionsändringar eller Azure-skrivningar. Regional monitor förblir spärrad.

## 2026-12-12 – Monitor #794 avslutad med källtimeout; automatisk körning avstängd

Regional monitor [#794](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48995386332) startade oavsiktligt efter PR #1301 genom workflowets push-trigger på `scripts/**`. Historikrestore och derived notification history passerade (459 planned snapshots, 458 completed snapshots, 466 kända anmälningar, 164 aktuellt observerade, 8 134 härledda events). `scripts/monitor.py` misslyckades därefter med TCP/HTTPS ConnectTimeout mot `geodpags.skogsstyrelsen.se:443` efter 45 sekunder. Alla efterföljande steg hoppades över. Inga nya snapshots, historikpersistens eller snapshot-PR skapades; arbetskopian var endast på runnern. Inga timeout-/retry-ändringar gjordes.

PR [#1302](https://github.com/dahlinrobert-lgtm/Skog/pull/1302) är mergad. Push- och schedule-triggers är borttagna; workflowet kräver nu manuell `confirm_network_ready=true` (default false). Nätverksfelet är olöst och regional monitor fortsatt stoppad. Post-merge Customer UI tests passerade.

## 2026-12-12 – Regional monitor #794 startade automatiskt efter kod-PR

Regional forest-change monitoring validation [#794](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48995386332) startade automatiskt på push till main efter PR #1301, eftersom workflowet triggas av ändringar under `scripts/**`. Vid senaste kontroll var jobbet i återställning av historik; `scripts/monitor.py` hade ännu inte startat. Körningen behöver avbrytas manuellt om den fortfarande pågår och slutstatus granskas. Inga slutsatser om snapshot-/historikpåverkan dras innan run och artifacts är granskade.

Fix-branch `fix/disable-regional-monitor-auto-trigger-20261212` tar bort push- och schedule-triggers och inför manuell bekräftelse `confirm_network_ready=true`. Full monitor förblir spärrad tills nätverksfelet är isolerat. PR och post-merge-verifiering återstår.

## 2026-12-12 – Källstatus för de två nationella ZIP-leveranserna

Planerade anmälningar: `sksAvverkAnm_gpkg.zip` på `geodpags.skogsstyrelsen.se` är en kandidat från extern GIS-konfiguration. Lokal Windows Range-probe verifierade HTTP 206 och totalstorlek 72 534 184 byte, men läste endast en byte. Full ZIP, SHA-256, schema och paritet är ej verifierade.

Utförda avverkningar: officiell Skogsstyrelsen-feed-visare för `UtfordAvverk.xml` listar `sksUtfordAvverk_gpkg.zip` som nationell GeoPackage i EPSG:3006, uppdaterad 2026-11-05 22:43. Kandidat-URL är `https://geodpags.skogsstyrelsen.se/geodataport/data/sksUtfordAvverk_gpkg.zip`; filen är ej hämtad.

Källor: https://www.skogsstyrelsen.se/laddanergeodata och https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=UtfordAvverk.xml. Båda ZIP-vägarna använder samma host som REST. Ingen full backup finns ännu.

## 2026-12-12 – Lokal reservhämtare för nationella harvest-ZIP:ar tillagd

En separat implementation finns på branch `feat/local-harvest-zip-backup-20261212`:
- Python-verktyg för create-only full ZIP-hämtning till en angiven OneDrive-synkroniserad katalog.
- Read-only-inspektion av ZIP CRC, GeoPackage SQLite-integritet, feature-tabeller, antal, fältnamn, extent och EPSG:3006.
- SHA-256 för både ZIP och GeoPackage; manifest utan råa feature-ID:n, attribut eller geometrier.
- Offline-tester och separat runbook.

PR-CI och faktisk lokal körning återstår. Ingen backup finns ännu. Ingen schedule, Azure-write, REST-fallback eller produktionsändring ingår. Full regional monitor förblir stoppad.

## 2026-12-12 – Azure-reader-benchmark tillagd; kompletterande nedladdningslager under utredning

En separat manuell workflowfil har lagts till på branch `feat/azure-reader-national-harvest-benchmark-20261212`: `.github/workflows/national-harvest-azure-reader-serving-benchmark.yml`. Den använder den befintliga dedikerade OIDC-reader-identiteten, hämtar endast de tre blobbarna för snapshot `20261202T180727Z`, verifierar bytehash/manifest/restore-rapport och kör den befintliga fail-closed census/benchmarken. Inga Azure-skrivningar eller rådata-artifacts ingår. PR-CI och livekörning återstår; benchmarkgrinden är fortsatt stängd av åtta invaliditeter.

Skogsstyrelsens officiella nedladdningssida listar ZIP-leveranser, nationellt eller länsvis, för både *Avverkningsanmälda områden* och *Utförda avverkningar* (https://www.skogsstyrelsen.se/laddanergeodata; kontrollerad 2026-12-12). *Utförda avverkningar* är ett kompletterande lager och kan ge en kontrollsignal vid förändringar i anmälningslagret, men får inte likställas med en anmälan eller användas för att skriva om historiken. Skogsstyrelsens driftinformation 2026-12-09 beskriver att stormskador i vissa fall kan klassas som avverkade och därmed försvinna ur kartans anmälningslager trots att de finns i lagret Utförda avverkningar. Produktbeskrivningen för anmälningslagret anger EPSG:3006 och att den aktiva produkten är ett urval av giltiga, yngre än fem år och ej avverkade områden.

**Status:** officiella produktfamiljer och nedladdningsmöjlighet verifierade. Exakta direkta ZIP-URL:er, assetformat/schema, aktuell filstorlek, publiceringstid, rikstäckande täckning i en enskild fil och produktspecifika villkor har ännu inte verifierats. Ingen ZIP har hämtats. Ingen reservkopia skapad.

**Planerad backup:** först manuell nationell nedladdning av de relevanta ZIP:arna och create-only lagring med manifest, retrieval-tid, exakt URL, byteantal och SHA-256. Därefter utvärderas 1–3 veckors kadens. Anmälningslagret och utförda-avverkningar ska hållas som två separata observationstyper. Ingen full monitoromkörning eller ändring av timeout/retry görs.

## 2026-12-12 – Normaliseringsstudie genomförd; källdata bevarad och benchmark fortsatt spärrad

[Read-only normaliseringsstudie #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48991639513) avslutades `completed/success` på main commit `bc817a09f64fd2f84bf95257caba15c3e226eb1a`. Snapshot `20261202T180727Z` återställdes komplett: 133 809 poster, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`; Shapely 2.2.0.

Åtta invaliditeter normaliserades endast temporärt i minnet med `make_valid`: geometrityp ändrades för 2, polygon-/icke-polygonkomponentantal för 3, och 0 normaliserade geometrier innehöll icke-polygona komponenter. 72 syntetiska rå/normaliserade predikatjämförelser gav 0 avvikelser och 0 undantag; detta är inte en korrekthets-orakel. STRtree matchade full scan exakt för 9/9 syntetiska frågor. STRtree-bygge: cirka 74,4 ms; frågetider: cirka 0,06–21,3 ms.

Källarkiv och originalfeatures ändrades inte. Rapporten innehåller endast aggregerade mått, inga käll-ID:n, attribut, koordinater eller geometrier. CRS och metriska enheter verifierades inte (`crs_and_metric_units_verified=false`).

**Status:** serving-benchmarken är fortsatt blockerad. Ingen produktionsnormalisering, export, index-/partitioneringsstrategi eller kundvisning godkänns av denna studie. Nästa steg är separat read-only nätverksdiagnostik av Skogsstyrelsens DNS/TCP/TLS/REST/ZIP-åtkomst. Full regional monitor ska fortsatt hållas stoppad tills anslutningen är isolerad.

## 2026-12-12 – Read-only-diagnostik av nationella geometriavvikelser genomförd

[Diagnostikkörning #48990331397](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48990331397) avslutades `completed/success` på main commit `5b55efdf2f78ef1f6622ae93a4c895adb77b34a0`. Full restore av snapshot `20261202T180727Z` verifierades: 133 809 poster och canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. Samtliga jobbets steg passerade, inklusive 2 diagnostiktester.

Åtta invaliditeter: 6 self-intersections, 1 nested shell, 1 hole outside shell. Typer: 3 Polygon och 5 MultiPolygon. Endast aggregerad artifact publicerades, utan käll-ID:n, attribut, koordinater eller geometrier. Originalarkiv/features lämnades oförändrade; `make_valid` användes inte.

Korrekthetsgrinden i serving-benchmarken ska ligga kvar: felkategorier är inte bevis på semantiskt säker reparation. Benchmarkens full scan, STRtree och grid 10/25/50 km har därför ännu inte körts och inga prestandamått/partitioneringsval finns. Nästa steg är en separat, temporär och read-only normaliserings-/matchparitetsstudie. Ingen full regional monitoromkörning innan Skogsstyrelsens nätverksfel isolerats.
## 2026-12-12 – Nationell benchmark körd; geometriavvikelse blockerar indexjämförelse

[Benchmark #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48968453914) passerade workflowets tekniska steg och producerade aggregerad artifact. Census omfattar 133 809 features och 133 809 geometrier: 114 249 Polygon, 19 560 MultiPolygon, noll saknade/malformed/tomma geometrier, men 8 ogiltiga geometrier. Käll-ID:n var kompletta och unika (0 saknade, 0 dubbletter).

Faktiska fält inkluderar `Andamal`, `AnmaldHa`, `ArendeAr`, `ArendeStatus`, `AvvHa`, `AvvSasong`, `Avverktyp`, `Beteckn`, `Inkomdatum`, `Kommun`, `Kommunnr`, `Lan`, `Lannr`, `NatforHa`, `OBJECTID`, `SkogsodlHa` och `Skogstyp`. Arealfält kan ha integer/number/null. Rapporten innehåller endast aggregerade typ-/antaluppgifter.

Status `census_complete_benchmark_blocked`: full scan, STRtree och grid 10/25/50 km startade inte, eftersom korrekthetsgrinden fail-closed på åtta ogiltiga geometrier. Inga prestandasiffror eller matchparitet finns. Ingen partitioneringsstrategi vald. Nästa steg är read-only-diagnostik av de åtta geometrierna; bevara originalen och publicera inte deras ID:n, attribut eller koordinater. County partitioning är fortsatt obestämd eftersom auktoritativa länsgränser saknas i arkivet.

## 2026-12-12 – Regional monitoring #791: timeout till Skogsstyrelsen

[Regional monitoring #791](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48987843254) föll i `scripts/monitor.py` på HTTPS ConnectTimeout mot `geodpags.skogsstyrelsen.se:443` efter 45 sekunder. Historikåterställning och `notification_history.py` passerade. Därefter stoppades körningen innan övriga monitorsteg. Senast giltiga dataset bevarades; ingen tom snapshot publicerades. Tidigare liknande fel finns dokumenterade från 11 december. Grundorsak är inte fastställd. Ingen ny full monitoromkörning förrän read-only nätverksdiagnostik isolerat anslutningsfelet.

## 2026-12-12 – Read-only benchmark för serving-lager implementerad

En separat manuell benchmark-branch innehåller workflow, census-/benchmarkscript och tester. Workflowet återställer endast den hashverifierade nationella snapshoten till GitHub-runnerns temporära katalog och laddar endast upp aggregerad rapport (1 dags retention). Det jämför full scan, STRtree och SWEREF99-grid 10/25/50 km med identiska match-ID-mängder som korrekthetskrav. Rådata, attributvärden och geometrier publiceras inte i artifact.

Benchmarken är ännu inte körd mot full dataset; implementationen måste först passera PR-kontroller. Länsbaserad partitionering är tills vidare ej benchmarkbar utan auktoritativa länsgränspolygoner. Ingen Azure-/Supabase-resurs eller kundfunktion har ändrats.

---

## 2026-12-12 – Kontraktsförslag för nationellt serving-lager

PR #1290 är mergad. Ett designförslag har lagts till i [NATIONAL_HARVEST_SERVING_DATA_CONTRACT.md](NATIONAL_HARVEST_SERVING_DATA_CONTRACT.md). Föreslagen intern allowlist omfattar canonical källnyckel, ärendereferens, registreringsår, län/kommun, avverkningstyp/ändamål/skogstyp, inkomdatum, arealfält, status/säsongsklass och geometri. Källans faktiska property-key-namn måste verifieras med census mot den fullständigt återställda snapshoten; produktbeskrivningens och REST-lagrets stavning skiljer sig i vissa fält.

Kundprofilen är uttryckligen spärrad: inga fält eller exakta geometrier är godkända för kundsvar i detta kontrakt. Nästa tekniska steg är read-only census och benchmark av full scan, STRtree och gridpartitioner. Ingen runtime, serving-container, MI eller kundfunktion har skapats.

---

## 2026-12-12 – Liveinventering av Skogskolls tjänsteruntime och målbeslut för nationell läsning

PR [#1289](https://github.com/dahlinrobert-lgtm/Skog/pull/1289) är mergad. Den nationella Azure-analyskopian av snapshot `20261202T180727Z` är verifierad; ingen kundruntime läser den ännu.

Read-only inventering av GitHub main och enda anslutna Supabase-projektet `skogskoll-test` visar:
- Kundappen är statisk GitHub Pages HTML med Supabase Auth och publishable key. `watch_areas` hanteras genom RLS.
- Supabase har en aktiv Edge Function, `search-ortnamn`, version 1 med `verify_jwt=true`. Den är endast för Luleå-testindexet i privat Supabase Storage, inte för nationella avverkningsdata eller Azure.
- Den manuella `run-scan.mjs`-workern läser ArcGIS direkt och skriver via Supabase service-role/RPC. Den är inte schemalagd och använder inte Azure.
- Supabase-projektet är `ACTIVE_HEALTHY`, PostgreSQL 17.12 i `eu-west-1`; ingen separat produktionsmiljö finns i den anslutna projektlistan.
- Live radantal: watch_areas 0, source_observations 2, source_observation_history 3, snapshot_envelopes 4, poll_runs 4, scan_sessions 4. Ingen nationell payload är importerad i Supabase.

**Arkitekturbeslut:** använd inte Supabase Edge Function som Azure Managed Identity-runtime. Rekommenderad målbild är Azure Functions HTTP API med separat system-assigned Managed Identity, som endast får `Storage Blob Data Reader` på en ny privat curated serving-container. Supabase fortsätter hantera användaridentitet och kundens bevakningsområden; API:t validerar Supabase user JWT och läser området med användarens JWT/RLS. Råcontainern ska inte vara åtkomlig för kundruntime.

Ett separat curated serving-lager behövs eftersom råkopian är cirka 320 MB och innehåller källattribut/geometrier som inte ska exponeras direkt. Fältallowlist, versionsmanifest och spatial partitioneringsstrategi ska utformas och benchmarkas innan container eller runtime skapas.

**Säkerhetsavvikelse:** Supabase Security Advisor rapporterar kritiskt RLS-avstängning på `public.spatial_ref_sys`; `anon` och `authenticated` har SELECT/INSERT/UPDATE/DELETE. PR #875 har mergat migration 007 med RLS + read-only SELECT-policy, men den är inte live. Dokumenterad applicering misslyckades med `42501 must be owner of table spatial_ref_sys` eftersom tabellen ägs av `supabase_admin` som del av PostGIS-extensionen. Upprepa inte DDL via nuvarande postgres-anslutning; begär plattformsstödd lösning. Ingen SQL har körts i denna uppgift. Se `docs/SKOGSSIKT_SECURITY_REVIEW.md`.

Full evidens, målflöde, identitetsgränser och negativa tester: [NATIONAL_HARVEST_SERVICE_RUNTIME_INVENTORY.md](NATIONAL_HARVEST_SERVICE_RUNTIME_INVENTORY.md).

**Nästa konkreta steg:** utforma serving-datasetkontraktet (fältallowlist, manifest/version, geometri-/identifieringsnivå och spatial partitionering) och benchmarka det read-only mot befintlig analyskopia. Ingen Azure-/Supabase-resurs, policy, secret eller kundfunktion ska skapas innan kontraktet och dataskyddsgrinden är godkända.

---

## 2026-12-12 – Nationell avverkningsanalys verifierad i privat Azure

Manuellt workflow [Copy national harvest analysis export to Azure #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48963632766) avslutades `completed/success` på main commit `78a9d6831a40c8caa288261373387741ed05531d`.

- Offline restore var komplett: 133 809 poster, snapshot `20261202T180727Z`, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`; read-only och källarkivet oförändrat.
- Azure-destinationen innehöll exakt tre förväntade objekt. Upload hoppades över; dedikerad OIDC-reader gjorde full readback. Alla tre filer jämfördes byte-for-byte.
- Output `status=verified`, `record_count=133809`, JSON 319 998 857 byte, SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`, canonical SHA enligt ovan, `reader_identity_used=true`, `azure_writes=0`.

Kopia i privat Azure Blob Storage `stskogkolldata/skogsstyrelsen-national-harvest/analysis-exports/20261202T180727Z/`. Detta är en privat, daterad analyskopia av snapshot 2026-12-02, inte en ny källobservation, livefeed eller driftsatt tjänsteläsning. GitHub-arkivet `data/national/` förblir auktoritativt och OneDrive-kopian är separat reserv; ingen av dem ändrades av Azure-readbacken.

CC0-granskningen gäller licensgrinden. Dataskydd/indirekt identifiering och kundvisning är fortsatt separata bedömningar. Ingen kundpublicering eller monitorändring har skett.

---

## 2026-12-12 – Skogsstyrelsens avverkningsanmälningar: CC0-granskning och Azure-grind

Den officiella geodatavillkorssidan anger CC0 1.0 som standard för Skogsstyrelsens producerade geodata om inget annat anges (sidan senast uppdaterad 2026-12-10). Den specifika produktbeskrivningen för **Yttre gränser för avverkningsanmälda områden** (2025-03-26) och aktuell ArcGIS MapServer-metadata visar ingen produktspecifik licensavvikelse. Licensgrinden för privat Azure-kopiering, historiskt bevarande och kommersiell återanvändning bedöms därför som godkänd enligt CC0.

Produktens publicerade fältlista innehåller inga namn eller personnummer, men geometri och ärendebeteckning kan vara indirekt identifierande. Dataskydd/indirekt identifiering och kundvisning hålls därför separata. Produktens aktiva vy är begränsad till anmälningar yngre än fem år och inte avverkade; Skogskolls snapshots är egna daterade observationer, inte ett officiellt historiskt register.

Detaljer, källor och avgränsningar finns i [rights-and-restrictions-matrix.md](rights-and-restrictions-matrix.md). Den privata Azure-analyskopian är nu uppladdad och verifierad enligt statusavsnittet 2026-12-12 ovan. Den är en daterad analyskopia, inte en livefeed eller produktionsruntime. Ingen Git-historik eller originalfil har tagits bort.

---

## 2026-12-11 – Full nationell offlineåterställning verifierad; PR #1281 mergad

PR [#1281](https://github.com/dahlinrobert-lgtm/Skog/pull/1281) är mergad till main via commit [900ce3ec](https://github.com/dahlinrobert-lgtm/Skog/commit/900ce3ec46daf85f3214750ef9b8b711cc6d1096). Den faktiska end-to-end-körningen [National harvest archive read-only audit #48890411904](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48890411904) avslutades `completed/success` på head `653f1efebe353e75782f6fc338c8657803c541be` (inklusive mergad importfix från PR #1282).

Verifierad återställningsrapport från artifact [16578380303](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48890411904/artifacts/16578380303):
- `status=complete`
- `record_count=133809`
- `canonical_sha256=9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`
- source snapshot `20261202T180727Z`, captured `2026-12-02T18:07:27.261546Z`
- 5 snapshots (2 full, 3 delta)
- `read_only=true`, `source_archive_modified=false`, `azure_writes=0`, `network_requests=0`, `customer_publication=false`.

Auditrapporten i samma artifact anger `status=ok`, 5/5 giltiga snapshotfiler, manifestets gzip-byteantal/SHA-256 matchat och samma rekonstruerade postantal/hash. End-to-end-steget `Restore full national archive offline` och teststegen för archive audit samt offline restore passerade. Customer UI tests #1597 avslutades också `success`.

Artifacten innehåller endast auditrapporter och den kompakta återställningsrapporten (2 941 byte); den fullständiga JSON-exporten behölls temporärt under `RUNNER_TEMP` och laddades inte upp. Rapportens output_path var `/home/runner/work/_temp/national-harvest-restored.json`, som tillhörde den tillfälliga runnern.

**Bedömning:** återställningsförfarandet är nu verifierat mot samtliga faktiska arkivpayloads i GitHub-checkouten och manifestets head. Källdatan är fortfarande observationen från 2026-12-02; detta är en lyckad offlineåterställning, inte en ny livehämtning.

**Nästa konkreta steg:** besluta separat var en långlivad analyskopia ska lagras (lokal analyskatalog, OneDrive eller Azure) och kör därefter en kontrollerad export till just den destinationen. Ingen destination har skrivits till eller valts i denna PR. Originalarkivet i `data/national` ska fortsatt vara auktoritativt och orört.

---

## 2026-12-11 – Offlineåterställning: CLI-importfel i PR #1281 och korrigering

End-to-end-körningen [#48888927173](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48888927173) i PR [#1281](https://github.com/dahlinrobert-lgtm/Skog/pull/1281) nådde återställningssteget efter att arkivrevision, enhetstester och benchmark passerat. Direkt CLI-körning misslyckades dock eftersom Python satte sys.path[0] till scripts/, så paketimporten scripts.audit_national_archive inte hittades. Ingen full export skapades och återställningen är inte verifierad mot hela payloadkedjan ännu.

En separat fix-branch lägger till reporoten explicit i importvägen före interna paketimporter och ett subprocess-regressionstest som kör CLI-filen direkt. Testet kräver att importen fungerar och att en tom syntetisk arkivkatalog ger ett strukturerat failed_closed-JSON-resultat i stället för ett importfel. Inga produktionsdata, snapshots, Azure/OneDrive eller kundvisning ändras.

**Nästa steg:** kör PR-CI för importfixen; när den är grön, kör om end-to-end-steget och verifiera faktisk export med 133 809 poster och canonical SHA-256 9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325.

---

## 2026-12-11 – PR #1280 mergad; end-to-end-återställning planerad

PR [#1280](https://github.com/dahlinrobert-lgtm/Skog/pull/1280) är mergad via [0d7436a0](https://github.com/dahlinrobert-lgtm/Skog/commit/0d7436a0bbb1d0a1baab6eb7a7d2c3086b068d84). CI-körningen [#48888028265](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48888028265) passerade arkivrevisionstester, offlineåterställarens enhetstester och read-only-integritetsrevision av de faktiska arkivpayloads som finns i GitHub-checkouten.

En uppföljningsändring på branch `test/national-archive-real-restore-20261211` lägger till faktisk körning av `restore_national_archive.py` mot den kompletta arkivkedjan. Den skapar en temporär export i runnerns `RUNNER_TEMP`, kontrollerar att exporten skapats och att rapporten är komplett samt sparar enbart rapporten som artifact. Denna end-to-end-körning är ännu inte verifierad.

Senaste kompletta observationen är fortsatt snapshot `20261202T180727Z`, 133 809 poster. Ingen ny källhämtning har skett.

---

## 2026-12-11 – Offlineåterställning av nationellt planerade avverkningar

Ny separat återställare utvecklas på branch `feat/national-archive-offline-restore-20261211`. Den återanvänder den befintliga integritetsrevisionen och full-/deltakedjans återspelning. Den är offline/read-only mot källarkivet och skriver en full JSON-analyskopia endast till en uttryckligen angiven destination utanför `data/national`. Den skapar inte snapshots, larm eller kunddata. Implementationen är föremål för PR-CI; den är ännu inte verifierad mot faktiska arkivpayloads i denna arbetskörning.

Datagrund: manifestets senaste kompletta tillstånd är fortsatt snapshot `20261202T180727Z`, 133 809 poster. Detta är inte en ny observation från 2026-12-11. Se `docs/NATIONAL_ARCHIVE_OFFLINE_RESTORE.md`.

---

## 2026-12-11 – Skogsstyrelsen: ny runnerjämförelse #15 och lokal XML-feed verifierad

PR [#1278](https://github.com/dahlinrobert-lgtm/Skog/pull/1278) är mergad via [c5637a46](https://github.com/dahlinrobert-lgtm/Skog/commit/c5637a46f6cf4da496c28ca85518dceeab11906d). Den uppdaterade read-only-proben skiljer TCP-anslutning från TLS-handshake och kontrollerar även XML-feeden /geodataport/feeds/AvverkAnm.xml.

GitHub Actions [run #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48882306276):
- Ubuntu, cirka 21:47:03 UTC: egressreflektorer matched; system-DNS success; TCP failed; TLS failed; REST, ZIP Range och XML-feed failed.
- Windows, cirka 21:47:09 UTC: egressreflektorer matched; system-DNS success; TCP failed; TLS failed; REST, ZIP Range och XML-feed failed.
- Observerade egressadresser i respektive jobblogg var 20.42.9.230 (Ubuntu) och 172.179.6.2 (Windows). De är enskilda observationer och får inte behandlas som fasta allowlistintervall.
- Båda jobben validerade rapportens säkerhetsinvarianter och laddade upp varsin artifact. Jobbstatus success avser diagnostik/validering/uppladdning, inte lyckad källåtkomst.

Lokal Windows-rapport, checked_at_utc=2026-12-11T22:01:17Z: system-DNS, TCP, TLS, REST, ZIP Range och XML-feed lyckades. Lokal egress-adress utelämnas ur publikt underlag. Tidigare lokal kontroll kl. 21:22:19 UTC hade redan verifierat REST HTTP 200 och ZIP Range HTTP 206 (en byte läst).

**Bedömning:** resultatmönstret stärker en skillnad i nätverksväg/egress/filtrering mellan GitHub-hosted runners och lokal Windows. Det pekar inte ut ansvarig komponent. Jobbloggarnas sammanfattning visar DNS success men inte detaljerad resolveradress eller TCP-felkategori för #15; överdriv därför inte felklassificeringen.

Säkerhetsgränserna var uppfyllda: read-only, TLS-verifiering aktiv, ingen full ZIP, inga käll- eller response-payloads, XML-payloads, features/ObjectID:n, snapshots, databas-/Azure-skrivningar, kundpubliceringar eller aviseringar.

**Nästa steg:** använd den uppdaterade eskaleringsbegäran i docs/SKOGSSTYRELSEN_NETWORK_ACCESS_ESCALATION.md med Skogsstyrelsens drift-/nätverksägare. Begär loggkontroll vid de exakta UTC-tiderna och fråga efter faktisk observerad källadress och godkänd automatiserad åtkomstväg. Behåll produktionsmonitorn fail-closed; ingen produktionskod eller historik ändras av denna diagnostik. Avvakta Azure-resurser tills nätverksägarens återkoppling har bedömts.

---

## 2026-12-11 – Skogsstyrelsen: lokal egress verifierad; GitHub Actions timeoutar

Den manuella read-only-nätverksproben [#12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512) jämfördes med en ny lokal Windows-körning av samma uppdaterade probe. GitHub-jobbens tekniska success betyder att rapporterna validerades och laddades upp – inte att Skogsstyrelsens tjänst var åtkomlig från runners.

- GitHub Actions Ubuntu, 2026-12-11 20:45:30 UTC: två reflektorer rapporterade egress-IP `13.87.216.125`. DNS gav `193.183.24.47`; TLS gav `connect_or_handshake_timeout`; REST och ZIP Range gav `connect_timeout`.
- GitHub Actions Windows, 2026-12-11 20:45:31 UTC: två reflektorer rapporterade egress-IP `172.206.23.55`. Samma DNS-resultat; TLS gav `connect_or_handshake_timeout`; REST och ZIP Range gav `connect_timeout`.
- GitHub-artifacts: [Ubuntu 16566409185](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512/artifacts/16566409185), [Windows 16568385413](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512/artifacts/16568385413).
- Lokal Windows, 2026-12-11 21:22:19 UTC: ipify och Amazon checkip gav samma egress-resultat (`matched`). Den publika adressen utelämnas ur det publika repot eftersom den identifierar användarens nätverksanslutning. System-DNS, Cloudflare DoH och Google DoH gav alla `193.183.24.47`; TLS 1.2 lyckades; REST gav HTTP 200 med JSON-signatur; ZIP Range gav HTTP 206 och `bytes 0-0/72534184`. Endast en ZIP-byte lästes.
- Den lokala körningen var read-only: ingen hel ZIP hämtades, inga källfeatures/ObjectID:n sparades och inga snapshots, databas-/Azure-skrivningar, kundpubliceringar eller aviseringar utfördes. TLS-verifiering var aktiverad.

Tolkning: den lokala Windows-miljön nådde tjänsten medan både GitHub-hosted Ubuntu och Windows timeoutade mot samma DNS-adress. Detta stärker hypotesen om en skillnad i nätverksväg eller filtrering för GitHub-hosted runners, men fastställer inte var blockeringen sker. Egress-observationerna är ögonblicksbilder och bevisar inte fasta eller officiella adressintervall. ZIP Range-svaret bekräftar inte GeoPackage-validitet eller REST/ZIP-paritet.

**Nästa steg:** skicka den uppdaterade sakliga förfrågan i `docs/SKOGSSTYRELSEN_NETWORK_ACCESS_ESCALATION.md` till Skogsstyrelsens drift-/nätverksägare. Be dem granska loggarna för GitHub-källadresserna och jämföra med en fungerande lokal anslutning vid angivna tider, samt klargöra om GitHub-hosted runnertrafik filtreras och vilken officiell åtkomstväg som gäller. Den lokala egress-adressen finns inte i det publika underlaget. Gör ingen allowliständring utifrån enstaka observationer.

Produktionsmonitorn ska fortsatt vara oförändrad och fail-closed. Ingen ny monitoromkörning, timeout-/retryändring, endpointändring, ZIP-fallback, snapshot-/arkivskrivning eller kundpublicering har gjorts. Ny GitHub-livekontroll väntar tills nätverksägaren har granskat frågan och vi har en verifierad hypotes att pröva.
---

## 2026-12-11 – Skogsstyrelsen egress-IP-diagnostik PR #1270 mergad och runnerjämförelse PR #1271

PR [#1270](https://github.com/dahlinrobert-lgtm/Skog/pull/1270) är mergad. Den manuella read-only-proben observerar publik egress via två reflektortjänster (ipify och Amazon checkip), läser högst 256 bytes per reflektorsvar och sparar endast validerad IP/status. Två lika adresser ger `matched`; ett ensamt svar ger `partial`; olika adresser ger `provider_mismatch`. Partiella eller motstridiga svar är inkonklusiva och får inte användas som allowlistbeslut.

PR [#1271](https://github.com/dahlinrobert-lgtm/Skog/pull/1271) är mergad till `main` via [`9a65defe29f872736390facdf2c8d0c238166285`](https://github.com/dahlinrobert-lgtm/Skog/commit/9a65defe29f872736390facdf2c8d0c238166285). Det manuella workflowet `skogsstyrelsen-network-reachability.yml` kör nu samma probe parallellt på `ubuntu-latest` och `windows-latest`, med separata miljöetiketter och sanerade artifacts. Offline-tester körs först; live-jobben körs endast efter manuell dispatch med `confirm_read_only=true`.

**Livejämförelsen efter merge är ännu inte utförd/verifierad.** GitHub Actions-anslutningen som används för repository-läsning och PR-ändringar kan inte starta `workflow_dispatch`. En behörig användare behöver öppna [workflowet](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/skogsstyrelsen-network-reachability.yml), välja **Run workflow**, välja `main` och bekräfta `confirm_read_only=true`. Körningen ska ge två separata artifacts: `skogsstyrelsen-network-reachability-ubuntu` och `skogsstyrelsen-network-reachability-windows`. Granska egress-IP, DNS, TLS, REST och ZIP Range separat; workflowets gröna status är inte i sig bevis på källåtkomst.

Tidigare oberoende observation kvarstår: Windows PowerShell 5.1 nådde REST (HTTP 200) och ZIP Range (HTTP 206, endast en byte läst), medan tidigare GitHub Ubuntu-runner timeoutade mot samma värd/IP. Det nya Windows-hosted-runner-resultatet är ännu okänt och får inte förutsättas motsvara lokal Windows.

**Nästa konkreta steg:** kör den manuella Ubuntu/Windows-jämförelsen och granska båda artifacts. Därefter fortsätter Azure-spåret i det separata kontrollrepot; ingen produktionsmonitor, endpoint, timeout/retry, ZIP-fallback, snapshot, arkiv eller kundvisning har ändrats.

---
---

## 2026-12-11 – Skogsstyrelsen reachability: Windows fungerar, GitHub Actions timeoutar

Samma read-only-script `scripts/probe_skogsstyrelsen_network_reachability.py` kördes först från GitHub Actions och därefter från användarens Windows PowerShell 5.1-miljö. Båda körningarna använde samma värd `geodpags.skogsstyrelsen.se` och gav samma DNS-resultat/IP, men olika anslutningsresultat.

- GitHub Actions [nätverksprobe #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48861086219), kontrollerad `2026-12-11T19:44:07Z`: system-DNS, Cloudflare DoH och Google DoH lyckades och gav `193.183.24.47`. TCP/TLS-försöket mot IP-adressen fick `connect_or_handshake_timeout`; REST metadata och ZIP Range fick `connect_timeout`. Artifact [16562224051](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48861086219/artifacts/16562224051), SHA-256 `8dc1a2030309b0cc0db468fee35f307093cdd4e419e7bffa4639f3981fc0e759`.
- Windows PowerShell 5.1, etikett `windows-local`, kontrollerad `2026-12-11T19:46:54Z`: system-DNS och båda DoH-resolverna lyckades och gav samma `193.183.24.47`. TLS lyckades med TLS 1.2; REST metadata gav HTTP 200 (`text/plain; charset=UTF-8`, 4 785 byte, JSON-objektsignatur); ZIP Range gav HTTP 206 (`Content-Range: bytes 0-0/72454103`, `application/x-zip-compressed`). ZIP-proben läste endast en byte; ZIP-filen laddades inte ned. Certifikatets SHA-256 på Windows: `fef88afbade6f1e3a97241dbd811b6f653c0376dbfa62f7fe83d6bec6f911474`.
- Säkerhetsinvarianter i Windowsrapporten: read-only; inga response bodies/källpayloads sparade, ingen full ZIP hämtad, inga features/ObjectID:n/snapshots/databas-/Azure-skrivningar, kundpubliceringar eller aviseringar. TLS-verifiering var aktiverad.

**Tolkning:** DNS och mål-IP är lika, men Windows når TLS/HTTP medan GitHub Actions inte kan etablera TCP/TLS och får anslutningstimeout. Detta är stark evidens för att problemet är specifikt för GitHub Actions nätverksväg/åtkomst (t.ex. egress, routing eller filtrering) snarare än ett generellt DNS-fel eller ett generellt tjänsteavbrott. Det fastställer inte vilken part eller nätverkskomponent som orsakar skillnaden. Windows-körningen verifierar inte ZIP-innehåll, GeoPackage-validitet eller REST/ZIP-paritet; endast en byte från ZIP hämtades.

**Nästa konkreta steg:** behåll produktionsmonitorn fail-closed och oförändrad. Undersök GitHub-runnerns utgående nätverksväg/åtkomst och om Skogsstyrelsens drift-/nätverksägare filtrerar eller begränsar trafik från GitHub Actions egress. Om ytterligare jämförelse behövs, kör samma probe från ett andra oberoende nät (t.ex. mobil hotspot eller separat Azure-miljö) och jämför. Ändra inte endpoint, timeout/retry eller aktivera ZIP-fallback. När åtkomst från GitHub kan verifieras separat kan en avgränsad read-only ZIP-hämtning och därefter filhash/CRC/GeoPackage-/fält-/objektparitetskontroll planeras; detta är ännu inte utfört.

---

## 2026-12-11 – Skogsstyrelsen nätverksprobe PR #1267 mergad; regional monitor #783 fortsatt blockerad

PR [#1267](https://github.com/dahlinrobert-lgtm/Skog/pull/1267) är mergad till `main` via [`dece54f7fdc4e0002ed703f9ddc9e1c1a7708fd7`](https://github.com/dahlinrobert-lgtm/Skog/commit/dece54f7fdc4e0002ed703f9ddc9e1c1a7708fd7). Den tillför `.github/workflows/skogsstyrelsen-network-reachability.yml`, ett manuellt `workflow_dispatch`-workflow med obligatorisk `confirm_read_only=true`. Workflowet kör först befintliga offline unit tests. Live-jobbet körs endast vid manuell dispatch och uttrycklig bekräftelse; rapporten valideras för read-only-invarianter och laddas upp som sanerad artifact med 14 dagars retention. Workflowet är aktivt på GitHub.

PR-kontrollerna på PR #1267: `offline-tests` avslutades `success`; `live-probe` hoppades över, vilket är avsiktligt för pull-request-event. Detta verifierar inte live-nätverksanslutningen. Ingen produktionsmonitor, endpoint, timeout/retry, datainsamling, snapshot-/arkivhistorik eller kundpublicering ändrades.

Regional forest-change monitoring validation [#783](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48859743778) avslutades `completed/failure`. Jobbet `monitor` misslyckades i `scripts/monitor.py` med `ConnectTimeoutError` efter 45 sekunder mot `geodpags.skogsstyrelsen.se:443`, ArcGIS Query-endpointen `Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0/query`. Före felet lyckades historikåterställningen: 52 filer kopierades; 445 completed-delta/458 snapshots och 444 planned-delta/459 snapshots återställdes. Deriverad notifikationshistorik byggdes lokalt från 459 lyckade snapshots (466 kända notifikationer; 164 för närvarande observerade). Efter monitorfelet hoppades webbdataset, snapshots, register, analys, eventbundle, historikpersistens och snapshot-PR över. Körningen innehåller därför ingen ny fullständig källobservation; den får inte användas för att dra slutsatser om borttagningar eller förändrad källtäckning.

**Nästa konkreta steg:** starta det nya manuella workflowet [Skogsstyrelsen network reachability diagnostic](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/skogsstyrelsen-network-reachability.yml) med `confirm_read_only=true`. Granska den sanerade artifacten för system-DNS, DNS-over-HTTPS, TCP/TLS och HTTP-status separat för REST/ZIP. Kör därefter samma probe från en oberoende Windows-/lokal nätverksmiljö och jämför. Proben ska inte användas som bevis för dataparitet eller som skäl att aktivera ZIP-fallback. Behåll produktionsmonitorn fail-closed och ändra inte timeout/retry innan diagnosen ger belägg.

---

## 2026-12-11 – Skogsstyrelsen ZIP/REST-körning #2

Workflow [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48834593248) avslutades `completed/success`; offline-tester och livejobbets artifact-/säkerhetsvalidering passerade. Den sanerade artifacten [16551325872](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48834593248/artifacts/16551325872) visar däremot `status=partial`: REST `failed`, ZIP `failed`, båda med `connection_or_read_timeout`; jämförelsen är `inconclusive`.

REST- och ZIP-kandidaten använder samma `geodpags.skogsstyrelsen.se`-värd. ZIP kunde inte laddas ned. Ingen filhash, CRC, GeoPackage-struktur, fältparitet eller ObjectID-paritet är verifierad. Workflowets gröna slutsats avser att diagnostiken och säkerhetsvalideringen kördes utan fel, inte att datakällorna är tillgängliga eller likvärdiga.

Säkerhetsinvarianter verifierades: ingen beständig ZIP, inga råa ID:n/attribut/geometrier, inga snapshot-/arkiv-/databas-/Azure-skrivningar, kundpubliceringar eller aviseringar.

**Status:** Skogsstyrelsens två testade leveransvägar går inte att nå från GitHub-runnern i denna körning. Det bevisar inte tjänstens generella driftstatus eller exakt felorsak. Ändra inte endpoint, timeout, retry eller produktionsinsamling. Nästa steg är en avgränsad read-only DNS/TLS/HTTP-diagnostik och jämförelse från en oberoende nätverksmiljö.

---

## 2026-12-11 – Sentinel PR #1261 mergad: post-merge-kontroller

PR [#1261](https://github.com/dahlinrobert-lgtm/Skog/pull/1261) är mergad till `main` via merge-commit [`6cb26b5ffa71381d4477d6147d35eb81082a0408`](https://github.com/dahlinrobert-lgtm/Skog/commit/6cb26b5ffa71381d4477d6147d35eb81082a0408). Den ID-fria positiva kontrollen använder `limit=50`, verifierar lokalt referens-ID/datetime/footprint och markerar trunkerade utfall som inkonklusiva utan pagination. Lokal kalibrering jämför Douglas–Peucker 0,1–50 m med precision-grid-reduktion 0,01–1 m i EPSG:6933. Kandidatgeometrierna skickas inte till STAC.

Post-merge:
- Customer UI tests [#1557](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808274): `completed/success`.
- Snapshot storage tests [#1120](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808341): `completed/success`.
- Regional forest-change monitoring validation [#781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808173): `completed/failure`. Jobbet `monitor` misslyckades vid Skogsstyrelsens ArcGIS-fråga med `ConnectTimeoutError` efter 45 sekunder till `geodpags.skogsstyrelsen.se`, endpoint `GeodataportalVisaAvverkningsanmalan/MapServer/0/query`. Felet är inte belagt som orsakat av Sentinel-PR:n; den externa/nätverksmässiga grundorsaken är inte fastställd.

Regional körning #781 återställde historiken (52 filer; 445 completed-delta/458 snapshots och 444 planned-delta/459 snapshots), men monitorsteget föll innan data byggdes. Efterföljande webbdata-, snapshot-, register-, analys- och persistenssteg hoppades över. Inga borttagningar eller nya källhändelser får härledas ur körningen. Ingen ny historik- eller kundskrivning gjordes efter felet.

Senaste uppföljning 2026-12-11:
- PR #1262 är mergad i `main` via `04d44e061f595e1f3f4124d5f922306c1723c100`.
- Sentinel STAC geographic size series [#26](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48830337677): `completed/success`. ID-fri positiv kontroll matchade referensitemet i både GET och POST; den stora händelsepolygonen fungerar fortfarande inte tillförlitligt. Se `docs/SKOGSKOLL_DATA_OVERVIEW.md` och den kommande read-only-källutredningen.
- Regional monitor [#781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808173), attempt 2: `completed/failure`, samma 45 s `ConnectTimeoutError` mot Skogsstyrelsens Query-endpoint. Historikåterställning lyckades; monitor-, snapshot-, register-, analys-, persistens- och PR-steg stoppades/skipades. Inga borttagningar får härledas.
- ZIP-kandidatens URL och schema är ännu inte verifierade; den är under separat read-only-paritetsdiagnostik. Produktionskälla, historik och kundflöden är oförändrade.

Nästa steg: slutför PR:n för read-only ZIP/REST-paritet, kör endast dess manuella diagnostik efter merge och granska artifacten. Håll produktionsmonitorn fail-closed; ingen timeout-/retry- eller endpointändring innan käll-/nätverksorsaken är bättre avgränsad.

## 2026-12-11 – Sentinel geografisk kontroll och förenklingskalibrering: PR #1261 mergad

PR [#1261](https://github.com/dahlinrobert-lgtm/Skog/pull/1261) är mergad till `main` via merge-commit [`6cb26b5ffa71381d4477d6147d35eb81082a0408`](https://github.com/dahlinrobert-lgtm/Skog/commit/6cb26b5ffa71381d4477d6147d35eb81082a0408). Den ID-fria positiva kontrollen använder `limit=50` och klassificerar frånvaro med `rel=next` som inkonklusiv; ingen pagination görs. Rapporten verifierar referensitemets ID, acquisition datetime och footprint.

PR:n lägger till lokal Douglas–Peucker-kalibrering med toleranser 0,1–50 m samt precision-grid-reduktion (`shapely.set_precision`) vid 0,01–1 m. Båda rapporterar areal-/formavvikelse utan STAC-anrop. Befintliga livefrågor och 11-anropsbudget bevaras. Ingen ny livekörning eller produktionsändring är gjord. Metadata-only och övriga säkerhetsgränser är oförändrade.

Post-merge Customer UI tests [#1557](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808274) är `completed/success`. Snapshot storage tests [#1120](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808341) och Regional forest-change monitoring validation [#781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808173) pågår.

## 2026-12-11 – Sentinel live metadata-only-diagnostik #12: status

Manuell [körning #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48817361875) avslutades `completed/success`, och artifact [16539627184](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48817361875/artifacts/16539627184) granskades. ID-lookup passerade, men ID-fri geografisk positiv kontroll kunde inte verifiera referensitemet i varken GET eller POST. Originalgeometrins GET misslyckades med transportavbrott; POST gav HTTP 200 HTML i stället för GeoJSON. Förenklingar 100/500/2 000 m gav giltiga tomma FeatureCollections via båda metoderna. Arealförlusten var 50,35 % vid 100 m och 76,50 % vid 500/2 000 m. Därmed är geografisk kontroll och nuvarande förenklingstoleranser inte godkända för arealkänslig användning. Metadata-only-gränsen höll (11/11 försök; noll asset/raster/quicklook/pagination/redirect; inga persistade rådata, arkiv-, Azure- eller kundskrivningar). Ingen produktionsändring eller grundorsak fastställd. Nästa steg är avgränsad diagnostik av referensmatchning och geometriförenkling, utan fallback eller produktionsintegration.

## 2026-12-11 – PR #1257 post-merge-kontroller och regional monitor-timeout

- Dokumentations-PR [#1258](https://github.com/dahlinrobert-lgtm/Skog/pull/1258) är mergad via `12a8453259562b6c02fa79d4daf17c574d084e8d`.
- Post-merge Snapshot storage tests [#1106](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48815196983) och Customer UI tests [#1538](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48815196978) avslutades `completed/success` på PR #1257:s merge-commit `2228eff222549209dcc578f20130e60619c8268d`.
- Regional forest-change monitoring validation [#780](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48815197130) avslutades `completed/failure`. Endast jobbet `monitor` fallerade: `python scripts/monitor.py` fick `ConnectTimeoutError` efter 45 sekunder vid HTTPS-anslutning till Skogsstyrelsens ArcGIS-värd `geodpags.skogsstyrelsen.se`, endpointen för `GeodataportalVisaAvverkningsanmalan/MapServer/0/query`. Felet uppstod innan monitorresultat kunde byggas.
- Historikåterställningen före felet lyckades: 52 snapshotfiler kopierades; 445 completed-delta och 444 planned-delta återställdes (458 respektive 459 snapshotposter). Härledd notifikationshistorik byggdes i runnerns arbetsyta. Monitorjobbet stoppades därefter; webbdataset, nya snapshots, analys, historikpersistens och snapshot-PR hoppades över. Inga nya källresultat eller borttagningar får härledas från denna ofullständiga körning.
- Felet är förenligt med ett tillfälligt eller externt anslutningsproblem, men orsaken är inte fastställd. Ingen ändring av timeout/retry eller datakällskonfiguration har gjorts. Sentinel PR #1257:s CI och de två övriga post-merge-kontrollerna är gröna; monitorfelet är separat och det finns inget belägg för att Sentinel-ändringen orsakade det.
- **Nästa steg:** genomför en avgränsad, kontrollerad omkörning av regional monitor efter separat beslut. Vid upprepat timeoutfel, utred källans tillgänglighet och nätverksväg innan eventuell retry-/timeout-ändring. Bevara historik och fail-closed-beteende; ofullständig körning får inte skapa falska borttagningar.
- Sentinel live metadata-only-diagnostik för PR #1257 återstår fortfarande och ska köras separat med `confirm_metadata_only=true`; ingen asset-/raster-/pixelåtkomst, arkivändring, Azure-write eller kundpublicering ingår.

---

## 2026-12-11 – Sentinel STAC geografisk positiv kontroll och arealbevaring: PR #1257 mergad

- PR [#1257](https://github.com/dahlinrobert-lgtm/Skog/pull/1257) är mergad i `main` via merge-commit `2228eff222549209dcc578f20130e60619c8268d`.
- PR-kontrollerna på head `5f293ef98e47443547badfb15e8f6b9fb69c8711` avslutades `completed/success`: Sentinel STAC geographic size series [#48814923742](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48814923742), Snapshot storage tests [#48814923661](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48814923661) och Skogskoll customer UI tests [#48814923704](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48814923704).
- Tre post-merge-kontroller på merge-committen startade och var vid senaste kontrollen `in_progress`: Snapshot storage tests [#48815196983](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48815196983), Skogskoll customer UI tests [#48815196978](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48815196978) och Regional forest-change monitoring validation [#48815197130](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48815197130). De ska inte räknas som godkända förrän de avslutats med success.
- Live metadata-only-diagnostiken är ännu inte körd. Nästa steg är att invänta post-merge-kontrollerna och därefter manuellt dispatcha `.github/workflows/sentinel-stac-geographic-size-series.yml` på `main` med `confirm_metadata_only=true`. Granska först den ID-fria geografiska positiva kontrollen för GET/POST och därefter arealbevarandet för original samt 100/500/2 000 m.
- Säkerhetsgränserna är oförändrade: högst 11 Item Search-försök, metadata-only, `limit=1`, ingen pagination/redirect/asset/raster/quicklook, inga beständiga råa ID:n/geometrier/bodies, inga arkiv-/Azure-/kundskrivningar. Ingen produktionsfallback eller produktionsintegration.

---

## 2026-12-11 – Sentinel STAC geografisk positiv kontroll och arealbevaring: separat PR

- Ny branch `feat/sentinel-geographic-positive-control-area-preservation` bygger vidare på verifierad `main`-commit `0d731da6728929b005dd82f19d32008d9c630566`. Diagnostiken ändrar inte produktionsflöden eller befintlig historik.
- Nästa version gör den kända scenens footprintkontroll utan `ids`-filter: item-ID används endast för att verifiera att just referensscenen återkommer. GET och POST får samma collection, footprint, acquisition-datetime ±1 sekund, `limit=1` och fälturval. Därmed testas geografisk filtrering i stället för en kombination som också kan styras av ID-filtret.
- Varje original-/förenklad händelsegeometri får sanerade arealmått beräknade i EPSG:6933: originalarea, kandidatarea, areakvot, procentuell areaförändring och symmetrisk differens som andel av originalarean. Inga koordinater eller råa bodies sparas.
- Budgeten är fortsatt högst 11 Item Search-försök (1 ID-lookup + 2 ID-fria geografiska positiva kontroller + 8 GET/POST-försök). Metadata-only, `limit=1`, ingen pagination/redirect/asset/raster/quicklook, inga arkiv-/Azure-/kundskrivningar.
- PR-CI och eventuell livekörning återstår. Inga slutsatser om CDSE:s geografiska täckning eller produktionslämplighet dras innan den ID-fria positiva kontrollen och arealrapporten granskats.
- **Nästa steg:** granska PR-diffen och CI. Efter merge krävs separat manuell dispatch med explicit metadata-only-bekräftelse; granska först om exakt referensitem återkommer utan ID-filter i både GET och POST, därefter arealbevarandet per tolerans.

---

## 2026-12-11 – Sentinel STAC geografisk storleksserie: efterkontroller

PR #1249:s tre post-merge-kontroller på merge-commit `811d2fbb4f7094d7e8aa15d7a146a79c2111f075` är avslutade med `completed/success`: Snapshot storage tests [#1104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48659734534), Customer UI tests [#1520](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48659734541) och Regional forest-change monitoring validation [#779](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48659734598). Dokumentations-PR [#1250](https://github.com/dahlinrobert-lgtm/Skog/pull/1250) är också mergad. Sentinel live-diagnostiken återstår; kör workflowet manuellt med `confirm_metadata_only=true` och granska artifacten innan tekniska slutsatser dras.

---

## 2026-12-10 – Sentinel STAC geografisk kontroll och storleksserie: PR #1249 mergad

PR [#1249](https://github.com/dahlinrobert-lgtm/Skog/pull/1249) är mergad i `main` via `811d2fbb4f7094d7e8aa15d7a146a79c2111f075`. Exakt-ID-baserad footprintkontroll och kontrollerad GET/POST-storleksserie finns nu i main. PR-körningarnas sista testkorrigering separerade ID-lookup utan geometri från geografisk kontroll i mocken.

Post-merge-kontrollerna är ännu pågående: Snapshot storage [#1104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48659734534), Customer UI [#1520](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48659734541) och Regional forest-change monitoring validation [#779](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48659734598). Live-diagnostiken är inte körd. Nästa steg är att invänta success på post-merge-kontrollerna och därefter manuellt dispatcha `.github/workflows/sentinel-stac-geographic-size-series.yml` med `confirm_metadata_only=true`. Max 11 Item Search-försök; metadata-only och inga arkiv-/Azure-/kundskrivningar.

---

## 2026-12-10 – Sentinel STAC: exakt positiv geografisk kontroll och storleksserie under PR

Ny separat PR-branch lägger till en korrigerad positiv kontroll och en begränsad GET/POST-serie för originalgeometri samt förenklingar 100, 500 och 2 000 m. Den positiva kontrollen kombinerar exakt känt item-ID med itemets footprint och acquisition-datetime; GET måste uttryckligen skicka `ids` som query-parameter. Samtliga frågor använder samma collection, datumsemantik och `limit=1`.

Högst 11 Item Search-försök, ingen pagination/redirect eller asset-/rasteråtkomst. Sanerad rapport sparar endast status, feature count, requeststorlekar och hash. PR/CI och livekörning återstår. Ingen produktionsfallback eller ändring görs innan artifacten analyserats.

---

## 2026-12-10 – Sentinel STAC geografisk GET/POST-paritet #2: grundorsak fortsatt okänd

Manuell körning [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48655280485) avslutades success och skapade artifact [16460736026](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48655280485/artifacts/16460736026). ID-lookup fungerade (1 FeatureCollection-feature och känt item bekräftat). Footprint GET/POST gav också 1 feature vardera men **referens-ID bekräftades inte** i något svar; kontrollen är därför inte ett godkänt item-specifikt positivt filtertest. För problemgeometrin gav GET anslutningsavbrott vid URL 33 206 byte och POST HTTP 200 HTML 246 byte vid request body 28 919 byte. Inget geografiskt feature-count-resultat erhölls. Slutsats: ingen verifierad metodparitet eller geografisk filtering; felbilden är fortsatt oförklarad och kan involvera metod/transport, gateway eller query-/geometrihantering. Ingen fallback eller produktionsändring. Metadata-only-gränsen höll; inga assets/raster/pagination/redirects/arkiv/Azure/kundskrivningar. Nästa steg är att korrigera referensmatchningskontrollen och göra begränsad storleks-/geometrisensitivitetstestning.

---

## 2026-12-10 – Lantmäteriet grupp 1: read-only torrkörning under PR

Separat PR-branch lägger till ett manuellt workflow för exakt tio kommunpaket enligt grupp 1 i det versionshanterade manifestet. Färsk STAC-inventering måste vara komplett för samtliga 290 kommuner. Nedladdningen begränsas till 80 MiB per paket och 192 MiB totalt; ZIP/GeoPackage och geometri granskas read-only i temporär katalog. Sanerad rapport skrivs till Actions-loggen. Ingen artifact, beständig fil, Azure-write, kommunpekare, databasimport eller kundpublicering skapas. Workflowet är inte kört och PR-CI återstår. Rättighets-/retentionsgrinden är oförändrad.

## 2026-12-10 – Sentinel STAC: känd positiv Item Search-kontroll godkänd

Manuell körning [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48642113890) på `main`-commit `d0258142b2429a06dbafdc9a0ab7ed01d46b3ebf` avslutades `success`. Offline-regressionstest och live metadata-only-jobb passerade. Artifact `16453243725` har status `positive_control_passed`.

CDSE endpoint `stac.opensearch.dataspace.copernicus.eu/v1/search` returnerade via både GET och POST HTTP 200, `application/geo+json`, FeatureCollection med 1 feature och exakt känd item-match. Detta verifierar transport och ID-filter för ett enskilt känt Sentinel-2 L2A-item, inte geografisk täckning i Sverige, komplett inventering, polygon-/datumfilter eller pagination.

Säkerhetskontroller: metadata-only; 0 asset-, raster-, quicklook-, pagination- eller redirectanrop; inga persistade bodies/item-ID/assetlänkar; ingen arkivändring, Azure-write eller kundpublicering.

**Nästa steg:** undersök den tidigare POST-anomalin med samma kontrollerade intersects-/datetime-/limit-fråga för GET och POST, med den här positiva kontrollen som jämförelse. Ingen automatisk fallback eller produktionsändring innan frågekontraktet är verifierat.
## 2026-12-10 – Lantmäteriet: 27-gruppers kommunrotation för Azure-import

Det versionshanterade planeringsunderlaget från PR [#961](https://github.com/dahlinrobert-lgtm/Skog/pull/961) omfattar 290 kommunpaket i 27 deterministiskt storleksbalanserade grupper. Grupp N är planerad till kalenderdag N; dag 28–31 är reservfönster. Varje grupp innehåller 10 eller 11 hela kommun-ZIP-paket. Detta ska inte förväxlas med 10 procent av enskilda fastigheter.

Azure-versionering ska ske genom nya create-only-objekt och kommunvisa aktiva versionspekare, aldrig overwrite av befintligt original. Endast komplett validerade kommunpaket får aktiveras. En dagsgrupp är inte en nationell release; nationell release kräver godkända versioner för alla 290 kommuner. Planen är inte schemalagd/produktionsaktiverad. Syntetisk Azure-write/readback är verifierad; full massimport och release-adapter återstår.

Se docs/LANTMATERIET_27_GROUP_ROTATION_MANIFEST.md, docs/LANTMATERIET_AZURE_IMPORT_ADAPTER.md och docs/LANTMATERIET_FASTIGHETSINDELNING_IMPORT_DESIGN.md.

---

## 2026-12-10 – Cadastre: 37-falsexport #11 publicerad privat; nästa granskningssteg

- Manuell Luleå/Boden-körning [#11](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48603982019) på `main` commit `1dac7edeb777ec8fcb9d7360e1d57e8576059adc` avslutades `completed/success`. Alla steg passerade: färska paket för kommun 2580 och 2582, read-only spatial matchning, privat CSV-export, create-only Azure-publicering och borttagning av lokal granskningskatalog.
- Matchningen omfattade komplett baslinje om 1 631 händelser och 53 324 fastighetsområdesfeatures (34 602 Luleå, 18 722 Boden). Resultat: 851 `matched`, 772 `multiple_matches_review`, 1 `subthreshold_overlap_only`, 7 `unmatched`; 2 949 händelse–kandidatassociationer och 3 011 featurevisa area-intersektioner. `package_geometry_qa_complete=true`, `persistent_files=0`, ingen reparation/union/förenkling/deduplicering av källgeometri.
- De 37 diffusa händelserna exporterades till 155 källfeature-rader. Exporten är publicerad privat i Azure-container `lantmateriet-fastighetsdata` under nytt delivery-ID `cadastre-review-run-48603982019`. CSV: 49 491 byte, SHA-256 `d990947791cb57c0729ebe55175d534830ee95064b714171d909b1d4926a4a0a`. Manifest skapades. `overwrite_used=false`, `delete_used=false`, `blob_list_used=false`; ingen GitHub artifact skapades och lokala privata filer togs bort efter publicering.
- Exportkoden på `main` väljer planerade anmälningshändelsernas råa `Inkomdatum`, fältnamn och semantik `notification_received`; `Avvdatum` används inte som ersättning. CI-regressionstest verifierar fältpropagering och råvärde på syntetiskt underlag. Den faktiska CSV:ns cellvärden/datumtäckning och källbeteckningarnas innehåll är **inte verifierade** ännu: Actions-loggen visar endast antal, filstorlek och hash.
- Tidigare leverans `cadastre-review-run-48391939683` bevaras; inget overwrite/delete utfördes. Inga råa fastighetsidentifierare eller geometrier skrevs till publika loggar eller repo. Ingen kundpublicering eller juridisk fastighetsbestämning gjordes.
- Geometrisk resultatfördelning att följa upp: Luleå (2580) 307 `matched`, 382 `multiple_matches_review`, 1 subtröskelfall, 2 `unmatched`; Boden (2582) 544 `matched`, 390 `multiple_matches_review`, 5 `unmatched`. Semantiska skärningar i rapporten: `fishery` 2 intersectioner/1 händelse, `outrett` 83/74, `shared_property` 69/59. De sju omatchade kräver särskild semantisk bedömning, inte slutsats om frånvaro.
- **Nästa konkreta steg:** hämta den privata CSV:n via behörig Azure/Cloud Shell-väg och verifiera SHA-256 mot ovanstående värde innan läsning. Kontrollera 37 unika händelser, 155 rader, ifyllnadsgrad för `Inkomdatum`/`event_date_field_source`/`event_date_semantics` och källfälten `trakt`, `block`, `enhet`, `etikett`. Analysera sedan 46 händelser med flerfeatures-kandidater samt 126 subtröskelfall, 76 händelser med semantiska undantag och 7 omatchade. Bevara samtliga källfeatures och kandidater; inget juridiskt vinnande fastighetsval.
 
---

## 2026-12-10 – Fastighetsbaserad geometristjänst: kvalitetsregler under PR

- Nytt dokumentationsförslag [CADASTRE_PROPERTY_GEOMETRY_SEARCH_RULES.md](CADASTRE_PROPERTY_GEOMETRY_SEARCH_RULES.md) beskriver nationell produktmodell: fastigheten är sökingång, medan avverkningsanmälningar, utförda avverkningar, samråd och andra geodataobjekt returneras som separata källobjekt med en beräknad spatial relation.
- Viktiga generella regler: skilj fastighetsidentitet, fastighetsgeometri, källobjekt, händelse/observation och spatial relation; skilj skärning från närhet; bevara flera källfeatures och fastighetsreferenser; inga automatiska juridiska vinnare; källspecifika datum; proveniens och fullständighetsstatus måste följa varje resultat.
- Dokumentet anger uttryckligen att Luleå/Boden-piloten inte bevisar nationell täckning eller punkt-/linjehantering. Dessa är separata kvalitetsdimensioner före uppskalning.
- Privat exportkod på samma branch ändrar datumkolumnerna från felaktigt generiskt `event_date_source` (hämtade `Avvdatum`) till rått `Inkomdatum` med fältnamn och semantik. Detta gäller planerade anmälningar, inte utförda avverkningar.
- PR-CI och ny liveverifiering återstår. Ingen produktionslogik för matchning eller kundvisning ändras i denna ändring.

---

## 2026-12-10 – Sentinel pilot #25 och paginationfix #1212

- PR [#1212](https://github.com/dahlinrobert-lgtm/Skog/pull/1212) är mergad i `main`, merge-commit `b1415bad1838ad31d12598395fe0579127adc3c3`. PR-kontrollerna passerade: Sentinel offline-tests [48586537303](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48586537303) och Snapshot storage tests [48586537459](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48586537459).
- Livepilot #25 [48584515164](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48584515164), före #1212, gav `partial`: 12/12 poster bevarade; 1 `complete`, 4 `no_items`, 7 `query_failed`.
- Fyra fel (`NameError: name 'response' is not defined`, sample_index 7, 8, 10, 12) berodde på att pagination saknade responsobjektets URL. PR #1212 bevarar responsen och har regressionstest för transient HTML, next-länk och lyckad andra sida.
- Tre separata fel (sample_index 6, 9, 11) fick HTTP 200 med `text/html; charset=utf-8`, 246 byte. Dessa är fortsatt olösta; retryfixens effekt ska verifieras med ny livekörning.
- Fyra `no_items`-datum: 2003-08-10, 2003-12-01, 2005-07-04 och 2012-06-23, före Sentinel-2 L2A-täckning.
- Säkerhetsinvarianterna i #25 passerade: inga asset-, raster-, quicklook-, arkiv-, Azure- eller kundpubliceringsåtgärder. Alla 12 händelser bevarades; originalartifactet ska inte skrivas över.
- Post-merge Snapshot storage tests [48588224697](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48588224697) och Regional forest-change monitoring validation [48588224544](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48588224544) ska följas upp.
- **Nästa steg:** verifiera post-merge-CI och kör därefter en ny manuell 12-polygon metadata-only-pilot på main. Jämför sample_index 6, 9, 11 och kontrollera pagination för de fyra tidigare NameError-fallen.


---

## 2026-12-10 – Cadastre: generell specialfallshantering mergad

- PR [#1213](https://github.com/dahlinrobert-lgtm/Skog/pull/1213) är mergad i `main`; den generella regeln finns i [CADASTRE_SPECIAL_CASE_HANDLING.md](CADASTRE_SPECIAL_CASE_HANDLING.md).
- Tre PR-kontroller passerade: Snapshot storage tests [#1044](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48587782614), Customer UI tests [#1443](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48587782307) och Lantmäteriet GeoPackage validation [#176](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48587782135). Snapshot-jobbet körde hela unittest-discovery.
- Regressionstestet verifierar att en positiv överlappning på 0,5 m² behålls bland tre olika registerenhetsreferenser och att ingen dominant kandidat väljs automatiskt.
- Endast dokumentation och test ändrades. Produktionsmatcharen, källdata, snapshots, Azure och kundpublicering är oförändrade.

## 2026-12-10 – Cadastre: gemensam hanteringsregel för specialfall

- Ny dokumentation: [CADASTRE_SPECIAL_CASE_HANDLING.md](CADASTRE_SPECIAL_CASE_HANDLING.md).
- Regeln fastslår att alla kvalificerade fastighetsreferenser behålls när en avverkningspolygon skär flera fastigheter; ingen dominant kandidat väljs automatiskt. Källfeatures grupperas endast per unik registerenhetsreferens för unik arealredovisning, med proveniens bevarad.
- Små positiva överlapp över analysgränsen 0,01 m² behålls som kandidater. Gränsen är teknisk, inte en officiell gränstolerans. Boundary-touch och semantiska undantag redovisas separat. Andelar normaliseras inte.
- Befintlig produktionsmatcher är oförändrad. Ett nytt syntetiskt regressionstest kontrollerar att en 0,5 m² skärning inte försvinner och att flera referenser fortsatt ger `multiple_matches_review`.
- PR CI återstår; inga livekörningar, källdataändringar, Azure-writes eller kundpubliceringar har gjorts.


---

## 2026-12-10 – Sentinel STAC: HTTP 200 utan JSON – retryfix mergad

- PR [#1210](https://github.com/dahlinrobert-lgtm/Skog/pull/1210) är integrerad i `main`, merge-commit `2bb0e6d8af7d1901d9a7ad5515f3013fd5bd824c`.
- Item Search gör begränsade återförsök när HTTP 200-svaret inte går att JSON-avkoda. Endast JSON-dekodningsfel återförsöks; befintlig hantering av HTTP-fel, redirects, STAC-struktur och pagination ändras inte. Uttömda försök ger fortsatt `query_failed`.
- Regressionstester finns för både transient HTML följt av giltig STAC JSON och permanent HTML. Ett patchningsfel i testernas mockning av `sleep` rättades före merge genom modulnivåimport.
- PR-kontrollen misslyckades före den sista patchningskorrigeringen. Post-merge-kontrollerna Snapshot storage tests [48427852526](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48427852526) och Regional forest-change monitoring validation [48427852539](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48427852539) var fortfarande pågående vid senaste kontroll; resultat är ännu inte verifierade.
- Ingen ny liveinventering har körts. Metadata-only gäller fortsatt: inga assets/raster/quicklooks, arkiv- eller Azure-skrivningar eller kundpublicering.
- **Nästa steg:** verifiera gröna post-merge-kontroller och kör därefter en manuellt bekräftad metadata-only-pilot.

---

## 2026-12-09 – Sentinel 12-polygon metadata pilot: partiell rapportering mergad

- PR [#1207](https://github.com/dahlinrobert-lgtm/Skog/pull/1207) är mergad i `main`, merge-commit `4dcc24de8bcf54c2ae818e9a2acc776984d80821`.
- Varje vald polygon bevaras som en resultatpost även vid STAC-frågefel. Fel markeras `query_failed`; övergripande status blir `partial`. Status `complete` används endast när samtliga 12 sökningar slutförts eller returnerat `no_items`. Saknad `items`-lista hanteras av workflowvalideringen utan att rapporten felaktigt godkänns som komplett.
- Post-merge CI på merge-commiten är grön: [Regional validation #764](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48417118366) och [Snapshot storage #1036](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48417118194), båda `completed/success`.
- **Ej verifierat:** ny livekörning av 12-polygonpiloten efter mergningen. Tidigare avgränsad POST/GET-diagnostik visar endast att en liten bbox-fråga returnerade STAC FeatureCollection; den bevisar inte att polygonfrågorna fungerar.
- **Nästa steg:** kör manuellt på `main` med `confirm_metadata_only=true`. Granska 12/12 poster, individuella statusar, pagination, tidsfönster och säkerhetsräknare. Inga assets, rasterpixlar, quicklooks, Azure-writes, arkivändringar eller kundpubliceringar.

---

## 2026-12-09 – Sentinel CDSE STAC: POST och GET liveverifierade

- Diagnostikkörning [#3 / 48411111827](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48411111827) på main avslutades `completed/success`; både offline-test och livejobbet passerade. Artifact [16336993222](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48411111827/artifacts/16336993222) innehåller den sanerade JSON-rapporten.
- Landing page och collection `sentinel-2-l2a` passerade preflight (STAC 1.1.0).
- Annonserad POST Search returnerade HTTP 200, `application/geo+json`, FeatureCollection, 1 feature. Svar 4 706 byte, SHA-256 `ec802d939c2ed6621a23d5875aed1314bd00c03cdf54ff2c6a621c2cb5b20f1c`.
- Canonical GET Search returnerade HTTP 200, `application/geo+json`, FeatureCollection, 1 feature. Svar 949 byte, SHA-256 `07ffebd84720e1b3088500df0fb68affdd2c1138ae9f5c12b641be2ae634e5f9`.
- Testet använde en liten bbox [18,63,19,64], perioden 2024-06-01–2024-06-30 UTC och limit=1. Båda sökmetoderna fungerar för denna fråga. Det bevisar inte full pagination eller komplett 12-polygoninventering.
- Alla säkerhetsräknare är noll/false: inga assets/raster/quicklooks, inga redirects, ingen persistering av råa payloads eller assetlänkar, ingen arkivändring, Azure-write eller kundpublicering.
- **Nästa steg:** kör 12-polygonpiloten som separat metadata-only-verifiering. Kontrollera samtliga polygonresultat och pagination innan observationstillgänglighet analyseras. Pixel-/assetåtkomst kräver separat beslut.

---

## 2026-12-09 – Sentinel CDSE STAC Item Search: diagnostik mergad

- PR [#1203](https://github.com/dahlinrobert-lgtm/Skog/pull/1203) mergades 2026-12-09; merge commit `41ab14fd69fa85b1a41a3f0917db0661fb3b27d3`.
- Slutliga PR-kontroller passerade: offline-diagnostik [48403374782](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48403374782), Snapshot storage [48403374765](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48403374765) och Customer UI [48403374740](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48403374740).
- Diagnostikverktyget jämför annonserad POST Search och canonical GET Search (samt canonical POST när sökvägarna skiljer sig) med en liten Sentinel-2 L2A bbox-/datumfråga. Det lagrar sanerade svarsfingeravtryck och räknare, inte råa svar eller assetlänkar; redirects följs inte.
- **Ej verifierat:** liveanropen har ännu inte körts. Körning #11 [48399909856](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48399909856) visade fortsatt HTTP 200 med HTML i stället för STAC JSON; rotorsaken är okänd.
- Post-merge-kontroller på main var ännu pågående/pending vid senaste kontroll: [Customer UI 48403764042](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48403764042), [Snapshot storage 48403764054](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48403764054), [Regional validation 48403764262](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48403764262).
- **Nästa steg:** kör det manuella diagnostikworkflowet på main med `confirm_metadata_only=true` och granska artifact. Ingen pixel-/assetåtkomst ingår.

---

## 2026-12-09 – Sentinel CDSE STAC Item Search: felsökning avgränsad

- Körning #11 [48399909856](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48399909856) bekräftar att nya OpenSearch-katalogens Item Search returnerar HTTP 200 men HTML (`text/html; charset=utf-8`, 246 byte) i stället för STAC JSON. Offline-tester passerade; liveinventeringen stoppades fail-closed och inget rapportartifact skapades.
- Säkerhetsräknare: asset/raster/quicklook requests=0, archive_modified=false, azure_writes=0, customer_publication=false.
- En separat, manuell metadata-only-diagnostik läggs till på branch `feat/sentinel-stac-search-diagnostics`. Den jämför annonserad POST Search och canonical GET Search med en begränsad bbox-fråga; råa svar och assetlänkar lagras inte, redirects följs inte.
- **Ej verifierat ännu:** om POST/GET-variant, katalogens Search-länk eller ett upstream-/gatewaylager orsakar HTML-svaret. Ingen pixel- eller assetåtkomst.

---

## 2026-12-09 – Sentinel STAC: migrering till nya OpenSearch-backend under verifiering

- Aktuell main före ändringen: `3492cd8304fd1cff896fd59792f5cc2f04fb8a3a`; körning #6 [48393408512](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48393408512) misslyckades på första POST-sidan med HTTP 200, `text/html; charset=utf-8`, 247 bytes. Inga assets/raster/quicklooks, Azure-writes, arkivändringar eller kundpubliceringar gjordes.
- PR #1199:s headers-fix ändrade inte feltypen. Rotorsaken till HTML-svaret är fortfarande okänd.
- Copernicus meddelade 2026-10-16 att ny STAC-katalog finns på `https://stac.opensearch.dataspace.copernicus.eu/v1`; nya och gamla API:et kör parallellt till 2027-01-12. Nytt API bygger på SFEOS/OpenSearch. Källa: https://dataspace.copernicus.eu/news/2026-10-16-new-sfeos-stac-catalogue-endpoint.
- PR migrerar piloten till nya endpointen som standard, gör metadata-only GET-preflight av landing page och `sentinel-2-l2a` collection, och behåller samma 12 polygoner, tidsfönster, metadatafält och fail-closed-policy.
- Pagination begränsas till de två explicita CDSE STAC-värdarna. Ingen automatisk fallback mellan kataloger.
- Offline-tester verifierar preflight; liveverifiering av nya endpointens POST-sökning återstår efter merge och manuell workflow-dispatch.
- **Nästa steg:** granska PR-kontrollerna, mergea om gröna, kör manuell metadata-only-pilot på main och inspektera rapportens preflight samt 12 inventeringar. Pixel-/assetåtkomst kräver separat uttryckligt godkännande.

---

## 2026-12-09 – Retrospektiv Sentinel-2 L2A: körning #4 bekräftar HTML-svar från STAC

- Manuell körning [#4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48389592430), på main commit `079936a5675ebe1fe1d87fc440010e1f243444f0`, avslutades `completed/failure`. `offline-tests` passerade; `metadata-probe` misslyckades på första STAC-sidan och inget artifact skapades.
- Ny diagnostik verifierar HTTP 200 med `Content-Type: text/html; charset=utf-8`, 247 bytes, sidnummer 1 och svarskroppens SHA-256 `fe880b94a80bcec272f415579ad0c6c3b4739746448c0520fd354a3946f300d6`. Rå HTML-kropp loggas inte.
- Detta är inte ett normalt STAC FeatureCollection-svar. Orsaken i HTML-innehållet är inte känd. Endpoint och POST-mönster överensstämmer med Copernicus officiella STAC-dokumentation; dokumentationen anger POST JSON till `https://stac.dataspace.copernicus.eu/v1/search` och CQL2 JSON som rekommenderat POST-format. Källa: [Copernicus STAC documentation](https://documentation.dataspace.copernicus.eu/APIs/STAC.html).
- Nästa isolerade kontroll är att skicka explicita `Accept: application/geo+json, application/json` och `Content-Type: application/json` headers, och köra en separat collection-metadata smoke test mot `/v1/collections/sentinel-2-l2a` före polygonfrågorna. Collection-proben hämtar enbart katalogmetadata, aldrig Item-assets eller raster.
- Detta är en diagnostisk hypotesprövning; ännu inte verifierat att headers förklarar HTML-svaret. Fortsatt fail-closed vid HTML/ogiltigt JSON.
- Säkerhetsräknare i körning #4: asset_requests=0, raster_downloads=0, quicklook_requests=0, archive_modified=false, azure_writes=0, customer_publication=false.
- Pixel-/assetåtkomst är fortsatt separat och kräver uttryckligt godkännande.

---

## 2026-12-09 – Retrospektiv Sentinel-2 L2A: diagnostikfix #1193 mergad

- PR [#1193](https://github.com/dahlinrobert-lgtm/Skog/pull/1193) mergades 2026-12-09 18:43:54 UTC. Merge commit: `d44e1b69fec47fb983d2e176cf3aead7171e530a`.
- Samtliga tre PR-kontroller avslutades `completed/success`: Sentinel retrospective L2A metadata-only pilot [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48376936995), Snapshot storage tests [#1012](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48376937211), Customer UI tests [#1404](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48376936965).
- Ändringen lägger till sanerad diagnostik för ogiltiga STAC JSON-svar (HTTP-status, Content-Type, svarsstorlek, svarskroppens SHA-256 och sidnummer; ingen rå svarskropp loggas), regressionstest för HTML/ogiltigt JSON och Shapely 2-transform-API.
- Livekörning #2 [#48375677775](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48375677775) kvarstår som `completed/failure`, `JSONDecodeError`; inget rapportartifact skapades. Exakt upstream-orsak är ännu inte verifierad.
- **Nästa konkreta steg:** kör manuellt workflowet på `main` med `confirm_metadata_only=true`. Granska därefter körningslogg och rapportartifact. Den här miljön kan läsa GitHub Actions men saknar funktion för att starta `workflow_dispatch`; ingen ny livekörning har startats.
- Metadata-only-gränsen kvarstår: inga assets, rasterpixlar, quicklooks, Azure-writes, arkivändringar eller kundpublicering. Pixel-/assetåtkomst kräver separat uttryckligt godkännande.

---

## 2026-12-09 – Cadastre: PR #1188 mergad, exkluderade och subtröskelöverlapp verifierade

- PR [#1188](https://github.com/dahlinrobert-lgtm/Skog/pull/1188) mergades 2026-12-09 18:29:42 UTC. Merge commit: `f2d35cc6f8943fdf372435273c88051b00f96b60`.
- PR:en lade till ett syntetiskt regressionstest som verifierar att semantiskt exkluderade skärningar och skärningar under analysgränsen inte ingår i unionen av kvalificerade fastighetskandidater.
- Dokumentationen förtydligar att area utanför den kvalificerade kandidatunionen kan bestå av geometriska luckor, skärningar under tröskeln och semantiskt exkluderade objekt. Den får därför inte beskrivas som säkert oregistrerad mark.
- Ingen produktionsberäkningslogik ändrades. Testet använder enbart syntetiska geometrier; inga källdata, arkiv eller kunddata lästes eller ändrades.
- PR-kontrollerna passerade: [Snapshot storage tests #1008](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48374059071) och [Lantmäteriet GeoPackage validation tests #171](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48374059223), båda `completed/success`.
- Post-merge-kontrollen på merge-commit passerade: [Snapshot storage tests #1009](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48374486752), `completed/success`. Jobbet körde `python -m unittest discover -s tests -v` efter installation av testberoenden.
- **Status:** PR #1188 är integrerad i `main`; regressionstest och post-merge snapshot-test är gröna. Ingen produktionslogik, källgeometri, beständig data eller kundvisning ändrades.
- **Nästa steg:** fortsätt den separata read-only geometriska granskningen enligt `docs/CADASTRE_SPATIAL_REVIEW_ANALYSIS_2026-12-09.md`. Prioritera de diffusa kandidatfallen och fallen med fler källfeatures. Behåll neutral redovisning och gör inga automatiska juridiska fastighetsval.

---

## 2026-12-09 – Retrospektiv Sentinel-2 L2A pilot: körning #2 misslyckades, diagnostikfix under arbete

- Manuell workflow-dispatch [körning #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48375677775) på `main` commit `792b1747337e9339916810fc43ded17893773a29` avslutades `completed/failure`. Jobbet `offline-tests` passerade; `metadata-probe` misslyckades i steget `Run retrospective Sentinel-2 L2A metadata-only inventory`. Rapportvalidering och artifact-uppladdning hoppades över; inget rapport-artifact skapades.
- Full jobblogg verifierar att proben skrev `status=failed_closed` och `error_type=JSONDecodeError`. Felet uppstod efter STAC-fråge-/geometribearbetning; Shapely-deprecation-varningarna var inte fatal. Befintlig felhantering exponerade inte HTTP-status, Content-Type eller svarsinformation. Exakt upstream-orsak är därför inte fastställd.
- Säkerhetsräknarna i felrapporten var noll: inga asset-, raster- eller quicklook-anrop, ingen arkivändring, Azure-write eller kundpublicering.
- En separat korrigeringsbranch lägger till sanerad JSON-dekodningsdiagnostik (HTTP-status, Content-Type, svarsstorlek, SHA-256 av svarskroppen och sidnummer; ingen rå svarskropp), regressionstest för HTML/ogiltigt JSON och ersätter deprecierat Shapely-transform-API. Detta är ännu inte verifierat förrän PR-kontrollerna har körts.
- **Status:** liveinventeringen är misslyckad och det finns inget resultat att analysera. Ingen automatisk omkörning görs. Nästa steg är att granska korrigerings-PR:ens tester, därefter köra metadata-only-piloten på nytt och inspektera rapportartifactet.
- Metadata-only-gränsen kvarstår. Ingen pixel-/assetåtkomst utan separat uttryckligt godkännande.

---

## 2026-12-09 – Retrospektiv Sentinel-2 L2A pilot #1189 mergad; livekörning väntar

- PR [#1189](https://github.com/dahlinrobert-lgtm/Skog/pull/1189) är mergad i main 2026-12-09 18:32:37 UTC. Merge commit: `792b1747337e9339916810fc43ded17893773a29`.
- Workflow `.github/workflows/sentinel-retrospective-l2a-metadata-pilot.yml` är aktivt i main. Livejobbet kräver manuell `workflow_dispatch` med `confirm_metadata_only=true`; PR-körningen gör endast offline-tester.
- PR CI körde workflow `Sentinel retrospective L2A metadata-only pilot`, run [#48374580160](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48374580160), samt Snapshot storage tests [#48374579937](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48374579937) och Customer UI tests [#48374579944](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48374579944). Användaren rapporterar att PR-pilotens Actions-körning slutfördes framgångsrikt.
- GitHub-integrationen i denna arbetsmiljö saknar åtgärd för att starta en ny workflow_dispatch. Ingen retrospektiv liveinventering eller Copernicus STAC-fråga har därför startats av assistenten; inget rapport-artifact finns verifierat.
- Metod: 12 deterministiska polygoner, fyra tidsstrata × tre areakvantiler; endast Sentinel-2 L2A; polygonbaserad STAC-sökning ±90 dagar kring rapporterat Avvdatum. Metadata-only; inga assets/rasterpixlar/quicklooks, Azure-writes, arkivändringar eller kundpublicering.
- **Nästa konkreta steg:** starta workflowet manuellt från Actions > Sentinel retrospective L2A metadata-only pilot > Run workflow, välj branch `main`, sätt `confirm_metadata_only=true`. Efter körning granskas status, 12 inventeringar, pagination, acquisition cadence, cloud metadata, footprint-/acquisition-group coverage och säkerhetsräknare innan eventuell pixelpilot övervägs.
- Pixel-/assetåtkomst kräver separat uttryckligt godkännande.

---


## 2026-12-09 – ImageServer: rasterkatalogobjektens XML-metadata – liveprobe genomförd

- PR [#1184](https://github.com/dahlinrobert-lgtm/Skog/pull/1184) mergades 2026-12-09 17:45:48 UTC. Merge commit: `a8524add8f3e8a1607a78a27e3a5f7ad1ba06ab5`.
- GitHub Actions [körning #18](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48363922773) avslutades `completed/success`. Jobbet `metadata-probe` passerade checkout, Python-setup, HTTP-klientinstallation, probe-enhetstester, live metadatahämtning och artifact-uppladdning. De samtidiga PR-kontrollerna [Customer UI tests #1394](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48363922377) och [Snapshot storage tests #1005](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48363922469) avslutades också `completed/success`.
- Artifact [sentinel-sks-imageserver-metadata](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48363922773/artifacts/16313819099), ID `16313819099`, ZIP 4 595 byte, SHA-256 `a7ab9e93a0a0d5306541ff696b47a575ea90989cc70f8940fc18b97a5091f777`. JSON `sentinel-imageserver-metadata-report.json`, 30 371 byte, SHA-256 `766a6a803736267ea3958edb6e94c8073bae6b8330a74480610acb6b5876ed86`.
- Service metadata, rasterfunktioner, katalogantal och kataloginventering svarade HTTP 200. Kataloginventeringen gav 22/22 poster och matchade katalogantalet utan transfer-limit.
- Metadataendpointen `/ImageServer/{OBJECTID}/info/metadata` gav HTTP 200, `text/xml`, och parserstatus `ok` för samtliga 22 objekt (OBJECTID 22–43). XML-storleken var 7 583–7 598 byte. Proben detekterade 0 `Source_Information`-noder i samtliga 22 svar.
- **Tolkning:** den exponerade objektmetadata som testades innehöll ingen nod som matchade proben `Source_Information`-sökning. Detta visar inte att källbildsproveniens saknas i underliggande `.dim`-metadata eller rasterdataset; det visar endast att den inte kunde hämtas via denna endpoint med den aktuella strukturella sökningen. Inga källbildsdatum eller `mosaic_index`-värden har därmed verifierats.
- Säkerhetsgränsen hölls: metadata-only GET-anrop, ingen `exportImage`, `identify`, `getSamples`, rasterbild, rasterfil eller pixelåtkomst. Ingen Azure-write, arkiv-/etikettändring eller kundpublicering.
- **Nästa steg:** begär från Skogsstyrelsen en metadata-only export/schema för `.dim`-filernas `Dataset_Sources/Source_Information`, inklusive hur `mosaic_index` kopplas till källbilder och vilka datumfält som avser acquisition. Fortsätt inte med band-4-pixelvärden eller rasterhämtning utan separat uttryckligt godkännande. Rättigheter för intern analys, härledda resultat, lagring och kundvisning måste klarläggas separat.

Full metod och resultat: [SENTINEL_IMAGESERVER_RASTER_METADATA_PROBE_2026-12-09.md](SENTINEL_IMAGESERVER_RASTER_METADATA_PROBE_2026-12-09.md).


## 2026-12-09 – Skogsstyrelsen Satellitdata 2.0: ProductionDate granskat

- GitHub Actions metadata-probe [#9](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104) och artifact [16078679375](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104/artifacts/16078679375) har hämtats och analyserats read-only. ZIP SHA-256 `5969d35023613890911aeda8c4acf8ec6106e92ca168820e638e74e139ea7c7a`; extraherad JSON 21 795 byte, SHA-256 `04ccd53e4662c52170613b3f4b39934706c5c1decfd53168554f08abec04ae67`.
- Katalogen innehåller 22/22 poster (2004–2025). Samtliga har `Category=Primary`, `ProductName=Analysmosaik`, `Dataset_ID=Primary`. `ProductionDate` är ett `esriFieldTypeDate` med alias `Production Date`; `ImageYear` är `esriFieldTypeSmallInteger` med alias `Image Year`.
- Alla 22 `ProductionDate`-värden är 00:00 UTC. Nitton ligger i samma kalenderår som `ImageYear`; tre ligger i nästa kalenderår (2004, 2007 och 2018). Mönstret talar emot att använda `ProductionDate` som bildens acquisition date. Trolig tolkning är mosaik-/produktframställningsdatum, men officiell fältdefinition saknas.
- Skogsstyrelsens PDF definierar inte katalogfältens semantik. Den bekräftar däremot att band 4 är ett metadataindex vars pixelvärde motsvarar `mosaic_index` i `.dim`-filens `Dataset_Sources/Source_Information`. Detta är den dokumenterade vägen till källbildsproveniens; mappningen har ännu inte hämtats.
- `Mission` behålls som rå katalogetikett och får inte tolkas som komplett scenlista. `ImageYear` behandlas som årsangivelse för mosaikobjektet, inte exakt observationstid.
- Ingen rasterexport, pixelbegäran, `Forandringsanalys`, Azure-write, arkivändring, etikettändring eller kundpublicering har utförts.
- **Nästa steg:** begär metadata-only mappning för `mosaic_index` och skriftlig semantik för `ProductionDate`, `ImageYear` och `Mission`; klarlägg rättigheter separat. Ingen raster-/pixelbegäran utan separat uttryckligt godkännande. Full analys: [SENTINEL_IMAGESERVER_PRODUCTIONDATE_REVIEW_2026-12-09.md](SENTINEL_IMAGESERVER_PRODUCTIONDATE_REVIEW_2026-12-09.md).


## 2026-12-09 – Cadastre: read-only analys av 772 flerkandidatfall och 7 omatchade genomförd

- Analyserat det verifierade JSON-artifactet från körning [#8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48358164537), SHA-256 `8838c44fae647e11af5bee9828ba820515405d724a20cf74f5dc97c14d4b97ec`. Analysen är attributbaserad och read-only; inga råa registerreferenser eller geometrier användes.
- De 772 flerkandidatfallen fördelar sig efter antal kandidater: 437 med 2, 213 med 3, 76 med 4, 27 med 5, 8 med 6, 6 med 7, 2 med 8, 1 med 9, 1 med 15 och 1 med 16.
- Featurevisa andelar ger en prioriteringssignal: 606 fall har största kandidat ≥99 % och näst största <1 %; ytterligare 84 har ≥95 %/<5 %, 26 har ≥90 %/<10 %, 19 har största kandidat ≥75 % utanför dessa grupper och 37 saknar kandidat ≥75 %. Detta är inte sannolikheter och innebär inte juridiskt fastighetsval.
- 2 098 kandidatassociationer motsvarar 1 347 unika run-scopade kandidatpseudonymer; 433 pseudonymer återkommer i minst två händelser. 55 kandidatassociationer har flera källfeatures, fördelade på 46 händelser. 126 flerkandidatfall har minst en subtröskelfeature.
- 76 flerkandidatfall har exkluderade semantiska skärningar: 40 `outrett`, 39 `shared_property`, 1 `fishery` (kategorierna överlappar). Samtliga 7 omatchade har också exkluderad semantik: 5 Boden med `outrett`, 2 Luleå med `shared_property`. Det separata subtröskelfallet i Luleå har tre `outrett`-skärningar.
- Ingen av de 780 rapporterade händelserna har boundary-touch-feature. Areor och andelar är featurevisa; summeringar är inte union och får inte tolkas som unik täckt yta.
- Full aggregerad metod, fördelningar, begränsningar och granskningsordning dokumenteras i `docs/CADASTRE_SPATIAL_REVIEW_ANALYSIS_2026-12-09.md`. Ingen per-händelsepseudonym eller källidentifierare publiceras i dokumentet.
- **Nästa steg:** skyddad read-only geometrisk granskning av de 37 diffusa fallen, 46 händelserna med flerfeatures-kandidater, subtröskelfallen och de semantiskt exkluderade händelserna. Behöriga källdata/geometrier krävs för att skilja sliver-överlapp, delade gränser och verkliga kandidatkonflikter. Inga automatiska juridiska fastighetsval.

---


## 2026-12-09 – Cadastre spatial matching pilot #8 komplett; pseudonymiserat artifact verifierat

- Manuell [körning #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48358164537) kördes efter PR #1177 och PR #1179:s merge och avslutades `completed/success` på main commit `cc43ed7b8f67d3c3fa5b88132cd5123c7035a96b`. Jobbet `spatial-match` passerade checkout, Python 3.12, pinnade geospatiala beroenden, `Run bounded ephemeral spatial matching` och `Upload pseudonymized review report`.
- Den aggregerade rapporten anger `status=complete`, `event_count=1631`, source snapshot `20261202T180727Z`, 3 011 feature-intersections och 2 949 händelse–fastighetskandidat-associationer. Status: 851 `matched`, 772 `multiple_matches_review`, 1 `subthreshold_overlap_only`, 7 `unmatched`. Kommunvis: Luleå 2580 = 307/382/1/2; Boden 2582 = 544/390/0/5 (i ordningen matched/multiple/subthreshold/unmatched). 34 602 fastighetsområdesfeatures i Luleå och 18 722 i Boden. `package_validation_status=complete_read_only_ephemeral_validation`; `source_geometry_modified=false`, `azure_writes=0`, `customer_publication=false`, `sensitive_identifiers_or_asset_urls_included_in_output=false`.
- Artifact [cadastre-spatial-review-report](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48358164537/artifacts/16310533937), ID `16310533937`, uppladdat 2026-12-09 17:13:53 UTC, storlek ZIP 94 637 bytes, SHA-256 enligt Actions metadata `0715416b0c741170df46fc1332c6183558d7ba60958e27ab944adcab499dd2d9`, retention till 2026-12-12 17:13:52 UTC. Innehåller `cadastre-review-report.json`, 1 378 491 bytes; JSON SHA-256 `8838c44fae647e11af5bee9828ba820515405d724a20cf74f5dc97c14d4b97ec`.
- Detaljrapporten är `status=complete`, schema v1, 780 händelser: 772 flerkandidatfall, 7 omatchade och 1 subtröskelfall. Statusräknare och kommunfördelning matchar den aggregerade rapporten. Den innehåller 2 098 kandidatassociationer och 2 158 feature-rader. Samtliga 780 eventnycklar är unika 20-teckens HMAC-pseudonymer; kandidatnycklarna återanvänds inom rapporten för samma pseudonymiserade kandidat.
- Validering av innehåll: 0 strukturella/area-summeringsfel; varje kandidatantal stämmer med kandidatlistan och varje käll-feature-antal med featurelistan. Inga URL:er, råa event-ID, Beteckn, registerenhetsreferenser, FID, geometrier eller källidentifierande fält upptäcktes. Pseudonymisering är fortfarande inte anonymisering; artifactet är publikt åtkomligt och får behandlas som känsligt analysmaterial.
- Areor redovisas per källfeature. Kandidatens summerade featurearea är inte union och får inte tolkas som unik täckt yta. Ingen geometriändring, juridisk fastighetsbestämning, beständig matchningslagring, Azure-write eller kundpublicering har skett.
- **Nästa steg:** genomför separat read-only analys av kandidatkollisionerna i de 772 händelserna och de 7 omatchade händelserna. Granska kandidatrelationer, featureöverlapp, areaandelar och semantiska undantag utan att välja juridiskt korrekt fastighet eller publicera kunddata.

---

## 2026-12-09 – Cadastre körning #7: CLI-fix mergad, ny analyskörning återstår

- Manuell [körning #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48353697080) avslutades `completed/failure` före källbearbetning. CLI-parsern avvisade `--review-report-output`; inga Lantmäteriet-anrop, spatiala analyser eller rapport-artifacts skapades i körningen.
- Rotorsaken korrigerades i PR [#1177](https://github.com/dahlinrobert-lgtm/Skog/pull/1177), mergad 2026-12-09 17:06:25 UTC. Merge commit: `775bbeb9da8adba8345d46ea1b7681d87a3ba38e`. `main()` registrerar nu `--review-report-output` som en `Path`-parameter och skickar den vidare till den befintliga pseudonymiserade rapportfunktionen.
- PR #1177 innehåller regressionstest som verifierar att CLI accepterar rapportargumentet och avbryter utan nätverks-/databehandling när de två körningsbekräftelserna saknas. Testets CI-resultat ska kontrolleras separat; merge i sig dokumenteras inte som bevis för en specifik post-merge-workflow.
- Ändringen påverkar inte workflowens tre separata bekräftelser eller artifact-policy: `confirm_spatial_match=true`, `confirm_download=true`, `confirm_public_report_artifact=true`; artifact `cadastre-spatial-review-report`, retention 3 dagar. Den tidigare uttryckliga användargodkännandet gäller fortfarande.
- **Status:** CLI-fixen är mergad i `main`. Ingen ny cadastre livekörning har startats och inget nytt rapport-artifact finns ännu.
- **Nästa steg:** starta en ny manuell workflow-dispatch med samtliga tre inputs true. Därefter verifiera att körningen slutför spatialmatchningen och publicerar ett komplett pseudonymiserat artifact innan någon detaljanalys görs.
---

## 2026-12-09 – SLU NFI spatial review: row-level reproduction complete

The original SLU workbook was reattached and the previously recorded 56-plot selection was reproduced. The 10 km cohort around 63.74646°N, 19.66455°E contains 56 plots (11 within 5 km; nearest 3,786.417 m), from inventory years 2008, 2009, 2010, 2016 and 2019. Source workbook: 43,892 rows / 47 columns; SHA-256 `862d13f26b868e3b32504f0f714f369018e700e54b245fcd2e16c80640316294`.

The read-only completed-harvest geometry checkpoint from workflow run [#48346898926](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48346898926), artifact [16306511483](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48346898926/artifacts/16306511483), contains 1,631 valid polygon geometries. Its checkpoint time is `2026-12-08T22:57:54.070825Z`.

Recomputed in EPSG:3006:
- 16 centre-point intersections; 0 multiple centre matches.
- 12 centre hits at least 7 m inside polygon boundaries; 4 within 7 m of a boundary.
- 2 additional radius-only candidates, at 1.615 m and 4.326 m.
- 38 of the 56 plots have no candidate within the tested 7 m rule; this does not establish that no harvest occurred.
- Temporal ordering for the 16 centre hits: 7 `Avvdatum` before and 9 after `Inventory_Date`. Two of the seven earlier cases have `KallaDatum=Uppgift saknas`.

The row-level workbook is a local restricted review output and is not stored in the public repository because it contains exact plot coordinates and identifiers. The public review note contains aggregate results and provenance only. No independent ground-truth status is assigned, no customer view is changed, and the SLU sample is not used to estimate harvested area or prevalence.

---

## 2026-12-09 – Cadastre: PR #1171 mergad, detaljrapport redo för godkänd artifact-körning

- PR [#1171](https://github.com/dahlinrobert-lgtm/Skog/pull/1171) mergades i `main` 2026-12-09 15:58:26 UTC. Merge-commit: `68d69c584a423ecd3ccfc48c7c739adde186e2c5`.
- Implementationen skapar en separat read-only eventnivårapport för `multiple_matches_review`, `unmatched` och separat `subthreshold_overlap_only`. Händelse- och fastighetskandidatnycklar pseudonymiseras med run-scopad HMAC; nyckeln sparas inte. Råa event-ID:n, registerenhetsreferenser, FID, asset-URL:er och geometrier ska inte ingå.
- Featurevisa skärningsareor och andelar bevaras. Summerad featurearea är uttryckligen inte union och får inte tolkas som unik täckt yta. Ingen juridisk fastighetsbestämning, geometriändring, union, reparation, deduplicering, beständig matchningslagring, Azure-write eller kundpublicering sker.
- Workflow `.github/workflows/cadastre-spatial-matching-pilot.yml` har tre separata inputs: `confirm_spatial_match=true`, `confirm_download=true` och `confirm_public_report_artifact=true`. Artifactnamn `cadastre-spatial-review-report`, retention 3 dagar, `if-no-files-found: error`. Den tredje bekräftelsen är nu uttryckligen godkänd av användaren 2026-12-09; eftersom repot är publikt är artifactet åtkomligt för andra. Pseudonymisering är inte anonymisering.
- Post-merge-kontroller på merge-commit är verifierade: [Snapshot storage tests #994](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48343073567), [Customer UI tests #1355](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48343073631) och [Regional forest-change monitoring validation #752](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48343073669) avslutades samtliga `completed/success`.
- Den tidigare cadastre-körningen [#6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48338759252) kördes före PR #1171:s merge och har inga artifacts. Den är inte detaljrapportkörningen.
- **Status:** implementation mergad och post-merge-kontroller gröna. Användaren har godkänt publik artifact-uppladdning med tre dagars retention. Ny manuell `workflow_dispatch` återstår; ingen ny cadastre-körning eller artifact har startats/publicerats i denna dokumentationsuppdatering.
- **Nästa steg:** starta cadastre-workflowen manuellt med samtliga tre inputs satta till true. Kontrollera efteråt att rapporten är komplett och innehåller 772 flerkandidatfall och 7 omatchade fall (subtröskelfallet separat), att statusantal stämmer och att inga förbjudna identifierare/URL:er/geometrier förekommer. Ladda därefter ned artifactet och genomför read-only-analysen.

---

## 2026-12-09 – Cadastre spatial matching pilot #6: Luleå och Boden genomförd

- Manuell [Cadastre spatial matching pilot #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48338759252) kördes via `workflow_dispatch` på `main` commit `9b31c8b58948764e37d9340aaad5755f2fdacaa0` (PR #1166:s merge-commit) och avslutades `completed/success`. Jobbet `spatial-match` passerade checkout, Python 3.12, installation av pinnade geospatiala beroenden och `Run bounded ephemeral spatial matching`.
- Rapporten i jobbets logg har `status=complete`, `package_validation_status=complete_read_only_ephemeral_validation`, `package_geometry_qa_complete=true`, `event_count=1631` och `source_snapshot_id=20261202T180727Z`. Eventfördelning: Luleå 2580 = 692, Boden 2582 = 939. Antal fastighetsområdesfeatures: 34 602 respektive 18 722.
- Totalt registrerades 3 011 feature-intersections och 2 949 event–fastighetskandidat-associationer. 1 623 av 1 631 händelser hade minst en kandidat; 851 hade en kandidat och 772 hade flera kandidater som kräver granskning. 7 händelser saknade kandidat över analysgränsen och 1 hade endast överlapp under analysgränsen. `boundary_touch_only_events=0`.
- Status per kommun: Luleå: `matched=307`, `multiple_matches_review=382`, `subthreshold_overlap_only=1`, `unmatched=2`. Boden: `matched=544`, `multiple_matches_review=390`, `unmatched=5`. Totalt: 851 `matched`, 772 `multiple_matches_review`, 1 `subthreshold_overlap_only`, 7 `unmatched`.
- Analysgränsen är 0,01 m² och rapporten markerar uttryckligen att detta är en analysparameter, inte en officiell gränstolerans. Specialsemantik redovisades separat: skärningar i outrett-områden (74 event/83 intersectioner), samfällda fastigheter (59/69) och fiske (1/2). Dessa ska inte blandas ihop med vanliga entydiga fastighetskandidater.
- Ingen reparation, union, förenkling eller deduplicering utfördes. `source_geometry_modified=false`, `persistent_files=0`, `azure_writes=0`, `customer_publication=false`. Inga känsliga identifierare eller asset-URL:er ingick i loggutskriften.
- Run #6 publicerade inga Actions artifacts. Detaljgranskning av individuella händelser, fastighetsreferenser, överlappsareor och kandidatkonflikter kan därför inte göras från artifact; endast aggregerad rapport i jobbloggen är verifierad.
- **Tolkning:** tekniskt lyckad spatial kandidatmatchning för båda kommunerna. `matched` betyder en enda geometrisk kandidat enligt pilotens semantik, inte juridiskt fastställd fastighet. `multiple_matches_review` är en uttrycklig granskningskö, inte ett automatiskt avgörande. Sju omatchade och ett subtröskelfall är kvar för fortsatt analys.
- **Nästa steg:** skapa en separat, read-only uppföljning som förklarar flerkandidatfallen och omatchade händelser med spårbar källproveniens, samt fastställer hur överlappsareor/andelar ska redovisas neutralt. Kundpublicering eller beständig lagring kräver separat beslut och rättighetsbedömning.

---

## 2026-12-09 – Sentinel: oberoende referenskällor inventerade, åtkomst ej verifierad

Metoddesign: [SENTINEL_INDEPENDENT_REFERENCE_DESIGN_2026-12-09.md](SENTINEL_INDEPENDENT_REFERENCE_DESIGN_2026-12-09.md).

- Skogsstyrelsens utförda-avverkningar är uttryckligen satellitbaserad skillnadsanalys och beskrivs som vägledande; efter 2022 sker detekteringen automatiskt. Den får inte användas som oberoende positivt facit.
- Lantmäteriets flygbilder/ortofoton är en oberoende sensorkälla för blindad visuell granskning. Uppdateringsintervallet för skog är normalt 4–6 år; exakt händelsetid kan därför ofta bara anges som ett intervall. Faktiska bilddatum och produktvillkor måste verifieras.
- SLU Riksskogstaxeringen är en möjlig fältbaserad oberoende källa. Georefererade objektdetaljer, tidsupplösning, åtkomst och spridningsvillkor är inte verifierade; den räknas inte som tillgänglig referensdata ännu.
- Föreslagna negativa kontroller kräver oberoende observation av stabilitet före och efter samma tidsfönster. Frånvaro i avverkningslager/snapshot är aldrig tillräckligt.
- Ingen extern datainsamling, rasterhämtning, Azure-write, arkivändring eller prestandavalidering har utförts. Audit #9:s 0 oberoende referensposter och 0 negativa kontroller kvarstår.


---

## 2026-12-09 – Sentinel retrospective reference cohort audit #9 verifierad; regional snapshot PR #1162 mergad

[Manuell workflow_dispatch-körning #9](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48286888529) på main `0f5b9106c7fdcd2b2b86ccc2279ba9a7fc26ecc5` avslutades `completed/success`. Samtliga auditsteg passerade inklusive fullständig arkivrekonstruktion, rapportvalidering och artifact-upload. Artifact [16274966098](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48286888529/artifacts/16274966098) (`sentinel-retrospective-reference-cohort`) innehåller rapportstatus `candidate_inventory_complete`, 1 631 poster, 1 631 giltiga polygoner, 1 631 poster med rapporterat datum och giltig polygon, fyra grupperade Sentinel-2-bildpar och 318 poster med bildparsreferens. Rekonstruerat arkiv: `completed_20261208T211512Z.geojson.gz`, SHA-256 `14b771dae792e92657fb5b613f67065488e29f8ff095754562f6181b6988166d`.

Säkerhetsräknare verifierade: read_only=true, external_requests=0, asset_requests=0, raster_downloads=0, archive_modified=false, azure_writes=0, customer_publication=false.

**Evidensbegränsning:** 1 565 poster har weak_satellite_derived_label, 64 source_unspecified och 2 potential_non_satellite_source_unverified. Inga oberoende ground-truth-poster eller negativa kontroller ingår. Ingen pixelanalys eller spatial/temporal validering har utförts; Avvdatum är inte exakt förändringsstart och bildparsgrupperna är inte oberoende stickprov. Inventeringen är komplett som kandidatkohort, inte som validerat facit.

Regional monitor #750 avslutades success och uppdaterade [snapshot-PR #1162](https://github.com/dahlinrobert-lgtm/Skog/pull/1162), som mergades 2026-12-09 11:08:30 UTC som `0b1a3a57ffd1efec882a67ca5c6cf2e8a969ae01`. I `completed_latest.json` kvarstår count=1631, baseline=false och comparison_status=comparable; PR-diffen tog bort stora new_ids/missing_ids-listor. notification_history.json uppdaterade snapshot_count_compared från 431 till 433. Historikens arkivdata rekonstruerades separat och bevarades; ta inte bort äldre arkiv baserat på att diffen har färre listfält.

---

## 2026-12-08 – PR #1159 mergad; completed archive reader optimerad

PR [#1159](https://github.com/dahlinrobert-lgtm/Skog/pull/1159) mergades i main med commit `df6abf35f496ab74a0a288fd6162e8038af6a884`. `read_latest_completed_archive()` försöker nu rekonstruera strukturellt giltiga arkivkandidater från nyast till äldst och faller tillbaka vid trasig/saknad baskedja. Normalfallet behöver därmed endast rekonstruera senaste kandidatens deklarerade kedja. Regressionstestet täcker två trasiga sena deltaarkiv och fallback till senaste rekonstruerbara arkiv.

PR-headens Completed snapshot storage tests #48176759858, Snapshot storage tests #48176760059 och Sentinel retrospective reference cohort audit #48176760231 avslutades success. Auditens offline-regressionstester passerade, men dess fullständiga arkivrekonstruktion, rapportvalidering och artifact-upload var skipped på pull_request-eventet.

Post-merge Completed snapshot storage tests #48177224872, Snapshot storage tests #48177224496 och Pages build/deployment #48177222773 avslutades completed/success. Regional monitor #48177224916 väntar fortfarande bakom tidigare monitor #748. Ingen fullständig offline-kohortrekonstruktion efter merge är ännu verifierad; kör den manuellt via workflow_dispatch.

## 2026-12-08 – PR #1158 mergad; Regional monitor #749 väntar

PR [#1158](https://github.com/dahlinrobert-lgtm/Skog/pull/1158) är mergad i main (merge commit `d9bc9b1e05b0f3dee49214232b8b273b7bb8495e`). Innehållsbaserad jämförelse exkluderar GeoJSON `id` och ArcGIS `OBJECTID`, redovisar identiska omnumrerade poster som `rekeyed_ids` och filtrerar dem från evidensövergångar. Alla PR-kontroller är gröna: #48174823403, #48174823181, #48174823232, #48174823187 och #48174823246.

Post-merge monitor #749 ([run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48175189697)) är pending utan jobb. Monitor #748 ([run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48171539274)) på föregående main-commit kör fortfarande och håller concurrency-gruppen. #748 startade före korrigeringen och använder gammal kod; #749 ska använda den nya. Snapshot-PR [#1137](https://github.com/dahlinrobert-lgtm/Skog/pull/1137) är fortsatt öppen och får inte mergas innan #749 har uppdaterat dataförslaget och verifieringen är klar.

## 2026-12-08 – Utförda avverkningar: ArcGIS OBJECTID-omnumrering

Monitor-körning [#746](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039297) avslutades `completed/success` och skapade/uppdaterade snapshot-PR [#1137](https://github.com/dahlinrobert-lgtm/Skog/pull/1137). Granskning av de två senaste kompletta inventeringarna visade 1 631 features i båda och samma query-scope-fingerprint. 1 057 ID:n skilde sig åt i vardera riktningen, men samtliga 1 631 poster matchade exakt när ArcGIS `OBJECTID` och GeoJSON `id` exkluderades från innehållsfingeravtrycket. Den senaste arkivövergången genererade 27 falska `new_completed_detection_overlap`-händelser på grund av denna omnumrering.

PR [#1158](https://github.com/dahlinrobert-lgtm/Skog/pull/1158) föreslår innehållsbaserad avstämning och separat `rekeyed_ids`-redovisning. PR #1137 ska inte mergas innan korrigeringen har passerat CI, mergats och verifierats i en ny monitor-körning. Två riktade PR-kontroller är gröna (#48174488467 och #48174488386); den bredare Snapshot storage tests #48174488204 kör fortfarande.

## 2026-12-08 – Sentinel acquisition-group coverage: liveverifiering #6 komplett

[Manuell pilotkörning #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095) avslutades `completed/success` på main-commit `b18e0b5b7af094a3c37d15624465f04a58ce1644`. Rapportartifact [ID 16221532782](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095/artifacts/16221532782) har granskats. Den innehåller 5/5 kompletta händelser och 10/10 kompletta inventories för Sentinel-1 GRD och Sentinel-2 L2A, 488 item och 451 acquisition groups. Alla item är `measured`, alla grupper är `measured`, samtliga grupper har 0 ogiltiga item och 100 % uniontäckning av respektive händelsepolygon. Item-ID:n är unika; gruppantal och summerat itemantal är konsekventa. De två partiella S1-itemen i event 6151317 (16,8197 % och 80,6916 %) ingår i en gemensam fyr-item-grupp med 100 % uniontäckning.

Säkerhetsräknare: `metadata_only=true`, `asset_requests=0`, `raster_downloads=0`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`. JSON-rapport 891 850 byte, SHA-256 `4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96`; källsnapshot `20261202T180727Z`.

**Verifieringsgräns:** 100 % avser endast geografisk footprintunion, inte pixelvaliditet, skogsförändring eller avverkningsdatum. Fem händelser i kommun 2580/2582 ger inte nationell validering. Shapely 2.2.0 ger `DeprecationWarning` för `shapely.ops.transform`; hantera separat.

**Nästa steg:** offlineanalys av acquisitions tidsserier och utformning av retrospektiv detektionskohort med oberoende granskade händelsegeometrier och faktiska referensdatum. Asset-/rasteråtkomst kräver separat beslut.

---

## 2026-12-08 – Sentinel acquisition-group coverage PR #1153 mergad

PR [#1153](https://github.com/dahlinrobert-lgtm/Skog/pull/1153) mergades i main med merge commit 2978061d6e70a59730d81c142c219a765a3226d9. Metadata-proben beräknar nu union-footprint per konservativ acquisition group: Sentinel-1 kräver matchande UTC-datum, plattform, omloppsriktning och relativt omlopp; Sentinel-2 använder exakt förvärvstid och plattform. Okänd Sentinel-1-omloppsidentitet ger separata grupper. Geometrier unioneras i EPSG:6933 i minnet; endast härledda mått och metadata sparas. Ogiltig/saknad gruppgeometri ger unavailable.

Offlineanalysen validerar gruppantal och summerar täckningsmått. Regressionstester täcker kompletterande partiella Sentinel-1-footprints och separation av olika relativa omlopp.

**Verifieringsstatus:** PR är mergad och samtliga merge-commit-kontroller är `completed/success`: build #48167702458, test #48167705060 och customer-ui-tests #48167705229. Den nya gruppberäkningen har inte liveverifierats. Ingen ny STAC-fråga, asset-/rasterhämtning, arkivändring, Azure-write eller kundpublicering har utförts.

**Nästa steg:** invänta gröna merge-commit-kontroller. Därefter krävs separat uttryckligt godkännande för metadata-only-liveverifiering. Historisk detektionsstudie kräver därefter oberoende granskade referenshändelser och datum.

---

## 2026-12-08 – Sentinel STAC metadata-only livekörning #5: komplett och footprint-mått verifierade

- Manuell [Sentinel planned-harvest STAC metadata pilot #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48163154584) kördes från `main` på commit `0cf56269b3697b39392c46b1490f3eed1a2c88f5` och avslutades `completed/success` 2026-12-08 21:19 UTC. Jobbet `probe` passerade checkout, Python 3.12.16, installation av beroenden, STAC metadata-probe och artifact-uppladdning.
- Rapportartifact [sentinel-planned-harvest-stac-metadata-report](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48163154584/artifacts/16219341026), artifact ID `16219341026`, 49 905 byte, SHA-256 `c38915bfcb3c1c099c7eca62fc8f5342709b9c5682e380e90298235ed4b168c2`. Artifact har laddats ned och JSON-innehållet granskats.
- Rapporten har `status=complete`, `event_count=5`, urval 2580: 3 och 2582: 2. Alla fem event har status `metadata_inventory_complete`; båda collections `sentinel-1-grd` och `sentinel-2-l2a` har status `complete` för varje event. Samtliga 10 collection/event-inventeringar rapporterar en sida; totalt 488 STAC-item (256 Sentinel-1, 232 Sentinel-2), med 0 dubbletter av item-ID inom varje event/collection.
- Nya coverage-fält finns för samtliga 488 item: `spatial_coverage_status=measured`, `event_polygon_area_m2`, `intersection_area_m2`, `event_polygon_coverage_percent`, `geometry_sha256`. 0 saknade/ej bedömbara värden och 0 saknade täckningsfält. Råa geometrikoordinater finns inte i rapporten.
- Täckningsgrad: 486/488 item har 100 %. Två Sentinel-1-item för event `6151317` har delvis täckning: 16,8197 % respektive 80,6916 %. Alla 232 Sentinel-2-item har 100 %; övriga 254 Sentinel-1-item har 100 %. Medianen är 100 % i båda collections. Detta är geometrisk footprintöverlappning, inte moln-/pixelgiltighet eller bevisad skogsförändring.
- Säkerhetsräknare: `metadata_only=true`, `asset_requests=0`, `raster_downloads=0`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`. Jobbloggen visar endast STAC metadata-probe och artifact-upload. Shapely 2.2.0 gav DeprecationWarning för `shapely.ops.transform`; inget runtime-fel, men bör hanteras separat i framtida underhåll.
- Tidsankaret är fortfarande provisoriskt `Inkomdatum + 42 dagar`, inte faktiskt avverkningsdatum. Rapporten baseras på nationellt arkivs snapshot `20261202T180727Z`, SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- **Bedömning:** den avgränsade Sentinel metadata-integrationen och de nya footprint-täckningsmåtten är nu verifierade live för femhändelseurvalet och båda collections, inklusive fullständig inventeringsstatus/paginering enligt rapporten. Detta verifierar inte asset-/rasteråtkomst, pixelmolnfilter, skogsförändringsklassning eller nationell täckning.
- **Nästa konkreta steg:** analysera de två partiellt täckande Sentinel-1-itemen och bedöm om befintlig sökperiod/urvalsstrategi lämnar spatiala luckor. Behåll metadata-only-gränsen; raster/asset-hämtning, arkivändringar, Azure-write och kundpublicering kräver separat beslut.

---

## 2026-12-08 – Sentinel STAC footprint coverage: PR #1144 post-merge CI godkänd

- PR [#1144](https://github.com/dahlinrobert-lgtm/Skog/pull/1144) är mergad i `main`; merge commit `bd7b9acd4b20fa6ace0e454a8822f609147d89fc`.
- PR-kontrollerna på head `c08ca12ae64e2b809eb29d1fb27114c171b23b03` avslutades `success`: [Snapshot storage tests #48144632074](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144632074) och [Customer UI tests #48144632041](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144632041).
- Samtliga tre post-merge-kontroller på merge commit avslutades också `completed/success`: [Snapshot storage tests #971](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144888788), [Customer UI tests #1299](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144888618) och [Regional forest-change monitoring validation #744](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144888644).
- Implementationen beräknar footprintöverlapp och händelsepolygontäckning i EPSG:6933, sparar härledda areamått/statusorsaker och geometrihash men inte råa koordinater. Saknad/ogiltig geometri blir `unavailable`; giltigt nollöverlapp är mätt 0 %. Offlineanalysen skiljer mellan measured, unavailable och not-reported för bakåtkompatibilitet.
- **Verifieringsgräns:** merge och CI är verifierade, men de nya täckningsmåtten har ännu inte verifierats mot en ny komplett Sentinel-liveinventering. Tidigare metadata-only-livekörning verifierar inte den nya implementationen.
- **Säkerhetsgräns:** ingen ny STAC-livekörning, asset-/rasterhämtning, arkivändring, Azure write eller kundpublicering har utförts i samband med PR #1144 eller post-merge-kontrollerna.
- **Nästa konkreta steg:** invänta separat uttryckligt godkännande innan en manuell metadata-only-livekörning startas med `confirm_metadata_only_probe=true`. Efter körningen granskas fullständighet för samtliga fem händelser och båda collections samt täckningsfält och säkerhetsräknare. Sentinel-integrationen markeras inte som verifierad förrän hela livekörningen uppfyller kriterierna.

---

## 2026-12-08 – PR #1149 mergad och post-merge-kontroller uppdaterade

- PR [#1149](https://github.com/dahlinrobert-lgtm/Skog/pull/1149) mergades i `main` 2026-12-08 20:56:33 UTC. Merge commit: `3ce79935b2315ed2228627f2d01eae405db08f4f`. PR:en uppdaterade de tre projektstatusdokumenten med verifieringen av PR #1148.
- PR #1149:s [Customer UI tests #48159202067](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159202067) avslutades `completed/success`.
- Post-merge-kontroller för PR #1148 på commit `2ccaaedaa87ea828164cfb9f817738d6a0407d4b`: [Snapshot storage tests #48159039236](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039236), [Customer UI tests #48159039240](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039240) och [Pages build/deployment #48159039027](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039027) är `completed/success`. [Regional forest-change monitoring validation #48159039297](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039297) är fortfarande `pending` vid senaste kontrollen; den får inte räknas som godkänd.
- Därmed är PR #1148:s diagnostikändring och PR #1149:s dokumentationsändring mergade. Den tidigare spatialpilotens rotorsak är fortfarande inte fastställd. Ingen ny Lantmäteriet-hämtning eller spatialpilot har körts; den låsta baslinjen är oförändrad och inga Azure writes, beständiga matchningslagringar eller kundpubliceringar har utförts.
- **Nästa steg:** invänta/undersök varför Regional validation #48159039297 fortfarande är pending. Först därefter bedöms om ytterligare read-only verifiering behövs. En ny verklig Lantmäteriet-pilot kräver separat uttryckligt godkännande.

---

## 2026-12-08 – PR #1148 mergad: säker feature-/proveniensdiagnostik

- PR [#1148](https://github.com/dahlinrobert-lgtm/Skog/pull/1148) är mergad i `main` 2026-12-08 20:54:05 UTC. Merge commit: `2ccaaedaa87ea828164cfb9f817738d6a0407d4b`.
- PR-CI [Lantmäteriet GeoPackage validation tests #48158737117](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48158737117) avslutades `completed/success`. Checkout, Python setup, pinnade geospatiala QA-beroenden, Azure Blob SDK och syntetiska GeoPackage-/geometri-QA-tester passerade.
- Ändringen inför explicita, sanerade diagnostikfaser för ogiltig feature collection, tom featuremängd, ogiltig featurepost/proveniens, provenienskonflikt och kommunkod utanför godkänd omfattning. Oklassificerade fel i arkivläsaren särskiljs från kända arkiv-/GeoPackage-fel. Fyra regressionstester täcker tom lista, felaktig collection, provenienskonflikt och giltig proveniens.
- Diagnostiken exponerar inte fastighetsreferenser, feature-ID:n, hashvärden, lokala sökvägar eller undantagsmeddelanden. Ändringen förbättrar felavgränsningen men fastställer inte rotorsaken till tidigare spatialpilot #4; den körningens fel är fortsatt inte klassificerat på den nya detaljnivån.
- Post-merge Customer UI tests [#48159039240](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039240) var `in_progress` vid senaste kontrollen. Regional forest-change monitoring validation [#48159039297](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039297) var `pending`; dessa post-merge-kontroller är ännu inte verifierade som gröna.
- Ingen ny Lantmäteriet-hämtning eller spatialpilot har körts. Baslinjen `20261202T180727Z` (2580=692, 2582=939, totalt 1 631; SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`) är oförändrad. Ingen Azure-write, beständig matchningslagring eller kundpublicering.
- **Nästa steg:** kontrollera post-merge Customer UI och Regional validation. Därefter kan en ny verklig Lantmäteriet-pilot övervägas endast efter separat uttryckligt godkännande; använd de nya diagnostikfaserna för att avgöra om den tidigare läsfasen fortfarande fallerar.

---

## 2026-12-08 – Spatialpilot #4: sanerad feature-/proveniensdiagnostik

- Körning [#48157286024](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48157286024) på main-commit `520fe5d7da8888bf583bccdf136013b19eea73f6` misslyckades vid `read_validated_package_features` för 2580 med `RuntimeError`. Checkout, Python 3.12.16 och pinnade beroenden passerade; inga artifacts skapades.
- Den befintliga läsaren skiljer redan på arkiv- och GeoPackage-subfaser. Pilotens efterkontroller av tom featurelista och featureproveniens saknade däremot särskilda felmarkörer. Ny PR-branch lägger till säkra faser för tom/ogiltig feature collection, ogiltig provenance, provenienskonflikt och kommunkod utanför godkänd omfattning samt särskiljer oklassificerade läsarfel.
- Felrapporten ska endast innehålla fas, felklass, kommunkod och befintliga säkerhetsräknare. Inga feature-ID:n, fastighetsreferenser, hashvärden, lokala sökvägar eller undantagsmeddelanden exponeras.
- Detta fastställer inte rotorsaken till körning #4; den gamla loggen saknar information för att skilja mellan de möjliga efterkontrollerna. Ingen ny Lantmäteriet-hämtning eller spatialpilot har körts. PR-CI återstår.
- Baslinjen och originaldata är oförändrade: snapshot `20261202T180727Z`, 2580=692, 2582=939, totalt 1 631. Ingen Azure-write eller kundpublicering.

---

## 2026-12-08 – PR #1146 mergad och lokal fullständig ZIP-diagnostik genomförd

- PR [#1146](https://github.com/dahlinrobert-lgtm/Skog/pull/1146) är mergad i `main` 2026-12-08 20:37:36 UTC. Merge commit: `efe5016b8c2f7cdc11446f5b98594881d6580e81`.
- PR-CI för [Lantmäteriet GeoPackage validation tests #48155658664](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48155658664) avslutades `completed/success`. Jobbet installerade `requirements-lantmateriet-qa.txt` och körde den utökade syntetiska testsviten, inklusive `tests.test_diagnose_lantmateriet_local_archive`. [Snapshot storage tests #48155658676](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48155658676) passerade också före merge.
- Post-merge [Snapshot storage tests #48155920092](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48155920092) avslutades `completed/success`. Regional validation #48155920102 var `pending` vid kontrollen; den är inte ett krav för ZIP-diagnostikens resultat.
- Användarens uppladdade `fastighetsindelning_kn2580(2).zip` matchar den tidigare verifierade originalkopian: 28 033 470 byte, SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`. ZIP CRC passerade; en GeoPackage-medlem i arkivroten, 74 293 248 byte. Hash och storlek var oförändrade efter diagnostiken.
- Full schema-/arkivvalidering gav `status=complete`, schema v1, 7 lager, 208 930 rader totalt, SQLite integrity `ok`. Outrettrelationen: 713/713 kopplade poster, 0 orphan, 713 outrett-polygoner och 0 olänkade outrett-polygoner.
- Produktionsläsarens funktioner läste 34 599 features från `registerenhetsomradesyta`; samtliga var Polygon. 0 tomma och 0 ogiltiga geometrier. Objekttyper: 32 336 `fastighetsområde`, 1 517 `samfällighetsområde`, 713 outrett (224 fastighetsområde + 489 samfällighetsområde), 17 `sämjedelad fastighet`, 10 `fastighetsutrymme` och 6 `fiskesamfällighet`. Läsarens semantiska klassning gav 32 336 eligible, 1 517 shared_property, 713 outrett, 17 other_or_unclassified, 10 3d och 6 fishery.
- **Miljöreservation:** den lokala körningen genomfördes i Python 3.13.5 med NumPy 2.3.5, Shapely 2.1.2 och pyproj 3.7.2. Projektets QA-workflow använder Python 3.12 och Shapely 2.2.0. Därför är ZIP-/schema-/läsarresultatet verifierat på den befintliga filen, men den lokala körningen är inte en full reproduktion i exakt QA-runtime. PR-CI verifierar de syntetiska testerna i den pinnade QA-miljön; original-ZIP:en kördes inte i GitHub Actions.
- Diagnostiken utfördes read-only: 0 nätverksanrop, 0 Azure writes, 0 beständiga utdata, ingen baslinjeläsning, ingen spatial matchning och ingen kundpublicering. Original-ZIP:en och baslinjen är oförändrade.
- **Slutsats:** det tidigare felet i Actions har inte reproducerats av den fullständiga lokala valideringen/läsningen mot den befintliga Luleå-ZIP:en. Det visar att paketet kan valideras och läsas med projektets schema och läsarlogik i den lokala miljön. Det fastställer inte rotorsaken till tidigare Actions-fel och verifierar inte spatial matchningsgrad.
- **Nästa steg / spärr:** ingen ny Lantmäteriet-hämtning eller spatialpilot startas automatiskt. Om spatial matchning ska provas igen krävs separat uttryckligt godkännande. Använd fortsatt baslinje snapshot `20261202T180727Z`: Luleå 692 + Boden 939 = 1 631, SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.

---

## 2026-12-08 – Lantmäteriet ZIP-filnamn #1142: post-merge verifiering

- PR [#1142](https://github.com/dahlinrobert-lgtm/Skog/pull/1142) är mergad i `main` (merge commit `af2e56a163a49f1ba2537ca7176ba34fe7bd527c`). Läsaren accepterar nu en verifierad Windows-dubblettsuffixform som `fastighetsindelning_kn2580(1).zip` endast med explicit, matchande validerad kommunkod. Kodkonflikter och saknad/ogiltig explicit kod avvisas.
- Post-merge [Snapshot storage tests #968](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144071617) är `completed/success`; hela unittest-samlingen passerade.
- Post-merge [Regional forest-change monitoring validation #742](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144071708) är `completed/success`; samtliga monitorsteg passerade, inklusive historikrestore/persistens, monitoranalys, event bundle och snapshot-PR.
- Lokal isolerad reproduktion på befintlig ZIP-kopia: ZIP SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`; valideringsstatus `complete`; 7 lager/208 930 rader; 34 599 ytskiktsfeatures; 713/713 outrettrelationer länkade och 0 orphan; 0 ogiltiga geometrier i ytskiktet. Detta var inte direkt körning av projektmodulerna och ska inte beskrivas som fullständig lokal projektvalidering.
- Den lokala miljön hade Shapely 2.1.2 jämfört med projektets QA-pin 2.2.0. Ingen spatial matchningsgrad har därmed verifierats.
- Ingen ny Lantmäteriet-hämtning eller verklig pilot har gjorts. Baslinjen och originaldata är oförändrade: snapshot `20261202T180727Z`, 2580=692, 2582=939, totalt 1 631, SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. Ingen Azure-write eller kundpublicering.
- **Nästa steg:** pilotspärren kvarstår. Endast lokala/syntetiska tester utan nätverksanrop får fortsätta utan nytt godkännande.

---

## 2026-12-08 – Sentinel STAC footprint coverage implementation

- PR #1143 är mergad i `main` (merge commit `c68ca17896310430270a4b464f2cd26881f0af9d`). Post-merge Snapshot storage tests #969 passerade hela unittest-samlingen och Customer UI tests #1297 passerade. Regional validation #743 var ännu pending vid dokumentationstillfället.
- Ny branch `feat/sentinel-footprint-coverage-metrics` implementerar nästa steg: beräkning av STAC-item-footprintens skärningsarea och täckningsandel av händelsepolygonen direkt i metadata-proben.
- Båda geometrierna projiceras till lika-area CRS EPSG:6933 före areaberäkning. Rapporten behåller endast händelsepolygonens area, skärningsarea, täckningsprocent, status-/orsakskod och befintlig geometrihash; råa koordinater sparas inte.
- Saknad, tom, ogiltig eller icke-polygon geometri samt misslyckad overlay ger `spatial_coverage_status=unavailable`. Ingen automatisk geometri-reparation görs. Giltig geometri utan överlapp ger ett mätt värde på 0 procent.
- Offline-analysverktyget summerar nu antal mätta/ej bedömbara täckningsvärden och median täckningsgrad per collection. Äldre rapporter utan fälten klassas som ej rapporterade, inte som noll.
- Regressionstester tillagda för fullständig, partiell och nollöverlappning, saknad/ogiltig geometri, frånvaro av råa koordinater i kompakt rapport samt summering av nya och äldre rapportformat.
- **Verifieringsgräns:** implementationen är ännu inte liveverifierad. PR-CI för den nya branchen återstår. En ny metadata-only-livekörning kräver separat godkännande; inga asset-/rasterhämtningar, arkivändringar, Azure writes eller kundpublicering.
- **Nästa steg:** invänta grön PR-CI, mergea implementationen och därefter begära separat godkännande för en ny metadata-only-körning för att verifiera de nya täckningsfälten på femhändelseurvalet.

---

## 2026-12-08 – Sentinel STAC metadataanalys och nästa spatiala steg

- PR #1141 är mergad; post-merge Customer UI tests #1295 passerade.
- Den befintliga rapportartefakten från Sentinel livekörning #4 analyserades offline. 5 händelser, 256 Sentinel-1 GRD-item och 232 Sentinel-2 L2A-item; samtliga 488 poster har acquisition timestamp.
- Mellan unika observationsdagar var maximalt datumgap 3 dagar i båda collections för samtliga fem händelser. Sentinel-1 hade 24–48 unika observationsdagar per händelse; Sentinel-2 hade 23–40.
- Sentinel-2 `eo:cloud_cover` finns för 232/232 item. Medianen är 68,8 % på scenivå; 47/232 har scenmolntäcke <=20 %, 74/232 <=40 % och 107/232 <=60 %. Detta är scenövergripande metadata, inte molntäcke över avverkningspolygonen.
- Rapporten innehåller bbox och geometrihash men inte STAC-itemgeometrins koordinater. Exakt polygon-/scenöverlapp kan därför inte räknas ut från den befintliga artefakten. STAC `intersects` bekräftar endast att footprinten skär händelsepolygonen.
- Ny offline-analys finns i `docs/SENTINEL_METADATA_ANALYSIS.md`, med reproducerbar validator/sammanfattare `scripts/analyze_sentinel_metadata_inventory.py` och regressionstester `tests/test_analyze_sentinel_metadata_inventory.py`.
- **Nästa steg:** förbättra metadata-proben så att den beräknar scen-footprintens skärningsarea och täckningsandel av händelsepolygonen medan itemgeometrin finns i minnet. Behåll bara härledda areamått och geometrihash i rapporten. Saknad/ogiltig geometri ska redovisas som ej bedömbar, aldrig lagas tyst eller räknas som full täckning. Ingen asset-/rasterhämtning eller ny livekörning utan separat godkännande.
- Tidsankaret `Inkomdatum + 42 dagar` är fortsatt provisoriskt och får inte tolkas som faktiskt avverkningsdatum.

---

## 2026-12-08 – Sentinel STAC metadata-only liveverifiering godkänd

- Manuell GitHub Actions-körning [Sentinel planned-harvest STAC metadata pilot #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48141787069) avslutades `completed/success` på `main`, commit `80f726591d36abddc93b29abb81c741800d1983b`.
- Jobbet `probe` passerade checkout, Python 3.12, installation av pinnade beroenden, urval från komplett nationellt arkiv, STAC metadatafrågor och artifact-uppladdning. Bekräftelsegrinden hoppades över eftersom `confirm_metadata_only_probe=true`.
- Rapportartifact [sentinel-planned-harvest-stac-metadata-report](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48141787069/artifacts/16208180239) är uppladdad (47 772 byte), skapad 2026-12-08 19:28:20 UTC. Artifactens SHA-256 enligt GitHub: `7f72809beeafc3d8f3614a71e07e827cf5ea48415da280a46d908aba9e457742`. Nedladdad rapportfil SHA-256: `da15cd63d7841a2dcb5dc31193bc1131f0d7bfbb307db577c7576874447de76e`.
- Rapporten anger `status=complete`, `event_count=5`, urvalsmetod `deterministic_area_quantiles_by_municipality`, 3 händelser för Luleå 2580 och 2 för Boden 2582. Källbaslinjen är snapshot `20261202T180727Z`, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Båda collections inventerades komplett för samtliga fem händelser: `sentinel-1-grd` och `sentinel-2-l2a`. Varje sökning avslutades efter en sida. Itemantal per händelse: 57+52, 29+34, 59+30, 55+50 och 56+66; totalt 488 itemposter. För varje collection stämmer `item_count` med listans längd; samtliga itemposter har ifyllda, unika item-ID:n inom respektive resultatlista. Inga händelser eller collections är `partial`.
- Säkerhetsgränser i rapporten: `metadata_only=true`, `asset_requests=0`, `raster_downloads=0`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`. Workflowet avvisar redirects, pagineringsloopar och sidtak som annars skulle ge ofullständigt resultat; samtliga tio frågor returnerade en enda sida och fullständiga itemlistor.
- **Verifieringsbeslut:** Sentinel STAC metadata-only-integrationen är liveverifierad för det avgränsade deterministiska 5-händelseurvalet och de två angivna collections. Detta verifierar metadataåtkomst och fullständig inventering för just denna pilot, inte generell tillgänglighet för alla händelser eller ett produktionsflöde för skogsavverkningsdetektion.
- **Tidsmodellens begränsning:** sökfönstren använder `Inkomdatum + 42 dagar` som provisoriskt ankare. Det är inte ett verifierat planerat eller faktiskt avverkningsdatum. Rapporten innehåller metadata och footprintar, inte pixelanalys eller bevis för faktisk förändring i skogen.
- **Nästa steg:** analysera metadataresultaten mot pilotens tidsmodell och utforma separat read-only geospatial/temporär täckningsanalys för de fem händelserna. Ingen asset-/rasterhämtning, arkivändring, Azure-write eller kundpublicering utan separat avgränsning och godkännande.
- Äldre noteringar längre ned om att Sentinel-liveinventeringen väntade på godkännande är historiska och ersätts av denna verifierade status.

---

## 2026-12-08 – Lokal granskning av befintligt Luleåpaket

- Uppladdad ZIP-kopia matchar tidigare dokumenterad fil: 28 033 470 byte, SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`. ZIP CRC passerade och innehåller en GeoPackage-medlem i arkivroten.
- SQLite integrity check är `ok`; sju datalager finns. `registerenhetsomradesyta`: 34 599 Polygon-features, EPSG:3006. Samtliga geometrier kunde avkodas med projektets GeoPackage-header/WKB-logik; 0 tomma och 0 ogiltiga geometrier i lagret. Pyogrio kunde läsa samtliga 34 599 rader.
- Läsarens relevanta SQL-frågor fungerade. 713 outrett-referenser motsvarar 713 outrett-polygoner; 0 orphan relationer. De 713 polygonerna saknar `registerenhetsreferens` och kopplas via `objektidentitet` till relationstabellen.
- **Tolkning:** felet i tidigare Actions-körningar har inte reproducerats på den uppladdade kopian med dessa lokala kontroller. Full `validate_archive` och full `read_parcels_from_archive` har ännu inte körts lokalt. Ingen rotorsak är fastställd.
- Ingen ny nedladdning eller livepilot. Baslinje och originaldata oförändrade.
- **Nästa steg:** kör projektets fullständiga validator och arkivläsare lokalt mot befintlig kopia, utan nätverksanrop.

---

## 2026-12-08 – PR #1136 post-merge verifierad; historiska pilotloggar ger ingen subfas

- PR [#1136](https://github.com/dahlinrobert-lgtm/Skog/pull/1136) är mergad i `main` (merge commit `f375cbad3d025f511ba683eb4cbc4d2246a9add2`). PR-CI och samtliga tre post-merge-kontroller passerade: [Snapshot storage tests #965](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48120346090), [Customer UI tests #1287](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48120346105), [Regional validation #741](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48120346047).
- Jobbloggar och artifactinventering för [#48117768901](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48117768901) och [#48098973424](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48098973424) kontrollerades. Båda saknar artifacts. Båda nådde `Run bounded ephemeral spatial matching` och rapporterade `RuntimeError`, `read_validated_package_features`, kommun 2580. Checkout, Python och beroendeinstallation passerade.
- De två körningarna kördes på äldre commits före #1136. De har därför inte de nya subfasmarkörerna och kan inte användas för att identifiera exakt arkivoperation. Ingen spatial matchning slutfördes och inga matchningsresultat finns.
- PR #1136:s säkra arkivdiagnostik är mergad och CI-verifierad. Verklig paketrotorsak är fortfarande okänd.
- **Status:** ingen ny Lantmäteriet-hämtning eller pilot har startats. Baslinjen 1 631 händelser och originaldata är oförändrade.
- **Nästa steg:** respektera spärren mot ny verklig pilot. Undersök endast redan tillgänglig lokal originalkopia av kommun 2580 om den finns. Om den saknas krävs ett nytt uttryckligt beslut innan en diagnostisk livekörning får startas.

---

## 2026-12-08 – Sentinel STAC retryfix #1135: post-merge CI godkänd

- PR [#1135](https://github.com/dahlinrobert-lgtm/Skog/pull/1135) är mergad i `main`. Merge commit: `c8605fa3e50c8b78544e1426a20114cf5ffe4bec`.
- Samtliga fyra post-merge CI-körningar på merge commit avslutades `completed/success`:
  - [Build](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48118416953): build, statusrapport och deploy passerade.
  - [Skogskoll customer UI tests #1283](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48118420068): `customer-ui-tests` passerade.
  - [Snapshot storage tests #963](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48118420219): `test` passerade.
  - [Regional forest-change monitoring validation #740](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48118419812): `monitor` passerade.
- Retryfixen begränsar omförsök till HTTP 429 och 500/502/503/504, respekterar `Retry-After` med 120 sekunders tak och använder exponentiell backoff med jitter när headern saknas. Högst tre omförsök görs efter första försöket; permanenta 4xx återförsöks inte.
- **Verifieringsstatus:** PR #1135 och post-merge CI är godkända. Detta verifierar implementationens bygg-/testkontroller, inte att Sentinel STAC-liveinventeringen fungerar komplett.
- **Nästa steg:** genomför separat manuell metadata-only-livekörning av `.github/workflows/sentinel-planned-harvest-stac-pilot.yml` först efter uttryckligt godkännande. Workflowet kräver `confirm_metadata_only_probe=true`. Granska rapporten för `status=complete`, `event_count=5`, båda collections per händelse, fullständig paginering och säkerhetsräknare. Ingen asset-/rasterhämtning, arkivändring, Azure-write eller kundpublicering.
- Tidigare avsnitt längre ned som beskriver PR #1135 som öppen, CI som pågående eller merge som framtida är historiska statusnoteringar och ersätts av denna efterkontroll.

---

## 2026-12-08 – Spatialpilot #3 och ny diagnostikgren

- [Spatialpilot #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48117768901) misslyckades i läsfasen för Luleåpaketet på commit `3fc603fb1d1b4996b9fe4eff46ac63417cedc127`. Den körningen inträffade före merge av PR #921.
- Ingen spatial matchning slutfördes. Baslinjen 1 631 händelser (2580: 692; 2582: 939) är oförändrad och inga matchningsresultat finns.
- Kodgranskningen identifierade att arkivläsningens ZIP-validering, SHA-256, kommunupplösning, medlemsurval och extrahering saknade egna säkra subfasmarkörer. SQLite-close kunde också maskera ett tidigare fel.
- Separat branch `fix/cadastre-archive-read-diagnostics-20261208` inför säker subfasdiagnostik och syntetiska tester. Inga valideringskrav eller källdata ändras.
- PR #1134 och snapshot-PR #921 är mergade. Ingen ny Lantmäteriet-hämtning eller spatialpilot har gjorts.
- **Status:** diagnostikimplementation och tester väntar på GitHub CI. Ingen rotorsak i själva paketet är ännu fastställd.
- **Nästa steg:** få hela testsviten och PR-CI gröna innan någon ny verklig pilot övervägs.

---

## 2026-12-08 – Efterkontroll efter PR #1133

- PR [#1133](https://github.com/dahlinrobert-lgtm/Skog/pull/1133) är mergad i `main`, merge commit `3fc603fb1d1b4996b9fe4eff46ac63417cedc127`.
- [Snapshot storage tests #958](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48101311773) passerade på merge commit. Jobbet körde hela `python -m unittest discover -s tests -v`, vilket inkluderar de nya regressionstesterna för GeoPackage-läsarens säkra subfasdiagnostik.
- [Customer UI tests #1277](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48101311708) passerade på samma merge commit.
- Regional [#737](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48100269263) passerade samtliga steg på föregående commit `918c404e36ccbd695744d9965f6eb6b05ad38c8d`. Den verifierar regional monitorfunktionalitet men inte den nya GeoPackage-läsningen.
- Regional #738 på merge commit #1133 avbröts innan jobbstart (`cancelled`). Ingen ny full regional körning bedöms behövas eftersom #737 verifierade monitorflödet och #958 verifierade hela testsamlingen efter #1133.
- [Snapshot-PR #921](https://github.com/dahlinrobert-lgtm/Skog/pull/921) är öppen efter #737. Den innehåller nya snapshot- och scene-indexdata och måste granskas separat före eventuell merge.
- **Nästa steg:** genomför den manuella read-only spatialpiloten för Luleå/Boden med båda workflowbekräftelserna. Den använder fasta 1 631 händelser och färska temporära Lantmäteriet-anrop. Inga Azure writes eller kundpublicering.
## 2026-12-08 – Sentinel STAC 429: kontrollerad retry på separat branch

- Livekörning [#48113956663](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48113956663), försök #3 på commit `3fc603fb1d1b4996b9fe4eff46ac63417cedc127`, passerade checkout, Python och beroenden men avbröts i `stac_search`: HTTP 429 för `sentinel-1-grd`, sida 1, händelseposition 3.
- Felet är en tillfällig hastighetsbegränsning i STAC-tjänsten. Det är inte ett fel i arkivrekonstruktionen eller installationen. Rapportsteget hoppades över; körningen ger ingen komplett sceninventering.
- Säkerhetsgränser verifierade i runnerlogg: 0 asset-anrop, 0 rasterhämtningar, ingen arkivändring, 0 Azure writes och ingen kundpublicering.
- Ny branch `fix/sentinel-stac-rate-limit-retry` inför begränsade omförsök för HTTP 429 och 500/502/503/504. `Retry-After` respekteras (max 120 sekunder); annars används exponentiell backoff med jitter. Högst tre omförsök utöver första anropet. Permanenta 4xx-fel återförsöks inte.
- Samtliga försök använder samma read-only metadatafråga; inga parallella anrop, asset-GET eller rasterhämtningar införs. Om alla försök misslyckas fortsätter befintlig fail-closed-diagnostik.
- Regressionstester tillagda för 429→success, uttömda 503-försök, permanent 400 och övre gräns för Retry-After.
- **Verifieringsstatus:** implementation och tester är committade på separat branch; GitHub CI/PR-kontroller ska avgöra om ändringen är godkänd. Ingen liveomkörning är gjord.
- **Nästa steg:** granska och mergea PR först efter grön CI. Kör därefter metadata-only-piloten manuellt; granska rapportens fullständighet och säkerhetsräknare innan några slutsatser dras.

---

## 2026-12-08 – Lantmäteriet spatialpilot #2: läsfel ännu inte rotorsaksbestämt

- Körning [#48098973424](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48098973424) passerade checkout och beroendeinstallation men misslyckades vid läsning av validerade GeoPackage-features för 2580. Status `failed_closed`; 0 Azure writes och ingen kundpublicering. Spatial matchning utfördes inte.
- Schema v1 och strukturvalidatorn visar att `outrettomradesinformation` är en förväntad tabell med `omradesreferens` och `registerenhetsomradesytaid`. Tidigare dokumenterade paketkontroller omfattade 2580 och 2582. Därför finns inget stöd för att ange en saknad tabell som rotorsak.
- Exakt läsoperation är ännu okänd eftersom den nuvarande runnern endast loggar fas och undantagstyp. PR-branch `fix/cadastre-package-read-diagnostics` inför säkra subfaser och tester utan att exponera undantagsmeddelanden eller identifierare.
- **Status:** ingen matchningsstatistik finns. Ny pilotkörning ska ske först efter att diagnostik-PR:n passerat och mergats; därefter görs en riktad korrigering utifrån den identifierade subfasen.

---

## 2026-12-08 – PR #1135: första CI-utfall för retryfixen

- PR [#1135](https://github.com/dahlinrobert-lgtm/Skog/pull/1135) har nuvarande head `ac393ca833793579abc3c736947cf50249ebc337`.
- Snapshot storage tests [#960](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48115504199) kördes på senaste head och misslyckades i två testassertioner i `tests/test_probe_sentinel_planned_harvest_stac.py`. Totalt 767 tester kördes; 765 passerade.
- Den befintliga 429-testen hade en gammal förväntan om ett enda HTTP-anrop; retryfixen ska göra fyra försök innan fail-closed. Testet förväntar nu fyra anrop och tre väntesteg.
- 503-testets förväntade jitterade backoff-värden korrigeras till `1.5, 2.5, 4.5` (retry-index 0, 1, 2). Produktionskodens retrybeteende ändras inte.
- Kund-UI-testet [#48115504255](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48115504255) passerade på samma PR-head.
- **Verifieringsstatus:** PR #1135 är öppen och inte mergad. CI är inte grön ännu. Ingen ny Sentinel-livekörning har gjorts; integrationen är inte verifierad.
- **Beslutad verifieringsgräns:** Sentinel-integrationen får inte beskrivas som verifierad förrän en komplett lyckad livekörning har inventerat alla fem utvalda händelser och båda collections per händelse utan trunkering eller ofullständig paginering. Metadata-only-gränsen kvarstår: inga asset-/rasterhämtningar, arkivändringar, Azure writes eller kundpublicering.
- **Nästa steg:** korrigera endast testförväntningarna, få full CI grön på exakt PR-head, mergea först därefter och genomför separat manuell livekörning. Granska rapportens status, event_count=5 och fullständighet per collection innan verifieringsstatus ändras.

## 2026-12-08 – Sentinel STAC HTTP-diagnostik efter liveförsök #2

- [Sentinel planned-harvest STAC metadata pilot #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48098443247) kördes manuellt på `main`, commit `c2b2b82553310c6d88f3195a4c0e8d62998da57d`.
- Beroendeinstallationen och modulstarten passerade. Händelseurvalet startade och en STAC-förfrågan gav `HTTPError`; körningen avbröts fail-closed innan metadataresultat kunde skapas. Importfelet från körning #1 var alltså inte längre aktuellt.
- Säkerhetsräknare: 0 asset-anrop, 0 rasterhämtningar, ingen arkivändring, 0 Azure writes och ingen kundpublicering. Ingen sceninventering kan ännu redovisas.
- Den befintliga felhanteringen dolde HTTP-status och sökkontext. Diagnostikändringen exponerar endast fas, collection, sidnummer, HTTP-metod, statuskod och händelseposition. URL:er, parametrar, svarskroppar och källidentifierare exponeras inte.
- Regressionstester täcker HTTP 400, 429 och 503 samt säker diagnostik och avbruten paginering.
- **Nästa steg:** invänta grön CI, mergea PR och kör därefter metadata-only-workflowet manuellt igen. Ingen rasterhämtning eller fastighetsmatchning ingår.

---

## 2026-12-07 – Korrigering av spatialpilotens temporära paketläsning (PR #1127)

## 2026-12-07 – Förtydligande av ärende- och fastighetssemantik

- Avverkningshändelser behåller sin separata källidentitet. Närhet, samma entreprenör eller samordnad resursanvändning får inte användas för att slå ihop händelser.
- Den nuvarande nationella pilotens attribut-allowlist innehåller ingen verifierad fastighetsreferens från själva anmälan. `Beteckn` är händelse-/ärendeidentitet. Spatial matchning ger därför fastighetskandidater, inte bevis för vilken fastighet anmälaren angett.
- Föreslagen analysnivå: primär geometrisk kandidat = den unika fastighetsreferens som täcker störst del av händelsepolygonen; övriga fastigheter bevaras som sekundära överlapp. 99/1 är ett tydligt dominansfall, medan nära fördelningar ska kunna flaggas som tvetydiga.
- Ingen numerisk dominansmarginal är fastställd. Överlapp mellan områdesfeatures ska inte dubbelräknas och andelar får inte tvingas summera till 100 %. Källgeometrier och proveniens bevaras.
- Detta är ett dokumenterat analysbeslut; implementation och verkliga matchningsresultat återstår. Inga rättigheter, ägaruppgifter eller kundvisningsanspråk ändras.


- PR [#1127](https://github.com/dahlinrobert-lgtm/Skog/pull/1127) är mergad i `main` 2026-12-07 22:01 UTC. Merge commit: `360d2d6a665dcb469c97abefe2191bc92d351666`.
- Rotorsak till den första spatialpilotens `ValueError` verifierad: den avgränsade nedladdaren skapar temporära paket som `2580.zip`/`2582.zip`, medan matcharens arkivläsare tidigare krävde det kanoniska filnamnsprefixet `fastighetsindelning_kn`.
- `read_parcels_from_archive` accepterar nu icke-kanoniska temporärnamn endast när den redan validerade kommun-koden skickas explicit från nedladdningsflödet. Kanoniska filnamn kontrolleras fortsatt mot eventuell explicit kod.
- Säker fasdiagnostik rapporterar fas, undantagstyp och vid behov kommunnummer; undantagsmeddelanden, URL:er, hashvärden och händelse-/fastighetsidentifierare exponeras inte.
- Regressionstester tillagda för temporära filnamn, saknad explicit kommun-kod, kodkonflikt och säker felrapportering.
- **Verifieringsstatus:** PR #1127 mergad. Post-merge Snapshot storage tests [#47929482778](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47929482778) kör fortfarande; Regional forest-change monitoring validation [#47929483036](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47929483036) är ännu pending vid kontrollen. Inga gröna post-merge-resultat kan ännu bekräftas.
- **Ej genomfört:** ingen ny fullständig spatial matchning har körts efter korrigeringen. Inga matchningsgrader är kända.
- **Nästa konkreta steg:** verifiera att post-merge CI är grön. Därefter körs `.github/workflows/cadastre-spatial-matching-pilot.yml` manuellt på `main` med både `confirm_spatial_match=true` och `confirm_download=true`. Granska endast den aggregerade rapporten. Inga Azure writes, beständiga matchningsresultat eller kundpublicering ingår.

---

## 2026-12-07 – Spatial fastighetspilot mergad (PR #1123)

- PR [#1123](https://github.com/dahlinrobert-lgtm/Skog/pull/1123) är mergad till `main`, merge commit `458b2f2488ef6599aa1240e3aba8da5cf462ae6c`.
- Workflow `.github/workflows/cadastre-spatial-matching-pilot.yml` och runner `scripts/cadastre_spatial_matching_pilot.py` finns på `main`.
- Låst underlag: snapshot `20261202T180727Z`, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, Luleå 692, Boden 939, totalt 1 631 polygonhändelser.
- Workflowet kräver båda manuella bekräftelserna och har read-only repository-permission. Inga Azure writes, artifacts, beständiga resultat eller kundpublicering.
- **Status:** implementation mergad; verklig spatial matchning och matchningsgrader är ännu inte verifierade. Post-merge CI kör fortfarande.
- **Nästa steg:** invänta grön post-merge CI och kör därefter manuellt med båda bekräftelserna.

---

## 2026-12-07 – Sammanhängande read-only spatialpilot för 1 631 händelser (PR-branch)

- PR-branch `feat/cadastre-full-spatial-pilot-1631` lägger till `.github/workflows/cadastre-spatial-matching-pilot.yml` och `scripts/cadastre_spatial_matching_pilot.py`.
- Piloten låser det nationella händelseunderlaget till snapshot `20261202T180727Z`, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, 692 händelser i 2580 och 939 i 2582. Avvikande snapshot/hash/antal ger fail-closed.
- Kommunpaketen hämtas temporärt från Lantmäteriet och matchas innan tempkatalogen städas. Befintlig paketvalidering och read-only geometrisk QA måste vara kompletta.
- Rapporteringen är aggregerad: status och kandidater per kommun, flera referenser, omatchade händelser, gränskontakter, undertröskel och semantiska exkluderingar. Inga händelse-ID, registerenhetsreferenser, FID eller asset-URL:er skrivs ut.
- Workflowet kräver två separata manuella bekräftelser och har endast read-only repository-permission. Inga artifacts, Azure writes, beständiga matchningsresultat eller kundpublicering.
- **Status:** implementation på PR-branch; ingen live spatial matchning och inga matchningsgrader verifierade ännu. Riktade tester/CI återstår.
- **Nästa steg:** merge efter grön CI och därefter manuell dispatch med båda bekräftelserna. Granska rapportens fullständighet och specialfall innan någon fortsatt produktbedömning.

---

## 2026-12-07 – Fastighetskandidatgruppering i matcharen (PR #1121)
## 2026-12-07 – Sentinel STAC metadata-pilot mergad (PR #1124)

PR [#1124](https://github.com/dahlinrobert-lgtm/Skog/pull/1124) är mergad till `main` i commit [`f174620b43c676f568ae7bc8c89b387201de61d8`](https://github.com/dahlinrobert-lgtm/Skog/commit/f174620b43c676f568ae7bc8c89b387201de61d8).

- `scripts/probe_sentinel_planned_harvest_stac.py` väljer fem verkliga polygoner deterministiskt och arealstratifierat: 3 × Luleå (2580), 2 × Boden (2582).
- Per polygon söks Sentinel-1 GRD och Sentinel-2 L2A via Copernicus STAC `intersects`.
- Tidsankare `Inkomdatum + 42 dagar` och fönstret −14/+42 dagar är provisoriska, inte verifierade avverkningsdatum. Saknat datum blir `insufficient_time_anchor`.
- Metadata-only: assetfält exkluderas; inga asset-/rasteranrop, arkivändringar, Azure writes eller kundpublicering. Paginering och felhantering är fail-closed.
- Manuellt workflow `.github/workflows/sentinel-planned-harvest-stac-pilot.yml` kräver explicit `confirm_metadata_only_probe=true`; rapport-artifact behålls 30 dagar.
- Regressionstestet för saknat datum har justerats så att det manipulerar ett faktiskt valt event; produktionsurvalet är oförändrat.

**Verifieringsstatus:** PR är mergad. Post-merge build, snapshot storage tests, customer UI tests och regional forest-change validation startade på merge commit; resultaten behöver kontrolleras innan de markeras gröna. Ingen live STAC-körning är ännu verifierad. Därmed är Copernicus-kataloganslutningen implementerad men observationstäckning för de fem polygonerna ännu okänd.

**Nästa steg:** efter grön post-merge CI, separat klartecken för en manuell metadata-only-körning. Ingen rasterhämtning, fastighetsmatchning, permanent analyslagring eller kundpublicering ingår.

---

## 2026-12-07 – Sentinel: metadata-pilot mot planerade avverkningsanmälningar (PR-branch)

Användarens prioritering är att återgå till huvudspåret planerade avverkningspolygoner → Copernicus Sentinel-observationer → förändringsanalys. Fastighetsmatchning är ett senare steg och ingår inte här.

På branch `feat/sentinel-planned-harvest-stac-pilot` finns nu:
- `scripts/probe_sentinel_planned_harvest_stac.py`: verifierar/återskapar det kompletta nationella arkivet via befintlig urvalsfunktion, väljer fem giltiga polygoner (3 × 2580, 2 × 2582) och frågar STAC per polygon mot Sentinel-1 GRD och Sentinel-2 L2A.
- Tidsfönster: provisoriskt `Inkomdatum + 42 dagar`, från 14 dagar före till 42 dagar efter. Detta får inte beskrivas som känt planerat avverkningsdatum.
- Metadata-only: asset-fält exkluderas, inga asset-/rasteranrop görs. STAC-fel, pagineringsloop eller nådd sidgräns avbryter körningen.
- `.github/workflows/sentinel-planned-harvest-stac-pilot.yml` kräver manuell dispatch med explicit boolean-bekräftelse och laddar upp en metadata-rapport med 30 dagars retention.
- Syntetiska tester finns i `tests/test_probe_sentinel_planned_harvest_stac.py`; metod och skyddsgränser dokumenteras i `docs/SENTINEL_PLANNED_HARVEST_STAC_PILOT.md`.

**Verifieringsstatus:** implementationen är skapad på PR-branch. CI, verklig STAC-åtkomst och innehållet i live-rapporten är ännu inte verifierade. Ingen rasterhämtning, Azure-write, beständig analyslagring eller kundpublicering har utförts. Fastighetsmatchning ingår inte.

**Nästa steg:** verifiera riktad PR-CI och granska ändringarna; därefter separat manuell metadata-only körning.\n\n## 2026-12-07 – Fastighetskandidatgruppering i matcharen (PR #1121)

- PR [#1121](https://github.com/dahlinrobert-lgtm/Skog/pull/1121) är mergad i `main`, merge commit `baf8744e3ade11c9f303b83fe7eb70e4e8c4ae63`.
- Matchningsrapporten innehåller nu `property_candidates`, grupperade på unika `registerenhetsreferens`. Varje kandidat innehåller separata områdesfeatures med källproveniens.
- De ursprungliga `matches` och statusklassningen bevaras; ingen geometriunion eller automatisk vinnare mellan olika referenser införs.
- Regressionen för två features med samma referens har utökats för att kontrollera en grupperad kandidat och två separata featureträffar.
- Post-merge [Snapshot storage tests #936](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47922754210) pågår; [Regional forest-change monitoring validation #733](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47922754309) väntar. Resultat är ännu inte verifierade.
- **Nästa steg:** efter grön CI, kör verklig read-only-matchning av 1 631 händelser från nationella urvalet mot de QA-kontrollerade kommunpaketen 2580/2582. Ingen beständig lagring, Azure-write eller kundvisning.
 
---

## 2026-12-07 – Område-först-hierarki för händelsematchning (PR #1119)

- PR [#1119](https://github.com/dahlinrobert-lgtm/Skog/pull/1119) är mergad i `main` 2026-12-07 21:18 UTC.
- Matchningsprincipen är nu dokumenterad: matcha först mot separata polygonfeatures i `registerenhetsomradesyta`; gruppera därefter matchade features på `registerenhetsreferens` för att bilda fastighetskandidater.
- Flera arealfeatures med samma referens bevaras som separata källträffar men räknas som en fastighetskandidat. Flera olika referenser för samma händelse kräver manuell granskning (`multiple_matches_review`).
- Ingen källgeometri unioneras, repareras, förenklas eller dedupliceras. En eventuell kart-/prestandaunion ska vara separat och versionsbunden. Arealer får inte summeras okritiskt över potentiellt överlappande features.
- Dokumentation: [FOREST_EVENT_CADASTRAL_MATCHING_HIERARCHY.md](https://github.com/dahlinrobert-lgtm/Skog/blob/main/docs/FOREST_EVENT_CADASTRAL_MATCHING_HIERARCHY.md). Regressionstestet verifierar två separata områdesfeatures med samma referens som två featureträffar men en fastighetskandidat.
- **Verifieringsgräns:** testet är syntetiskt. Ingen verklig händelsepolygon har ännu matchats mot ett verkligt Lantmäteriet-paket. Kommersiella rättigheter, retention och kundvisning påverkas inte eller utökas av PR:n.
- **Nästa steg:** avgränsad read-only-matchning av verkligt urval i Luleå (2580) och Boden (2582), efter separat uttryckligt klartecken för den manuella Lantmäteriet-hämtningen.

---

## 2026-12-07 – Verkligt nationellt händelseurval för Luleå och Boden (#1115 körning #2)

- GitHub Actions [Prepare bounded national harvest event sample #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47919622554) kördes på `main` commit `7ffcfdc8d6fffb021226776667e4f9e0c504d236` och avslutades `completed/success` 2026-12-07 21:12 UTC. Jobbet `prepare` och samtliga steg passerade, inklusive rekonstruktion av arkiv och urval av polygonhändelser.
- Arkivstatus `complete`. Källsnapshot `20261202T180727Z`, fångad `2026-12-02T18:07:27.261546Z`, 133 809 nationella poster. Återskapad källtillstånds-SHA-256: `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Verkligt urval: Luleå (2580) 692 polygonhändelser; Boden (2582) 939 polygonhändelser; totalt 1 631. `skipped_non_polygon_or_missing_geometry=0`.
- Skyddsindikatorer: `read_only=true`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`. GeoJSON skapades i runnerns temporära katalog, kontrollerades som icke-tom och togs därefter bort. Inga artifacts laddades upp.
- Detta verifierar att arkivet innehåller ett användbart geografiskt underlag för båda kommunerna. Det är ännu inte en fastighetsmatchning och säger inget om matchningsgrad, korrekt registerenhetsreferens eller om avverkning faktiskt genomförts.
- **Nästa konkreta steg:** genomför en avgränsad read-only-matchning av dessa temporära händelser mot Lantmäteriets `registerenhetsomradesyta` för 2580 och 2582. Den separata manuella Lantmäteriet-hämtningen kräver uttryckligt klartecken innan workflowet startas. Ingen beständig lagring, Azure-write eller kundpublicering i piloten.

---

## 2026-12-07 – Nationell händelseurvalsmodul mergad och CI-verifierad (PR #1112)

- PR [#1112](https://github.com/dahlinrobert-lgtm/Skog/pull/1112) är mergad i `main`, merge commit [`1c6562bda715ba8d787e94f20e9327077ac14a17`](https://github.com/dahlinrobert-lgtm/Skog/commit/1c6562bda715ba8d787e94f20e9327077ac14a17).
- `scripts/prepare_national_harvest_event_pilot.py` validerar nationell arkivkedja/manifest innan den väljer polygonhändelser med `Kommunnr` för endast 2580 och 2582. Attribut begränsas till en allowlist.
- Syntetisk testworkflow [#47917990984](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47917990984) och Snapshot storage [#47917990727](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47917990727) avslutades båda `completed/success`.
- **Ej verifierat:** urvalet har ännu inte körts mot verkligt arkivinnehåll i workflow eller matchats mot Lantmäteriet-geometrier. Ingen ny källhämtning, Azure-write, beständig lagring eller kundpublicering har skett.
- **Nästa steg:** kör en read-only kontroll av verkligt urval från nationella arkivet; därefter krävs separat uttryckligt godkännande innan den manuella Lantmäteriet-GET:en för Luleå/Boden startas.

---

## 2026-12-07 – Read-only fastighetsmatchare mergad och CI-verifierad (PR #1108)

- PR [#1108](https://github.com/dahlinrobert-lgtm/Skog/pull/1108) är mergad i `main`, merge commit [`349f11bb59242df5905d464c98ae29a955177066`](https://github.com/dahlinrobert-lgtm/Skog/commit/349f11bb59242df5905d464c98ae29a955177066).
- `scripts/match_forest_events_to_cadastral_areas.py` läser endast `registerenhetsomradesyta` från ett strukturellt validerat GeoPackage och utför polygonöverlapp i EPSG:3006 mot skogliga GeoJSON-händelser.
- Endast konventionella `fastighetsområde` med `registerenhetsreferens` är automatiskt matchningsbara. Samfällighet, 3D, fiskeri, outrett, nullreferens och okänd semantik exkluderas. Flera referenser redovisas som `multiple_matches_review` och ingen fastighet väljs automatiskt.
- Resultat skiljer `matched`, `multiple_matches_review`, `boundary_touch_only`, `subthreshold_overlap_only` och `unmatched`. 0,01 m² är en konfigurerbar analyströskel, inte officiell tolerans.
- PR-kontrollerna passerade: Lantmäteriet GeoPackage validation tests [#47916088831](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916088831), customer UI tests [#47916088649](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916088649), Snapshot storage tests [#47916088626](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916088626), alla `completed/success`.
- **Ej verifierat:** ingen verklig skogshändelse har ännu matchats. Ingen data lagras beständigt, skrivs till Azure eller visas för kund.
- **Nästa steg:** avgränsad temporär read-only-pilot med Luleå 2580, Boden 2582 och ett litet urval verkliga händelsepolygoner. Mät matchningsgrad och tvetydighet innan integration i kundflödet.

---


## 2026-12-07 – Lantmäteriet: geometrisk QA liveverifierad i tvåkommunerspilot (#5)

- Manuell workflow [Lantmäteriet confirmed two-municipality read-only pilot #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47899048237) kördes på `main`, commit `898c18981e535ac18022286cf94001405dd3d163`, event `workflow_dispatch`, och avslutades `completed/success` 2026-12-07 19:12 UTC. Jobbet `bounded-read-only-download` och samtliga steg passerade.
- Runnerns status är `complete_read_only_ephemeral_validation`. Exakt kommun 2580 (Luleå) och 2582 (Boden) hämtades och analyserades. Båda geometrirapporterna har status `complete`, `geometry_audit_read_only=true`, `source_geometry_modified=false`, och ingen reparation/union/förenkling/deduplicering utfördes.
- Luleå 2580: 28 042 797 byte, lokal SHA-256 `fec9b3c66d5ffd2338ca679c1190f33440c181812fc149c3b6d2bf98c3e36d41`, 7 lager, 208 945 rader, SQLite integrity `ok`. Samtliga sex geometrilager har 0 ogiltiga geometrier och 0 typavvikelser. Icke-simpla linjer: 0 i alla linjelager. Relationskontroll för `outrettomradesinformation`: 713 rader; 0 null-referenser, dubbletter eller orphan-referenser. Överlapp: `registerenhetsomradesyta` 45 positiva 2D-par över analysgränsen 0,01 m² (45 av 85 816 kandidatpar), varav 10 med 3D-inblandning, 19 konventionella 2D, 13 fiskeri och 3 outrett; `traktyta` 2 positiva par (2 av 1 375).
- Boden 2582: 16 967 307 byte, lokal SHA-256 `4a213d02ca3bc10fb8e0d6bb0147ae943a70e940e52b617a7ded88c01ba04626`, 7 lager, 113 839 rader, SQLite integrity `ok`. Samtliga sex geometrilager har 0 ogiltiga geometrier och 0 typavvikelser. Ett icke-simpelt linjeobjekt registrerades i `registerenhetsomradeslinje` (1 av 402); inga andra linjeavvikelser. Relationskontroll: 501 rader; 0 null-referenser, dubbletter eller orphan-referenser. Överlapp: `registerenhetsomradesyta` 171 positiva 2D-par över 0,01 m² (171 av 48 247 kandidatpar), varav 14 med 3D-inblandning, 136 fiskeri och 21 outrett; `traktyta` 0 positiva par (0 av 1 053).
- Överlappsräknarna är diagnostiska, inte felklassning. Gränsen 0,01 m² är en analysparameter och inte en officiell tolerans. 2D planimetri avgör inte om en 3D-konflikt föreligger. Överlapp ska därför inte automatiskt tolkas som fel eller lösas genom geometrireparation.
- Båda källpaketens checksumma saknades i STAC; SHA-256 ovan är lokalt beräknade. Rapporten anger `persistent_files=0`, `azure_writes=0`, `active_versions_changed=0`, `asset_urls_logged=0`. Inget artifact skapades; paketen hanterades temporärt och katalogen städades efter körningen. Ingen import eller publicering genomfördes.
- **Avgränsning:** den geometriska QA:n är nu liveverifierad för just dessa två kommunpaket. Det är inte ett beslut om beständig lagring, rådatahistorik, vidareexport, OAPIF eller kundvisning. Ingen geometri har reparerats eller ändrats.

**Prioriteringsbeslut:** vidare feature-diagnostik av Bodens enda icke-simpla linje avförs tills vidare. Samma objekt (`KN2582`, `registerenhetsomradeslinje`, FID `287000104`) finns redan i den tidigare 12-objektsgranskningen och Shapely 2.2.0-reproduktionen; det rapporterades som giltigt (`is_valid=true`) med en kontaktpunkt. Ingen reparation ska göras.

**Nästa steg med högre produktnytta:** verifiera read-only-kopplingen mellan skogliga händelsepolygoner och fastighetsarealer via `registerenhetsomradesyta`. Bevara separata semantiska klasser för bland annat 3D, fiskeri, samfälligheter och outrett. Testa träff, tvetydighet och ej matchad händelse; ingen permanent lagring eller kundpublicering.

---

## 2026-12-07 – Lantmäteriet: geometrisk QA integrerad i tvåkommunerspiloten (PR #1104)

PR [#1104](https://github.com/dahlinrobert-lgtm/Skog/pull/1104) är mergad i `main` (merge commit `898c18981e535ac18022286cf94001405dd3d163`). Pilotrunnern kör nu `audit_archive` på varje nedladdat GeoPackage innan den temporära katalogen rensas. QA:n är read-only och fail-closed: status måste vara `complete`. Rapporten exponerar endast aggregerade lager-, relations- och överlappsräknare; feature-ID:n, objektidentiteter, provpar och lokala sökvägar filtreras bort. Originalgeometrierna repareras eller ändras inte.

Båda PR-branchens `test`-kontroller passerade ([#47898115146](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47898115146), [#47898114487](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47898114487)). Post-merge CI startade på merge commit; fullständigt slutresultat inväntas/verifieras separat.

**Status:** implementationen är mergad och PR-CI är grön. Live geometrisk QA för kommun 2580 och 2582 med den nya runnern är ännu inte utförd. Nästa steg är en manuell workflow-dispatch med `confirm_download=true`, begränsad till Luleå och Boden och endast temporär bearbetning. Ingen Azure-write, beständig lagring, import eller publicering.

## 2026-12-07 – Lantmäteriet: tvåkommuners livepilot verifierad

Manuell körning [#47895316699](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47895316699) på `main` (commit `0ea08cc93d129d524c02db62a20ac6ce73440aa6`) avslutades `completed/success` 2026-12-07 18:52 UTC. Jobbet `bounded-read-only-download` och samtliga steg passerade. Runnerns rapportstatus är `complete_read_only_ephemeral_validation`.

Färsk STAC-inventering och GET omfattade exakt Luleå 2580 och Boden 2582. Båda ZIP-/GeoPackage-paketen validerades fullständigt på strukturell nivå:

| Kommun | Byte | Lager | Rader totalt | SQLite | Lokal SHA-256 |
|---|---:|---:|---:|---|---|
| Luleå 2580 | 28 042 797 | 7 | 208 945 | ok | `fec9b3c66d5ffd2338ca679c1190f33440c181812fc149c3b6d2bf98c3e36d41` |
| Boden 2582 | 16 967 307 | 7 | 113 839 | ok | `4a213d02ca3bc10fb8e0d6bb0147ae943a70e940e52b617a7ded88c01ba04626` |

Båda har geografiska lager med SRS ID 3006. Relationskontrollen redovisar 0 orphan-info och 0 unlinked polygons per kommun. Källchecksumma fanns inte publicerad i STAC för paketen; endast lokal SHA-256 kunde beräknas. Geometrisk/topologisk giltighet testades inte (`geometry_validity_checked=false`). Ingen import eller publicering skedde.

Skyddsräknare: 0 beständiga filer, 0 Azure writes, 0 ändrade aktiva versioner, 0 loggade asset-URL:er. Inget artifact skapades; nedladdade data hanterades temporärt och katalogen städades vid processens slut.

**Status:** livehämtning och strukturell QA är verifierat framgångsrik för båda kommunerna. Geometrisk QA, import, beständig lagring och kundpublicering återstår och kräver separata bedömningar/godkännanden.

**Nästa steg:** utför separat geometri-/topologi-QA på kontrollerade arbetskopior. Bevara källpaketen oförändrade; dra ingen slutsats om geometriernas giltighet utifrån att SQLite-integriteten är `ok`.

---

## 2026-12-07 – Sentinel: grid-code metadatajämförelse livekörd (#2)

Manuell workflow [#47893740200](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47893740200) på main-commit `8002c53c140733b96ca053a9ffd28f833577f01f` avslutades `completed/success`. Offline-tester, live metadatajämförelse, rapportvalidering och artifact-uppladdning passerade. Artifact ID `16093946365`, 141 210 byte, SHA-256 `2c74e337076c1ea4bd8937a46a9637b55da4194b47256113d171d99a950b126c`; rapportstatus `complete`, 5 referenser, 20 logiska frågor och 24 faktiska HTTP-anrop.

Korrigerat `grid:code`-filter gav en kandidat per referens och collection: `MGRS-33VWK` för den första referensen och `MGRS-34VDR` för de övriga fyra. Kandidaterna återfinns inte i datum-breda resultat, eftersom samtliga datum-breda svar nådde limit 100 och markerades potentiellt trunkerade. Detta är skäl att inte använda datum-resultatens första 100 som fullständig jämförelse.

Samtliga fem historiska källreferenser kvarstår `unresolved`. Nästa steg är oberoende kontroll av Item-ID mot råreferensens identifierarformat, acquisition datetime mot den tidsstämpel som faktiskt avses i råreferensen, samt geometrisk täckning mot ursprungspolygonerna. En kandidat med matchande grid code och datum är inte i sig verifierad.

Säkerhetsräknare är noll för asset links/GET, quicklooks, raster, redirects och Azure writes. Endast whitelistad metadata, bbox och geometri hämtades.
## 2026-12-07 – Lantmäteriet: preflight för tvåkommunerspilot

Riktad CI efter PR #1096 är verifierad via workflow #141 (completed/success). En separat preflight-granskning har nu gjorts av den manuella piloten för kommun 2580 och 2582.

**Verifierat i kod/workflow:**
- Workflow .github/workflows/lantmateriet-confirmed-two-municipality-download.yml kräver manuell workflow_dispatch och confirm_download=true; standardvärdet är false.
- Runnern gör färsk STAC-inventering och tillåter endast exakt kommunlista 2580/2582, komplett inventory med exakt SCB-täckning, en ZIP-dataasset per kommun, HTTPS-host dl1.lantmateriet.se, max 64 MiB per paket/128 MiB totalt samt kontroll av file:size och eventuell käll-SHA-256.
- STAC- och asset-credentials hålls i separata origin-scope. Assethämtningen använder Basic-auth endast för dl1.lantmateriet.se; temporära ZIP-filer valideras och katalogen rensas när processen avslutas. Inga Azure-writes eller artifacts skapas.
- Rättighetsunderlaget LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor och den beskrivna användningen. Tillfällig bearbetning ingår enligt granskningen; permanent rådatahistorik/rådataexport ingår inte generellt. OAPIF är en separat produkt.

**Ej verifierat:** att GitHub Secrets LANTMATERIET_USERNAME och LANTMATERIET_PASSWORD fortfarande finns och är giltiga. Secret-värden kan inte läsas via denna integration. Ingen live STAC-inventering eller asset-GET har utförts i denna preflight.

**Status:** förberedd men inte körd. Livepilot kräver separat uttryckligt operatörsgodkännande via confirm_download=true.

---

## 2026-12-07 – Lantmäteriet: GeoPackage push-trigger och riktad CI verifierade

PR [#1096](https://github.com/dahlinrobert-lgtm/Skog/pull/1096) är mergad i `main` (merge commit `9ba51ff7d4136373c868b16e08aac34674483e99`). Workflowen [Lantmäteriet GeoPackage validation tests #141](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47892639518) utlöstes automatiskt av main-pushen och avslutades `completed/success`.

Det enda jobbet `test` passerade samtliga steg: checkout, setup Python 3.12, installation av pinned geometry QA dependencies, Azure Blob SDK och körning av syntetiska GeoPackage-validator-/geometry-QA-tester. Detta verifierar att de två tillagda `push.paths`-sökvägarna fungerar och att den riktade sviten passerar på merge-committen.

Ändringen omfattade endast workflow-triggern för `scripts/lantmateriet_confirmed_pilot_download.py` och `tests/test_lantmateriet_confirmed_pilot_download.py`. Ingen produktionskod, credential-scope eller nätverksåtkomst ändrades. Ingen verklig asset-GET, pilot, Azure-write, permanent lagring, import eller kundpublicering utfördes.

**Status:** tidigare dokumenterad push-triggerlucka är åtgärdad och verifierad. En eventuell manuell Lantmäteriet-pilot är fortfarande ett separat beslut och ingår inte i denna CI-verifiering.

---
## 2026-12-07 – Sentinel: grid:code-metadatajämförelse på PR-branch

STAC Grid Extension och ESA:s CDSE-katalogdokumentation anger MGRS-kodformatet `MGRS-{tile}` (exempel `MGRS-56NNG`); OData tileId är utan prefix. En separat read-only-probe har därför lagts till på branch `feat/sentinel-grid-code-metadata-probe-current-main`. För fem historiska referenser jämför den per collection (L1C/L2A) en datum-bred fråga med en separat queryables-baserad `grid:code=MGRS-{tile}`-fråga, totalt 20 logiska frågor. Resultaten begränsas till metadata, bbox och geometri; assets/links exkluderas och redirects följs inte. Limit 100 markeras som potentiellt trunkerad. 429 har högst två återförsök. PR-CI och manuell livekörning återstår. Ingen live item-sökning har ännu utförts och referenserna kvarstår `unresolved`. Se `docs/SENTINEL_GRID_CODE_METADATA_COMPARISON_2026-12-07.md`.

## 2026-12-07 – Lantmäteriet: PR #1082 post-merge CI slutligt verifierad

PR [#1082](https://github.com/dahlinrobert-lgtm/Skog/pull/1082) är mergad i `main`. Snapshot storage tests [#905](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47877616849) passerade samtliga 695 tester (`unittest discover -s tests -v`, `OK`), inklusive de syntetiska/offline Lantmäteriet-testmodulerna. Customer UI tests [#1182](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47877615960) passerade.

Regional forest-change monitoring validation [#723](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47877615919) avslutades `completed/success`. Jobbet `monitor` och samtliga steg passerade, inklusive monitor, historikåterställning, webbdataset, completed-harvest snapshot, notifikationsregister, analys, event bundle, beständig regional snapshot-historik och snapshot-PR.

Den separata GeoPackage validation-workflowen utlöstes inte av main-pushen eftersom `.github/workflows/lantmateriet-gpkg-tests.yml` saknar pilotrunnern och dess testfil i `push.paths`. Den breda Snapshot-körningen omfattade dock testmodulerna och passerade. PR [#1083](https://github.com/dahlinrobert-lgtm/Skog/pull/1083) mergades men GitHub redovisar noll ändrade filer; denna uppföljning dokumenterar därför den faktiska slutstatusen.

Ingen riktig asset-GET, pilotkörning, Azure-write, permanent lagring, import eller kundpublicering har utförts. Produktionsvägens credential-scope ändrades inte av PR #1082.

**Nästa steg:** bedöm en separat, begränsad korrigering av GeoPackage-workflowens `push.paths`. Ingen ny pilot-GET utan separat beslut.

---

## 2026-12-07 – Sentinel: live queryables inventory verifierad

Manuell workflow [#47890404961](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47890404961) passerade helt. Alla fem fasta metadataendpoints svarade HTTP 200; rapporten är `complete`. Artifact ID `16091726268` innehåller råa JSON-svar och rapport. Båda L1C/L2A-schemana deklarerar `grid:code`, `datetime`, `platform`, `product:type`; `s2:mgrs_tile` och `processing:level` saknas som deklarerade queryables. L1C grid code hänvisar till Grid extension; L2A regex kräver kodformat med bindestreck. Tidigare filter i historiska proben är därmed inte schema-giltigt. Ingen item-sökning, asset-/quicklook-/rasterhämtning eller Azure-write utfördes (samtliga säkerhetsräknare noll). Historiska referenser kvarstår `unresolved`. Nästa steg är att belägga MGRS-tile till `grid:code`-format/mappning innan en ny separat item-metadatafråga skapas.

## 2026-12-07 – Sentinel: live historisk STAC-probe #7 verifierad; nollträffar ännu ej tolkade som frånvaro

PR [#1088](https://github.com/dahlinrobert-lgtm/Skog/pull/1088) är mergad i `main` (merge commit `cefa442237ddce1b71ac62176d1b98d52eed96e3`). Korrigeringen av artifact-sökvägen och strikt validering verifierades i manuell workflow-körning [#47886494603](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47886494603). Offline-test och live metadata-probe passerade; valideringssteget passerade och artifact `sentinel-historical-stac-metadata` (ID `16089087397`) finns uppladdad.

Den hämtade rapporten kontrollerar fem unika historiska råreferenser. Alla fem Copernicus STAC-frågor gav HTTP 200 men noll objekt för kandidatdatum + `s2:mgrs_tile` över `sentinel-2-l1c` och `sentinel-2-l2a`. Samtliga är `unresolved`. Nollträffarna bevisar inte att scenerna saknas; filtret måste valideras mot kollektionernas faktiska queryables och identifierarnas semantik.

Säkerhetsräknare är verifierade som noll: inga asset-länkar följdes, inga asset-GET/quicklook/raster-anrop och inga Azure-skrivningar utfördes. Ingen pixelanalys eller kundvisning.

**Nästa steg:** kontrollera L1C/L2A queryables och collection metadata, därefter gör en datum-bred diagnostisk item-sökning och jämför schema-verifierad tile-filtrering. CDSE:s dokumentation visar att queryables definieras per collection och pekar på `grid:code` som ett tile-relaterat attribut; faktisk tillgänglighet i L1C respektive L2A måste bekräftas innan fältet används. Ingen asset-/rasterhämtning.

---

## 2026-12-07 – Sentinel: historisk STAC-metadata-probe mergad

PR [#1086](https://github.com/dahlinrobert-lgtm/Skog/pull/1086) är mergad i main (merge commit `1c1175d89181c1f8ac0abb2520f1a9c3fee5ded6`). Offline-testjobbet för proben passerade i PR-körning [#47881649090](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47881649090); live metadata-jobbet hoppades över enligt avsikt. Snapshot storage #47881648988 och Customer UI #47881648852 passerade på PR-head. Post-merge Customer UI #47881865374 och Snapshot storage #47881865063 pågår; Regional forest-change validation #47881865047 var köad vid kontrollen.

Ingen live STAC-fråga har utförts. Nästa steg är manuell workflow-dispatch med confirm_metadata_probe=true efter att post-merge CI har verifierats. Ingen asset-/rasterhämtning, Azure-write eller pixelanalys har skett.

---

## 2026-12-07 – Sentinel: historisk STAC-metadata-probe på PR-branch

En separat metadata-probe och manuell workflow har lagts till på branch `feat/sentinel-historical-stac-metadata-probe`. Den söker de fem råa bildidentifierarna som ingår i fyra unika Gräsmyr-bildpar mot Copernicus STAC Sentinel-2 L1C/L2A, med datum-/tile-kandidatfilter. Den exkluderar assets och länkar i STAC-svaret, följer inte redirects och klassar träffar endast som candidate/ambiguous/unresolved. Ingen matchning blir automatiskt verifierad.

Pull request kör endast offline-tester. PR/CI och livefrågor är ännu inte verifierade. Det separata metadata-jobbet är manuellt och kräver confirm_metadata_probe=true. Ingen assethämtning eller rasteråtkomst har utförts.

---

## 2026-12-07 – Sentinel: referensbildpar och historisk STAC-täckning

Ny audit `docs/SENTINEL_REFERENCE_IMAGE_PAIR_AUDIT_2026-12-07.md` grupperar den befintliga Gräsmyr-snapshotens råa `Forebild`/`Efterbild`-värden. Av 1 631 objekt har 375 minst en Sentinel-2-liknande referens och 318 har detta i båda fälten. Dessa 318 objekt bildar bara fyra unika före-/efterbildpar. De ska därför inte räknas som 318 oberoende bildjämförelser.

De fyra bildparen har flera historiska namnformer. Fullständig STAC Item-identitet, collection, acquisition datetime och geospatial täckning är inte verifierad för något av paren. Det befintliga `data/scene_index.json` innehåller aktuell begränsad scenhistorik från 2026 och täcker inte historiska par från 2016–2020. En separat read-only historisk STAC-probe behövs.

Ingen raster-/asset-hämtning, pixelanalys eller modellträning har gjorts.

---

## 2026-12-07 – Sentinel: liveinventering av Satellitdata 2.0 ImageServer

Autentiserad read-only-körning [#47864608104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104) verifierade HTTP 200 för service metadata, rasterfunktioner, katalogantal och full kataloginventering. Katalogantalet var 22 och inventeringen returnerade 22/22 objekt utan transfer-limit; samtliga är primära Analysmosaik-poster för åren 2004–2025. Mission-fältet anger SPOT, LANDSAT och Sentinel-2. Ingen Sentinel-1-post finns i denna ImageServer-katalog.

Live-metadata anger 10 m pixelstorlek, fem band, U8, EPSG:3006 och 29 rasterfunktioner. `Forandringsanalys` exponerar `first`, `last`, `marktyp` och `difftyp` (SWIR1/RED/NDVI). Se [livekatalogaudit](SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md) för samtliga 22 objekt och avgränsningar.

Detta supersederar tidigare notering om att aktuell live ArcGIS JSON-metadata inte kunde hämtas. Proben begärde ingen geometri och inga rasterpixlar; ingen export, Azure-write eller kundvisning utfördes. `ProductionDate` är ännu inte verifierat som acquisition time. Kommersiella analys-/visningsvillkor behöver bedömas separat.

**Nästa steg:** fastställ metadatafältens tidssemantik och välj ett litet urval av `Forebild`/`Efterbild`-referenser för koppling mot ImageServer och Copernicus STAC. Ingen pixelhämtning utan separat godkännande.

## 2026-12-07 – Lantmäteriet: missad opener-injektion rättad i PR #1082

CI #136 och #901 på PR #1082:s head visade fyra deltestfel i `test_asset_http_errors_are_classified_with_municipality_code`. Testet saknade `asset_opener`, vilket gjorde att credential-kontrollen avbröt före de mockade HTTP 401/403/429/500-svaren. Samma fel syntes i både GeoPackage- och Snapshot-suite; Customer UI #1178 passerade. Testanropet har nu fått en inert opener. Ny CI krävs för att verifiera rättningen. Ingen extern request eller Azure-write har utförts.

## 2026-12-07 – Lantmäteriet: två CI-fel berodde på test-fixtures i asset-auth-PR

PR #1081:s Lantmäteriet GeoPackage validation #135 och Snapshot storage #900 misslyckades, medan customer UI #1177 passerade. Loggarna visar samma grundorsak: åtta syntetiska HTTP 401/403/429/500-tester för asset_download och geopackage_validation gick in i den nya `_build_asset_opener()`-credentialkontrollen innan det mockade nedladdnings-/valideringsfelet nåddes. De kördes utan Lantmäteriet-miljövariabler, vilket gav `RuntimeError: required Lantmäteriet asset credentials are missing or empty`.

Detta är verifierat som ett test-fixture-problem och inte belägg för att de underliggande geometri- eller snapshot-testfunktionerna har brutits. En ny branch injicerar en inert opener i de syntetiska testerna; produktionsvägen behåller credential-scoped opener som standard. CI inväntas. Ingen riktig asset-GET eller ny pilotkörning har utförts.

## 2026-12-07 – Lantmäteriet: asset-auth undersökt, hostbegränsad ändring på PR-branch

Officiell Lantmäteriet-information anger STAC som åtkomstpunkt för Fastighetsindelning Nedladdning, vektor och Basic som autentiseringsmetod för geodatatjänster. Den publika FAQ:n specificerar dock inte uttryckligen om Basic Authorization ska skickas till asset-host `dl1.lantmateriet.se`. En oberoende STAC-browserimplementation visar som kompletterande teknisk evidens att assethämtning sker med Basic Auth direkt mot den hosten och att faktisk nedladdning kräver Geotorget-produktbehörighet. Detta är inte ett officiellt besked.

På branch `fix/lantmateriet-asset-basic-auth-scoped` har en HTTP Basic challenge-handler lagts till, begränsad till exakt `https://dl1.lantmateriet.se/`. STAC-auth hålls separat, och same-origin redirectskyddet behålls. Syntetiska tester verifierar att credentials inte matchar STAC-origin eller annan host och att saknade credentials fail-closed. PR/CI inväntas.

Ingen riktig asset-GET eller ny pilotkörning har utförts. Efter CI krävs separat beslut om ett enda manuellt pilotförsök; inga automatiska retries.

## 2026-12-07 – Lantmäteriet: pilot #3 gav HTTP 401 vid asset-hämtning

Manuella workflow-körningen [#47872039294](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47872039294) misslyckades under asset-GET med säker diagnostik `phase=asset_download`, `http_status=401`, `municipality_code=2580`. STAC-inventeringen hade passerat eftersom felet registrerades i den efterföljande asset-hämtningsfasen. Inga Azure-skrivningar rapporterades; inga artifacts publicerades. Inget belägg finns för att Bodenpaketet hämtades. Ingen import, permanent lagring eller kundpublicering skedde.

Kodjämförelse visar att STAC-anropet skickar Basic Authorization till `api.lantmateriet.se`, medan asset-GET till `dl1.lantmateriet.se` endast skickar Accept och User-Agent. Detta är en möjlig förklaring men inte bevis på att asset-host kräver samma credential eller någon annan authmetod. Credentials får inte vidarebefordras till separat host utan uttryckligt verifierat stöd.

Nästa steg är att bekräfta nedladdningshostens autentiseringskrav genom officiell dokumentation eller Lantmäteriet-support. Ingen ny pilot-GET ska ske innan kravet är klarlagt och authflödet har syntetiskt testats.

## 2026-12-07 – Lantmäteriet: avgränsad pilot redo för manuell körning

Säker HTTP-fasdiagnostik i PR #1070 och dokumentationsuppföljning i PR #1074 är mergade. Den riktade Lantmäteriet GeoPackage validation tests #134 ([run 47715622855](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47715622855)) passerade. Även Snapshot storage #885, customer UI #1163 och regional forest-change monitoring #719 har verifierats som success.

Workflowet `.github/workflows/lantmateriet-confirmed-two-municipality-download.yml` är manuellt och kräver `confirm_download=true`. Avgränsningen är Luleå 2580 och Boden 2582, fresh STAC-inventory, tillåten asset-host `dl1.lantmateriet.se`, storleksgränser och temporär QA utan artifacts, Azure-write, beständig lagring, import eller kundpublicering.

Användaren har godkänt nästa pilotsteg i chatten. Workflowet har ännu inte startats; GitHub-anslutningen här saknar åtgärd för att dispatcha workflow. Nästa steg är manuell start från GitHub Actions och granskning av diagnostiken. Ingen automatisk rerun.

## 2026-12-07 – Lantmäteriet: säker HTTP-diagnostik mergad i main

PR [#1070](https://github.com/dahlinrobert-lgtm/Skog/pull/1070) är mergad i `main` (merge commit [df2ac8e](https://github.com/dahlinrobert-lgtm/Skog/commit/df2ac8e19060ce47a9d57239a71aeba4b62e1072)). Pilotrunnern skiljer HTTP-fel i STAC-inventering, asset-GET och GeoPackage-validering och rapporterar endast fas, numerisk HTTP-status och kommun-ID när det är relevant. Råa HTTP-undantag, URL:er, headers, body och signerade parametrar exponeras inte. Fel ger fortsatt fail-closed; paket hanteras i temporärkatalog.

Regressionstester för HTTP 401/403/429/500 i samtliga tre faser samt sanerad utdata och tempstädning har lagts till. Efter merge passerade Snapshot storage tests #885 och customer UI tests #1163. Regional forest-change monitoring validation #719 pågick vid kontrollen. Den riktade Lantmäteriet GeoPackage validation tests #134 ([run 47715622855](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47715622855)) passerade; samtliga jobbets steg avslutades med success.

Ingen ny pilotkörning eller asset-GET har utförts. Nästa steg är att verifiera riktad CI och därefter fatta separat beslut om eventuell manuellt bekräftad pilot för 2580/2582. Ingen Azure-write, permanent lagring, import eller kundpublicering.

- Separat produkt **Årliga förändringsbilder** har verifierad produktbeskrivning med år-till-år-differenser för Röd, SWIR1 och NDVI samt metadata `ImageDate`, `Mission`, `GridRef`, `Instrument`. Den är en relevant historisk benchmark och möjlig scenmetadataingång; den är inte bevisat kopplad till `Forebild`/`Efterbild`.
- Skogsstyrelsens REST-översikt (senast uppdaterad 2026-12-04 enligt sidan) listar ett separat API för molninformation i Sentinel-2. API:ets endpoint/schema och användningsvillkor behöver inventeras.
## 2026-12-07 – Sentinel: metod- och datakällsinventering för bildtolkning

Read-only granskning av main och publicerad källdokumentation:
- Copernicus STAC är redan ansluten i `scripts/monitor.py` för `sentinel-1-grd` och `sentinel-2-l2a`. Den sparar scenmetadata, inte raster/pixelmått.
- `data/scene_index.json` innehåller 400 poster, 200 per collection, med acquisition dates 2026-04-15–2026-11-30.
- Ingen implementerad ortofoto-/flygbildsconnector eller tränad avverkningsklassificerare hittades i den riktade main-sökningen.
- Skogsstyrelsens Satellitdata 2.0-specifikation beskriver 10 m RED/NIR/SWIR1, metadataindex, molnmask, NDVI och `Forandringsanalys` med valbara SWIR1/RED/NDVI. Live ArcGIS service JSON kunde inte hämtas via webbåtkomsten; aktuell servicekonfiguration och exakta tidsmetadata är därför ännu inte liveverifierade.
- Skogsstyrelsens årsredovisning 2023 anger att AI-försök inte gav större fördelar än traditionell metod för avverkningsdetektion, men kan hjälpa för gallring. Detta är inte belägg för att Utförda avverkningar-lagret i sig bygger på AI/flygbilder.

Metodförslag och experimentplan finns i `docs/SENTINEL_IMAGE_METHOD_INVENTORY_2026-12-07.md`. Ingen rasterhämtning, bildexport, pixelanalys, modellträning eller produktionsändring utfördes.
## 2026-12-07 – Lantmäteriet: säker HTTP-fasdiagnostik implementerad på PR-branch

Kodändring på branch `fix/lantmateriet-pilot-safe-http-diagnostics` skiljer nu mellan HTTP-fel i STAC-inventering, asset-GET och GeoPackage-validering. Loggen kan endast innehålla fast fasetikett, numerisk HTTP-statuskod och kommun-ID för asset-/valideringsfas. URL, query-parametrar, headers, svarskropp och rå exceptiontext skrivs inte ut. Fel ger fortsatt fail-closed. Temporärfiler hanteras fortsatt i `TemporaryDirectory`.

Regressionstester omfattar 401, 403, 429 och 500 för alla tre faser samt sanerad CLI-utdata och tempstädning. PR/CI återstår att verifiera. Ingen pilotkörning har startats om. Nästa steg är att invänta och granska PR-kontrollerna; ingen ny GET innan detta är verifierat och operatören fattat ett separat beslut.

## 2026-12-07 – Sentinel: referensfältens semantik och kvalitetsbegränsningar

## 2026-12-07 – Sentinel: verifierad referenssemantik och bilddatumprofil

Skogsstyrelsens produktbeskrivning *Utförda avverkningar* (2026-01-13, s. 2–3) definierar `Arendear` som registreringsår för anmälan/ansökan, `Avvdatum` som datum för avverkning, `KallaDatum` som ursprung för avverkningsdatumet och `Forebild`/`Efterbild` som gammal respektive ny bild i skillnadsanalysen. Vid `KallaDatum=Uppgift saknas` är det vanligen Skogsstyrelsens personal som registrerat datumet. Skillnaden mellan `Arendear` och `Avvdatum` i 1 380/1 631 poster är därför inte i sig ett datakvalitetsfel: fälten avser olika händelser.

Produktbeskrivningen anger att referenslagret bygger på satellitbilders skillnadsanalys. Före 2022 detekterades drygt hälften automatiskt och resterande granskades manuellt; från 2022 sker detekteringen helt automatiskt, med potentiellt snabbare resultat men större osäkerhet. Vintertid uppdateras inte lagret eftersom nya satellitbilder inte hämtas. Oanmälda avverkningar och avverkningar under 0,5 ha visas inte. Skogsstyrelsen beskriver produkten som vägledande och olämplig att direkt använda för statistik/utvärdering; felaktiga detektioner kan förekomma, särskilt i lövdominerad skog. Kopplingen till anmälan/ansökan skedde manuellt före 2022 och automatiskt från 2022.

**Metodbeslut:** använd `Avvdatum` som källans rapporterade avverkningsdatum med `KallaDatum` som proveniens, men inte som exakt ground-truth för startögonblicket eller första synliga förändring. Kalibreringen ska redovisa metodregim, källkategori, minsta areal, anmälningsurval, vinteruppehåll och detektionsosäkerhet.

Explorativ datumextraktion från befintlig Gräsmyr-snapshot (endast tydliga Sentinel-liknande `YYYY-MM-DD` och `YYYYMMDDT...`-mönster; övriga bildnamn oparsade) visar:
- `Bildanalys`: 516/517 objekt där datum kunde läsas ur `Efterbild` har samma kalenderdatum som `Avvdatum` när epochvärdet tolkas i Europe/Stockholm.
- `Förändringsanalys`: motsvarande matchning i 149/151 objekt med läsbart datum i `Efterbild`.
- I 67 `Förändringsanalys`-objekt där datum kunde extraheras ur både `Forebild` och `Efterbild` ligger `Avvdatum` inom det inklusiva bilddatumintervallet.

Detta är en empirisk arbetshypotes, inte en fastslagen källregel eller verifiering av scenmetadata. Bildnamnen måste slås upp mot officiella Sentinel-2-produktmetadata och kontrolleras visuellt/semantiskt innan de används som tidsgränser. Ett fåtal undantag finns och äldre bildnamn har blandade format.

Källa: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf


## 2026-12-07 – Lantmäteriet: två bekräftade pilotförsök stoppade av HTTPError

- Manuella workflow-körningar [#47713767932](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47713767932) och [#47714310099](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47714310099) avslutades med `failure`.
- I båda körningarna passerade checkout, Python 3.12 och installation av QA-beroenden. Felet inträffade i steget `Run fresh STAC inventory, bounded GET and ephemeral validation`, där programmet returnerade `{"status":"failed_closed","error_type":"HTTPError","asset_urls_logged":0,"azure_writes":0}`.
- Programmet sanerar avsiktligt HTTP-undantag och loggar inte URL:er. Nuvarande logg anger därför inte HTTP-statuskod eller om felet inträffade under STAC-inventeringen eller vid någon av asset-hämtningarna. Orsaken är ännu inte fastställd; anta inte att det rör sig om autentisering, behörighet eller nedladdningshost.
- Körningarna rapporterade noll Azure-skrivningar. De rapporterar inte tillräcklig fasinformation för att fastställa om någon asset-GET hann genomföras före felet. Eventuella temporärfiler hanteras av `TemporaryDirectory` och städas när processen lämnar blocket.
- **Nästa steg:** förbättra felsökningen med en explicit intern fasmarkör och säker diagnostik för `HTTPError.code` (utan URL, headers, body eller signerade parametrar). Lägg till tester som verifierar att statuskod och fas kan rapporteras utan att känslig information exponeras. Kör inte om piloten innan detta är på plats och granskad.
## 2026-12-07 – Sentinel: preliminär datumkontroll av utförd-avverkning-lagret

Befintlig snapshot `data/completed_latest.json` (kontrollerad 2026-12-02) omfattar 1 631 objekt inom Gräsmyr 10 km, inte nationellt. `Avvdatum` är ifyllt för alla objekt som epoch-millisekunder; `KallaDatum` anger fem observerade kategorier. Året i `Avvdatum` avviker från `Arendear` för 1 380/1 631 objekt (84,61 %). Fälten är inte utbytbara och datumsemantiken är fortfarande obekräftad. `Forebild`/`Efterbild` är bildreferenser, inte verifierade acquisition timestamps. Se [preliminär referensdataaudit](SENTINEL_REFERENCE_DATA_AUDIT_2026-12-07.md).

Ingen livehämtning eller produktionsändring ingår. Nästa steg är att verifiera ArcGIS-fältmetadata/källdokumentation innan någon datumvariabel används som facit.

## 2026-12-06 – Lantmäteriet: separat workflow för bekräftad read-only-pilot (PR #1061)

- PR [#1061](https://github.com/dahlinrobert-lgtm/Skog/pull/1061) är mergad i `main` (merge commit `fff0d7a92350530a860575a93c757166e5211fc0`). Den inför ett separat manuellt workflow för endast Luleå 2580 och Boden 2582. Befintligt STAC inventory-workflow förblir read-only metadata/plan-only och laddar inte ned assets.
- Nedladdningsworkflowet kräver `confirm_download=true` vid varje dispatch; standard är `false`. Merge startade inte hämtningen.
- Färsk STAC-inventering och nedladdningsplan hålls i minnet. Endast `dl1.lantmateriet.se` tillåts. Byteantal, lokalt beräknad SHA-256, ZIP-integritet och befintlig GeoPackage-schema-/relationsvalidator kontrolleras.
- URL:er och råa request-undantag loggas inte. Paket tas bort med temporärkatalogen. Inga artifacts, Azure-writes, permanenta filer, import eller kundpublicering.
- Test för explicit bekräftelse och sanerad utdata är kopplat till GeoPackage CI. Post-merge GeoPackage validation #131, Snapshot storage #881 och Customer UI #1112 kördes på merge-commit `fff0d7a`; samtliga var `in_progress` vid senaste kontroll. Regional monitoring #716 var `pending`.
- **Nästa steg:** verifiera de tre post-merge CI-utfallen. Efter grönt CI kan den manuella körningen startas med uttrycklig `confirm_download=true` efter separat operatörsbeslut; kontrollera båda kommunernas hash och QA-resultat innan någon separat lagrings-/importdiskussion.

- PR [#1061](https://github.com/dahlinrobert-lgtm/Skog/pull/1061) inför ett separat manuellt workflow för endast Luleå 2580 och Boden 2582. Befintligt STAC inventory-workflow förblir read-only metadata/plan-only och laddar inte ned assets.
- Nedladdningsworkflowet kräver `confirm_download=true` vid varje dispatch; standard är `false`. PR-skapandet eller merge startar ingen hämtning.
- Färsk STAC-inventering och nedladdningsplan hålls i minnet. Endast `dl1.lantmateriet.se` tillåts. Byteantal, lokalt beräknad SHA-256, ZIP-integritet och befintlig GeoPackage-schema-/relationsvalidator kontrolleras.
- URL:er och råa request-undantag loggas inte. Paket tas bort med temporärkatalogen. Inga artifacts, Azure-writes, permanenta filer, import eller kundpublicering.
- Test för explicit bekräftelse och sanerad utdata är kopplat till GeoPackage CI; verifiering inväntas.
- **Nästa steg:** invänta CI för PR #1061. Efter merge kan den manuella körningen startas med uttrycklig `confirm_download=true`; kontrollera båda kommunernas hash och QA-resultat innan någon separat lagrings-/importdiskussion.

## 2026-12-06 – Lantmäteriet: rättighetsstatus för nedladdningsprodukten förtydligad

- Beslut LM2026/171968 är redan dokumenterat i `docs/rights-and-restrictions-matrix.md`: bifall 2026-12-04 för **Fastighetsindelning Nedladdning, vektor**, avsett kommersiellt kart-/analysändamål och angiven Azure-miljö (StorageV2, Sweden Central, LRS). Den beviljade användningen ska inte längre anges som en generell olöst rättighetsfråga.
- Villkoren omfattar den beskrivna tjänsten, inte fristående rådataförsäljning eller rådataexport. CC BY 4.0-attribution/bearbetningsuppgift och nödvändighetsbegränsad personuppgiftsbehandling ska följas.
- OAPIF/Fastighetsindelning Direkt ingår inte i beslutet och förblir separat.
- Kvarvarande grindar är avgränsade: dokumentera Skogs personuppgiftsansvar/biträdesroller och rättsliga grund, fastställ retention/gallring inklusive backup/PITR/WAL, verifiera faktisk Azure-konfiguration/avtalskedja mot beslutet och implementera attribution i kundnära kart-/analysytor.
- Run #5 verifierade plan-only för 2580/2582. Nästa tekniska steg är att förbereda en begränsad read-only hämtning/lokal QA enligt befintlig adapter. Denna notering innebär inte att en GET eller Azure-write har utförts eller beställts.

## 2026-12-06 – Lantmäteriet: plan-only pilot verifierad i live-run #5

- PR #1056 och dokumentations-PR #1057 är mergade i `main`.
- Post-merge CI på slutlig PR #1056-head passerade: två `test`-jobb och `customer-ui-tests` med `success`.
- Read-only STAC item inventory run #5 ([47711581654](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47711581654)) avslutades med `success`. Jobbet `stac-item-inventory` passerade, 290 items lästes, `COVERAGE_EXACT=true`, `ASSET_HTTPS_HOSTS=["dl1.lantmateriet.se"]` och `ASSETS_WITHOUT_VALID_HTTPS_HOST=0`.
- In-memory plan-only gav `status=plan_only`, exakt två kommuner (Luleå 2580 och Boden 2582), `planned_bytes=45011914` och `expected_sha256=null` för båda paketen.
- Loggen verifierar `network_requests=0`, `persistent_files=0`, `azure_writes=0`, `ASSET_DOWNLOADS=0` och `AZURE_WRITES=0`. Inga workflow-artefakter publicerades.
- **Slutsats:** den avgränsade metadata-/plan-only-piloten för 2580/2582 är verifierad. Detta verifierar inte nedladdning eller paketens aktuella ZIP-innehåll.
- **Ej godkänt/ej utfört:** asset-GET, ZIP-nedladdning/innehållsvalidering i denna körning, Azure-write, permanent lagring, produktionsimport och kundvisning. Kommersiella användningsrättigheter, ändamål, dataskydd och retention måste bedömas separat innan faktisk hämtning.

- Read-only STAC inventory run #4 (`47710360534`) är `success` på main efter PR #1055. Inventeringen verifierade 290/290 kommuner, noll dubbletter, ogiltiga, saknade eller okända kommunkoder och `COVERAGE_EXACT=true`.
- Alla 290 data-assets hade validerad HTTPS-host; enda observerade host var `dl1.lantmateriet.se`, och `ASSETS_WITHOUT_VALID_HTTPS_HOST=0`.
- Pilotmetadata: Luleå 2580 28 044 604 byte; Boden 2582 16 967 310 byte. Båda saknar STAC-checksumma. Ingen asset har laddats ned.
- PR [#1056](https://github.com/dahlinrobert-lgtm/Skog/pull/1056) är mergad i `main` (merge commit `cbe129cc9844c3e0482f9261e512f5f0c47b20c5`). Workflowet väljer uttryckligen 2580 och 2582 och använder explicit host-allowlist `dl1.lantmateriet.se`. Planen byggs direkt från live-inventeringen i minnet; hrefs skrivs inte ut eller publiceras som artefakt.
- Plan-only-utdata anger noll nätverksanrop, noll beständiga filer och noll Azure-skrivningar. Befintlig adapter validerar täckning, assettyp, storlek, host och gränsvärden; checksumma får vara null i plan-only. Post-merge CI på slutlig PR-head är grön: två `test`-jobb och `customer-ui-tests`.
- **Nästa steg:** kör manuellt [inventory-workflowet](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/lantmateriet-stac-readonly-item-inventory.yml) på `main`. Verifiera `plan_only` för exakt två kommuner, rätt bytesumma och sanerad utdata. Ingen asset-GET ingår.
- **Ej godkänt/ej utfört:** faktisk asset-GET, ZIP-validering av dessa aktuella paket, Azure-write, produktionsimport och kundvisning. Rättighets-/ändamåls-/dataskydds-/retentionbedömning saknas fortsatt för faktisk hämtning.

## 2026-12-06 – Lantmäteriet: post-merge CI och nästa säkra asset-host-steg

- PR #1053 är mergad i `main` (merge commit `c45bebcd88cae21325ea18ee3928162b7201947b`). Dokumentationstilläggen är verifierade i PR-diffen och på main.
- Adapter PR #1052: post-merge GeoPackage validation #121, Snapshot storage #870 och Customer UI #1112 har alla avslutats med `success`. Den separata regionala monitoring-körningen #715 var fortfarande `in_progress` vid senaste kontroll; den är inte en av de tre adapterkontrollerna.
- STAC item inventory run #2 (`47672729812`) är `success`: 29 item-sidor, 290 items, exakt 290/290 kommunkodsmatchning mot SCB 2026. En `application/zip` data-asset per kommun. Luleå 2580: 28 044 604 byte; Boden 2582: 16 967 310 byte. Båda saknar checksumma i STAC-metadata (`checksum: null`).
- Workflowets loggutskrift utelämnar avsiktligt fullständiga asset-hrefs. Därför går asset-host inte att verifiera från den befintliga körningens loggar. Host får inte gissas eller allowlistas från asset-titel.
- PR [#1054](https://github.com/dahlinrobert-lgtm/Skog/pull/1054) är mergad i `main` (merge commit `fb0ad1462c615b4937a7292ec8f0ecb007ede7c9`). Item-inventory-runnern rapporterar nu endast validerade HTTPS-hostnamn och antal felaktiga/missing-host assets; fullständiga asset-URL:er skrivs inte ut.
- De tre PR #1054-huvudkontrollerna var ännu pågående vid senaste kontroll. Regional monitoring #715 var också pågående.
- **Nästa steg:** verifiera att PR #1054:s CI är grön och kör därefter manuell read-only STAC item inventory för att fastställa hostnamn för Luleå 2580 och Boden 2582. Gå vidare med plan-only först när hosten är hämtad från körningens metadata.
- **Säkerhetsgräns:** ingen asset-GET, ZIP-nedladdning, Azure-write, permanent lagring, produktionsimport eller kundpublicering har utförts. Checksumma saknas i källmetadata för pilotpaketen; plan-only kan fortfarande kontrollera storlek/host, men eventuell nedladdningsgrind måste uttryckligen hantera avsaknad av källchecksumma.

## 2026-12-06 – Lantmäteriet: bounded ephemeral read-only ZIP-adapter – PR #1052 MERGAD

PR [#1052](https://github.com/dahlinrobert-lgtm/Skog/pull/1052) är mergad i `main` (merge commit `7080b291754b4752782909bacc20c92f113b3212`; PR-head `acc57136697767d59c7dcc53e7232f2eb61f99b2`). Adaptern `scripts/lantmateriet_bounded_readonly_download.py` och dess syntetiska tester finns nu i main. Standardläget är plan-only utan nätverksanrop. Faktisk GET kräver explicit operatörsbekräftelse, allowlistad HTTPS-host och en/två valda kommuner; hämtade ZIP valideras i temporär katalog och ingen Azure-write/aktiv versionsändring görs.

Testfixen skiljer avkortad response body från felaktig HTTP Content-Length genom två separata testfall. Post-merge CI GeoPackage #121, Snapshot storage #870 och customer UI #1112 är startade men ännu inte verifierade som success vid denna dokumentationsuppdatering.

**Nästa steg:** verifiera alla tre post-merge CI-körningarna; hämta/inspektera sedan fullständig STAC discovery JSON med faktiska asset-hrefs, fastställ asset-host från källmetadata och kör plan-only för Luleå (2580) och Boden (2582). Ingen faktisk nedladdning före separat rättighets-, ändamåls-, dataskydds- och retentiongrind. Ingen live asset-GET eller produktionsimport har utförts.

---

## 2026-12-06 – Lantmäteriet: avgränsad read-only ZIP-adapter (PR under arbete)

En ny `scripts/lantmateriet_bounded_readonly_download.py` finns på separat branch. Den tar komplett STAC discovery JSON, kräver exakt 290/290 kommunkodstäckning, väljer uttryckligen en eller två kommuner, en enda ZIP-dataasset per kommun, explicit HTTPS-host allowlist och bytegränser (64 MiB per paket/128 MiB totalt). Default är plan-only utan nätverksanrop. GET kräver explicit `--download --confirm-authorized-download`. Nedladdade filer valideras av befintlig GeoPackage-validator i temporär katalog och tas bort vid processens slut. Inga Azure writes eller aktiva versioner ändras.

Syntetiska regressionstester och CI-koppling är tillagda men ännu ej verifierade. Asset-host är inte fastställd i denna kodgranskning och får inte gissas. Kommersiell rätt, ändamål, retention och dataskydd måste fortsatt godkännas separat innan faktisk GET.

---

## 2026-12-06 – Lantmäteriet: nationell release kopplad till inventory-envelope – PR #1047 mergad

PR [#1047](https://github.com/dahlinrobert-lgtm/Skog/pull/1047) är mergad i `main` (merge commit `51b171bc1bca5f9c179b2379b323aa7178bb737f`; head `8116729eb2c88738b58f6c1a7c843380f31e7b93`). `NationalReleaseStore.publish()` tar nu ett SHA-256-validerat inventory-envelope och härleder kommunmedlemskap/digest från detta. Hela envelopet bevaras i release-manifestet och kontrolleras vid readback. JSON-filerna skrivs och hashverifieras över exakt samma kanoniska bytes utan suffixbytes.

Post-merge-kontroller på PR-head passerade: GeoPackage validation, Snapshot storage och customer UI (alla `success`). Tidigare felaktiga newline-/JSON-serialiseringsförsök är åtgärdade.

**Avgränsning:** lokal metadata-/referensmodell endast. Ingen STAC-livehämtning, ZIP-download, Azure-write, produktionsimport eller kundpublicering. Kommersiella/GDPR-rättigheter enligt LM2026/171968 kvarstår separat.

---

## 2026-12-06 – Lantmäteriet: LF-readback korrigerad (PR #1047)

CI #114 och #862 visade att LF skrevs korrekt men readback-hashning och testassertion fortfarande använde fel byte-sekvens. Båda manifesthashningarna använder nu `removesuffix(b"\\n")` och regressionstestet verifierar verklig LF och frånvaro av bokstavlig backslash-n. Ny CI återstår. Inga produktionsdata eller Azure-resurser berörs.

---

## 2026-12-06 – Lantmäteriet: korrigering av newline-serialisering i PR #1047

Körningarna #111 (GeoPackage) och #859 (Snapshot storage) visade att föregående fix inte nådde rätt byte-/strängrepresentation. `_atomic_json()` skrev fortsatt literal backslash-n i `active.json`, vilket gav `JSONDecodeError: Extra data`. Ny commit ändrar Python bytes-literal till korrekt LF och lägger till explicita regressionassertioner. Ny CI-verifiering återstår.

---

## 2026-12-06 – Lantmäteriet: CI-fel och korrigering (PR #1047)

PR #1047:s två misslyckade workflow (GeoPackage validation #109 och Snapshot storage #857) delade en rotorsak: `active.json` skrevs med bokstavliga `\\n`-tecken, vilket gjorde filen ogiltig JSON vid readback. En oberoende testassertion för tomt envelope förväntade feltexten `non-empty`, medan nuvarande envelope-validator rapporterar `invalid source_id`. Båda korrigeras i PR-branchen; ny CI-verifiering återstår. Inga produktionsdata eller Azure-resurser berörs.

---

## 2026-12-06 – Lantmäteriet: nationell release binds till validerat inventory-envelope (PR under arbete)

Den nationella lokala referensmodellen ändras så att `NationalReleaseStore.publish()` endast tar ett SHA-256-validerat `inventory_envelope`. Kommunmedlemskap och inventory-digest härleds ur envelopet; release-manifestet bevarar envelopet och binder source/collection/run/tidpunkt samt medlemskap. Aktiv release validerar åter kopplingen mellan manifest och envelope. Syntetiska regressionstester täcker tampering, ofullständigt inventory, saknad kommun, idempotens och skydd av aktiv pekare.

Detta är metadata-/referenskod, inte produktionsadapter. Ingen STAC-livehämtning, ZIP-download, Azure-write, produktionsimport eller kundpublicering utförs. CI för PR återstår. Rättighets-/GDPR-grind enligt LM2026/171968 kvarstår separat.
## 2026-12-06 – SCB:s befintliga kommungeometrier: 2024–2026 QA

- Read-only QA har nu genomförts på OneDrive-originalen `Kommun_2024.gml`, `Kommun_2025.gml` och `Kommun_2026.gml`.
- Alla tre har 290 features, EPSG:3006, 290 unika kommunkoder med exakt mängdmatchning mot SCB 2026-korsreferensen, korrekt årsvärde, välformad XML och inga null-/tomma geometrier.
- Ogiltiga topologier: 2024 6/290 (Leksand, Heby, Berg, Örebro, Vara, Strängnäs); 2025 1/290 (Leksand); 2026 1/290 (Leksand). Leksands självskärning ligger vid samma rapporterade koordinat i samtliga tre år.
- 2026 är därmed den bästa aktuella basen av de undersökta årgångarna, men ska inte godkännas för produktion förrän Leksandsavvikelsen har en explicit policy. Original ska bevaras; eventuell `make_valid`-geometri blir separat härlett derivat.
- QA-CSV:ns tidigare ERROR/0-byte-status för 2024–2026 motsäger de nu lästa råfilerna. Bevara historisk QA och dokumentera ny QA knuten till SHA-256.
- **Nästa steg:** bedöm Leksands självskärning och gör separat licens-/villkorskontroll för SCB WFS. Därefter kan en kommungeometri-referens byggas från 2026 med original + eventuellt godkänt derivat, utan ny SCB-hämtning.

---

## 2026-12-06 – SCB Kommun_2026.gml: read-only QA

- Återfunnen OneDrive-fil `Skogskoll/viltolycka_NVR/reference/nvdb-vagnummer/municipality-boundaries/scb/raw/Kommun_2026.gml` har hämtats och analyserats read-only.
- 16 187 762 byte; SHA-256 `5b4d0d1833ef7ff2a01beed59fa1494cc8350bb901991606d7c830f5fff17121`; välformad XML; lager `Kommun_2026`; 290 features; EPSG:3006.
- 290 unika kommunkoder matchar exakt 2026 års SCB-crosswalk i GitHub (290/290, inga saknade/okända). Alla årsvärden 2026; inga null-/tomma geometrier.
- 148 Polygon + 142 MultiPolygon; 959 polygonkomponenter; 534 701 koordinatpar. 289/290 geometrier är topologiskt giltiga.
- Leksands kommun (2029) har en självskärning vid `6742425.268 521414.457`. Diagnostisk `make_valid` gav en giltig 11-delad MultiPolygon, cirka +11 808 m² (+0,000833 %) area, men ingen reparation har sparats eller godkänts.
- Befintlig QA-CSV markerar 2026 som ERROR/0 byte trots att den nuvarande OneDrive-råfilen är en läsbar 16,19 MB GML. Dokumentera avvikelsen; skriv inte över gammal QA-historik.
- **Nästa steg:** granska Leksandsgeometrins självskärning och besluta om en separat, versionsmärkt reparerad analyskopia får användas; kör därefter motsvarande read-only QA på 2025/2024 om historisk jämförelse behövs. Kontrollera SCB:s licensvillkor separat. Bevara originalet.
- Ingen originalfil ändrades. Analysen gjordes i en tillfällig miljö. Ingen produktionsimport, kundpublicering eller Azure-write.


## 2026-12-06 – SCB:s befintliga kommungränsdata återfunna i OneDrive

- OneDrive-inventeringen hittade redan lagrade SCB WFS GML-årsfiler i `Skogskoll/viltolycka_NVR/reference/nvdb-vagnummer/municipality-boundaries/scb/`, med `raw/`, `qa/` och `quarantine/`.
- Råmappen listar `Kommun_2016.gml` till och med `Kommun_2026.gml` (11 årsfiler). Exempelvis är 2016-filen 19 823 203 byte, 2020-filen 19 884 587 byte och 2026-filen 16 187 762 byte.
- `manifest.json` anger SCB WFS, lager per år (`Kommun_YYYY`), EPSG:3006, årsspann 2016–2026 och 11 förväntade år. Manifestet anger inte någon licens; återanvändningsrätten måste verifieras mot SCB:s aktuella villkor/metadata innan extern eller kommersiell användning.
- `qa/scb_collection_2016_2026.csv` anger status OK för 2016 och 2020: 290 features, 290 unika kommunkoder, 0 dubbletter, 0 saknad geometri och 0 felaktiga årsvärden. 2016 har 957 polygoner/660 156 koordinatpar; 2020 har 951 polygoner/662 356 koordinatpar.
- Samma QA-rapport anger ERROR för 2017–2019 och 2021–2026 med noll registrerade features/bytes i rapporten. Samtidigt listar OneDrive-råmappen faktiska GML-filer för samtliga dessa år, inklusive 2026 (16 187 762 byte). Det finns alltså en avvikelse mellan råfilinventeringen och QA-manifestet som måste lösas genom ny kontroll av filernas verkliga innehåll och SHA-256. Förekomsten av en fil är inte bevis på att den innehåller giltig GML/geometri.
- `quarantine/` innehåller separata `.blocked.html`-filer för flera år; de ska inte blandas ihop med GML-originalen.
- **Slutsats:** SCB-kommungeometrier finns redan arkiverade. 2016 och 2020 har dokumenterad godkänd QA. 2026 är särskilt intressant men ännu inte godkänd; den ska inte användas som aktuell gränsgeometri förrän innehåll, 290 kommunkoder, CRS, geometrier, topologi och checksumma verifierats.
- **Nästa steg:** genomför en strikt read-only re-QA av de befintliga GML-filerna, med prioritet 2026 och därefter 2025/2024. Bevara alla original och felaktiga/blocked svar separat; inga filer skrivs över eller gallras. Bekräfta SCB:s exakta licens och attribution separat.
- OneDrive connectorns innehållshämtning gav intermittent 403 `Database Is Read Only` för manifest-/GML-filer, men listning och hämtning av QA-CSV samt manifest fungerade delvis. Ingen rå GML har laddats ned eller lästs geometriskt i denna kontroll.

---

## 2026-12-06 – Kontroll av befintlig SCB-kommungeometri

- GitHub `main` har kontrollerats före fortsatt arbete. Den befintliga `data-platform/reference/municipality_codes_scb_2026.csv` innehåller 290 kommuners kod/namn och CC0-metadata, men ingen geometri.
- Lantmäteriets Ortnamn-GeoPackage/index innehåller kommunmärkta ortnamnspunkter/etikettpositioner, inte kommunpolygoner.
- Ingen verifierad kommun-/länsgränsgeometri hittades i den riktade sökningen i GitHub `main`. Tidigare geometri-audit anger också att nationell kommungräns-/adjacensdata inte användes.
- Lantmäteriets kommunvisa fastighetsindelningspaket är inte automatiskt administrativa kommungränser.
- **Nästa steg:** kontrollera lagringsinventeringen/OneDrive efter befintlig SCB- eller Lantmäteriet-administrativ geometri. Om den saknas, hämta officiell SCB-geometri read-only och QA-verifiera CRS, lager, täckning, kodnycklar, topologi och checksummor innan Sentinel-inventeringen.
- Ingen extern geometri hämtades och ingen kod, källdata eller drift ändrades.

---

## 2026-12-06 – Copernicus Sentinel för skogsförändring: teknisk förstudie

Förstudien är dokumenterad i [SENTINEL_FOREST_CHANGE_FEASIBILITY_2026-12-06.md](SENTINEL_FOREST_CHANGE_FEASIBILITY_2026-12-06.md).

**Verifierat nuläge:** `scripts/monitor.py` använder CDSE STAC för `sentinel-1-grd` och `sentinel-2-l2a`, med pagination och scenmetadata. Den befintliga regionala konfigurationen är Gräsmyr med 10 km sökområde. Flödet laddar inte ned raster och gör ingen pixelbaserad skogsförändringsanalys.

**Korrigerad pilotgeografi:** utvalda kommuner och/eller län. Jaktområden/Älgdata är ett separat spår och ska inte användas som pilotindelning för avverkningsbevakning.

**Rättigheter och drift:** Sentinel-data har fri, full och öppen användning enligt EU:s Sentinel-villkor, inklusive kommersiella bearbetade tjänster med föreskriven källangivelse. CDSE:s API- och bearbetningstjänster har separata kvoter och fair-use-begränsningar. Detaljer finns i förstudien.

Ingen kod, rasterhämtning, Azure-write, produktionsschemaläggning eller kundpublicering har ändrats/genomförts.

**Nästa steg:** besluta kommunkoder/län för piloturvalet och bygg en separat read-only STAC-inventering. Ofullständig körning får aldrig tolkas som saknade scener eller frånvaro av skogsförändring.

---

## 2026-12-06 – Lantmäteriet: inventory-envelope under implementation

En separat PR-branch innehåller ett kanoniskt SHA-256-bundet inventory-envelope och strikt typning av kommunmodellens numeriska fält. Envelopet binder source/collection/run/tidpunkt och sorterade kommunposter till asset-nyckel, byteantal och valfri käll-SHA-256. Ändringen är inte mergad; CI återstår. Ingen källdatahämtning eller Azure-write ingår.

---

## 2026-12-06 – Lantmäteriet: read-only produktionskedjegranskning

Read-only-granskningen dokumenterad i [produktionskedjans readiness-audit](LANTMATERIET_PRODUCTION_PIPELINE_READINESS_AUDIT_2026-12-06.md). De befintliga kommun- och nationella publiceringsmodellerna är lokala metadatareferensmodeller, inte payloadlagring eller Azure-/Supabase-produktionsadaptrar. Den nationella release-modellen får kodlista och inventory-digest från anroparen; kopplingen till ett verifierat, versionsbundet STAC-inventory behöver göras explicit. Kommunmodellens heltalsfält bör avvisa bool-värden. 50-pakets-QA och 21-paketsanalysen är urval, inte bevis för 290/290 innehållsvalidering. Rättighets- och GDPR-grindar enligt LM2026/171968 kvarstår separat. Ingen kod, källdata, Azure-resurs eller release ändrades.

**Nästa steg:** bygg och testa inventory-envelope samt strikt fältvalidering, därefter read-only/torrkörningsadapter för begränsad paketinhämtning och main-validatorn. 290-paketsimport och kundpublicering är inte godkända av denna granskning.

---

## 2026-12-06 – Lantmäteriet Azure synthetic create-only upload probe: liveverifierad

GitHub Actions-run [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47703995155) på `main` (commit `208eb5e7db40dc782dac0be9ca8174a37feaea84`) genomförde en verklig syntetisk Azure-write med den dedikerade Lantmäteriet-identiteten till `lantmateriet-fastighetsdata`. OIDC-login och subscriptionkontroll passerade. Den faktiska adaptern publicerade en syntetisk ZIP med create-only, verifierade metadata och readback-innehåll med SHA-256/byteantal och skrev manifest sist. Första körningen gav `newly_uploaded_packages=1`, `manifest_created=true`. Identisk retry gav `newly_uploaded_packages=0`, `manifest_created=false` med samma manifesthash. Resultatloggen redovisade exakt två beständiga objekt under `deliveries/synthetic-run-47703995155/`: `packages/synthetic.zip` och `manifest.json`; ingen cleanup utfördes. Slutsats: live create-only, readback och idempotent retry är verifierade för denna syntetiska leverans.

**Avgränsning:** detta är inte en produktionsimport. 290 kommunpaket, schemalagd import och kundpublicering är fortsatt avstängda. Testet validerar inte volym-/parallellbeteende eller WORM-policy i sig. Kommersiella lagrings- och visningsrättigheter enligt LM2026/171968 ska kontrolleras separat; OAPIF hålls separat.

---

## 2026-12-06 – Lantmäteriet importadapter: write-probe förbereds, inte körd

Den lokala create-only-adaptern har granskats mot den verifierade OIDC/read-only-identiteten. Den använder `overwrite=False`, kontrollerar lokala paket mot manifestets SHA-256/storlek, verifierar befintliga/nyskapade blobs med metadata och readback, och skriver manifest sist. Read-only Actions-run #4 är grön men bevisar inte Blob write eller Azure-serverns create-only-beteende.

Kodgranskningen identifierade att adapterhashningen förutsatte `read()` på download-stream, medan Azure SDK:s `StorageStreamDownloader` även erbjuder chunkbaserad läsning. Hårdningsändringen lägger till stöd för `chunks()`, striktare relativa sökvägar, symlinkskydd och korrekt inventering av nästlade filer med namnet `manifest.json`. Syntetiska regressionstester läggs till.

Ett separat manuellt workflow för syntetisk create-only-write och idempotent retry förbereds. Det skapar endast ett litet syntetiskt ZIP och ett manifest under unikt `deliveries/synthetic-run-<run_id>/`, använder den dedikerade identiteten och kräver explicit `confirm_synthetic_write=true`. Det utför ingen listning, delete, overwrite eller automatisk cleanup. **Workflowet är inte kört och ingen write har utförts.**

290 kommunpaket, produktionsimport och kundpublicering är fortsatt utanför denna fas. Rättighetsvillkoren för LM2026/171968 ska fortsatt följas; OAPIF hålls separat.

---

## 2026-12-06 – Lantmäteriet Azure OIDC/containerbehörighet liveverifierad

Manuell GitHub Actions-körning [#4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702664405) på `main` slutfördes med `success` efter merge av PR #1041. OIDC-login med den separata GitHub-secret-konfigurerade Lantmäteriet-identiteten och val av förväntad subscription passerade. Fyra Storage-prober passerade: containerenumerering nekades, `Blob.List` nekades i `lantmateriet-fastighetsdata`, bloblistning nekades i annan container (`metadata`), och läsning av den namngivna syntetiska blobben `__permission_probe__/oidc-canary.txt` lyckades.

Körning #3 ([run 47702419399](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702419399)) hade lyckad OIDC-login och subscriptionkontroll, men avbröts eftersom workflowet inte kände igen Azure CLI:s textbaserade behörighetsnekande. PR #1041 utökade endast felmatchningen; inga Azure-RBAC- eller resursinställningar ändrades.

Azure-loggen för körning #4 visar att canaryn hade storleken 204 byte och att den namngivna blobben kunde laddas ned. Den syntetiska filen ligger kvar under `__permission_probe__/`. Detta verifierar de testade operationerna, men utgör inte en fullständig inventering av gruppbaserade/ärvda tilldelningar eller samtliga andra åtkomstmekanismer. Ingen ZIP-/originaldata har laddats upp och ingen produktionsimport eller kundpublicering har skett.

**Nästa steg:** använd den verifierade OIDC- och read-only-behörighetskonfigurationen som grund för separat granskning av produktionsimportens faktiska operationer och create-only/immutability. Rättigheter för kommersiell lagring och kundvisning förblir en separat grind.

---

## 2026-12-06 – Lantmäteriet Azure OIDC/containerbehörighet liveverifierad

Manuell GitHub Actions-körning [#4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702664405) på `main` slutfördes med `success` efter merge av PR #1041. OIDC-login med den separata GitHub-secret-konfigurerade Lantmäteriet-identiteten och val av förväntad subscription passerade. Fyra Storage-prober passerade: containerenumerering nekades, `Blob.List` nekades i `lantmateriet-fastighetsdata`, bloblistning nekades i annan container (`metadata`), och läsning av den namngivna syntetiska blobben `__permission_probe__/oidc-canary.txt` lyckades.

Körning #3 ([run 47702419399](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702419399)) hade redan lyckad OIDC-login och subscriptionkontroll, men avbröts eftersom workflowet inte kände igen Azure CLI:s textbaserade behörighetsnekande. PR #1041 utökade endast felmatchningen; inga Azure-RBAC- eller resursinställningar ändrades.

Detta verifierar den avsedda read-only-behörighetsprofilen för de testade operationerna. Canary är syntetisk (204 byte enligt Azure Portal) och ligger kvar under `__permission_probe__/`. Ingen ZIP-/originaldata har laddats upp och ingen produktionsimport eller kundpublicering har skett. Testet är inte en fullständig inventering av gruppbaserade/ärvda tilldelningar eller alla andra möjliga åtkomstmekanismer.

**Nästa steg:** använd den verifierade OIDC- och read-only-behörighetskonfigurationen som grund för separat granskning av produktionsimportens faktiska operationer och create-only/immutability. Rättigheter för kommersiell lagring och kundvisning förblir en separat grind.

---

## 2026-12-06 – Lantmäteriet Azure OIDC-test #2 blockerad före Storage-test

GitHub Actions-run [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47699188917) på main passerade explicit branch-/RBAC-bekräftelse men föll i `azure/login@v2` med `AADSTS700016`: appidentifieraren hittades inte i angiven Entra-tenant. OIDC-jobbet fick token med förväntat GitHub issuer, main-subject och workflow-ref. Därefter hoppades samtliga Storage-steg över. Inga slutsatser kan dras om container-/bloblistning eller positiv blob-read.

Kontrollera Entra-appregistreringens Application (client) ID och Directory (tenant) ID samt federerade credential `lantmateriet-main` (issuer/subject/audience) mot workflowets värden. Ändra inte RBAC innan identitetsmappningen är verifierad. Användarens Cloud Shell-session kopplades ned; ingen output bekräftar att canary-upload blev klar. Canarystatus är därför okänd/ej verifierad, inte bekräftat skapad.

---
## 2026-12-06 – Lantmäteriet Azure RBAC: rolltilldelning och direkt IAM-inventering verifierade

Cloud Shell bekräftar customrollen `Skogsspan Lantmateriet Blob Writer` (ID `76b62011-4b1f-48f1-a03c-fa556d4a8897`) och rolltilldelningen `1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2` för service principal `ef30cf06-9d72-49f9-b3f1-256882a442ba`. Tilldelningen är begränsad till containern `lantmateriet-fastighetsdata` och har ABAC condition version `2.0` som nekar `Blob.List`. En separat `az role assignment list --all` filtrerad på principal-ID returnerade endast denna tilldelning. Det verifierar direkt tilldelningsinventering i prenumerationen, men inte eventuella gruppbaserade behörigheter eller andra åtkomstmekanismer.

Read-only OIDC-testet är ännu inte kört. Canary saknas och ingen blob har skrivits. Beständig syntetisk canary-write kräver uttryckligt godkännande. Efter godkännande kan workflowet testa nekad container-/bloblistning samt positiv läsning av en namngiven canary.

---

## 2026-12-06 – Lantmäteriet Azure RBAC: rolltilldelning skapad

Cloud Shell returnerade en lyckad role assignment: ID `1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2`, principal `ef30cf06-9d72-49f9-b3f1-256882a442ba`, custom role `76b62011-4b1f-48f1-a03c-fa556d4a8897`, exakt scope `.../containers/lantmateriet-fastighetsdata` och ABAC condition version `2.0` som nekar `Blob.List`. Detta verifierar att Azure accepterade tilldelningen. Den separata listinventeringen av andra/ärvda behörigheter återstår eftersom `az role assignment list --all` kombinerades med `--scope` och CLI avvisade den kombinationen.

Read-only OIDC-workflowet är ännu inte kört. En syntetisk canary finns inte verifierad och ingen blob har skrivits. Canary-write kräver separat uttryckligt godkännande.

---

## 2026-12-06 – Lantmäteriet Azure RBAC: custom role skapad, assignment återstår

Cloud Shell-utskriften visar att custom role definition `Skogsspan Lantmateriet Blob Writer` skapades med ID `76b62011-4b1f-48f1-a03c-fa556d4a8897`. Den har endast DataActions för blob read/write och inga Actions, NotActions eller NotDataActions. Försöket att skapa rolltilldelningen avbröts av interaktiv Bash (`bash: !: event not found`) innan Azure CLI kunde skicka villkoret; ingen ny role assignment är därför verifierad. CLI-varningen om condition-version är ett följdfel från att condition-argumentet inte kom fram.

Nästa steg är att stänga av Bash history expansion (`set +H`), inventera eventuella befintliga tilldelningar och skapa den container-scope-tilldelningen för principal `ef30cf06-9d72-49f9-b3f1-256882a442ba` med ABAC condition version `2.0` som nekar `Blob.List`. Kontrollera därefter live-rolltilldelningen och övriga direkta/ärvda behörigheter. Read-only OIDC-testet är ännu inte kört; syntetisk canary saknas och får inte skrivas utan separat uttryckligt godkännande. Ingen ZIP-/originaldata har laddats upp.

---

## 2026-12-06 – Lantmäteriet Fastighetsindelning Nedladdning: rättighet och Azure-pilotstatus

- Beslut LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor och den ansökta kommersiella kart-/analystjänsten med Azure Blob Storage i Sweden Central/LRS. Se `docs/rights-and-restrictions-matrix.md` för beslutets avgränsningar och villkor.
- Den privata containern `lantmateriet-fastighetsdata` är skapad och portalverifierad tom. Appregistreringen/service principalen `skogskoll-lantmateriet` och federerad credential `lantmateriet-main` finns.
- Ingen egen RBAC-roll har tilldelats den nya service principalen enligt senast dokumenterade container-IAM-vy. Custom role-definitionen är ännu inte skapad/tilldelad. Ingen Azure-importworkflow eller Azure-testupload finns. Microsofts ABAC-dokumentation visar att `blobs/read` inkluderar `Blob.List`; därför krävs en rolltilldelnings-condition som uttryckligen nekar list-suboperationen.
- Den lokala create-only-adaptern `scripts/lantmateriet_azure_blob_import.py` är inte Azure-ansluten. PR #1033 är mergad (`0790891748a61b2c77b829eaa7a50fd28dcee7d3`) och lägger till readback-kontroll av nyskapade blobbar och manifest, med fake-client regressionstester. PR-kontrollerna Lantmäteriet QA #97 och Snapshot storage #849 passerade. Post-merge-kontrollerna Lantmäteriet QA #99 (47688871294), Snapshot storage #851 (47688871377) och customer UI #1054 (47688871258) är `success`; regional monitoring #711 (47688871336) var fortfarande `in_progress` vid senaste kontroll.
- 290/290 STAC item-ID:n är tidigare liveverifierade som kommuntäckning. Separat OneDrive-underlag visar att 290 ZIP-paket har laddats ned; manifestet anger total ZIP-storlek 4 077 550 214 byte. Detta är inte ett Azure-arkiv eller ett nytt verifierat Azure-uploadresultat.
- Nästa steg efter godkända post-merge-kontroller är RBAC-granskning och tilldelning med ABAC-condition som nekar `Blob.List`. Ett manuellt read-only OIDC-kontrollworkflow finns nu i `.github/workflows/lantmateriet-azure-readonly-access-test.yml`; det kräver en redan skapad syntetisk canary och körs först efter rolltilldelning. Syntetisk Azure-write kräver separat uttryckligt godkännande. Rådatahistorik/retention, staging/backup/PITR/WAL och gallring får inte antas obegränsat tillåtna. OAPIF/Fastighetsindelning Direkt hålls separat.

---

## 2026-12-06 – Lantmäteriet STAC: coverage audit mergad, post-merge CI grön

- PR [#1029](https://github.com/dahlinrobert-lgtm/Skog/pull/1029) är mergad i `main` (merge commit `5a91f4f284fc300a8c5146b60888449b568eb6c9`).
- Fyra post-merge-körningar är verifierade som `success`: Snapshot storage tests #847 ([47673238231](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47673238231)), Lantmäteriet GeoPackage validation #95 ([47673238281](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47673238281)), Skogskoll customer UI tests #1046 ([47673238282](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47673238282)) och Regional forest-change monitoring #710 ([47673238229](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47673238229)).
- Den efterföljande manuella livekörningen [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47686869990) på `main` genomförde 29 item-sidor och rapporterade 290 förväntade, 290 observerade och 290 distinkta giltiga kommunkoder samt `COVERAGE_EXACT=true`. Dubblett-, ogiltig-, saknad- och okändlistorna var tomma.
- Körningen rapporterade 290 data-assets, 0 saknade storlekar, exakt en data-asset per item och `KNOWN_ASSET_SIZE_BYTES=4077655370`. Slutstatus var `complete_read_only_item_inventory`; `ASSET_DOWNLOADS=0` och `AZURE_WRITES=0`. Detta är verifierad metadata-/katalogtäckning, inte nedladdad eller innehållsvaliderad data.

## 2026-12-06 – komplettering: officiell rolldefinition för Storage Blob Data Contributor

Microsoft Learn listar följande behörigheter för inbyggda rollen `Storage Blob Data Contributor` (RoleDefinitionId `ba92f5b4-2d11-453d-a403-e96b0029c9fe`):

**Actions**
- `Microsoft.Storage/storageAccounts/blobServices/containers/delete`
- `Microsoft.Storage/storageAccounts/blobServices/containers/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/write`
- `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey/action`

**DataActions**
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/delete`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/move/action`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action`

Rollen har enligt den publicerade definitionen inga `NotActions` eller `NotDataActions`. Det innebär att den omfattar mer än de operationer som de granskade Skog-workflows faktiskt använder: den tillåter även borttagning av containrar, borttagning/flytt av blobbar samt skrivning av container-egenskaper. På kontoscope blir behörighetsytan bred över kontots containrar.

Detta är den officiella publicerade rolldefinitionen, inte en separat live-export av tenantens roll-definition. Källan är [Microsoft Learn – Azure built-in roles for Storage](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/storage). Den faktiska rolltilldelningen och dess Storage Account-scope verifierades separat i Azure-exporten dokumenterad i PR #1010.

**Konsekvens:** använd inte Storage Blob Data Contributor som mall för Lantmäteriets container-scope-roll. Bygg en anpassad roll efter de operationer som den faktiska Lantmäteriet-pipelinen behöver. Det är särskilt viktigt att utesluta container-delete och blob-delete/move om historiska original ska bevaras. En roll utan delete behöver fortfarande kompletteras med create-only-uppladdning, unika namn och immutability där det krävs, eftersom write inte i sig är ett append-only-skydd.

---

## 2026-12-06 – workflow-inventering för delad Azure OIDC-identitet

Efter merge av PR #1010 har GitHub `main` granskats för Azure OIDC-användning. Kodgranskningen identifierar **11 workflows** som använder samma repository secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` och `AZURE_SUBSCRIPTION_ID` tillsammans med `azure/login@v2`:

1. `.github/workflows/test-azure-blob-oidc.yml`
2. `.github/workflows/sync-kungjort-azure.yml`
3. `.github/workflows/migrate-kungjort-archive-to-azure.yml`
4. `.github/workflows/police-events.yml`
5. `.github/workflows/police-events-azure-audit.yml`
6. `.github/workflows/police-events-azure-restore.yml`
7. `.github/workflows/police-events-azure-backfill.yml`
8. `.github/workflows/police-event-history-analysis.yml`
9. `.github/workflows/polisen-official-api-evaluation.yml`
10. `.github/workflows/viltdata-azure-archive.yml`
11. `.github/workflows/viltdata-azure-storage-smoke-test.yml`

### Verifierade operationer i kod

| Workflow/område | Container | Azure-operationer som framgår av workflow och granskad kod |
|---|---|---|
| OIDC-smoketest | `metadata` | Listar containrar; tar bort eventuell testblob före test; skriver testblob med overwrite; läser blobmetadata |
| Kungjort sync | `metadata`, `kungjort-raw`, `kungjort-changes` | Läser state/batcher/index; skriver nya batcher med overwrite avstängt; uppdaterar state och vissa index med overwrite påslaget; läser tillbaka kvalitetsrapport |
| Kungjort migration | `kungjort-raw`, `kungjort-changes` | Kontrollerar befintliga objekt och metadata; skapar saknade blobbar med overwrite avstängt; läser egenskaper för verifiering |
| Police ingest | `police-events` | Skapar nya run-segment och manifest med overwrite avstängt; läser tillbaka och verifierar innehåll |
| Police audit | `police-events` | Listar blobbar; läser manifest, metadata och blobegenskaper; deep audit laddar ned innehåll för hashkontroll |
| Police restore | `police-events` | Listar och laddar ned arkivobjekt; återställer lokalt, ingen Azure-uppladdning i restore-skriptet |
| Police backfill | `police-events` | Skapar containern om den saknas; skapar legacy-blob och manifest med overwrite avstängt; läser tillbaka och verifierar |
| Police history analysis | `police-events` | Läser/återställer arkivet lokalt för analys; rapporter publiceras som GitHub Actions-artifacts |
| Polisen official API | `police-events` | Skapar snapshot och manifest med overwrite avstängt; läser tillbaka och verifierar |
| Viltdata archive | `viltdata-kill-statistics` | Upload skapar endast nya objekt (overwrite avstängt); audit listar/läser och verifierar; restore laddar ned till ny lokal katalog |
| Viltdata smoke test | `viltdata-kill-statistics` | Skapar containern om den saknas; skriver syntetisk testblob/manifest med overwrite avstängt; läser tillbaka och verifierar |

### Viktig tolkning

- De elva workflows använder samma **namngivna GitHub repository secrets** i YAML. Själva secret-värdena är inte åtkomliga via kodgranskningen. Vi kan därför inte enbart från YAML bevisa att varje körning autentiserar som exakt den service principal som i Azure-exporten heter `skogskoll-github-actions`, även om detta är den avsedda gemensamma identiteten i tidigare projektunderlag.
- Azure RBAC-exporten verifierar att `skogskoll-github-actions` har `Storage Blob Data Contributor` på Storage Account-scope `stskogkolldata`. Den rolltilldelningen ska inte ändras innan alla beroenden har verifierats.
- Kodgranskningen visar minst en faktisk delete-operation i OIDC-smoketestet. Kungjort state och vissa index uppdateras med overwrite aktiverat. Övriga granskade arkivskrivningar använder huvudsakligen create-only/overwrite avstängt.
- Två workflows kan skapa container om den saknas: Police backfill och Viltdata smoke test. Det är en container-management-åtgärd utöver blob-dataoperationer.
- Inga granskade affärsflöden för Lantmäteriet finns i denna lista. Lantmäteriet ska använda den separata appregistreringen `skogskoll-lantmateriet` och dess federerade credential.
- National-harvest-workflows med dedikerade client IDs eller GitHub Environment variables är separata och ingår inte bland dessa elva. De ska inte räknas som beroenden av repository secrets ovan eller återanvändas för Lantmäteriet utan separat beslut.

### Konsekvens för least-privilege-design

Lantmäteriets container-scope-roll ska härledas från dess egna faktiska operationer, inte från den gemensamma identitetens Contributor-roll. För Lantmäteriet ska vi i första hand undvika container creation från workflow (containern finns redan), delete och overwrite av historiska original. Skapa unika blobnamn och manifest; skriv create-only där det är möjligt; läs tillbaka och verifiera SHA-256. Bedöm om separat writer och reader behövs.

**Återstår:** verifiera exakt Application (client) ID för repository secret `AZURE_CLIENT_ID` mot Entra service principal Object ID `3e2c096b-326c-432e-aa0c-e6a161efd74e`, samt granska fullständiga `Actions`/`DataActions` i roll-definitionen. GitHub secrets kan inte läsas ut med tillgänglig integration. Ingen Azure RBAC-, Entra-, OIDC-, workflow- eller blobkonfiguration har ändrats genom inventeringen. OAPIF hålls separat.

Evidensrapport: `docs/AZURE_SHARED_OIDC_WORKFLOW_PERMISSION_INVENTORY_2026-12-06.md`.

---

## 2026-12-06 – verifierad Azure RBAC-export för skogskoll-github-actions

Azure Portal-exporten `role-assignments-2026-12-06.csv` har lästs och kontrollerats. Exporten innehåller två rolltilldelningsrader för den aktuella IAM-vyn.

### Rolltilldelningen för skogskoll-github-actions

| Fält | Exporterat värde |
|---|---|
| DisplayName | `skogskoll-github-actions` |
| ObjectType | `ServicePrincipal` |
| ObjectId (principal/service principal) | `3e2c096b-326c-432e-aa0c-e6a161efd74e` |
| RoleDefinitionName | `Storage Blob Data-deltagare` |
| RoleDefinitionId | `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| RoleAssignmentId | `b6075bef-1c75-471c-ba24-1fb5173fa413` |
| Condition | Tom |
| ConditionVersion | Tom |
| SignInName | Tom (förväntat för tjänstens huvudnamn) |

**Exakt scope från CSV:**

```text
/subscriptions/e758647f-da18-4063-adfd-f1ce79d5d2af/resourcegroups/rg-skogskoll-data/providers/Microsoft.Storage/storageAccounts/stskogkolldata
```

Detta fastställer att rolltilldelningen är gjord på lagringskontot `stskogkolldata`, inte på en enskild container. Containrar under lagringskontot omfattas av tilldelningens scope, om inte andra kontrollmekanismer begränsar åtkomsten. På container-vyn visas tilldelningen därför som ärvd från överordnad resurs.

### Den andra raden i exporten

Exporten innehåller även en separat tilldelning:

- Roll: `Ägare`
- Principaltyp: `User`
- ObjectId: `4c272146-bd92-4524-846f-d1f8b097c009`
- RoleAssignmentId: `734b627b-8af0-4ae0-a56c-85be69f2ca91`
- Scope: prenumerationen `e758647f-da18-4063-adfd-f1ce79d5d2af`

Den raden är inte en del av `skogskoll-github-actions`-identitetens tilldelning.

### Avgränsningar

- CSV-exporten verifierar rolltilldelningens identitet, roll, ID, scope och att villkorsfälten är tomma.
- CSV-exporten innehåller inte rollens fullständiga `Actions`/`DataActions`-definition. Den måste granskas separat i rolldefinitionen.
- Exporten visar inte eventuella deny assignments, nätverksregler eller andra åtkomstlager.
- Exporten innehåller ingen rad för `skogskoll-lantmateriet`; detta ska inte tolkas som en global inventering av alla möjliga scopes utanför den exporterade vyn.
- SHA-256 för den lokalt mottagna exportfilen: `cc964d8a56f996665a2521914cb44d2faec7f2563c7c7400567edf844062a68a`.

### Säkerhetsbeslut och nästa steg

- Ändra eller ta inte bort den befintliga tilldelningen. Den används av den delade identiteten och dess beroenden måste inventeras först.
- Återanvänd inte denna identitet för Lantmäteriets pipeline.
- Fortsätt utforma separat container-scope-behörighet för `skogskoll-lantmateriet`, med minsta nödvändiga dataåtgärder och utan delete om pipelinen inte kräver det.
- Granska därefter de befintliga GitHub-workflows som använder den delade identiteten och verifiera rollens fullständiga dataåtgärder innan någon ny roll skapas.

Ingen Azure RBAC-tilldelning, Entra-identitet, GitHub OIDC-konfiguration eller workflow har ändrats genom denna inventering. Ingen blobdata har laddats upp. OAPIF hålls separat.

---

## 2026-12-06 – granskning av rolldefinitionen Storage Blob Data-deltagare

Användarens Azure Portal-bild visar rollens **definition** (inbyggd roll), inte den enskilda rolltilldelningens detaljvy.

### Vad bilden visar

- Roll: `Storage Blob Data-deltagare` (inbyggd roll).
- Beskrivning: tillåter läs-, skriv- och borttagningsåtkomst till alla Azure Storage Blob-containrar och data.
- Fliken/behörighetstypen **Åtgärder** är vald. Sex kontrollplansåtgärder visas:
  - `Generate a user delegation key`
  - `Patch blob container`
  - `Delete blob container`
  - `Get blob container`
  - `List of blob containers`
  - `Put blob container`
- Alternativet **DataActions** är inte valt i bilden. Därför dokumenterar denna skärmbild inte den fullständiga listan över blob-dataåtgärder.

### Vad bilden inte visar

Bilden fastställer inte den befintliga rolltilldelningens:
- exakta scope (prenumeration, resursgrupp, lagringskonto eller annan överordnad resurs),
- villkor/ABAC,
- tilldelningens principal-ID,
- eventuella andra tilldelningar.

Den tidigare container-IAM-bilden visar att `skogskoll-github-actions` har rollen ärvd från **Överordnad resurs**, men exakt scope är ännu inte verifierat.

### Säkerhetsbeslut

Ändra eller ta inte bort den befintliga rollen. Den tillhör en delad identitet som används av befintliga workflows. För Lantmäteriets separata identitet ska vi fortsätta med minsta privilegium och inte automatiskt återanvända Contributor.

### Nästa kontroll

Gå tillbaka till `lantmateriet-fastighetsdata` → IAM → Rolltilldelningar. Öppna den konkreta tilldelningen för principalen `skogskoll-github-actions` (klicka på principalnamnet eller tilldelningens meny/detaljvy, inte på rollnamnet som öppnar rolldefinitionen). Läs av exakt scope, villkor och principal-ID. Om rollens dataåtgärder behöver granskas separat, välj **DataActions** i rolldefinitionsvyn.

Ingen RBAC-tilldelning har ändrats. Ingen data har laddats upp. OAPIF hålls separat.

---

## 2026-12-06 – IAM-inventering på Lantmäteriets container

Azure Portal-bilden visar **stskogkolldata → Behållare → lantmateriet-fastighetsdata → Åtkomstkontroll (IAM) → Rolltilldelningar** med filtret Alla.

### Observerat i container-scope

Två rolltilldelningar visas i vyn:

1. **Ägare (1):** användaren Robert Dahlin, rollen Ägare, scope Prenumeration (Ärvd).
2. **Storage Blob Data-deltagare (1):** tjänstens huvudnamn `skogskoll-github-actions`, rollen Storage Blob Data-deltagare, scope Överordnad resurs (Ärvd).

Den nya identiteten `skogskoll-lantmateriet` / Service Principal Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba` visas inte bland dessa två tilldelningar. Ingen container-scope-roll har ännu tilldelats den nya identiteten.

### Säkerhetsbedömning

- Den befintliga `skogskoll-github-actions`-identiteten har en ärvd Storage Blob Data Contributor-tilldelning från en överordnad resurs. Den är inte begränsad till Lantmäteriets container i den visade effektiva behörighetsvyn; den kan omfatta fler lagringsresurser inom rolltilldelningens faktiska scope.
- Detta är en befintlig identitet som används av andra workflows. Ändra eller ta inte bort dess roll innan beroenden, faktisk scope och påverkan har inventerats.
- Den nya `skogskoll-lantmateriet`-identiteten har ännu ingen synlig rolltilldelning på denna container. Detta är önskat nuläge före en avsiktlig least-privilege-tilldelning.
- Bilden visar container-vyns effektiva tilldelningar, men inte tillräckligt för att fastställa hela prenumerationens rollmodell eller eventuella deny assignments/ABAC-villkor. Granska den överordnade rolltilldelningens detaljvy för exakt scope och villkor innan slutsats om full räckvidd.
- Ingen roll har lagts till, ändrats eller tagits bort.

### Nästa steg

1. Öppna den ärvda `Storage Blob Data-deltagare`-tilldelningen för `skogskoll-github-actions` och dokumentera exakt scope, villkor och tilldelningens principal-ID.
2. Inventera om denna breda befintliga tilldelning används av andra Skog-workflows; planera eventuell framtida nedgradering/flytt separat och endast efter tester.
3. Bestäm vilka operationer Lantmäteriets import faktiskt behöver. Om original/releaser aldrig ska raderas bör vi inte ge generell Contributor med delete-rättighet. Utred inbyggd roll som täcker write utan delete eller en anpassad data-plane-roll.
4. Tilldela den nya Service Principal endast på container-scope `lantmateriet-fastighetsdata` när rollens behörigheter är fastställda.
5. Testa positiv åtkomst till denna container och nekad åtkomst till andra containrar.

Ingen RBAC-ändring, workflowändring eller datauppladdning har gjorts. OAPIF hålls separat.

---

## 2026-12-06 – Service Principal verifierad för Lantmäteriet

Azure Portal-bilderna **Företagsprogram → Alla program** och **skogskoll-lantmateriet → Egenskaper** visar att företagsprogrammet/service principal finns och är aktiverat.

### Verifierade identifierare

| Fält | Värde |
|---|---|
| Namn | `skogskoll-lantmateriet` |
| Program-ID / Application (client) ID | `785588a0-e338-4040-a18f-3631fd2be2ba` |
| Service Principal Object ID (företagsprogrammets Objekt-ID) | `ef30cf06-9d72-49f9-b3f1-256882a442ba` |
| Tenant ID | `1aca8cf3-88c0-4883-8e34-7ef391fec619` |
| Aktiveringsstatus | Aktiverat |
| Användarinloggning | Ja |
| Krävs tilldelning | Nej |
| Synlig för användare | Nej |

**Viktig skillnad mellan Object ID:** Appregistreringens Object ID är `2ab7c171-e2b6-4f63-8cd8-c176c8c2f72b`. Företagsprogrammets/service principal Object ID är `ef30cf06-9d72-49f9-b3f1-256882a442ba`. Det senare är principal-ID:t som ska användas som mottagare vid Azure RBAC-tilldelning.

### Nästa steg – inventera container-RBAC före tilldelning

Öppna Storage Account `stskogkolldata` → Behållare → `lantmateriet-fastighetsdata` → **Åtkomstkontroll (IAM)** → **Rolltilldelningar**. Kontrollera befintliga tilldelningar och scope innan någon ny roll läggs till.

Målet är en data-plane-roll med minsta nödvändiga rättigheter på enbart container-scope. Välj inte automatiskt `Storage Blob Data Contributor`: den rollen omfattar bland annat läsning, skrivning och borttagning. Utred om pipelinen behöver radera blobs; om inte, bedöm en anpassad roll utan delete-behörighet eller separata reader/writer-principals. Azure RBAC tillåter inte en explicit deny via en smalare roll, så bredare behörigheter som ärvs från konto-/prenumerationsscope måste också inventeras.

Ingen RBAC-roll har tilldelats och inga befintliga tilldelningar har ändrats. OIDC-credentialen är skapad men tokenutväxling/workflow är ännu inte testad. Ingen blobdata har laddats upp. Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.

---

## 2026-12-06 – federerad GitHub OIDC-autentiseringsuppgift skapad

Användaren har lagt till och sparat en federerad autentiseringsuppgift i appregistreringen `skogskoll-lantmateriet`. Azure Portal-bilderna visar både formuläret före sparande och listan efter sparande med en credential.

### Verifierade värden i Azure Portal

| Fält | Värde |
|---|---|
| Namn | `lantmateriet-main` |
| Scenario | GitHub Actions distribuerar Azure-resurser |
| Issuer | `https://token.actions.githubusercontent.com` |
| Organisation | `dahlinrobert-lgtm` |
| Organization ID | `334291082` |
| Repository | `Skog` |
| Repository ID | `1431628710` |
| Entitetstyp | Gren |
| Branch | `main` |
| Subject | `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main` |
| Audience | `api://AzureADTokenExchange` |

Efter sparande visar portalen **Federerade autentiseringsuppgifter (1)** och raden `lantmateriet-main` med ovanstående subject. Detta verifierar att credential-posten finns i den nya appregistreringen.

### Säkerhetsmässig innebörd och avgränsning

- Trust-regeln är begränsad till Skog-repot och `main`-branchen enligt subject-värdet.
- Denna credential är skapad i den separata appregistreringen `skogskoll-lantmateriet`; den delade `skogskoll-github-actions`-appen har inte ändrats.
- Credential-skapandet ger inte i sig Azure Storage-behörighet. Ingen RBAC-roll har ännu tilldelats.
- Ingen workflow har ännu verifierats med denna nya Client ID och federerade credential. Faktisk tokenutväxling och dataåtkomst återstår att testa.
- Inga klienthemligheter eller certifikat har skapats.

### Nästa steg

1. Service principal är nu portalverifierad. Dess Object ID är `ef30cf06-9d72-49f9-b3f1-256882a442ba` (skilj från appregistreringens Object ID `2ab7c171-e2b6-4f63-8cd8-c176c8c2f72b`).
2. Inventera befintliga RBAC-tilldelningar på `stskogkolldata` och den nya containern.
3. Tilldela minsta nödvändiga Blob-dataroll på endast container-scope `lantmateriet-fastighetsdata`, efter att nödvändiga pipeline-operationer har fastställts.
4. Skapa/uppdatera ett separat GitHub Actions-workflow med OIDC och den nya appens Client ID/tenant ID. Förvara icke-hemliga identifierare som vars eller secrets enligt projektets befintliga secret-hantering; skapa ingen client secret.
5. Kör positivt test mot avsedd container och negativa tester mot andra containrar.

Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning. Ingen blobdata har laddats upp och ingen RBAC-tilldelning eller workflow har ändrats genom detta steg.

---

## 2026-12-06 – separat Entra-appregistrering skapad

Användaren har skapat appregistreringen `skogskoll-lantmateriet` i Microsoft Entra ID. Azure Portal-bilden **Appregistreringar → skogskoll-lantmateriet → Översikt** visar:

- Visningsnamn: `skogskoll-lantmateriet`
- Program-ID / Application (client) ID: `785588a0-e338-4040-a18f-3631fd2be2ba`
- Objekt-ID för appregistreringen: `2ab7c171-e2b6-4f63-8cd8-c176c8c2f72b`
- Katalog-ID / Directory (tenant) ID: `1aca8cf3-88c0-4883-8e34-7ef391fec619`
- Kontotyper som stöds: Endast min organisation.
- Status: Aktiverad.

Appregistreringen har därmed skapats. Microsoft Entra skapar även motsvarande företagsprogram/service principal i katalogen, men separat kontroll av dess Object ID och eventuella rolltilldelningar återstår.

### Ännu inte konfigurerat/verifierat

- Federerad GitHub OIDC-autentiseringsuppgift för Skog-repot: **skapad och portalverifierad** 2026-12-06 (se avsnittet ”federerad GitHub OIDC-autentiseringsuppgift skapad”).
- GitHub Actions workflow och separat GitHub Environment/secret/variable för denna client ID.
- Azure RBAC för service principal på enbart containern `lantmateriet-fastighetsdata`.
- Positiva och negativa åtkomsttester mot den nya containern och andra containrar.

**Nästa steg:** kontrollera service principal Object ID och befintliga RBAC-tilldelningar. Tilldela därefter minsta nödvändiga Blob-dataroll på endast container-scope `lantmateriet-fastighetsdata`. Skapa ett separat OIDC-workflow och verifiera tokenutväxling samt positiva/negativa dataåtkomsttester. Ändra inte den befintliga delade appregistreringen `skogskoll-github-actions`.

Ingen RBAC-tilldelning, blobdata eller workflowkonfiguration har ändrats. Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.

---

## 2026-12-06 – Azure-behållare skapad och portalverifierad

Användaren har skapat containern `lantmateriet-fastighetsdata` i Storage Account `stskogkolldata`.

### Verifierat i Azure Portal-bilder 2026-12-06

- Containern visas öppnad under `stskogkolldata`.
- Behållarlistan visar totalt 10 objekt och den nya containern `lantmateriet-fastighetsdata`.
- Kolumnen **Anonym åtkomstnivå** visar `Privat` för den nya containern.
- Senast ändrad/skapat enligt behållarlistan: `2026-12-06 11:13:56` (portalens visning).
- Den öppnade behållaren visar `Visar alla 0 objekt` och `Inga objekt hittades`; ingen blobdata har laddats upp.
- Inga övriga behållare eller kontoinställningar har ändrats enligt användarens redovisning.

### Avgränsning av vad bilden bevisar

Behållarens anonymåtkomstnivå är Privat. Raden `Autentiseringsmetod: Åtkomstnyckel (Växla till Microsoft Entra-användarkonto)` i den öppnade behållarvyn beskriver portalens aktuella autentiseringsmetod för dataåtkomst, inte behållarens anonyma åtkomstnivå. Den ska inte tolkas som att containern är publik eller som verifiering av den kommande appidentitetens behörigheter.

### Status och nästa steg

- **Genomfört:** separat privat container skapad.
- **Verifierat:** rätt container i rätt Storage Account, anonym åtkomst Privat, tom container.
- **Inte genomfört:** separat Entra-appregistrering/service principal, federerad GitHub OIDC-credential, container-scope RBAC och positiva/negativa åtkomsttester.
- Nästa steg är att skapa separat Entra-appregistrering för Lantmäteriet och därefter konfigurera OIDC och container-scope RBAC. Skapa inga credentials eller rolltilldelningar på den befintliga delade `skogskoll-github-actions`-identiteten.
- Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.

Ingen blobdata har laddats upp och inga befintliga identiteter, credentials, RBAC-tilldelningar eller andra containrar har ändrats i detta steg.

---

## 2026-12-06 – containerdesign för Lantmäteriets fastighetsdata

- Separat privat Blob-container `lantmateriet-fastighetsdata` är skapad och portalverifierad i `stskogkolldata` (2026-12-06). Se avsnittet ”Azure-behållare skapad och portalverifierad” nedan.
- Dokumenterad prefixmodell: `source/` för byte-identiska original, `staging/` för körningar, `manifests/` för leverans-/releaseinventering och SHA-256, `releases/national/` för kompletta validerade releaser och `validation/` för QA-resultat. Prefix är logiska blobnamn, inte fysiska mappar.
- Original och godkända releaser får unika namn/ID:n och skrivs inte över. Ofullständiga körningar får inte ersätta publicerade releaser. Manifest ska bära proveniens, paketlista, storlek, SHA-256, CRS, produktversion och QA-status.
- Portalbild 2026-12-05 visade blobversionering aktiverad samt blob-/container-soft-delete 14 dagar på kontonivå. Kontrollera vid skapande att inställningarna kvarstår. Ingen WORM-policy eller retention aktiveras i detta steg.
- Målbild åtkomst: separat Entra-app/service principal och GitHub OIDC trust endast för Skog-repot; container-scope data-plane RBAC med minsta nödvändiga roll. Befintliga kontoscope-roller, nätverksåtkomst och Shared Key ändras inte innan beroenden testats.
- Dokument: `docs/LANTMATERIET_AZURE_CONTAINER_DESIGN_2026-12-06.md` och tillägg i `docs/azure-storage-operations.md`.
- **Nästa konkreta steg efter dokumentations-PR:** när designen är granskad skapar användaren containern i Azure Portal med Private access. Därefter verifierar vi den och fortsätter med separat Entra-identitet/RBAC. Ingen Azure-resurs eller data har ändrats. OAPIF hålls separat.

---

## 2026-12-06 – verifierade GitHub OIDC-claims för befintlig Entra-app

- Detaljvyn för federerad credential `Main` visar issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`, organization `dahlinrobert-lgtm` (ID `334291082`), repository `Skog` (ID `1431628710`), entity type Gren, branch `main` och subject `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main`.
- Credential `alg-grasmyr-main` visar samma issuer/audience och organization, repository `alg-grasmyr` (ID `1423468723`), Gren/main och subject `repo:dahlinrobert-lgtm@334291082/alg-grasmyr@1423468723:ref:refs/heads/main`.
- Båda subjects använder immutable Organization ID och Repository ID. De är begränsade till respektive main-branch. Skog och alg-grasmyr har separata subject-villkor men delar appregistrering.
- Lantmäteriet ska få en separat appregistrering/service principal och en egen federerad credential med enbart avsedd Skog-repo-trust, följt av minsta nödvändiga RBAC på endast `lantmateriet-fastighetsdata`. Befintlig app och credentials lämnas oförändrade.
- Evidensrapport: `docs/LANTMATERIET_AZURE_OIDC_CLAIMS_VERIFICATION_2026-12-06.md`.
- **Nästa konkreta steg:** dokumentera denna verifiering, därefter granska appregistreringens tenant och skapa den separata Lantmäteriet-identiteten först när behållar- och RBAC-upplägget är fastställt. Inga Azure-resurser eller behörigheter har ändrats. OAPIF hålls separat.

---

## 2026-12-06 – federerade credentials för skogskoll-github-actions

- Azure Portal visar två federerade autentiseringsuppgifter i appregistreringen `skogskoll-github-actions`: `Main` med subject `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main`, samt `alg-grasmyr-main` med subject `repo:dahlinrobert-lgtm@334291082/alg-grasmyr@1423468723:ref:refs/heads/main`.
- Den befintliga Entra-appregistreringen är därmed federerat betrodd av två GitHub-repositories (respektive main-branch), inte enbart Skog. Ändra inte befintlig app eller credentials.
- Listbilden visar inte issuer/audience i detalj; öppna respektive credential för full verifiering. GitHub-workflows på Skog main använder OIDC, men YAML visar inte repository secret-värdena, så varje workflows faktiska client-ID kan inte bekräftas enbart från kod.
- Rekommendation: separat Lantmäteriet-appregistrering/service principal, med enbart avsedd Skog-repo-trust och container-scope-minsta privilegium på `lantmateriet-fastighetsdata`. Behåll befintlig delad identitet oförändrad.
- Rapport: `docs/LANTMATERIET_AZURE_FEDERATED_CREDENTIALS_REVIEW_2026-12-06.md`.
- **Nästa konkreta steg:** öppna credential `Main` och läs issuer, subject och audience; därefter credential `alg-grasmyr-main`. Inga Azure- eller GitHub-inställningar har ändrats. OAPIF hålls separat.

---

## 2026-12-06 – verifierade Entra-ID:n för skogskoll-github-actions

Azure Portal-bilden **Företagsprogram → skogskoll-github-actions → Egenskaper** visar:

- Program-ID / Application (client) ID: `3a9a0242-7e24-4c8d-be1d-1f0eef56610c`
- Objekt-ID / Object ID för företagsprogrammet (service principal): `3e2c096b-326c-432e-aa0c-e6a161efd74e`
- Aktiveringsstatus: Aktiverat.
- Aktiverad för användare att logga in: Ja.
- Krävs tilldelning: Nej.
- Synlig för användare: Nej.

**Viktig distinktion:** Program-ID:t identifierar appregistreringen (client ID); Object ID:t i denna vy identifierar företagsprogrammets service principal i aktuell tenant. Dessa två ID:n är inte utbytbara. Bilden visar inte appregistreringens separata Object ID.

Nästa kontroll är att öppna **Appregistreringar → Alla program** och söka på Application (client) ID ovan. I appregistreringen granskas sedan **Certifikat och hemligheter → Federerade autentiseringsuppgifter**. Kontrollera issuer, subject och audience mot GitHub Actions-konfigurationen. Detta ska vara en read-only-kontroll; skapa eller ändra inga credentials.

Ingen Azure-konfiguration, rolltilldelning, identitet eller GitHub-secret har ändrats.

---

## 2026-12-06 – Entra katalogroller och GitHub OIDC-workflows

- Azure Portal-bilden för företagsprogrammet `skogskoll-github-actions` → Roller och administratörer visar 0 tilldelningar för de två synliga inbyggda katalogrollerna: Administratör av molnprogram och Rapportläsare. Detta är Entra-katalogroller, inte Azure RBAC. Tidigare Storage Account IAM-bild visar fortsatt Storage Blob Data Contributor på kontonivå.
- GitHub main-granskning identifierar OIDC-workflows som använder repository secrets AZURE_CLIENT_ID/TENANT_ID/SUBSCRIPTION_ID: test-azure-blob-oidc, sync-kungjort-azure, migrate-kungjort-archive-to-azure, police-events och viltdata-azure-archive.
- National harvest använder separata OIDC-konfigurationer: writer-workflow med client ID `67c08a68-0d58-4968-bb70-e3ed81b2c036` och reader-workflow via GitHub Environment variable AZURE_CLIENT_ID, båda i environment `national-harvest-archive`. Dessa är avsedda för national-harvest-arkivet och ska inte återanvändas för Lantmäteriet.
- Slutsats: Lantmäteriet bör få en egen Entra-app/service principal och federerad credential, med minsta nödvändiga container-scope-behörighet. Befintliga identiteter och rolltilldelningar lämnas orörda.
- Application ID/Object ID för `skogskoll-github-actions`, federated credentials och faktisk principal-/scope-mappning är ännu inte verifierade i Entra. Evidensrapport: `docs/LANTMATERIET_ENTRA_IDENTITY_REVIEW_2026-12-06.md`.
- **Nästa konkreta steg:** öppna företagsprogrammets Egenskaper och visa Application ID samt Object ID. Därefter verifiera motsvarande app registration → Federated credentials. Ingen Azure- eller GitHub-konfiguration har ändrats. OAPIF hålls separat.

---

## 2026-12-06 – Azure IAM: GitHub Actions-roll på Storage Account-scope

- Azure Portal-bild av `stskogkolldata` → IAM → Rolltilldelningar visar `skogskoll-github-actions` som tjänstens huvudnamn med rollen Storage Blob Data Contributor på omfånget `Den här resursen` (Storage Account-scope). Bilden visar även användarens Owner-roll ärvd från prenumerationen.
- GitHub Actions-identitetens data-plane-roll gäller därmed på kontonivå, inte bara en särskild fastighetsbehållare. Bilden bekräftar inte OIDC federation, federated credential, fullständigt principal-ID eller vilka workflows som använder identiteten.
- Ändra inte eller ta bort befintlig roll ännu eftersom flera Skog-workflows kan vara beroende av den. Målbild för Lantmäteriets behållare: separat identitet eller separat container-scope-behörighet med minsta privilegium, efter beroendeinventering och test.
- Evidensrapport: `docs/LANTMATERIET_AZURE_IAM_REVIEW_2026-12-06.md`; Azure-driftregistret uppdateras i branch `docs/lantmateriet-iam-review`.
- **Nästa konkreta steg:** öppna detaljpanelen för rolltilldelningen `skogskoll-github-actions` och kontrollera principal/roll/scope/villkor; därefter kartlägg GitHub workflow-referenser och OIDC federated credentials. Inga ändringar i Azure ännu. OAPIF förblir separat.

---

## 2026-12-06 – Azure-behållarinventering för Lantmäteriets fastighetsdata

- Azure Portal-bild för `stskogkolldata` visar nio befintliga behållare: logs, kungjort-changes, kungjort-raw, metadata, national-algdata, police-events, project-manager, skogsstyrelsen-national-harvest och viltdata-kill-statistics. Samtliga visas som privata och tillgängliga.
- Ingen behållare är tydligt avsedd för Lantmäteriets Fastighetsindelning Nedladdning, vektor (LM2026/171968). Den generiska `metadata`-behållaren ska inte återanvändas för GeoPackage-original eller nationella releaser.
- Föreslaget separat behållarnamn: `lantmateriet-fastighetsdata`. Detta är endast ett förslag; ingen behållare har skapats och ingen data/behörighet har ändrats.
- Före skapande: fastställ prefix-/staging-/releaseupplägg, granska RBAC/ACL, verifiera OIDC-identitet och beroenden, samt besluta retention/immutability inom bifallets ändamål och GDPR-minimering.
- Evidensrapport: `docs/LANTMATERIET_AZURE_CONTAINER_INVENTORY_2026-12-06.md`. Ändringen görs i separat branch `docs/lantmateriet-container-inventory`.
- **Nästa konkreta steg:** granska åtkomstkontroll (IAM) och identifiera den faktiska OIDC-rolltilldelningen innan behållaren skapas. OAPIF förblir separat.

---

## 2026-12-06 – Azure-verifiering för Lantmäteriets fastighetsdata

- Användarens Azure Portal-bild av Storage Account `stskogkolldata` (filnamnstämpel 2026-12-05 23:19) bekräftar StorageV2, `swedencentral` (Sweden Central) och LRS. Anonym blobåtkomst är inaktiverad, blobversionering aktiverad, blob-/container-soft-delete 14 dagar, TLS 1.2 och säker överföring aktiverad.
- Samma bild visar offentlig nätverksåtkomst från alla nätverk, åtkomst med lagringskontonyckel aktiverad, noll privata slutpunktsanslutningar och infrastrukturkryptering inaktiverad. Detta bevisar inte anonym läsning; det visar däremot att separat behållaråtkomst och nätverksisolering ännu måste granskas.
- Behållarspecifika RBAC/ACL, GitHub OIDC-principal/roll/scope, nätverksberoenden, Shared Key-beroenden och befintliga behållare är inte verifierade av bilden.
- Dokumentation uppdateras i PR-branch `docs/azure-cadastral-storage-verification`: `docs/azure-storage-operations.md` samt ny evidensrapport `docs/LANTMATERIET_AZURE_STORAGE_VERIFICATION_2026-12-05.md`.
- Ingen Azure-inställning, behörighet, nätverksregel, behållare eller payload har ändrats. Ingen fastighetsdata har laddats upp genom detta steg.
- Rättighetsgräns: detta gäller endast Fastighetsindelning Nedladdning, vektor, LM2026/171968. OAPIF är fortsatt separat.
- **Nästa konkreta steg:** read-only-inventera befintliga behållare och deras data-plane RBAC/ACL; verifiera därefter GitHub Actions OIDC-rollens principal och scope. Gör inga säkerhetsändringar innan beroendekartläggningen är klar.

---

## 2026-12-06 – Korrigering: bifall för Fastighetsindelning Nedladdning, vektor (LM2026/171968)

**Detta avsnitt ersätter den tidigare felaktiga formuleringen i samma dags OAPIF-granskning om att molnlagring och kommersiell användning ännu inte skulle vara prövade för den beviljade nedladdningsprodukten.**

- Användarens Lantmäteriet-order visar produkt **Fastighetsindelning Nedladdning, vektor**, ärende **LM2026/171968**, ordertyp Behörighet, orderstatus AVSLUTAD, leveransstatus Lyckad (uppdaterad 2026-12-04 09:55), licensavgift 0 kr och beslut **Bifall** daterat 2026-12-04 enligt FRL 2 § 4 p.
- Den godkända ansökan anger kommersiell digital kart- och analystjänst för skogs- och markägare, fastighetsgeometrier för identifiering/bevakning, geografiska analyser och kombination med bland annat planerade/genomförda avverkningar och miljöinformation. Den anger att rådata inte ska erbjudas som fristående nedladdningsprodukt eller vidareförsäljas.
- Ansökan anger lagring hos **Microsoft Azure, Azure Blob Storage (StorageV2), Sweden Central, Sverige, LRS**, inom EU/EES, i separat åtkomstkontrollerad lagringsmiljö. Denna beskrivna behandling omfattas av bifallet; ändra inte leverantör, region, redundans, ändamål eller spridningsmodell utan ny rättighetsbedömning och vid behov nytt beslut.
- Villkorsbilagan är Lantmäteriets *Användningsvillkor för värdefulla datamängder som innehåller personuppgifter*, DNR LM2025/009269, version 1.1, daterad 2025-03-04. Den anger CC BY 4.0 och kräver vid publicering/spridning produktnamn som datakälla, ©Lantmäteriet, uppgift om bearbetning samt CC BY 4.0 (punkterna 3.1). Personuppgifter får endast behandlas för det ändamål som angetts i ansökan och godkänts i beslutet (3.3), och endast i den omfattning som är nödvändig (3.4).
- Villkoren kräver behandling och lagring inom EU/EES om inte beslutet säger annat (3.5). För amerikanskt ägda molntjänster krävs dessutom att EU-kommissionens adekvansbeslut gäller och att leverantören omfattas av EU-U.S. Data Privacy Framework. **Kontrollerat 2026-12-06:** den officiella DPF-listan anger Microsoft Corporation som `Active` för EU-U.S. DPF och omfattar HR- och icke-HR-data; Microsofts egen lista, senast uppdaterad september 2026, anger att Microsofts amerikanska dotterbolag med Microsoft-varumärket omfattas. Detta talar för att DPF-villkoret är uppfyllt på Microsoft Corporation-nivå, men den faktiska Azure-avtalsparten, relevanta underbiträden och tjänstens behandling ska fortfarande matchas mot avtalet och Microsofts aktuella dokumentation. Status ska följas upp eftersom certifiering och adekvansbeslut kan ändras.
- Lantmäteriet förbehåller sig rätt till stickprovskontroll och att ändra/återkalla beslut eller stänga åtkomst vid avvikelse (4.1–4.2). Åtkomst kan även stängas av av informationssäkerhets- eller säkerhetsskäl (4.4).
- **Rättighetsstatus:** villkorat bifall för den exakt beskrivna användningen av **Nedladdning, vektor**. Det är inte ett generellt tillstånd för andra produkter, ändamål, molnregioner, datadelning, fristående rådataexport eller obegränsad historik. Ansökan anger inte uttryckligen alla tekniska retention-/versionsdetaljer; dessa ska hållas inom godkänt ändamål och GDPR-minimering och utredas vid behov.
- **Produktgräns:** beslutet gäller inte automatiskt **Fastighetsindelning Direkt (OGC API-Features/OAPIF)**. OAPIF:s separata rättighets- och produktbehörighet förblir gul/ej verifierad. OAPIF-dokumentet ska därför inte beskriva LM2026/171968 som ett OAPIF-beslut.
- Underlag: beslut/orderuppgifter och ansökningsmotivering återgivna från användarens projektchatt 2026-12-06; [villkors-PDF](https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/anvandningsvillkor_for_vardefulla_datamangder_pu.pdf).

**Nästa konkreta steg:** dokumentera och kontrollera den faktiska Azure-konfigurationen mot ansökan (StorageV2, Sweden Central, LRS, åtkomstkontroller), kontrollera Microsofts aktuella DPF-täckning samt skapa en databehandlings-/attributionschecklista. Fortsätt hålla OAPIF separat tills ett uttryckligt beslut och systemkonto/produktbehörighet finns.

---

## 2026-12-06 – Lantmäteriet: rättighetsstatus Fastighetsindelning Direkt (OAPIF)

- PR #994 är mergad i main, merge commit `ec726081e0e21e8795d3d8536c74ad35ef2b45cd`. De fyra kontrollerna på PR #993:s merge-commit `9910ba71011f2e4b300c7f59b68f1abe0f6bc1f5` är nu samtliga `success`: build, två testjobb och customer-ui-tests.
- Ny evidensgranskning av Fastighetsindelning Direkt/OAPIF finns i `docs/LANTMATERIET_FASTIGHETSINDELNING_DIREKT_RIGHTS_REVIEW_2026-12-06.md`.
- Geodatasupportens mejlsvar 2026-10-30 på frågan om Fastighetsindelning Direkt: kommersiell tjänst är inte utesluten, men slutligt besked kräver formell ändamålsprövning. Frågor om lagring av geometri, bearbetning och kundvillkor skulle prövas efter ansökan. Extern molnlagring/-behandling kräver särskilt beslut. Supporten uppgav att själva Fastighetsindelning Direkt är avgiftsfri och att inga andra avgifter tillkommer för produkten.
- Lantmäteriets avgiftsdokument 2026, version 2.32 (2026-10-20), s. 24 bekräftar att Fastighetsindelning Direkt är OGC API-Features, EPSG:3006, licensavgift 0 kr, men omfattas av FRL/GDPR-prövning och särskilda användningsvillkor som måste godkännas.
- Skilj denna OGC API-Features-produkt från Fastighet och samfällighet Direkt inom Fastighetsinformation Direkt (REST), som har transaktionsavgifter. De är inte utbytbara produkt-/rättighetsgrunder.
- Beslut LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor och får inte användas som godkännande för OAPIF. Ingen separat formell OAPIF-prövning eller slutligt OAPIF-beslut har hittats i tillgängliga underlag.
- Teknisk åtkomst är inte verifierad: inget OAPIF-systemkonto/produktbehörighet eller autentiserat anrop har testats. Den dokumenterade API-basen ska verifieras mot aktuell produktdokumentation efter att rätt behörighet och särskilda villkor erhållits.
- **Nästa konkreta steg:** komplettera/skicka en formell ansökan för exakt OAPIF-användning: kommersiell abonnemangstjänst för skogsägare, fastighetssökning/geometrier, lagring som bevakningsområde, WGS84/GeoJSON-bearbetning, analyskombination, molnleverantör och region, retention/historik, kundvisning/export och attribution. Begär uttryckligt besked om vart och ett av dessa moment samt särskilt beslut för extern molnlagring. Ingen OAPIF-integration eller kundvisning aktiveras före besked.
- Ingen implementation, import, Azure-write, Supabase-write eller kundpublicering har skett i detta steg.

---

## 2026-12-05 – Lantmäteriet: typad felklassificering i multi-property-resolver

- Batchadapterns felklassificering har granskats och ändrats på branch `fix/lantmateriet-resolver-typed-status-errors`.
- Resolvern använder nu separata undantag för gemensamma manifest-/scopefel, otillgängliga paket, integritetsfel och ogiltigt explicit referensval. Batchadaptern klassificerar efter undantagstyp, inte genom att söka efter textfragment i felmeddelanden.
- Saknat manifestpaket, status som inte är `downloaded`, saknat/oläsbart arkiv ger `package_unavailable`. Storleks-/SHA-256-/ZIP CRC-/GeoPackage-schemafel ger `package_invalid`. Ett `selected_reference` som inte finns bland kandidaterna ger `invalid_input`. Fel i gemensamt manifest/scope och okända fel ger `failed`; generiska `ValueError` får inte längre automatiskt bli paketkorruption.
- Nya syntetiska tester täcker ogiltigt referensval, okänt resolverfel, ogiltig manifestkonfiguration och typade paketfel. Samtliga tre PR-kontroller på head-commit `cbfee2b4daf52fcb9b723c633319a5dc0269a4b8` passerade. Efter merge passerade även samtliga fyra kontroller på merge-commit `9910ba71011f2e4b300c7f59b68f1abe0f6bc1f5`: build, två testjobb och `customer-ui-tests`.
- Arkitekturkontroll: ingen befintlig Lantmäteriet-fastighetsbackend hittades. Supabase Edge Function för Ortnamn är en annan funktion och kan inte återanvändas som fastighetsresolver. `skogskoll/docs/PROPERTY_SEARCH_INTEGRATION.md` anger fortsatt Fastighetsindelning Direkt/OAPIF som avsedd produktionsväg; aktuell fastighetssökning är inte serverintegrerad.
- Ingen HTTP-server, kund-API, import, Azure-write, geometrioperation, grannrelationsberäkning eller kundpublicering har lagts till. Rättighets-/kundvisningsgrinden enligt LM2026/171968 kvarstår.
- **Nästa konkreta steg:** utred och ansök formellt om separat OAPIF-behörighet/ändamålsprövning och särskilt beslut för extern molnlagring enligt dokumentet `LANTMATERIET_FASTIGHETSINDELNING_DIREKT_RIGHTS_REVIEW_2026-12-06.md`. Den nedladdade GeoPackage-resolvern förblir read-only prototyp.

---

## 2026-12-05 – Lantmäteriet: read-only multi-property resolveradapter

- Nytt JSON-/CLI-gränssnitt finns i `scripts/resolve_lantmateriet_properties.py`. Det tar en explicit unik lista kommunpaket och flera separata frågor med strukturerade `kommunkod/trakt/block/enhet`-fält. Det är avsiktligt inte en fri-textparser eller HTTP-server.
- Varje fastighetsfråga behandlas oberoende via den befintliga manifestverifierade resolvern. Radstatus skiljer `invalid_input`, `package_unavailable`, `package_invalid` och oväntade fel från faktiska `not_found`/övriga resolverstatusar. Batchen blir `complete`, `partial` eller `failed`; fel döljs inte som tomma träffar.
- Kandidater och alla separata yta-/punkt-/linjerepresentationer behålls med källattribut och paket-/arkivhash-/lager-/FID-proveniens. Ingen geometri läses, ingen källa ändras, ingen deduplicering eller sammanslagning sker.
- Syntetiska tester och CI-workflow har utökats. PR-CI ska verifieras innan funktionen betraktas som testad. Ingen körning mot verkliga kommunpaket har gjorts i denna prototypändring.
- API-kontrakt och körinstruktion finns i [LANTMATERIET_MULTI_PROPERTY_RESOLVER_2026-12-05.md](LANTMATERIET_MULTI_PROPERTY_RESOLVER_2026-12-05.md).
- Detta är en teknisk CLI-/modulprototyp, inte kund-API eller produktionsaktivering. Kommersiell rättighets-/kundvisningsgrind enligt LM2026/171968 kvarstår separat.
- **Nästa steg:** verifiera syntetiska CI-tester och granska statusklassificeringen. Därefter kan en separat adapter mot ett befintligt backend övervägas; ingen HTTP-server, import, Azure-write, gallring, grannrelation eller kundpublicering ingår.

---

## 2026-12-05 – Lantmäteriet: diagnostisk HTML-karta

- En fristående read-only HTML-karta visar samtliga 13 kontaktpunkter från Shapely 2.2.0-rapporten: [öppna kontaktpunktskartan](../lantmateriet-contact-points-map.html).
- Filter: kommun och fritext på FID/objekttyp/lager. Klick på punkt visar kommun, FID, objekttyp, lager och EPSG:3006-koordinat. Koordinater kan kopieras och Min karta öppnas separat.
- Kartan visar enbart kontaktpunkter, inte originalgeometrier eller fastighetsgränser. Den är inte bevis för fel eller juridiskt gränsläge. Visuell jämförelse med originalfeature återstår.
- Nästa steg: använd kartan för orientering och gå sedan vidare till verifiering av 2026.12-attributsemantik. Grannrelationsberäkning ska fortsatt inte använda dessa icke-enkla linjer.

---

## 2026-12-05 – Lantmäteriet: 12 linjers kontaktpunkter reproducerade i Shapely 2.2.0

- OneDrive-rapporten `non_simple_line_contacts.json` visar `status=complete`, read-only, 11/11 paket, 12/12 features och inga fel.
- Runtime: Python 3.12.10, NumPy 2.3.5, Shapely 2.2.0.
- Samtliga 12 FID återkommer med `is_valid=true` och `is_simple=false`. 13 unika kontaktpunkter: två i KN0480/FID 36000182 och en i var och en av de övriga elva. Segmentparsantalet summerar till 32.
- Den äldre feature-rapporten innehåller inte kontaktkoordinater. Endast antal och fördelning kan jämföras direkt; koordinatmässig jämförelse mot Shapely 2.1.2 är inte verifierad. Koordinaterna från 2.2.0 finns i [auditrapporten](LANTMATERIET_12_LINE_CONTACT_AUDIT_SHAPELY_2_2_0_2026-12-05.md).
- Ingen källa eller geometri ändrades; ingen reparation eller import/publicering.
- Nästa steg: GIS-visuell kontroll av de 12 linjerna, därefter 2026.12-attributsemantik.

---

## 2026-12-05 – Lantmäteriet: efterkontroll av 12 feature-FID

- 11/11 berörda original-ZIP matchade manifestets förväntade storlek och SHA-256.
- De 11 JSON-rapporterna från den dokumenterade Python 3.12 / NumPy 2.3.5 / Shapely 2.2.0-batchen är kompletta. Samtliga 12 feature-FID finns kvar som icke-enkla linjer; de berörda paketen rapporterar 0 ogiltiga geometrier.
- Denna efterkontroll bekräftar FID-listan och validitetsutfallet i 2.2.0-batchen, men inte de 13 unika kontaktpunkterna: huvudmodulen räknar inte kontaktpunkter. Dessa räknades tidigare med Shapely 2.1.2 och behöver reproduceras i pin 2.2.0.
- Den här exekveringsmiljön kunde inte installera Shapely 2.2.0 på grund av saknad DNS-/paketindexåtkomst. Ingen ny 2.2.0-körning på originaldata har därför genomförts här.
- Original-ZIP och GeoPackage är oförändrade. Ingen geometriåtgärd eller import/publicering har utförts.

---
## 2026-12-05 – Lantmäteriet: featuregranskning och kundfrågemodell

- 12 icke-enkla linjer i 11 paket granskades mot original-GeoPackage. Alla var giltiga men icke-enkla i kompletterande inspektion; 13 unika självkontakt-/skärningspunkter identifierades.
- Inspektionen använde Shapely 2.1.2 och är inte slutlig reproduktion av projektets Shapely 2.2.0-pin. Se [feature-rapporten](LANTMATERIET_50_PACKAGE_FEATURE_REVIEW_2026-12-05.md).
- Representativa överlapp visar 3D-involverade par samt fastighetsområde/fiskesamfällighet-par. Samma `registerenhetsreferens` kan förekomma för flera objekttyper; använd den inte ensam för att deduplicera källfeatures eller härleda grannar.
- Kundmålet: uppslag av en eller flera fastigheter, data för vald fastighet och separat grannfastighetsvy. Grannrelation ska vara härledd, versionsbunden och begränsad till semantiskt godkända fastighetsarealer; fiskerätt, 3D, outrett och andra objekttyper ska särskiljas.
- Kundfråge- och API-design finns i [LANTMATERIET_CUSTOMER_PROPERTY_QUERY_MODEL.md](LANTMATERIET_CUSTOMER_PROPERTY_QUERY_MODEL.md).
- Rättighets-/kundvisningsgrinden är fortsatt olöst. Ingen import eller publicering.

---

## 2026-12-05 – Lantmäteriet: komplett pin:ad geometrisk QA för 50 paket

- Den kompletta batchen kördes mot exakt 50 förväntade kommunpaket med Python 3.12, NumPy 2.3.5 och Shapely 2.2.0. QA-modulen från `main` hade blob SHA `30bebf37165ebe734118141cb1796cd4ff57dff8`; pin:ade direktberoenden finns i `requirements-lantmateriet-qa.txt`.
- 50/50 paket fick exit code 0 och både strukturell och geometrisk status `complete`. 0 ogiltiga geometrier och 0 typavvikelser.
- 12 icke-enkla linjer i 11 paket: 0480, 0680, 0840, 1280, 1480 (2), 1780, 2080, 2082, 2309, 2580 och 2582. Dessa ska undersökas, inte repareras automatiskt.
- Summa paketvisa positiva arealöverlapp över 0,01 m²: 15 271 par i `registerenhetsomradesyta` och 40 par i `traktyta`. 0,01 m² är en analysparameter, inte officiell tolerans. Överlapp är diagnostik, inte automatiskt fel; summan är inte en nationell overlay.
- De fyra paket som saknade överlappskontroll i den preliminära körningen är nu kompletta: 0980, 1480, 2182 och 2514.
- Full paketvis tabell, tider, körmiljö och avgränsningar finns i [50-paketsrapporten](LANTMATERIET_50_PACKAGE_GEOMETRY_QA_2026-12-05.md). Resultatsammanställningen och 100 paketfiler (50 JSON + 50 loggar) finns i OneDrive-resultatmappen.
- Körningen är lokal data-QA, inte CI för de 50 datafilerna. Ingen källdata eller geometri har ändrats. Ingen import, Azure-write, gallring eller kundpublicering. Kommersiella rättigheter och kundvisning är fortsatt en separat olöst grind.

---

## 2026-12-05 – Lantmäteriet: preliminär geometrisk QA för 50 paket

- Den faktiska strukturvalidatorn från main kördes mot 50 ZIP-paket: 50/50 `complete`, storlek/SHA-256 mot manifest 50/50, totalt 5 930 912 lagerrader.
- Geometri-modul, strukturvalidator och schema v1 återställdes från GitHub main och verifierades med Git blob-SHA: `30bebf37165ebe734118141cb1796cd4ff57dff8`, `5548400e365241a0d5dcd9303c436c44520418c0`, `84493dd2fa2054d99127de858975b0c6719b4aea`.
- Preliminär geometrisk kontroll för alla 50: 0 ogiltiga geometrier, 0 typavvikelser och 12 icke-enkla linjer. Full överlappskontroll slutfördes för 46/50; 0980, 1480, 2182 och 2514 saknar överlappskörning.
- Överlapp för 46 paket över analysgränsen 0,01 m²: `registerenhetsomradesyta` 13 283 par (7 384 fiskerättsinvolverade, 1 397 outrett-involverade, 4 419 3D-involverade, 83 konventionella 2D-par); `traktyta` 18 par. 0,01 m² är en analysparameter, inte officiell tolerans. Överlapp är diagnostik, inte automatiskt fel.
- Körmiljö: Python 3.13.5, NumPy 2.3.5, Shapely 2.1.2. Projektets pin är Shapely 2.2.0. Resultatet är därför **preliminärt**, trots byte-identiska källfiler; full pin:ad körning återstår. Överlappstotalerna får inte beskrivas som 50-pakets-totaler.
- Fyra paket saknar överlappskontroll på grund av exekveringsbegränsning. Inga geometrier reparerades eller ändrades. Ingen deduplicering, import, Azure-write, gallring eller kundpublicering.
- Rapport: [LANTMATERIET_50_PACKAGE_GEOMETRY_QA_PRELIMINARY_2026-12-05.md](LANTMATERIET_50_PACKAGE_GEOMETRY_QA_PRELIMINARY_2026-12-05.md).

**Nästa steg:** kör om alla 50 med Shapely 2.2.0 och undersök prestandan i överlappsdelen för de fyra ofullständiga paketen innan urvalet utökas.

---

## 2026-12-05 – Lantmäteriet: 50-pakets strukturell QA efter PR #979

- PR [#979](https://github.com/dahlinrobert-lgtm/Skog/pull/979) är mergad i `main` (merge commit `9d194c75b00e3efe890b8e5df96176fc5e68dd46`). CI för PR:ens head-commit passerade.
- De 50 ZIP-filerna i OneDrive `Skogskoll/lantmateriet/validation-sample` hämtades read-only via exakta Microsoft Graph drive-item-adresser. Originalfilerna i OneDrive ändrades inte.
- Filintegritet mot `download_manifest.csv`: 50/50 storlek och SHA-256 matchade. ZIP CRC: 50/50 OK. Varje arkiv innehöll exakt ett GeoPackage i arkivroten.
- Strukturell QA mot schema v1: 50/50 `complete`; SQLite integrity_check `ok` för samtliga; sju förväntade lager per paket; totalt 5 930 912 lagerrader.
- Outrett-kontroller: 0 orphan-rader, 0 outrett-polygoner utan relation och 0 avvikelser i en-till-en-räkningen. KN0684 passerade efter att relationstvånget begränsats till `outrett fastighetsområde` och `outrett samfällighetsområde`.
- **Reproducerbarhetsbegränsning:** ZIP-/SHA-/CRC-kontrollerna och strukturella regler kördes i en isolerad lokal runner. Runnern reproducerade kontrollogiken från den hämtade `main`-versionen av `scripts/validate_lantmateriet_fastighetsindelning_gpkg.py` och schema v1, men det var inte en byte-identisk Git-checkout eller direkt import av modulfilen. Rapporten anger därför uttryckligen denna begränsning; resultatet är inte en CI-körning av de 50 dataleveranserna.
- Python-runnern hade NumPy 2.3.5 och Shapely 2.1.2. Geometrisk QA har **inte** körts; projektets QA-krav pin:ar Shapely 2.2.0. Den ska köras först i korrekt pin:ad miljö.
- Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering har utförts. Källdata och geometrier är oförändrade.
- Rapport: [LANTMATERIET_50_PACKAGE_STRUCTURAL_QA_2026-12-05.md](LANTMATERIET_50_PACKAGE_STRUCTURAL_QA_2026-12-05.md).

**Nästa steg:** kör den faktiska main-modulen och därefter geometrisk QA mot samma 50 paket i reproducerbar checkout med NumPy 2.3.5 och Shapely 2.2.0. Behåll 50-paketens original och proveniens; ingen import eller publicering ingår.

---

## 2026-12-05 – Lantmäteriet: KN0684 outrett-relation

- 50-paketsfilintegritet verifierad 50/50; strukturell QA 49/50 före validatorjustering. KN0684:s enda avvikelse var en `fiskesamfällighet` med null `registerenhetsreferens` utan outrett-relation.
- Samtliga 50 paket kontrollerades read-only på objekttypnivå: alla `outrett fastighetsområde` och `outrett samfällighetsområde` är länkade. Validatorn ändras därför till att kräva relation för dessa explicita objekttyper, inte för alla null-referenspolygoner.
- Ändringen ligger i PR-branch `fix/lantmateriet-outrett-relation-object-types`; CI och omkörning av 50 paket återstår. Ingen källdata eller publiceringsyta har ändrats.

---

## 2026-12-05 – Lantmäteriet: cross-package-identitetskontroll

- Ny read-only modul för identitets- och geometrijämförelse mellan kommunpaket har lagts till: `scripts/audit_lantmateriet_cross_package.py`.
- 21-paketsundersökningen fann 512 delade identiteter/514 jämförelser i `granspunkt`, samtliga med exakt lika geometri. En identitet förekommer i tre paket.
- `registerenhetsomradesgrans`: 2 419 delade identiteter med lika geometri. `traktyta`: 30 delade identiteter med olika, icke-skärande geometrier. Inga delade identiteter i `registerenhetsomradeslinje`, `registerenhetsomradespunkt` eller `registerenhetsomradesyta`.
- Detta skiljer `granspunkt` från `registerenhetsomradespunkt`; tidigare nollresultat för det senare lagret ändras inte.
- QA-beroenden pin:ade i `requirements-lantmateriet-qa.txt`; syntetiska tester i GitHub Actions. Lokala 21-paketsresultat har källkodsmiljöbegränsning och är inte byte-identisk main-verifiering. Se [rapporten](LANTMATERIET_21_PACKAGE_CROSS_PACKAGE_IDENTITY_AUDIT_2026-12-05.md).

---

## 2026-12-05 – Lantmäteriet: utökat urval till 21 paket

- De nio grannpaketen har nu lagts i samma OneDrive-mapp som de tidigare tolv. Samtliga 21 ZIP-filer verifierades mot manifestet: storlek/SHA-256 21/21, ZIP CRC 21/21, ett GeoPackage per arkiv.
- Lokal strukturell/geometrisk QA: 21/21 `complete`; 2 754 014 rader; 2 745 750 spatiala objekt; 0 ogiltiga geometrier; 0 typavvikelser; 7 icke-enkla linjer; 8 264 outrett-rader.
- Paketvis överlapp över 0,01 m²: 7 800 polygonpar och 5 traktytappar. Överlappssiffrorna är per-paketdiagnostik, inte en global nationell overlay.
- Mellan paket: 2 419 identiska gränsfeatures i `registerenhetsomradesgrans`, över 11 paketpar, med exakt lika geometri. `traktyta` har 30 delade identiteter över 8 paketpar, men samtliga geometrier är olika och icke-skärande.
- Nya icke-enkla linjen i paket 2082: FID 232000381. Samtliga sju linjer ska rapporteras, inte repareras automatiskt.
- Bevara gränsfeatureproveniens per paket; behandla inte identitetsdelning i `traktyta` som dedupliceringsgrund. Se [21-paketsrapporten](LANTMATERIET_21_PACKAGE_NEIGHBOR_AUDIT_2026-12-05.md).
- Källkodsmiljöbegränsning: lokal QA utfördes i tidigare isolerad arbetskatalog, inte byte-identisk checkout av senaste main; schemafilen matchar main. Ingen CI-körning av dessa data.
- Ingen import, geometriändring, Azure-write eller kundpublicering. Nästa steg är byte-identisk verifiering med låsta beroenden innan uppskalning.

---

## 2026-12-05 – Lantmäteriet: grannkommunkoder i 12 paket

- Read-only kontroll av fem lager med kommunkod i de tolv verifierade paketen hittade 25 främmande kommunkodsrader i sju paket; tio främmande koder totalt. Per paket/lager och FID finns i [auditrapporten](LANTMATERIET_CROSS_MUNICIPALITY_PACKAGE_AUDIT_2026-12-05.md).
- Fem främmande polygoner matchar en `traktyta` i samma paket med exakt lika geometri.
- Två `traktyta`-objekt i 2582 delar `objektidentitet` med objekt i 2580 men har olika, icke-skärande geometrier. Fyra punktobjekt i 2582 med kod 2580 saknar identitetsmatch i 2580. `registerenhetsreferens` ensam är inte en säker dedupliceringsnyckel.
- Fem främmande outrett-rader har intakt lokal polygonrelation; detta är inte ett orphan-fel.
- Produktdokumentationens regel om kommunenklaver är känd, men den exakta leveranssemantiken för dessa rader är inte fastställd utan auktoritativ kommungränsgeometri och Lantmäteriets förtydligande.
- Ingen strikt kommunkodskontroll, deduplicering, geometriändring eller produktionsåtgärd införs. Nästa steg är att jämföra de nio saknade grannpaketen och därefter begära semantiskt besked.

---

## 2026-12-05 – Lantmäteriet: full 12-pakets auditflöde genomfört

- PR #971 är mergad: [merge commit 482893cd8f77f58f386cf44df9c50d7a2e763d57](https://github.com/dahlinrobert-lgtm/Skog/commit/482893cd8f77f58f386cf44df9c50d7a2e763d57).
- Fullständigt `audit_archive()`-flöde kördes lokalt i en isolerad arbetskatalog baserad på GitHub-main-källfilerna: strukturvalidator, schema v1, SQLite integrity_check och geometri-QA. Alla 12 paket: `complete`, SQLite `ok`, sju förväntade lager.
- Reproducerbarhetsbegränsning: ingen git-klon kunde göras från containern. Källmodulerna återställdes från GitHub-innehållet, inte en byte-identisk checkout. Shapely 2.1.2, NumPy 2.3.5. Exakt checkout med låsta beroenden återstår.
- Manifest SHA-256 och filstorlek: 12/12 match. ZIP CRC: 12/12 OK.
- 1 912 278 spatiala objekt; 0 ogiltiga geometrier; 0 typavvikelser; 6 icke-enkla linjer. 4 451 polygonöverlapp över 0,01 m² (1 680 3D, 2 234 fiskerätt, 504 outrett, 33 konventionella 2D); 4 traktytaöverlapp; 28 lika-geometri-par.
- Outrett-relationen: 4 632 rader; 0 null-, dubblett- eller orphan-referenser. Strukturvalidatorn rapporterade 0 orphan och 0 oparade nullreferenspolygoner.
- Resultaten matchar tidigare pilot. Se [fullständig rapport](LANTMATERIET_2026_12_FULL_AUDIT_12_PACKAGES_2026-12-05.md).
- Nästa steg: verifiera byte-identiskt i en vanlig checkout med låsta beroenden innan uppskalning.


---

## 2026-12-05 – Lantmäteriet: Graph-/content-hämtning och 12-pakets geometri-QA

- Den vanliga OneDrive-hämtningen av ZIP-filer returnerade 403 `Database Is Read Only`, men direkt hämtning via Microsoft Graphs `/drives/{drive}/items/{item}/content` fungerade för samtliga 12 arkiv i `Skogskoll/lantmateriet/validation-sample`.
- SHA-256 mot `download_manifest.csv`: 12/12 match. ZIP CRC: 12/12 OK. Ett GeoPackage i arkivroten per paket.
- Lokal geometri-QA med samma logik som den mergade modulen omfattade 1 912 278 objekt: 0 ogiltiga geometrier, 0 geometritypsavvikelser, 6 icke-enkla linjer. Resultat och överlappsfördelning matchar den tidigare 12-pakets-piloten.
- 4 451 polygonöverlapp över 0,01 m²: 1 680 3D-involverade, 2 234 fiskerättsinvolverade, 504 outrett-involverade och 33 konventionella 2D-par. `traktyta`: 4 överlapp; lika geometri i ytskiktet: 28 par.
- Outrett-relationen: 4 632 rader, 0 nullreferenser, 0 dubblerade referenser, 0 orphan-referenser och 0 dubblerade ytskiktsidentiteter.
- Fullständiga `audit_archive()`-CLI:n är ännu inte körd; lokal geometri-QA kördes med Shapely 2.1.2. Se [detaljrapporten](LANTMATERIET_2026_12_GEOMETRY_QA_12_PACKAGES_2026-12-05.md).
- Ingen källdata eller originalfil ändrades. Ingen reparation, import, Azure-write eller kundpublicering.
- Nästa steg: kör fullständig CLI mot samtliga 12 lokala arkiv och verifiera mot denna reproducerade geometri-QA innan skalning till 290 paket.

---

## 2026-12-05 – Lantmäteriet: read-only geometri-QA och 12-pakets pilot

- PR [#969](https://github.com/dahlinrobert-lgtm/Skog/pull/969) är mergad till `main` i merge commit `c2fc58a0dedec545fadd4120e5acf19dfaeb4f43`. Den separata modulen `scripts/audit_lantmateriet_fastighetsindelning_geometry.py` finns nu i main. Den befintliga stdlib-baserade strukturvalidatorn är oförändrad. PR #969:s CI körde 29 syntetiska tester med Shapely 2.2.0.
- En uppföljande syntetisk integrationstest läggs till för att anropa hela `audit_geopackage()`-funktionen med ett komplett syntetiskt GeoPackage. Den ska verifiera read-only-status, semantisk gruppning, outrett-relation, icke-enkel linje och vektoriserade överlappsräkningar. Modulen använder Shapely 2:s vektoriserade STRtree-fråga för att hålla överlappssökningen effektiv när urvalet växer. Testet är ännu inte CI-verifierat.
- Tolv paket har lästs från OneDrive `Skogskoll/lantmateriet/validation-sample`: `0114, 0187, 0480, 0584, 1284, 1421, 1473, 1480, 2080, 2380, 2580, 2582`. Paketstorlek och SHA-256 matchade `download_manifest.csv` för samtliga 12/12.
- Read-only strukturell kontroll mot schema v1 passerade för alla 12: ZIP CRC, SQLite `PRAGMA integrity_check`, förväntade lager/kolumner/ordning/typer, geometri-/SRS-metadata och relationen `outrettomradesinformation.registerenhetsomradesytaid` till `registerenhetsomradesyta.fid`.
- En lokal pilotkörning av samma GeoPackage-header/WKB-avkodning, Shapely-geometrikontroller, vektoriserad Shapely 2 STRtree-överlapp och semantiska klassificering som modulen använder omfattade 1 912 278 spatiala objekt. Resultat: 0 ogiltiga geometrier, 0 geometritypsavvikelser och 6 icke-enkla linjegeometrier.
- Icke-enkla linjer: `0480/registerenhetsomradeslinje/fid=36000182`; `1480/registerenhetsomradesgrans/fid=164183504,164186294`; `2080/registerenhetsomradeslinje/fid=230000240`; `2580/registerenhetsomradeslinje/fid=285000148`; `2582/registerenhetsomradeslinje/fid=287000104`. De ska rapporteras, inte automatiskt repareras.
- Ytskiktet `registerenhetsomradesyta`: 4 451 par med skärningsarea över 0,01 m²: 1 680 3D-involverade, 2 234 fiskerättsinvolverade, 504 outrett-involverade och 33 konventionella 2D-par. `traktyta`: 4 par över samma analysgräns. Lika-geometri-par i ytskiktet: 28. Gränsen 0,01 m² är en analysparameter, inte en officiell tolerans.
- Semantisk relation `outrettomradesinformation.omradesreferens` till `registerenhetsomradesyta.objektidentitet`: 4 632 rader, 0 nullreferenser, 0 dubblerade referenser, 0 orphan-referenser och 0 dubblerade ytskiktsidentiteter.
- Viktig avgränsning: tolvpaketsurvalet är inte samma urval som den tidigare 17-paketsrapporten. Resultaten ovan kommer från en lokal pilotkörning av samma geometriska logik; den nya modulens fullständiga `audit_archive()`-CLI har ännu inte körts direkt mot dessa 12 ZIP-arkiv. Ingen källa, OneDrive-originalfil, geometri eller publiceringsyta har ändrats.
- Nästa steg: kör den mergade modulens faktiska CLI `audit_archive()` mot vart och ett av de 12 verifierade ZIP-arkiven och jämför resultaten med pilotkörningen. Utred eventuella skillnader och prestanda innan samma körning skalas upp till samtliga 290 paket. Behåll 17-paketsresultaten som en separat historisk jämförelse, inte som facit för det nya urvalet.

---

## 2026-12-05 – Lantmäteriet 2026.12: semantisk QA efter fullständig produktdokumentation

- Den uppladdade 2026.12-dokumentationen har nu granskats. `registerenhetsomradesyta` är ett blandat ytskikt med vanliga fastighets-/samfällighetsytor, outredda områden, fiskerättsobjekt och 3D-objekt. En generell regel att alla polygoner i lagret måste vara disjunkta är därför inte korrekt.
- Produktdokumentationen anger att `fiskelott` avser fiske där äganderätten till fisket är skild från äganderätten till vattnet och att `fiskesamfällighet` avser samfällt fiske. I 17-paketurvalet involverar 5 817 av 7 501 polygonöverlapp minst en av dessa fiskerättstyper. Dessa överlapp ska separeras från vanlig parcel-topologi, inte automatiskt klassas som fel eller dubbletter.
- 1 665 överlapp involverar minst en 3D-objekttyp (`fastighetsutrymme`, `samfällighetsutrymme`, `ägarlägenhet`). Polygonlagret ger planimetrisk geometri; den uppladdade dokumentationen räcker inte för att avgöra höjdrelationer. Ingen 3D-konflikt eller acceptans kan därför fastställas från 2D-skärningen.
- 19 överlapp återstår mellan konventionella 2D-arealtyper utan fiskerätts- eller 3D-objekt: 11 fastighetsområde–fastighetsområde och 8 fastighetsområde–samfällighetsområde. Dessa prioriteras för manuell källgranskning.
- Förtydligad lika-geometri-analys: 24 par lika geometri inom samma objekttyp (23 ägarlägenhet, 1 fastighetsutrymme) samt 13 ytterligare lika-geometri-par mellan fiskesamfällighet och outrett fastighetsområde/samfällighetsområde. Totalt 37 lika-geometri-par. Den äldre rapportens 24 avsåg samma objekttyp.
- Relationstest av `outrettomradesinformation.omradesreferens` mot `registerenhetsomradesyta.objektidentitet` i samtliga 17 paket: 5 266 rader, 0 nullreferenser, 0 dubblerade referenser, 0 orphan-referenser och 0 dubblerade ytskiktsidentiteter. Inga `ospecificerat område` förekom i urvalet.
- Dokumentationen anger att `registerenhetsomradeslinje` är schablonmässigt mittlinjeredovisad och att samfälligheternas fullständiga gränser saknas. Lagret får inte polygoniseras till fullständiga områden. Leverans per kommun exkluderar områden som ligger i annan kommun (kommunenklaver), vilket måste beaktas i nationell mosaik.
- Rapport: [LANTMATERIET_2026_12_SEMANTIC_QA_17_PACKAGES_2026-12-05.md](LANTMATERIET_2026_12_SEMANTIC_QA_17_PACKAGES_2026-12-05.md).
- Ingen källdata eller geometri har ändrats. Ingen reparation, union, deduplicering, import, Azure-write eller kundpublicering har genomförts.
- Nästa steg: utveckla reproducerbar read-only QA för alla 290 paket med separata regler för 2D-arealtyper, fiskerättsobjekt, 3D-objekt, outredda områden och gräns-/punktlager.

---

## 2026-12-05 – Lantmäteriets publika STAC-rot och förklaring till tom exempelfil

- Den publika STAC-roten `https://api.lantmateriet.se/stac-vektor/v1` svarar med en STAC Catalog för Lantmäteriets vektordata. Katalogbeskrivningen anger CC BY 4.0 för avgiftsfria vektordata och förklarar samtidigt att vissa informationsmängder kräver juridisk prövning enligt fastighetsregisterlagen och/eller GDPR samt godkännande av särskilda användningsvillkor.
- STAC-roten länkar till `/collections`, `/search`, `/queryables` och OpenAPI-beskrivningen. I denna kontroll gick det att läsa katalogroten men inte att läsa collections-/OpenAPI-innehållet via webbläsarverktyget. Det är därför inte verifierat vilka schema-/objekttypsdetaljer som exponeras där.
- Lantmäteriets officiella PDF i exempelfilens katalog säger uttryckligen att produktdokumentationen för Fastighetsindelning Nedladdning, vektor 2026.12 har flyttats till Geotorget och att exempelfilen är tom eftersom produkten kräver ändamålsprövning för åtkomst. Detta förklarar varför den publika exempelfilen inte kan användas för att inspektera verkliga features.
- Lantmäteriets produktnyhet anger hård övergång: 2021.10 och 2025.02 avvecklades 30 november 2026 och 2026.12 blev tillgänglig i produktion 1 december 2026 via STAC.
- Rättighetsreferensen LM2026/171968 är redan dokumenterad i repot som bifallen för den specifika ansökan och det beskrivna ändamålet. Den ska inte blandas ihop med den publika katalogens generella beskrivning eller användas som stöd för Fastighetsindelning Direkt/OAPIF, obegränsad rådatahistorik eller framtida bolagsövertagande.
- Källor: [STAC-katalogrot](https://api.lantmateriet.se/stac-vektor/v1), [Lantmäteriets exempelfilskatalog och PDF](https://www.lantmateriet.se/geodata_data/demodata_testdata/Testdata/Fastighetsindelning/Dokumentationen%20har%20flyttats%20till%20Geotorget/Dokumentationen%20har%20flyttats%20till%20Geotorget%20Fastighetsindelning.pdf), [produktnyhet om övergången](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/paminnelse-om-hard-overgang-mellan-versioner-av-fastighetsindelning-nedladdning-vektor/).

---

## 2026-12-05 – Lantmäteriet 2026.12: produktvillkor och dokumentationsåtkomst

- Officiell produktinformation anger att Fastighetsindelning Nedladdning, vektor 2026.12 blev tillgänglig från 1 december 2026 via STAC. Geotorgets produktvy anger GeoPackage, STAC-åtkomstpunkt, licensavgift 0 kr, juridisk prövning och hänvisning till användningsvillkor för värdefulla datamängder som innehåller personuppgifter. Lantmäteriet anger uttryckligen att produktens gränser inte är juridiskt gällande.
- Lantmäteriets demodatasida anger att 2026.12-exempelfilen är en tom GeoPackage som visar filstrukturen. Den kommersiella avtalsnotisen på samma sida avser demodata och ska inte ensam tolkas som fullständiga villkor för beställd 2026.12-produkt.
- Den detaljerade 2026.12-dokumentationsvyn i Geotorget kunde inte läsas i denna kontroll eftersom den returnerade krav på JavaScript. Objektdefinitioner, attributtabeller och förändrings-/översättningstabell är därför ännu inte verifierade. Äldre 2025.02/2021.10-dokumentation används inte som normerande semantik för 2026.12.
- Det indexerade produktutdraget etiketterar 2026.12 som ”Kommande”, medan Lantmäteriets daterade lanseringsnyhet säger tillgänglig från 1 december 2026. Avvikelsen noteras; lanseringsdatumet stöds av den daterade produktnyheten.
- Viktigt för Skog: 0 kr i licensavgift innebär inte automatiskt obegränsad kommersiell rätt eller kundvisning. Juridisk prövning och villkor måste bedömas separat från teknisk API-åtkomst. Produkten får inte behandlas som juridiskt bindande gränsunderlag.
- Rapport: [LANTMATERIET_2026_12_PRODUCT_DOCUMENTATION_ACCESS_2026-12-05.md](LANTMATERIET_2026_12_PRODUCT_DOCUMENTATION_ACCESS_2026-12-05.md).
- Nästa steg: inhämta de fullständiga avsnitten Fastighetsindelning och Förändringsförteckning från Geotorget via behörig webbläsarsession; mappa därefter objekttyperna som förekommer i överlappen. Ingen geometrisk reparation, union, deduplicering eller produktionsändring görs innan detta.
- Källor: [lanseringsbesked 22 oktober 2026](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/paminnelse-om-hard-overgang-mellan-versioner-av-fastighetsindelning-nedladdning-vektor/), [Geotorget produktvy 2026.12](https://geotorget.lantmateriet.se/geodataprodukter/fastighetsindelning-nedladdning-vektor-api?page=F%C3%B6r%C3%A4ndringsf%C3%B6rteckning.html&version=2026.12&view=dokumentation), [demodata och exempelfil](https://www2.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/demodata/).

---

## 2026-12-05 – Lantmäteriet: produktversion 2026.12 och identitetssemantik

- Officiell produktnyhet verifierad: version 2026.12 gick i produktion 1 december 2026, är kommunindelad, använder SWEREF 99 TM, uppdateras dagligen och tillför 3D-objekttyperna ägarlägenhet, fastighetsutrymme, samfällighetsutrymme och gräns för utrymme.
- Lantmäteriets ändringsinformation för 2025.02 anger att `objektidentitet` är intern och kan bytas vid databasomladdning, medan `registerenhetsreferens` är UUID för registerenheten och består vid den beskrivna migreringen. Detta stöder att bevara båda och inte använda objektidentitet ensam som långsiktig registerenhetsnyckel.
- Detaljerad 2026.12-dokumentation i Geotorget kunde inte läsas i denna kontroll (JavaScript-/inloggningsvy). Äldre produktversioners dokumentation används därför inte som normerande semantik för 2026.12.
- Källor: [produktnyhet 28 september 2026](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/ny-version-av-fastighetsindelning-nedladdning-vektor-finns-nu-tillganglig/), [identitetsförändring 4 september 2026](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/mindre-forandringar-i-produkten-fastighetsindelning-nedladdning-vektor/).
- Nästa steg: få tillgång till fullständig produktdokumentation/förändringsförteckning för 2026.12 och mappa de aktuella objekttyperna innan överlapp klassas som fel eller tillåtna representationer.

---

## 2026-12-05 – Lantmäteriet: geometrisk kvalitetsanalys av 17 kommunpaket

- Read-only geometriavkodning och giltighetskontroll av samtliga sex spatiala lager i 17 kommunpaket: 2 151 634 objekt, noll null-/tomma geometrier, noll WKB-fel, noll geometritypavvikelser och noll ogiltiga geometrier. Shapely 2.1.2; EPSG:3006 enligt källschemat.
- Fem linjegeometrier är `is_simple=false` men fortfarande `is_valid=true`: 0480 FID 36000182, 1480 FID 164183504 och 164186294, 2080 FID 230000240, 2082 FID 232000381. De ska granskas med källkontext, inte repareras automatiskt.
- Inom `registerenhetsomradesyta` hittades 7 501 polygonpar med skärningsarea >0,01 m². 381 par har samma objekttyp; 24 par har topologiskt lika geometri (12 i 1284, 10 i 1480, 2 i 0480). Exempel visar skilda ägarlägenhets-/utrymmesreferenser eller enhetsnummer; dessa är inte säkra dubbletter.
- Inom `traktyta` hittades tre par med skärningsarea >0,01 m²: 0480 cirka 0,015 m², 0488 cirka 20,489 m² och 2380 cirka 1 984,467 m². Det sista är granskningsfall, inte fastställt fel.
- Åtta utvalda paketpar jämfördes. I `registerenhetsomradesyta` hittades sju små positiva skärningar totalt (summa parvisa skärningsareor cirka 0,251 m²; största cirka 0,092 m²). I `traktyta` hittades en skärning cirka 0,020 m². Detta är inte en fullständig jämförelse av alla 136 paketpar.
- Ingen glappanalys mot auktoritativ täckningsgeometri, fullständig kantmatchning, juridisk gränskontroll eller semantisk bedömning enligt Lantmäteriets objekttypsregler har gjorts. Överlapp är inte automatiskt fel.
- Ingen geometri har reparerats, unionerats eller deduplicerats. Ingen produktionskod, import, Azure-write eller kundpublicering har ändrats.
- Rapport: [LANTMATERIET_17_PACKAGE_GEOMETRY_QA_2026-12-05.md](LANTMATERIET_17_PACKAGE_GEOMETRY_QA_2026-12-05.md).
- Nästa steg: verifiera Lantmäteriets semantik för överlappande objekttyper och granska de fem icke-enkla linjerna samt de tre interna traktyteöverlappen. Därefter utforma en dokumenterad kantmatchnings-/glappkontroll med auktoritativ täckningsgeometri och tolerans; utöka sedan read-only kontrollen till samtliga 290 paket.

---

## 2026-12-05 – Lantmäteriet: identitetsanalys av 17 kommunpaket

- Sju tillkommande kommunpaket (0461, 0488, 0586, 1472, 2029, 2082, 2326) har kontrollerats mot OneDrive `download_manifest.csv`: storlek och SHA-256 matchar samtliga manifestrader.
- Tillsammans med de tio tidigare urvalspaketen omfattar analysen 17 kommunpaket, 2 156 900 lagerposter och 5 266 kompletta outrett-relationer.
- Read-only verifiering mot main-schemats kontrakt: 17/17 ZIP CRC utan fel, ett GPKG per ZIP, SQLite integrity `ok`, exakt sju lager med förväntade kolumnordningar/-typer, spatiala lager EPSG:3006 och inga orphan/olänkade nullreferenspolygoner. Verifieringen använde separat lokal kontroll; repository-validatorns CLI kördes inte i denna session.
- Delade `objektidentitet` hittades i gränspunkter (442 parvisa ID-förekomster) och registerenhetsområdesgränser (1 456); samtliga dessa geometrier och `senastandrad` var identiska mellan respektive paketpar. I `traktyta` hittades 26 parvisa ID-förekomster, men ingen geometri var lika och 25/26 hade olika `senastandrad`.
- Gemensamma `registerenhetsreferens` förekommer mellan paket även när objektidentiteten skiljer sig. Referensen är därför en relationsnyckel, inte ensam grund för geometri-deduplicering.
- Flera paket innehåller rader med kommunkoder utanför paketets egen kommun. Analysen fastställer inte den exakta Lantmäteriet-regeln för leveransurval/överlapp.
- Ingen deduplicering, sammanslagning, import, Azure-write, Supabase-publicering eller kundvisning har införts.
- Rapport: [LANTMATERIET_17_PACKAGE_IDENTITY_ANALYSIS_2026-12-05.md](LANTMATERIET_17_PACKAGE_IDENTITY_ANALYSIS_2026-12-05.md).
- Nästa steg: verifiera leverans-/urvalsregeln mot Lantmäteriets produktunderlag och därefter utforma geometrisk/topologisk kontroll med bevarad käll- och versionsproveniens. Fortsätt mot validering av samtliga 290 paket.

---

## 2026-12-04 – Lantmäteriet: nationellt uttagsmanifest verifierat och stratifierat urval fastställt

- De auktoritativa arbetsfilerna återfanns i OneDrive-mappen `Skogskoll/lantmateriet`: `lantmateriet_national_stac_inventory.csv` och `download_manifest.csv`. Båda hämtades som råfiler och lästes med semikolonseparerad CSV.
- Råfilernas SHA-256: STAC-inventering `c4fa5c9adae9a3d2a59908873e9e4645047a89b6e05c47a414e5402b2555c2c3`; nedladdningsmanifest `dacb1dce01637ec39452ea4f58cb457fb28c2447e701a7540e081ec17545f4a8`.
- Jämförelse: 290/290 unika kommunkoder i båda filerna; samma kommunkodsmängd; 290/290 status `downloaded`; förväntad storlek = faktisk storlek = STAC `StorlekByte` för samtliga; inga manifestfel eller saknade SHA-256-värden. Summerad paketstorlek 4 077 550 214 byte. Samtliga STAC-poster anger EPSG:3006.
- Viktig verifieringsgräns: SHA-256-värdena i download_manifest är registrerade manifestvärden. ZIP-filerna har inte hashverifierats om i denna session. Manifestets lokala `C:\Users\...\Temp\...`-sökvägar är inte åtkomliga via OneDrive-connectorn.
- Ett stratifierat read-only urval om 12 kommuner har fastställts i `data/lantmateriet/national_sample_selection_2026-12-04.csv`: 0584, 0187, 0114, 1473, 1284, 1421, 0480, 2380, 2080, 1480 samt pilotkommunerna 2580 och 2582. Urvalet täcker små till mycket stora ZIP-storlekar; 2580/2582 återanvänds som redan verifierade piloter. Tio nya ZIP-paket behöver göras tillgängliga för fortsatt validator-/identitetsanalys.
- Urvalet är endast kvalitetssäkring och representativ teknisk analys. Slutmålet är fortfarande en komplett nationell samling med alla 290 kommuner, byggd genom kommunvisa kompletta versioner och en nationell fail-closed release. Urvalet får inte användas som begränsad nationell täckning.
- Nästa steg: gör de tio nya urvalspaketen tillgängliga i en gemensam arbetsyta, kör exakt main-validator read-only mot samtliga 12 och komplettera med identitets-/relationskontroller. Därefter verifieras samtliga 290 ZIP-hashar/paket och nationell release torrkörs mot den fullständiga auktoritativa kommunkodslistan. Ingen import, Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning aktiveras av detta steg.

---

## 2026-12-04 – Lantmäteriet: nationell datamodell och release-modell mergade

- PR [#957](https://github.com/dahlinrobert-lgtm/Skog/pull/957) mergad, merge commit `d811c6e317834020ae90e38fadb21607d002c71c`. Den nationella logiska datamodellen finns nu i main.
- PR [#958](https://github.com/dahlinrobert-lgtm/Skog/pull/958) mergad, merge commit `13af7f8a145df6b6873c263e996288f09da26f02`. Main innehåller `scripts/lantmateriet_national_release.py` och nio syntetiska tester för metadata-only nationell release.
- Exakta main-blobbar för validator, schema, kommunpublicering, nationell release och relevanta tester verifierades före lokal testkörning. Samtliga tre unittest-moduler (validator, kommunpublicering, nationell release) passerade: 21 tester totalt.
- GitHub PR-kontroller för #958: Lantmäteriet GeoPackage validation, Customer UI och Snapshot storage avslutades `success`. #957 Customer UI avslutades `success`. Efter merge av #958 var push-kontroller för Lantmäteriet GeoPackage validation och Snapshot storage fortfarande `in_progress` vid senaste avläsningen; regional forest-change monitoring var `pending`. Kontrollera slutstatus innan de rapporteras som gröna.
- Nationell lagerinventering som finns lokalt: 2 030 rader, 290 kommunkoder, exakt sju lager per kommun. SHA-256 `6648820c7463d194ace63f9a4d15ad2d836d83f1a2e464f6854d3ff886b9000e`. **Viktigt:** detta är hash för härledd `gpkg_layer_inventory.csv`, inte ett verifierat rått STAC-manifest.
- Fail-closed-test kördes med 290-kodslistan men endast aktiva pilotmanifest för 2580/2582. Release-modellen stoppade vid saknad kommun 0114; ingen nationell release skapades.
- Nästa steg: ta fram/validera en auktoritativ förväntad kommunlista direkt från aktuell STAC-inventering, dokumentera dess råa källhash och jämför mot härledd lagerinventering. Därefter välj ett stratifierat kommunurval och gör read-only validator-/identitetsanalys på de faktiska ZIP-paketen. Först efter detta nationell torrkörning.
- Ingen nationell datamängd har importerats. Ingen Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning. Rättighets-, GDPR- och gallringsgrindarna enligt LM2026/171968 kvarstår.

---

## 2026-12-04 – Lantmäteriet: pilotvalidator och kommunvis publicering torrkörda

- Exakt validator och schema från GitHub main verifierades via Git blob SHA före körning.
- Luleå 2580: `complete`, 7 lager, 208 930 poster, SQLite integrity `ok`, outrett-relation 713/713, inga orphan/olänkade nullreferenspolygoner.
- Boden 2582: `complete`, 7 lager, 113 839 poster, SQLite integrity `ok`, outrett-relation 501/501, inga orphan/olänkade nullreferenspolygoner.
- Publiceringsmodellens sju syntetiska tester passerade. Metadata-only torrkörning för båda kommunerna passerade i temporär lokal katalog. Idempotent retry fungerade; partial validation avvisades utan att aktiv kommunversion ändrades.
- Ingen GeoPackage-payload lagrades i publiceringsmodellen; ingen Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning.
- Nästa steg: implementera och testa en separat nationell release-manifestmodell. Den ska inte aktiveras om en enda förväntad kommunversion saknas eller är ogiltig och ska lämna föregående nationella release aktiv.

---

## 2026-12-04 – Lantmäteriet: exakt main-validator och kommunvis torrkörning verifierade

- Exakt main-validator verifierades byte-identiskt (Git blob SHA-1 `673488a1cc2ad0e8804444abf5bb25f28de11492`) och schemafixture v1 (SHA-1 `84493dd2fa2054d99127de858975b0c6719b4aea`).
- Luleå 2580 passerade: 7/7 lager, 208 930 lagerposter, SQLite integrity `ok`, outrett-relation 713/713, inga orphan eller orelaterade nullreferenspolygoner.
- Boden 2582 passerade: 7/7 lager, 113 839 lagerposter, SQLite integrity `ok`, relation 501/501, inga orphan eller orelaterade nullreferenspolygoner.
- Exakt main-version av kommunvisa metadata-publiceringsmodulen verifierades (SHA-1 `75bc811d08c4c2dd80633177d775a4c75361b177`). Isolerad torrkörning publicerade och läste tillbaka varsitt manifest med rätt ZIP SHA-256. Partial-validering avvisades och syntetiskt pekarfel bevarade föregående aktiva version.
- Validatorn kontrollerar inte geometri-validitet; den är fortsatt separat evidens. Ingen payload lagrades och ingen import/publicering till Azure eller Supabase genomfördes.
- Nästa steg: syntetisk nationell release-modell med strikt komplett kommunmängd och bevarande av föregående nationella release vid fel.

---

## 2026-12-04 – Lantmäteriet: nationell fastighetsmodell under design (PR-branch)

- Arkitekturdokumentet [LANTMATERIET_NATIONAL_CADASTRAL_MODEL.md](LANTMATERIET_NATIONAL_CADASTRAL_MODEL.md) beskriver ett nationellt logiskt lager där kommunpaket är källans uppdateringsenheter.
- Modellen håller registerenhetsidentitet, källfeature och geometrirepresentation åtskilda. En registerenhet kan kopplas till flera källfeatures; käll-FID är endast unikt inom sin GeoPackage-version.
- Föreslagen nationell release är ett immutable manifest med en komplett, godkänd kommunversion per förväntad kommun. Det är ännu inte implementerat eller testat mot fysisk lagring.
- Nästa verifieringssteg är direkt körning av exakt main-validator mot Luleå/Boden, följt av read-only identitets- och relationsrapport. Därefter syntetisk nationell release-testmodell.
- Ingen dataimport, Azure-write, Supabase-publicering, schemaläggning eller kundvisning har aktiverats. Rättighets-, GDPR- och gallringsgrindar kvarstår.

---

## 2026-12-04 – Lantmäteriet: PR #955 mergad och push-CI verifierad

- PR [#955](https://github.com/dahlinrobert-lgtm/Skog/pull/955) är mergad till main; merge commit `c83f1c803f122c2c3fc3ffce08f20ea22c0f9071`.
- Workflowets `pull_request.paths` och `push.paths` omfattar nu både validatorn och den kommunvisa publiceringsmodulen med respektive tester. Dubblerade sökvägar är borttagna.
- Push-triggern efter merge verifierades genom [Lantmäteriet GeoPackage validation run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47421902924), avslutad med `success`. Teststeget `Run synthetic GeoPackage validator tests` passerade.
- **Kvarstående pilotsteg:** den direkt uppladdade lokala validatorfilen är inte byte-identisk med main-versionen och får inte redovisas som repository-scriptkörning. GitHub-checkout i den lokala körmiljön kunde inte hämtas på grund av DNS/nätverksfel. Tidigare read-only-körning av återställd validatorlogik passerade Luleå 2580 och Boden 2582, men är fortsatt separat evidens.
- Nästa steg är att köra exakt main-version av validatorn mot de två pilotpaketen i en gemensam checkoutmiljö och därefter genomföra read-only torrkörning med publiceringsmodulen. Ingen import, Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning.

---

## 2026-12-04 – Lantmäteriet: kommunvis publiceringsmodell mergad

- PR [#953](https://github.com/dahlinrobert-lgtm/Skog/pull/953) är mergad till main.
- PR-CI är verifierad grön: Lantmäteriet GeoPackage validation [#47420770384](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47420770384), Snapshot storage [#47420770470](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47420770470) och Customer UI [#47420770365](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47420770365).
- Syntetisk lokal filesystem-modell och sju regressionstester finns i main. Den bevarar tidigare aktiv kommunversion vid partial validering eller misslyckad pekarväxling och håller kommunpekare oberoende.
- Modellen är inte en produktionsadapter, lagrar inga fastighetsdata och verifierar inte Azure/Supabase eller distribuerad samtidighet.
- Nästa steg: direkt körning av repository-validatorn mot de faktiska pilotpaketen 2580/2582, följt av read-only torrkörning. Ingen import, Azure-write, schemaläggning eller kundvisning.

---

## 2026-12-04 – Lantmäteriet: lokal validatoruppföljning och syntetisk publiceringsmodell

- PR #952 är mergad. De tre statusdokumenten har lästs från main inför fortsatt arbete.
- En lokalt återställd kopia av validatorlogiken kördes mot de faktiska ZIP-paketen 2580 och 2582. Båda gav complete, 7 lager, SQLite integrity ok, 208 930 respektive 113 839 lagerposter och full outrett-relation utan orphan.
- Detta är inte verifierat som byte-identisk körning av repository-scriptet från GitHub main. Geometri-validitet kontrolleras inte av validatorn.
- Fem lokala syntetiska validatorfall passerade. En ny branch innehåller dessutom metadata-only kommunvis publiceringsmodell med sju syntetiska tester för bevarande av aktiv version, idempotens, konflikter och separata kommunpekare.
- Ingen källimport, payloadlagring, Azure-write, Supabase-ändring, schemaläggning eller kundpublicering har skett. Modellen är lokal filesystem-prototyp, inte produktionsadapter.

---

## 2026-12-04 – Lantmäteriet: efterkontroll av pilotpaket

- PR [#951](https://github.com/dahlinrobert-lgtm/Skog/pull/951) är mergad (merge commit `4673a35ccf035bd309749caf2d38335a5e28a482`). PR-kontrollerna Lantmäteriet GeoPackage validation, Customer UI och Snapshot storage är gröna.
- En separat read-only kontroll av ZIP-paketen 2580 och 2582 har passerat ZIP CRC, ett GPKG i arkivroten, SQLite integrity, sju lager, lager-/geometrimetadata och relationen för outrett information. Feature counts: 208 930 respektive 113 839; relationerna 713/713 och 501/501 utan orphan.
- Kontrollen var oberoende av repository-scriptet; den mergade validatorn är ännu inte direkt körd mot de verkliga paketen. Tidigare manuell kontroll av fullständiga fältscheman och geometri-validitet kvarstår som separat evidens.
- Nästa steg: direkt körning av repository-validatorn mot båda paketen och därefter syntetiskt test av atomisk kommunvis publicering/rollback. Ingen import, Azure-write eller kundvisning har aktiverats.

---

## 2026-12-04 – Lantmäteriet: Luleå/Boden-pilot verifierad

- Read-only verifiering av kommunpaketen 2580 och 2582: ZIP CRC, SQLite integrity, sju lager, fältordning/datatyper och feature counts mot nationell lagerinventering godkända.
- Samtliga sex spatiala lager använder EPSG:3006. Alla lästa geometrier i dessa lager var giltiga, icke-tomma och icke-null. Detta ersätter inte topologisk eller juridisk gränsgranskning.
- Outrett-relationen via `registerenhetsomradesytaid -> registerenhetsomradesyta.fid` är komplett i båda kommunerna: 713/713 respektive 501/501.
- Kommunöverskridande kommunkoder förekommer i båda leveranserna och ska bevaras; leveranskommun får inte användas som ett automatiskt innehållsfilter.
- Pilotrapport: [LANTMATERIET_FASTIGHETSINDELNING_PILOT.md](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md).
- Separat PR-branch lägger till schemafixture v1 och read-only validator med syntetiska tester. Ingen import, Azure-write, Supabase-tabell, schemaläggning eller kundvisning har aktiverats.
- Nästa steg: verifiera PR-CI och kör validatorn mot de två faktiska pilotpaketen; därefter lokal torrkörning. Rättighets- och GDPR-grindar kvarstår.

---

## 2026-12-04 – Lantmäteriet: Fastighetsindelning Nedladdning, vektor beviljad

- Geotorget order/ärende **LM2026/171968**: beslut **Bifall** 2026-12-04, leveransstatus **Lyckad**, orderstatus **AVSLUTAD**, behörighet, avgift 0,00 kr. Beslutsändamål: 2 § 4 p. lagen om fastighetsregister. Geografiskt område enligt ansökan: hela Sverige.
- Beviljad användning är den beskrivna digitala kart- och analystjänsten för skogs- och markägare: identifiera/avgränsa fastigheter, koppla geografiska observationer till fastigheter, bevaka avverkningsanmälningar och utförda avverkningar samt presentera kartor, analyser och bevakningsfunktioner för registrerade användare.
- Ansökan beskriver lagring i Azure Blob Storage (StorageV2), Sweden Central, LRS, inom EU/EES. Det är ansökans redovisade upplägg; faktisk konfiguration, nedladdad fil och import är inte verifierade i denna dokumentationsändring.
- Användningsvillkoren anger CC BY 4.0 för den aktuella kategorin värdefulla datamängder med personuppgifter. Kommersiell användning/bearbetning kan ske inom det godkända ändamålet och villkoren. Attribution krävs: produktnamn, ©Lantmäteriet, uppgift om bearbetning och CC BY 4.0.
- GDPR-gränser: behandla endast personuppgifter för det godkända ändamålet och endast de uppgifter som är nödvändiga. Användaren ansvarar för sin egen personuppgiftsbehandling och rättsliga grund enligt GDPR.
- Ansökan anger att rådata inte ska erbjudas som fristående nedladdningsprodukt eller vidareförsäljas. Kundpresentation av härledda resultat via registrerade användares kartor/analyser/bevakningsfunktioner ingår i ansökan.
- Permanent historisk lagring/bevarandetid är inte uttryckligen obegränsat godkänd. Bedöm retention och historik separat enligt nödvändighet och GDPR. Framtida aktiebolags övertagande av behörigheten är inte bekräftat.
- **Avgränsning:** beslutet avser **Fastighetsindelning Nedladdning, vektor**, inte automatiskt **Fastighetsindelning Direkt (OAPIF)** eller andra produkter. Separata produktposter och beslut ska behållas.
- Se [rättighetsgranskning](source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md), [rättighetsmatris](rights-and-restrictions-matrix.md) och [pilotrapport](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md). Fil- och strukturkontroll är genomförd för pilotkommunerna 2580/2582; GDPR-/gallringsbedömning, attribution/rådataexportspärr och bolagsfrågan återstår.

---

## 2026-12-03 – PM-033: syntetiskt Azure-smoketest mergat, livekörning återstår

- PR [#944](https://github.com/dahlinrobert-lgtm/Skog/pull/944) är mergad till `main` med merge commit `d7088de9210d1c46c465b18ef62841d687f941b1`.
- Opt-in-script och syntetiska regressionstester finns i main. Ingen Azure-livekörning, containerprovisionering, RBAC-ändring eller verklig källdatahantering har genomförts.
- Efterkontrollerna på merge commit (Snapshot storage, Customer UI och Regional monitor) var fortfarande pågående vid senaste kontroll; CI är inte ännu verifierat grönt.
- Recovery-copy är applikationsnivåns kopiering/återläsning och ska inte beskrivas som Azure-native soft-delete/version/WORM-restore.
- Nästa steg: verifiera merge-CI. Därefter separat godkännande av dedikerad testcontainer, container-scope-identitet, retention och kostnadsram före manuell syntetisk Azure-körning. Tillfällig bearbetning av verklig källdata är fortsatt separat rättighetsgrind.

---

## 2026-12-03 – PM-033: syntetiskt Azure-smoketest implementerat, ännu ej kört live

- PR [#944](https://github.com/dahlinrobert-lgtm/Skog/pull/944) innehåller opt-in-script för en redan skapad dedikerad Azure-testcontainer samt syntetiska tester för ocommittat block och recovery-copy.
- Avsedd identitet är begränsad till container-scope. Scriptet kräver explicit godkännandeflagga och använder endast syntetiska bytes.
- Ingen Azure-resurs provisioneras eller ändras av kodändringen; ingen live-Azure-körning har genomförts. CI-resultat inväntas.
- Recovery-copy är inte likvärdigt med Azure soft-delete/version/WORM-restore. Rättighetsgrinden för tillfällig bearbetning av verklig källdata kvarstår.

---

## 2026-12-03 – PM-033: kapacitetsestimat för completed-harvest staging

- Benchmark #13 verifierade 10 000 features i 100 kompletta batchar; inventory före/efter var stabil med 1 385 484 ObjectID.
- Uppmätt staging: 19 388 607 komprimerade byte / 105 132 026 okomprimerade byte. Enkel linjär extrapolering motsvarar cirka 2,50 GiB komprimerat / 13,57 GiB okomprimerat för inventeringen. Det är ett preliminärt estimat från 0,72 % urval, inte full nationell mätning.
- Completed-harvest är fortsatt pilot-/utvecklingsspår. Ingen full nationell hämtning eller Azure-payloadlagring är godkänd. Tillfällig bearbetning, permanent arkiv, kommersiell användning och kundvisning är separata grindar.

---

## 2026-12-03 – Länsstyrelsen Pages-publicering och read-only datakontroll

- Pages build/deployment [#2463](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47206104863) avslutades med `success` på merge commit `405ec6cf380428484a3eb25101f057e91a0dd345` (PR #939).
- Burn-event-tidslinjen i `docs/data/burn-event-timeline.json` verifierades read-only: schema v2, 4 434 händelser, 63 352 kandidatpar i sammanfattningen och 4 434/4 434 med `link_status=unlinked`. Alla poster har käll-ID och käll-URL. Publik JSON innehåller sammanfattande kandidatstatistik och begränsade exempel, inte fullständig kandidatparslista, rå evidenstext eller källgeometrier.
- Geokodningskartan i `docs/data/lansstyrelsen-geocoding.json` verifierades read-only: GeoJSON schema v1, 81 Point-features från 4 096 källposter. Alla features har identifierare och käll-URL. Punkterna är inte exakta bränningsytor.
- Kandidatpar är manuella granskningsunderlag; ingen automatisk länkverifiering har skett. Publicering innebär inte utökade källrättigheter.

## 2026-12-03 – Länsstyrelsen geokodningskarta och burn timeline publicerade

- [PR #938 – diary geocoding map](https://github.com/dahlinrobert-lgtm/Skog/pull/938) mergades 2026-12-03 21:23:09 UTC, merge commit `def85aca8f0581503756480b56700e3ddd67d58b`.
- [PR #939 – burn event timeline](https://github.com/dahlinrobert-lgtm/Skog/pull/939) mergades 2026-12-03 21:23:24 UTC, merge commit `405ec6cf380428484a3eb25101f057e91a0dd345`; detta är verifierad main HEAD vid dokumentationstillfället.
- Båda data-PR:erna följer på workflow-/publiceringsfixen i PR #937. De uppdaterar kart- respektive tidslinjedata; de ändrar inte i sig källornas rättighetsstatus.
- Fyra efterkontroller på #937:s merge commit avslutades success: [burn event timeline #47117123798](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123798), [diary geocoding #47117123988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123988), [regional monitor #47117123946](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123946) och [customer UI #47117123847](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123847).
- Pages build efter #938 avbröts av den efterföljande merge-körningen; Pages build efter #939 [#47206104863](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47206104863) var pågående vid kontrollen. Slutlig Pages-publicering är därför ännu inte bekräftad här.
- Burn timeline omfattar 4 434 händelser och 63 352 kandidatpar enligt föregående granskning. Kandidatparen är manuella granskningsunderlag; alla källhändelser var fortsatt `unlinked`. Ingen automatisk källmatchning eller rättighetsutvidgning dokumenteras.

## 2026-12-03 – Länsstyrelsen diarier/Life2Taiga: PR-publicering verifierad efter merge

- PR [#937](https://github.com/dahlinrobert-lgtm/Skog/pull/937) mergades till `main` 2026-12-03 13:34:24 UTC, merge commit `af2acef9ab6e14d4bd6142a35450cab035d24cfb`. Geokodnings- och burn-event-timeline-workflows använder nu PR-publicering i stället för direktpush till skyddade `main`.
- Fyra efterkontroller på merge commit avslutades med `success`: [burn event timeline #47117123798](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123798), [diary geocoding #47117123988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123988), [regional forest-change monitoring #47117123946](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123946) och [customer UI tests #47117123847](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123847).
- Efterkörningarna skapade data-PR [#938 – diary geocoding map](https://github.com/dahlinrobert-lgtm/Skog/pull/938) och [#939 – burn event timeline](https://github.com/dahlinrobert-lgtm/Skog/pull/939). Båda var öppna vid kontrollen; innehållsgranskning och eventuell merge återstår.
- Review-artifacts laddades upp: geocoding 10 261 283 byte och burn timeline 3 951 121 byte. Se respektive [workflow run #47117123988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123988) och [#47117123798](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123798).
- Burn timeline omfattar tidigare verifierat 4 096 diarier och 338 Life2Taiga-geometrier (4 434 händelser) samt 63 352 kandidatpar. Dessa är granskningskandidater, inte verifierade länkar; alla källhändelser förblir `unlinked`.
- Detta är en verifiering av workflow-/publiceringskedjan, inte en ändrad bedömning av teknisk åtkomst, fullständighet, licens, permanent lagring, kommersiella rättigheter eller kundvisning. Ingen automatisk källmatchning införs.

## 2026-12-02 – PM-033: 10 000-feature live stagingbenchmark verifierad (run #13)

- [Completed-harvest temporary staging benchmark #13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087) på `main` avslutades `success`; samtliga sju jobbsteg, inklusive staging-/resume-tester, bounded read-only benchmark och metrics-only artifact upload, passerade.
- Granskad artifact `completed-harvest-staging-metrics-46978581087` (ID `15660780164`), rapport `completed-harvest-staging-benchmark.json`: `status=complete`, `mode=read_only_bounded_staging`.
- 10 000/10 000 deterministiskt valda OBJECTID hämtades i 100/100 kompletta batchar à 100. Källinventeringen var stabil före/efter: 1 385 484 ID och identisk SHA-256 `beab64d858537563e599eb1e48b72f1d25e2af8840a79f446e62a90317041a96`.
- Samplets stagingstorlek: 105 132 026 okomprimerade byte, 19 388 607 komprimerade byte; attribut 4 254 489 byte och geometri 100 597 537 byte. Kompressionskvot 0,184422.
- Endast mätetalrapporten laddades upp. Featurepayload låg i run-scoped temporär staging och laddades inte upp.
- **Verifieringsgräns:** samplet omfattar 10 000 av 1 385 484 objekt (cirka 0,72 %). Det är inte en full nationell featurehämtning eller arkivimport och verifierar inte samtliga nationella features.
- Inga produktionssnapshots, manifest, senaste-pekare, permanent historik, kunddata eller larm skapades. Rättigheter för permanent lagring och kundvisning är fortsatt separata beslut. Gräsmyr-piloten är orörd.

- PR [#927](https://github.com/dahlinrobert-lgtm/Skog/pull/927) mergad i `main`, merge commit `b35aa380a0dcd0a36f25a419ccefc8e40d216d2e`.
- Benchmarkens maxsample är 10 000; batchstorleken är fortsatt max 100. Batchprobens fristående 1 000-tak är oförändrat.
- Alla tre PR-kontroller passerade på head `58ced72be23a13d19defd42233ab794adbc54fb6`: [stagingbenchmark #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285887), [snapshot storage #740](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285889), [customer UI #797](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285942).
- 10 000-feature livebenchmark är inte körd. Kräver först bekräftelse av tillfälliga bearbetningsvillkor; workflowet körs manuellt och laddar endast upp mätetalrapport.
- Ingen permanent arkivering, produktionspublicering, kundvisning eller larm. Gräsmyr-piloten påverkas inte.

## 2026-12-02 – PM-033: utökat tak för temporär stagingbenchmark till 10 000 (PR under arbete)

- Utgångspunkt på main: commit `3d2843c75748f3487b815f6f76f19569669d890f`; den tidigare livebenchmarken verifierade 1 000 av 1 385 484 OBJECTID.
- Separat branch `feat/pm033-10k-staging-benchmark` höjer endast benchmarkens tillåtna sample från 1 000 till 10 000. Batchtaket ligger kvar på 100. Workflowet är fortsatt manuellt och laddar endast upp mätetalrapport.
- Regressionstester tillkommer för att köra exakt 10 000 syntetiska features över 100 batchar samt avvisa 10 001 innan något källanrop.
- **Säkerhets-/rättighetsgrind:** denna kodändring ger inte i sig klartecken att köra större livehämtning. Innan en 10 000-feature livebenchmark startas ska villkoren för den tillfälliga bearbetningen av detta källager vara bekräftade. Ingen livekörning, permanent lagring, produktionssnapshot, manifest, historik, kundvisning eller larm ingår i denna PR.
- Gräsmyr-piloten lämnas orörd.
- Nästa steg: verifiera PR-CI och invänta/fastställ tillfälligt bearbetningsutrymme innan manuell workflow_dispatch med sample 10 000 och batch 100.

## 2026-12-02 – PM-033: första live stagingbenchmarken lyckades (run #7)

- [Benchmark run #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46975658336) avslutades `success`; tester, bounded livehämtning/staging samt metrics-only artifact upload passerade.
- Granskad rapportartifact `completed-harvest-staging-metrics-46975658336` (ID `15657362413`): `status=complete`, sample 1 000/1 000 features, 10/10 batchar à 100.
- Inventeringen var stabil: 1 385 484 ID före/efter, identisk SHA-256 `beab64d858537563e599eb1e48b72f1d25e2af8840a79f446e62a90317041a96`.
- Samplet omfattade 14 172 996 okomprimerade byte och 2 469 472 komprimerade byte (kompressionskvot 0,174238). Geometri stod för 13 720 382 byte, attribut för 424 614 byte.
- Endast metricsrapporten laddades upp; featurepayloaderna stannade i tillfällig staging.
- **Verifieringsgräns:** detta är inte en full nationell hämtning eller arkivimport. Inga produktionssnapshots, manifest, historik, kunddata eller larm skapades. Fortsatt nationell kapacitetsmätning kräver separat avgränsning och rättighetskontroll.

---
## 2026-12-02 – PM-033: stagingbenchmarkens importfel korrigerat (PR #924)

- PR [#924](https://github.com/dahlinrobert-lgtm/Skog/pull/924) mergad i main, merge commit `16740741993c8c2aac42c13305e4d586ee0f7f74`.
- Importfixen stöder både direkt scriptkörning och testsvitens package-import. CLI-regressionstest har lagts till.
- Båda senaste PR-kontrollerna passerade: [benchmark #46974435956](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46974435956) och [snapshot storage tests #46974435830](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46974435830).
- Den tidigare livebenchmarken [#46972885337](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46972885337) stoppade före källanrop/staging på grund av importfelet. Efter merge återstår en ny manuell livebenchmark; nationell featurehämtning är inte verifierad.
- Ingen produktionsdata, snapshot, manifest, kundvisning eller larm påverkas. Kör inte nationell import eller schemaläggning i detta steg.

---
## 2026-12-02 – PM-033: temporär stagingbenchmark under införande

- PR [#923](https://github.com/dahlinrobert-lgtm/Skog/pull/923) innehåller en separat bounded benchmark för completed-harvest: tillfälliga gzip-JSONL-batcher, run-scoped checkpoint, inventerings-/batchreconciliation och byte-/hashrapport.
- Max sample 1 000 och batchstorlek 100. Staging-root måste ligga utanför repot. Workflow är manuell och publicerar endast mätetalrapport; ingen featurepayload laddas upp.
- CI på föregående kodcommit passerade; efterföljande säkerhetsjustering körs fortfarande. Livebenchmark ej körd. Detta ändrar inte statusen att full nationell featurehämtning ännu inte är verifierad.

---
## 2026-12-02 – Skogsstyrelsen utförda avverkningar: 1 000-feature batchprobe liveverifierad

- Manuell [workflow run #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46968687318) på `main` avslutades `success`; både unit tests, bounded liveprobe och artifact-upload passerade.
- Granskad rapportartifact: `skogsstyrelsen-completed-harvest-batch-probe-46968687318` (artifact ID `15653652548`), rapport `completed-harvest-batch-probe.json`, `status=complete`, `mode=read_only_diagnostic`.
- Källans ObjectID-inventering var stabil: 1 385 484 ID före och efter; båda inventeringarna har identisk SHA-256 `beab64d858537563e599eb1e48b72f1d25e2af8840a79f446e62a90317041a96`.
- Deterministiskt urval: 1 000 av 1 000 ID. Batchstorlek 100: 10 batchar per pass, 100/100 objekt returnerade i varje batch i båda passen. Inga ID-avvikelser eller transfer-limit-fel rapporterades.
- Båda featurepassen innehöll 1 000 objekt och hade identisk payload-hash `af2c4af3f2a49a8be68a9c8bacdf2e8623a6a65fc47b394b2aef10a3fe9d07e9`. Rapportens kontroller `inventory_stable`, `sample_is_unique`, `first_pass_complete`, `second_pass_complete` och `two_feature_passes_identical` är alla `true`.
- Varje returnerad feature passerade polygonringsvalideringen. Lager-metadata saknade namn, geometrityp, maxRecordCount och version; rapporten anger därför `geometry_type=validated_per_feature`. Detta är verifiering av den returnerade sample-geometrin, inte ett fullständigt formellt schema- eller nationellt geometriuttag.
- **Verifieringsgräns:** den faktiska geometrihämtningen omfattade endast ett deterministiskt urval på 1 000 av 1 385 484 objekt. Detta bevisar inte full nationell batchhämtning eller att alla objekt kan hämtas. Inga fullständiga featurepayloads, snapshots, manifest, historikhändelser, kunddata eller larm skrevs.
- **Nästa konkreta steg:** utvärdera och dokumentera en separat nationell strategi för partitionering, checkpoints, staging, exakt reconciliation och atomisk publicering. Behåll fail-closed: ofullständiga körningar får inte ersätta senaste kompletta tillstånd; frånvaro får inte klassificeras som borttagning/avverkning. Gräsmyr-piloten ska lämnas orörd.
- Ingen schemaläggning eller kundvisning aktiveras av denna diagnostik. Kommersiella rättigheter bedöms separat per lager.

---

## 2026-12-02 – Skogsstyrelsen utförda avverkningar: metadatafix för read-only batchprobe mergad

PR [#918](https://github.com/dahlinrobert-lgtm/Skog/pull/918) är mergad i `main` (merge commit `c46e8579abd837a99c0a9e63875b6d8fc3612a22`). Batchproben använder nu en minimal ID-only-fråga mot ArcGIS `/query`-endpointen i stället för det metadataanrop som tidigare gav HTTP 400. Query-svaret får sakna `geometryType`; polygonform kontrolleras på varje returnerad features geometri via rings.

PR-kontrollerna passerade: [completed-harvest batch probe run #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46965968984) och [snapshot storage tests run #728](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46965969403). Liveprobe och artifact-upload var avsiktligt överhoppade i PR-körningen. **Status är därför kod/CI-verifierad men ännu inte liveverifierad efter korrigeringen.**

Nästa steg är en manuell workflow_dispatch på `main` med sample_size 1000 och batch_size 100. Godkänn inte nationell insamling utifrån PR-testerna; kräv en lyckad liveprobe med stabil inventering, fullständig ID-avstämning i två pass, användbar polygongeometri och identisk payload-hash. Ingen snapshot, historik, kundvisning eller larm skapas av proben. Kommersiell status påverkas inte.

---

## 2026-12-02 – Skogsstyrelsen planned-harvest-lager: nationell deltaarkivering verifierad

- Efter merge av data-PR [#907](https://github.com/dahlinrobert-lgtm/Skog/pull/907) är main-manifestet schema v2 med en komplett och stabil nationell observation: 133 809 poster, två inventeringskontroller, 0 saknade efter retry, 0 dubbletter och 0 oväntade ID.
- Daterad snapshot [20261202T180727Z.json.gz](https://github.com/dahlinrobert-lgtm/Skog/blob/main/data/national/snapshots/20261202T180727Z.json.gz) är ett delta från 2026-11-29 med 1 916 added, 28 updated och 1 499 removed. Storlek 2 026 984 byte; SHA-256 `2a05ac7824b5a012d81e5e6db5b1c9bd8a9771c55ae3bc8395e2d58892dd7d02`.
- Read-only-audit [#29](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46946853587) och [#30](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46949847399) på main avslutades success. Båda rapporterade `status=ok`, 5/5 giltiga snapshots, 2 fulla + 3 delta, 133 809 rekonstruerade poster, matchande manifest-/snapshot-integritet och 0 fel. Kanonisk state SHA-256: `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Arkivet omfattar i denna audit 303 262 056 komprimerade byte i daterade snapshots; deltafilerna står för 98 827 488 byte och fullsnapshots för 204 434 568 byte. Ett litet senaste delta innebär inte att historik kan tas bort.
- **Operativ status:** teknisk nationell hämtning, delta-publicering och read-only-rekonstruktion är verifierade för observationen 2026-12-02. Kommersiell status är fortsatt `Villkorad` och kundvisning fortsatt `Inväntar lagerkontroll` enligt källregistret. Dessa rättighetsstatusar ändras inte av auditresultatet.
- Bevara historik. Frånvaro mellan observationer och deltafältet `removed` får inte i sig generera avverknings-, avboknings- eller borttagningslarm.

## 2026-12-02 – Skogsstyrelsen planned-harvest-lager: diagnostik av inkonsistenta OBJECTID

- Read-only-diagnostik run [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46935157243) (efter merge av PR #905) visar att samtliga 69 OBJECTID som var olösta i national-monitor #26 nu saknas i aktuell `returnIdsOnly`-inventering (0/69). Inventeringen är stabil under diagnostiken: 133 809 ID och SHA-256 `7ebaf203479d2a3e35168870a058561112a641457a43e3194ea8d6033c71be02`.
- GET/POST med `where OBJECTID IN (...)` och `returnGeometry=false` returnerade 0 av de 69. Alla 64 automatiskt valda kontroll-ID returnerade en feature vardera med GET/POST och GeoJSON/ArcGIS JSON.
- **Tolkning:** de 69 ID som national-monitor #26 såg har inte längre membership i den aktuella inventeringen. Detta stödjer att problemet är en förändrad källinventering mellan körningarna, inte generellt trasig query för ID som fortfarande finns. Orsaken till att källan ändrat ID-mängden är inte fastställd. Frånvaro får inte tolkas som avverkning, avbokning eller borttagning i produktens historik.
- Nästa steg: full nationell körning mot aktuell inventering, därefter v2-arkivrekonstruktion/audit och granskning av publicerings-PR. Bevara fail-closed; använd bara olösta ID från den aktuella körningens egen artefakt.

# Skog / Skogssikt – automatisk status för datakällor

**Register kontrollerat:** 2026-12-01  
**Underlag:** data-platform/config/sources.yml

> Rapporten är maskinellt sammanställd från källregistret. Den är en operativ översikt, inte ett juridiskt godkännande. Saknat operations-block betyder **inte bedömd**, inte nekad åtkomst eller förbjuden användning.

## Sammanfattning

- Registrerade datakällor: **55**
- Källor med operativ status: **18**
- Källor som ännu inte har operativ status: **37**
- Åtkomst: Auktoriserad åtkomst använd: 1, Delvis verifierad: 5, Ej verifierad: 3, Teknisk probe: 1, Verifierad: 8
- Snapshots: 30-dagars dagligt test: 1, Endast baslinje: 2, Inte startad: 5, Metadatabevakning behöver repareras: 1, Pilot: 9
- Historik: Delvis historik: 6, Delvis historiskt arkiv: 1, Ej verifierad: 5, Endast metadataserie: 1, Ingen: 5
- Kommersiellt: Inväntar produktvillkor: 1, Okänd: 2, Verifierad med källhänvisning: 3, Villkorad: 6, Villkorad av attribution/källomfattning: 1, Villkorad per handling/post: 1, Villkorad per produkt: 4
- Kundvisning: Ej bedömd: 3, Inväntar dokumentgranskning: 1, Inväntar lagerkontroll: 2, Inväntar produktbedömning: 5, Inväntar produktbeskrivning: 1, Inväntar skriftligt/beställt scope: 1, Villkorad: 1, Villkorad av attribution/källomfattning: 4
- Uttryckligen godkända för kundvisning i registret: **0**

## Operativ status per datakälla

| Datakälla | Käll-ID | Åtkomst | Snapshots | Historik | Kommersiellt | Kundvisning | Senast verifierad |
|---|---|---|---|---|---|---|---|
| Skogsstyrelsen – avverkningsanmälningar | skogsstyrelsen.harvest_notifications | Verifierad | Nationellt snapshotarkiv (senast komplett 2026-12-02) + separat Gräsmyr-pilot | Egna daterade observationer; inte officiellt historiskt register | CC0 1.0 enligt produktspecifik kontroll 2026-12-12 | Separat produkt-/dataskyddsgranskning kvarstår | 2026-12-12 |
| Skogsstyrelsen – Samråd point, line and area layers | skogsstyrelsen.samrad | Verifierad | Pilot | Delvis historik | Villkorad | Inväntar lagerkontroll | 2026-11-14 |
| Länsstyrelsen – offentliga diarier och ärendehandlingar | lansstyrelsen.public_diary | Delvis verifierad | Pilot | Delvis historik | Villkorad per handling/post | Inväntar dokumentgranskning | 2026-11-16 |
| Lantmäteriet – Ortnamn Nedladdning, vektor | lantmateriet.ortnamn | Verifierad | Privat Luleå-testindex; search-ortnamn ACTIVE i test, E2E återstår | Ingen | Verifierad med källhänvisning | Villkorad av attribution/källomfattning | 2026-12-01 |
| SLU Torvkarta 1.0 – klassad och kontinuerlig | slu.peat_map.v1 | Verifierad | Pilot | Endast metadataserie | Verifierad med källhänvisning | Villkorad av attribution/källomfattning | 2026-11-14 |
| Skogliga grunddata – Ståndortsindex SIS (gran och tall) | skogsstyrelsen.standortsindex_sis | Delvis verifierad | Metadatabevakning behöver repareras | Ej verifierad | Villkorad | Inväntar produktbeskrivning | 2026-11-26 |
| Trafikverket – öppna data | trafikverket.open_data | Ej verifierad | Inte startad | Ej verifierad | Villkorad per produkt | Inväntar produktbedömning | 2026-11-14 |
| Lantmäteriet – Fastighetsindelning Direkt (OAPIF) | lantmateriet.fastighetsindelning_direkt | Teknisk probe | Inte startad | Ingen | Inväntar produktvillkor | Inväntar skriftligt/beställt scope | 2026-11-14 |
| Nationella Viltolycksrådet – historiska och löpande viltolyckor | nvr.wildlife_collisions | Auktoriserad åtkomst använd | 30-dagars dagligt test | Delvis historiskt arkiv | Villkorad | Villkorad | 2026-11-29 |
| Länsstyrelsernas Älgdata – avskjutning per älgförvaltningsområde | lansstyrelsen.elk_harvest_statistics | Verifierad | Pilot | Delvis historik | Verifierad med källhänvisning | Villkorad av attribution/källomfattning | 2026-11-25 |
| Länsstyrelserna – nationella älgförvaltningsområden (JaktAdm) | lansstyrelsen.elk_afo_boundaries | Verifierad | Inte startad | Ingen | Villkorad av attribution/källomfattning | Villkorad av attribution/källomfattning | 2026-11-16 |
| Trafikverket – Miljöwebb Landskap | trafikverket.miljoweb_landskap | Delvis verifierad | Pilot | Delvis historik | Villkorad per produkt | Inväntar produktbedömning | 2026-11-14 |
| Trafikverket – NVDB Viltolyckor | trafikverket.nvdb.wildlife_collision_frequency | Delvis verifierad | Pilot | Delvis historik | Villkorad per produkt | Inväntar produktbedömning | 2026-11-14 |
| Trafikverket – NVDB vägnät och Lastkajen | trafikverket.nvdb.road_network_lastkajen | Delvis verifierad | Endast baslinje | Ej verifierad | Villkorad per produkt | Inväntar produktbedömning | 2026-11-14 |
| Viltdata.se – nationell avskjutningsstatistik | viltdata.kill_statistics | Verifierad | Pilot | Ej verifierad | Okänd | Ej bedömd | 2026-11-18 |
| Länsstyrelserna – eldningsförbud i skog och mark (EXT) | lansstyrelsen.fire_ban | Ej verifierad | Inte startad | Ingen | Okänd | Ej bedömd | 2026-11-24 |
| Polismyndigheten – officiellt API över polisens händelser | polisen.events_official_api | Verifierad | Pilot | Ej verifierad | Villkorad | Inväntar produktbedömning | 2026-11-28 |
| SLU Artdatabanken – artobservationsdata (SOS/Nature data) | slu.species_observations | Delvis verifierad – Nature data datasetkatalog HTTP 200 (31 poster) | Inte startad | Ingen | Villkorad | Ej bedömd | 2026-12-01 |

## Nästa åtgärd

- **SLU Artdatabanken – Nature data:** Fortsätt paginering av datasetkatalogen (31 poster rapporterade; tre sidor à 5 hämtade med HTTP 200), därefter dokumentera rättighets-/licensmetadata per dataset och undersök events-/occurrences-operationerna. Ingen import, snapshot eller kundvisning är startad.

- **Skogsstyrelsen – avverkningsanmälningar:** Verifiera komplett paginering och minst två kompletta jämförbara körningar; skilj nya anmälningar från äldre baslinje och bortfall.
- **Skogsstyrelsen – Samråd point, line and area layers:** Verifiera fullständighet separat för punkt-, linje- och polygonlagren och fortsätt bevara dagliga snapshots.
- **Länsstyrelsen – offentliga diarier och ärendehandlingar:** Upprepa en avgränsad, manuell månadskörning för att verifiera reproducerbarhet; dokumentera läns-/frasomfattning och utred Länsstyrelsens tekniska begränsningar innan återkommande drift. Granska dokument/bilagor separat från metadata.
- **Lantmäteriet – Ortnamn Nedladdning, vektor:** Nationella indexet har byggts lokalt (290 gzip-partitioner, 990 073 poster, cirka 14,18 MB komprimerad data). Luleå-testversionen `20261130-lulea-test` finns i privat Supabase Storage och readback/hash/6 239 poster har verifierats. `search-ortnamn` är deployad i `skogskoll-test` som ACTIVE version 1 med `verify_jwt=true`. Giltig JWT, privat Storage-read, CORS från tillåten origin, verklig sökrespons och feltester återstår; kund-UI är inte anslutet. Behåll indexet privat och STAC-credentials server-side.
- **SLU Torvkarta 1.0 – klassad och kontinuerlig:** Fortsätt versions-/metadatasnapshots; spara SLU:s skriftliga besked och kontrollera den nya produktens licens vid publicering.
- **Skogliga grunddata – Ståndortsindex SIS (gran och tall):** Verifiera en schemalagd körning av poll-skogsstyrelsen-scan-metadata.yml efter POST-, felhanterings- och PR-publiceringsfixarna; ingen post-fix-schemakörning har identifierats i Actions-historiken efter 2026-11-15. Verifiera separat geodata-timeline-schemat 2026-11-30 04:23 UTC. Granska SIS-produktbeskrivningens licens-/erkännandesektion innan slutlig kommersiell bedömning.
- **Trafikverket – öppna data:** Använd de tre separata produktposterna nedan för faktisk åtkomst, snapshotstatus, historik och rättighetsbedömning; uppdatera denna post endast om Trafikverket inför en ny gemensam produkt eller tjänst.
- **Lantmäteriet – Fastighetsindelning Direkt (OAPIF):** Hämta och granska beslut/villkor för ärendena LM2026/171963 och LM2026/171968; verifiera kundvisning, lagring, historik och kommersiell användning.
- **Nationella Viltolycksrådet – historiska och löpande viltolyckor:** Fortsätt det avtalade 30-dagarstestet 2026-11-11–2026-12-10 utan att ändra produktionsimporten. I daily-observation/runs finns 10 sammanhängande arkiverade körningar 2026-11-20–29; kontrollera om körningar 2026-11-11–19 finns i annan arkivplats. DjurID 793921 (OlycksID 377670) finns 2026-11-20–22 men saknas i båda exporterna 2026-11-23–29; granska orsaken och behåll frånvaro som diagnostik, inte borttagning. Den dagliga deltafilen jämför bara mot föregående körning och visar därför inte fortsatt frånvaro efter första dagen. Rådata får inte publiceras utan separat publiceringskontroll.
- **Länsstyrelsernas Älgdata – avskjutning per älgförvaltningsområde:** Continue immutable national snapshots in alg-grasmyr, link exact Actions run IDs for later complete batches in PM-027, and validate future comparable batches. Keep the row-level audit read-only; assess exact product scope and attribution before any Skog/Skogskoll integration.
- **Länsstyrelserna – nationella älgförvaltningsområden (JaktAdm):** Retrieve the exact geodata metadata record when available and check for layer-specific restrictions; keep Länsstyrelsen attribution and do not offer raw geometry downloads.
- **Trafikverket – Miljöwebb Landskap:** Verifiera vilka lager som ingår i Gräsmyr-piloten, kontrollera antal/geografisk täckning och spara senaste två kompletta snapshots med manifest och kontrollsummor.
- **Trafikverket – NVDB Viltolyckor:** Verifiera produktens exakta definition, referensperiod, geografiska täckning och uppdateringsdatum; spara jämförbara snapshots och dokumentera om värdena är frekvenser, antal eller klassningar.
- **Trafikverket – NVDB vägnät och Lastkajen:** Dokumentera vilken NVDB-produktversion som finns lokalt, kontrollera Lastkajens beställnings- och licensvillkor och bygg ett versionsstyrt uppdateringsflöde innan vägnätsförändringar används i kundhistorik.
- **Viltdata.se – nationell avskjutningsstatistik:** Fortsätt manuella kompletta snapshots med tidsbegränsad GitHub Actions-artifact. Invänta skriftligt besked om historisk lagring/arkivering av exakt avskjutningsstatistikprodukt och avsedda användningar. Azure-region är verifierad som swedencentral; GitHub OIDC-identiteten har Storage Blob Data Contributor på Storage Account-scope. Efter dokumenterat rättighetsbesked: besluta om arkivering och eventuell separat least-privilege-identitet, kör därefter upload, audit och restore live. Ingen schemaläggning eller kundvisning före separat bedömning.
- **Länsstyrelserna – eldningsförbud i skog och mark (EXT):** Kör den manuella metadata-only-inspektionen, verifiera lager, fält, täckning, objektidentitet och tjänstegränser. Planera separat beslut om första baslinje och schemaläggning tidigast 2027-01-24.
- **Polismyndigheten – officiellt API över polisens händelser:** Continue the 30-day parallel source evaluation from first verified immutable snapshot 2026-11-28 (run 46134508242; 500 records, 43 Norrbotten). Target at least 25 successful daily snapshots; compare content and operational quality without merging source history.

## Tolkning och begränsningar

- En tekniskt fungerande endpoint/probe visar inte att hela datamängden har hämtats.
- En snapshotserie är inte automatiskt en komplett eller jämförbar historisk tidsserie.
- partial, failed eller annan ofullständig insamling får inte användas för att dra slutsatser om att objekt har försvunnit.
- Kommersiell användning, historisk lagring, bearbetning, kundvisning och vidare distribution ska bedömas separat.
- Statusen approved för kundvisning måste ha konkret produkt-/lagerunderlag och dokumenterad evidens.
- Den här rapporten läser endast registret; den startar inga insamlingsflöden och ändrar inte källstatus.

## Källor och förvaltning

- Huvuddokumentation: [SKOGSKOLL_DATA_OVERVIEW.md](SKOGSKOLL_DATA_OVERVIEW.md)
- Rättighetsbedömning: [open-data-and-commercial-use.md](open-data-and-commercial-use.md)
- Källregister: [sources.yml](../data-platform/config/sources.yml)
- Validering: [validate_source_registry.py](../data-platform/scripts/validate_source_registry.py)
- Rapportgenerator: [build_source_status_report.py](../data-platform/scripts/build_source_status_report.py)

Generera lokalt med:

    python -m pip install PyYAML==6.0.2
    python data-platform/scripts/build_source_status_report.py --write

Kontrollera att rapporten är aktuell med:

    python data-platform/scripts/build_source_status_report.py --check


## 2026-12-01 – Lantmäteriet Ortnamn: Edge Function deployad i testprojekt

`search-ortnamn` är nu deployad i Supabase-projektet `skogskoll-test` (ref `jdfekakdxmltaccslrkp`), version 1, status `ACTIVE`, med JWT-verifiering aktiverad (`verify_jwt=true`). Efter deployment hämtades funktionen tillbaka och entrypoint, handler och delad sökmodul verifierades mot GitHub main.

Detta är en teknisk testmiljödeployment, inte en kundlansering. Live-anrop med giltig användarsession, privat Storage-read, verklig sökrespons, CORS från tillåten origin och feltester återstår. CORS-allowlist är ännu inte konfigurerad/verifierad och kund-UI är fortsatt frånkopplat. Källans kommersiella villkor/attribution är bedömda för denna exakta produkt; kundvisning kräver fortfarande en separat produktmässig kontroll av användningsflöde och korrekt attribution.


## 2026-12-02 – Skogsstyrelsen nationell ObjectID-probe: implementation mergad

PR [#912](https://github.com/dahlinrobert-lgtm/Skog/pull/912) är mergad i main (merge commit `431681591639b6e56be359512e42ee7a375ebb4b`). Den read-only-proben omfattar utförda avverkningar samt Samråd punkt-, linje- och polygonlager. Den frågar endast efter ObjectID med `returnIdsOnly=true` och `returnGeometry=false` och sparar aggregerad diagnostik, inte råa ID-listor eller geometrier.

Tester passerade efter korrigering av en testfixtur: probe-workflow PR-run [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46953091951) och full testsvit [#722](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46953091956). PR-run #2 hoppade över liveinventering och artifact-upload eftersom den utlöstes av pull request. Den manuella liveinventeringen genomfördes senare i run #3; se nedanstående resultat. Kommersiell status och kundvisning ändras inte av denna tekniska implementation.

Nästa steg är en avgränsad read-only batchhämtning för utförda avverkningar med exakt reconciliation mellan begärda och returnerade ID per batch. Ofullständiga batchar ska ge `partial/failed`; de får inte ersätta kompletta data eller tolkas som borttagning. Samrådslager hanteras separat.


## 2026-12-02 – Skogsstyrelsen: nationell ObjectID-inventering verifierad

Manuell read-only-probe [run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46956578670) avslutades `success` med `status=complete`, fyra kompletta lagerresultat, `failures={}` och noll dubbletter. Resultaten den 2026-12-02:

| Lager | Antal ObjectID | Unika | Dubbletter |
|---|---:|---:|---:|
| Utförda avverkningar | 1 385 484 | 1 385 484 | 0 |
| Samråd punkt | 89 | 89 | 0 |
| Samråd linje | 17 626 | 17 626 | 0 |
| Samråd polygon | 5 899 | 5 899 | 0 |

Proben använder `returnIdsOnly=true` och `returnGeometry=false`; artifacten innehåller aggregerade antal, ID-intervall och hash av sorterade ID. Den innehåller inte råa ID-listor eller geometrier. Detta är teknisk åtkomst/inventering, inte verifierad batchhämtning av geometrier och inte ett beslut om kommersiell användning eller kundvisning. Källans rättighetsstatus ändras inte av körningen.

Nästa steg är en separat begränsad batchhämtning med exakt ID-reconciliation för utförda avverkningar. Ofullständiga batchar ska ge `partial/failed` och får inte publiceras eller tolkas som saknade källobjekt.


## 2026-12-04 – Lantmäteriet: nationell importdesign under granskning

- Nationell strukturell inventering: 290 kommuner, 2 030 lagerposter, sju lager per kommun, enhetliga fält/datatyper och EPSG:3006 i de sex spatiala lagren. ZIP CRC/GeoPackage-läsbarhet 290/290 godkänd enligt användarens valideringsrapport.
- Designförslag finns i [LANTMATERIET_FASTIGHETSINDELNING_IMPORT_DESIGN.md](LANTMATERIET_FASTIGHETSINDELNING_IMPORT_DESIGN.md). Det är ännu inte en implementation eller ett produktionsgodkännande.
- Rekommenderad källuppdatering är kommunvis och ändringsstyrd via STAC; 10-procentsrotation av fastigheter är inte säker som uppdateringsmekanism. Validera hela kommunpaketet och publicera atomiskt; behåll senast godkända version vid fel.
- Ingen connector, Azure-write, Supabase-tabell eller kundpublicering är aktiverad. Permanent retention, GDPR och bolagsövertagande kvarstår som separata frågor.

## 2026-12-04 – Lantmäteriet: nationell release-referensmodell (PR-branch)

- PR-branch innehåller `scripts/lantmateriet_national_release.py` och nio syntetiska regressionstester.
- Modellen kräver aktiv komplett kommunversion för varje kod i explicit förväntad kommunlista. Den registrerar källinventeringens SHA-256 och hash av den sorterade kommunlistan i nationellt manifest.
- Saknad kommun, ogiltig/dubbel kommunkod, partial kommunversion och release-ID-konflikt ska stoppa. Active nationell pekare byts sist; föregående release bevaras vid pekarfel.
- Modellen är lokal filesystem-prototyp med metadata-only manifest; den är inte Azure-/Supabase-adapter och lagrar ingen fastighets-payload.
- Nio syntetiska tester passerade lokalt. PR-CI återstår.
- PR #957 är en separat öppen dokumentations-PR för den nationella logiska datamodellen.


## 2026-12-04 – Lantmäteriet: nationell pilot verifierad och release-prototyp tillagd

- Exakt main-validator och schemafixture verifierades byte-identiskt före körning. Luleå 2580 och Boden 2582 passerade read-only: 7/7 lager, SQLite integrity `ok`, 208 930 respektive 113 839 lagerposter, outrett 713/713 respektive 501/501, noll orphan och noll orelaterade nullreferenspolygoner.
- Exakt main-version av kommunvis metadata-publiceringsmodell kördes i isolerad torrkörning. Readback fungerade; partial avvisades; syntetiskt pekarfel bevarade tidigare aktiv kommunversion.
- PR #958 innehåller nationell release-prototyp med nio syntetiska tester. Den binder en nationell manifestversion till en komplett lista av kommunversioner och källinventeringshash. Lokala tester passerar; GitHub PR-CI är ännu inte verifierad.
- PR #957 innehåller separat nationell logisk datamodell och är fortfarande öppen.
- Begränsning: ingen geometri-validitet i repository-validatorn; ingen import/payload, Azure-write, Supabase-publicering, retention eller kundvisning.


## 2026-12-04 – Lantmäteriet: nationell 290-kommuners kompletthetsgrind

- Lagerinventeringen innehåller 2 030 rader, 290 unika kommunkoder och exakt sju lager per kommun. Filens SHA-256: `6648820c7463d194ace63f9a4d15ad2d836d83f1a2e464f6854d3ff886b9000e`.
- Den nationella release-prototypen testades med hela 290-kodslistan men bara två aktiva pilotkommuner. Publiceringen stoppades vid saknad kommun 0114 och ingen nationell active-pekare skapades.
- Resultatet visar att prototypen inte publicerar en ofullständig nationell täckning. Det är inte en nationell release; 288 kommunversioner återstår i testunderlaget.


**Viktig avgränsning för inventeringshashen:** SHA-256 ovan avser den tillgängliga härledda lagerinventeringen `gpkg_layer_inventory.csv`, inte ett separat verifierat rått STAC-manifest. Innan en produktionsrelease används måste den förväntade kommunkodslistan och dess fingerprint jämföras mot den aktuella auktoritativa STAC-inventeringen.


---

## 2026-12-05 – Lantmäteriet: design för 27-gruppers kommunrotation

- Nytt designförslag i `docs/LANTMATERIET_27_GROUP_ROTATION_DESIGN.md`: 290 kommuner delas i 27 fasta grupper, 20 grupper med 11 kommuner och 7 grupper med 10 kommuner.
- Grupp N planeras att uppdateras dag N varje kalendermånad (dag 1–27). Dag 28–31 är reservfönster. Detta är en kalenderrotation, inte ett exakt 27-dagarsintervall; faktisk datålder ska mätas per kommun.
- Gruppfördelning ska vara deterministisk och balanseras efter paketstorlek från auktoritativ STAC-inventering. En versionshanterad gruppmanifestfil ska bära källinventeringens SHA-256 och algoritmversion.
- Uppdatering kräver fullständig kommunvalidering, isolerad ny version och fail-closed nationell release. Föregående godkänd version får inte gallras före godkänd publicering. Rekommenderad initial felpolicy är att hålla tillbaka hela gruppen om en kommun misslyckas.
- Gallring måste omfatta ZIP/GPKG, staging, tidigare PostGIS-versioner, blobversioner/snapshots samt databasbackup, PITR/WAL och repliker. En ZIP-radering innebär inte att alla kopior är gallrade.
- Rättighetsgrinden kvarstår: tillåten lagring av aktiv PostGIS-data, staging/överlappning och backupretention måste klargöras med Lantmäteriet/juridisk bedömning. LM2026/171968 ger inte uttryckligt stöd för obegränsad rådatahistorik. Ingen Azure-write, databasimport, schemaläggning eller automatisk gallring aktiveras av designen.
- Nästa steg: skapa och simulera ett deterministiskt gruppmanifest från 290-kommuninventeringen, komplettera med uppmätt feature count/importbelastning när tillgängligt och utreda rättighetsfrågorna före produktionsimplementation.

---

## 2026-12-05 – Lantmäteriet: faktiskt 27-gruppsmanifest framtaget

- Manifest: data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv. Det innehåller samtliga 290 kommunkoder exakt en gång, gruppnummer, planerad kalenderdag och ZIP-storlek.
- Källor i OneDrive-mappen Skogskoll/lantmateriet: lantmateriet_national_stac_inventory.csv SHA-256 c4fa5c9adae9a3d2a59908873e9e4645047a89b6e05c47a414e5402b2555c2c3; download_manifest.csv SHA-256 dacb1dce01637ec39452ea4f58cb457fb28c2447e701a7540e081ec17545f4a8.
- Källavstämning före gruppering: 290/290 unika kommunkoder i båda filerna, identiska kodmängder, samtliga status downloaded, förväntad storlek = faktisk storlek = STAC-storlek för samtliga. Total ZIP-storlek 4 077 550 214 byte.
- Deterministisk algoritm lpt-two-stage-capacity-10-then-11-v1: sortera fallande ZIP-storlek (kommunkod stigande vid lika storlek), fördela de 270 största paketen till 27 grupper med max 10 kommuner via lägst aktuell bytesumma, därefter de återstående 20 paketen till de lättaste grupperna med max 11. Gruppnummer bryter lika lägen.
- Fördelning: 7 grupper med 10 kommuner och 20 grupper med 11. Gruppsummeringar: min 148 219 775 byte, max 156 559 992 byte, medel 151 020 378 byte. Max-min är 8 340 217 byte (5,5226 % av medelvärdet); populationsstandardavvikelse 1,0295 % av medelvärdet.
- ZIP-SHA-256 har inte räknats om i detta steg. SHA-värdena i download_manifest är registrerade manifestvärden. Gruppfilen innehåller endast kommunkod och ZIP-storlek; ursprungligt download_manifest är fortsatt källan för SHA-värden och lokala filreferenser.
- Belastningsbalansen är endast en ZIP-byte-proxy. Feature count, extraherad GPKG-storlek, PostGIS-indexstorlek och faktisk importtid är inte uppmätta per grupp.
- Planeringsunderlag endast: ingen Azure-write, databasimport, kundpublicering, schemaläggning eller gallring har aktiverats. Rättighets-/GDPR-/retentiongrindarna kvarstår.

**Nästa steg:** genomför en read-only granskning av gruppmanifestet och komplettera därefter belastningsmodellen med verifierade feature counts/importmätningar när de finns. Produktionsaktivering kräver separat rättighetsbesked och tekniskt godkännande.


## 2026-12-05 – Lantmäteriet: tio nya kommunpaket validerade read-only

- Användarens uppladdade transportarkiv innehöll de tio nya urvalspaketen 0114, 0187, 0480, 0584, 1284, 1421, 1473, 1480, 2080 och 2380. Arkivet var 195 483 738 byte, SHA-256 3B1C96BB706D093088234F7E44D4043AFF3315B36B5887C9F655863E56339AFC.
- Exakt validatorfil från aktuell main och schemafixture v1 kördes read-only mot samtliga tio paket. 10/10 gav status complete; samtliga ZIP-storlekar och SHA-256 matchade urvalsmanifestet.
- Samtliga tio klarade ZIP CRC, exakt en GPKG-medlem i arkivroten, SQLite integrity ok, sju lager, schema-/kolumnkontroller, geometri-/SRS-metadata och fullständig outrett-relation.
- Summerat: 1 594 141 rader i sju lager, 527 937 536 byte okomprimerade GeoPackage-data och 3 418 outrett-informationsrader. Per-kommunresultat och lagerfördelning finns i docs/LANTMATERIET_STRATIFIED_SAMPLE_VALIDATION_2026-12-05.md.
- En separat identitetskontroll hittade ett fåtal grannkommunkoder i vissa gränsnära lager: 0480 (0461, 0488), 0584 (0586), 1473 (1472), 2080 (2029, 2082) och 2380 (2326). Detta är en uppföljningsfråga om leverans-/gränssemantik, inte klassificerat som fel. Strikt kommunidentitet ska inte införas innan detta klarlagts.
- Begränsning: validatorn kontrollerar inte geometri-validitet/topologi. PostGIS-indexstorlek och importtid är inte mätta. Pilot 2580/2582 kördes inte om i denna session; de är sedan tidigare dokumenterade som validerade med samma main-validator.
- Ingen import, Azure-write, publicering, retention, gallring, schemaläggning eller kundvisning genomfördes. Rättighetsgrindarna kvarstår.

**Nästa steg:** utred grannkommunkoderna i gränsnära lager, därefter separat geometri-/topologikontroll och kontrollerad mätning av faktisk importbelastning. Fortsätt sedan mot samtliga 290 paket.


## 2026-12-05 – Lantmäteriet: 21-pakets cross-package-identitetsaudit reproducerad

En read-only-körning på användarens Windows-dator avslutades `complete` mot GitHub `main`, commit `284278c4031ff96e6755450ec509d46d7f5b5e68`. Runtime: Python 3.12.10, Shapely 2.2.0, NumPy 2.3.5. Fem Git blob-SHA-värden verifierades mot aktuell main och 21/21 ZIP-paket matchade download_manifest med avseende på byte och SHA-256.

| Lager | Delade identiteter | Paketparjämförelser | Geometriutfall |
|---|---:|---:|---|
| `granspunkt` | 512 | 514 | 514 exakt lika och skärande |
| `registerenhetsomradesgrans` | 2 419 | 2 419 | Samtliga exakt lika |
| `traktyta` | 30 | 30 | Samtliga olika och disjoint |
| `registerenhetsomradeslinje` | 0 | 0 | Inga delade identiteter |
| `registerenhetsomradespunkt` | 0 | 0 | Inga delade identiteter |
| `registerenhetsomradesyta` | 0 | 0 | Inga delade identiteter |

Att `granspunkt` har 512 identiteter men 514 jämförelser beror på att en identitet förekommer i tre paket och därmed ger tre paketpar. Körningen ändrade inga källfeatures, utförde ingen deduplicering och gjorde ingen import/publicering. Resultaten är identitets-/geometridiagnostik för dessa 21 paket, inte en nationell semantisk validering. Identitet ensam får inte användas som dedupliceringsnyckel; alla källobservationer och proveniens ska bevaras.

Denna körning undanröjer den tidigare reproducerbarhetsbegränsningen för just cross-package-auditen: exakt main-kod och angivna runtime-versioner har verifierats. Den innebär inte att full geometri-/topologikvalitet eller kommersiella rättigheter är verifierade. Nästa steg är ett större stratifierat read-only-urval och separat utredning av gränssemantik.


## 2026-12-05 – Lantmäteriet: planerat 50-paketsurval

- En separat branch innehåller ett deterministiskt urvalsmanifest med 50 unika kommunkoder: 21 tidigare granskade och 29 nytillkomna.
- Urvalet täcker 21 tvåsiffriga kommunkodsprefix och 24 rotationsgrupper. Storleksstratifieringen bygger på ZIP-byte från det befintliga rotationsmanifestet.
- Kodprefix används endast som regional spridningsproxy. Inga nya grannrelationer är verifierade; nationell adjacensgeometri saknas i urvalsunderlaget.
- Detta är en plan, inte validerade 50 paket. SHA-256, storlek och lokal filstatus måste verifieras mot aktuellt download_manifest före audit. Ingen datahämtning eller produktionsåtgärd ingår.


## 2026-12-05 – Lantmäteriet: attributsemantisk audit förberedd

En standardbiblioteksbaserad, read-only audit för `registerenhetsomradesyta`, `registerenhetsomradespunkt` och `registerenhetsomradeslinje` har lagts till på separat utvecklingsbranch. Den jämför exakta källvärden för `etikett` mot separata komponentfält och inventerar referens-/identitetsgrupper utan att parsa, normalisera eller deduplicera. Detta är ännu inte en körning mot verkliga GeoPackage-data. OneDrive-listning hittade Luleåpaketet i `validation-sample`, men filhämtningen returnerade 403 (`Database Is Read Only`); dataanalysen återstår. Se `docs/LANTMATERIET_ATTRIBUTE_SEMANTICS_AUDIT.md` i utvecklingsbranchen.


## 2026-12-05 – Lantmäteriet 2026.12: attributsemantik KN2580

KN2580 ZIP har hämtats read-only via Microsoft Graph och verifierats mot `download_manifest.csv` (28 033 470 byte; SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`). Attributaudit av yta/punkt/linje omfattade 35 802 features och 26 405 unika registerreferenser. 267 referenser förekommer i flera lager; 0 objektidentiteter återkommer mellan lager. 101 referenser har flera objekttyper. 26 405 kombinationer av kommunkod/trakt/block/enhet motsvarade 26 405 referenser i just KN2580 utan kollision; detta är inte en nationell garanti. 10 ytrader har `samjelittera` A/B. 713 outrett-polygoner har komplett lokal informationsrelation. Inga geometrier lästes eller ändrades. Se `docs/LANTMATERIET_KN2580_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md`. Nästa steg är jämförelse mot de 17 tidigare granskade kommunpaketen.


## 2026-12-05 – Lantmäteriet 2026.12: 17-pakets attributsemantik

Read-only-attributaudit har genomförts för 17 kommunpaket. Samtliga ZIP-storlekar och SHA-256 matchade download_manifest. 309 038 features granskades; 246 344 unika registerreferenser identifierades. Basfältkombinationen `kommunkod/trakt/block/enhet` hade 0 kollisioner mot olika registerreferenser i urvalet; 110 referenser förekom i flera paket och ska behålla all proveniens. Fyra etiketter hade suffix som inte motsvarade `omradesnummer`; `samjelittera` förekom som A/B/C/S/K. Outrett-relationerna var kompletta för 5 266 rader. Se `docs/LANTMATERIET_17_PACKAGE_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md`. Detta är urvalsresultat, inte nationell garanti. Nästa steg är read-only resolverpilot, inte kundpublicering.


## 2026-12-05 – Lantmäteriet: attributsemantik PR #988 mergad

PR #988 är mergad till main (merge commit `95a8ed1a7a549c0dcb981c20810a2f75f6ac51ab`). PR-headens sex GitHub check runs verifierades som `completed/success`. Merge innehåller read-only-attributaudit för enskilt paket och manifestverifierad batch, syntetiska tester och CI-integration samt rapporter för KN2580 och 17 kommunpaket. 17-paketsresultatet omfattar 309 038 features och 246 344 unika registerreferenser; inga kollisioner hittades för kandidatkombinationen `kommunkod/trakt/block/enhet` inom urvalet. Detta är inte en nationell unikhetsgaranti. Nästa steg är en read-only resolverpilot med flera kandidater/representationer och explicit val vid tvetydighet. Ingen import, Azure-write, kundpublicering eller rättighetsaktivering har genomförts.


## 2026-12-05 – Lantmäteriet 2026.12: read-only fastighetsresolverpilot

En read-only resolverpilot har lagts till i scripts/resolve_lantmateriet_property.py. Kandidater genereras med exakt kommunkod/trakt/block/enhet, varefter registerenhetsreferens expanderas till samtliga representationer i yta-, punkt- och linjelagren. Proveniens (paket, arkivhash, lager, FID), exakta etiketter och objekttyper bevaras. Flera referenser eller flera basfältssignaturer ger tvetydighet; explicit referensval är möjligt men tar inte bort övriga kandidater. Nullreferensfeatures redovisas separat.

Faktisk read-only-testning mot samma 17 paket som attributsemantikrapporten: 17/17 manifeststorlek/SHA-256, ZIP CRC och exakt ett GeoPackage verifierades. 0114/SKÄLBY/1/430 gav en kandidat och en representation; 0114/ANTUNA/2/1 gav en kandidat och två representationer. Sex syntetiska tester passerade lokalt; PR-CI återstår. Detta är inte en nationell parser eller unikhetsgaranti. Ingen geometri, import, Azure-write, grannrelation eller kundpublicering har utförts. Kommersiell rättighetsgrind kvarstår.


## 2026-12-05 – Lantmäteriet: read-only fastighetsresolver PR #990 mergad

PR #990 är mergad i commit 4ed067acad9010a2adb9db690b134f9273c97e54. PR-headens tre CI-checks är verifierade completed/success: Lantmäteriets GeoPackage-tester, Snapshot storage tests och Skogskolls customer UI tests. Resolvern (scripts/resolve_lantmateriet_property.py) har sex syntetiska tester och har körts read-only mot 17 manifestverifierade kommunpaket. Den returnerar samtliga representationer per registerenhetsreferens med paket-/arkivhash-/lager-/FID-proveniens och bevarar tvetydiga kandidater. Inga features slås samman/dedupliceras. Ingen geometri, import, Azure-write, kundpublicering eller kommersiell aktivering. Nästa steg är en read-only API-prototyp för listor av fastighetsbeteckningar, med explicit ambiguity status och oförändrade rättighetsgrindar.


## 2026-12-06 – korrigering: Lantmäteriet-containern är inte skapad

Den tidigare formuleringen att containern redan är provisionerad var felaktig. Den auktoritativa portalinventeringen i `docs/LANTMATERIET_AZURE_CONTAINER_INVENTORY_2026-12-06.md` visar nio containrar och ingen `lantmateriet-fastighetsdata`. Även `docs/LANTMATERIET_AZURE_CONTAINER_DESIGN_2026-12-06.md` anger uttryckligen att containern är föreslagen och inte skapad.

Följaktligen är custom-rollen i `azure/roles/lantmateriet-blob-writer-role.json` endast en rollspecifikation. Den får inte tilldelas innan containern har skapats som en separat, uttryckligen godkänd infrastrukturåtgärd. Importworkflow ska inte skapa containern och ska fail-closed om den saknas. Ingen Azure-resurs eller RBAC-tilldelning ändras genom denna dokumentationskorrigering.


## 2026-12-06 – Lantmäteriet create-only Blob-importadapter (lokal referensimplementation)

Ny adapter i `scripts/lantmateriet_azure_blob_import.py` tar emot en redan validerad leveranskatalog och en injicerad Blob-containerklient. Den skapar ingen Azure-anslutning och innehåller ingen credential-hantering. Den kräver komplett manifest, matchande leverans-ID, exakt fillista, storlek och SHA-256; laddar upp paket med `overwrite=False`; accepterar 409/412 endast när befintlig metadata och nedladdat innehåll matchar; och skriver leveransmanifest sist. Den har ingen container-listning, container creation, delete eller overwrite-fallback.

Syntetiska tester finns i `tests/test_lantmateriet_azure_blob_import.py` och har kopplats till `.github/workflows/lantmateriet-gpkg-tests.yml`. Testerna körs i CI efter PR-merge/push enligt workflow-trigger. Ingen körning mot Azure är utförd. Modulen är inte produktionsansluten.

**Nästa steg:** granska CI-resultatet; därefter verifiera adapteranrop mot installerad Azure SDK-version med en isolerad testresurs först efter separat godkännande. Containern `lantmateriet-fastighetsdata` är fortfarande inte skapad. Ingen Azure-resurs, roll, RBAC-tilldelning, OIDC-credential, GitHub secret eller befintlig produktionsworkflow ändras i denna implementation.


## 2026-12-06 – Länsstyrelsen diary: bounded retry for transient pager HTTP 5xx (PR validation pending)

Workflow run #155 failed during the query `vattenverksamhet` for Länsstyrelsen i Skåne län. The screenshot supplied for the run shows that the ASP.NET WebForms pager postback for `Page$3` returned an HTTP 500 response (`text/html`), while the visible result-grid signature did not change. The workflow had extracted 92 rows before the failed transition; the source-reported total was unavailable. The query correctly failed closed and did not publish its partial result.

A proposed correction on branch `fix/lansstyrelsen-diary-retry-transient-pager-5xx`:
- Classifies only HTTP 500, 502, 503 and 504 as retryable upstream server failures.
- Captures a bounded response-body excerpt alongside the pager response status for diagnostics.
- Restarts the complete county/search-term query on a fresh page, at most three attempts total, with a short increasing delay.
- Keeps all existing pagination and source-total reconciliation checks. A query is returned only after full pagination and reconciliation; partial rows from a failed attempt are discarded.
- Does not retry client errors, missing totals, pagination loops or other validation failures.

The branch includes unit coverage for retryable versus non-retryable status codes. GitHub Actions CI and a live rerun remain pending; this is not yet verified as a successful production fix. No existing diary history was modified by this change.


## 2026-12-06 – Länsstyrelsen diary: retry-fix live-verifierad och historikarkiv uppdaterat

PR #1015 (retry vid transient pager HTTP 5xx) är mergad. Den tidigare anteckningen om att liveverifiering återstod ersätts av följande verifierade utfall:

- Efter merge kördes main-workflow **Search Länsstyrelsen public diary #157** med Chromium. Samtliga steg passerade, inklusive faktisk sökning, validerad persistens, ombyggnad mot senaste main, audit och skapande/uppdatering av historik-PR.
- Körningen sökte **21 län separat** och två sökfraser: `naturvårdsbränning` och `vattenverksamhet` (42 län/fras-frågor). `completed_counties=21`, `failed_counties=[]`, `county_coverage_ok=true`, `request_ok=true`.
- Källans rapporterade total och insamlade råa resultatrader stämde: **3 348/3 348**, `total_reconciled=true`. 96 resultatsidor lästes. Skåne/`vattenverksamhet` gav 243 av 243 rader, alltså fungerade den sökning som tidigare fallerade.
- Persistensrapporten för #157: state 4 096 → 4 118 poster; 22 first-seen-händelser, 38 ändringshändelser och 3 288 observationer. Noll ogiltiga/duplicerade poster. Frånvaro i en sökning tolkades inte som borttagning.
- Separat all-county-validering **Validate Länsstyrelsen all-county diary search #72** passerade med 21/21 län, 21 lyckade frågor, 3 284 extraherade poster och full totalavstämning.
- Historik-PR **#946** är mergad och tillför 3 348 append-only eventrader. PR **#1016** är också mergad och tillför ytterligare 3 402 eventrader från en senare validerad körning. Den senare uppdaterade state 4 118 → 4 123; 5 first-seen-händelser, 2 ändringshändelser och 3 395 observationer. Båda sammanfattningarna anger noll ogiltiga/duplicerade poster och `absent_ids_interpreted_as_removed=false`.
- PR #1015, #946 och #1016 är alla mergade till main.

**Verifieringsbegränsning:** Den lyckade livekörningen bekräftar att sökningen efter ändringen fungerar i alla 21 län och att Skåne/`vattenverksamhet` nu kan läsas komplett. Loggen visar inte att ett nytt HTTP 5xx faktiskt inträffade under körningen; därför är den specifika retry-grenen (omprövning efter 500/502/503/504) inte bevisad av denna lyckade körning. Den är implementerad och omfattas av statusklassificeringstester, men framtida transientfel är det som kommer att verifiera retry-beteendet i drift.

**Nästa konkreta steg:** låt den dagliga schemalagda körningen fortsätta och kontrollera dess verkliga utfall/artifact. Behåll append-only-historiken och fail-closed-avstämningen; tolka aldrig uteblivna sökträffar som att ett ärende har försvunnit.

## 2026-12-06 – Lantmäteriet Azure Blob-adapter: SDK-kontraktstest tillagt (PR pågår)

- Efter PR #1014 har efterföljande main-körningar verifierats: Snapshot storage tests #814 och Lantmäteriet GeoPackage validation tests #63 passerade. Customer UI tests #1014 passerade. Regional forest-change monitoring #702 var fortfarande pågående vid kontrollen.
- Granskning visade att `requirements-lantmateriet-qa.txt` endast installerar NumPy och Shapely. De befintliga syntetiska adaptertesterna kördes därför utan `azure-storage-blob` och testade inte SDK:ns `ContentSettings` eller metodsignatur.
- En separat SDK-testdependency och ett offline-kontraktstest läggs till. Testet kontrollerar SDK-version, `ContentSettings` och parametrarna `overwrite`/`content_settings` på `BlobClient.upload_blob`. Det använder inga credentials, nätverksanrop eller Azure-resurser.
- CI-workflow utökas så att adapter-/test-/dependencyändringar även triggar main-push-testning.
- **Avgränsning:** detta bevisar endast lokal SDK-API-kompatibilitet. Det bevisar inte Azure Storage-serverns faktiska villkorade skrivbeteende. En isolerad Azure-testresurs får användas först efter separat uttryckligt godkännande. Containern `lantmateriet-fastighetsdata` är inte skapad; ingen Azure/RBAC/OIDC-konfiguration ändras.
- **Nästa steg:** invänta CI för SDK-kontraktstestet; därefter ta ställning till separat godkännande för en isolerad Azure-testresurs.

## CI-felsökning – PR #1018 (2026-12-06)

- Lantmäteriet GeoPackage validation #64 och Snapshot storage #817 föll på samma nya test `test_installed_azure_sdk_contract`; 70 respektive 634 tester kördes och övriga testfall passerade.
- Det konkreta felet var att testet krävde `overwrite` och `content_settings` som explicita parametrar i `BlobClient.upload_blob`. Den installerade Azure Storage Blob-SDK:n exponerar dem via `**kwargs`; metodsignaturen har `kwargs` i stället. Detta är ett felaktigt antagande i kontraktstestet, inte belägg för fel i adapterns upload-anrop.
- Testet korrigeras till att verifiera SDK-typ och content type för `ContentSettings`, samt att upload-metoden erbjuder `**kwargs` för dess SDK-stödda upload options. Faktisk upload mot Azure är fortfarande inte testad.
- Customer UI tests #1019 passerade. Denna notering skrevs före merge; PR #1018 mergades senare 2026-12-06 13:57:30 UTC (merge commit `2b0c12b0ab735448ce4e70302d7cfa4c30baf95c`) och dess post-merge-checks verifierades gröna.

## 2026-12-06 – Lantmäteriet: Azure SDK-kontrakt verifierat; STAC-discoveryadapter påbörjad

- PR #1018 är mergad (merge commit `2b0c12b0ab735448ce4e70302d7cfa4c30baf95c`). Post-merge-checks: Lantmäteriet GeoPackage validation #67, Snapshot storage #820 och Customer UI #1022 completed/success.
- Offline-testet verifierar Azure SDK:s ContentSettings och upload_blob-API. Det använder inga credentials eller nätverksanrop och bevisar inte serverns villkorade create-only-beteende.
- En separat read-only STAC-discoveryadapter utvecklas. Den ska följa alla collection-/item-sidor, stoppa vid pagination-loopar, dubbla item-ID:n, tvetydig collection och ofullständiga svar. Den ska bevara rå item-/assetmetadata och inte dra slutsats om kommunidentitet eller ZIP-val innan 2026.12-schemat har verifierats med behörig åtkomst.
- Ingen verklig STAC-nedladdning, Azure-write, containerprovisionering, RBAC/OIDC-ändring eller kundpublicering har skett i detta steg.


## 2026-12-06 – Lantmäteriet: STAC-discovery mergad och CI-verifierad

- PR #1019 är mergad (merge commit `fd070f5262833afc5022df40dcfdf539cdf6bbd5`). Lantmäteriet GeoPackage validation #75, Snapshot storage #828 och Customer UI #1030 passerade efter merge.
- Lantmäteriets QA körde 78 tester med resultat `OK`; åtta av dessa är syntetiska tester för STAC-discovery.
- Read-only-adaptern följer pagination och bevarar collection-/item-/assetmetadata. Den har ännu inte körts mot autentiserad Fastighetsindelning Nedladdning 2026.12.
- En tidigare lokal pilot för andra Lantmäteriet-dataset dokumenterar HTTP Basic-auth. Detta är inte tillräckligt för att anta att autentiseringsmetod och behörighet är identiska för Fastighetsindelning Nedladdning. Verifiera det innan live discovery.
- Nästa steg: verifiera behörig autentisering, kör komplett 2026.12-discovery och dokumentera faktisk collection-/item-/assetsemantik. Jämför kommunmängden med 290-kodsbaslinjen; avvikelse ska granskas och får inte tolkas som borttagning.
- Ingen asset har laddats ned i denna fas. Ingen Azure-write, containerprovisionering, RBAC/OIDC eller kundpublicering har skett.


## 2026-12-06 – Lantmäteriet Fastighetsindelning: autentiserad STAC-åtkomst förberedd

- PR #1021 är mergad till main (merge commit `203cfa08a1cdb02333b48508658121150215fe9f`). Slutliga PR-headens två kontroller, Snapshot storage och Lantmäteriet GeoPackage validation, passerade.
- GitHub Secrets `LANTMATERIET_USERNAME` och `LANTMATERIET_PASSWORD` är enligt användarens bekräftelse skapade på repository-nivå.
- Ett manuellt workflow använder dessa secrets för HTTP Basic-auth och läser endast STAC-katalogrot och paginerad collectionmetadata. HTTPS/samma-origin kontroller, timeout och storleksgräns ingår.
- **Teknisk liveåtkomst är ännu inte verifierad för Fastighetsindelning Nedladdning 2026.12.** Workflowet behöver köras manuellt efter merge. Det ska inte hämta item-/assetmetadata, ladda ned ZIP eller skriva till Azure.
- Nästa steg efter godkänt smoke test: kör read-only STAC discovery mot exakt målcollection, inventera item-ID:n och assetmetadata och fastställ eventuell kommunnyckel/ZIP-asset först utifrån faktiskt källsvar. Jämför därefter med den dokumenterade 290-kommunbaslinjen; ofullständig paginering eller avvikelse får inte skapa falska borttagningar.
- Ingen Azure-container, RBAC-tilldelning, OIDC-konfiguration eller kundpublicering har ändrats. Containern `lantmateriet-fastighetsdata` är fortfarande inte skapad.


## 2026-12-06 – Lantmäteriet STAC smoke test: autentiserad läsning fungerar, målcollection ej identifierad

GitHub Actions-run [47660985842](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47660985842) kördes manuellt på main, commit `253c31b8968503824638d85a34cce4fe08b710a9`. Jobbet `stac-auth-smoke` checkade ut koden och exekverade klienten med båda repository secrets satta (maskerade i loggen). Inget HTTP 401/403, nätverksfel eller TLS-fel rapporterades. Klienten kunde läsa STAC-katalogroten och fullfölja collection-pagineringen; den stannade därefter med:

```text
ERROR: Expected exactly one collection titled 'Fastighetsindelning Nedladdning, vektor'; found 0
```

**Tolkning:** detta är belägg för att HTTP Basic-autentiserade metadataanrop kom tillräckligt långt för att hämta katalog- och collectionmetadata. Det är inte ett bevis på att kontot saknar produktbehörighet, och inte heller ett bevis på att exakt produktåtkomst är beviljad. Det är heller inte ett autentiseringsavslag. Den aktuella implementationens hårda titelmatchning misslyckas eftersom ingen returnerad collection har exakt den förväntade titeln.

**Avgränsning:** runnen läste endast catalog + collections. Inga items/assets, ZIP-filer eller nedladdningslänkar hämtades. Ingen Azure-anslutning eller skrivning skedde. Inga resurser, RBAC/OIDC eller secrets ändrades.

**Nästa steg:** gör en säker read-only diagnostik av collectionmetadata som redan hämtas från STAC: redovisa antal collection-sidor och totalt antal, samt en begränsad lista med collection-ID och title (utan item-/assetlänkar eller potentiellt känsliga metadata). Jämför faktisk collection-identitet med den beviljade Geotorget-produktvyn och den tidigare autentiserade Ortnamn-piloten. Fastställ om Fastighetsindelning 2026.12 saknas i den exponerade katalogmängden, har ett annat collection-ID/title, eller kräver annan produkt-/kontoaktivering. Ändra inte exakt matchning till gissad sökning och kör inte full item discovery förrän målcollectionen är identifierad och åtkomsten bekräftad.


## 2026-12-06 – Lantmäteriet STAC: collection-diagnostik tillagd

PR #1024 är mergad till main (merge commit `8649f7564c2d0e9abc1db1cc3426282f82d75078`). När den exakta målcollectionen inte hittas visar det manuella read-only-smoketestet nu:
- antal lästa collection-sidor och totalt antal collections,
- högst 100 collection-ID/title-par,
- högst 200 tecken per ID-/titelfält.

Övriga metadata och länkar skrivs inte ut. Exakt titelmatchning är oförändrad. De nya testerna täcker att endast ID/title exponeras och att outputen begränsas. Post-merge CI körs (Lantmäteriet GeoPackage validation #47661549515, Snapshot storage #47661549500, Regional monitoring #47661549484).

**Nästa steg:** kör manuellt workflowet `Lantmäteriet STAC authenticated read-only smoke test` igen på main. Analysera collection-ID/title mot Geotorgets beviljade produkt. Ingen item-/assetinventering, nedladdning eller Azure-write innan målcollectionen identifierats och åtkomsten bekräftats.


## 2026-12-06 – Lantmäteriet STAC: nästa steg efter verifierad collectionmetadata

Autentiserat smoke-test #3 ([run 47662148903](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47662148903)) passerade på main-commit `f4f364c60d98391ed972f5e53a39831f34d27a9d`. Loggen bekräftar sex collections och metadata för ID `fastighetsindelning`, titel `Fastighetsindelning`, beskrivning `Fastighetsindelning kommunindelat i geopackage.`, licensmetadata `CC-BY-4.0`, spatial bbox och temporal extent. Runnen läste noll items, laddade ned noll assets och gjorde noll Azure-skrivningar.

PR #1027 är öppen och lägger till ett manuellt autentiserat read-only item-/assetmetadata-workflow. Collection väljs via det liveverifierade ID:t, inte via en antagen titel. Workflowet ska först köras efter merge och CI-verifiering. Ingen iteminventering eller kommunmappning är ännu liveverifierad. Jämför först efter komplett pagination mot 290-kodsbaslinjen; saknade poster får inte räknas som borttagna vid ofullständig körning.

## 2026-12-06 – Lantmäteriet STAC item inventory: startfel identifierat

Första manuella workflowkörningen #1 ([run 47672221850](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47672221850)) nådde Python-runnern men misslyckades omedelbart med `ModuleNotFoundError: No module named 'scripts'` vid import av discovery-adaptern. Detta är ett lokalt modulstartfel, inte ett autentiserings- eller API-fel. Inga STAC-requests, itemläsningar, assetnedladdningar eller Azure-skrivningar skedde. Korrigering via modulstart och separat regressionstest finns i PR som följer.


## 2026-12-06 – Lantmäteriet STAC: 290/290 kommunnycklar matchar SCB 2026

- Workflow run [47672729812](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47672729812) lyckades på main. Komplett itempagination: 29 sidor, 290 items.
- Read-only jämförelse av samtliga item-ID:n mot SCB-referensen `data-platform/reference/municipality_codes_scb_2026.csv` (SHA-256 för Git blob: `964256dc19025a37d9a1fcbd69218f1039a9e0c1`) gav 290 unika fyrsiffriga koder, exakt mängdmatchning, inga dubbletter, ogiltiga, saknade eller okända koder.
- Varje item hade en `data`-asset med role `data` och känd `file:size`. Summerad metadatafilstorlek 4 077 655 370 byte. Inga assetnedladdningar eller Azure-skrivningar utfördes.
- Item-ID tolkas nu som kommunkod endast eftersom hela mängden matchade den versionerade SCB 2026-listan exakt. Detta bevisar inte geometriinnehåll, leveransrätt eller kundvisningsrätt.
- PR lägger till en återanvändbar auditfunktion och syntetiska tester; efter merge ska ny manuell livekörning verifiera att samma täckningssummering produceras av workflowet.


## 2026-12-06 – SCB kommungeometrier: officiella villkor och WFS-produktidentitet

- SCB:s aktuella användningsvillkor anger CC0 1.0 för statistik och geodata som SCB tillgängliggör som öppna data i statistikdatabasen och SCB:s geodataplattform. SCB:s sida ”Digitala gränser” anger uttryckligen CC0 även för de där publicerade kommun-/länsgränsfilerna, men varnar samtidigt för att just dessa förenklade gränser är avsedda för statistisk tematisering och inte är lämpliga för analyser.
- OneDrive-arkivets manifest identifierar de befintliga `Kommun_YYYY.gml` som hämtade från SCB WFS via `https://geodata.scb.se/mapserver/mapserv.exe`, MapServer-konfiguration `/websites/geodata/pmn/mapfile/pmn2.map`, WFS 1.1.0. Detta är inte samma endpoint som SCB:s dokumenterade öppna WFS på `https://geodata.scb.se/geoserver/stat/wfs`.
- Därför är den generella CC0-regeln för SCB:s öppna geodata en stark indikation men ännu inte tillräcklig dokumentation för att slå fast att just det arkiverade MapServer-lagret `Kommun_YYYY` omfattas av den. SCB:s särskilda varning om förenklade Digitala gränser får inte heller automatiskt överföras till GML-lagret utan produktidentifikation.
- Geometrisk QA av 2024–2026 är redan dokumenterad: full 290/290-kodtäckning och EPSG:3006; 2026 har en ogiltig Leksandsgeometri. Ingen geometri har reparerats eller ersatts.
- **Nästa steg:** identifiera MapServer-lagret genom dess WFS GetCapabilities/DescribeFeatureType och metadata (titel, abstract, källa, referensdatum, upplösning/generaliseringsnivå och villkor). Om produktens CC0-status eller analyslämplighet inte kan styrkas från metadata ska SCB tillfrågas skriftligen. Bevara original och använd inte SCB:s förenklade koordinatfiler som analysgeometri utan särskild bedömning.
- Officiella källor kontrollerade 2026-12-06: SCB:s användningsvillkor (`https://www.scb.se/om-scb/om-scb.se-och-anvandningsvillkor/`), SCB Digitala gränser (`https://www.scb.se/hitta-statistik/regional-statistik-och-kartor/regionala-indelningar/digitala-granser/`) och SCB:s WFS-vägledning (`https://www.scb.se/contentassets/302de7b6076847e08e260d112475dfc5/scbs-oppna-geodata-via-wms-och-wfs-tjanster_20250303.pdf`).
## 2026-12-06 – Lantmäteriet nationell release: JSON-byteformat korrigerat efter CI-fel

- Actions-körningarna #116 och #864 för PR #1047 visade `JSONDecodeError: Extra data` i readback av nationellt manifest. Den exakta branchkällan skrev manifestet med en bokstavlig backslash+n-sekvens, samtidigt som checksumme-/readback-logiken förutsatte en LF-radslutning.
- Korrigeringen tar bort avslutande newline från både `manifest.json` och `active.json`. SHA-256 beräknas över exakt de serialiserade bytes som faktiskt skrivs och läses tillbaka; JSON parsas direkt från dessa bytes.
- Regressionstestet verifierar nu att aktiv pekare är giltig JSON utan suffixbytes. Ingen publiceringslogik, kommunversion, Azure-operation eller originaldata påverkas.
- Ändringen är ännu inte verifierad av nya Actions-körningar. PR #1047 ska förbli öppen tills samtliga relevanta jobb passerar på exakt samma head SHA.
- **Nästa steg:** invänta/verifiera nya CI-körningar för PR #1047 och vid fel läsa loggar för exakt head SHA. Ingen merge eller produktionsimport före gröna kontroller.


## 2026-12-06 – Kommungeografi för operativ och historisk Skogskoll-statistik

Beslutad analysprincip: senaste tillgängliga kommunindelning används som standard även när historiska avverkningsdata redovisas. Vid nuläget är 2026 års indelning standard. Det ger en stabil nutida geografisk referens för kundernas förståelse och jämförbara tidsserier över kommunreformer.

- Operativ bevakning av planerade och utförda avverkningar: senaste kommungeometri.
- Historisk avverkningsstatistik och trendanalys: samma senaste kommungeometri som standard för alla jämförda år.
- Historisk kommungeografi: separat val för frågor där dåtidens administrativa indelning är relevant.
- Källpolygoner och observationer ändras aldrig. Kommunattribut/statistik härleds genom överlagring mot vald versionshanterad geometri och metod/geometriversion bevaras.
- 2026 års SCB-geometri är avsedd referens men får inte produktionsgodkännas innan Leksands topologiska avvikelse har en uttrycklig policy och användningsvillkoren för det specifika SCB MapServer-lagret har verifierats.

## 2026-12-06 – Sentinel: händelsebaserad uppföljning av planerade avverkningar

Ny metodbeskrivning finns i docs/SENTINEL_EVENT_TIME_SERIES_PILOT_2026-12-06.md på separat branch. Anmälningslagrets verifierade fältlista har Inkomdatum men inget planerat avverkningsdatum. Skogsstyrelsens sexveckorsregel gäller normalt från komplett anmälan; datumet i bekräftelsen är relevant och undantag kan förekomma. Inkomdatum + 42 dagar får därför endast användas som provisorisk tidigaste möjliga startdag, inte som känt planerat datum.

Utförd-avverkning-tjänstens publicerade fältlista innehåller Avvdatum, KallaDatum, Forebild och Efterbild. Källfältens semantik och matchning mot anmälningspolygoner är ännu inte verifierad. Sentinel-piloten föreslås etablera nollläge före möjlig start och söka uppföljningsobservationer runt +6/+12/+18/+24/+30/+42 dagar; dessa är initiala utvärderingspunkter som ska kalibreras från data, inte larmregler. Endast read-only STAC-inventering ingår i första steget.


## 2026-12-07 – Sentinel: live historisk STAC-probe granskad, artifact-fel identifierat

- Manuell workflow-körning [#47882866183](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47882866183) på main-commit `3874e7785d4374a7831f891be44675726252047c` avslutades med success. Både offline-tests och metadata-probe passerade.
- Fem unika råa bildreferenser skickades mot Copernicus STAC L1C/L2A. Alla fem gav HTTP 200 men noll objekt för kombinationen kandidatdatum + kandidat-MGRS-tile. Resultatstatus är unresolved; detta bevisar inte att scenerna saknas. Parserns datum-/tile-tolkning och sökfilter behöver granskas separat.
- Loggen visar att JSON-rapporten skrevs ut, men artifact-steget hittade ingen fil. Orsaken är felaktigt escape-tecken i workflowens artifact-sökväg; `if-no-files-found: warn` dolde felet och körningen blev ändå grön.
- Säkerhetsräknare i rapporten var noll för asset-länkar, asset-GET, quicklooks, rasteranrop och Azure-skrivningar.
- **Nästa steg:** korrigera artifact-sökvägen, gör utebliven rapport till hårt fel, validera rapportens fem poster och nollvärden före uppladdning. Därefter undersöks STAC-queryables och identifierarnas tids-/tile-semantik innan en bredare metadatafråga utformas. Ingen rasterhämtning eller Azure-write.

## 2026-12-07 – Sentinel: queryables-diagnostik implementerad på PR-branch

Branch `feat/sentinel-stac-queryables-diagnostic` lägger till en separat read-only kontroll av Copernicus STAC root, collectionmetadata och queryables för `sentinel-2-l1c` och `sentinel-2-l2a`. Den hämtar fem fasta metadataendpoints med GET, utan redirects. Rå JSON sparas separat tillsammans med en rapport som visar vilka fält som faktiskt finns i respektive schema: `s2:mgrs_tile`, `grid:code`, `datetime`, `platform`, `product:type` och `processing:level`.

Offline-tester kontrollerar endpoint-allowlist, schemafält och att endast fem metadata-GET utförs. Manuell workflow-dispatch kräver `confirm_metadata_diagnostic=true` och kör offline-tester före nätverksåtkomst. Inga item-sökningar, assets, quicklooks, raster, pixelanrop eller Azure-skrivningar ingår.

**Status:** PR-branch skapad; CI och livekörning återstår. Queryables-schema har ännu inte hämtats. De fem historiska bildreferenserna kvarstår som `unresolved`. Nästa steg är att verifiera PR-tester, därefter köra det manuella metadataworkflowet och granska råschemana innan en datum-bred itemfråga utformas.


## 2026-12-07 – Sentinel queryables-diagnostik mergad

PR [#1090](https://github.com/dahlinrobert-lgtm/Skog/pull/1090) är mergad i main (merge commit `cd33792d5fb3d7221e98ba2e2d6c54eb22897985`). Offline-tester, repo-test och customer UI-test passerade på PR-head. Det manuella jobbet `metadata-diagnostic` var `skipped`, enligt avsikt, eftersom PR-körningen inte var en bekräftad workflow_dispatch.

Workflowet är aktivt i main, men livehämtning av queryables-scheman är ännu inte utförd/verifierad. Nästa steg är manuell dispatch med `confirm_metadata_diagnostic=true`, granskning av råa L1C/L2A queryables-JSON och rapportartifact. Därefter kan en separat datum-bred metadatafråga utformas med endast fält som respektive schema faktiskt exponerar. De fem historiska bildreferenserna kvarstår som `unresolved`.

## 2026-12-07 – Sentinel: queryables-körning begränsad av HTTP 429; partiell diagnostik införs

Manuell körning [#47888553408](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47888553408) misslyckades när Copernicus STAC returnerade HTTP 429 för Sentinel-2 L2A queryables. Offline-testerna passerade. Inget komplett artifact skapades eftersom den tidigare proben endast skrev rapport och rå JSON efter att samtliga fem GET-anrop avslutats.

En separat PR-branch inför begränsade 429-återförsök (max två efter första försök), hantering av `Retry-After` med 30 sekunders tak, löpande skrivning av varje lyckat råsvar och rapport efter varje endpoint. Timeout och HTTP-fel registreras med sanerade felkategorier; övriga fasta endpoints behandlas ändå. Partiella resultat får inte förväxlas med komplett schema eller användas för att dra slutsatser om saknade fält.

**Säkerhetsgräns oförändrad:** fem fasta GET-endpoints, inga redirects, item-sökningar, asset-/quicklook-/rasteranrop eller Azure-skrivningar. Ingen ny livekörning har gjorts. De fem historiska bildreferenserna är fortsatt `unresolved`.

**Nästa steg:** verifiera PR-kontrollerna på exakt head SHA, mergea först därefter och kör sedan den manuella diagnostiken igen.

## 2026-12-07 – Sentinel queryables: partielltålig diagnostik mergad

PR [#1092](https://github.com/dahlinrobert-lgtm/Skog/pull/1092) är mergad i main (merge commit `306447721427656c0186b5de2252f63f393967af`). Kontroller på PR-head passerade: `offline-tests`, `test` och `customer-ui-tests`. Det manuella jobbet `metadata-diagnostic` var `skipped`, enligt avsikt för en PR-körning.

Proben har begränsade 429-återförsök, hantering av `Retry-After` med 30 sekunders tak, löpande skrivning av lyckade råsvar och statusrapport samt fortsatt insamling vid timeout/HTTP-fel. Partiella resultat märks `partial` och ska inte tolkas som komplett schema. Säkerhetsgränsen är oförändrad: fem fasta metadata-GET utan redirects, item-sökningar, assets, quicklooks, raster eller Azure-skrivningar.

**Nästa steg:** starta manuellt [workflowet](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-queryables-diagnostic.yml) med `confirm_metadata_diagnostic=true` och granska råa L1C/L2A JSON samt rapportartifact. Ingen live queryables-hämtning är ännu verifierad. De fem historiska bildreferenserna kvarstår som `unresolved`.

---

## 2026-12-07 – Sentinel spatial reference verification: post-merge CI

PR [#1103](https://github.com/dahlinrobert-lgtm/Skog/pull/1103) är mergad i `main` (merge commit `85f15090bbc74fb7731cfa4316a68df588e3de2c`). Snapshot storage tests [#47897173863](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47897173863) efter merge avslutades `completed/success`; jobbet `test` passerade. Monitor-körning [#47897173896](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47897173896) avbröts (`cancelled`) och räknas inte som godkänd monitorvalidering.

Den senare monitor-körningen [#47898471880](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47898471880), utlöst efter merge av PR #1104 på commit `898c18981e535ac18022286cf94001405dd3d163`, avslutades `completed/success`. Jobbet `monitor` passerade samtliga steg: historikåterställning, monitor, webbdataset, completed-harvest snapshot, historiskt notifikationsregister, analys, event bundle, snapshot-historikens persistens och snapshot-PR. Den verifierar monitorflödet på en senare commit som innehåller #1103 och #1104; den utgör inte en livekörning av Sentinel spatial verifiering.

**Status:** #1103:s read-only spatiala verifieringskod är mergad och offline-/snapshot-kontrollen är grön. De fem historiska Sentinel-referenserna kvarstår `unresolved` tills manuell spatial livekörning och artifactgranskning har genomförts.

**Nästa steg:** separat godkännande krävs före dispatch av `.github/workflows/sentinel-spatial-reference-verification.yml` med `confirm_spatial_verification=true`. Granska 20 polygon-/Item-jämförelser, geometrihashar samt 33VWK/34VDR-frågan. Ingen asset-, quicklook-, raster- eller Azure-hämtning.


## 2026-12-07 – Sentinel spatial live verification #2: resultat och avvikelse

Manuell körning [#47916726328](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916726328) är `completed/success` på main commit `349f11bb59242df5905d464c98ae29a955177066`. Offline-testjobbet och livejobbet passerade. Artifact [16104170472](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916726328/artifacts/16104170472) är `complete`: 4 originalpolygoner, 5 exakta STAC Item-ID:n och 20 jämförelser. Samtliga polygon- och itemgeometrier är giltiga. Säkerhetsräknarna visar en Skogsstyrelsen feature-query och en CDSE STAC-query samt noll följda asset-länkar, asset-GET, quicklooks, raster, redirects, Azure-skrivningar och beständiga källskrivningar.

**Geografiskt utfall:** de fyra originalpolygonerna ligger runt 19,47–19,74°E, 63,72–63,74°N. 2016 års kandidat med `MGRS-33VWK` har footprint cirka 15,12–17,18°E och noll skärning med alla fyra polygonerna. Den avvikelsen gäller bland annat originalattributet `Forebild=S2AT33VWKL1C160721102059MS` på OBJECTID 2624694. De fyra 2017–2020-kandidaterna med `MGRS-34VDR` innehåller däremot samtliga fyra polygoner helt enligt STAC item-geometrierna.

**Tolkning och begränsning:** 34VDR-resultaten visar geometrisk förenlighet, inte verifierad historisk bildmatchning eller pixelvis täckning. Kandidaternas footprint-geometrier är stora; polygonerna utgör bara cirka 0,00008–0,00064 % av respektive footprint. 33VWK-resultatet är en tydlig avvikelse som måste utredas, inte bevis för att originalidentifieraren ska ersättas. Alla fem legacyreferenser förblir `unresolved` tills identifierarnas format/semantik och proveniens är oberoende verifierade.

**Nästa steg:** utred specifikt 2016 års 33VWK-avvikelse: kontrollera parsing av gamla `Forebild`/`Efterbild`-strängar, MGRS-kod, acquisition time, STAC Item-egenskaper och ursprunglig registerpost. Behåll originalvärdet och historiken. Ingen automatisk ommappning, asset-/rasterhämtning eller Azure-skrivning.


## 2026-12-07 – Sentinel: 2016 polygon-intersects-probe mergad

PR [#1113](https://github.com/dahlinrobert-lgtm/Skog/pull/1113) är mergad i main (merge commit `b0b943abd4204d3967cacb25f7ea5b69377b3992`). Workflowet [Sentinel – 2016 source-polygon STAC investigation](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-2016-polygon-intersects-probe.yml) är aktivt.

Implementationen söker CDSE STAC för hela UTC-dygnet 2016-07-21 i både Sentinel-2 L1C och L2A med originalpolygonen för Skogsstyrelsens OBJECTID `2624694` som `intersects`-villkor. Råvärdet `Forebild=S2AT33VWKL1C160721102059MS` kontrolleras exakt, men den extraherade tile-kandidaten används inte som filter. Ingen asset-/rasterhämtning eller beständig skrivning ingår.

PR:s offline-jobb passerade 5/5 tester. PR-körningen verifierar inte liveåtkomst. **Livekörning återstår** och kräver manuell dispatch med `confirm_polygon_intersects_probe=true`. Tills dess finns inga nya STAC-kandidater från denna metod och historiska referenser kvarstår `unresolved`.

**Nästa steg:** kör det manuella workflowet efter separat godkännande och granska om resultatet är komplett (inte potentiellt trunkerat) innan geografiska kandidater bedöms.



## Sentinel – 2016 legacyreferens: live spatial sökning komplett (2026-12-07)

[Livekörning #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47919185957) av det manuella polygon-intersects-workflowet avslutades `completed/success`. Artifact [sentinel-2016-polygon-intersects](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47919185957/artifacts/16103999696) är `complete`, inte trunkerat. Sökningen använde originalpolygonen för Skogsstyrelsens OBJECTID `2624694` och datum 2016-07-21 utan MGRS-filter.

| Collection | STAC Item | Grid | Acquisition UTC | Polygon täckt av footprint |
|---|---|---|---|---:|
| L1C | `S2A_MSIL1C_20160721T102032_N0500_R065_T34VDR_20231027T011245` | MGRS-34VDR | 2016-07-21 10:20:32.026 | ≈100 % |
| L2A | `S2A_MSIL2A_20160721T102032_N0500_R065_T34VDR_20231027T221807` | MGRS-34VDR | 2016-07-21 10:20:32.026 | ≈100 % |

Båda collections gav HTTP 200, en kandidat vardera och `possibly_truncated=false`. Skärningsarean var cirka 35 161,51 m², i praktiken hela originalpolygonen. L1C och L2A representerar samma acquisition och är inte två oberoende observationstillfällen.

**Tolkning:** resultatet ger stark geografisk evidens för `MGRS-34VDR` som scen-footprint för den aktuella polygonen och visar att den tidigare `MGRS-33VWK`-kandidaten inte var geografiskt förenlig. Det bevisar inte vilken produktnivå eller vilket item Skogsstyrelsen faktiskt använde i sin historiska analys. Råreferensen `S2AT33VWKL1C160721102059MS` bevaras oförändrad; historisk referensstatus är fortsatt `unresolved`.

Säkerhetsräknare: en källfeaturefråga, två STAC item-sökningar; noll asset-/quicklook-/rasteranrop, redirects, Azure writes och beständiga källskrivningar. Inga assets eller pixlar lästes.

**Prioritering:** ingen ytterligare STAC-/rasterutredning nu. Återuppta endast om Skogsstyrelsens ursprungliga bildreferens eller en auktoritativ metodbeskrivning kan knyta legacyvärdet till ett bestämt Item-ID. Prioritera i stället fastighetsmatchningspiloten enligt aktuellt AI_HANDOVER.

## 2026-12-08 – Produktbeslut: neutral redovisning av fastighetsöverlapp

- Skogskoll ska inte avgöra vilken fastighet som är ”rätt” när flera fastighetsreferenser överlappar en skogshändelse. Kundvyn ska neutralt visa varje kvalificerad fastighetsreferens med geometrisk överlappsarea och andel av händelsepolygonen.
- Största överlapp får inte markeras som juridiskt korrekt primärfastighet. Intern kandidatgruppering får endast vara teknisk.
- 1 m² är föreslagen presentationsgräns för kundens separata fastighetsrader. Alla råa träffar under gränsen bevaras; tröskeln är inte en myndighetstolerans och ska valideras mot verkliga pilotdata.
- Källansvar: Lantmäteriet = fastighetsindelning/registerreferenser; Skogsstyrelsen = avverkningsanmälans geometri/attribut; Skogskoll = egen beräkning av överlapp och andelar. SCB anges endast när en faktisk SCB-uppgift används.
- Källhänvisning, dataset/version/hämtningstid, metod och tröskel ska kunna spåras. Myndigheten har inte därmed godkänt Skogskolls beräkning.
- Fastighetssökrutan i skogskoll/index.html är en UI-platshållare, inte en fungerande sökning. OAPIF/Fastighetsindelning Direkt saknar separat verifierad ändamålsprövning, behörighet och systemkonto. LM2026/171968 gäller endast Fastighetsindelning Nedladdning, vektor.
- Ingen kundintegration eller OAPIF-datahämtning får aktiveras före rättighetsbeslut och verifierad serverbaserad integration. Nästa steg är verklig read-only matchningspilot, OAPIF-ansökan och därefter serveradapter/UI enligt skogskoll/docs/PROPERTY_SEARCH_INTEGRATION.md.


## 2026-12-09 – SLU NFI: alternativa satellitkällor när årsvisa ortofoton saknas

Användaren saknar behörighet till Lantmäteriets avgiftsbelagda Ortofoto Visning Årsvisa WMS. Fortsatt SLU-granskning ska därför inte vara beroende av den tjänsten.

- **Skogsstyrelsen Satellitdata 2.0 ImageServer:** primärt historiskt benchmarkspår, med verifierad katalog på 22/22 årsobjekt för 2004–2025, 10 m, fem band, EPSG:3006 och dokumenterad `Forandringsanalys`. Inga NFI-pixelvärden eller förändringsresultat har hämtats.
- **Landsat Collection 2 Level-2 (USGS):** ytreflektans globalt från 1982, 30 m upplösning. USGS anger att Landsat-data från USGS-arkivet saknar användnings- och distributionsbegränsningar. Oberoende öppet jämförelsespår, särskilt före 2004.
- **Sentinel-2 (Copernicus):** Level-2A från juli 2015 och framåt i Europa; 10 m synliga/NIR-band. Oberoende öppet jämförelsespår för 2016 och 2019.
- **Saccess (Lantmäteriet):** årliga rikstäckande dataset från 2007, 10–30 m. Kräver konto för beställning. EULA medger eget/internt bruk men begränsar tillgängliggörande till tredje part utan skriftligt medgivande. Ska inte användas i kundvisning eller distribueras utan rättighetskontroll.
- **Ortofoto Visning Årsvisa:** avgiftsbelagd WMS, användaren saknar behörighet; inte aktuell källa.

En provyta med 7 m radie är cirka 154 m². Sentinel-2 10 m-pixel och Landsat 30 m-pixel är för grova för säker provyteklassificering. Använd bilder endast som kontextuell, oberoende evidens om förändring i omgivande bestånd. Ingen scen har ännu valts eller bildtolkats; källstatus är därför planerad/ej verifierad för dessa konkreta kandidater.


## 2026-12-09 – Prioritering uppdaterad efter kontroll av befintlig Satellitdata 2.0

En genomgång av redan mergade projektunderlag visar att Skogsstyrelsens Satellitdata 2.0 ImageServer redan är den mest relevanta första benchmarkkällan för NFI-kohorten. Liveinventeringen i `docs/SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md` verifierade 22/22 katalogobjekt, en årsvis Analysmosaik för varje år 2004–2025, 10 × 10 m, fem band och EPSG:3006. Missionerna är SPOT 2004–2008 och 2010–2013, LANDSAT 2009 och 2014–2015 samt Sentinel-2 2016–2025. Rasterfunktionen `Forandringsanalys` finns med parametrarna `first`, `last`, `marktyp` och `difftyp` (SWIR1/RED/NDVI).

Detta ersätter tidigare prioritering av Landsat som förstahandskälla. **Ny ordning:** (1) använd Satellitdata 2.0 som historisk benchmark och kontrollera vilka årsobjekt som täcker kandidatens händelse-/inventeringsfönster, (2) använd öppna Landsat-/Sentinel-2-arkiv som oberoende jämförelse, (3) överväg Saccess endast för intern analys efter separat licenskontroll.

Evidensgränserna är oförändrade: katalogen innehåller årsvisa mosaikobjekt, inte verifierade enskilda acquisition-scener. `ProductionDate` är inte fastställd som acquisition time. Den tidigare liveinventeringen hämtade endast JSON-metadata; inga pixelvärden eller förändringsresultat lästes. Kommersiella villkor för analys, härledda resultat, lagring och kundvisning är inte fastställda. Ingen rasterhämtning eller pixelbaserad `Forandringsanalys` ska utföras utan separat uttryckligt godkännande.

Den lokala arbetsboken har uppdaterats med ImageServer-år, mission per år och källbegränsningar: `SLU_NFI_spatial_review_imagery_plan_v3_2026-12-09.xlsx`, 45 252 byte, SHA-256 `f96b17acebe8bd8409f13f9820e9fa0812d9ac5417e95eac5f3fe953cd9c06ef`. Den är lokal och inte committad.

**Nästa konkreta steg:** genomför en avgränsad read-only metadata-/katalogkoppling för de 18 kandidaterna till ImageServerns årsobjekt, bevara råa `ImageYear`, `Mission` och objekt-ID:n, och redovisa vilka event-/inventeringsår som saknar mosaik (bl.a. rapporterade 2001/2002 och 2026-datum). Kontrollera därefter med källägaren villkor för rasterfunktionens interna analys och härledda resultat. Inga rasterpixlar, exportbilder eller kunddata har hämtats i detta steg.


## 2026-12-09 – SLU NFI: ImageServer-katalogkoppling

En read-only-koppling har genomförts för 18 geometriska kandidater. För varje kandidat jämfördes dess rapporterade Avvdatum-fönster (±2 kalenderår) och SLU-inventeringsår mot Skogsstyrelsens redan verifierade katalogposter.

- Katalogen innehåller 22 årsobjekt för 2004–2025, med råa fält ImageYear, OBJECTID, Name och Mission.
- 91 av 106 efterfrågade kandidat-årsreferenser har en katalogpost. 10 av 18 kandidater har full täckning för sina efterfrågade år.
- Saknade år i kandidatfönstren ligger i intervallen 1999–2003 och 2026–2028.
- Katalogtäckning är inte samma sak som enskilda satellitacquisitioner. ProductionDate är inte verifierad som acquisition time och mosaikens exakta scenkomposition är inte känd.
- Detta är metadata-koppling, inte pixelanalys. Inga rasterpixlar, exportbilder eller resultat från Forandringsanalys har hämtats.
- Kommersiella och interna nyttjanderättsvillkor för rasterfunktion, härledda resultat, lagring och kundvisning är fortfarande inte fastställda.

Lokal arbetsbok: SLU_NFI_spatial_review_imageserver_catalog_mapping_2026-12-09.xlsx (47 969 byte; SHA-256 398a4f784e8a682a9f1f96b4e120dbdf550cf17322edcfc28cdd787d48e1805b). Innehåller kandidatkoppling och full katalogtabell; inte committad på grund av underliggande provyteidentifierare.

**Nästa steg:** begär skriftlig källsemantik och användningsvillkor från Skogsstyrelsen innan pixeldata eller förändringsfunktion används.


## 2026-12-09 – privat exportväg för topologisk fastighetsgranskning (PR under arbete)

En separat implementation har förberetts på branchen `feat/cadastre-private-topology-review-export`. Den utökar GeoPackage-läsningen med källfält för fastighetskomponenter/etikett och bygger en CSV för de 37 diffusa kandidatfallen (flera kandidater, ingen summerad featurevis eventandel ≥75 %). Exporten avser källattribut, inte verifierade fastighetsbeteckningar. Den är avsedd för privat Azure-container `lantmateriet-fastighetsdata` via den separata Lantmäteriet-identiteten och create-only/readback-adaptern. GitHub-artifact för råa identifierare tas bort ur detta workflow.

Status: PR #1197 är mergad i `main` (merge-commit `64ea49b62f39bb006c7fc1422d53119aa49a7fa2`). PR-CI för GeoPackage-validering passerade inklusive det nya testet för privat export. Manuell körning av `cadastre-spatial-matching-pilot.yml` från `main` lyckades i Actions run [48391939683](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48391939683). Full matchning status `complete`: 1 631 händelser, varav 37 diffusa händelser i privat topologisk granskningsfil. Dedikerad Azure-identitet fungerade; CSV och manifest publicerades privat i `lantmateriet-fastighetsdata`. CSV: 35 964 byte, SHA-256 `eb108a5d2372c9a9e430507fcd3bcafcaead21cd6f687f72217afd4650f06e9b`, delivery ID `cadastre-review-run-48391939683`. Ingen GitHub-artifact skapades och lokal exportkatalog raderades efter publicering. Nästa steg: hämta den privata CSV:n och genomför manuell Min karta-kontroll. Ingen juridisk fastighetsbeteckning är verifierad ännu. Se `docs/CADASTRE_PRIVATE_TOPOLOGY_REVIEW_EXPORT.md`.


## 2026-12-09 – Cadastre private review export: identifier propagation correction under review

- Inspection of the downloaded private delivery confirmed 37 events and 155 candidate-feature rows, but the source designation columns (trakt, block, enhet, etikett, etc.) and event date were empty in all rows. The Azure object itself passed SHA-256 verification; this was an export-pipeline data propagation defect, not a transfer issue.
- Root cause identified in code: read_parcels_from_geopackage selected the source attributes, but match_event_features omitted source_attributes when constructing its matches records. The private export therefore received empty attribute dictionaries. Separately, prepare_national_harvest_event_pilot.PROPERTY_ALLOWLIST omitted Avvdatum, so the event date was discarded before export.
- Corrective branch fix/cadastre-review-designation-fields carries source attributes through each match, retains Avvdatum, and adds a clearly labelled non-authoritative fastighetsbeteckning_candidate formatted as trakt block:enhet (example format: Gräsmyr 3:22) only when all three components exist. Exact source fields remain separately preserved; no legal designation is asserted.
- Added regression assertions for source attribute propagation, event-date retention in the prepared allowlist, and candidate formatting. CI/live package verification remains pending; no new private Azure delivery has been created. The previous delivery is preserved unchanged.
- Next step: run PR checks, then a manually confirmed fresh spatial pilot after merge to verify non-empty source fields and date coverage before publishing a new private delivery under a new run ID. Do not reuse or overwrite the prior blob.


## 2026-12-09 – PR #1202 mergad: korrigerad privat fastighetsgranskning

- PR #1202 är mergad i main med merge-commit `51d9a534da7f50aebd23cd1e73dc7cec9b20243e`.
- Spatial matchningens matchposter bevarar nu `source_attributes` från GeoPackage-läsningen. Den nationella händelse-pilotens allowlist inkluderar `Avvdatum`.
- Privat gransknings-CSV får ett separat fält `fastighetsbeteckning_candidate`, formaterat `trakt block:enhet` endast när alla tre komponenter finns. Exempel på format: `Gräsmyr 3:22`. Detta är en sökkandidat, inte en juridiskt verifierad fastighetsbeteckning; ursprungliga källfält bevaras separat.
- Regressionstester omfattar attributpropagering, datumfält och formattering. Main-pushens fem kontroller (build, prepare, två testjobb och customer-ui-tests) var fortfarande `in_progress` vid dokumentationsuppdateringen; resultat får inte betraktas som godkända förrän GitHub rapporterar success.
- Den tidigare privata Azure-leveransen `cadastre-review-run-48391939683` är oförändrad och innehåller de konstaterat tomma fälten. Ingen ny Azure-leverans har ännu skapats.
- Nästa steg efter gröna kontroller: starta en ny manuellt bekräftad Luleå/Boden-pilot med färska Lantmäteriet-paket, kontrollera att `trakt`, `block`, `enhet`, `fastighetsbeteckning_candidate` och `Avvdatum` faktiskt är ifyllda, och publicera endast en ny create-only-leverans med nytt run-ID. Därefter kan Min karta-granskningen börja.


## 2026-12-09 – Sentinel L2A metadata-only pilot #19: liveinventering delvis verifierad

- PR [#1208](https://github.com/dahlinrobert-lgtm/Skog/pull/1208) är mergad i `main`; merge-commit `333081a78778a51dc1864a14586a4049a7305e82`. De tre styrande dokumenten lästes från denna main-version före uppdateringen.
- Manuell workflow-körning [#19](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48425305515) avslutades `completed/success` på samma commit. Både `offline-tests` och `metadata-probe` passerade. Offline-jobbet körde 9 tester, samtliga godkända. Rapportvalidering och artifactuppladdning passerade.
- Rapportartifact [sentinel-retrospective-l2a-metadata-report](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48425305515/artifacts/16345436291), ID `16345436291`, ZIP 42 993 byte, GitHub-artifact SHA-256 `3b131f8bcfcbcc7a44bd96a2c8e959bbcce356c08255c0613f9e89516cec7cd4`, retention till 2027-01-08. Extraherad JSON är 606 277 byte, SHA-256 `9aea9a8e5150c84625c2b975cb0604b9a3b21692b5e81a910b8c4ae8961135b4`.
- Preflight för CDSE STAC-katalogen och collection `sentinel-2-l2a` rapporterades `ok`. Populationen var 1 631 giltiga polygoner från completed-harvest snapshot `completed_20261208T225754Z.geojson.gz`. Stratifierat urval var 12 händelser, fyra tidsstrata × tre rapporterade areakvantiler, rapportdatum 2003-08-10–2026-08-25.
- **Viktig status: rapporten är `partial`, inte `complete`.** Samtliga 12 händelseposter finns i rapporten. Inventeringsstatus: 5 `complete`, 4 `no_items`, 3 `query_failed`. De tre felen (urvalsindex 6, 9 och 11; rapportdatum 2013-08-05, 2019-07-21 och 2022-06-05) fick HTTP 200 med `text/html; charset=utf-8`, 246 byte, i stället för STAC JSON. Felen har olika svarshashar, så de ska inte slås samman som samma svarsinnehåll. Rå HTML-kropp har inte sparats; feltyp och säkra diagnostikfält finns i rapporten.
- De fem kompletta inventeringarna returnerade respektive 53, 108, 110, 108 och 148 Item-poster (totalt 527). Fyra av fem använde två sidor; 2016-proben rapporterade en sida. Samtliga mätta item-footprints hade 100 % täckning av respektive händelsepolygon enligt metadata-geometrin. Detta visar footprintöverlapp, inte pixelanvändbarhet eller att händelsedatum är exakt förändringsstart.
- De fyra `no_items`-fallen gäller rapportdatum 2003-08-10, 2003-12-01, 2005-07-04 och 2012-06-23. De ligger före Sentinel-2 L2A-täckning och är därför inte evidens för att skogshändelsen saknade satellitobservationer från andra sensorer.
- Säkerhetsgränsen verifierades i rapportvalidatorn: `metadata_only=true`, `asset_requests=0`, `raster_downloads=0`, `quicklook_requests=0`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`, `raw_event_ids_in_report=false`, `raw_event_geometries_in_report=false`. Inga assets, rasterpixlar, quicklooks, arkivändringar eller Azure-/kundskrivningar utfördes.
- **Tolkning:** PR #1207:s partiella bevarande fungerar live: inga av de 12 händelserna försvann när tre STAC-frågor misslyckades. Däremot är CDSE Item Search fortsatt intermittent; HTML-svaren matchar den tidigare feltypen. Urvalet är litet och får inte användas för att uppskatta nationell observationsandel. Scene cloud-cover är scenmetadata, inte molntäcke över polygonen.
- **Nästa konkreta steg:** isolera de tre HTML-svarsfelen med en separat begränsad metadata-only-diagnostik eller en kontrollerad omkörning av endast de tre händelsefrågorna. Behåll 12-polygonrapportens originalartifact oförändrat och jämför nya försök separat. Ingen pixel-/assetåtkomst, rasterfunktion, arkivändring, Azure-write eller kundpublicering utan separat uttryckligt godkännande.


## 2026-12-10 – Generell geolager-matchning: design dokumenterad

- Designen för generell tvålagermatchning är dokumenterad i [GENERAL_SPATIAL_OVERLAY_ENGINE.md](GENERAL_SPATIAL_OVERLAY_ENGINE.md). Lantmäteriets aktuella live-dataset är fastighetsunderlag; historisk fastighetsrekonstruktion ingår inte.
- Resultat ska redovisa geometriska relationer, skärningsarea och andelar per objekt/referens utan normalisering till 100 procent. Källfeatures/proveniens bevaras och ingen juridisk vinnare utses.
- Komplicerad geometri skiljs från ingen överlappning och från ofullständigt underlag. Orsaksklassning ska baseras på faktiska verifierade problem. Första versionen är read-only och ändrar inte källgeometrier.
- **Nästa steg:** generalisera nuvarande polygon–polygon-matchare med explicit resultatkontrakt och testad problemklassificering; kör read-only på Luleå/Boden före nationell skala.


## 2026-12-10 – Första generiska polygonöverlagringen under PR #1226

PR #1226 innehåller nu design samt en första lagerneutral modul `scripts/spatial_overlay.py` med tester. Den kan jämföra två polygon-featurelistor med separata CRS, beräkna parvisa skärningsarealer och andelar av båda objekten samt klassificera ogiltiga/ej stödda geometrier. Originalgeometrier bevaras och andelar normaliseras inte.

Viktig fail-closed-regel: om geolager 1 innehåller features som inte kan matchas får geolager 2 inte rapporteras som säkert omatchat; resultatet markeras som komplicerat. Detta förhindrar falska frånvarobesked.

Status: kod och syntetiska tester är tillagda, men CI-resultat och körning på Luleå/Boden är ännu inte verifierade. Modulen är inte inkopplad i befintligt workflow.


## 2026-12-10 – PR #1226 mergad

PR #1226 är mergad till main (merge commit `fb14da12e5683639594860885dc3017abd7933e4`). Den generiska polygonprototypen och dess syntetiska tester finns nu i main. Den är fortfarande inte integrerad i det befintliga Lantmäteriet-flödet och har ännu inte verifierats mot Luleå/Boden-underlaget. Nästa steg är att verifiera CI/testkörning och därefter genomföra en separat read-only-jämförelse mot pilotdata.


## 2026-12-10 – Spatial overlay parity pilot under PR #1228

PR [#1228](https://github.com/dahlinrobert-lgtm/Skog/pull/1228) adds a separate read-only comparison harness for the generic polygon overlay and legacy Lantmäteriet matcher. It uses the same fixed 1,631-event baseline and fresh validated packages for 2580/2582. It reports aggregate pair counts, semantic exclusions, threshold-only positives, area deltas and generic geometry problem counts. No source identifiers/geometries are included in the report and no Azure/archive/customer writes are performed. PR checks and the live run are pending; no comparison result is yet verified.


## 2026-12-10 – Sentinel Item Search POST/GET transportdiagnostik #2

Manuell workflow-körning [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48613291954) på main-commit `85a1e7fb3105e57b4274b4a9b5cd13bd7b0c7e3b` avslutades `completed/success`; både offline-test och live metadata-diagnostik passerade. Tre tidigare olösta Item Search-frågor jämfördes via POST och GET. **Ingen transport gav STAC FeatureCollection:** alla POST-svar var HTTP 200 `text/html` (246 byte); GET gav två anslutningsfel och ett HTTP 200 HTML-svar med samma storlek. Rapportstatus `complete` betyder att alla jämförelser genomfördes, inte att sökningarna lyckades.

Diagnostiken var metadata-only och sanerad: inga råa bodies, event-ID:n, geometrier eller assetlänkar sparades; inga redirects följdes och inga arkiv-, Azure- eller kundskrivningar gjordes. Artifact ID `16435379687`, SHA-256 `5aa74a76da9a982052067f91f14dfb1656f7ae3eff5e8a9def4c191a5bd4c9e3`, retention till 2026-12-24.

Resultatet stödjer inte POST→GET-fallback. Behåll JSON-validering och partiell status vid fel; utred CDSE:s svarsväg vidare innan transportstrategin ändras.

## 2026-12-10 – Sentinel Item Search POST/GET transportdiagnostik #3

Manuell workflow-körning [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48614432051) avslutades `completed/success` på main commit `dd30529ae9ca884b1c8df5a235a119ef29ad7b7a`; både offline-tester och live metadata-diagnostik passerade. Tre urvalsfrågor (6, 9 och 11) jämfördes mot katalogens annonserade Search-endpoint. POST gav för samtliga HTTP 200 med `text/html; charset=utf-8`, 246 byte. GET gav `ConnectionError` för sample 6 och 11; sample 9 gav också HTTP 200 HTML. Ingen metod returnerade STAC FeatureCollection.

Artifact ID `16438565306`, SHA-256 `fb4c93380f37a369690e1f183516db7460f925304d44191a7d7d7d95b3481b32`. Rapportstatus `complete` betyder att alla tre transportpar undersöktes, inte att sökningarna lyckades. Inga råa svarskroppar, eventdata, geometrier eller assetlänkar sparades. Metadata-only-gränsen höll: inga asset-/raster-/quicklook-anrop, redirects, arkivändringar, Azure-writes eller kundpubliceringar.

Resultatet visar att metodbyte inte löser problemet och fastställer inte orsaken till HTML-svaret eller anslutningsfelen. Nästa steg är avgränsad metadata-only-diagnostik av katalogens annonserade Search-länkar, requestformat/parametrar och anslutningsfel. Behåll fail-closed; ingen asset-/pixelåtkomst, arkivändring, Azure-write eller kundpublicering.

## 2026-12-10 – Sentinel STAC transportkontraktsdiagnostik mergad

PR [#1234](https://github.com/dahlinrobert-lgtm/Skog/pull/1234) är mergad till `main` (merge commit `a53ea67f13f0a80b70d7817cb5107726808edba6`). Den nya diagnostiken läser katalogens annonserade Search-metoder och OpenAPI `/search`-kontrakt, mäter requeststorlek utan att spara queryvärden/geometrier, klassificerar anslutningsfel och gör en enda POST-kontroll mot äldre STAC-endpoint.

PR-CI verifierad:
- Sentinel STAC transport contract diagnostics [#6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48617946487): success, 4 tester.
- Snapshot storage tests [#1076](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48617946691): success, 856 tester.
- Skogskoll customer UI tests [#1482](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48617946474): success, 116 tester.

Livekörningen är ännu inte utförd. Workflowet `.github/workflows/sentinel-stac-transport-contract-diagnostics.yml` måste startas manuellt med `confirm_metadata_only=true`. Ingen produktionslogik eller transportstrategi ändras innan artifacten har granskats.

## 2026-12-10 – Sentinel STAC transportkontraktsdiagnostik #11

Manuell [workflow-körning #11](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48619473992) på main avslutades `completed/success`. Offline-tester 4/4. Artifact: [16440465779](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48619473992/artifacts/16440465779), SHA-256 `830794069f543274fe79d9b253254426143206577319ac09e7a0910140eda69b`.

Nya katalogens landing page och OpenAPI 3.1.0 är överens om GET och POST för `/v1/search`. POST använder `application/json`. Ändå gav alla tre POST-frågor HTTP 200 HTML (246 byte). GET gav remote-close/ConnectionError för sample 6 och 11 och HTTP 200 HTML för sample 9. GET-URL-längder var 25 488–51 785 byte; POST bodies 22 203–45 122 byte.

En kontrollerad POST mot äldre katalogen med samma sample 6 och samma body-size gav HTTP 200 application/json och FeatureCollection med noll features. Detta är inte ett positivt fynd för observationstäckning, men visar att samma request kunde ge giltigt STAC-svar via äldre tjänsten.

Slutsats: felet är isolerat till nya endpointens Search-svarsväg i dessa tester; den bakomliggande komponenten är inte identifierad. Stor GET-URL kan bidra men förklarar inte ensamt POST-felet. Ingen fallback eller produktionsändring. Säkerhetsgränsen höll: metadata-only, inga assets/raster/quicklooks, råa bodies/URL:er, arkivändringar, Azure-writes eller kundpubliceringar.

Nästa steg: avgränsad diagnostik av nya Search-endpointens requeststorleksgränser, liten query utan `intersects` och därefter minskad geometri/POST, separat per hypotes. Behåll fail-closed.


## 2026-12-10 – Sentinel minimal query/requeststorleksdiagnostik: PR #1239 mergad

PR [#1239](https://github.com/dahlinrobert-lgtm/Skog/pull/1239) är mergad till `main` med merge-commit `0e39b7319ac99597b560c2114ae75c006a4edc6e`. Fyra filer tillkom: `scripts/probe_sentinel_minimal_query.py`, `tests/test_probe_sentinel_minimal_query.py`, `.github/workflows/sentinel-stac-minimal-query-diagnostics.yml` och `docs/SENTINEL_STAC_MINIMAL_QUERY_DIAGNOSTICS.md`.

PR-kontrollerna på head `ddb493701b8dbe2fef7794e8fde19661fe68069c` passerade: Sentinel STAC minimal query size diagnostics [48621136286](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48621136286) och Snapshot storage tests [48621136355](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48621136355), båda `completed/success`. Detta verifierar offline-regressionstesterna; ingen live-diagnostik kördes i PR.

Diagnostiken gör åtta begränsade Search-försök mot nya CDSE-endpointen: minimal fråga utan `intersects` via GET/POST, därefter samma representativa sample 6 med geometri förenklad i EPSG:6933 vid 100, 500 och 2 000 meters tolerans, också via GET/POST. Samtliga frågor använder `limit=1`. Rapporten sparar requeststorleksmått och sanerade svarsklassificeringar, inte geometrier, råa bodies, URL-parametervärden eller event-ID:n. Ingen pagination, asset-/raster-/quicklook-/pixelåtkomst, redirect, arkivändring, Azure-write eller kundpublicering ingår.

Post-merge-kontroller på merge-committen startade: Snapshot storage tests [48623603909](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48623603909) och Pages build [48623599391](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48623599391) var `in_progress`; Regional forest-change monitoring validation [48623603953](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48623603953) var `pending`. Följ upp dem innan de betraktas som godkända.

**Nästa konkreta steg:** när post-merge-kontrollerna är gröna, kör workflowet `.github/workflows/sentinel-stac-minimal-query-diagnostics.yml` manuellt på `main` med `confirm_metadata_only=true`. Granska artifactens åtta försök och säkerhetsräknare. `status=complete` betyder att försöken registrerades, inte att STAC-sökningarna lyckades. Behåll fail-closed; ingen endpointfallback eller produktionsändring utan separat evidensbaserat beslut.


## 2026-12-10 – Lantmäteriet Azure kommunpekare mergad (PR #1238)

PR [#1238](https://github.com/dahlinrobert-lgtm/Skog/pull/1238) är mergad till `main` (merge commit `70036df5a0ddb8a13c573379ec36bf264b30c739`). Kommunpekaren implementeras i `scripts/lantmateriet_azure_municipal_pointer.py`: komplett leveransmanifest och kommunpaket verifieras med SHA-256, byteantal och readback. Första aktivering är create-only; senare växling använder ETag + `IfNotModified`, med fail-closed vid 409/412. Syntetiska tester ingår i Lantmäteriets GeoPackage-workflow.

Post-merge CI för PR-head: [GeoPackage validation tests](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48624238308) och [Snapshot storage tests](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48624238317) avslutades båda med success. Ingen Azure-livewrite eller faktisk kommunaktivering har utförts. 27-gruppsschema, nationell release och kundåtkomst är fortsatt inaktiva. Före liveprobe måste ETag-villkorad skrivbehörighet verifieras separat.


## 2026-12-10 – Lantmäteriet Azure kommunpekare: ETag-säkerhetstest förberett

En separat PR utökar testerna för Azure-kommunpekaren med misslyckad villkorad skrivning och konkurrerande uppdatering. En isolerad, manuellt utlöst Azure-probe har förberetts med OIDC. Den använder ett unikt syntetiskt kommunkodsintervall (9000–9999), en separat delivery och en pekarblob; tre syntetiska objekt lämnas kvar för audit. Workflowet kräver `confirm_synthetic_pointer_write=true` och gör ingen listning eller cleanup.

Den befintliga customrollen har Blob read/write på Lantmäteriets container-scope och ABAC-villkor som nekar Blob.List. Read-only OIDC-test #4 bekräftar namngiven blob-read och nekad listning, men verifierar inte ETag-villkorad write. Den nya liveproben har inte körts och ingen kommunpekare har aktiverats.


## 2026-12-10 – Lantmäteriet Azure: PR #1242 mergad, liveprobe väntar

PR #1242 är mergad i main via `fa5a02cffa25374f5ea0043d8fd1dab82ea5d092`. Fake-client-regressionstesterna täcker nu misslyckad villkorad ETag-skrivning och konkurrerande uppdatering. PR-kontrollerna GeoPackage validation, Snapshot storage och Customer UI passerade. Post-merge Snapshot storage och Customer UI passerade också.

Manuell syntetisk Azure-probe är godkänd av användaren men ännu inte dispatchad. Workflowet är aktivt på main och kräver `confirm_synthetic_pointer_write=true`. GitHub-integrationen saknar workflow-dispatch; ingen live-write eller Azure-objektsskapelse har därför skett. Nästa steg är manuell dispatch från Actions UI och granskning av stale ETag 412, konkurrensbevarande och readback. 27-gruppsrotationen är fortsatt inaktiv.


## 2026-12-11 – Älgdata identity v2: daily run #44 stoppad av okänd portalidentitet

Daily run [#44](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/48694237510) uppdaterade den tillfälliga sexlänskatalogen korrekt: 3 717 observationer, 1 860 unika portal-ID:n, 92 län/ÄFO/boundary-mode-kombinationer och noll discovery-fel. Därefter stoppade `scripts/run_geographic_pilot.py` i `enrich_candidates` på okänt portal-ID `719375`. Statistiknedladdning och efterföljande validering/arkivering/dashboard hoppades över. Inga snapshots eller dashboarddata skrevs.

Den commit:ade nationella katalogen på main har 6 478 observationer, 3 239 unika portal-ID:n och både current/historical poster. ID 719375 finns inte där. Run #44-artifacten innehöll inte den färska katalogen, så kandidatens metadata är ännu okända.

Identity registry v2 PR [#94](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/94) och read-only diagnostik PR [#95](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/95) är mergade. Diagnostikworkflowet i alg-grasmyr kräver manuell dispatch med `confirm_read_only=true`; det hämtar färsk selector-katalog, rapporterar exakt portal-ID- och fingerprintmatchning och gör inga statistik-, register-, snapshot- eller kundskrivningar. PR-CI för #95 passerade.

**Status:** produktionsspärren ska ligga kvar tills artifacten för 719375 har granskats. Ingen ny identitet eller alias ska registreras enbart utifrån numerisk närhet mellan portal-ID:n.


## 2026-12-11 – Älgdata identity diagnostic run #1 och CLI-fix

Manuell diagnostik [run #1](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/48752143205) passerade 23 tester och selectorhämtningen, men CLI-steget misslyckades på `ModuleNotFoundError: No module named 'scripts'`. Artifacten [16504161529](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/48752143205/artifacts/16504161529) innehåller därför endast katalogens CSV/JSON, ingen diagnostikrapport.

Den färska sexlänskatalogen hade 3 714 observationer, 1 857 unika portal-ID:n (lika många current och historical), 12 län/mode-kombinationer och inga saknade kärnfält. Portal-ID 719375 finns inte i katalogen. Daily run #44 hade 1 860 unika ID:n, tre fler än denna crawl; skillnaden är olöst.

PR [alg-grasmyr #96](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/96) är mergad. CLI importerar nu robust även vid direkt körning, workflowet kör modulen med `python -m`, och frånvarande ID producerar en lyckad rapport i stället för att markeras som tekniskt fel. PR-CI passerade 46 tester.

**Nästa steg:** kör om den manuella read-only-diagnostiken på main. Granska rapporten och undersök skillnaden 1 860 vs 1 857. Ingen ny identitet, registry-ändring, snapshot- eller dashboardskrivning innan källan är fastställd.



## 2026-12-11 – Älgdata identity diagnostic run #2 och evidensbevarande

Manuell diagnostikkörning [#2](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/48754056584) är completed/success. Den färska sexlänskatalogen hade 3 714 observationer, 1 857 unika portal-ID:n (1 857 current och 1 857 historical), 92 ÄFO-kombinationer och inga discovery-fel. Portal-ID `719375` gav noll observationer och listas som saknat i rapporten. Registry v2 har 30 områden; diagnostiken gjorde inga identitetstilldelningar, registerskrivningar, statistiknedladdningar eller snapshot-skrivningar. Artifact [16504757684](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/48754056584/artifacts/16504757684).

Daily run #44 rapporterade 3 717 observationer och 1 860 unika ID:n. Källkodsjämförelse mot dess commit visar samma discovery-script och daily workflow revision som diagnostik #2. Eftersom #44-artifacten inte innehöll katalogen går de tre extra ID-observationerna inte att identifiera retrospektivt. Orsaken är fortsatt okänd.

Alg-grasmyr PR #97 har mergats och gör att daily artifacts framåt bevarar selector CSV och JSON även om statistik-/identitetssteget senare misslyckas. PR #98 dokumenterar run #2 och evidensluckan. Skog PR #1252 är mergad och dokumenterar run #1/importfixen.

**Status:** okänd portalidentitet ska fortsatt stoppa den berörda körningen fail-closed. Ingen ny identitet/alias för 719375 får skapas utan en observerad källrad och manuell granskning. Nästa daily artifact ska jämföras per län, ÄFO, current/historical, portal-ID, officiell display-ID och rå label.


## 2026-12-11 – Älgdata: 30-områdesurvalet kräver bredare identitetsgranskning

En statisk reproduktion av daily pilotens urvalsfunktion mot den commit:ade katalogen på alg-grasmyr main valde 30 områden. Endast 25 hade exakt portal-ID i registry v2; fem kräver identitetsgranskning. De fem: Norrbotten ÄFO 4 (`719294`, display `25-01-02-108-A`), Västerbotten Nordöstra ÄFO (`718472`, `24-82-09-036-A`), Jämtland Östersund/Sundsvall (`717749`, `22-60-04-080-A`), Dalarna Älvdalen (`724528`, `20-39-02-070-Ä`) och Dalarna Gävle-Dala (`772020`, `20-84-03-005-A`). Detta är baserat på commit:ad katalog, inte en färsk livecrawl, och är inte i sig skäl att skapa fem nya identiteter.

Alg-grasmyr PR [#99](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/99) är mergad. Den utökar read-only diagnostiken så att den återanvänder den faktiska `select_candidates`-funktionen och granskar hela dagliga urvalet, inklusive exakt portal-ID, county/display/key-kontroll och fingerprint-kandidater. 719375 undersöks parallellt. Fingerprintmatchningar kräver manuell granskning; ingen automatisk tilldelning/merge sker. PR-CI passerade; post-merge-kontroller är startade.

**Status:** daily workflow är fortfarande fail-closed. Nästa manuella diagnostikkörning på main ska granska färsk katalog och hela 30-områdesurvalet. Ingen registryändring eller snapshotarkivering innan alla valda områden har säker identitetsmatchning.


## 2026-12-11 – Sentinel STAC geografisk storleksserie: PR #1274 mergad

PR [#1274](https://github.com/dahlinrobert-lgtm/Skog/pull/1274) är mergad via `961c2c2fae2913035046d799c45c7a76387b8744`. Den metadata-only-geometriserien omfattar nu original, Douglas–Peucker 100/500/2 000/2 m samt precision-grid 1 m, alla jämförda via GET och POST med samma query scope och limit. Requestbudget: högst 15 Item Search-försök. Offline-regressionstester och ordinarie PR-test passerade (PR-head run [48874501082](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48874501082), [48874501136](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48874501136)).

Post-merge Snapshot storage, Regional forest-change monitoring validation och Pages build startade på merge-committen och var ännu in_progress vid senaste kontroll ([48874986119](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48874986119), [48874985982](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48874985982), [48874983113](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48874983113)).

**Live-status:** ingen livegeometrivalidering mot CDSE har ännu körts efter PR #1274. Workflowet `.github/workflows/sentinel-stac-geographic-size-series.yml` kräver manuell dispatch från `main` med `confirm_metadata_only=true`. Sessionens GitHub-integration saknar workflow-dispatch, så dispatch måste göras i GitHub Actions UI. Bedöm svaren per GET/POST och geometri; positiv kontroll måste vara verifierad. `complete` är inte lika med lyckad STAC-matchning. Alla transportfel, trunkeringar och ofullständiga svar är inkonklusiva. Ingen geometrimetod får väljas för produktion enbart på lokal kalibrering eller HTTP-status.


## 2026-12-14 – Offline datumtolkare staged

Originalarkivet återinventerat lokalt: SHA-256 oförändrad, ZIP CRC OK, 22/22 årsvisa filer byteidentiska med inre arkivet. Ny `scripts/satmosaik_date_lookup.py` validerar oföränderliga arkivbytes före uppslag på (år, index), returnerar originalmetadata och arkivhash, okända index utan datum, ingen tidszons- eller pixelproveniensinferens. Sex syntetiska testfall tillagda. Körverifiering av exakt GitHub-kod och tester återstår. Nästa steg: kör `python -m unittest discover -s tests -p 'test_*satmosaik*.py'` samt privat originaltest; därefter geografisk QA utan CRS-gissning. Pixelpilot separat godkännande. Ingen rasterhämtning eller Azure-write.


## 2026-12-14 – Satmosaik CRS-diagnostik staged

PR #1476 mergad; Satmosaik offline QA run 49395568367 success. Ny separat `scripts/satmosaik_crs_qa.py` jämför båda explicita axelhypoteserna med pyproj always_xy, offline och utan ballpark; strukturella flaggor exkluderas, saknat WKID gissas inte. Shapely testar överlapp med grov kontrollrektangel 8–30 E / 53–72 N, inte Sveriges landsgräns. Fyra nya testmetoder, CI med versionspinnade men ej hash-låsta beroenden. CI och originalkörning av nya koden återstår. Kör `python -m scripts.satmosaik_crs_qa <privat arkiv>` efter beroendeinstallation; granska årsutfall, transformationsoperationer och verifierad landsgräns samt bekräfta axelordning med leverantör. OneDrive återhämtning gav HTTP 403 vid tidigare försök. Ingen pixelpilot, rasterhämtning, Azure-write eller kundpublicering godkänd.


## 2026-12-14 – Satmosaik anomaly detail staged

PR #1482 CI success (49398453304). Ny privat offline avvikelsevalidator `scripts/satmosaik_anomaly_qa.py` redovisar år/index, mission, instrument, originalkoordinater, WKID, alternativa giltiga ringordningar och area i källkoordinaternas kvadrerade enhet. Referenshypotesen är diagnostisk, inte vald geometri. Fyra syntetiska testmetoder staged; CI och originalkörning återstår. Tidigare uppgivna originalantal saknar fullständig verifierad körproveniens och får inte användas som fastställda resultat. Kör privat `python -m scripts.satmosaik_anomaly_qa <arkiv>` efter exakt blobkontroll; håll detaljrapport privat. Bekräfta källsemantik och använd separat verifierad landsgräns före geografiskt beslut. Ingen rasterhämtning eller Azure-write.


## 2026-12-14 – Verifierad privat Satmosaik originalkörning

PR #1484 CI success 49400006791. Lokal körning av corner/anomaly QA med fem Python-filer exakt matchande tidigare hämtade main Git blob-SHA: validator eae52bba3d0d5dc3c23ce696508d6b1c8bc2138f, geographic 12930398b0054de209b60253620acc7f6f1978ce, CRS 230830724553a01cae4f4f88041cfa7fa2b44a32, corner 494dcd50c0a619bc239c0d61c4931901011b5193, anomaly 6b79242365ad98652fe32e295cebdf73237848b3. Arkiv SHA256 6e6928cf1d920e0c057f1f5383dd818d234fd280bce35a617a9fce940723755d. 3747 poster; 3714 exakt en giltig ringordning, 33 tre giltiga, noll utan giltig. Referenshypotes giltig 3727; 20 ej giltiga. Privat detaljrapport 53 poster (2016:46, 2019:2, 2021:1, 2022:2, 2024:2), SHA256 9e2eecce46d9fbcb70112f09d9114aaeb324b5c2877c7e0b24a4c195c0234b86, endast lokal temporär lagring; inga detaljkoordinater i GitHub. 434 saknar WKID. Nästa: verifierad landsgräns med källproveniens, jämför alla giltiga ringordningar och båda axelhypoteserna utan automatiskt val; bekräfta källsemantik hos leverantören. Ingen rasterhämtning eller Azure-write.


## 2026-12-15 – Rike live ZIP verified; structural census staged

PR #1512 merged `3fb1eb558041e772dd894038e1c48aa7a3c0b0b5`. Explicitly authorized [Rike audit #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49589603793) completed successfully (job 152703021427, main checkout 3fb1eb5). CI log verified **21/21 Rike tests and 10/10 ZIP/GeoPackage tests**. One ephemeral asset GET for collection `kommun-lan-rike`, item `aktuell`: ZIP exactly **6,005,729 bytes**, observed ZIP SHA-256 `d20aef9375e2c0b06b982806051b21242ce19900d92f0f31bf81a85fbfebc610`, ZIP CRC OK, one GeoPackage **11,042,816 bytes**, SQLite integrity OK. Three feature tables `kommun`, `lan`, `rike`, all declared `MULTIPOLYGON`, geometry column `geometri`, SRS 3006. Source STAC declares **CC-BY-4.0**, but no STAC checksum; observed byte hash is not independent source attestation. The run did **not** count feature rows or verify actual WKB topology, administrative meaning, land boundary, geometric validity or commercial/customer use; it reported `source_authenticity_verified=false`, `land_boundary_verified=false`. Temporary ZIP/GPKG removed, persistent_files=0, Azure writes=0, no publication.

New separate branch `test/satellite-rike-structural-census-20261215` stages optional, bounded **offline header census** for the three observed tables, using read-only SQLite to report only feature counts and aggregate GeoPackage header/SRS/WKB-type/NULL anomaly categories, never feature IDs or coordinates. It deliberately does not validate polygons, holes, administrative boundaries or coastline. Enforce same exact observed three layers and EPSG:3006 declarations; pin observed ZIP SHA-256 (integrity consistency, NOT authority); fail closed if source bytes change. Existing workflow keeps original two authorization gates and adds a third explicit `geometry_census_authorized` checkbox (default false). No automatic live run, new download, Azure write or publication was initiated by the branch. Synthetic regression tests and dedicated offline PR CI staged; results pending.

**Next:** review census PR CI, merge if green, separately authorize one bounded ephemeral main run with the census gate, read real aggregate counts and structural anomalies; review any mismatches before further processing. Then independently verify whether `rike` is an administrative boundary and obtain an explicit, license-checked **land-only** boundary (Topografi 1M remains a candidate, not an accepted source). Only after provenance, validity and shoreline semantics are established run private 3,747-row Satmosaik comparison across all ring and axis hypotheses, preserving 434 missing WKIDs. No pixel work without separate approval.


## 2026-12-15 – Rike header census #5 verifierad; separat topologi-QA staged

[#1514](https://github.com/dahlinrobert-lgtm/Skog/pull/1514) mergad i main (e5ca5ae77fb542d225850366d0291bb4b5917d21). Den uttryckligen auktoriserade [Rike audit #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49592072707), job 152711941419, slutfördes med success. Loggen visar 31/31 Rike-tester, 11/11 ZIP/GPKG-tester och 8/8 extra census-tester OK (50 exekverade). Det färska ZIP-arkivet var exakt 6 005 729 byte, SHA-256 `d20aef9375e2c0b06b982806051b21242ce19900d92f0f31bf81a85fbfebc610` (samma observerade bytes som #4), GeoPackage 11 042 816 byte, SQLite-integritet OK. Strukturell GeoPackage-headerinventering: `kommun` **290/290 header_ok**, `lan` **21/21 header_ok**, `rike` **1/1 header_ok**; **312 totalt och 0 strukturella avvikelser** (ingen NULL, empty-flag, felaktig header, SRS- eller geometritypsavvikelse). Alla tre lagren deklarerar `MULTIPOLYGON`, EPSG:3006. Detta är inte bevis för korrekt polygon-WKB, topologisk giltighet, administrativ semantik eller svensk landyta. Källa STAC CC-BY-4.0 utan oberoende SHA; kundrättigheter ej godkända. Inga beständiga leveransfiler, Azure-writes eller publicering.

Nästa separata branch `test/satellite-rike-topology-qa-20261215` lägger till en **frivillig, read-only GEOS/Shapely-topologigranskning** av exakt den SHA-pinnade aktuella leveransen. Före topologi krävs full befintlig ZIP-, hash- och strukturell census-grind; endast observerade 290 kommuner, 21 län och 1 Rike accepteras. Metoden dekodar GeoPackage-WKB inom byte- och objektsgränser, räknar ogiltiga/trasiga/tomma polygoner, 2D-topologi, giltiga geometrikomponenter, inre ringar och aggregerad giltig area per lager, utan feature-ID, koordinater, union, förenkling eller reparation. Ett topologiutfall med avvikelser ger `requires_review` och fail-closed. Det tillkommer en **fjärde separat manuellt avmarkerad godkännanderuta** `topology_qa_authorized`, och syntetisk PR-CI med `numpy==2.2.6` och `shapely==2.1.2` (versionspinnade, ännu inte hash-låsta beroenden). Ingen livekörning eller ytterligare nedladdning har startats av ändringen. Kod/tester/CI återstår att verifiera på slutlig PR-head.

**Nästa konkreta arbetssteg:** kontrollera ny PR och offline-CI, merge endast om verifierat grön och mergebar. Därefter separat uttryckligt tillstånd för en bounded main-only ZIP-körning med alla fyra kryssrutor; granska de faktiska 312 objektens GEOS-giltighet och area. Kontrollera därefter separat om administrativa Rike-gränsen omfattar vatten; det är **inte** en godkänd land-only-referens. Först efter verifierad källa, korrekt landgräns/attribution, geometrisk QA och leverantörens hörn-/axelbesked får de 3 747 Satmosaik-posterna jämföras privat med alla kandidathypoteser. De 434 saknade WKID-värdena förblir okända. Inga satellitpixlar, Azure-importer eller kundresultat är godkända.


## 2026-12-15 – Rike GEOS topology #6 verified; cross-layer coverage staged

PR [#1517](https://github.com/dahlinrobert-lgtm/Skog/pull/1517) merged (a6d7a2d3bceba8aefa79ce19ef520a078f94ff75). The manually authorized [Rike audit #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49594278103), job 152719893013, completed successfully, with the SHA-pinned 6,005,729-byte current ZIP and the same original SHA256 as runs #4/#5: `d20aef9375e2c0b06b982806051b21242ce19900d92f0f31bf81a85fbfebc610`. Header census still counts 290 kommun, 21 län, 1 rike, zero structural anomalies. All **312/312 WKB geometries passed GEOS is_valid**; no empty, corrupt, Z, invalid-topology, zero-area or count deviations. Areas computed independently per layer equal **531,929.321 km²** (rounded) for all three levels. Kommun: 970 polygon components, 640 interior rings; län: 71, 41; rike: 11, 0. Equality of rounded sums does *not* prove equal union coverage or disjoint administrative polygons. Existing report still says cross_layer_coverage_checked=false, land_boundary_verified=false, administrative_semantics_verified=false, source_authenticity_verified=false and commercial_rights_verified=false. Original ZIP remained ephemeral, no Azure write, no publication.

New branch `test/satellite-rike-cross-layer-coverage-20261215` stages optional, read-only aggregate GEOS union/difference overlay for the exact reviewed three layers, comparing municipal and county unions with Rike (uncovered vs Rike / outside Rike), plus sum-of-areas vs union-area to detect same-layer overlap. This is diagnostic administrative coverage only, NOT water exclusion or a land-only boundary, and does not expose geometries, coordinates or feature IDs. It refuses changed counts (290/21/1), missing/invalid geometry, missing prior SHA/header/topology gates; records aggregate km² and m² under an explicit 1 m² analytical discrepancy tolerance (not cadastral legal cutoff). Fifth separate opt-in workflow checkbox `coverage_qa_authorized` (false by default), with synthetic CI and version-pinned GEOS/Shapely. No automatic live GET, raster, persistence or Azure work initiated. CI and merge are pending.

Next step: verify PR checks and merge if successful. Separately authorize the existing main-only ephemeral Rike workflow with all five gates for one real cross-layer comparison; review gap/overlap totals. Even exact administrative union parity would not establish land-only shoreline. Independently validate a land-only data source and license/attribution, then private 3,747 Satmosaik metadata comparison under explicit CRS/ring/axis hypotheses; 434 missing WKIDs remain unresolved. Pixel/raster work requires separate approval.


## 2026-12-15 – Rike #7 coverage fail-closed; safe diagnostics staged

PR [#1519](https://github.com/dahlinrobert-lgtm/Skog/pull/1519) was merged to main. The explicitly manually authorized [Lantmäteriet Rike ephemeral ZIP audit #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49597167310), job `152730195405`, failed at `Single authorized ephemeral audit`, **not** at CI/offline test setup. All requested opt-ins were present; 50 general Rike tests (optional GEOS tests skipped before installation), 11 ZIP tests, 8 census tests, 9 installed-GEOS topology tests and 6 installed-GEOS coverage tests passed. The live step ended at 2026-12-15 17:03:29Z with exit 2 and a redacted `ERROR: ephemeral audit failed (ValueError)` after approximately 9 seconds. This is **insufficient evidence** to distinguish a real administrative coverage mismatch (`requires_review`) from an exception inside the GEOS overlay: the previous CLI flattened both to the same `ValueError`. No measured real gap, overlap, or area-difference values are yet known for run #7; do not infer them from the synthetic tests. Prior run #6 proved 312/312 individual geometries GEOS-valid and equal rounded areas per layer, but did not check cross-layer unions. Commercial rights, source authority and land-only shoreline remain unverified. Keep all source history and fail-closed behavior.

New branch `fix/satellite-rike-coverage-safe-diagnostics-20261215` implements two fixed, nonzero-exit categories for the already authorized Rike overlay: (1) `measured_difference_requires_review` includes **only** the three allowlisted municipal/county/rike aggregate row counts and finite area/overlap/gap/tolerance metrics, whitelisting every field, never raw WKB, coordinates, feature IDs, URLs, credentials or exception strings; (2) `coverage_computation_incomplete` emits no geometry metrics and identifies the overlay stage without showing exception text. The original source SHA pin, ZIP/GeoPackage integrity, census, GEOS topology, all five manual consent gates, temporary custody and no-write/customer restrictions remain unchanged. The result remains `failed_closed` and exit 2 for both categories; no tolerance relaxation and no automatic acceptance of mismatches. Added synthetic regression tests for sanitization, NaN/infinity, extra confidential fields and thrown exceptions. These changes do not rerun or download source data and require PR CI verification.

**Next concrete step:** review new diagnostics PR CI; merge only if green and reconciled. A new live run requires fresh separate manual authorization for all five gates. Read the resulting fixed-category diagnostic and any aggregate-only data, then investigate actual administrative gaps/overlaps or GEOS calculation problems. Do not equate union agreement with terrestrial land-only boundary; independently verify the land/sea reference and rights before private QA of 3,747 Satmosaik metadata records (434 still missing WKID). No raster/pixel, Azure ingestion or customer publication approved.


## 2026-12-15 – Rike #8 incomplete coverage; operation diagnostics staged

[Run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49599716072), job 152739361458, main 01fb162d, exit 2: coverage_computation_incomplete, aggregate_layers empty, no persistent files, Azure writes or customer publication reported. Installed GEOS topology 9/9 and coverage 7/7 synthetic tests passed; no real coverage metrics or land-only boundary established. PR #1523 distinguishes incomplete computation from measured discrepancy. New branch adds allowlisted operation labels for each layer union, validity, area, directional difference and metric validation; input/unknown fallback, no exception text or partial metrics. Synthetic injected union/difference failures and CLI sanitization tests staged; CI not yet verified. No tolerance change, source repair, new live download or gate change. Next: verify PR CI and merge; separately authorize one main-only run with all five existing gates, inspect operation label before proposing numerical changes. Independent land/water reference and rights, 3747 Satmosaik records (434 missing WKID), and separately authorized pixel pilot remain pending.


## 2026-12-15 – Rike #9 identifies municipality metric guard (no measured coverage result)

[Authorized ephemeral Rike audit #9](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49602043717), workflow head c86b2537, job 152747753846, exit 2 at live step: fixed diagnostic `coverage_computation_incomplete`, operation `kommun_metrics`, aggregate_layers empty, no reported persistent files, Azure writes or customer publication. Offline ZIP 11/11, header census 8/8, installed topology 9/9, coverage 10/10 passed; PR [#1525](https://github.com/dahlinrobert-lgtm/Skog/pull/1525) merged. Municipal union, its validity and directional differences reached the metric guard. The original metric guard rejects nonfinite values, negative geometric areas, or an aggregate `sum(feature areas) - union area` below -0.0001 m². This last value can be affected by floating-point cancellation at national scale; the actual numerical sign and magnitude are **unknown**, and no real mismatch is established. New branch `fix/satellite-rike-aggregate-metric-classification-20261215` only subdivides the fixed redacted failure marker into `metrics_nonfinite`, `metrics_negative_geometry`, `metrics_negative_aggregate`; preserves the -0.0001 m² rejection, 1 m² review tolerance, geometry integrity, five manual consents, no-write/no-publication and no source retention. Tests and PR CI pending. Next: review PR checks; once merged obtain separate fresh authorization for one main-only run to classify the failure without releasing private geometries or relaxing tolerance. Independently validate a land-only boundary and rights; 3,747 Satmosaik metadata rows (434 missing WKIDs) remain pending; pixel/raster separately gated.


## 2026-12-15 – Rike #10 negative municipal aggregate, bounded diagnostic PR

[Ephemeral Rike audit #10](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49603392610), head `9944b01b86e8797543c92f4261edb0d80766f4d0`, job `152752568428`: manually authorized five gates and installed offline coverage tests 11/11 pass, topology 9/9, census 8/8, ZIP 11/11. Live coverage fails closed at `kommun_metrics_negative_aggregate`, with no aggregate layer metrics, no reported persistent files or Azure writes, and no customer publication. Municipality `sum(feature areas) - union area` was less than -0.0001 m², but the *magnitude remains unknown*. Floating-point cancellation is a hypothesis; this is not evidence that overlap/gap is small, that administrative layers match, or that Swedish land-only boundary is verified. Branch `test/satellite-rike-negative-aggregate-bounded-diagnostic-20261215` stages optional, allowlisted **coarse bands only** for negative aggregate magnitude (<1, 1–100, 100–10,000, ≥10,000 m²), using synthetic regressions; it does not change calculation, rejection, 1 m² mismatch review tolerance, original data, consent, no-persist or no-publish restrictions. CI and merge pending. Next: verify offline tests and PR; only after merge and **new explicit authorization** run the five-gate Rike audit once, review fixed magnitude band and design independently validated numerical precision / geometric overlap experiment without clipping or tolerance relaxation. Independently validate land-water reference and commercial rights; Satmosaik metadata QA 3,747 records, 434 missing WKIDs remains separate; no pixel/raster pilot approved.


## 2026-12-15 – Rike #11 bounded negative municipal area, compensated diagnostic staged

[Ephemeral Rike audit #11](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49606053514), workflow head `f3a6bee240d84591d277a1fd0d65d9542dd6b1ab`, job `152762191044`: separately authorized five gates; ZIP 11/11, header census 8/8, topology 9/9 and coverage 12/12 offline tests passed. Live overlay failed closed at `kommun_metrics_negative_aggregate`, with coarse `negative_aggregate_magnitude_band=under_1_m2`, no aggregate layers, no reported persistent files or Azure writes, and no customer publication. Difference `sum(kommun feature areas) - municipal union area` is below -0.0001 m² but has magnitude less than 1 m². This is compatible with floating-point cancellation but does not establish cause, no-overlap, administrative union equality or land-only boundary. Staged branch `test/satellite-rike-fsum-independent-safety-diagnostic-20261215` calculates Python `math.fsum` from original GEOS feature area scalars **only after the same negative guard has already failed** and emits fixed `independent_sum_verdict` (`still_negative`, `nonnegative`, `nonfinite`) through sanitized failure output. The original `sum`, negative rejection at -0.0001 m², coverage tolerance 1 m², five separate manual gates, SHA pin, no-persist, no Azure and no customer disclosure remain intact. This is a second summation algorithm on the same GEOS area operands, **not an independent geometric overlap validation**. CI and merge are pending; no fresh source download is staged. Next: review PR checks and merge only if green; obtain **new manual authorization** for another five-gate Rike run to classify precision effect; then plan genuine geometric intersection-based overlap checks and separate independent terrestrial/sea reference. Rights and private Satmosaik metadata QA (3,747 records; 434 without WKID) remain pending; pixel pilot requires separate consent.


## 2026-12-15 – Rike #12 compensated sum still negative; direct geometric overlap diagnostic staged

[Ephemeral Rike audit #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49607407928), head `8c5ac67692b0eb77a472b4ef4dd426bf95e9f880`, job `152767055339`: independently authorized five gates. Offline ZIP 11/11, header census 8/8, topology 9/9, coverage 12/12 passed. Live audit failed closed with `kommun_metrics_negative_aggregate`, `negative_aggregate_magnitude_band=under_1_m2`, `independent_sum_verdict=still_negative`, no aggregate layers, no reported persistent files or Azure writes, and no customer publication. `math.fsum` of the same GEOS scalar areas did not resolve the less-than-1m² negative difference, but neither approach establishes true geometric overlap. New branch `test/satellite-rike-direct-overlap-diagnostic-20261215` stages a read-only, bounded GEOS direct pairwise municipal intersection-area diagnostic executed *only after* original negative guard fails. It emits only a fixed classification (`no_positive_area`, `positive_under_1_m2`, `positive_at_least_1_m2`, or `incomplete`), preserving fail-closed exit 2 regardless of result, original source, negative guard -0.0001 m², mismatch tolerance 1 m², all five fresh manual consents, SHA custody, no persistence/Azure/customer actions. Bounding-box rejection only skips disjoint pairs, never claims positive overlap; GEOS errors yield `incomplete`. Synthetic tests are staged; CI/merge pending. Pairwise intersection verdict can identify overlap but is not land-only boundary verification, geometric equivalence, or commercial-rights clearance. Next: verify offline CI; merge only if green; require new explicit authorization for one main-only Rike audit, inspect fixed category, then independently assess union/gap and land-water reference. Private Satmosaik metadata QA (3,747 records, 434 missing WKIDs) and separately authorized pixel pilot remain pending.


## 2026-12-15 – Rike #13 direct municipal intersections zero; gated cross-layer comparison staged

[Ephemeral Rike audit #13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49608520568), head `1777de58233ed51567e6258c9d2c060adf29d346`, job `152771098648`: five manual gates authorized; ZIP 11/11, header census 8/8, topology 9/9, coverage 14/14 installed offline tests passed. Live audit failed closed at `kommun_metrics_negative_aggregate`, `negative_aggregate_magnitude_band=under_1_m2`, `independent_sum_verdict=still_negative`, `direct_overlap_verdict=no_positive_area`; aggregate_layers empty, no reported persistent files or Azure writes, customer_publication false. Pairwise intersection area between the reviewed municipalities is zero in this GEOS run. This supports but **does not prove** numerical cancellation. The original negative metric gate still precludes cross-layer coverage completion, and there is no land-only reference or commercial-rights clearance. Branch `test/satellite-rike-cross-layer-difference-after-negative-20261215` stages a read-only, all-directions union difference diagnostic on the already constructed municipality, county and Rike unions, **only after** the negative guard fails. Strict whitelist returns `all_within_1_m2`, `difference_over_1_m2`, or `incomplete` with no raw metric, WKB, coordinates, feature identifiers, URL or exception text. Fail-closed exit 2, negative guard -0.0001 m², mismatch tolerance 1 m², source/SHA, gates, ephemeral/no-write/no-customer restrictions remain unchanged. Synthetic regression cases and tampering tests staged; CI not yet verified. Next: review PR checks and merge only if green; obtain fresh manual authorization for one main-only Rike audit to learn fixed cross-layer difference classification. Irrespective of classification, do not claim independent land-water boundary, source authority or customer permission; separately plan private QA of 3,747 Satmosaik metadata records (434 lacking WKID); raster/pixel requires separate approval.


## 2026-12-15 – Rike #14 cross-layer agreement, strict geometric overlap admission staged

[Ephemeral Rike audit #14](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49617693132), main workflow head `8fe29da318ec71a1693d84a30b8d813af9bb2cfd`, job `152804097773`: five gates manually authorized. Offline ZIP 11/11, header census 8/8, topology 9/9 and coverage 16/16 pass. The live audit reports `cross_layer_difference_verdict=all_within_1_m2` for municipality and county unions versus Rike in both directions, `direct_overlap_verdict=no_positive_area` for municipalities, `independent_sum_verdict=still_negative`, `negative_aggregate_magnitude_band=under_1_m2`. Original `kommun_metrics_negative_aggregate` failed closed (exit 2), no aggregate layers, no reported persistent files/Azure writes, no customer publication. Geometric evidence supports administrative union agreement *within the pre-existing 1 m² review tolerance*; it does not verify terrestrial shoreline, authoritative dataset semantics, legal rights, or independent GEOS numerical accuracy. No exact negative area was released.

Branch `fix/satellite-rike-verified-zero-overlap-negative-sum-20261215` stages a **narrow admission rule** for the formerly fatal negative scalar `sum(feature areas) - union area` only if its absolute magnitude is **strictly below** the existing 1 m² tolerance AND bounded direct GEOS pairwise intersections give `no_positive_area` AND the bidirectional three-layer comparison gives `all_within_1_m2`. This is a geometry-based interpretation, **not an increased tolerance or blind clamp**. Original signed scalar stays untouched; `negative_sum_verified_geometrically` is an explicit boolean in each layer report, and `within_layer_overlap_m2=0` derives from separately observed zero-area intersections only in the qualified branch. Missing/positive overlaps, incomplete overlay, magnitude ≥1 m² or failed cross-layer comparisons still fail closed. No geometry modification, credentials/asset/SHA change, authorization relaxation, persistence, Azure write or customer publication. Synthetic test regressions staged; CI is **not yet verified**, and the PR is not merged. Next: validate CI and inspect amended code; merge only if green; obtain renewed five manual authorizations for a main-only ephemeral run to test actual multi-layer completion. Customer publication still forbidden and independent land-water boundary, commercial rights and 3,747 Satmosaik metadata QA (434 missing WKIDs) remain pending; pixel/raster separately gated.


## 2026-12-15 – Rike #15 complete administrative coverage verified; land/water feasibility review

[PR #1531](https://github.com/dahlinrobert-lgtm/Skog/pull/1531) merged as `0f2fb54fb1a159a6472c41125e79f39b350c4a16`. [Rike audit #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49643750644) is completed/success, manually dispatched on main at that exact commit, job 152897415978. Logs: initial Rike suite 72 discovered (29 optional GEOS skips), ZIP 11/11, header census 8/8, installed topology 9/9 and coverage 20/20 passed. Final `complete_ephemeral_audit` / `complete_coverage_qa`; 312/312 headers and GEOS-valid geometries (290 kommun, 21 lan, 1 rike), zero structural and topology anomalies, EPSG:3006. One 6,005,729-byte ZIP, SHA-256 `d20aef9375e2c0b06b982806051b21242ce19900d92f0f31bf81a85fbfebc610` unchanged; ZIP CRC and SQLite integrity OK. For all three layers, sum and union area reported as 531929.320885 km², uncovered and outside Rike 0.000 m² (rounded), within existing 1 m² tolerance. Kommun and lan both used `negative_sum_verified_geometrically=true` with direct geometric zero overlap; Rike false, arithmetic residual 0.006 m² (one feature, not evidence of actual internal overlap). No geometry repair. Coverage checked=true in coverage subreport; land boundary, water exclusion, administrative semantics, source authenticity and commercial rights remain false. Source declares CC-BY-4.0, not independent source attestation or customer rights clearance. Logs report one download, zero persistent files/Azure writes, no customer publication.

Next phase: [land/water reference feasibility and acceptance protocol](SATMOSAIK_LAND_WATER_REFERENCE_PLAN_20261215.md). Public product documentation identifies CC0 Topografi 50 vektor as a preferred **candidate for approximate metadata footprint QA**, with explicit mapped water types, not an accepted precise land mask. Topografi 1M is too generalized for final shoreline validation. SCB 2026 land/water statistics offer a separate aggregate check but use related Lantmäteriet data; Topografi 10 is finer and subject to separate reviewed access/terms. No new order, source credential use, download, source geometry processing, code change or production action performed in this phase. Next concrete step: project owner separately approves a bounded single coastal county Topografi 50 pilot and confirms delivery scope/size, or provides a privately obtained authorized GeoPackage; then stage and test offline schema/class custody gates before processing. Do not select or repair Satmosaik CRS/ring order from land overlap alone; preserve 434 missing WKIDs among 3,747 records. Pixel/raster, Azure and customer publication remain separately barred.


## 2026-12-15 – Topografi 50 Norrbotten pilot preparation authorized; synthetic fixture contract staged

Project owner explicitly approved **preparation only** of a single county pilot, Norrbotten (county code 25), on 2026-12-15. Rike #15 and docs [#1533](https://github.com/dahlinrobert-lgtm/Skog/pull/1533) are verified/merged. Public [Topografi 50 product delivery documentation](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/atkomst-och-leverans.html) confirms county deliveries, GeoPackage, EPSG:3006, per-theme files plus JSON metadata, CC0 and ordering via Geotorget. [Mark code list](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/informationsinnehall/tema-mark.html) reviewed; exact documented code/name pairs only, unknown numbers stop. Actual scope/file list, delivery byte size, exact layer/column definitions and license/credentials of a particular delivery still unverified; no order, authenticated request, real geodata download or persistence performed. Land/water reference plan: [SATMOSAIK_LAND_WATER_REFERENCE_PLAN_20261215.md](SATMOSAIK_LAND_WATER_REFERENCE_PLAN_20261215.md).

Separate branch stages `scripts/topografi50_pilot_fixture.py`, **synthetic-only, no CLI or real source loader**, with explicit fictional delivery format, expected SHA-256, strict two-member bounded ZIP/CRC, scope/type checks, in-memory SQLite integrity/schema, GeoPackage header/CRS and class-pair census. Counts are aggregate only; cap 2 MiB archive, 1 MiB/member, 128 features, 64 KiB/geometry is a tiny fixture budget, not real county size. Synthetic GEOS partition uses explicit synthetic reference; clip inside, keep outside separate, actual pairwise positive overlap rejected, missing and mapped unknown separate from land; no geometry repair nor imported 1 m² Rike acceptance criterion. Known glacier is separate. Real input schema, actual delivery custody, scalable real overlay, empirically justified tolerances and SCB comparison are not implemented or validated. Local Python 3.12.16: 17 unittest methods discovered, 12 passed and 5 GEOS-specific skipped because Shapely unavailable. New PR-only CI requires numpy 2.2.6/Shapely 2.1.2 (version-pinned as existing Rike CI, not hash-locked), then all 17 methods. Remote CI pending. No new live data or production paths.

Next: validate PR CI and merge if green; project owner supplies authorized private delivery metadata (exact scope, mark-theme file(s), byte size and license), or explicitly authorizes bounded Geotorget order and separate size review before download. Only then implement real delivery-specific read-only GeoPackage/ZIP/schema gates against verified bytes. Do not equate synthetic results with Swedish land boundary, real source quality or rights. No whole-country download, Azure writes, raster/pixel or customer publication approved.


### Uppföljning 2026-12-16 – separata administrativa och markbaserade footprint-mått (syntetiskt)

Kommun, Län och Rike besvarar den administrativa täckningen; Rike #15:s 531929.320885 km² är inte verifierad landyta. Topografi 50 tema Mark är en separat, generaliserad geometrisk klassreferens (inte oberoende myndighetsmätning eller precision vid strandlinjen). Den behövs bara som komplement för land-/vatten-QA, inte för administrativ tillhörighet, och den bevisar varken faktisk pixelobservation, datum eller CRS/hörnordning. [Markklasser och generalisering](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/informationsinnehall/tema-mark.html).

Ny syntetisk funktion `audit_footprint_fixture` i befintlig fixture-modul: för en enskild footprint bevaras yta inom/utanför den administrativa referensen, land, hav, sjö, vattendragsyta, anlagt vatten, glaciär, explicit okänd klass och oklassificerat gap inom referensen. Utanför referensen är inte automatiskt vatten. Full referenspartition kontrolleras först för positivt överlapp; inga reparationer, geometridata i utdata eller hypotesval. Syntetisk numerisk kontroll av areapartition är inte en tolerans för verklig data. Sex nya geometriska testmetoder (kust, gränsberöring/disjunkt, separata klasser/gap, två alternativ utan hypotesval, överlapp utanför footprint, ogiltig footprint/ändrat arkiv). Lokalt 23 upptäckta, 12 godkända och 11 GEOS-tester överhoppade (Shapely saknas); befintlig dedikerad PR-CI ska verifiera alla 23 utan skips. Ingen verklig geodata eller kundrättighet verifierad.

Nästa: granska CI före merge. Följ separat leveransinventering [#1547](https://github.com/dahlinrobert-lgtm/Skog/pull/1547); projektägaren tillhandahåller privat leveransmetadata eller bekräftar avgränsad länsleverans och därefter separat resursbudget/auktoriserad hämtning. Inget nationellt uttag, autentiserat anrop, ny datahämtning, Azure, pixel/raster eller kundpublicering godkänns av de syntetiska testerna. Saknade WKID och samtliga giltiga hypoteser bevaras.

### 2026-12-17 – real mark class census succeeded; documented mapping and bounded geometry-prefix gate

- #1614 merged at `e3ef247514173d793e06e16a7f5b2aa5dcc5a36a`; corrected synthetic CI [50110880059](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50110880059), Snapshot [50110880004](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50110880004), UI [50110880043](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50110880043) successful. Owner supplied successful Windows JSON `local_norrbotten_mark_class_census_complete`: 418,949 mark objects, 17 unique exact code/name pairs, zero null codes/labels, no geometry values selected. Same archive/member hashes and CRC32 as #1612, temporary cleanup true and original preserved, no network by inventory. Counts: 2631=218, 2632=96,433, 2633=5,940, 2634=42, 2635=318, 2636=8, 2637=114, 2638=567, 2639=227, 2640=233,076, 2642=10,611, 2643=30, 2644=6,742, 2645=47,928, 2646=666, 2647=15,956, 2648=73. No new or conflicting codes; sum exactly 418,949. No supplier authentication, full integrity or geography accepted.
- Re-reviewed public [Topografi 50 2026.05 product documentation](https://geotorget.lantmateriet.se/dokument/projects/topografi-50-nedladdning-vektor/released/2026.05/) and [Mark code list](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/informationsinnehall/tema-mark.html) using indexed provider page (direct open of Mark page unavailable; indexed exact 17 entries returned; not claiming version pin for user's delivery). Actual code/name pairs match prior synthetic CLASSES exactly. Use documented conceptual mapping scoped to this candidate: land 315,925 objects, sea 218/lake 96,433/river 5,940/artificial_water 42 (surface water 102,633 total), glacier 318 separately, mapped_unknown 73 separately. Counts NOT areas. Code 2641 absent, new or mismatched code/name stops. Glacier is distinct from water and ordinary land per prior policy; 2648 not positive land/water or automatic outside-country mask, must be spatially checked. Generalized product (e.g. minimum mapping sizes, narrow streams are linear) is not exact cadastral/coastline or pixel-level ground truth. Other theme tables not mutually exclusive base classes. CC0 public product terms previously verified; data-quality/customer release remains blocked.
- Stage `scripts/topografi50_local_mark_headers.py`: exact class map and count pin, parity test with prior synthetic mapping, same owner-local explicit temp copy/hash/CRC/member SHA/custody and cleanup gates. SQLite read-only authorizer selects two class columns plus typeof/length/substr prefix of geom (49-byte output at most, SQLite may access full BLOB internally; 64 MiB BLOB limit, 240s scan timeout and 50M VM operations; batch 4096). Root checks standard GPKG magic/version, reserved/extended/empty flags, 2D envelope absent/XY finite ordered (not actual bounds), signed header SRS=3006, independent WKB byte order, 2D MultiPolygon root and positive plausible component count; no complete WKB decode, topology, coordinate/coverage/area validation or repair. Anomalies counted by fixed reason, nonzero exits 2, no acceptance; unknown/mismatched classes, count drift, budgets, or pin mismatch fail closed. No coordinates/geometry exported; only aggregate counts, max observed BLOB byte length and issue/header envelope tallies. OGC header basis https://www.geopackage.org/spec110/ and https://www.geopackage.org/spec131/ . No source writes/new orders/network/cloud or customer publication; not adversarial sandbox. Temporary cleanup normal only, abnormal exit may leave copy.
- Ten synthetic header tests passed locally Linux: prior class parity/counts, both byte orders/with or without envelope, malformed flags/SRS/root/count/envelope, missing/nonblob, budget, pinned member, count drift, deadline cleanup, aggregate failure status and success. Full Linux/Windows CI required. [Owner-local geometry prefix runbook](SATMOSAIK_NORRBOTTEN_LOCAL_HEADERS_20261217.md). Next run after green CI and merge, return aggregate JSON. Then separately stage full bounded geometry parser/GEOS validity and independent Rike county reference overlay (no automatic acceptance or tolerance inherited from earlier Rike audit).

### 2026-12-17 – owner-local mark schema census succeeded; bounded class-pair census staged

- #1612 merged at `472e40138346e61ca8d2f71a040ac592e98a3735`; [Topografi 50 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50108310156) Linux 128 passed/1 Windows-only skipped, Windows 32 passed/1 POSIX-only skipped; [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50108309984) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50108309982) successful. Owner supplied successful Windows metadata JSON `local_norrbotten_mark_schema_census_complete`. Archive 496,204,873 bytes SHA-256 `9d7a6000151b5e8b6455b43bd3f272a66d3b84b3a64cc68965db4aae14194b83`, member 1,105,272,832 bytes CRC32 `310b3284`, new observed extracted-member SHA-256 `c77f358adbc0edea0b435023114c003f286cd1ffbfc94e7130c84f63189cbf23`; GPKG user_version 10200, SQLite 3.49.1, four declared feature tables/27 columns, zero other contents, zero feature rows read, temporary copy cleaned, original preserved, zero inventory network calls. All four declare EPSG:3006 (srs_id 3006), geom, z=m=0: mark MULTIPOLYGON (9 columns), markkantlinje MULTILINESTRING (6), sankmark MULTIPOLYGON (6), markframkomlighet MULTIPOLYGON (6). Common fields fid, geom, objektidentitet, skapad, objekttypnr MEDIUMINT, objekttyp TEXT(255); mark also vattenytaid TEXT(36), hojd_over_havet TEXT(20), reglerat_vatten TEXT(255). Owner-reported metadata is not actual geometry/CRS verification, full DB integrity or supplier identity; all acceptance flags remain false.
- Stage explicit owner-local bounded class census only for table mark, recheck observed archive size/SHA/CRC/member SHA plus schema (geom MULTIPOLYGON, EPSG:3006, z=m=0, ordinary class columns), same temporary private copy and rehash/cleanup boundaries as #1612. New `scripts/topografi50_local_mark_classes.py` leaves earlier pinned code unchanged, uses metadata reader and independent read-only SQLite connection with query_only/trusted_schema OFF and authorizer permitting only two mark class columns. Stream SELECT of objekttypnr,objekttyp in batches of 4096; Python exact pair counts, retain nulls/empty labels/multiple labels per number, max 5,000,000 rows, 256 distinct pairs, 120s class progress deadline and 50M SQLite VM operations; refusal, never partial-as-complete. No feature IDs, dates, water IDs, geometry values or other tables selected for class data. No mapping inferred, no geometry, area totals, full SQLite integrity, publication, source writes or Geotorget/Azure access. A copy may remain after abrupt termination; normal cleanup only unique work copy. Not a hostile-data sandbox.
- Eleven new synthetic class-count tests passed locally (21 combined class+schema tests, all passed). Conflicting label pairs, nulls, invalid class data, wrong member hash, CRS/schema mismatches, row/pair/deadline limits, empty and missing confirmation covered. Windows and full pinned synthetic CI required. [Owner-local class census runbook](SATMOSAIK_NORRBOTTEN_LOCAL_CLASSES_20261217.md). Next: after green CI and merge, run against same local candidate, return aggregate JSON only; review actual pairs against supplier product specification and explicitly choose land/water/unknown classifications before geometry/coverage gate. Separate sankmark, markframkomlighet, markkantlinje must not be added as mutually exclusive base area categories without evidence. No accepted reference, country completeness, customer release.

- Initial PR #1614 head Windows CI [50110300588](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50110300588) failed deadline regression: active SQLite cursor retained Windows file handle after connection.close, temporary cleanup raised WinError 32. Correct explicit cursor finalization before connection close on success and all refusal paths; deadline regression asserts original-only directory. Local 11/11 rerun passed, corrected Windows CI required; no budget/guard weakened.

### 2026-12-17 – real Norrbotten member CRC succeeded; temporary metadata-only GeoPackage census staged

- #1610 merged at `1a080cdc212328a04767f1e7223f8ff35e2ae181`; Topografi 50 CI [50106496309](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50106496309), Snapshot [50106496262](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50106496262), customer UI [50106496344](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50106496344) successful. Owner supplied successful Windows JSON `local_norrbotten_mark_candidate_crc_complete`: 496,204,873 archive bytes; 1,105,272,832 member bytes read; CRC32 `310b3284`; pinned SHA-256 `9d7a6000151b5e8b6455b43bd3f272a66d3b84b3a64cc68965db4aae14194b83` before/after; stable native identity, write/delete sharing denied, original preserved, no extraction or network requests. CRC true, supplier checksum/identity, actual GeoPackage, geography and acceptance false. Owner-provided aggregate evidence not independently reproduced on binary.
- Next staged tool `scripts/topografi50_local_mark_schema.py`: explicit owner confirmation for a single bounded TEMPORARY private member copy under fixed local source parent, requires free bytes >= 1,105,272,832 + 1 GiB reserve, fixed output basename, exclusive creation, pinned ZIP structure/size/hash/CRC, copy digest and stable read-only handles, rehash before/after SQLite, reject unexpected sidecars; delete only unique temporary copy on normal completion/failure (abrupt process termination may leave copy). No source alteration, credentials, geodata downloads/exports, network calls, cloud or publication. SQLite mode=ro (not immutable), trusted_schema OFF, query_only ON, authorizer limited to metadata reads and table metadata PRAGMAs, size/row/column/VM progress budgets, no feature rows, no class values, no geometry, no extension loading. Modern GPKG application ID, 1.x user version and rollback-format header required; failure does not prove corrupt legacy/WAL dataset. OGC schema reference https://www.geopackage.org/spec/ and SQLite https://sqlite.org/uri.html and https://www.sqlite.org/pragma.html . Not a security sandbox, full SQLite integrity check, complete GeoPackage conformance or adversarial immutability claim. Census reports feature tables, declared types/geometry columns, declared SRS, field names/types and non-feature contents count; no record data. Unknown schema/class mappings remain pending.
- Ten new synthetic local Linux tests passed (including private copy cleanup, incorrect header, inconsistent SRS, feature/metadata views, missing geometry field, size/name/confirmation/disk refusals). Real Windows execution pending, synthetic Linux/Windows CI required. [Owner-local metadata runbook](SATMOSAIK_NORRBOTTEN_LOCAL_SCHEMA_20261217.md). Next merge only after green CI, run explicitly on existing candidate, return metadata-only JSON; validate declared schema and choose eligible class fields before separately staging bounded class census and geographic QA. No accepted reference, country completeness or customer release.

### 2026-12-17 – owner-local Norrbotten ZIP inventory succeeded; bounded CRC gate staged

- Owner supplied aggregate JSON from the merged #1604/#1607 Windows run: `local_norrbotten_mark_candidate_inventory_complete`, exact locally observed 496,204,873 bytes (473.2178 MiB, consistent with rounded 473.2 UI), SHA-256 `9d7a6000151b5e8b6455b43bd3f272a66d3b84b3a64cc68965db4aae14194b83`, one central member, one file, one GPKG filename candidate, declared expanded bytes 1,105,272,832. Two local hashes equal, native stable identity, write/delete sharing denied, original preserved, no extraction or network requests by inventory. Evidence is owner-provided output, not independently reproduced on the actual binary. CRC, GeoPackage content, geographic scope, supplier checksum/identity, adversarial immutability and accepted reference all false. No data or credentials uploaded. The operator-declared length and matching hash are a local candidate pin, not independent supplier authenticity/completeness.
- Stage `scripts/topografi50_local_mark_crc.py` with exact observed archive length, SHA-256, one GPKG filename candidate and exact declared member size pinned. Explicit owner-local confirmation required; same fixed-drive, read-only handle and stability checks. Stream exactly the one member in bounded chunks, compare ZIP CRC and byte count, recheck pinned archive digest and stable identity. Progress each 256 MiB. No disk extraction/member copy, SQLite open, geodata transfer, cloud write, new order or publication. This proves only a successful bounded member read and CRC against the pinned local candidate (not canonical ZIP structure beyond prior checks, supplier checksum, valid SQLite/GeoPackage or geographic quality).
- Nine new synthetic regressions including corrupted stored member with recomputed candidate digest, wrong size/hash/member count/expansion, second-hash change and confirmation/name refusals. Local Linux: 23 combined local mark tests, 22 passed/one Windows-specific skip; new Windows and full pinned synthetic CI required. Stage instructions [local CRC runbook](SATMOSAIK_NORRBOTTEN_LOCAL_CRC_20261217.md). Next: merge only after green CI, run explicitly on same local file, return aggregate JSON only; then separately design a bounded temporary private GeoPackage copy/schema/class census with disk and SQLite safety gates. Actual CRC not yet run; no geographic, national-reference or customer acceptance.

### 2026-12-17 – Norrbotten original mark delivery reported; merged local inventory ready

- #1604 merged into main at `d336edb00c943dbdda28bfff1a3cd20e247004bf`. Corrected head `8ec759964ac395697859099ad49ec034c29cba39`: [Topografi 50 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50101300345) Linux 109 passed/1 Windows-only skip; Windows 13 passed/1 POSIX-only skip, including native same-ID and write/delete sharing denial. [Snapshot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50101300367) and [customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50101300438) passed unchanged. Earlier independent Snapshot contention failure was not suppressed.
- Owner explicitly confirms `mark_ln25.zip` is the original Geotorget file. Owner-provided screenshot of Topografi 50 Nedladdning, vektor, shows `mark_ln25.zip` at 473.2 MB (rounded UI value), updated 2026-10-17; other county-suffixed files include `hydrografi_ln25.zip` at 31.4 MB and `uttag_ln25.json` at 10.4 kB. Scope of the reported original delivery is county 25 (Norrbotten), not the separate national mark ZIP. Keep personal identifiers, account/order identifiers and screenshots out of public GitHub. No direct supplier API verification, exact supplier byte count, supplier checksum, geographic content or OneDrive binary access has been established. Owner attestation plus screenshot supports provenance, not cryptographic or geographic proof. No automatic reuse of national order/secret; no new transfer or broader acquisition.
- Next: use the existing private county file only. [Owner-local inventory runbook](SATMOSAIK_NORRBOTTEN_LOCAL_RUN_20261217.md) prepares a fixed local non-sync folder, downloads only three commit-pinned Python source files from the public repo and verifies their SHA-256, then launches the existing read-only county inventory using the local observed exact byte size (1..1 GiB). No additional packages, credentials, geodata download by script, CRC, extraction, cloud write or source mutation. The three-file isolated invocation was exercised on Linux using a synthetic ZIP and mismatched-size negative control; actual owner Windows run remains pending. Operator must return only aggregate JSON. Exact source size/checksum, if available, is separate evidence; local two-pass digest alone cannot prove supplier authenticity or completeness.
- Next after successful owner-local inventory and evidence review: separately stage bounded member CRC and GeoPackage schema/class census; do not infer land/water quality, county geometry, national coverage, customer approval or publishability from the inventory. Preserve the existing national evidence for the later national-reference decision. No need to retry national mark transfer to start this county pilot.

### 2026-12-17 – Norrbotten mark candidate reported in private OneDrive; Windows custody correction staged

- Owner reports a private OneDrive file `mark_ln25.zip`, shown as approximately 473 MB in the screenshot. Exact bytes, original Geotorget delivery/order scope, checksum, archive contents and county identity are not independently verified. Connector lookup did not find the private file and the attempted folder lookup returned 404; no binary access/download or public sharing. County code 25 is a candidate inferred from filename, not evidence of geographic coverage. This is a more bounded route to the already-authorized Norrbotten pilot if original delivery scope can be confirmed; no need to repeat the failed national transfer for this pilot. Preserve the national inventory mode and prior evidence separately.
- PR #1604 initial head `fd19bab8a584e92375b2a641d8a69575125b3343`: synthetic Topografi 50 run [50098883854](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50098883854) Linux offline job 154464857449 passed; Windows job 154464856577 failed two candidate tests at the initial stable-identity check (`local_source_changed`); the exact mismatching field was not logged. No evidence of actual file mutation. Independently, Snapshot storage tests run [50098883986](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50098883986) failed the 8-reader managed multiprocessing CAS test (no successful reads, observed lock timeout 5005.9 ms); no changes to that test or its guards. Customer UI passed.
- Stage a Windows-specific native custody comparison: read-only `CreateFileW`, read sharing only, open reparse point without following it; `GetFileInformationByHandleEx` native volume/128-bit file ID, size, timestamps and link count; compare original open handle with re-opened name using same native API, reject non-disk/directory/reparse/offline/delete-pending/multiply linked or invalid identity. Refusal of normal write/delete sharing and repeated stable checks are not a claim of adversarial immutability or independent supplier authenticity. POSIX stable stat path/handle comparisons retained. Microsoft API references: https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew and https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getfileinformationbyhandleex .
- Add separate owner-local county mode: literal filename `mark_ln25.zip`, explicit confirmation, exact operator-declared bytes in 1..1 GiB (no conversion from rounded screenshot size), fixed local drive, same bounded ZIP central-directory inspection and two equal SHA-256 reads, original read-only file retained. A size obtained only from local file metadata is an observed candidate size, not independent supplier size/completeness. Output marks `county_scope_verified=false`, `supplier_delivery_identity_verified=false`, `supplier_checksum_verified=false`, `accepted_reference=false`, `county_pilot_verified=false`. No CRC, extraction, GeoPackage schema or geometry QA, download, upload, new order, cloud write, customer output or land/water reference acceptance.
- Local Linux synthetic validation: 110 discovered, 98 passed, 12 skipped (11 optional GEOS, one Windows-native); Windows verification remains dependent on PR CI. Exact scope/size and actual county archive are not yet tested. Next: require green CI, merge #1604, confirm original county order/selection and exact supplier bytes if available, make a private fixed local copy outside the OneDrive sync tree, obtain exact local bytes (compare supplier bytes if available), then run from merged main with the local Python installation: `py -3.12 -B -m scripts.topografi50_local_mark_inventory --confirm-local-norrbotten-mark-inventory --expected-bytes <exact-integer> "<absolute-local-path-to-mark_ln25.zip>"`. Return only the aggregate inventory JSON; do not share the archive or actual credentials. A subsequent bounded offline CRC/schema/class/geometry gate requires review of that evidence and is not authorized by successful inventory alone.

### 2026-12-17 – national mark #4 truncated; prepare owner-local candidate inventory instead of another runner transfer

[PR #1599](https://github.com/dahlinrobert-lgtm/Skog/pull/1599) verified merged at `4eb3851e0bbe7de9fa781baec6a9397e9937285f`; exact PR head `6c4a0cf71617a03850f669e83239f8e7a526f08c`, [synthetic CI 49917686838](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49917686838), job 153847666431, pinned NumPy 2.2.6/Shapely 2.1.2 and 96/96 passed. UI 49917686958 and Snapshot 49917686783 completed/success. Main [national mark inventory #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49919159959), [job 153852845655](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49919159959/job/153852845655): 19/19 probe + 29/29 acquisition methods passed; four pre-asset metadata reads completed. 10,800-second asset budget; valid headers/body, transfer began 2026-12-16 22:18:54 UTC. At 2026-12-17 00:01:23 UTC, body returned EOF before expected size; failed_closed/asset_truncated, exit 2, 6149.0 s (102 min 29 s), exact received and written 2,308,659,874 of expected 2,533,598,293 bytes (91.1218%; 224,938,419 missing, ~375,453 bytes/s observed). No post-asset metadata reads or retry reached, no valid complete SHA/ZIP census, and no evidence of a budget timeout or definitive network/supplier cause. Partial temporary bytes not retained for replay; no successful cleanup report. #3's complete transfer remains transport evidence only, not accepted source. Do not start another identical national runner transfer automatically.

Staged offline alternative: `scripts/topografi50_local_mark_inventory.py`, standard library only, owner-supplied absolute exact `mark_sverige.zip` from existing authorized order on trusted, quiescent local non-synced storage; on Windows require fixed drive per [GetDriveTypeW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getdrivetypew), reject UNC/device/remote and symlink/reparse/offline indicators, nonregular and multiply linked files, wrong exact size. No new order, remote request, credentials, data upload, source write/copy/delete, extraction or member reads. One read-only handle; bounded exact-length SHA-256 read, central inventory using existing ZIP/ZIP64 checks on same handle and bounded central reader (also reused by existing live inventory), second exact-length SHA-256 read, observed file identity/size/mtime/ctime/link count and path stability checked around stages. This detects ordinary changes, not a mandatory lock or adversarial immutability; Windows fixed drive is not proof of no cloud sync, and non-Windows filesystem type not independently pinned. Sanitized aggregate counts and SHA only, no path or member names; `local_mark_candidate_inventory_complete` is explicitly not accepted reference, supplier delivery identity or independent supplier checksum proof. No CRC, GeoPackage, mark classes, geometry, Azure, pixel/raster or customer publication.

Local Python: 57/57 targeted tests passed; full Topografi suite 105 discovered, 94 passed, 11 optional GEOS skipped locally. Synthetic tests include wrong size and path/confirmation, no network/ZIP member access, hardlink/symlink, observed mutation, two-hash mismatch, unsafe member names, bounded central read and sanitized CLI. CI YAML parsed; PR-only pinned topology Linux job plus Windows local synthetic job staged, remote CI pending; no real user file examined. Windows link-creation tests may skip if unavailable; no Windows production custody claim.

**Next:** await owner selection; recommend manually obtain only `mark_sverige.zip` from already authorized Geotorget order in the browser (no new order or additional assets; if owner already has file, do not download again). Owner stores it on a trusted local fixed drive outside synced folders, e.g. under `%LOCALAPPDATA%\\Skogssikt\\Topografi50Pilot`, and keeps completed origin/delivery info privately. After green CI and merge, from the updated repository root run `py -3.12 -B -m scripts.topografi50_local_mark_inventory --confirm-local-mark-inventory "$path"` (PowerShell `$path` set to actual absolute local ZIP path); share sanitized final JSON only, never raw archive, credentials, path, token or order ID. No live retrieval started by this preparation. If owner prefers smaller county delivery, review that route separately before ordering. Next review source custody/delivery identity evidence and separately authorize extraction/CRC/GeoPackage/Norrbotten-only QA. Do not substitute local exact size/hash for verified delivery identity or national land-water reference.

### 2026-12-16 – national mark #3 transferred exact full size; post-download metadata transport failure

[PR #1576](https://github.com/dahlinrobert-lgtm/Skog/pull/1576) verified merged at `fb82eb31ae7c2296053f06c77dd5d5a58a763be1`; exact PR head `277b339892165b9fed3fc4e73f3fa438564f38b4`, [synthetic CI 49892474535](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49892474535), job 153756837253, pinned NumPy 2.2.6/Shapely 2.1.2 and 89/89 passed. UI 49892474455 and Snapshot 49892474762 completed/success. Main [national mark inventory #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49892963621), [job 153760248391](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49892963621/job/153760248391): 17/17 probe + 24/24 acquisition offline methods passed. Actual asset selected 10,800-second budget, request 20:10:18 UTC, complete body and local flush at 21:55:37 UTC, stream_complete at 21:55:38 UTC, elapsed 6320.0 s (105 min 20 s), received AND written exact 2,533,598,293 bytes (100%, ~400,886 bytes/s, 4480 s/74 min 40 s remaining in asset budget). Final 21:56:03 UTC failed_closed/transport_failed, exit 2, ~25.6 s after stream_complete. Code at that commit maps transport_failed to a metadata request exception, so one of the three post-asset metadata reads failed; exact endpoint/subcause unknown. Not an asset timeout, observed disk error or proven authentication/TLS failure. No accepted archive SHA, independent local re-read, ZIP central census, CRC, GeoPackage or geographic QA. Temporary archive is not retained for a later job; normal exception cleanup path and runner teardown, no successful cleanup report.

Staged narrowly scoped remedy: optional new manual boolean `confirm_post_download_metadata_recovery` defaults false, accepted only with original approvals and 180-minute mode (30-minute option false); malformed/conflicting flags rejected before credentials/network. No new live retrieval, no actual retry authorized until manual dispatch. Default single pass remains maximum seven metadata GET attempts; opt-in permits up to two complete restarts of the three-read post-download delivery/listing/delivery sandwich (15 and 45 s backoff, total 60 s waiting; maximum 13 metadata GET attempts overall, including failed attempts). The complete local ZIP stays within the current temporary directory during backoff; check disk reserve again. Pre-asset requests and binary GET never retried. Retry only classified socket timeout, connection reset/refusal/aborted/broken pipe/remote disconnect, temporary DNS, or cooperative metadata deadline; unknown transport errors, TLS/certificate errors, HTTP status, redirects, framing/schema, and observed delivery/listing drift remain terminal. Any observed mismatch is terminal even during a partially completed round. Fixed sanitized metadata phase/round/call counter and completion state emitted; transport class shown without raw error or URL. Existing standalone probe still performs no retry and keeps public fixed error reasons. Max one binary request, exact same host/file/byte count, existing 180/200-minute limits, identity and before/after delivery checks, independent SHA re-read and ZIP central-directory limits unchanged; no extraction, CRC, persistence, Azure, raster/pixel or publication. Local tests: 48/48 metadata/acquisition passed, full Topografi suite 96 discovered, 85 passed, 11 optional GEOS skipped locally; YAML parsed and nine shell scenarios with stub passed. Remote CI pending. Actual #3 error subtype not recoverable from old log and remedy may not resolve it.

**Next:** after green CI and merge, owner may explicitly approve another manual [main run](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/topografi50-national-mark-ephemeral.yml), original two flags true, `confirm_extended_asset_budget` false, `confirm_slow_transfer_budget` and `confirm_post_download_metadata_recovery` true. Inspect exact accepted result and post-metadata stages; no automatic restart of ZIP, no repeat time-budget expansion. If still blocked, consider privately acquired offline source or county-specific provision before further live attempts. Real Norrbotten-only GeoPackage/land-water QA remains separate and follows verified inventory and approved extraction/custody budget.

### 2026-12-16 – owner approved preparation of slower national mark transfer with additional margin

[PR #1574](https://github.com/dahlinrobert-lgtm/Skog/pull/1574) verified merged at `f48177a3cf87d9c7215928e6117356517f5112e1`. Owner approved proceeding and requested extra margin so that the last bytes are not constrained by an overly tight estimate. Based on #2's measured ~364,838 bytes/s and ~115.74 minute linear estimate, stage fixed 180-minute asset (10,800 s) / 200-minute outer job, replacing the proposed 150/165-minute option, with ~64.26 minutes theoretical transfer margin and 20 minutes for the remaining job overhead, metadata verification, independent local SHA reread and central directory inventory. Sustained ~234,593 bytes/s minimum theoretical average (about 36% reduction vs #2); this is not a throughput guarantee, nor a confirmed supplier/network cause. GitHub-hosted job execution cap is six hours per [official limits](https://docs.github.com/en/actions/reference/limits); actual account runner allowance/billing unverified. No new live data fetched by staging.

Separate manual boolean `confirm_slow_transfer_budget` defaults false; use true only with original `confirm_national_mark_download` and `confirm_ephemeral_budget` true and `confirm_extended_asset_budget` false, on main. Existing 10/15 and 30/40 modes unchanged; simultaneous or malformed time option denied before credentials and again in shell and Python, including direct API/CLI calls before network. No adaptive or automatic extension, retries, range/resume or changed socket timeout (20 seconds); hard outer budget, cooperative deadline around blocking calls. Exact expected 2,533,598,293 bytes, one same-host binary GET and maximum 7 fixed metadata GETs, no other asset/order/POST/redirects, unchanged delivery stability, disk 4 GiB preflight and 1 GiB reserve, temporary cleanup, SHA reread and central-directory-only bounds. No extraction, CRC, geographic mask or publishing approval. Synthetic near-complete 9,999/10,000-byte control succeeds when final byte and flush fit budget; final byte at exact deadline fails closed even when received count reaches full size. No bypass for a nearly complete transfer.

Local Python: 41/41 metadata/acquisition methods passed; full Topografi suite 89 discovered, 78 passed, 11 optional GEOS skipped locally. Workflow YAML parsed; all six shell mapping/invalid flag cases passed using a stub (no credential or network). Remote PR CI still pending. **Next:** after green CI and merge, owner manually dispatches [national mark inventory](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/topografi50-national-mark-ephemeral.yml) on main with the original two confirmations plus the new slow-transfer confirmation, leaving the 30-minute option false. Inspect actual sanitized progress/final ZIP census; no success or SHA accepted until all gates pass. If this path fails, stop and review local/offline or county delivery option rather than another automatic extension. Subsequent true Norrbotten-only GeoPackage/land-water QA needs separately reviewed extraction/storage/custody. No Azure, raster/pixel or customer publication.

### 2026-12-16 – national mark inventory #2 measured sustained slow transfer; next acquisition-path decision

[PR #1565](https://github.com/dahlinrobert-lgtm/Skog/pull/1565) merged at `52d4b43d1e8553cc49f217c3a5beff40962e3ae4`; exact PR head `06d7a3718ede69d20cf1a5da299f577f8077e843`, [synthetic CI 49883467487](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49883467487), job 153725016524, actual log pinned NumPy 2.2.6/Shapely 2.1.2 and 86/86 passed. UI 49883467289 and Snapshot 49883467422 completed/success. Main [national mark inventory #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49883949326), [job 153726765145](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49883949326/job/153726765145), at merge commit above: verified 17/17 metadata + 21/21 mark offline methods passed. Actual sanitized asset log: selected 1800-second budget, request 19:25:01 UTC, headers phase at 0.5 s, validated body phase at 0.9 s. Steady progress ~21–22 MB per minute; 218,677,320 received at 601.7 s, 329,046,184 at 902.1 s, 438,108,180 at 1202.2 s, 548,853,394 at 1502.7 s. Final 19:55:02 UTC: failed_closed/asset_timeout, body phase, 1800.1 s, 656,744,156 received, 656,727,772 written, expected 2,533,598,293 bytes, exit 2. No accepted archive SHA, completed ZIP central census, CRC, GeoPackage, or county geometry evidence; difference 16,384 bytes returned but not written at deadline. No observed socket timeout, 403, wrong framing or disk error in this run. No claim about supplier throttling or network cause: measured end-to-end average ~364,838 bytes/s, 25.92% received, linear estimate ~115.74 minutes for complete transfer at same average, not a guarantee. Temporary partial file is not reusable evidence; no successful cleanup report (normal exception cleanup path, runner teardown fallback). No new retrieval initiated.

**Next, owner decision before further real transfer:** do not repeat the identical 10/30-minute workflow or automatically retry. Options: (A) explicitly authorize preparing a separately gated 150-minute asset budget (suggested 165-minute outer job, same one GET and exact-byte/disk/delivery/SHA/ZIP bounds; estimate requires sustained >=281,511 bytes/s and has no guarantee), review CI and only then separately approve manual main invocation; (B) privately obtained exact national ZIP, stage a local read-only offline inventory with custody/size/hash/central-directory checks without GitHub upload, noting that matching bytes/hash alone cannot assert supplier delivery identity; (C) review a smaller county-specific delivery in Geotorget, no order/POST/download without separate authorization. No new resource budget approved by this documentation, no live retry, no extraction/CRC/geometry/Azure/raster/publication. Preserve Norrbotten-only downstream pilot and existing metadata/source distinction.

### 2026-12-16 – national mark inventory #1 timed out; explicit extended budget and progress staged

[PR #1563](https://github.com/dahlinrobert-lgtm/Skog/pull/1563) merged at `3e362e210183f82bce71164193f99ab79e48dd2a`; exact PR head synthetic CI [49861064452](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49861064452), job 153645670108, pinned NumPy 2.2.6/Shapely 2.1.2, all 81/81 tests passed. Main [national mark inventory #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49880342839), [job 153713930099](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49880342839/job/153713930099), actual log confirms 17 metadata and 16 acquisition regressions passed, then live asset step started 19:07:24 UTC and failed closed at 19:17:34 with `asset_timeout`, exit 2. No accepted archive SHA, exact received byte count, measured throughput, ZIP inventory, or county geometry evidence. Do not equate this timeout with the previous metadata HTTP 403, or infer the cause of the delay. No automatic retry.

Staged refinement: default 600-second asset and 15-minute outer job unchanged; explicit third manual boolean `confirm_extended_asset_budget` (false by default) selects the fixed 1800-second asset and 40-minute outer job only when both original confirmations are also true and ref is main. This is a new optional time-budget decision, not authorization to run automatically. Sanitized flushed JSON stage/progress records (request, headers, body, local flush, stream complete; on phase transitions and after at least 60 seconds or 256 MiB written when control returns), received bytes returned by response reads, written bytes, elapsed time, expected bytes and selected budget; failure records preserve fixed reasons and counts including socket timeout vs cooperative deadline. No raw URL, token, identity, response body or transport error strings; progress is not final acceptance. The 20-second socket timeout and outer job cap remain; cooperative deadline checks occur around blocking calls, not exact asynchronous interruption. Exact one file/2,533,598,293 bytes, before/after delivery checks, maximum seven metadata GETs/one binary GET, disk 4 GiB preflight and 1 GiB reserve, no retry/redirect/POST/extraction/persistence, SHA reread and central-directory gates unchanged. No expansion of geographic pilot or publication. Local synthetic tests: 38/38 metadata/acquisition methods passed, full Topografi suite 86 discovered, 75 passed, 11 optional GEOS skipped locally; YAML parsed. PR CI still pending; no live call during this change.

**Next:** after green synthetic CI and merge, owner manually dispatches [the same workflow](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/topografi50-national-mark-ephemeral.yml) on main with the original two confirmations and, only if approving the increased duration, the third confirmation. Inspect sanitized progress and final inventory/status. Do not retry automatically or authorize extraction, Azure, raster/pixel, or customer publication; if the next run fails, review the stage/bytes and reconsider acquisition path before further attempts. A complete inventory still precedes real GeoPackage processing and Norrbotten-only QA.

### 2026-12-16 – national mark-only acquisition authorized; bounded temporary inventory staged

[PR #1561](https://github.com/dahlinrobert-lgtm/Skog/pull/1561) verified merged at `f4d896f0ac8e3a555f8bfe70a8988eff539addc6`; customer UI CI [49859508344](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49859508344) completed/success. Owner explicitly approved preparing and, after budget verification, fetching only the existing national mark ZIP for the single-county Norrbotten pilot. Separate [acquisition implementation](../scripts/topografi50_national_mark_acquisition.py) and manual workflow; metadata-only probe remains unchanged. No order creation, POST, other asset, redirects, retries, Azure, pixel/raster, publishing or geographic claims.

Frozen scope: active Topografi 50 subscription, declared EPSG:3006, successful BAS delivery of 5,371,411,388 bytes, exactly 14 flat root file entries, unique `mark_sverige.zip` at 2,533,598,293 bytes, no alternative mark names. Before any HTTP, require both explicit confirmations, valid order/credentials and at least 4 GiB free temporary disk; recheck before binary request and preserve 1 GiB free reserve during and after streaming. At most 7 fixed metadata GETs and one binary GET to same TLS host, exact documented relative mark path with validated opaque q only; other paths forbidden, no raw URLs or identities logged. Four latest-delivery observations (ID, creation/update timestamps, full-delivery size) and matching pre/post mark file length/update time must agree; opaque token may vary. This is a stability check, not an immutable version pin or independent supplier checksum. Strict 200 binary content type, exact Content-Length, identity encoding, no partial/chunked/redirect response, byte cap and 10-minute asset deadline (20-second socket timeout, 15-minute outer job); hash stream and re-read local SHA-256, private TemporaryDirectory, no uploaded archive or durable storage. Normal cleanup confirmed before success; forced runner interruption relies on ephemeral runner teardown. Actual runner disk preflight and network duration are not yet measured.

First live stage deliberately performs only ZIP/ZIP64 central-directory inventory after delivery and SHA checks. Bounds: at most 128 entries, 1 MiB central directory, 32 GiB declared uncompressed total (not allocated or authorized for expansion); safe member names/types, at least one .gpkg filename candidate, no opening/decompressing contents. No CRC, GeoPackage header/schema/topology, clipping or county geography verified; separately dimension and authorize processing based on observed inventory. Local Python 3.12.16: 16 new synthetic methods + 17 probe methods passed, full Topografi suite 81 discovered, 70 passed, 11 optional GEOS skipped locally (Shapely unavailable); both workflow YAMLs parsed. Updated fixture CI requires actual pinned GEOS and runs all 81 methods. PR CI, merge and actual runner budget check pending.

**Next:** after green CI and merge, owner manually dispatches [Topografi 50 national mark ephemeral inventory](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/topografi50-national-mark-ephemeral.yml) on main, both `confirm_national_mark_download` and `confirm_ephemeral_budget` true. Inspect only sanitized report, observed disk, archive SHA and declared ZIP expansion/GeoPackage candidate counts. If a scope, transport or budget gate fails, do not automatically retry or expand scope. If successful, review real extraction/CRC/GeoPackage and subsequent county-only processing budget and reference custody; ZIP is intentionally deleted and any later acquisition must be explicitly gated/pinned to the observed SHA. No national archive has been downloaded in this preparation.

### 2026-12-16 – Geotorget API entitlement granted; existing national order metadata verified

[PR #1558](https://github.com/dahlinrobert-lgtm/Skog/pull/1558) merged at `b0f1411735620af3ebca33a1664dba25ee4e8e6a`; [synthetic CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49853641581), job 153619414615, actual log: pinned NumPy 2.2.6/Shapely 2.1.2, 65/65 passed. [Main probe #2 attempt 1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49854201107/attempts/1), job 153621429700, passed 17 offline regressions and received HTTP 403 (all three secrets populated). Owner then supplied screenshots showing successful delivery of the separate Geotorget Nedladdning API entitlement to the production account on 2026-12-16 18:19 Swedish time, listed in the account's permissions, fee 0 SEK/year. No customer identifiers, email, order ID, credentials or screenshots retained in repository. Owner explicitly requested another test. Verified exact equality of workflow/probe/test files between that merge and then-current main `650cfffb451f005572f27c1c8c6e6ecc17ec5da3`, then retried only the previously failed authorized metadata job (no code or secret change).

[Probe #2 attempt 2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49854201107/attempts/2), job 153638074213, completed/success; actual log verifies 17/17 offline regressions and `root_metadata_diagnostic_complete` with 3 metadata GETs, 0 asset requests, order AKTIV, subscription true, delivery LYCKAD, declared EPSG:3006 true. Delivery size **5,371,411,388 bytes**, national mark archive **2,533,598,293 bytes**, 14 root files, 0 root directories, flat inventory, 0 other mark filename candidates, no candidate bytes; parameter count 1 and division_signal unreviewed. This verifies working Basic API access for this existing order after entitlement was granted, not the exact internal cause of the earlier denial or the validity of any other product access. Returned national filename is consistent with owner-supplied national metadata, not proof of actual archive contents/geographic scope. Latest delivery and file list are not pinned to one immutable delivery; sizes are server declarations, not downloaded-byte verification or hashes. No new order, POST, asset download, local processing, Azure write, pixel/raster access or customer publication.

**Next:** retain single-county Norrbotten pilot (25). Prefer separate county-only delivery if selectable; existing national flat listing has no other mark archive candidate, and this API does not establish server-side clipping of that delivered archive. Obtain explicit owner scope decision before any acquisition: county-only order and metadata review, or separately authorized bounded national mark-only retrieval and local county filtering (review exact compressed/expansion budgets, disk/CPU/time, delivery identity, ZIP custody, schema, rights and class/topology QA first). Do not download the national archive solely because API access now works. Real county pilot, national land-water reference and Satmosaik 3,747-record geographic QA remain unverified. Keep alternative hypotheses and missing WKID; no automatic hypothesis selection or customer release.

### 2026-12-16 – Geotorget probe #1 failed locally; owner-selected existing secret mapping staged

[Main probe #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49851645365), job 153612260590, verified from actual log: 17 offline regressions passed; all three previous step environment variables were empty; `failed_closed / invalid_order_id`, exit 2. Validation precedes HTTP, so no API request was sent and no authentication rejection or API entitlement was established.

Owner explicitly directs use of existing repository secret names `TOPOGRAFI_50_GEODATATORGET_ORDERID`, `LANTMATERIET_USERNAME` and `LANTMATERIET_PASSWORD` for the selected national order's read-only probe; owner believes the latter pair are the Geotorget login. The workflow maps these to its existing internal `GEOTORGET_ORDER_ID`, `GEOTORGET_USERNAME` and `GEOTORGET_PASSWORD` respectively, replacing the earlier dedicated secret requirement for this diagnostic. No secret values read, copied or verified; no fallback to another credential or order. Actual Basic authentication and separate API permission remain unverified. Python probe unchanged; main-only manual confirmation, at most three fixed metadata GETs, no redirects, asset requests, POST, national download, Azure, pixel/raster or customer publication. Local 17/17 mocked regression tests and workflow YAML/mapping assertions passed; PR CI and live access pending.

Next: merge only after green CI; manually run a **new** [Topografi 50 Geotorget read-only metadata probe](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/topografi50-geotorget-metadata-probe.yml) on main with `confirm_metadata_only=true` (do not rerun old commit). Review sanitized outcome: missing/invalid ID or credentials stop locally; HTTP 401/403 requires reviewing authentication/API entitlement, not repeated automatic attempts. If successful, review returned scope and byte lengths before separately authorizing county-specific acquisition or bounded national/local filtering. Real Norrbotten pilot and actual archive/geographic verification remain pending. The historical configuration below is superseded by this mapping only.

### 2026-12-16 – #1554 verified; existing Topografi 50 subscription selected for metadata-only diagnostic

[PR #1554](https://github.com/dahlinrobert-lgtm/Skog/pull/1554) merged as `a95d646cf97fbd70aa1c1889add456ad1669337c`. [Topografi 50 synthetic land-water pilot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49850590354), job 153608463658, checkout `4acef9e` from PR head `45e27e0bc4bb99012d18d8f160edb3d454d3e295` and base `717a5c87f9e7b11b55053e464cd7830008085c09` verified from actual log: NumPy 2.2.6, Shapely 2.1.2, **65/65 passed, zero skips** (38 previous fixture, 10 national metadata, 17 mocked Geotorget probe). [Customer UI 49850590308](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49850590308) and [Snapshot 49850590299](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49850590299) completed/success. Main workflow present, main-only manual confirmation, no PR secrets or asset access.

Owner supplied current order screenshot: Topografi 50 Nedladdning, vektor; Land Sverige; CC0; active subscription, latest delivery shown successful (updated 2026-12-15 22:51); UI retention display 14 days. Owner requests use of this existing order for bounded metadata diagnostic. This is UI evidence, not authenticated API response or confirmation of separate API entitlement. OrderID supplied privately; do not copy it, customer's email, identifier, or screenshot into repository, workflow inputs, logs or docs. Attached API instructions confirm Basic auth for private persons and fixed GET order/latest/latest/files routes. No new order or delivery required for diagnostic; no POST or asset retrieval authorized.

Next: configure `GEOTORGET_ORDER_ID` privately with the pictured OrderID (not case number); `GEOTORGET_USERNAME` and `GEOTORGET_PASSWORD` must correspond to the API-entitled account. Existing STAC credentials are not assumed reusable; ask owner to verify account/entitlement or privately enter dedicated secrets via GitHub Settings > Secrets and variables > Actions. GitHub connector cannot set or inspect repository secrets and has no dispatch capability. Once ready, owner manually runs [Topografi 50 Geotorget read-only metadata probe](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/topografi50-geotorget-metadata-probe.yml) on main with confirm_metadata_only true. Review sanitized result, then decide separately authorized county order or national/local filtering path. No credential copied, API call, POST, download, Azure write or publication in this step. County pilot and actual archive checks still pending.

### 2026-12-16 – private national inventory recovered; Geotorget metadata-only API diagnostic staged

Owner supplied a private `uttag.json` and CC0 screenshot after [#1552](https://github.com/dahlinrobert-lgtm/Skog/pull/1552) merged `c57e204a60fe5bb8e7087cdda4d26a6e9889bebe` (UI [49845723483](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49845723483) success). Official [Topografi 50 product terms](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/atkomst-och-leverans.html) confirm CC0 and free use/publication, including commercial use per supplied screenshot. This resolves public product license, not readiness for customer publication. Private actual JSON read: 10,746 bytes, FeatureCollection EPSG:3006 declared, 13 national archive filenames, 44 table statistics, single consistent order identity and identical closed rectangles (no axis-order inference or land-boundary proof). Mark theme declared 2,469,841 mark, 4,272,794 markkantlinje, 893,458 sankmark, 129,385 markframkomlighet, total 7,765,478. Exact ZIP byte length/checksum and license/version fields not supplied by that JSON. Earlier aborted national reader branch pointed to its base and no PR was created; recovered local `topografi50_national_delivery_metadata.py` and 10 tests, reran all 10 successfully and privately reran actual metadata inventory. No raw metadata, identifiers, private paths, coordinates, screenshots or raw hashes committed. The reader accepts only observed national schema; county scope and actual archive contents remain unverified.

Owner requested API diagnostics before a new county order. [Geotorget Nedladdning v1](https://geotorget.lantmateriet.se/dokument/projects/geotorget-nedladdning/released/1/) documents Basic auth for private persons and separately ordered [free API entitlement](https://geotorget.lantmateriet.se/geodataprodukter/geotorget-nedladdning-api). The order response contains productinformation.uttagsparametrar; latest delivery metadata may include exact size; latest/files root entries include length for files and opaque paths for files/directories. No documented mechanism to alter geographic selection with download GETs; POST starts a delivery for an existing qualifying subscription, not a new geographical selection. Scope for actual order and API entitlement still unknown.

New `scripts/topografi50_geotorget_metadata_probe.py`: Basic only, fixed HTTPS host and three metadata GET routes for one explicitly confirmed existing OrderID, successful Topografi 50 order identity and delivery status required before root list. No redirects (including same-origin), response links or subdirectories followed, no binary body read; strict JSON, 256 KiB/response, 128 root entries, socket/read time limits, fixed sanitized diagnostics. Emits only permitted scalar summaries, including documented indelning signal when recognized, exact server-declared national mark byte length and unreviewed other mark candidate count/size, root directory count. No raw IDs, credentials, tokenized links, arbitrary parameter values, geometry or filenames output. A latest/root race is not pinned; root directory entries mean inventory incomplete beyond root. No county scope inferred from title; no download or archive verification. Reuses established read-only Basic auth approach, but separate dedicated credentials/order secret names `GEOTORGET_USERNAME`, `GEOTORGET_PASSWORD`, `GEOTORGET_ORDER_ID`; do not assume STAC entitlement transfers.

New manually dispatched `topografi50-geotorget-metadata-probe.yml` limited to main, explicit confirm_metadata_only (false by default), five-minute job limit, read-only repository permissions, offline probe tests before credential use; no scheduled or PR live run. 17/17 new mocked API tests locally successful, 10/10 recovered national tests successful, combined 65 discovered locally: 54 passed, 11 optional GEOS skips (Shapely absent); CI updated for 65 with required GEOS dependency. CI/merge pending. No credential configuration, authenticated API call, POST, asset download or Azure/customer change performed. Next: verify CI/merge; owner confirms API entitlement/account and configures dedicated GitHub secrets privately; separately confirms and manually runs metadata-only diagnostic. Inspect result; if only national mark exists, choose separate Norrbotten order or separately authorized bounded national/local filtering path. Real county metadata, actual ZIP/decompression budget, source integrity, rights for other products and true land boundary remain pending.

### 2026-12-16 – #1551 synthetic delivery review verified; await actual delivery metadata

[PR #1551](https://github.com/dahlinrobert-lgtm/Skog/pull/1551) merged as `4f6b2f213b25d506f91be03de864d06500431928`. [Topografi 50 synthetic land-water pilot #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49844999695), job 153588460073, PR merge checkout `cb18452` from exact PR head `46c90cc0e4477cb5a755f7ac39b3dbc32e3e5ef8` and base `67e7f249de86542e5b4c241d18a9edd33486432c`. Log confirms NumPy 2.2.6, Shapely 2.1.2 and required dependency assertion, **38/38 tests ran and passed with zero skips** (15 delivery-review, 23 existing geometry/custody). [Customer UI 49844999635](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49844999635) and [Snapshot 49844999610](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49844999610) completed/success on same PR head. Supersedes pending CI in staged entry below. These are synthetic-only proofs, not a supplier schema, size measurement, real ZIP inspection, shoreline, commercial rights or retrieval authorization.

**Next concrete step is blocked on actual metadata, not on another synthetic test.** Owner asked to provide only a redacted private copy of `uttag.json` (national order UI displayed 10.5 kB), or county-only delivery metadata for Norrbotten (25). Do not share customer details, order identifiers, credentials or opaque/tokenized URLs; preserve non-sensitive schema/key structure, scope, product/version, format, declared license and size information if available. No such file found in current supplied materials. If national scope is confirmed, do not treat it as county delivery: prefer a county-only one-time mark-theme order and review its metadata first. Actual exact compressed bytes (not rounded UI size), planned expanded and temporary storage budgets, rights and separate retrieval consent are required before designing real-delivery read-only custody/schema loader and retrieving an asset. No order created, authenticated call, data download, Azure write, raster/pixel or publication in this step.

### 2026-12-16 – synthetic normalized Topografi 50 delivery review staged

[PR #1547](https://github.com/dahlinrobert-lgtm/Skog/pull/1547) merged as `67e7f249de86542e5b4c241d18a9edd33486432c`; [Customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49843913920) completed/success on its final PR head. #1549 geometry CI remains 23/23 verified. Owner asks to continue preparation. Actual `uttag.json`, exact byte lengths, county delivery metadata and resource authorization are not yet supplied.

New offline-only `scripts/topografi50_delivery_review_fixture.py` and `tests/test_topografi50_delivery_review_fixture.py` define an invented normalized **fixture** contract, explicitly NOT the supplier's JSON schema or real-delivery loader. Strict bounded UTF-8 JSON, exact allowlisted keys and types, duplicate rejection, review-byte SHA256 pin and fixed sanitized diagnostics; require single county 25, one-time, mark, GeoPackage, EPSG:3006, CC0 declaration and reviewed document version in synthetic records. No URL, identifiers, path, source adapters, real authorization or external access. Separately supplied synthetic resource limits cover declared exact archive bytes, planned expanded-byte ceiling, member ceiling and simultaneous archive+expanded scratch arithmetic. Fixture ceilings are deliberately tiny and are **not a real resource budget**; expanded/member limits are plans, not inspected archive evidence; review hash is not source or archive checksum. Success still returns false for real delivery, supplier checksum, archive inspection, commercial rights, download authorization and customer publication.

Local Python 3.12: 15/15 new standard-library tests passed, zero skips. Existing dedicated workflow extended to run both test files (38 methods expected with pinned GEOS); new PR CI pending. No actual order, authenticated request, geodata, Azure, pixel/raster or customer publication. Next: verify all 38 tests, then obtain owner-supplied redacted private `uttag.json` or county-only delivery metadata; review actual schema/scope, exact size, license, real storage/expansion limits and separate retrieval authorization before implementing real loader. Do not feed real supplier JSON into fixture contract.

### Verifierad #1549 – kombinerad administrativ och markbaserad footprint-QA (2026-12-16)

[PR #1549](https://github.com/dahlinrobert-lgtm/Skog/pull/1549) merged into main `dd906068c078117e9ca66be8d260dc2d397112ee`. Verified [Topografi 50 synthetic land-water pilot #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49842926314), job 153581097780, PR merge checkout `e876c57` from exact PR head `e799bd30b3d68ca0f11f1afd52938a3a6bc806e5` and base `d756c380732de632831672cf2cf0bc01e7589aa1`: log confirms NumPy 2.2.6, Shapely 2.1.2 and required import assertion success. **23/23 test methods passed; zero failures, zero skips** (12 custody/structure, 5 partition and 6 footprint). Snapshot [49842926409](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49842926409) and customer UI [49842926280](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49842926280) completed/success on same PR head. No real-source QA, true shoreline verification, auto-selected CRS/hypothesis, pixel content or customer rights established. This supersedes the earlier local-only test status, not the existing delivery or use gates.

Next: complete the delivery metadata/scope review below. Retain the single-county Norrbotten preparation (25). Review redacted private `uttag.json` or county-only delivery metadata; before obtaining mark-theme ZIP, verify exact bytes, license, resource limits and separate owner authorization for retrieval. Only then design the specific read-only real-delivery schema/custody loader. National bulk retrieval, Azure, pixel/raster and customer publication remain unauthorized.

### Topografi 50 actual order inventory: national scope differs from approved pilot (2026-12-16)

[PR #1538](https://github.com/dahlinrobert-lgtm/Skog/pull/1538) verified merged as `7c935b5e8b7f403fec7a8887877d29e05aa6e568`; final UI CI [49648636136](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49648636136) success. Project owner supplied a screenshot of a Geotorget Topografi 50 delivery file list, with dates displayed 2026-10-16 and **national** `_sverige.zip` filenames: displayed total 5.0 GB; `mark_sverige.zip` 2.4 GB, `hydrografi_sverige.zip` 174.2 MB, `administrativindelning_sverige.zip` 2.8 MB, `uttag.json` 10.5 kB. Height 1.8 GB and communication 495.2 MB are unrelated to current metadata task. These are rounded UI-reported sizes/date, not authenticated API-observed byte lengths, pinned hashes or verified delivery coordinates. Screenshot not copied to repo; no private order identifier, customer details or tokenized link retained here. National scope differs from approved Norrbotten-only preparation; national retrieval is **not authorized** by this evidence.

Owner also supplied public API documentation via [API portal](https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/api-portalen/) and Geotorget Nedladdning v1 PDF, consistent with [official API documentation](https://geotorget.lantmateriet.se/dokument/projects/geotorget-nedladdning/released/1/) and [API access product](https://geotorget.lantmateriet.se/geodataprodukter/geotorget-nedladdning-api). API base `https://api.lantmateriet.se/geotorget/nedladdning/v1`; order GET, latest delivery GET and latest files GET are separate read-only metadata operations, file listings may expose exact `length` bytes and sensitive opaque paths. Private persons use Basic authentication per supplied documentation; API permission ordered separately, entitlement not verified. API does not provide evidence of arbitrary geographic subset of an already delivered national theme. No POST/new delivery, credential use, authenticated request or asset GET performed. The documented `POST /leverans` creates a new delivery and is outside this scope.

Next: ask owner to supply only the small `uttag.json` privately (redact identifiers, emails, credentials and tokenized URLs if present), or obtain a separate Norrbotten-only one-time order with metadata and exact sizes before any bulk retrieval. Preferred retain county pilot; if owner instead wants national file, separately review and authorize national scope, exact bytes, temporary storage/uncompressed budget, validated source and partition strategy before download. Public [product delivery documentation](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/atkomst-och-leverans.html) supports county and national selection, EPSG:3006 GeoPackage, CC0 declaration; actual order metadata/license version remains unverified. A new real-delivery loader/schema remains pending. No new bulk download, source processing, Azure write, raster/pixel or publication.

### Topografi 50 synthetic fixture #1537 verified; bounded order scope prepared (2026-12-15)

[PR #1537](https://github.com/dahlinrobert-lgtm/Skog/pull/1537) merged as `d28913ff45cd6b187a80843ffd28d7e5ca4edd09`. Final exact PR head `246911336f3fa3d88f6809dc7dfe7b47b6344545`: [Topografi 50 synthetic CI #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49647686263), job 152911535819, log confirms pinned Shapely 2.1.2/NumPy 2.2.6 install and all **17/17** methods passed (12 custody/header/class and 5 GEOS partition, zero skips); UI [49647686066](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49647686066) and Snapshot [49647686022](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49647686022) completed/success. Synthetic-only evidence; no real delivery, true shoreline or customer rights verified.

Public [Geotorget product/order page](https://geotorget.lantmateriet.se/geodataprodukter/topografi-50-nedladdning-vektor) and [delivery specification](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/atkomst-och-leverans.html) reviewed again: product version displayed 2026.05, one-time order option (Engångsuttag), county selection, GeoPackage, EPSG:3006, public CC0/no fee/no legal review declaration. Proposed manual order scope: Norrbotten only (25), one-time not subscription, SWEREF99 TM, GeoPackage. Actual delivered mark theme filenames, ZIP/container layout, exact byte sizes, delivery timestamp, metadata JSON and terms at order remain unknown; do not assume public UI offers theme selection. Ask project owner to authorize/place this one bounded order or supply existing authorized delivery metadata; before downloading inspect actual order scope, file list/sizes and applicable license, then separately agree a resource cap and authorized mark-theme retrieval. No need to acquire unrelated themes for QA if individual files are offered. Do not copy private order IDs, credentials or URLs with embedded tokens into GitHub. No order, authenticated access, new data download, Azure write, raster or customer publication initiated. Real offline loader and pilot remain unimplemented; do not reuse synthetic size limits as a real source budget.


## 2026-12-16 – Ståndortsindex SIS: CC BY 4.0 bekräftad

Skogsstyrelsens geodataenhet (GIS-specialist/projektledare) svarade skriftligen 2026-12-15 09:26 svensk tid på projektägarens förfrågan 2026-11-01 om kommersiell användning av Ståndortsindex SIS. Svaret bekräftar CC BY 4.0, kommersiell användning, distribution och bearbetning med synlig hänvisning till Skogliga Grunddata. Originalkorrespondensen finns i ägarens Gmail; inga privata adresser, meddelande-ID:n eller mejlbilagor publiceras här.

[Officiell produktbeskrivning, 2026-10-02, s. 7](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-skogligagrunddata-standortsindexsis---produktbeskrivning.pdf#page=7) kontrollerad 2026-12-16 bekräftar den produktspecifika licensen; den generella CC0-regeln gäller inte SIS. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.sv) tillåter kopiering (inklusive historiska kopior), kommersiell användning, bearbetning och vidare distribution inom licensens omfattning. Erforderligt erkännande, licenslänk och angivelse av ändringar ska följa materialet; ingen ytterligare begränsning av mottagarens licensrättigheter. Föreslagen källtext: Skogliga grunddata – Ståndortsindex SIS, SLU och Skogsstyrelsen, CC BY 4.0. Fastställ slutlig källtext före publicering. Licensen omfattar inte automatiskt bakomliggande tredjepartsdata eller rätt till obegränsade tjänsteanrop.

Ny licensbevisstatus: produktspecifik kommersiell återanvändning bekräftad med attribution. Detta ersätter tidigare väntande licensbedömning som evidens, men är inte aktivering av kundvisning eller ändrad teknisk drift. Tidigare dokumenterade 1 km-prov är fortsatt endast pilotgeografi; ingen ny rasterhämtning eller nationell täckning verifieras. Nästa konkreta steg: avstämning av källregistrets SIS-rad (`data-platform/config/sources.yml`), rättighetsrapport och kundvisningsgrind; verifiera tjänstevillkor och genomför separat attributionstest före publicering. Källregister och alla drift-/publiceringsflaggor lämnas avsiktligt oförändrade i denna evidens-PR. F03 påverkas inte.


### 2026-12-17 – real mark geometry-prefix census verified by owner; full WKB structural gate staged

[#1616](https://github.com/dahlinrobert-lgtm/Skog/pull/1616) merged at `dd18c617a72e47224c4e7edb5be064a3de8a090a`; synthetic [50113044339](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50113044339), snapshot [50113044396](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50113044396), UI [50113044414](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50113044414) all success on exact PR head. Owner supplied local JSON `local_norrbotten_mark_header_census_complete`: 418,949 rows, all XY envelope headers, zero header issues, max BLOB 354,370 bytes, 102,633 water objects, exact existing class counts and archive/member SHA/CRC, original preserved and temporary cleanup complete, no network by script. Not independently replayed; full WKB, topology, area, SQLite integrity, supplier checksum/identity and county scope not verified. New standard-library `scripts/topografi50_local_mark_coordinates.py` stages bounded full WKB structure and coordinate census: nested 2D MultiPolygon/rings, counts, finite XY, exact envelope parity, closing coordinates and no trailing bytes, exact observed class/count/max BLOB pins; aggregate only and no geometry repair/area/GEOS. Closed degenerate rings may pass. Eight-row batches, 1200s scan deadline, 50M SQLite VM operations, progress every 25,000 rows. Eleven local synthetic tests passed; new CI pending. Same pinned custody, no new data retrieval or packages. [Runbook](SATMOSAIK_NORRBOTTEN_LOCAL_COORDINATES_20261217.md). Next after green CI and merge: owner runs pinned command on same ZIP, posts aggregate JSON, then prepare separately verified GEOS environment and topology QA. No national expansion, Azure, pixel/raster or customer publication; reference remains unaccepted.


### 2026-12-17 – real full WKB census clean; per-feature GEOS topology gate staged

[#1618](https://github.com/dahlinrobert-lgtm/Skog/pull/1618) merged at `cb162921d169cd36fc909e581de2a53802e86dc6`; synthetic [50114367743](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50114367743), snapshot [50114367573](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50114367573), UI [50114367542](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50114367542) all success on exact PR head. Owner local JSON `local_norrbotten_mark_coordinate_census_complete`: 418,949 rows, 22,890,243 coordinate pairs, 713,660 rings, zero structure issues, full WKB decoded, same maximum BLOB and archive/member SHA/CRC, original preserved and scratch cleanup complete, no network by script. Not independently replayed and no GEOS/area/scope/supplier checksum or identity/SQLite integrity proof. New `scripts/topografi50_local_mark_topology.py` stages per-feature GEOS validation plus valid-feature area sums by mapped class, excluding invalid geometries, no repair/union/coverage or acceptance. Exact structure/count/digest checks, 1800s scan deadline and aggregate-only output. Seven local fake-engine tests passed; actual GEOS class skipped locally and required in new Linux/Windows CI. Same NumPy/Shapely versions already used by synthetic CI, now platform wheel SHA256 locks; GEOS 3.13.1 version required. No local owner install or vulnerability clearance yet. [Topology staging](SATMOSAIK_NORRBOTTEN_LOCAL_TOPOLOGY_20261217.md). Next: verify CI, review dependency/runtime trust and obtain separate owner approval for two hash-pinned wheels in a new private venv, synthetic runtime preflight before real scan. No national expansion, real data transfer, Azure, pixel/raster or customer publication. Reference not accepted.


### 2026-12-17 – #1620 CI verified; owner-approved preparation held on GEOS security finding

[#1620](https://github.com/dahlinrobert-lgtm/Skog/pull/1620) merged at `810fe80b657c6621dae9e51b39aed2b2b5eabd08`, exact corrected head `16b7b2eae06d93b79b17fc56d8ca63508995cba5`: [synthetic 50116075612](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50116075612) both Windows job 154525472910 and Linux job 154525473794 success incl pinned installation and required actual GEOS, [snapshot 50116076274](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50116076274), [UI 50116075683](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50116075683) successful. Owner approves preparing two hash-pinned PyPI packages in a separate local environment **after green CI and security review**. Security gate not met: published [CVE-2026-137070](https://www.vulncheck.com/advisories/geos-3.13.0-before-3.15.1-uncontrolled-recursion-in-rectanglecontains-iscontainedinboundary) affects GEOS 3.13.0 before 3.15.1, including bundled 3.13.1 (curve/rectangle predicate denial of service; current strict linear MultiPolygon validation does not invoke that predicate, not a general clearance). PyPI OSV exact queries returned HTTP 200/no results for numpy 2.2.6 and shapely 2.1.2; separate [TuxCare advisory CLSA-2026-1793694087](https://osv.dev/vulnerability/CLSA-2026-1793694087) for its NumPy 2.2.6 ecosystem requires applicability review, not automatically a PyPI advisory. PyPI Windows release-file metadata matched both SHA pins, not yanked, no PyPI vulnerability entries; hashes/empty searches do not establish native-runtime safety. No owner install or real topology/area scan. **HOLD original PyPI candidate; no bypass of existing runtime version pins; no new use of affected runtime on local real data.** Conda-forge candidate metadata independently inspected: Windows CPython 3.12 Shapely 2.2.0 build np2py312h957dffc_5 requires GEOS >=3.15.1,<3.15.2; GEOS 3.15.1 build he7359fe_0 and NumPy 2.5.5 build py312ha3f287d_1 exist. Exact candidate hashes from registry API recorded in [security decision](SATMOSAIK_NORRBOTTEN_GEOS_RUNTIME_SECURITY_20261217.md); no bytes downloaded or dependency graph resolved. Proposed next step: owner authorizes separate read-only feasibility of Conda-forge runtime (existing manager inventory, bounded dry-run dependency resolution, full hashes and vulnerability review before any install), or await patched official PyPI wheel. No new package manager installation, source build, Azure, provider download, F03 modification or real data processing. Existing topology script kept historical/synthetic; new runtime would require explicit new version/ABI contract and regression proof. No geographic/reference/customer acceptance.


### 2026-12-17 – Conda-forge feasibility approved; portable hosted dry-run gate prepared

[#1622](https://github.com/dahlinrobert-lgtm/Skog/pull/1622) merged at `bf600fb5a0dbcd12e674d333d9a205ae28404b11`; [UI CI 50117456127](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50117456127) success. Owner explicitly approves read-only Conda-forge feasibility GEOS 3.15.1 and reports no conda/mamba/micromamba match from Get-Command in current PowerShell. No proof of absence elsewhere. Official Micromamba 2.10.0-0 GitHub release raw Windows x64 executable digest/size identified; archive digest agrees with conda-forge registry metadata (mirror, not independent signature); no executable bytes downloaded or run. Registry metadata reviewed for Python 3.12.16 and direct candidate libraries including VC/UCRT, OpenBLAS and ABI; individually selected records are not a solved dependency tree. New [hosted metadata-only plan](SATMOSAIK_NORRBOTTEN_CONDA_METADATA_FEASIBILITY_20261217.md) stages manual main-only Windows dry-run after merge, with explicit confirmation, pinned portable exe, isolated temporary config/cache, strict single channel and four root build/digest pins, bounded sanitized plan parsing and no target/package installation. Eight local offline fixtures passed; PR CI and live solver pending. No new package manager installation on owner machine, no local runtime changes, no provider/real data/Azure actions and no security clearance. **Next:** green fixture CI, merge, manually dispatch workflow with confirm_metadata_only=true and review exact candidate manifest/dependencies/risks; if fails, retain hold and inspect sanitized diagnostics. Original PyPI GEOS 3.13.1 hold unchanged. Separate actual runtime decision and Windows synthetic topology regression before real scan. No publication/reference acceptance.


### 2026-12-17 – hosted Conda metadata #2 verified; one bounded BLAS comparison

[#1624](https://github.com/dahlinrobert-lgtm/Skog/pull/1624) merged at `88eb90379f880cc94b75c1d888809fa6e4f5809f`. [Main workflow #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50119504757), exact same SHA, workflow_dispatch, success: fixture job 154537600497 log 8/8 passed; hosted Windows job 154538070965 success and actual sanitized `metadata_plan_candidate` JSON: 37 packages, 184,055,507 planned archive bytes, four exact root versions/build/SHA pins matched (Python 3.12.16, GEOS 3.15.1, Shapely 2.2.0, NumPy 2.5.5). No target install, runtime verification, security clearance or reference acceptance; these fields false in log. Preserve complete candidate package records (URLs, builds, dependencies, sizes, declared SHA256) as [observed manifest](evidence/topografi50-conda-win64-metadata-run-50119504757.json), file SHA256 `0ac4a65244760675a5d9ce6e62a8c7d3e8ae7390f68bee8cbc437f2d06526a92`. This is metadata evidence, not verified package bytes, signed attestation or install lock. Existing solver gates prove hosted feasibility, not owner-machine DLL compatibility or bootstrap safety.

Actual default solve selected MKL 2026.2.1 (117,880,285 archive bytes, ~64% of total), LLVM OpenMP, TBB, TCM, hwloc and XML/ICU dependencies. [Conda-forge BLAS documentation](https://conda-forge.org/docs/maintainer/knowledge_base/#switching-blas-implementation) supports selecting `libblas=*=*_openblas`; [Intel SA-01366](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01366.html) and [SA-01155](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01155.html) concern earlier MKL versions, not proof of clearance for 2026.2.1. New optional comparison on same main-only workflow, explicit confirm_metadata_only=true and compare_openblas=true; preserves original default path, four root pins, all budgets, official single channel and no installation gates. Alternative requires exact OpenBLAS wrapper suffixes for BLAS/CBLAS/LAPACK, libopenblas presence and MKL absence. No automatic selection, no repeated solve loop. Eleven local standard-library fixture tests pass including replay of exact observed manifest and alternative negative tests; PR CI/live alternative pending. Compare package count/bytes/dependency and license/security review surface; choose one candidate with evidence, not assumption that fewer packages or newer versions are secure. Review selected exact transitive packages and native runtime/solver bootstrap provenance, known advisories, version applicability, license and unresolved coverage before a separate install decision; original PyPI runtime remains HOLD. No real-data scan, owner installation, F03, Azure, provider download or publication authorized.

**Roadmap scope:** Topografi 50 is an approximate independent land/water QA reference, not a precondition to query Sentinel metadata and not a precise shore mask. Finish bounded Norrbotten topology/area and county scope/partition/gap/overlap/unknown-class and custody review; authorize national reference expansion only after county acceptance, then private geographic QA of 3,747 Satmosaik metadata records retaining incompatible/ambiguous hypotheses and 434 missing WKIDs. Return to existing Sentinel-2/Copernicus metadata cohorts, product/date/coverage and Skogsstyrelsen planned/executed harvesting linkage without reopening already verified metadata work unnecessarily. A separately authorized limited pixel/raster pilot would test cloud/snow/season/false positives and harvest-change timing; no automatic asset access or customer release. Independent Sentinel metadata-only work need not wait for a national Satmosaik reference if explicitly scoped; no claim that Satmosaik is required for CDSE. No source or production flag changed.


### 2026-12-17 – hosted OpenBLAS comparison #4 verified; select candidate for exact metadata review

[#1626](https://github.com/dahlinrobert-lgtm/Skog/pull/1626) merged at `9597c7991029e1117ff706c50c3658e8e7f2f19c`. [Main workflow #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50121319331), exact same SHA, workflow_dispatch success, fixture job 154543965230 log 11/11 passed; hosted job 154544489915 default solve skipped, explicitly selected OpenBLAS step succeeded. Actual sanitized manifest: 28 packages, 49,737,312 planned compressed archive bytes, unchanged four root version/build/SHA pins, libopenblas 0.3.34 pthreads_h952cde7_2, OpenBLAS libblas/libcblas/liblapack wrappers and no MKL. Versus frozen default #2 (37 packages, 184,055,507 bytes), removes ten names (icu, libhwloc, libiconv, libwinpthread, libxml2, libxml2-16, llvm-openmp, mkl, tbb, tcm), adds libopenblas, changes three wrapper builds, 24 common unchanged exact hashes; net nine fewer and 134,318,195 fewer bytes (~73%). Preserve full [observed OpenBLAS manifest](evidence/topografi50-conda-win64-metadata-run-50121319331.json) SHA256 `13bed1f10dc959405535895ae5f7aacb4b0f4e1578640bd2462c46d04b609d8a`. Installed/runtime_verified/security_cleared/accepted_reference all false. Prefer OpenBLAS as bounded review candidate only, no more BLAS solves needed. No new runtime or real data authorization.

New [public metadata review workflow](../.github/workflows/topografi50-conda-candidate-review.yml) and [standard-library script](../scripts/topografi50_conda_candidate_review.py) read the exact SHA-pinned candidate and validate original plan contract and count/size, then on explicit main-only dispatch with confirm_public_metadata_review=true perform at most 28 public Anaconda release GETs (one exact release per package) and one OSV PyPI batch for numpy, packaging, pip, setuptools, shapely, wheel. No solver/bootstrap invocation, archive download, credentials, install, owner-PC execution, Azure, provider or real data operations. Fixed endpoints, no proxy/redirect, 10s socket timeout, 4 MiB response cap per request, 8-minute job. Compare exact filename, SHA256 and bytes, report main label observation, dependency metadata parity (repodata patches may differ), registry license declaration or unavailable; only normalized names/status/IDs and safe license strings emitted. Incomplete identities or OSV reply fail job; metadata deviations, advisory IDs, missing label/licence require review even if job green. Seven local synthetic tests passed; PR CI and live registry response schema unverified. OSV [covered ecosystems](https://google.github.io/osv.dev/data/) do not list Conda: empty PyPI results do not clear Conda-native artifacts. [OpenBLAS security policy](https://github.com/OpenMathLib/OpenBLAS/security) identifies older CVE-2021-4048 before 0.3.18; [OpenBLAS changelog](https://github.com/OpenMathLib/OpenBLAS/blob/develop/Changelog.txt) 0.3.34 notes concurrency and memory-access fixes. [OpenSSL 3.6.5 release notes](https://openssl-library.org/news/openssl-3.6-notes/) identify a security patch release; [GEOS release table](https://libgeos.org/usage/download/) lists 3.15.1. These limited upstream observations do not constitute exhaustive current advisories, build validation or native/bootstrapping clearance. Remaining review: all native/upstream components incl Python, GEOS, SQLite, OpenSSL, libexpat, liblzma, libffi, bzip2, zlib, OpenBLAS/LAPACK, Tk, VC/UCRT, certificates/tzdata, wrappers and ABI, native DLL provenance, Micromamba bootstrap and its embedded libraries/runtime, license applicability. Explicit separate installation decision and hosted synthetic runtime parity with unchanged safety/geometry contract before real Norrbotten topology. Original affected PyPI runtime remains HOLD. National reference, 3,747 Satmosaik QA and resumed Sentinel/Copernicus plan unchanged; no production flags or customer publication.


### 2026-12-17 – Conda metadata review #2 verified, new native Expat blocker

[#1627](https://github.com/dahlinrobert-lgtm/Skog/pull/1627) merged at `f25934ce773b44b461bd2200e227c1f6fe2fea43`; [main workflow #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50128531977) same SHA, fixture job 154569268874 7/7 tests, public-metadata job 154570110832 success. Registry identities (SHA/size/filename), labels main, dependencies equal, declared licenses 28/28; six PyPI OSV entries completed, no IDs. Preserve [exact observed review](evidence/topografi50-conda-candidate-review-run-50128531977.json) SHA256 `0a34edbba78ab807f354e0215d2cb3055b5d7c0a0a8f3e25c645784bcf573735`, bound to existing 28-package manifest; additional offline replay regression, 8/8 local tests, CI pending. No package bytes/runtime, native/bootstrap/license clearance or accepted reference. New [native advisory hold](SATMOSAIK_NORRBOTTEN_CONDA_NATIVE_ADVISORY_HOLD_20261217.md) records upstream libexpat 2.11.0 affected by CVE-2026-141595 and CVE-2026-154165; fixes merged Dec 2 and Dec 16 after Nov 23 release, exact selected Conda build h5461014_0 has no patch evidence in Nov 24 feedstock recipe/build script. Configuration-specific CVE-2026-137951 and open upstream issue #1160 further reviewed. No direct XML import found in the inspected topology/schema/coordinate scripts, not transitive reachability proof or waiver. **HOLD OpenBLAS candidate and original PyPI candidate; no installation/real scan.** Await official patched win-64 libexpat release/build and provenance, review all remaining native/bootstrap/license risks; only then one new pinned solve and separate installation/byte verification and synthetic-runtime decision. No repeat unchanged metadata workflow. While waiting, recommend independent offline Sentinel V2 cohort/control/negative-reference review (existing replay already verified; no live STAC/pixels/Azure/production), retaining F03/F04 gates and geographic reference/Satmosaik acceptance sequencing. No source/runtime/config/production flags changed.


### 2026-12-17 – Sentinel independent reference eligibility, synthetic-only preparation

PR [#1630](https://github.com/dahlinrobert-lgtm/Skog/pull/1630) merged; its [fixture workflow](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50130119190) 8/8 tests, public-metadata job skipped as intended, snapshot and customer UI checks successful. Expat/native HOLD unchanged; no fresh advisory review or solve. While waiting, resume the independent Sentinel V2 offline track. Prior frozen [replay](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49038364802) already recorded: five polygons, 232 metadata entries, 3/5 with pairs, 71 combinatorial pairs (not independent observations); no new replay or scene requests. Provisional Inkomdatum+42 anchor is not a verified change date. Candidate inventory audit #9: 1,631 candidate records, zero verified independent references and zero negative controls; counts are separate datasets, not interchangeable.

New [synthetic-only eligibility contract](../scripts/sentinel_reference_eligibility.py), [tests](../tests/test_sentinel_reference_eligibility.py) and [PR-only workflow](../.github/workflows/sentinel-reference-eligibility.yml) implement conservative fixture rules from [independent-reference design](SENTINEL_INDEPENDENT_REFERENCE_DESIGN_2026-12-09.md). Direct independent aerial/field evidence only; hypothetical product provenance, rights, actual dates, same-area coverage, time adequacy, blinded selection/review and reviewer agreement required. Negative requires positive observed stability bracketing the entire evaluation window, never absence from harvest inventory; positive/other-change fixture interval conservatively must fit wholly in window. Uncertain/disagreeing cases indeterminate; malformed input fails closed; explicit synthetic confirmation; real-reference and model-evaluation authorization always false. Ten local standard-library tests passed; PR CI pending. No new packages, reference data, assets, raster, external data queries, Azure, production changes, or customer publication. Next: verify PR CI, then prepare synthetic cohort-level split/leakage and duplicate-control checks (groups, abstentions, denominator) before any independent reference sourcing; actual imagery/field access, use rights, physical evidence adequacy and real pilot require separate review/approval. F03/F04, Norrbotten topology, national land-water and 3,747 Satmosaik QA gates unchanged.


### 2026-12-17 – Synthetic Sentinel reference cohort dependency and denominator guard

PR [#1634](https://github.com/dahlinrobert-lgtm/Skog/pull/1634) merged at `58af003b1109b897b21900a0f15ac7dacc5f482e`. [PR fixture run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50151226631), job 154649136907, log confirms 10/10 tests; customer UI and snapshot storage checks also succeeded. Added [synthetic-only cohort audit](../scripts/sentinel_reference_cohort_guard.py) and [tests](../tests/test_sentinel_reference_cohort_guard.py) to the same PR workflow. Re-runs the eligibility contract on each fixture; duplicate row IDs fail closed, shared canonical event/control unit, evidence, supplied spatial block or acquisition IDs link transitively even through an indeterminate row. Cross-split links block the test candidate denominator; conservative forward-time split spans include observation dates and evaluation windows, touching/reversed intervals block too. Fully eligible homogeneous single-split groups count at most once; mixed or indeterminate groups abstain, other-change groups reported separately, every row retained in accounting. Binary candidate test-group count suppressed for any leakage, temporal violation, missing development/test, or missing positive/negative test group. No actual GIS proximity calculation, source identity verification, statistical independence/ESS, real reference or model evaluation authorization. IDs and block membership are fixture assertions; grouping by shared resources and strict temporal ordering are conservative test policies, not validated real-world sampling criteria. 13 new + 10 prior standard-library test methods passed locally, PR CI pending. No new packages, real data access, external source requests, pixels, Azure, production or customer publication. Next: verify CI, then prepare synthetic frozen cohort manifest/selection provenance and locked split integrity (seed, candidate frame version, strata, inclusion/exclusion and manipulation tests); actual source rights/access, acquisition dates and geographical grouping remain separately gated. Expat/native HOLD, F03/F04, Norrbotten, national reference and 3,747 Satmosaik QA sequencing unchanged.


### 2026-12-17 – Synthetic frozen Sentinel reference selection manifest

PR [#1636](https://github.com/dahlinrobert-lgtm/Skog/pull/1636) merged at `cfaedd4c3b10f24e2cf4c74a5495b2d8ef2512d8`. [PR fixture run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50152545070), job 154653775167, log confirms 23/23 tests; customer UI and snapshot checks also succeeded. Added [selection manifest](../scripts/sentinel_reference_selection_manifest.py), [tests](../tests/test_sentinel_reference_selection_manifest.py) and expanded same PR workflow. Synthetic frame (1–1,000 candidate rows) audited in full before selecting: cross-split leakage/temporal violations rejected even if a bridge would be excluded; dependency groups crossing strata rejected. Explicit per-split/stratum group quota, bounded integer seed, SHA256-ranked groups (ranking independent of eligibility/model output); select/exclude whole groups, including uncertain rows when ranked in quota. Canonical ASCII JSON binds frame version and digest, every row/stratum, seed, quotas, rank/inclusion/exclusion ledger and both full-frame/selected audits. Exact bytes verified against separately held SHA256 plus deterministic rebuild from expected inputs; synthetic golden pin `ec6d7202f6ae3d51e3b1fe27d0eb5fb64cecaab3830bd837090eabac596bb4ac`. 14 new + 23 previous tests passed locally; PR CI pending. No real reference/statistical independence/model evaluation authorization, no signature, trusted timestamp, production preregistration or real probability-sampling proof; external pin must be retained separately and cannot be replaced with a digest supplied alongside manipulated data. Next after CI: prepare synthetic append-only pre-evaluation lock/receipt and result-binding contract with explicit manifest identity, replay/substitution and post-lock mutation tests; no model evaluation or real imagery requested. Real pilot source rights/access, dates, block construction and sampling design separately gated. Expat/native HOLD, F03/F04, Norrbotten, national reference and 3,747 Satmosaik QA sequencing unchanged.


### 2026-12-17 – Synthetic Sentinel pre-evaluation lock and result-binding ledger

PR [#1638](https://github.com/dahlinrobert-lgtm/Skog/pull/1638) merged at `0a76c4208d1aae5dcbddf0f4e824f6521096c5e1`. [PR fixture run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50153796635), job 154658162353, log confirms 37/37 tests; customer UI and snapshot checks also succeeded. Added [synthetic lock ledger](../scripts/sentinel_reference_lock_ledger.py) and [tests](../tests/test_sentinel_reference_lock_ledger.py) to existing PR workflow. Immutable in-memory tuple entries form a domain-separated SHA256 chain; independently retained current checkpoint binds count and head; all entries validated in order. Lock verifies exact manifest pin/rebuild and rejects blocked selected audit; binds unique lock/run/manifest identity, hypothetical model/protocol hashes and lock receipt. One dummy result per lock; explicit claim must match all registered fields, payload digest bound to result receipt; duplicate IDs, replay, stale/mismatched checkpoint, truncation/reorder, post-lock changes, substituted claims/results rejected against current trusted pin. Bounded 128 entries and 64 KiB dummy result. 14 new + 37 previous standard-library tests passed locally; PR CI pending. No real model execution, authorization, real source or raster access, installation, Azure or production changes. Not a durable append-only store, authenticated checkpoint, trusted timestamp, actual model/protocol byte verification, concurrency/CAS or crash recovery; replacing the trusted checkpoint with an attacker-selected alternate branch can make that branch pass (explicit test). Next after CI: synthetic local durable transactional append/CAS and recovery contract using expected head, test concurrent writers, interrupted commits and stale/replayed requests without real data; trusted external anchoring remains separately gated. Real pilot source rights/access, dates, block construction and sampling design separately gated. Expat/native HOLD, F03/F04, Norrbotten, national reference and 3,747 Satmosaik QA sequencing unchanged.


### 2026-12-17 – Synthetic local transactional Sentinel lock store

PR [#1640](https://github.com/dahlinrobert-lgtm/Skog/pull/1640) merged at `2616a3ac68dde37ccfd705b5d59b332afd12935b`. [PR fixture run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50154898685), job 154662052213, log confirms 51/51 tests; customer UI and snapshot checks also succeeded. Added [synthetic SQLite lock store](../scripts/sentinel_reference_lock_store.py) and [tests](../tests/test_sentinel_reference_lock_store.py) to existing PR workflow. Explicit create-only local fixture, existing DB opens without implicit creation; rollback journal DELETE and synchronous FULL on writer, bounded busy wait, BEGIN IMMEDIATE before comparing caller-held expected count/head. Entire canonical hash chain reverified, bounded 128 entries/4 KiB serialized entry; insert and conditional state CAS commit together. Read-only consistent verification against supplied checkpoint; previous ledger and manifest semantics unchanged. Local 13 new + 51 existing standard-library tests passed; PR CI pending. Tests include two independent spawned writers on one head (one commit/one stale), busy writer failure without partial append, exception rollback, real process exit before commit and after commit (prior or independently predicted next checkpoint), reopening, replay, old receipt verification, direct mutation/truncation and oversized entry rejection. Synthetic ledger metadata only; payload bytes and manifests are not retained by store. Private trusted fixture directory assumed; no adversarial pathname/schema/file protection, external authenticated anchor/durable custody, power-loss certification, production persistence or real execution/authorization. Caller must retain current expected head and precompute/retain expected successor for post-commit ambiguity; do not promote observed DB head by itself. Next after CI: synthetic separate checkpoint custody/reconciliation with explicit pending intent and confirmed head, test interrupted cross-boundary commit and rollback/replay; then bounded source metadata/rights feasibility decision before real references. No new packages, source requests, pixels, Azure or production changes. Expat/native HOLD, F03/F04, Norrbotten, national reference and 3,747 Satmosaik QA sequencing unchanged.


### 2026-12-17 – Synthetic separate checkpoint custody and pending-intent reconciliation

PR [#1641](https://github.com/dahlinrobert-lgtm/Skog/pull/1641) merged at `3337f625ce82e49f24546226f8aea80baf976fc8`. [PR fixture run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50156220436), job 154666741381, log confirms 64/64 tests; customer UI and snapshot checks also succeeded. Added [synthetic checkpoint custody](../scripts/sentinel_reference_checkpoint_custody.py) and [tests](../tests/test_sentinel_reference_checkpoint_custody.py) to PR workflow. Separate create-only local custody DB, distinct fixture paths (including existing same-file alias check), confirmed checkpoint plus at most one persisted pending intent binding prior and independently predicted successor and operation kind. Cooperative writers serialize through custody reservation; prepare verifies expected primary history, existing pure ledger computes successor, pending commits before primary append. Apply recomputes same operation, checks successor before write, then verifies committed pin and confirms via custody CAS/completed intent ledger. Reconcile under reservation validates only old or predicted successor; old remains pending for exact retry, predicted successor may be confirmed; unexpected valid alternate head or corrupt chain blocks without promotion. Completed/replayed/stale or conflicting intents rejected. Confirmed read blocked while pending; lost synthetic lock claim reconstructable from confirmed history. 14 new + 64 prior standard-library tests passed locally; PR CI pending. Tests include real spawned process exits before primary commit, after primary commit, before/after custody confirmation commit; two independent competing preparers; alternate branch, corruption, replay and alias rejection. This is trusted-local two-file cooperative fixture, not distributed atomic commit, authenticated external checkpoint, power-loss proof, malicious filesystem defense or protection if custody itself is rolled back/replaced. No real reference/model execution/authorization, actual pilot source access, pixels, Azure, production or installations. Next after CI: bounded public source metadata/rights feasibility review for Lantmäteriet independent aerial/orthophoto candidates, exact product/terms and acquisition-date availability; no imagery/asset requests or new orders without separate approval. F03/F04, Expat/native HOLD, Norrbotten, national reference and 3,747 Satmosaik QA sequencing unchanged.


### 2026-12-17 – Sentinel independent orthophoto public-source feasibility

PR [#1643](https://github.com/dahlinrobert-lgtm/Skog/pull/1643) merged at `56e65c14d82ed67cfca1ed78e70d76c6f8d2c19c`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50157884099), job 154672568487, verified log 78/78 OK, customer UI and snapshot checks succeeded. [Public-source feasibility review](SENTINEL_ORTHOPHOTO_SOURCE_FEASIBILITY_2026-12-17.md): Ortofoto Nedladdning is preferred candidate, public STAC/COG listing fee-free, but the currently linked personal-data terms (v1.2, 2026-12-04) apply CC BY 4.0 with additional duties, not CC0; older indexed product documentation and fee PDF disagree with base listing on legal review. Actual account permission, applicable terms/review, lawful processing, storage/transfer and derivative/customer rights not verified. Product cadence is not event-specific date evidence; actual per-area acquisition/seam coverage, collection IDs and field semantics unverified. Reserve Flygbilder is a distinct paid product. Proposed metadata-only coverage feasibility <=5 potential positives + <=5 potential controls in one small coastal Norrbotten study area (Luleå/Boden suggested, not selected). No new order, actual catalogue query, asset request, installation, real evaluation, Azure, production or publication. Next: confirm exact product/account rights and legal-review status (or separately approved provider inquiry); then separately authorize bounded capability metadata probe, no imagery or actual AOI search. Original reference inventory zero verified references/negative controls; synthetic custody does not certify external custody. F03/F04, Expat/native HOLD, Norrbotten topology, national reference and 3,747 Satmosaik QA unchanged.


### 2026-12-17 – Orthophoto public STAC root reachable; account permission deferred

PR [#1645](https://github.com/dahlinrobert-lgtm/Skog/pull/1645) merged at `a2b22f7e3d344da96da80b1fd682e2479c41a723`; [customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50159677454) completed successfully. Operator reported Geotorget account permission listing failed to load; screenshot shows a signed-in page with an error fetching permissions, not evidence that permission is absent. At operator request, one unauthenticated public navigation to `https://api.lantmateriet.se/stac-bild/v1` returned a rendered STAC Catalog JSON, id `lantmateriet-stac-bild`, STAC 1.0.0, declaring core, collections and item-search capability and linking collections/conformance/search. Catalog describes separately permissioned orthophoto and true-orthophoto products with differing terms. No HTTP status or authenticated entitlement inferred solely from rendered JSON. Separate cloud browser navigation to Geotorget account management redirected to Lantmäteriet sign-in; no credentials entered, no account rights list retrieved. No collection/item/search/asset request, no order, no secret use, no image download. This is positive service-root reachability evidence only, not a declaration of product entitlement, actual collection/date coverage, legal-review status or lawful processing/customer rights. Operator explicitly allows deferral if access cannot be established; retain Ortofoto Nedladdning as preferred independent reference candidate, permission/terms HOLD, do not make it a blocker to synthetic Sentinel V2 preparation. Resume independent source work later after actual product permission and terms confirmation, explicitly authorized bounded metadata-only capability review, and separate imagery authorization. Meanwhile continue source-neutral offline reference-review fixtures; do not treat Skogsstyrelsen harvest inventory, Sentinel or Satmosaik as verified independent labels by substitution. No real evaluation, customer claims, Azure or production changes. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik geographic QA unchanged.


### 2026-12-17 – Geotorget account listing restored; vector entitlement is distinct

PR [#1648](https://github.com/dahlinrobert-lgtm/Skog/pull/1648) merged at `f4a11e04739f057e9d6d97f70ea18a15f79c0dc7`; [customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50161936609) successful. Operator reports account listing restored and provides a screenshot showing Belägenhetsadress Nedladdning, vektor; Fastighetsindelning Nedladdning, vektor; Geotorget; Geotorget Nedladdning; Kommun, Län och Rike Nedladdning; Ortnamn Nedladdning, vektor. The listed endpoints are STAC vector and Geotorget download; supplied documentation URL is `https://api.lantmateriet.se/stac-vektor/v1/api.html`. Neither Ortofoto Nedladdning nor STAC image endpoint appears in the supplied listing. This is operator-provided evidence, not an authenticated API probe or proof that no additional entitlement can exist. Do not equate STAC vector permission with Ortofoto Nedladdning / `https://api.lantmateriet.se/stac-bild/v1`. Existing public image-root reachability remains verified; product/account entitlement and applicable rights/review HOLD until specific confirmation. No account identifiers, credentials or screenshot stored in repository; no application, order, asset request or new live source call undertaken. Preserve earlier source status and defer orthophoto-specific real work.


### 2026-12-17 – Synthetic source-neutral blind review and two-vote reconciliation

Added [blind-review fixture](../scripts/sentinel_reference_blind_review.py) and [tests](../tests/test_sentinel_reference_blind_review.py) to the existing PR-only contract CI. Packet exact-schema canonical JSON contains only opaque fixture ID, source category, same-area and two distinct evidence digests, before/after acquisition dates and evaluation window; no expected class, candidate ID, split, or model prediction. External trusted packet pin plus exact rebuild required; two separately supplied distinct assigned reviewer IDs, votes bound to exact packet SHA-256, strict observation enums/booleans and no contradictory asserted stability. Incomplete review remains pending/indeterminate; any vote disagreement remains indeterminate without override. Agreement derives class from observations (not a requested class) and passes the existing source, time-window, stability and explicit hypothetical custodian gates through eligibility; unsupported or uncertain rows abstain. Deterministic receipt binds sorted reviewer assignment, vote digest, custodian gate digest, exact packet pin and outcome; all real-reference and model-authorization flags false. This proves only synthetic schema/reconciliation and not true reviewer identity, actual blind access separation, evidence bytes or independence, signatures, trustworthy time, durable vote submission or external custody. The caller must retain expected reviewer assignment and packet pin separately. 78 baseline + 13 new Python 3.12 standard-library tests passed locally (91 total); hosted PR CI pending. No new packages, real data, model run, Azure or production changes. Next after CI: synthetic frozen selected-row to opaque packet mapping and blind batch completeness/receipt binding, retaining failures/abstentions and preventing packet substitution, duplicate packet mapping, cross-row vote submission or exclusion after observing model outputs; no actual label or evaluation before source approval. Real reference inventory remains zero verified references/negative controls. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and geographic QA of 3,747 Satmosaik records unchanged.


### 2026-12-17 – Synthetic frozen private blind-batch mapping and completeness receipts

PR [#1649](https://github.com/dahlinrobert-lgtm/Skog/pull/1649) merged at `71fa8c68150afcbfd21ab0b8bec920def0f59a5d`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50162863438), job 154690214651, verified log 91/91 OK; customer UI and snapshot checks also succeeded. Added [synthetic blind-batch fixture](../scripts/sentinel_reference_blind_batch.py), [tests](../tests/test_sentinel_reference_blind_batch.py) and expanded existing PR-only contract CI. Exact selection manifest pin and full deterministic rebuild required; private batch plan accounts for every selected row exactly once, with opaque packet identity unique within batch or explicit bounded unavailable reason. Reject excluded/unknown/duplicate rows, duplicate packet IDs, and mismatch of frozen source category/acquisition dates/evaluation window. Private plan binds packet bytes/digest, assigned roster and custodian-gates digest; packet projection remains the prior blind schema (no row ID, expected class, split or model score). Do not expose private plan/receipts to reviewers. Caller-held independent plan pin, exact rebuild and prior two-vote reconciliation reject substituted packets, changed roster/gates, cross-packet vote, duplicates and unexpected submissions. Missing submission yields pending receipt; unavailable, partial, disagreement, agreed abstention and eligible fixture outcomes counted separately, all selected rows retained even when all unavailable; completion means two votes for every selected row, never label quality. Canonical batch receipt binds selection and plan digests, row receipts and status counts, exact receipt pin + deterministic rebuild from expected submissions. No model predictions, metrics, re-selection or changed candidate frame. 91 baseline + 15 new Python 3.12 standard-library tests passed locally (106 total); GitHub PR CI pending. Existing selected candidate labels are hypothetical frame assertions, not actual labels or result truth. No proof of geometry/evidence byte identity, reviewer independence, true access separation, authentication, trusted time, cross-batch global packet uniqueness, durable vote history, anti-rollback or external custody; trusted fixture caller supplies and retains expected inputs and pins. Each reconciliation is a snapshot, not immutable vote ingestion; no promotion of observer-supplied pins. Next after CI: synthetic post-review dependency-group accounting on the exact frozen selected groups and verified batch receipt, retain all missing/abstaining/disagreeing members, suppress binary candidate denominator on unresolved/leaking/mixed groups as appropriate; no performance evaluation or source substitution. Ortofoto-specific entitlement/terms HOLD, independently verified reference/negative-control inventory remains zero, F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, model execution, Azure, production or customer publication.


### 2026-12-17 – Synthetic post-review frozen-group accounting and dependency guard

PR [#1650](https://github.com/dahlinrobert-lgtm/Skog/pull/1650) merged at `0c653c2ee823c74fc360a9d5766ef1a9f33bc310`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50164122164), job 154694651257, verified log 106/106 OK; customer UI and snapshot checks also succeeded. Added [post-review group fixture](../scripts/sentinel_reference_post_review.py), [tests](../tests/test_sentinel_reference_post_review.py) and expanded existing PR-only contract CI. Requires separately held exact selection, batch plan and blind-batch receipt pins and deterministic rebuild from expected inputs/votes. Retains the exact previously selected dependency groups (whole groups, all row memberships and split/stratum) and accounts for every selected row status; excluded rows cannot enter. Post-review eligible class is from actual fixture vote reconciliation, not the pre-review hypothetical candidate label. One homogeneous fully eligible group counts at most once; other_change counted separately, any unavailable/pending/disagreement/abstention member blocks whole group, mixed eligible classes block whole group. Compare supplied area digest and evidence digest occurrences across distinct frozen groups, including before/after evidence roles and pending/abstaining packets, area and evidence namespaces separate. Shared digest within an already frozen group allowed; new cross-group conflict blocks affected groups and global candidate denominator, report cross-split conflicts explicitly; never merge, split, replace or rerank selected groups after review. Conservative synthetic policy suppresses binary test candidate-group count on any unresolved/mixed/conflicting selected group in any split, missing development/test or missing positive/negative test group; per-partition counts remain descriptive, no statistical sample-size or accuracy assertion. Deterministic private report binds exact selection/plan/batch receipt digests and per-group status counts/membership; independent report pin and exact rebuild verifier. 106 baseline + 14 new Python 3.12 standard-library tests passed locally (120 total); GitHub PR CI pending. Supplied hash equality is not verified physical evidence or geometry, overlap detection, statistical independence, real reviewer identity, cryptographic signature, trusted chronology or anti-rollback. No model metrics, predictions or execution. Next after CI: synthetic pre-evaluation intent binding to a separately retained exact post-review report/receipt and eligible group list, fail closed for blocked report, no actual evaluation or production custody and no claim that pre-review prototype ledger alone authorizes execution. Ortofoto entitlement/terms HOLD, independently verified reference/negative-control inventory remains zero, F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Synthetic post-review pre-evaluation intent commitment

PR [#1652](https://github.com/dahlinrobert-lgtm/Skog/pull/1652) merged at `30391b19e695dd63e0bd2337fbb57ebb887566cf`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50165171610), job 154698327297, verified log 120/120 OK; customer UI and snapshot checks also succeeded. Added [synthetic post-review intent](../scripts/sentinel_reference_evaluation_intent.py), [tests](../tests/test_sentinel_reference_evaluation_intent.py) and expanded existing PR-only contract CI. Full prior selection, plan, batch receipt and post-review report exact-pin/rebuild chain required from separately held expected inputs, no blocked report/group, no missing positive or negative test group. Canonical private intent binds bounded intent/run IDs, hypothetical model/protocol hashes, exact four upstream digests, all reviewed group IDs/split/stratum/class and row membership, and deterministic fixed scope of all binary test groups one per frozen group; other-change test groups remain separately accounted, development/calibration groups never included in binary test scope. No caller-chosen subgroup, candidate pre-review label, reranking or predictions. Independently retained intent SHA-256 plus byte-for-byte rebuild rejects changes to scope, IDs, model/protocol hashes, reviews/roster or upstream pins even when replacement artifacts are internally consistent but differ from original pinned intent. 120 baseline + 13 new Python 3.12 standard-library tests passed locally (133 total); GitHub PR CI pending. This is a private content commitment, not an actual model lock/authorization, signature, authenticated time or proof that intent predates predictions, actual model/protocol byte verification, one-use/replay protection, persistent ledger or external custody. Never give private class-labelled intent to a real model/reviewer. No integration with pre-review prototype ledger, no model execution or metrics. Next after CI: synthetic label-free scoped result claim and exact group completeness/substitution checks bound to this intent (only dummy fixture payloads, no accuracy or real model execution); separately consider authoritative one-use custody after source gates, not inferred from previous prototype. Ortofoto entitlement/terms HOLD, independently verified reference/negative-control inventory remains zero, F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Synthetic opaque result scope and exact dummy result binding

PR [#1654](https://github.com/dahlinrobert-lgtm/Skog/pull/1654) is merged; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50166118705), job 154701670360 log, verified 133/133 tests OK; customer UI and snapshot checks also succeeded. Added [scope/result fixture](../scripts/sentinel_reference_scoped_result.py), [tests](../tests/test_sentinel_reference_scoped_result.py), and expanded existing PR-only contract CI. Private projection rebuilds and independently pins the exact upstream intent chain. Domain-separated HMAC-SHA256 with a caller-held 32-byte synthetic key gives one opaque token per frozen binary test group; the exported scope contains the exact intent digest (binding the run), model/protocol hashes, sorted unique tokens and count, not raw group/row identifiers, class labels, splits, strata, or raw run/intent IDs. Public result builder receives only the scoped contract/pin and exactly one fixed 32-byte dummy value per opaque token; canonical claim binds scope/intent/model/protocol and token-specific payload hashes. Strict bounded canonical scope and exact token set reject missing, extra, duplicate, foreign or wrongly typed values; identical dummy values on different tokens remain permissible. Private verifier reconstructs scope and claim against separately retained pins, key, expected inputs/results; a repinned forged scope, swapped dummy payloads, rehashed mutation, cross-run or changed inputs do not pass against original expectations. 133 baseline + 14 new Python 3.12 standard-library tests passed locally (147 total); GitHub PR CI pending. No actual anonymization/blinding, real model execution, prediction truth/accuracy, trusted chronology, authentication, separate durable key custody or replay/one-use proof. Repeat verification is deliberately not consumption; all actual authorization/verification flags remain false. Synthetic trusted caller must hold key and independent expectations privately. Next after CI: design and rehearse a separately held synthetic one-use post-review intent/scope/claim receipt boundary, covering duplicate use, stale state and crash/recovery without implying real authorization or silently reusing the pre-review ledger. Ortofoto entitlement/terms HOLD; independently verified reference/negative-control inventory remains zero; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Synthetic post-review one-use result reservation and receipt

PR [#1656](https://github.com/dahlinrobert-lgtm/Skog/pull/1656) merged at `f95a6a5887a005fec34c930e4f4d0b932c676eaa`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50167314808), job 154705860131, log verified 147/147 OK; customer UI and snapshot checks also succeeded. Added [post-review result custody](../scripts/sentinel_reference_result_custody.py), [tests](../tests/test_sentinel_reference_result_custody.py) and expanded existing PR-only contract CI. One independently pinned frozen intent and scope per explicitly create-only private SQLite fixture store, separate from submitted result artifacts and the earlier pre-review prototype ledger. Reservation rebuilt from exact upstream intent/opaque scope before result acceptance; consume and read-only recovery independently rebuild the complete scoped claim and upstream chain. BEGIN IMMEDIATE and null-to-single-claim CAS atomically store claim pin and canonical bounded receipt in one transaction (DELETE rollback journal, synchronous FULL). Repeated identical and competing different submissions fail once consumed; wrong/stale scope, claim, changed upstream or corrupt receipt fail closed. Recovery of a committed result requires the independently held expected claim, returns the same receipt without another consumption, never discovers authority from the store. Local 147 baseline + 11 new Python 3.12 standard-library tests passed (158 total), including competing independent SQLite connections from two threads and actual subprocess termination before and after commit; post-commit response loss recovered and pre-commit transaction rolled back. GitHub PR CI pending. Bounded single-intent test, not a global run ledger, external checkpoint, independently administered storage, adversarial path/rollback protection, power-loss certification, authenticated timing, actual execution lock or proof that real model evaluation occurred. Cooperating callers must use the same trusted fixture path and independently held pins/key/inputs; deletion/recreation, separate paths and malicious replacement of the store are outside this model. Receipt contains only digests and false actual authorization/model/reference flags, not source labels or actual predictions. Next after green CI: consolidate the synthetic end-to-end acceptance/remaining-gap matrix and recheck independent reference-source readiness (existing evidence only; real access/download and real evaluation require separate gates/authorization). Do not extend local custody claims to actual source or model execution; separate external anchoring and identity/timing are still needed before any real one-use execution claim. Ortofoto entitlement/terms HOLD; independently verified reference/negative-control inventory remains zero; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Integrated synthetic reference acceptance and real-source transition gate

PR [#1658](https://github.com/dahlinrobert-lgtm/Skog/pull/1658) merged at `7ec467eb65b7749713186104de89cfe78d77fbe7`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50168280438), job 154709204680 log verified 158/158 OK; customer UI and snapshot checks also succeeded. Added [ordered end-to-end fixture tests](../tests/test_sentinel_reference_end_to_end.py) and expanded existing PR-only contract CI. Reserve the exact frozen intent/scope before constructing dummy results in the test program, verify all stages through single fixture receipt and read-only recovery, reject incomplete review before file creation and substituted upstream/incomplete result without consumption. 158 baseline + 3 new local Python 3.12 tests passed (161 total); GitHub PR CI pending. No new runtime or real evaluation implementation, only integrated fixture rehearsal. See [acceptance/gap matrix and next decision](SENTINEL_REFERENCE_TRANSITION_GATE_2026-12-17.md). Existing-source evidence only: 1,631 candidate records, zero verified independent references/negative controls. Ortofoto Nedladdning preferred but actual product entitlement/applicable terms HOLD; vector permission is not image permission. Flygbilder/SLU separate unverified alternatives. Next after CI: obtain product-specific entitlement/terms evidence or separately approve a bounded provider inquiry; only after those gates and separate approval stage capability metadata-only probe, no imagery or actual AOI search. Do not equate fixture ordering, local custody or hash checks to trusted time, external custody, independence, genuine blinding or real model authorization. No additional generic fixture expansion merely to increase count; other approved tracks may progress while source evidence is pending. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Owner confirms Ortofoto entitlement; annual/seasonal coverage archives inventoried

PR [#1660](https://github.com/dahlinrobert-lgtm/Skog/pull/1660) merged; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50169297443), job 154712718428 log verified 161/161 OK; customer UI and snapshot checks also succeeded. New owner screenshot explicitly lists Ortofoto Nedladdning / STAC-bild, superseding previous vector-only account observation; authenticated API usability not verified. [Owner evidence, product/terms and offline coverage inventory](SENTINEL_ORTHOPHOTO_OWNER_EVIDENCE_2026-12-17.md): supplied product PDF 2025.02 links the personal-data terms (supplied v1.2, 2026-12-04, CC BY 4.0 with attribution and applicable data-protection obligations); current public product overview reports fee-free/no legal review, not an account-specific legal determination. Actual processing/storage/transfer and customer use remain separately gated. Product describes datetime as dominant contributing image acquisition, start/end as oldest/newest contributing captures; actual image footprint/seam dates are essential, metadata GeoJSON is a separate asset, no actual item/asset access verified. Local standard-library inventory: annual ZIP 2006–2026, 21 polygon shapefile groups with 806 DBF/index-matched records; 2026 seasonal ZIP one group, 21 records; both CRC OK, declared EPSG:3006, SHP/SHX framing verified, no deleted DBF rows. These are aggregate coverage polygons, not independent observations, exact dates or distinct image counts; overlap possible; coordinates/topology/actual AOI coverage and supplier identity not established. No raw files/account identifiers/credentials in repo, no new authenticated source requests or asset fetching. Next: separately authorize preparation of tightly bounded local read-only capability probe (root/conformance/collections only; proposed budget and stop rules in evidence doc), confirm intended metadata processing environment/terms; run only after separate authorization. AOI pilot and asset metadata/image access separate. Verified independent references/negative controls remain zero; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, Azure, production or customer publication.


### 2026-12-17 – Bounded local Ortofoto STAC capability probe staged, execution not authorized

PR [#1662](https://github.com/dahlinrobert-lgtm/Skog/pull/1662) merged at `f2e11300323b427a88cbd7c5322604c386a580bb`; [customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50170886018) succeeded. Owner expressly approved implementation and local fixture tests only. Added [capability probe](../scripts/orthophoto_stac_capability_probe.py), [offline tests](../tests/test_orthophoto_stac_capability_probe.py) and [PR-only fixture CI](../.github/workflows/orthophoto-stac-capability-fixture.yml). Local Python 3.12 standard-library 18/18 new tests passed; all 161 unchanged Sentinel reference tests also passed locally (179 total across two suites). Previous 25 Sentinel source/test blobs matched main. Hosted new CI pending; no live API requests or credentials used. Probe default CLI blocked, future live adapter requires BOTH explicit live-metadata-only and local-environment/terms confirmations and an interactive console for hidden Basic username/password input (no secret in CLI args, env, repository or logs; private subprocess stdin only). Basic chosen from product documentation; no OAuth2 implementation. Direct HTTPS with default TLS verification, one fixed GET each to `/stac-bild/v1/`, `/stac-bild/v1/conformance`, `/stac-bild/v1/collections` on api.lantmateriet.se:443. Root exact known catalog ID and STAC 1.0.0, single announced conformance/data links to exact enumerated paths (STAC Collections 1.0.0 [spec](https://api.stacspec.org/v1.0.0/collections/)); does not dereference untrusted hrefs. Stop on unknown, ambiguous, missing or unexpected links/schema, redirect, non-200, duplicate JSON key, malformed/oversize/non-JSON/encoded body, pagination or timeout. Max 3 attempts, one page each, 1 MiB bounded body, 15 s per subprocess and monotonic 60 s sequence budget, no retries; standard subprocess timeout is not certification of hard deadline under arbitrary OS process-spawn delays. No search/items/asset/GeoJSON/COG/AOI, no proxy configured, no token acquisition. Sanitized bounded stage summaries only, exact catalog ID/version, count and recognized STAC conformance booleans, collections count; no collection IDs disclosed (none yet preapproved), raw body, coordinates, hrefs or server error content. Completion means only the fixed capability sequence returned acceptable metadata, never authenticated product entitlement (root may be public), collection coverage, source identity beyond normal TLS or actual reference/use authorization. Fixture transport mocked; actual subprocess tested only inert/malformed cases, not real TLS or auth. Existing user screenshot and product terms evidence unchanged, actual processing/storage/transfer still separately gated. Probe script SHA-256 `9a685ef6cff8e943430949a2d1e82bfab3f8e85ee1799aa177a7c8b5b9d4f725`. Next after green CI and PR merge: explicitly approve one bounded interactive live metadata-only run in a confirmed trusted local environment with applicable terms, provide pinned commit/hash runbook before execution; do not activate CI/live access or ask for password in chat. Stop if response differs; separately review specific collection entitlement and approve AOI/asset-metadata access later. Independent reference/negative-control inventory remains zero. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No source download, new packages, Azure, production or customer publication.


### 2026-12-17 – Local Ortofoto capability run approved by owner; hash-pinned runbook ready

PR [#1664](https://github.com/dahlinrobert-lgtm/Skog/pull/1664) merged at `a46a4f039928b6a49c1dde2c822addad69cf6e30`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50172789600), job 154724967797 log verified 18/18 OK; UI and snapshot checks also succeeded. Owner expressly approves one bounded authenticated metadata-only run on private Windows PC, no imagery. [Pinned local PowerShell runbook](SENTINEL_ORTHOPHOTO_LOCAL_CAPABILITY_RUNBOOK_2026-12-17.md) prepared against exact merged script Git blob fdce1a90cf0b79326f8b4d4c5267f8f30364311c and SHA-256 `9a685ef6cff8e943430949a2d1e82bfab3f8e85ee1799aa177a7c8b5b9d4f725`; matches PR-head; inert CLI locally rechecked (exit 2, zero attempted requests, confirmation_required). Runbook checks local Python 3.12, downloads only commit-pinned script, verifies hash and inert gate before direct interactive run with both confirmations. No secret in chat/args/env; owner uses hidden console input only, confirms suitable private EU/EEA metadata environment and terms, stop on deviation; no repeated live attempt before review. No live result yet; next await sanitized JSON status and exit code from owner, distinguish public capability from authenticated product-specific access, separately approve further collection/AOI/asset metadata steps. No new packages, real source call by assistant, images, Azure, production or customer publication; reference inventory zero, prior F03/F04/native/topology/national land-water/Satmosaik holds unchanged.


### 2026-12-17 – Owner live capability run partially passed; collections schema stopped, narrow diagnostic staged

Owner-reported Windows console output from the one authorized run of pinned #1664 script: SHA-256 and inert preflight verified; `{"assets_requested":false,"attempted_requests":3,"completed_stages":["root","conformance"],"product_entitlement_verified":false,"reason":"invalid_schema","stage":"collections","status":"blocked"}`, exit 2. Treat permitted run as consumed; do not repeat original run or relax schema. Code path indicates root and conformance passed HTTP 200/TLS/response validation and strict fixture contract; collections passed HTTP 200/transport checks and reached schema rejection (no 401/403 reported). Raw body not retained or inspected; no definitive unsupported field or authentication correctness inferred (public endpoints can respond regardless), no source entitlement or asset access verified. The user's hidden password paste is not evidence of failure; no credential value in shared output. Original runbook retained as historical, not a second live authorization. Added separate `--collections-schema-diagnostic` mode to [probe](../scripts/orthophoto_stac_capability_probe.py) with strictly one fixed HTTPS GET /stac-bild/v1/collections and 15-second subprocess budget, original response/TLS/size/auth gates, no retries or root/conformance repeat. Both confirmations and local interactive input remain required. First rejected structural condition reported as fixed enum only (top-level object, missing/wrong type/oversize links or collections, malformed link, next/pagination, missing/wrong collection type/id, local ID policy or duplicate); no raw strings, ID, links, coordinates or payload. Original strict parser unchanged; diagnostic positive is also checked with original strict parser; successful diagnostic is not full capability/entitlement approval. Code and fixture tests only: 24/24 offline tests passed locally (18 existing + 6 new, including enumerated cases, strict parity, exact endpoint, sanitized output, one attempt, inert CLI); hosted PR CI pending. Diagnostic script SHA-256 `49a8d0cc9c49b475087494143fb9b79f4c2394902729090c6c1a0ad4215cc721`. Next after CI and merge: separately approve one collections-only local authenticated diagnostic run, then provide exact pinned runbook; no current retry permission, no item/search/asset/AOI or images. If diagnostic returns rejected schema, assess documented contract vs actual fixed reason without silently weakening prior check. If accepted, still not product entitlement. Reference inventory 0/0; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new source call by assistant, new packages, Azure, production or customer publication.


### 2026-12-17 – Collections-only diagnostic CI verified and one local run approved

PR [#1665](https://github.com/dahlinrobert-lgtm/Skog/pull/1665) merged at `db07c3c3365fbc73d4025d157e0f53015debfb59`. [Orthophoto offline fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50175323579), job 154733810774, log verified 24/24 OK; customer UI and snapshot checks also succeeded. Exact merged script and test contents match PR head; SHA-256 `49a8d0cc9c49b475087494143fb9b79f4c2394902729090c6c1a0ad4215cc721` and local repeat of 24/24 tests verified, diagnostic inert CLI exit 2 with zero attempts and confirmation_required. Owner expressly approves one separate authenticated collections-only metadata diagnostic from private Windows, no image retrieval. [Pinned diagnostic runbook](SENTINEL_ORTHOPHOTO_COLLECTIONS_DIAGNOSTIC_RUNBOOK_2026-12-17.md) permits one fixed GET /stac-bild/v1/collections only, no root/conformance repeat, retries, pagination, item/search/asset/AOI or raw response disclosure; 1 MiB and 15 s subprocess limit. Local hidden credentials only, confirm private suitable EU/EEA environment and applicable terms. Await sanitized JSON and exit code; no live diagnostic result yet; original three-request authorization consumed, diagnostic permission single-use and no repeat without review. If schema rejected, use fixed reason to review contract without weakening gate; if accepted, still no product entitlement proof. Reference inventory remains 0/0; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No source call by assistant, new packages, Azure, production or customer publication.


### 2026-12-17 – Owner collections diagnostic identifies local count ceiling; separate bounded census staged

PR [#1667](https://github.com/dahlinrobert-lgtm/Skog/pull/1667) merged at `6aac8f3469b98c7ed16688d009cb398e6a9e607e`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50176249401) succeeded. Owner reports SHA-256/inert preflight verified, one authorized live collections request, exit 2: `{"actual_reference_verified":false,"assets_requested":false,"attempted_requests":1,"model_evaluation_authorized":false,"product_entitlement_verified":false,"schema_accepted":false,"schema_reason":"collections_limit","stage":"collections_diagnostic","status":"collections_schema_diagnostic_complete"}`. Exact pinned source shows this reason iff parsed collections array length exceeds local MAX_LIST=256 after fixed transport, JSON, link and no-next checks; exact count and later per-record validity unknown. No reported 401/403; no proof of credential enforcement or product entitlement. Both previous live permissions are consumed; do not repeat either runbook. Separate `--collections-bounded-census` mode staged in existing script, one fixed HTTPS GET /stac-bild/v1/collections, same 1 MiB body, 15 s worker, TLS, no redirects, pagination, retries, search/items/assets/AOI, no raw strings/IDs. New local chosen finite ceiling 4096 for collections only (not supplier-confirmed); original strict parser and original diagnostic 256 ceiling, link/conformance ceilings unchanged. Census reports exact count only after bounded list structure checks (null if count not admitted), validates type/id/duplicate through all admitted records, fixed first reason, explicit strict_capability_verified=false and entitlement/reference/evaluation flags false. Count is page observation, not proof of completeness or supplier rights. 30/30 local offline tests passed (24 prior + 6 new, including 256/257 and 4096/4097, late errors, unchanged strict gate, one GET, no promotion, sanitized worker counts). Inert actual census CLI exit 2 zero attempts; script SHA-256 `fee73b321bafa8f16018754d9fdaba1ad13aa360b7f91976448b1ce676855114`. Hosted CI pending. Next after green CI and merge: separately approve one authenticated local bounded census, then pin exact merged code in a new runbook; no current live permission. If census succeeds, evaluate documented product-specific collection mapping separately; no asset/imagery authorization. Reference inventory 0/0 and all F03/F04, Expat/native, Norrbotten topology, national land-water and 3,747 Satmosaik QA holds unchanged. No source request by assistant, new packages, Azure, production or customer publication.


### 2026-12-17 – Bounded collections census CI verified and local one-request run prepared

PR [#1668](https://github.com/dahlinrobert-lgtm/Skog/pull/1668) merged at `6f3bcdddfa9f76ff018e9c557151565e821c5114`. [Orthophoto offline fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50177367368), job 154740913456 log verified 30/30 OK; customer UI and snapshot checks also succeeded. Exact merged script and tests match PR head; SHA-256 `fee73b321bafa8f16018754d9fdaba1ad13aa360b7f91976448b1ce676855114`, independent local repeat 30/30 and actual inert census CLI (exit 2, confirmation_required, zero attempts). Owner responded “ok fortsätt med Nästa konkreta arbetssteg” to the specific separate one-request authenticated census proposal; treated as approval for exactly that local run and nothing broader. [Pinned census runbook](SENTINEL_ORTHOPHOTO_COLLECTIONS_CENSUS_RUNBOOK_2026-12-17.md) permits one fixed HTTPS GET /stac-bild/v1/collections on private Windows, 4096 collections only, 1 MiB body, 15 s worker, no retries, redirects, pagination, root/conformance repeat, query/search/items/assets/AOI, no raw strings/IDs. Original strict 256 ceiling unchanged. Hidden local credentials only; confirm suitable private EU/EEA environment and applicable terms. Previous two permissions consumed; new run is one-use and no repeat without review. Await sanitized JSON and exit code; no actual census result yet. Count reflects observed page, not entitlement or strict capability verification; if accepted, separately review product-specific mapping; if blocked, inspect fixed reason, do not widen automatically. Reference inventory 0/0 and all F03/F04, Expat/native, Norrbotten topology, national land-water and 3,747 Satmosaik QA holds unchanged. No source request by assistant, new packages, Azure, production or customer publication.


### 2026-12-18 – Real bounded collections census accepted; archive catalogue-field crosswalk not established

PR [#1670](https://github.com/dahlinrobert-lgtm/Skog/pull/1670) merged at `6855e66d50f06a795c96c1eb6e7c04d817962946`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50178255495) succeeded. Owner reports SHA-256/inert preflight verified, single authorized request and exit 0: `{"actual_reference_verified":false,"assets_requested":false,"attempted_requests":1,"collection_count":750,"model_evaluation_authorized":false,"product_entitlement_verified":false,"schema_accepted":true,"schema_reason":"schema_accepted","stage":"collections_census","status":"collections_bounded_census_complete","strict_capability_verified":false}`. Exact pinned code establishes successful bounded transport/JSON/links/no-next/type/ID/unique-ID checks for 750 records in the observed page; no proof of catalogue completeness, product-specific entitlement, account credential enforcement, actual image coverage or reference eligibility. All three live permissions consumed; no repeat authorized. [Mapping and scoped feasibility plan](SENTINEL_ORTHOPHOTO_CATALOGUE_MAPPING_2026-12-18.md): public Geotorget product version 2025.02 confirms STAC/COG endpoint and independent change-observation use, not a normative collection-ID grammar or actual acquisition-date/area coverage. Public product overview and indexed older versions still conflict on legal review; retain documented terms and all rights holds. Existing owner annual coverage ZIP (SHA-256 `0419efc0781642586369d6f02be0969c26df66bf3d4474831beded1c896dce44`) rechecked offline, CRC OK, 806 nondeleted DBF rows across 2006–2026; all 806 nonempty katalog, 553 distinct values; 748 records fail local STAC identifier syntax (58 pass syntax only); none starts orto- or ends hyphen + corresponding year. Therefore do not treat katalog as STAC ID or invent a transformation; no raw values, coordinates, imagery or credentials copied to repo. Next concrete step: owner approve preparation of small Luleå/Boden coastal feasibility scope (up to 5 potential positives + 5 potential controls, selection and time windows frozen independently of model output), then design a catalogue-level candidate shortlist based on explicit product evidence plus valid temporal/spatial extent and separately approved bounded local metadata query. No actual AOI selected, new source call, item/search/asset request or imagery authorization. Reference inventory remains 0/0; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No code change, packages, Azure, production or customer publication.


### 2026-12-18 – Owner-approved coastal Luleå/Boden offline feasibility preparation

PR [#1672](https://github.com/dahlinrobert-lgtm/Skog/pull/1672) merged at `39cbb60c6762e1afd117998dfaca1a499fd51aa0`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50179437166) succeeded. Owner expressly approves preparation of Luleå/Boden pilot with geographic and temporal selection criteria, no new source API calls or imagery. [Pilot scope](SENTINEL_ORTHOPHOTO_LULEA_BODEN_PILOT_SCOPE_2026-12-18.md) distinguishes previously audited national archive 133,809 records snapshot 20261202T180727Z, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, from its Luleå 692/Boden 939 candidate subset and unrelated Gräsmyr 1,631-record regional snapshot. No actual archive reconstructed in this step. Proposed fixed scope: municipal codes 2580/2582, whole footprint inside separately reviewed/pinned coastal study mask and municipality, verified forest frame, max 5 potential positives + 5 matched potential controls; no real AOI mask or rows yet selected. Proposed temporal policy: reported local anchor date 2022–2025 (automated source regime), fixed as-of 2026-12-18, reuse existing 60-day before/360-day after window; require end strictly before cutoff (latest admitted anchor 2025-12-22). Anchor not harvest truth; positive interval must be contained in window and negative evidence bracket whole window with independently established stability. No change to model windows or prior eligibility. Keep known source/geometry/acquisition dependency groups and strata, no model output or image availability in selection, shortages retained. Added [synthetic selected-slot scope rehearsal](../scripts/sentinel_reference_coastal_pilot_scope.py), [six tests](../tests/test_sentinel_reference_coastal_pilot_scope.py) and expanded existing PR-only contract CI. 161 baseline + 6 new = 167/167 local Python 3.12 tests passed; code SHA-256 `4404f6519fbae95f9daeb9cfc9d4669e478e05716a60d2a54ae55ff54b3f03b1`. Geographic flags are hypothetical, no actual containment/group independence/selection/reference/evaluation claim. Actual full frame reconstruction, reviewed mask, source-neutral forest-frame control inventory, selection seed/strata/group formation and external pins remain to be established before frozen real selection; do not treat same-count regional frame as national subset. Next after green CI: prepare or obtain verified local copies/identity of these inputs and freeze actual candidate frame only with appropriate local access/environment approval; then separate catalogue shortlist/metadata decision; no new API or image permission. 750 observed catalogue records, reference inventory 0/0; all F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No source requests, new packages, Azure, production or customer publication.


## 2026-12-18 – Source-role correction and local completed backup identity gate

PR [#1675](https://github.com/dahlinrobert-lgtm/Skog/pull/1675) merged at `98930931cfe081a9cca9e13feef9a5bebac60b19`. [Reference contract CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50180513317) job 154751850297 verified 167/167 tests, [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50180515430) and [snapshot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50180513333) succeeded. Correction to preceding coastal scope: the 133,809-record archive and its 692 Luleå + 939 Boden polygon sample are **planned harvest notifications**, not completed harvest areas (see [offline restore](NATIONAL_ARCHIVE_OFFLINE_RESTORE.md), `scripts/monitor_national.py` MapServer/0 URL and [backup runbook](SKOGSSTYRELSEN_HARVEST_BACKUP_RUNBOOK.md)). Neither these records nor their Avvdatum can form the completed-event positive frame; scope rules otherwise unchanged. Gräsmyr completed archive is geographically separate.

The already documented 2026-12-12 OneDrive backup `Skogskoll/Skogsstyrelsen/harvest-backups/skogsstyrelsen-harvest-backup-20261212T161645Z/sksUtfordAvverk_gpkg.zip` is the appropriate candidate, no new source download needed. Prior owner-reported local/OneDrive readback: 2,690,834,814 bytes SHA-256 `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5`, layer UtfordAvverkningYta, 1,385,498 rows, EPSG:3006, CRC and SQLite integrity OK on the prior backup. No current possession or actual local bytes checked in this turn; geographic completeness and REST parity unproven. Not independent ground truth.

Added [local exact-byte confirmation](../scripts/sentinel_reference_completed_backup_identity.py) and [8 fixture tests](../tests/test_sentinel_reference_completed_backup_identity.py), reusing existing local read-only custody helpers; existing synthetic CI extended. 175/175 local Python 3.12 tests passed. This check is hash-only, with exact filename, size, original SHA-256 twice, stable observed file identity and Windows deny write/delete sharing; no ZIP parsing, extraction, SQLite or geometry. Not adversarial immutability or independent supplier authenticity. No actual file read performed. After green PR CI and separate owner confirmation, use a hydrated local copy on a trusted fixed drive outside synced folders, not the OneDrive online placeholder. Copy only if necessary; preserve the original. Run from a reviewed updated repo checkout using `py -3.12 -B -m scripts.sentinel_reference_completed_backup_identity --confirm-local-completed-backup-identity "$Zip"` (absolute local path in PowerShell; no credentials; report sanitized JSON only). If a checkout isn't available, prepare commit/SHA-pinned script runbook separately. No new Python packages needed. Then separately review a bounded local GPKG schema/date/municipality census on a temporary private copy, disk budget and environment; no actual spatial/forest/selection readiness, no API or image acquisition. Actual study mask, forest controls, source date semantics and dependencies must be verified before selection. Ortofoto 750 catalogue records but 0/0 eligible actual reference observations; model evaluation not authorized. Norrbotten topology/native HOLD, national land-water and Satmosaik QA unchanged. No source requests, cloud storage changes or customer publication.


## 2026-12-18 – Completed backup identity CI verified; local runbook prepared

PR [#1678](https://github.com/dahlinrobert-lgtm/Skog/pull/1678) merged at `673281879cfa0f233156a6b4b2a0a69852237285`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181757944) job 154756195068 log verified 175/175 tests, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181758015) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181757975) success. Owner approved continuation with local SHA-256 verification. [Commit/SHA-pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_IDENTITY_RUNBOOK_2026-12-18.md) uses exact four scripts from merged revision, reviewed Git blob identities and SHA-256 pins, locally tested inert preflight. Existing completed ZIP only, 2,690,834,814 bytes, prior SHA-256 unchanged. No source download, ZIP extraction or GPKG access, no actual Windows run or local archive read performed yet. Next receive sanitized local JSON; only after matched hash and separate review prepare a bounded GPKG schema/date/municipality census, disk budget and environment. Actual selection/reference/evaluation still unverified, all other holds unchanged.


## 2026-12-18 – Owner-local completed backup identity passed; bounded metadata schema staged

PR [#1679](https://github.com/dahlinrobert-lgtm/Skog/pull/1679) merged at `6c09a5b040bb66f5c8a798d8cc5eaaad94cb00f3`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50182357856) success. Owner supplied local Windows run output: `completed_backup_byte_identity_complete`, 2,690,834,814 bytes SHA-256 `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5`, both reads equal, observed file identity stable, Windows write/delete sharing denied, original preserved, no network/asset/Azure/customer actions. ZIP not parsed; actual GeoPackage contents, supplier authenticity, municipality coverage, reference/selection and evaluation remain false. Evidence is owner's terminal output, not independently accessed local bytes.

New [schema-only reviewer](../scripts/sentinel_reference_completed_backup_schema.py) reuses the already merged Topografi local custody, bounded ZIP64 central scan and read-only SQLite metadata authorizer. It accepts only the completed backup exact filename/length/hash, rechecks original identity/hash before and after bounded copy, requires exactly one candidate GPKG with max 8 GiB declared aggregate expansion, selects that member only, CRC and copy digest, 2 GiB free-space reserve above member size on the same local volume (recommend at least 10 GiB available), temporary fresh directory and cleanup on ordinary completion/failure. Does not extract other members, no unbounded unpack, no persistence intended; abrupt process/power loss cleanup cannot be guaranteed. Checks metadata only: UtfordAvverkningYta, declared polygon/multipolygon EPSG:3006, ordinary columns Kommunnr and Avvdatum. Reports schema, member byte/hash and metadata, not feature rows or geometry, real-date semantics or municipality counts; only GPKG member CRC, not entire ZIP CRC. Does not imply SQLite whole integrity or actual geometry. Explicit confirmation required; separate native/runtime holds unchanged; no new dependencies. Eight [synthetic tests](../tests/test_sentinel_reference_completed_backup_schema.py) passed, 183/183 entire local reference suite on Python 3.12.16; source SHA-256 `22390d6dfee44addd92309835128e98b5013ce7127690f2f8a26963716306f33` and current dependencies matched Git blob IDs. CI pending. No new extraction or actual database read performed. After green CI and owner approval of temporary private local GPKG copy and disk budget, issue commit/SHA-pinned runbook for actual metadata inventory. Then design bounded aggregate count/date-type/municipality census against observed schema before spatial selection. No imagery, supplier calls, Azure, new packages or publication; all actual-reference and native holds maintained.


## 2026-12-18 – Completed backup schema CI verified; local runbook prepared

PR [#1685](https://github.com/dahlinrobert-lgtm/Skog/pull/1685) merged at `487c6b7f8b0e307499976406ab780e69aae2b06c`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252475778) job 154990956929 log verified 183/183 tests including eight new schema tests; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252475652) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252475533) success. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_SCHEMA_RUNBOOK_2026-12-18.md) uses exact seven reviewed merged scripts, Git blob identities and SHA-256 pins verified, inert preflight passed in local Linux Python 3.12.16. Owner requested continuation; run the explicit confirmation only with owner approval for temporary extraction on private fixed local drive, at least 10 GiB free. Actual extraction/Windows run not performed here. Next receive sanitized genuine schema JSON; then prepare bounded aggregate date-type/municipality census against observed schema. No geometry, feature rows, native packages, new source requests, imagery, Azure, evaluation or publication. All other holds unchanged.


## 2026-12-18 – Owner-local completed backup schema passed; bounded attribute census staged

PR [#1686](https://github.com/dahlinrobert-lgtm/Skog/pull/1686) merged at `d8ec7a0c4087c26d0121f787d2e369e633705e6d`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50274835431) success. Owner supplied local Windows final JSON `completed_backup_schema_census_complete`: exact archive 2,690,834,814 bytes SHA-256 `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5`, one ZIP/GPKG member, 7,546,355,712 expanded bytes, member CRC32 `b511bb82`, SHA-256 `bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558`, stable identity/two archive hashes, original preserved, temporary cleanup complete. GPKG user_version 10400, SQLite 3.49.1, exactly one feature table UtfordAvverkningYta with 20 ordinary columns, geom POLYGON 2D (z=m=0), declared EPSG:3006, Kommunnr TEXT(4), Avvdatum DATETIME, KallaDatum TEXT(50), Forebild/Efterbild TEXT(50). No feature rows, date or geometry read, whole ZIP CRC and whole SQLite integrity not performed, no supplier authenticity/coverage/selection/evaluation. This is owner terminal evidence, not independent access.

Added [bounded attribute census](../scripts/sentinel_reference_completed_backup_census.py) with [11 synthetic tests](../tests/test_sentinel_reference_completed_backup_census.py). Existing schema-only public entrypoint unchanged; private shared custody review invokes new callback ONLY after original and temporary member hashes checked and read-only schema verified, then verifies temp bytes again and cleans up. New callback pins observed member length/CRC/SHA and schema version/table/types/geometry metadata, requires prior exact national denominator 1,385,498 rows (same backup, prior #1305 census), scans Kommunnr for all rows, projects Avvdatum only for exact text 2580 or 2582. Separate fixed counters for other four-digit codes (not validated municipality existence), missing and malformed codes. No geometry values, identifiers, KallaDatum values, acquisition names or row/individual date output; counts only. Date storage classes and strictly parsed ISO date/datetime naive/offset, invalid ISO, blank/null/numeric/other text tracked; year buckets before 2022, each 2022–25, after 2025 are written-date years only, deliberately no timezone conversion, no maturity or harvest truth assertion. Read-only SQLite private cache query_only/trusted_schema OFF and authorizer only two attribute columns, 600s query deadline and 50M VM step cap, exact expected row count, streaming, no unbounded group/list. No new packages. 194/194 local Python 3.12.16 tests passed, including real synthetic SQL, exact mocked ZIP/GPKG custody and cleanup on count failure; new code SHA-256 `502b18147a44a048f6eb1f3f0578c466e264123529a93bae9443df4b70af0918`. CI pending. Actual attribute census not run. Next after green CI and owner confirmation for temporary copy/attribute scan: pinned Windows runbook with same 10 GiB budget; review sanitized aggregate, then separately verify date representation and KallaDatum semantics, study mask/control forest frame, dependency grouping, exact predeclared selection. No new source/API/image access, Azure, native changes, evaluation or publication. Actual geographic coverage, selection/reference and model authorizations remain false.


## 2026-12-18 – Completed backup attribute census CI verified; local runbook prepared

PR [#1690](https://github.com/dahlinrobert-lgtm/Skog/pull/1690) merged at `9ee18de01dcaf78a28d7073ac376a594f5bdb4e3`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50325713030) job 155239927192 log verified 194/194 tests including 11 new census tests; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50325712893) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50325712646) success. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_CENSUS_RUNBOOK_2026-12-18.md) uses exact eight merged scripts, Git blob identities and SHA-256 pins verified; inert preflight passed in local Linux Python 3.12.16. Owner requested continuation; run explicit confirmation only with owner approval for temporary extraction and read-only aggregate attribute scan on trusted private fixed local drive, at least 10 GiB free. Actual extraction/attribute census/Windows run not performed here. Next receive sanitized genuine aggregate JSON, reconcile 1,385,498 denominator and per-target date kinds/year buckets; then separate date-source semantics and geographic/control frame review. No geometry values, new packages, source requests, imagery, Azure, evaluation or publication. All other holds unchanged.


## 2026-12-18 – Owner-local completed attribute census passed; bounded date-source census staged

PR [#1692](https://github.com/dahlinrobert-lgtm/Skog/pull/1692) merged at `0d616668c35219e8098b2e374169a60dd57123fe`; [main UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50327601202) succeeded. Owner supplied local Windows final JSON `completed_backup_attribute_census_complete`. Archive/member hashes and sizes match preceding pinned schema evidence; GPKG member CRC verified, both archive reads equal, original preserved, temporary cleanup complete. National 1,385,498 rows = 6,535 code 2580 + 10,200 code 2582 + 1,368,763 other four-digit codes; missing/malformed 0. No geographic containment claim. Source is owner terminal output, not independently accessed local bytes.

| Stored Avvdatum year | 2580 Luleå | 2582 Boden |
|---|---:|---:|
| Before 2022 | 5212 | 8139 |
| 2022 | 279 | 522 |
| 2023 | 204 | 398 |
| 2024 | 274 | 386 |
| 2025 | 271 | 343 |
| After 2025 | 289 | 411 |
| Null | 6 | 1 |
| Total | 6535 | 10200 |

All 16,728 non-null dates are ISO datetime naive; no other date kinds. All count identities reconcile. 2,677 records in written years 2022–25 (1,028 Luleå, 1,649 Boden); not an eligible cohort, no proof of timezone, true harvest date, maturity, forest or coastal containment. Prior product-description review in handover defines KallaDatum as provenance and Avvdatum as reported harvest date, not change onset. Prior separate Gräsmyr inventory observed five source labels; do not assume same distribution here.

New [bounded date-source census](../scripts/sentinel_reference_completed_backup_date_source.py) and [nine synthetic tests](../tests/test_sentinel_reference_completed_backup_date_source.py) retain existing custody pins, schema pin adds KallaDatum TEXT(50), same 600s/50M VM statement budget and 10 GiB recommendation. Read-only SQL projects Avvdatum and KallaDatum only for exact target codes, national count and previously observed per-municipality/year/date-kind counts must reconcile; fixed source counters by written year, exact previously observed labels plus null/blank/other-text/nontext, no unknown label or row/individual date output. No acquisition fields, geometry, source calls or new packages. Counts do not establish date semantics or independence. All 203/203 local Python 3.12.16 reference tests passed, including nine new fixtures; existing 39 relevant local file Git blob identities match main. Inert preflight exit 2 confirmation_required. New script SHA-256 `440632baf75784e087f8136fe41bfb38fef6702e149a6b12176745abb4727790`. PR CI pending. Actual date-source values not yet read. Next after green CI and separate owner confirmation: pin Windows runbook for bounded local date-source scan, reconcile aggregate, separately review time interpretation/maturity, study mask/control forest frame and dependencies before freezing any real selection. No whole ZIP CRC/whole SQLite integrity performed by this scan; original source authenticity/coverage, reference eligibility, model evaluation and customer publication not established. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and Satmosaik QA unchanged. No imagery, Azure, production or customer changes.


## 2026-12-18 – Completed backup date-source census CI verified; local runbook prepared

PR [#1697](https://github.com/dahlinrobert-lgtm/Skog/pull/1697) merged at `14d342ce7dea36c305aad3cb7059bc2856991d99`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328865199) job 155250916940 log verified 203/203 tests including nine new date-source fixtures; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328865251) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328865276) succeeded. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_DATE_SOURCE_RUNBOOK_2026-12-18.md) uses exact nine merged scripts, Git blob identities and SHA-256 pins verified; inert preflight passed in isolated Linux Python 3.12.16. Owner requested continuation; explicit owner-local confirmation required for temporary extraction and read-only date/source scan, fixed private drive at least 10 GiB available. Actual new extraction/date-source scan/Windows run not performed here. Next receive sanitized aggregate JSON, reconcile 1,385,498 national and 16,735 target rows, prior date bins and fixed provenance cross-tab; then separately review time interpretation/maturity, coastal study mask/control frame and dependency groups before actual selection. No raw unknown labels, geometry, individual dates, new packages, supplier requests, imagery, Azure, evaluation or customer publication. All other holds unchanged.


## 2026-12-18 – Owner-local date-source census passed; written-calendar window census staged

PR [#1698](https://github.com/dahlinrobert-lgtm/Skog/pull/1698) merged at `c6f2937f7f5fdb8bfc02e7c4d21e9a62b50118b7`; [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50329747265) success. Owner supplied terminal JSON `completed_backup_date_source_census_complete` with date_source_census_verified and attribute_census_reconciled true, exact archive/member pins, CRC, two matching original reads, temporary cleanup and original preserved. The subsequent PowerShell errors for Markdown fences and explanatory "Expected"/"no" text occurred AFTER successful script completion; no rerun needed, copy only code block next time. All seven date/source buckets per municipality independently summed to previous date bins, national count 1,385,498 and target count 16,735. No raw labels/geometry/individual dates supplied.

| Written years 2022–25 | 2580 | 2582 | Total |
|---|---:|---:|---:|
| image_analysis | 1025 | 1647 | 2672 |
| other_text | 3 | 1 | 4 |
| null source | 0 | 1 | 1 |
| Total | 1028 | 1649 | 2677 |

99.81% image_analysis (Bildanalys). No change_analysis, external_report or agency_other in this written-year period. This is source provenance, not proof of specific image, actual date, independent reference or eligibility; missing/unknown source categories remain unknown. Prior product description semantics and no timezone conversion unchanged. Use completed layer only as candidate frame, not independent truth. Orthophoto independent observations still required.

New [written-calendar window census](../scripts/sentinel_reference_completed_backup_written_anchor.py) and [eight synthetic tests](../tests/test_sentinel_reference_completed_backup_written_anchor.py) use exact same archive/member/schema and SQL projection, fixed prior source cross-tab pins and existing scope/window policy: written calendar day (naive ISO only), anchor period 2022–2025, as-of 2026-12-18, 60 days before/360 after, end strictly before as-of (2025-12-22 latest written anchor; 2025-12-23 not mature). No conversion to UTC or real event maturity. Cross-tab fixed written-year/source/status categories, reconciliation to all prior counters; no dates/IDs/raw source/geometry/acquisition fields output. Existing same 600s/50M VM query limits, 10 GiB budget, no new dependencies. 211/211 local Python 3.12.16 tests passed; 41 existing relevant local Git blob identities match main. Inert preflight exit 2 confirmation_required. New SHA-256 `1965e39279fa300986263f461b3c2c8ff7e188b87633810e5a52a774c19ca756`. CI pending, no actual written-anchor census run. After green CI and separate owner confirmation prepare exact commit/SHA runbook; then reconcile result, review date interpretation, study mask/control forest frame and dependencies before freezing real selection. No actual reference, model evaluation or production permission. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and Satmosaik QA unchanged. No source requests, imagery, Azure, publication.


## 2026-12-18 – Completed backup written-calendar census CI verified; local runbook prepared

PR [#1702](https://github.com/dahlinrobert-lgtm/Skog/pull/1702) merged at `1a92c547b23da956cdef1f20cd6e675ff8a83dce`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331687491) job 155260716391 log verified 211/211 tests including eight new written-anchor fixtures; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331687505) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331687513) success. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_WRITTEN_ANCHOR_RUNBOOK_2026-12-18.md) uses exact twelve merged scripts, Git blob identities and SHA-256 verified; inert preflight passed in isolated Linux Python 3.12.16. Explicit owner-local confirmation required for temporary private extraction and read-only written-calendar scan, trusted fixed drive at least 10 GiB free. Actual extraction/Windows run not performed here. Next receive sanitized aggregate JSON and reconcile 1,385,498 national / 16,735 target rows, prior year/source bins and four written-anchor statuses under fixed 60/360 as-of cutoff. Written-window arithmetic does not establish true event maturity, date semantics or independence. Then separately assess time interpretation, study mask/control frame and dependencies before real selection. No new packages, raw unknown labels, individual dates, geometry, source calls, imagery, Azure, evaluation or publication. All other holds unchanged.


## 2026-12-18 – Owner-local written-calendar census passed; candidate geometry-prefix census staged

PR [#1705](https://github.com/dahlinrobert-lgtm/Skog/pull/1705) merged at `ca6dc8eb7391f009f7e9cdb235a7ea0ff7af4217`; [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50332973105) success. Owner supplied successful Windows final JSON `completed_backup_written_anchor_census_complete`: exact archive/member pins, CRC, matching original hash reads, original preserved and cleanup complete. National 1,385,498; target 16,735; every written-year/source/status bucket independently reconciled against prior census. Fixed 60/360 as-of 2026-12-18.

| Written-anchor status | 2580 | 2582 | Total |
|---|---:|---:|---:|
| written_window_mature | 1028 | 1649 | 2677 |
| written_window_not_mature | 0 | 0 | 0 |
| outside_anchor_period | 5501 | 8550 | 14051 |
| missing_or_unusable | 6 | 1 | 7 |
| Total | 6535 | 10200 | 16735 |

All 2,677 written-year 2022–25 candidates pass calendar arithmetic; 2,672 image_analysis, four unknown and one null source as prior. This is owner terminal evidence, not independent copy access, no actual event maturity, timezone, eligibility, geometry or independent reference proof. No rerun needed.

New [bounded candidate geometry-prefix census](../scripts/sentinel_reference_completed_backup_candidate_geometry_prefix.py) and [nine synthetic tests](../tests/test_sentinel_reference_completed_backup_candidate_geometry_prefix.py) use same exact archive/member/schema custody and independently reconcile prior date-source and window counts. Read-only SQL CASE projection only exact municipality and stored candidate day range, independently checked in Python against written-window policy; prefix up to 49 bytes plus type/length for only expected 1,028/1,649 targets, no full WKB, no per-row geometry/coordinates/identifier/dates/unknown source output. Fixed checks for standard GeoPackage header version/flags, EPSG:3006, optional finite XY envelope, 2D POLYGON root, feasible nonzero ring count, empty/truncated/malformed prefix. Fixed issue counts and max declared blob size, 64 MiB cap, 600s/50M VM statement budget; only aggregate output. Prefix passing never establishes ring closure, GEOS validity, topology, area, geographic containment, forest eligibility or independence. All 220/220 local Python 3.12.16 reference tests passed; 43 existing relevant local Git blob identities match main. Inert preflight exit 2 confirmation_required. New script SHA-256 `e30e1e62ce113fe2050c7908fe3438826cb6e291afb0169a814a771c14e52b65`. CI pending; actual geometry prefixes not yet read. Next after green CI and separate owner approval prepare exact commit/SHA runbook for local read-only prefix census; preserve existing 10 GiB budget.

Parallel geographic preparation remains gated: review existing Rike administrative boundary evidence for municipal containment (not land), Topografi50 county mark original and class evidence for potential forest/land context (not accepted land-water or time-matched forest truth), define bounded coastal mask independently before selection; no arbitrary coastal distance or actual coordinates chosen. Independent control frame must not be absence of completed events and needs verified forest and later independent stability evidence. Actual geometry containment/topology requires suitably verified runtime and separately reviewed source/area/date coverage; no native installation or hold release. Keep all previously agreed strata, dependency rules, selection quota and shortages. No APIs, imagery, Azure, evaluation, customer publication or actual selection. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and Satmosaik QA unchanged.


## 2026-12-18 – Completed backup candidate geometry-prefix CI verified; local runbook prepared

PR [#1708](https://github.com/dahlinrobert-lgtm/Skog/pull/1708) merged at `5102c62c21c6be9669a65387c3cddf803e00f3ce`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50334183991) job 155269482687 log verified 220/220 tests including nine new candidate geometry-prefix fixtures; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50334184052) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50334183947) success. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_CANDIDATE_GEOMETRY_PREFIX_RUNBOOK_2026-12-18.md) uses exact thirteen merged scripts, Git blob identities and SHA-256 verified; inert preflight passed in isolated Linux Python 3.12.16. Explicit owner-local confirmation required for temporary private extraction and read-only candidate geometry-prefix scan, trusted fixed drive at least 10 GiB free. Actual extraction/Windows run not performed here. Next receive sanitized aggregate JSON and reconcile 1,385,498 national, 2,677 candidate rows (1,028/1,649) and header issue/envelope counts; completion is not necessarily a clean header census. No full WKB, geometry validity, topology, containment, forest/independence or date-semantics claim. Then assess structural QA and approved geographic inputs/control frame under existing holds. No new packages, source calls, imagery, Azure, evaluation or publication.


## 2026-12-18 – Owner-local candidate geometry-prefix census completed; root-type diagnostic staged

PR [#1712](https://github.com/dahlinrobert-lgtm/Skog/pull/1712) merged at `277df772775a1269954476a80d060db4c44355b9`; [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50336163577) success. Owner supplied successful Windows terminal aggregate `completed_backup_candidate_geometry_prefix_census_complete` (not independently accessed here): original archive 2,690,834,814 bytes SHA-256 `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5`; member 7,546,355,712 bytes CRC `b511bb82` SHA-256 `bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558`. Matching two original reads, member CRC, original preserved, cleanup complete, zero network/asset/Azure requests, prior written-anchor reconciled. National rows 1,385,498; all 2,677 candidates accounted for.

| Municipality | Candidate rows | Prior XY POLYGON prefix pass | root_not_2d_polygon | Max blob bytes |
|---|---:|---:|---:|---:|
| 2580 Luleå | 1028 | 635 | 393 | 130723 |
| 2582 Boden | 1649 | 1015 | 634 | 216226 |
| Total | 2677 | 1650 | 1027 | 216226 |

38.36% root-type discrepancy against the strict 2D POLYGON check; metadata declares POLYGON, Z/M=0, EPSG:3006. All issues were the same coarse category; exact root types are **not yet known**. MULTIPOLYGON is a hypothesis, not a confirmed diagnosis. The 1,650 other prefixes are not validated full geometries. Preserve all 2,677 candidates/denominators; no coercion, repair, exclusion, selection, acceptance, or evaluation. No rerun of the already completed prefix census needed separately.

New [bounded candidate root-type census](../scripts/sentinel_reference_completed_backup_candidate_root_types.py) and [nine synthetic tests](../tests/test_sentinel_reference_completed_backup_candidate_root_types.py) reuse the exact previous SQL projection/49-byte cap, byte/member/schema checks, read-only authorizer, 600s/50M VM statement budget and original cleanup. Previous prefix scan/inspect gain internal optional callbacks only; default legacy semantics unchanged. New classifier reads root code only after prior coarse issue, groups exact standard 2D MultiPolygon, ISO polygon/multipolygon Z/M/ZM, other fixed unknown types (including EWKB not interpreted), prior prefix pass and other prefix issue. No raw unknown codes, coordinate, row, ID or date output. Exact prior per-municipality row/issue/envelope/max-size counters must reconcile or block. Root type does not establish component count validity, nested WKB, schema conformance, real geometry validity, geographic containment, eligibility or event maturity. Native runtime HOLD unchanged. 229/229 isolated local Python 3.12.16 reference tests pass, including nine new fixtures; 44 existing local relevant files match main Git blob IDs. Inert preflight returns exit 2 confirmation_required. New script SHA-256 `e7991f322b756bfc61469b94ac5e53521e6ac24f883cde5912949513cdac1a4f`; modified prefix helper SHA-256 `7c8b1650e43d106e4fe243ad2164dae2cfe54adefe1a05de9219b12c53884d29`. CI pending. After green CI and separate owner consent, pin a fresh exact-commit/SHA Windows runbook for bounded local root-type review (same 10 GiB budget); reconcile aggregate before designing full WKB structure census for supported types and separately reviewed topology/containment. No new packages, source requests, imagery, Azure, actual selection, evaluation or publication. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and Satmosaik QA unchanged.


## 2026-12-18 – Completed backup candidate root-type CI verified; local runbook prepared

PR [#1717](https://github.com/dahlinrobert-lgtm/Skog/pull/1717) merged at `62e7cf0276d09ae25b1c455bba268b885c8aca17`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338427548) job 155284268456 log verified 229/229 tests including nine new root-type fixtures; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338427681) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338427509) success. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_CANDIDATE_ROOT_TYPES_RUNBOOK_2026-12-18.md) uses exact fourteen merged scripts, Git blob identities and SHA-256 verified; inert preflight in isolated Linux Python 3.12.16 returned confirmation_required, exit 2. Owner requests continuation; explicit owner-local approval required for temporary private extraction and read-only root-type scan on trusted fixed drive with at least 10 GiB available. Actual Windows run not performed. Next receive sanitized aggregate JSON and reconcile 1,385,498 national, 2,677 candidates, exact prior 1,650 passes/1,027 root issue counts (635/393 Luleå, 1015/634 Boden), per-municipality max blob sizes and fixed root type categories. All candidates retained; possible MultiPolygon not yet verified. No geometry validity, schema acceptance, eligibility, event maturity, topology, containment or actual selection proof. Then design bounded full WKB structure census for supported types and separately prepare geographic/control frame inputs; native/Expat, F03/F04, Norrbotten topology, national land-water and Satmosaik QA holds unchanged. No new packages, source requests, imagery, Azure, evaluation or publication.


## 2026-12-18 – Owner-local candidate root-type census completed; full WKB structure census staged

PR [#1720](https://github.com/dahlinrobert-lgtm/Skog/pull/1720) merged at `4fd41e58c5500f25f1d7f7e7119df6df3a40dc58`; [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50339260795) success. Owner supplied successful Windows aggregate `completed_backup_candidate_root_type_census_complete` (not independently accessed here): original 2,690,834,814 bytes SHA-256 `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5`; member 7,546,355,712 bytes CRC `b511bb82` SHA-256 `bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558`. Original two reads matched, member CRC, original preserved and temporary cleanup complete; prior prefix and written-anchor censuses reconciled, national 1,385,498 and candidate 2,677. No network/assets/Azure writes.

| Municipality | Polygon 2D (prior prefix pass) | MultiPolygon 2D | Total |
|---|---:|---:|---:|
| 2580 Luleå | 635 | 393 | 1028 |
| 2582 Boden | 1015 | 634 | 1649 |
| Total | 1650 | 1027 | 2677 |

All 1,027 prior coarse root issues are now identified as 2D MultiPolygon. No other root types in the reported census. Schema declares POLYGON Z/M=0 EPSG:3006; this is a confirmed metadata-vs-root discrepancy, not proof of invalid topology. Preserve all candidates; no coercion, correction of source, exclusion, selection, schema acceptance or eligibility. Full WKB was not decoded in owner's run; prefix passes and type categorization alone do not prove valid geometry.

New [bounded candidate WKB structure census](../scripts/sentinel_reference_completed_backup_candidate_wkb.py) and [14 synthetic tests](../tests/test_sentinel_reference_completed_backup_candidate_wkb.py) reuse existing exact archive/member/schema custody, prior read-only authorizer, 600s/50M VM statement budget, prior date-source and written-window reconciliation. Prefix scan optionally projects full blob only for exact accepted written-window candidate and blob length <= 216,226 (observed overall maximum), explicit internal consumer required; default prefix-only behaviour unchanged. Per-municipality max-size checks, marker/type/length equality, no out-of-scope geometry projection, all root and prefix count pins reconciled. One row at a time; fixed-depth 2D Polygon/MultiPolygon parser with nested byte order/type, positive bounded part/ring/point counts, minimum four ring points, finite XY, closed rings, no trailing bytes, exact bounds match where XY envelope present; absent envelope counted separately, not fabricated. Structural issue rows retained by fixed issue/type counts, plus parts/rings/coordinate pairs only from clean rows. No raw geometry/coordinates/unknown codes/identifiers/date values output, no area or GEOS/topology/conformance/containment claims. New output full_wkb_decoded and geometry_structure_verified true only if no structure issues. 243/243 isolated local Python 3.12.16 reference tests pass, including 14 new tests; 46 existing relevant local files match main Git blob IDs. Inert preflight returns exit 2 confirmation_required. New script SHA-256 `fb159e0df820151cec66259adb387aa086ef2efea18814cf78f857077522d650`; modified prefix helper SHA-256 `aeeac62fdb9d453900081739dabe610748dc4e85b08f88d74de4bef44a15c177`. PR CI pending; no actual full WKB run. Next verify green CI and separately consented pinned Windows runbook (same 10 GiB budget); reconcile all 2,677 candidates and any structure issues, then separately prepare geographic/control frame inputs and verified topology runtime. Native/Expat, F03/F04, Norrbotten topology, national land-water and Satmosaik QA holds unchanged. No new packages, supplier requests, imagery, Azure, actual selection, evaluation or publication.


## 2026-12-18 – Completed backup candidate full WKB structure CI verified; local runbook prepared

PR [#1725](https://github.com/dahlinrobert-lgtm/Skog/pull/1725) merged at `810648b0978ea452a18816e85deb206f27d154cf`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50341157280) job 155293778519 log verified 243/243 tests including 14 new WKB fixtures; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50341157328) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50341157662) success. [Pinned Windows runbook](SENTINEL_COMPLETED_BACKUP_LOCAL_CANDIDATE_WKB_RUNBOOK_2026-12-18.md) uses exact fifteen merged scripts, Git blob identities and SHA-256 verified; inert preflight in isolated Linux Python 3.12.16 returned confirmation_required, exit 2. Owner requests continuation; explicit owner-local approval required for temporary private extraction and local read-only full WKB structure scan on trusted fixed drive with at least 10 GiB available. Actual Windows run not performed. Next receive sanitized aggregate JSON and reconcile 1,385,498 national, 2,677 candidates, exact prior root counts 635/393 Luleå and 1015/634 Boden, retained historical 1,027 root discrepancies, per-municipality max blob sizes, structural issues and clean row counts by type, envelope accounting, parts/rings/coordinate pairs only from clean rows. Completion does not imply zero structure issues. No schema acceptance, GEOS topology, area, geographic containment, eligibility, event maturity or actual selection proof. No source correction, coercion or exclusion. Then review actual result and separately prepare verified topology runtime and geographic/control frame inputs; native/Expat, F03/F04, Norrbotten topology, national land-water and Satmosaik QA holds unchanged. No new packages, supplier requests, imagery, Azure, evaluation or publication.


## 2026-12-18 – Owner-local full WKB structure census completed; synthetic topology controls staged

PR [#1727](https://github.com/dahlinrobert-lgtm/Skog/pull/1727) merged at `25cf39f384cc9f733160fe01468d3c3db9c1d283`; [PR UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50341985938) success. Owner supplied local Windows final aggregate `completed_backup_candidate_wkb_structure_census_complete` (original not independently accessed here). Archive 2,690,834,814 bytes SHA-256 `029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5`; member 7,546,355,712 bytes CRC `b511bb82` SHA-256 `bd5dc7ea6017139d861b0d4a55edf83eefec3162c79875c30f165474fdae0558`. Original two reads matched, member CRC, original preserved and temporary cleanup complete; prior prefix/root/written-anchor reconciled, national 1,385,498 and candidate 2,677. Zero source requests/assets/Azure writes.

| Municipality | Polygon | MultiPolygon | Clean rows | Parts | Rings | XY pairs |
|---|---:|---:|---:|---:|---:|---:|
| 2580 Luleå | 635 | 393 | 1028 | 1716 | 2539 | 720060 |
| 2582 Boden | 1015 | 634 | 1649 | 2914 | 4661 | 1446026 |
| Total | 1650 | 1027 | 2677 | 4630 | 7200 | 2166086 |

All 2,677 structures decoded with zero structure issues, all XY envelopes matched; historical 1,027 schema-vs-root discrepancies retained. Max blob bytes 130723/216226. This is owner terminal evidence of structural checks only; no GEOS topology, source schema acceptance, area, geographic containment, eligibility, event maturity or reference/selection approval. No exclusion, repair or coercion.

New [synthetic topology contract](../scripts/sentinel_reference_candidate_topology_contract.py) and [nine tests](../tests/test_sentinel_reference_candidate_topology_contract.py) pin exact selected reported aggregate fields (strict primitive types, original/member identity, counts and per-municipality type/part/ring/coordinate/envelope/issue accounting, negative authorization flags); actual supplied JSON reconciled locally. No new read of original data, no raw row/geometry copied to repo. Four fixed fictional WKB topology controls: simple Polygon, self-crossing bowtie Polygon, disjoint MultiPolygon, overlapping MultiPolygon. Simulated result contract binds each outcome to exact fixture token and WKB SHA-256, full coverage without duplicates, exact returned type, empty/valid/invalid/engine-failure outcomes, retains incorrect expectations; it does not call any geometry engine or assert actual topology. No native imports or real data topology adapter/CLI. 252/252 isolated local Python 3.12.16 reference tests passed, including nine new fixtures; 49 existing relevant local files match main Git blob IDs. New script SHA-256 `6ccfd98563b4890c0d12cad232ed6214690980a4bc20f91f6835c8ca11f5118d`. PR CI pending.

Next, after green CI, review the separately documented native security hold (no new advisory/solve this turn, do not install the affected candidate). A verified patched provenance and dependency review, explicit approval and actual synthetic engine tests are prerequisites for any real topology run. In parallel prepare geographic inputs without real selection: existing Rike audit #15 is administrative coverage evidence only, not a land/forest mask; establish exact locally available boundary identity for 2580/2582, retain separately reviewed study mask, and assess Topografi50 county mark original and structure evidence as candidate context, not accepted land-water or time-matched forest truth. Independently define control frame; absence of harvest records is not a negative label. Keep prior 5+5 quota, dependency/leakage and frozen selection rules. No actual reference/control inventory accepted. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and Satmosaik QA unchanged. No new packages, source requests, imagery, Azure, real evaluation, customer publication or actual selection.


## 2026-12-18 – Synthetic topology CI verified; geographic input inventory

PR [#1731](https://github.com/dahlinrobert-lgtm/Skog/pull/1731) merged at `fa5247142af7a9fbad31ff64215a08c899892185`. [Reference contract CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50349427285) job 155322496102 confirms 252/252 tests (nine new simulated topology tests); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50349427207) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50349427246) succeeded. [Geographic input inventory](SENTINEL_LULEA_BODEN_GEOGRAPHIC_INPUT_INVENTORY_2026-12-18.md) separates Rike #15 audited administrative boundary (ephemeral, no confirmed local copy), existing Norrbotten Topografi 50 mark candidate (not accepted historical forest or land-water mask), completed-harvest candidate frame and independent control evidence. Next: confirm possession of exact local Rike ZIP, then prepare bounded identity/schema/municipal-code inventory; independently review coastal study mask and forest sampling frame before selection. No real geometry containment, negative labels, selection, imagery or evaluation; prior 5+5, date-window, leakage and freezing requirements unchanged. Native security HOLD remains; no new native advisory review/solve, installation, API calls, Azure or customer publication. Documentation only.

Owner follow-up: read-only OneDrive metadata search found existing `kommun-lan-rike_2025.zip` (5,962,980 bytes) and `kommun-lan-rike_2025.gpkg` (10,981,376 bytes) in NVR municipality reference; main data overview documents previous use. Alternate dated snapshot, not #15; no contents downloaded or hashes read. Inspected daily Skogsstyrelsen scan is laser metadata; Lantmäteriet Rike STAC workflow is manual metadata-only. Prefer evaluating existing 2025 candidate provenance, version fitness and bounded byte/schema/municipal-code checks before any new supplier download. See geographic input inventory. No other gates changed.


## 2026-12-18 – 2025 OneDrive administrative candidate: actual byte/schema/code census

[PR #1734](https://github.com/dahlinrobert-lgtm/Skog/pull/1734) merged at `7b1d119952ec5dae23e6f10bdad029c2e04174d0`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50373127337) completed successfully. Following owner approval to continue, reused the two existing private OneDrive files via read-only connector, not Lantmäteriet. Downloaded private temporary copies only: ZIP 5,962,980 bytes SHA-256 `f8ecef5ca39fedc6bbb31ddb952050ebeb584a15f7f0fa881a54167faba5090e`; sole member `kommun-lan-rike_2025.gpkg`, 10,981,376 bytes, CRC32 b09bcb2c verified by complete member read, SHA-256 `94edf29c9b2041bc1a207e58531e37db7b94e34e73cda6ed7aafb4fcce91a2c4`, exact byte equality with separately fetched existing standalone GPKG. Read-only SQLite integrity OK (local SQLite 3.55.0), GPKG user_version 10400; 290 kommun, 21 lan, 1 rike; declared 2D MULTIPOLYGON/geometri EPSG:3006 all three. 290 unique four-digit municipal codes, 21 unique two-digit county codes; all municipality prefixes consistent with existing county codes; exactly one 2580 Luleå kommun, one 2582 Bodens kommun, both lanskod 25, one Norrbottens län. All 312 records have reference-date fields 2025-01-01 through 2025-12-31. Target municipality versiongiltigfran observed 2023-07-31T14:39Z for both, no end stored; this is not evidence that these exact boundaries applied throughout the historical window (2022–2025) or currently. Candidate distinct from #15 current ZIP; no supplier-attested checksum, independent authenticity, geographic containment, topology, land/water or historical fitness. Keep date fields distinct; decide administrative reference time policy explicitly before real selection. No actual geometry values read.

Added [offline candidate census](../scripts/sentinel_reference_boundary_2025.py) and [10 synthetic tests](../tests/test_sentinel_reference_boundary_2025.py), extended existing reference PR CI. Exact observed byte pins, sole bounded member, CRC, separate-file equality, SQLite read-only private copy and fixed schema/code/reference-period aggregates; CLI defaults to blocked. Actual run returned `boundary_2025_candidate_census_complete` with all reference/selection/topology/containment/historical-fitness/evaluation flags false. 262/262 local Python 3.12.16 reference tests passed, including 10 new. Script SHA-256 `540319c4a0c2b58bfcff4a199cebf92b7ed26411264eeb29b08a9f4a8bb86ba7`. Local temporary payloads removed; original files unchanged, no files uploaded to repository; connector transport is not an immutable custody proof. PR CI pending. No new supplier API calls, imagery, installed packages, Azure writes or customer publication. Next after green CI: prepare bounded metadata-only historical boundary version suitability review (inventory existing SCB historical copies and source version evidence, no acquisition), exact geometry header/structure checks separately if approved, then reviewed study mask/independent forest control frame. Maintain fixed pilot dates and 5+5, native HOLD, no actual selection or evaluation. Norrbotten topology/national land-water/Satmosaik QA unchanged.


## 2026-12-18 – 2025 boundary census CI verified; historical annual evidence plan

PR [#1738](https://github.com/dahlinrobert-lgtm/Skog/pull/1738) merged at `4bbf0cf7d8ecf5cd587ad53693e00a79cfda8b85`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50374359292) job 155409251213 log confirms 262/262 tests; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50374358919) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50374358938) passed. Previously verified OneDrive 2025 Lantmäteriet exact byte pins and census remain unchanged, not historical fitness or geometry QA.

Read-only OneDrive listing of exactly the existing SCB raw folder confirms six annual GML files (provider-reported sizes only): 2021 19,919,579; 2022 19,938,255; 2023 16,148,017; 2024 16,174,733; 2025 16,184,604; 2026 16,187,762 bytes. Existing QA CSV and JSON manifest still record ERROR/zero bytes/no SHA for 2021–2026. Preserve this historical failure evidence: main separately records later 2024–2026 QA on original GML (290 codes each, EPSG:3006; 2024 six invalid nationwide, 2025/2026 one each; Luleå/Boden not in listed invalid set). Current metadata listing is not byte identity to those prior QA inputs. No raw GML bytes, geometry or source API fetched in this step. No source-specific licensing/validity period reassessment, no commercial rights conclusion.

The 2022–2025 interval is for written anchors, not the complete observation span. Existing 60-day before/360-day after windows and fixed cutoff 2026-12-18 remain: earliest anchor 2022-01-01 starts 2021-11-02; latest mature anchor 2025-12-22 ends 2026-12-17. Full-window administrative comparison could require years 2021–2026, while anchor-only evaluation would need 2022–2025. These are review scenarios, not a change to selection policy. Added [synthetic annual evidence planner](../scripts/sentinel_reference_boundary_year_plan.py) and [nine tests](../tests/test_sentinel_reference_boundary_year_plan.py); uses existing window and scope constants; reports required calendar years and missing metadata without accepting geographies, validity or cross-provider equivalence, rejects out-of-scope or immature inputs. 271/271 local Python 3.12.16 reference tests passed. Script SHA-256 `3746c3603658e5ea979958a491be2bcd70b5cce19a07c2ed9152dd4f7630e817`. PR CI pending.

Proposed next: separately approve and stage offline GML byte/structural QA for existing SCB 2021–2026 copies (bounded exact original names and listed sizes, no WFS, no external XML entities, no native engine, private transient copies; first 2022/2025 for schema comparison, then remaining years). Retain source/year/hash and explicitly distinguish same-provider annual differences from SCB-vs-Lantmäteriet scale/generalization/representation differences; raw geometry digest equality or inequality is not a topological/legal boundary decision. Annual label alone does not establish exact dates of validity. Before real selection, agree reference-time policy: fixed 2025 study geography is permissible as a proposed analytical definition only, not a historical municipality claim; for historical stability conservatively assess all relevant annual boundaries and exclude unresolved boundary crossings (not silently clip or substitute). Require safe native runtime for actual spatial comparison and separately review study mask/independent forest control frame. Maintain fixed 5+5, leakage/custody and selection constraints. Native HOLD and all other gates unchanged. No installed packages, source requests, raw GML data, imagery, Azure, actual reference/selection/evaluation or customer publication.


## 2026-12-18 – SCB 2022/2025 original byte identity observed; XML parser HOLD

PR [#1742](https://github.com/dahlinrobert-lgtm/Skog/pull/1742) merged at `edf16d7c492b37c6c8b4e4fbbb43e163e42e19fa`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375521624) job 155413315279 log confirms 271/271 tests; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375521627) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375521861) passed. Owner approved continued bounded existing-file review. Read-only OneDrive connector fetched exactly two existing archived originals as private temporary byte copies; no SCB/WFS or other supplier API, no new data order. Both lengths match provider metadata: `Kommun_2022.gml` 19,938,255 bytes SHA-256 `28a2a595815f0629adef989b5073ca07577ab550011b74c15451d09fe8feaeb8`; `Kommun_2025.gml` 16,184,604 bytes SHA-256 `a532caf52079c9d7a7ea08c181a16dfc0b16828c99b0ba44305ea587d7825b04`. Observed first-byte prefix matches the same UTF-8 XML declaration and WFS FeatureCollection token; no case-folded DOCTYPE/ENTITY marker or NUL detected by bounded byte screen. This is not XML well-formedness, external entity safety, schema, CRS, year, municipality, geometry, provenance or historical-fitness evidence. Prior 2024–2026 QA remains distinct, no proof these exact bytes match a prior 2025 QA hash. Provider size and observed SHA are not supplier attestation. Originals unchanged; both temporary payload files removed after review, no raw GML/geometry committed.

Actual local Python 3.12.16 reports `pyexpat.EXPAT_VERSION=expat_2.11.0`. That is within the previously documented upstream affected version range in [the native review HOLD](SATMOSAIK_NORRBOTTEN_CONDA_NATIVE_ADVISORY_HOLD_20261217.md); this version observation alone does not establish exact build vulnerability or patch provenance. Do not invoke XML parser against these original files under this unreviewed runtime; no bypass, no alternate parser installed or run, no new advisory/solve this turn, Conda HOLD unchanged. Added [byte-only gate](../scripts/sentinel_reference_scb_gml_byte_gate.py) and [seven synthetic tests](../tests/test_sentinel_reference_scb_gml_byte_gate.py) to existing reference CI. Fixed two file names, byte lengths and SHA pins, bounded streaming, observed prefix/marker checks (including cross-chunk), explicit default block; no XML parser imports or geometry operation. Actual run `scb_2022_2025_byte_screen_complete`, all XML/geometry/selection/evaluation flags false. Local 278/278 Python 3.12.16 reference tests passed; script SHA256 `bce44cd8cbc0b91e8b1db0a2f566cc0cc1bdea1540769884ec013c77cfdda21a`. PR CI pending.

Next after green CI: separately perform read-only patched XML parser/runtime provenance and advisory review (including actual embedded Expat build or reviewed alternative; no install or real parse without approval). Prepare synthetic bounded GML schema fixture, reject DTD/entity/external resolution and malformed inputs; verify actual runtime safeguards before reading original XML. Keep existing byte pins, review 2022 and 2025 first; remaining four files not acquired in this step. No claim of 290 codes or target geometry for these current bytes, no actual geographic reference, no study mask, historical equivalence or selection. Existing 5+5, 2022–2025 anchors, fixed 60/360 windows, custody and all native/F03/F04/Norrbotten/Satmosaik holds unchanged. No source requests, new packages, imagery, Azure, model evaluation or customer release.


### 2026-12-18 – PR #1746 hosted checkout recovery

[Hosted synthetic run #26](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50376887520), attempts 1–3, jobs 155418131008, 155419918018 and 155420698341 stopped in actions/checkout git fetch, HTTPS port 443 / TLS interruption / exit 128, before Python setup or test execution. UI and snapshot checks succeeded; no merge conflict observed. Retried failed job only twice; still failed. Re-ran exact reference discovery locally: 278/278 passed. No source or test logic changes. Follow-up on same PR: sparse checkout of entire scripts/ and tests/ directories, shallow depth 1, same merge ref and read-only contents permission, credentials still not persisted. Preserve exact test glob and require at least 278 discovered cases before executing suite; no excluded tests, no soft failure or security bypass. This is a bounded transfer-size mitigation, not proof network issue is resolved; hosted CI must pass before merge. Native/XML/geometry holds and all source/evaluation gates unchanged.

Follow-up [run 50378189586](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50378189586), job 155422928440: shallow blobless merge-ref fetch succeeded on its internal second attempt; lazy blob checkout then failed at HTTPS port 443, still before tests. Sparse-transfer mitigation alone did not resolve connectivity. Added one bounded retry of the entire checkout action (same paths/ref/read-only permissions, no persisted credentials), with explicit successful first-or-retry outcome and exact HEAD==GITHUB_SHA check prior to Python/tests. First checkout may fail only to permit the retry; second failure or wrong/missing commit fails the job. No tests or required check bypassed. Test-only local copy containing scripts/ and tests/ ran all 278 tests successfully. Hosted CI must still pass.


## 2026-12-18 – SCB parser provenance recheck and synthetic observation contract

PR [#1746](https://github.com/dahlinrobert-lgtm/Skog/pull/1746) merged at `c16f31fa4a191aecb0175cace2409054bd3a8260`. Verified exact PR head `15388acb7a3afa30f47b3882516eb78d4161d3e0`: [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50378440036) attempt 2, job 155448579200 log 278/278 OK; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50378440035) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50378440024) successful. No CI bypass.

Read-only recheck of released native parser provenance: [latest official Expat release](https://github.com/libexpat/libexpat/releases/latest) remains R_2_11_0 (2026-11-23 18:07 UTC); [CVE-2026-141595 fix](https://github.com/libexpat/libexpat/pull/1535) merged 2026-12-02 at d6febd894fd9e1df62af203d16bd478f7e7e50b4; [CVE-2026-154165 fix](https://github.com/libexpat/libexpat/pull/1575) merged 2026-12-16 at d2fde09e5503f8ff70750f92f37292be2748b15c. [OSV CVE-2026-154165](https://osv.dev/vulnerability/CVE-2026-154165) documents affected upstream release. [Conda-forge recipe head](https://github.com/conda-forge/expat-feedstock/commit/e0043e045f72e8811c8d0e3c70dd0db871592cca) remains the Nov 24 version update; open PR #73 is recipe migration, not explicit security backport evidence. No released patched candidate with reviewed exact build and both fixes established; this is not an exhaustive registry or alternative-parser clearance. [Python XML docs](https://docs.python.org/3/library/xml.html#xml-security) explain native Expat dependency and build variability; switching standard-library XML interfaces is not evidence of fixing native vulnerabilities. No binary/package download, solve, install, XML parser invocation against GML, or fresh original reads. Existing observed local Expat 2.11.0 exact build remains uncleared, prior native HOLD unchanged. Do not equate release tag, version, lexical marker screen or disabled external resolution with runtime security.

Added [synthetic-only normalized observation contract](../scripts/sentinel_reference_scb_gml_schema_contract.py) and [12 tests](../tests/test_sentinel_reference_scb_gml_schema_contract.py). Two invented document observations for 2022 and 2025, require explicit completeness/well-formedness/namespace/resource-limit observations and reject any forbidden or unknown parser event (DTD/entity declarations, external resolution/schema fetch, XInclude or parser error), incomplete evidence, unexpected root/fields, duplicate or absent target codes, wrong hypothetical CRS/geometry type, bounded feature counts. Fixture EPSG:3006, two codes, polygon types and 300 feature budget are rehearsal assumptions only, not verified real SCB schema, actual feature counts or spatial rules. No adapter, XML parser, XML text, network, real source or raw geometry entry point; all real source/geometry/selection/evaluation flags remain false. This proves contract behavior for supplied synthetic observations only, not actual parser rejection or well-formedness. Local Python 3.12.16: full 290/290 reference discovery tests passed; new script SHA256 `ba1943591e629dc0fbca8cbb9b259ffbb4cbe404000915c954f8ea248e5dadc7`. Hosted CI pending; workflow retains sparse checkout, exact commit guard and bounded retry, adds both paths and increments minimum discovered tests to 290.

Next: after green CI, keep real SCB XML processing blocked until an official patched release/build (or separately reviewed alternative) is available, both known fixes and remaining advisories reviewed, exact runtime/dependencies and package provenance pinned, and separate approval obtained before any package acquisition/runtime execution. Prepare real parser adapter and synthetic XML fixtures only when safe runtime is identified; verify actual parser behavior rejecting DTD/entities/external resolution, malformed documents, resource exhaustion, namespace/CRS ambiguity and incomplete traversal before using the pinned 2022/2025 original bytes. Then compare observed schemas, code inventories and historical metadata without asserting geometry/historical equivalence; acquire/review remaining annual files only under separately bounded scope. Independent Sentinel work may continue with synthetic design and existing metadata evidence while waiting; no unchanged solver loops. Existing byte pins, 5+5, 2022–2025 anchors, fixed 60/360 windows, custody and all GEOS/F03/F04/Norrbotten/Satmosaik holds unchanged. No supplier requests, imagery, Azure, study mask, actual selection, model evaluation or customer release.


## 2026-12-18 – Orthophoto AOI acquisition-interval rehearsal while native parser HOLD remains

PR [#1750](https://github.com/dahlinrobert-lgtm/Skog/pull/1750) merged at `8cb6204376be164f6602f7601dce029d3d538e61`; exact head `61f82af45eb71cac8e274c85f739497d09139d2f`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50386481110) job 155452806460 log verified 290/290 tests OK; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50386481165) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50386481026) success. Existing SCB byte pins and Expat/GEOS/native holds remain; no new advisory review, package or real geometry operation.

Concrete remaining independent-reference gap: the existing [orthophoto product evidence](SENTINEL_ORTHOPHOTO_OWNER_EVIDENCE_2026-12-17.md) documents item datetime as the dominant contributing image acquisition and start/end as extrema of contributing acquisitions. Neither item timestamp, delivery-created date nor annual/seasonal aggregate coverage polygons establish exact AOI acquisition dates or stability. No new supplier information or claims. A later independently reviewed AOI contributor inventory must establish whole area coverage, contributing image identity, seam/footprint correspondence, completeness and actual normalized acquisition dates, including uncertainty spanning multiple days. No item/asset adapter or actual source interpretation here.

Added [synthetic-only interval contract](../scripts/sentinel_reference_orthophoto_intervals.py) and [12 tests](../tests/test_sentinel_reference_orthophoto_intervals.py). Uses only normalized invented observations: separately supplied item extrema and dominant day, bounded contributor capture identities and inclusive earliest/latest day per capture, strict dates and booleans. Require item chronology within fixed as-of, all contributing interval dates inside item extrema, no duplicate capture within observation, distinct before/after capture IDs and matching opaque area token. Incomplete contributor list, coverage or acquisition-date evidence stops feasibility (no fallback to dominant or annual date). For a hypothetical positive pairing require the entire conservative AOI before/after span inside the existing mature 60/360 window, with strict separation of before latest and after earliest; for potential controls require latest before <= window start and earliest after >= window end. Overlap, touch or reversal unresolved. The 64 contributor limit is rehearsal-only, not a verified product maximum or real production budget. Reuse 2022–2025 anchors and 2026-12-18 cutoff; do not shorten, substitute or rank real cases by imagery availability. All result real-evidence, stability, selection, authorization and publication flags remain false. Metadata feasibility is not a land/forest/stability label, genuine independence or realized coverage. Opaque identifiers do not prove actual identity, and true contributor coverage cannot be inferred by this pure function.

Local isolated Python 3.12.16: full 302/302 reference discovery tests passed (290 baseline + 12 new); script SHA256 `d7d3a281150a74a837760c273bc93605f353d9550b7bf83c718cd47e708439b8`. Existing reference scripts/tests and relevant imported dependencies matched prior main blobs; two unrelated Topografi feature files were absent/different in local scratch and not imported by the reference suite, not modified or used. Workflow retains exact PR merge checkout guard/retry and adds new paths plus minimum 302 discovered tests. Hosted CI pending.

Next after green CI: before any real shortlist, prepare a source-neutral independent forest-frame evidence plan (time-matched forest eligibility, separate study geography, explicit provenance and rights, no absence-only controls, no selection from imagery availability). Then separately review feasibility of bounded actual contributor-metadata access (GeoJSON seam metadata is an asset, not authorized by previous collections-only approval), exact source contract and local custody/use terms; propose request scope only after real frame/mask/selection prerequisites resolved. Do not fetch AOI items or assets now. Existing 5+5, matched strata/anchor rules, denominator/bias safeguards, independent blind review and freeze/custody rules unchanged. 0/0 eligible real independent reference observations. No data downloads, XML parsing, native installs, new API calls, imagery, Azure, model run, customer publication or actual selection. F03/F04, Norrbotten topology, national land-water and Satmosaik QA holds unchanged.


## 2026-12-18 – Independent forest-frame feasibility and source priority

PR [#1754](https://github.com/dahlinrobert-lgtm/Skog/pull/1754) merged at `606f8211aa86e0770211d320ad75796e5fe3153e`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50387388282) job 155455999670 log confirms 302/302 OK; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50387388247) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50387388426) green. [New forest-frame feasibility plan](SENTINEL_LULEA_BODEN_FOREST_FRAME_FEASIBILITY_2026-12-18.md) reviews public provider documentation and proposes Skogsstyrelsen's newer laser tree-height raster for independent baseline canopy support, not a true negative label. Actual acquisition dates, versioned historical coverage, zero/no-data ambiguity, forest land-use definition and terms remain unresolved. NMD contains Sentinel-2 input and is contextual only; no independent label or mandatory exclusion authority. Topografi 50/SCB administrative/context only; independent aerophoto/field observations still required for actual stability/change. Proposed preselection procedure freezes source lineage, geographic definition, unit/strata/age thresholds, coverage/exclusion accounting and seed/group rules before reference imagery discovery or model results; no actual thresholds or units adopted. No absence-only control or post-review replacement. Next check existing private backups for historical laser generation-2 and scan-date metadata (metadata only); if insufficient separately authorize preparation of a two-root metadata-only probe, no AOI, exports, tiles/assets or live execution until separately approved. No new supplier API calls, raster, native/XML use, package installation, Azure, actual selection, model run or publication. Fixed 5+5, 2022–2025, 60/360 window, custody/leakage and all native/F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent references. Documentation only; no changed implementation or additional fixture tests, PR CI pending.


## 2026-12-18 – Existing forest raster backup inventory and bounded local report review

PR [#1756](https://github.com/dahlinrobert-lgtm/Skog/pull/1756) merged at `aeb72e7a88f937a0fde8f914249dd9bb3770561b`; [customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50388907551) successful. Documentation-only PR; 302 reference tests previously verified on #1754, not rerun by #1756 hosted CI.

Read-only OneDrive project-folder catalogue and targeted filename/index searches: existing three Skogliga grunddata Volym generation folders contain 20 generation-1, 21 generation-2 and 9 generation-3 ZIP names respectively. Norrbotten candidates named `sks_Volym_omdrev1_25.zip` 556,300,524 bytes, `sks_Volym_omdrev2_25.zip` 891,334,689 bytes, `sks_Volym_omdrev3_25.zip` 130,541,879 bytes. Folder labels refer to 2008–2016, 2018–2025 and 2025 onward, not per-AOI acquisition dates. Metadata only, no content/hashes/coverage verified; volume estimates are distinct from tree-height raster and cannot evidence negative stability. The 'Skogliga raster' folder listed zero immediate items; targeted searches for tree-height and scanning-date terms had no hits; laser index search surfaced inventory reports and unrelated screenshot results, not confirmed source datasets. Search is not exhaustive and indexing may include document text outside intended hierarchy; no unrelated content read. Do not conclude physical local data absent.

Existing daily scan catalogue contains `local-storage-inventory-20261218T200002Z.json`, reported 7,759,816 bytes, and companion MD. Attempted connector text fetch of this one report blocked (HTTP 403 serviceReadOnly; canonical search-result fetch transport closed); no report content examined. This repeats the previously recorded access limitation, not evidence that the file is absent. No raw file download attempted and no source archives opened. Existing scanner [inventory-local-storage.ps1](../scripts/inventory-local-storage.ps1) read on main: schema 2.1, files array with name/relative_path, inventory/discovery status and count; default output under project OneDrive _inventory; actual report scope/completeness unknown.

Added [bounded local report reader](../scripts/sentinel_reference_laser_inventory_report.py) and [seven synthetic tests](../tests/test_sentinel_reference_laser_inventory_report.py). Only named report with exact observed length, regular file and available Windows attributes; bounded read, before/after observed identity, no recursive scan, no referenced file access or archive opening. Reads schema 2.1 read-only report, count reconciliation, explicit scope status, bounded rows and strings. Counts lexical matches for tree height, scan date/laser metadata, generic laser and volume, categories may overlap and rows not deduplicated across roots. No raw paths, filenames, root IDs, report content or error details in output. Matches (including generic/false-positive names) are hints, not existence/availability, completeness, actual source suitability or historical coverage. Windows attribute check is best-effort, not adversarial custody or OS-level network containment. No report contents read in this environment. Python 3.12.16 isolated local 309/309 reference tests passed (7 new); reader SHA-256 `f365977ab8e0f436dba4eb68cf3c8e150acb88d479e5313d7cb2a53da2872d91`. Workflow retains exact merge-commit guard, sparse checkout and bounded retry, extends path triggers and minimum 309 cases; hosted CI pending.

Next after green CI: provide commit/hash-pinned local runbook for the owner to read ONLY already locally available report (not a new disk inventory, no hydration of offline report, no new supplier requests; if unavailable stop). Owner must confirm before execution; report sanitized counts/status only, not raw paths or original JSON. If there are plausible matches, review selected candidate filename/metadata privately before any byte read; if zero/not complete, do not claim no backups. If no suitable baseline identified, seek separate approval for preparation of two-root metadata-only product probe as described previously, execution separately gated; no AOI, query, export or assets. No changes to existing 5+5, 2022–2025, 60/360, source rights, selection/custody or native, F03/F04, Norrbotten/national land–water/Satmosaik holds. No actual source data acquisition, extraction, raster decoding, new inventory scan, package installation, Azure, imagery, selection, evaluation or publication. Actual independent labels 0/0.


## 2026-12-18 – Verified daily report reader CI and pinned owner-local runbook

PR [#1760](https://github.com/dahlinrobert-lgtm/Skog/pull/1760) merged at `536fc56db124d9134db30cfb18a27ab870625a78`, exact head `30ba66355e383d7e22481181f447f9a152569198`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50389961298), job 155464988933 log 309/309 OK; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50389961326) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50389961239) green. [Owner-local runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) pins exact merged reader Git blob f7d873657e5f48823aec5e707f4aa26fca8b9122 and SHA-256 f365977ab8e0f436dba4eb68cf3c8e150acb88d479e5313d7cb2a53da2872d91. Local exact blob/hash match and default inert preflight exit 2 verified on Linux Python 3.12.16. Report name and observed 7,759,816-byte length fixed; private personal OneDrive already locally available report only, attribute checks, no employer drive fallback or new scan; unique fixed-drive private staging directory and ancestors checked, one commit-pinned public code download with hash check, isolated Python, owner confirmation by executing explicit flag. PowerShell runbook reviewed but not executed on Windows. No actual report read or content confirmed here. After owner returns sanitized aggregate JSON only, evaluate discovery completeness and lexical counts, then privately review bounded candidate metadata or separately approve two-root service metadata preparation if inconclusive. No actual geodata download, package install, referenced file access, new supplier request, Azure, real selection, imagery or evaluation. Existing native/XML/F03/F04, fixed scope, rights and custody holds unchanged. Documentation-only PR; new CI pending.


## 2026-12-18 – Owner run stopped at staging ancestor guard; narrow provider re-read correction

PR [#1762](https://github.com/dahlinrobert-lgtm/Skog/pull/1762) merged at `47e5e8b8de2c8c7ec1941d965a53d3199069c2ba`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50391375364) success. Owner PowerShell transcript reports `Unexpected staging ancestor; stop` before unique Code directory creation, Invoke-WebRequest, script SHA check, inert script preflight or report content read. Earlier report length/type, offline/recall and fixed-drive gates and basic Python 3.12 version preflight reached without a reported failure. No sanitized report JSON or new source evidence; precise failing level and native attributes not observed in this run.

Relevant cross-track evidence from [F1R A4 staging correction](SKOGSSIKT_F1R_A4_OWNER_SOURCE_STAGING_20261218.md) / [#1758](https://github.com/dahlinrobert-lgtm/Skog/pull/1758): prior owner metadata census of three directory chains, including staging parent, recorded 17/17 provider_container, DirectoryInfo and fixed-drive true, reparse false, with 14/14 non-null raw DirectoryInfo.Parent objects missing PSIsContainer. The old satellite block likewise assigned raw Parent to Dir and tested the provider-specific property at the next iteration. This is strong evidence for the same false stop, not proof of the exact ancestor or current path state; true reparse/type/drive failures must still stop. Correct [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) to re-fetch each ancestor with Get-Item -LiteralPath using Parent.FullName only as next path, check DirectoryInfo + PSIsContainer + fixed drive + no reparse each level, cap 24 levels fail closed. Recheck new staging directory chain before downloading. Original merged reader commit, SHA, report filename/size, offline attribute mask, private personal OneDrive path, isolation and no-redirection download restrictions retained. No bypass or weakening. Prior failed block retained in Git history, corrected executable block is current. No PowerShell runtime in assistant environment; narrow syntax/control-flow comparison to prior documented correction only, not Windows execution verification. No change to reader or tests (309/309 prior CI). New documentation PR CI pending.

Next after green CI and owner confirmation: use corrected full runbook once on private Windows; continue only if all actual guards pass. Return final sanitized JSON or fixed stop reason without paths. If true path failure, HOLD and inspect target metadata, not bypass. No new inventory scan, report hydration, data download, original byte read, supplier API, package install, native/XML, Azure, real selection, imagery or evaluation in this turn. Existing scope and all F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent labels.


## 2026-12-18 – Owner laser inventory report succeeded; bounded candidate metadata follow-up staged

Owner's corrected private Windows run transcript reports SHA-256 and inert preflight verified, `laser_inventory_report_census_complete`, inventory_status=complete, discovery_complete=true, 14,548 rows; laser_general=5, scan_date=3, tree_height=0, volume=87 (overlapping lexical categories). Zero referenced files opened and zero reader network requests; all actual presence, historical coverage, reference and model evaluation flags false. This is owner-reported evidence, not independent report byte capture or proof of actual source existence. Code download is separate from zero reader requests.

[Report reader](../scripts/sentinel_reference_laser_inventory_report.py) now has separately confirmed candidate-metadata mode: reconcile exactly the owner's reported complete counts before classifying at most eight distinct matching report rows (not physical files), including overlaps once in union; split filename/path-only matches into fixed suffix groups and separately count per-category suffixes. No report paths, names, contents of referenced sources or identifiers output; suffix hints are not source identity, actual dates, content, fitness or coverage. No prior report SHA pin, therefore exact byte continuity not established. Existing mode and fixed local report gates preserved. 13/13 targeted Python 3.12.16 tests pass (6 new); no full local suite run this turn; hosted full CI pending, raised minimum to 315. Script commit `c4803044c9e5f9e9bb339c6cdea6256b9396a43f`, blob `87a8ed57ea4e22d5c04898bdbd75b0163eb22099`, SHA-256 `6a8e91e61d92a44edd00e107676c468ddff8d830c3ab51fe1003169973be8990`.

Next after merge and verified hosted reference CI: use updated [owner-local pinned runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) on personal Windows only with explicit candidate-mode confirmation, return sanitized aggregate JSON. If plausible source candidates, privately inspect selected recorded filename/metadata before separately authorizing any actual source byte reads; if inconclusive separately seek approval to prepare two-root provider metadata probe, no live request yet. No original data access, new scan, hydration, imagery, AOI, packages, native/XML, Azure, actual selection, model evaluation or publication. Fixed 5+5, 2022–2025, 60/360 and all F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible actual independent labels.


## 2026-12-18 – Candidate metadata review CI verified; owner-local execution ready

PR [#1775](https://github.com/dahlinrobert-lgtm/Skog/pull/1775) merged at `9a96db8fc9a1c3f1f86e324d52d3d8929565d14a`, exact PR head `39d48a871817989baf215579b8e6c005734dc061`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398418331), job 155494263474: successful exact PR merge checkout guard; log reports 315/315 OK, including all six new candidate tests. [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398418334) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398418335) successful. Main reader and the immutable script commit specified in the [runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) re-read via GitHub: identical text and Git blob `87a8ed57ea4e22d5c04898bdbd75b0163eb22099`; previously verified SHA-256 pin unchanged. No new code change or full local rerun this turn.

Next: owner may execute the **candidate-only follow-up PowerShell block** in the runbook on private Windows, with explicit confirmation flag and guards, only if the existing personal OneDrive report remains locally available. Return aggregate JSON only or fixed stop reason without paths. Do not use the older census-only block. No need for a new scan or supplier request. Actual candidate run not yet performed; original data presence, fitness, historical coverage and real independent labels remain unverified (0/0). If plausible suffix hints, privately review selected recorded metadata; if inconclusive separately seek approval for preparing the two-root metadata probe (not live execution). No actual source read, hydration, imagery, package install, native/XML, Azure, real selection or evaluation authorized. Existing fixed 5+5, 2022–2025, 60/360 and all F03/F04/Norrbotten/Satmosaik holds unchanged. Documentation-only update.


## 2026-12-18 – Owner candidate classification completed; private five-record review staged

PR [#1777](https://github.com/dahlinrobert-lgtm/Skog/pull/1777) merged at `11f114bc8c3ef0a6ab0eae0c80100877a4e2a896`. Owner transcript confirms SHA-256/inert preflight and `laser_inventory_candidate_metadata_census_complete`: complete discovery, 14,548 rows, prior lexical counts 5 laser/3 scan-date/0 tree-height/87 volume reconciled. Exactly five distinct matching report rows (not physical files): one archive path-only, one structured/text path-only, three other suffix filename matches. Scan-date overlaps archive, text and one other row; laser_general matches all five. No raster/point-cloud, vector/database or image/document suffix hits. Zero reader network calls and referenced file opens; actual source presence, coverage, reference eligibility and evaluation authorization false. This is owner-reported aggregate evidence, not independent report byte identity or source fitness evidence.

Next narrow step: private owner-only review of the five existing recorded relative paths and sizes, not their source files. New explicit `--confirm-private-laser-record-review-only` mode revalidates exact prior complete census and both suffix matrices before displaying C1–C5 in report order; rejects rooted/traversal/control-character relative paths and invalid recorded sizes. No filesystem resolution of those paths, original opens, source hashes, extraction or network. Output contains private relative paths and recorded sizes; **never paste or upload that JSON**, only return C1–C5 classifications (possible tree-height backup / possible scan-date metadata / unrelated / unsure). IDs are report-order labels, not durable source identities. Name/size hints only, no byte continuity proof or actual availability. Existing aggregate modes unchanged. 19/19 targeted Python 3.12.16 tests pass (6 new); full hosted CI pending, minimum 321. New script commit `a28ae27a12b07fcb8983fdecbb071a538fb03220`, blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, SHA-256 `4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b`.

After merge and green reference CI, use the new private-only block in the [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) on personal Windows with the same locally available report. If no plausible candidates remain, seek separate approval for preparing two-root supplier metadata probe, not running it. No original data byte access, hydration, new scan, provider requests, AOI, packages, native/XML, imagery, Azure, real selection or evaluation authorized. Fixed 5+5, 2022–2025, 60/360 and all F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent labels.


## 2026-12-18 – Private five-record review CI verified; owner classification ready

PR [#1779](https://github.com/dahlinrobert-lgtm/Skog/pull/1779) merged at `15927f69ea6fda4159403460b403ffc3ce196edd`, exact head `91a559cb98e8cc22798117656c9ff34b4c6eda99`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400687420), job 155502064785, exact PR merge checkout guard passed, log confirms 321/321 OK including all six private-review cases. [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400687374) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400687351) successful. Main reader and pinned script commit `a28ae27a12b07fcb8983fdecbb071a538fb03220` re-read: identical text, blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, prior SHA-256 pin unchanged. No new code or local test rerun this turn.

Next: owner may execute the last **PRIVATE LOCAL ONLY** PowerShell block in [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md), private Windows only, existing locally available report only. Review recorded hints for C1–C5 privately and return only IDs and classifications (possible tree-height backup / possible scan-date metadata / unrelated / unsure); do not paste raw JSON, paths, sizes or screenshots. Actual private review not yet performed; no source files opened or verified, no new supplier requests or hydration and no authority change. If no plausible candidates remain, seek separate approval to prepare exact two-root service metadata probe, not run it. Fixed 5+5, 2022–2025, 60/360 and all source rights, custody, native/XML, F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible actual independent labels. Documentation-only update.


## 2026-12-18 – Private review halted at code SHA-256 guard

PR [#1782](https://github.com/dahlinrobert-lgtm/Skog/pull/1782) merged at `2201178a3fcd60a7608dd1d7383849c145750b02`. Owner transcript reports `Code SHA-256 mismatch; stop` after code fetch, before inert preflight or private report review. No C1–C5 output or classification received; no reported original-source read. Owner needs clearer instructions: review only the five recorded path/size hints on private screen, classify possible tree-height / possible scan-date metadata / unrelated / unsure; no source opens or private raw JSON sharing.

Independently fetched exact immutable script bytes using GitHub contents base64, decoded locally and recalculated SHA-256 and Git blob (not text-normalized): 9,493 bytes, 193 LF and zero CRLF, SHA-256 `4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b`, blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, same main blob. Pin is correct for GitHub blob. Actual downloaded bytes/digest/transport discrepancy unknown; do not change the pin or execute the failed file.

Next: if last LaserReport-code staging folder is the failed run on private Windows, run bounded local code-only diagnostic in [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) to return only byte length, SHA-256 and expected-match boolean. No report access, code execution, download, source access, hydration or new provider requests. If uncertain about newest folder, stop. Diagnose before any retry; private review remains pending. Documentation only, no code or test changes; prior 321/321 CI unchanged. All rights, custody, F03/F04, native/XML, Norrbotten/Satmosaik and real selection/evaluation holds unchanged.


## 2026-12-18 – Local staged reader digest matches; private no-download retry prepared

PR [#1786](https://github.com/dahlinrobert-lgtm/Skog/pull/1786) merged at `10dd782630d5a8fc7003e6161848b5638ccc379d`. Owner's local diagnostic completed: code_bytes=9493, SHA-256 `4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b`, matches_expected=true. These match independently verified GitHub blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, still on main. The selected local staged file is reported matching; original stop's cause remains unknown, and identity of failed download over time is not proven. Do not weaken pins or infer a cause.

Next: reuse the existing latest matching private staging directory only if owner confirms it is the one just diagnosed; recheck fixed-drive/no-reparse staging chain, exact 9493 bytes, SHA-256, local report availability/size, isolated Python 3.12 and inert preflight, then re-hash before explicit private review. No new download. [Updated runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) formats five private entries as a local list instead of raw JSON; return only C1–C5 classification (possible tree-height backup / possible scan-date metadata / unrelated / unsure) or fixed stop reason without paths. Do not copy paths, recorded sizes, JSON or screenshots. No actual private review yet; diagnostic read code only, no report or original data access. PowerShell retry has not been run on Windows. Prior 321/321 CI unchanged; no implementation change. No source requests, hydration, package install, native/XML, AOI, Azure, real evaluation or publication authorized; all F03/F04/Norrbotten/Satmosaik, rights and custody holds unchanged.


## 2026-12-18 – Owner private review completed; existing laser scan metadata baseline identified

PR [#1788](https://github.com/dahlinrobert-lgtm/Skog/pull/1788) encountered an AI_HANDOVER merge conflict when unrelated project-management documentation was appended to main. Replacement branch from current main preserves all existing main text plus the exact four append-only changes from #1788 and this evidence; no force-update, no deletion of previous branch. Owner reported successful no-download retry after hash/preflight/result guards; five private report entries displayed. Classification: C1–C3 unrelated Git reflog records, C4 pointer to possible scan-date metadata, C5 archived scan metadata candidate. No confirmed historical tree-height raster. No private local paths, private recorded sizes or raw local output carried into repository.

Independently read existing public repo [laser metadata pointer](../data/skogsstyrelsen/laser_scan_metadata/latest.json) on main, blob `bd597a19de01c93c1bd5dc2bd2c37f8bbedc3ef7`. Matches the recorded C4/C5 filenames and established metadata baseline in [#673](https://github.com/dahlinrobert-lgtm/Skog/pull/673): 146,637 features, checked 2026-11-26, canonical content SHA-256 `53946c72a00f21ed7e638203e07898c41622478a00dc55e43eea4481146f95b9`, initial_baseline, no earlier snapshot. This is scan-area metadata, not tree-height raster or independent label. Filename match does not prove local file byte identity, physical presence, AOI acquisition dates or time coverage. No gzip contents fetched/opened this turn; no new source requests, local original bytes, imagery, actual selection or evaluation. Prior 321/321 reference CI, fixed 5+5, 2022–2025, 60/360 and all rights/custody/native/XML/F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent labels.

Next: inventory-report/private review branch complete; avoid redundant downloading of already documented metadata. Identify historic tree-height/scan-date feasibility using separate approval to prepare the previously scoped exact two-root service metadata probe (not live execution), since no suitable tree-height archive was identified. Existing scan-area snapshot may be considered later for separately authorized bounded schema/date review; do not infer historical availability from the baseline. No further local candidate review required at present. Documentation-only; no new code/tests.


### 2026-12-19 – Laser two-root metadata contract staged offline

PR [#1791](https://github.com/dahlinrobert-lgtm/Skog/pull/1791) verified merged at `3f02a8ef3604ee09b734477b475bd82f136e3f8a`; customer UI CI completed successfully. Owner explicitly approved preparation, implementation and synthetic tests, **not real API calls**. [Offline two-root contract and source evidence](SENTINEL_LASER_TWO_ROOT_METADATA_CONTRACT_2026-12-19.md) fixes the public newer-generation tree-height ImageServer and the existing poller's scan-date MapServer root, GET ?f=json only. Provider technical description 2026-05-13 pp. 2/4 disagrees on geodapgs vs geodpags host spelling, retained as unresolved; no fallback. Public documentary review only, no API requests. The latter host is the prior baseline poller host, not new live root verification. CC0 default for provider-produced geodata with exceptions, no historic-version/customer/third-party grant inferred.

New [offline contract](../scripts/sentinel_reference_laser_service_metadata.py) and [tests](../tests/test_sentinel_reference_laser_service_metadata.py): fixed ordered synthetic envelopes only; bounded parse, error/data/redirect rejection and schema-only sanitized outputs. No transport implementation or live flag; CLI always exit 2, network requests 0. Local isolated Python 3.12.16: 32/32 laser tests passed (13 new plus 19 existing); reference workflow minimum now 334; full hosted suite pending. No new historical source, actual acquisition dates, geographic coverage or reference eligibility established (0/0). No original access, imagery/pixels, AOI, Azure, native/XML, selection, evaluation or publication. Fixed 5+5, 2022–2025, 60/360 and all existing rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

Next after merge and green hosted tests: resolve exact scan-date host and review source-specific terms/contract before preparing a bounded HTTPS transport and commit-pinned one-shot runbook; test transport offline, including absolute deadline and no redirects/retries, before requesting a separate explicit authorization for the two real GETs. No live execution in this PR.


### 2026-12-19 – Laser root HTTPS transport components staged; activation absent

PR [#1794](https://github.com/dahlinrobert-lgtm/Skog/pull/1794) verified merged at `7a1a7c9036ca2888b373a17c0cd67df3e0dcb130`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50407899311) job 155526667752 logs confirm 334/334 OK; snapshot and UI green. [Transport stage and documentary review](SENTINEL_LASER_HTTPS_TRANSPORT_STAGE_2026-12-19.md): provider's product description p. 3 corroborates exact geodpags scan-date MapServer root, consistent with technical p. 4 and existing poller. Documentary host selection resolved, original p. 2 variant recorded, no fallback; live DNS/TLS/availability unverified. Newer tree-height open per REST overview, general CC0 default for provider-produced data with exceptions, no historic-version/raw data/customer grant.

New [private transport components](../scripts/sentinel_reference_laser_https_transport.py) and [tests](../tests/test_sentinel_reference_laser_https_transport.py): fixed HTTPS GET, verified TLS settings, direct connection, no redirect/retry, declared JSON body cap, strict identity/content-length framing, sanitized schema receipt; separate spawned worker deadline/kill/reap and bounded receipt tested synthetically. No real I/O or activation; CLI inert exit 2 with arbitrary flags. OS scheduling/cleanup not hard realtime; strict framing may stop on a valid unsupported response, actual TLS/framing and Windows process cleanup unverified. Local isolated Python 3.12.16: 44/44 laser tests passed (12 new + prior 32), hosted full suite minimum 346 pending. No live CLI/workflow or composed live worker path; private exchange could send a request if invoked explicitly programmatically, do not invoke. No original data access, imagery/pixels, AOI, Azure, native/XML, selection, evaluation or publication. Fixed 5+5, 2022–2025, 60/360 and all existing rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged; actual independent labels 0/0.

Next: after merge/green CI compose fixed two-root supervisor with trusted receipt validation, synthetic staged DNS/connect/TLS/read failure and stop-order tests, Windows process cleanup evidence and pinned one-shot runbook. No real API call without a separate explicit owner approval after the reviewed activation is ready; previous explicit exclusion stands.


### 2026-12-19 – Fixed two-root synthetic rehearsal composed; Windows CI staged

PR [#1798](https://github.com/dahlinrobert-lgtm/Skog/pull/1798) verified merged at `abd39fdd04031ac731522f2751534024e14a84b7`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50409125532) job 155530809040 logs confirm 346/346 OK; UI and snapshot green. Owner continues offline development only. [Composed rehearsal](SENTINEL_LASER_COMPOSED_OFFLINE_REHEARSAL_2026-12-19.md) uses existing transport exchange and spawn supervisor with an unconditional fake connection in every synthetic child. Fixed tree-height then scan-date order, no retry and first failure prevents second. Fresh nonce, service/index, contract and strict receipt schema/type/authority checks; local process correlation, not cryptographic attestation. No arbitrary raw output, unbound success or replay. Simulated DNS/connect/TLS/header/read stalls reach a process-shared marker before cancellation, active-child cleanup checked; no real DNS/TLS/HTTP or loopback traffic. Direct CLI always inert, no live-worker integration. Process deadlines best effort; previous strict framing and source holds unchanged.

New [synthetic module](../scripts/sentinel_reference_laser_composed.py) and [tests](../tests/test_sentinel_reference_laser_composed.py); local isolated Python 3.12.16 57/57 laser cases after final edit (13 new plus previous 44). Hosted reference minimum 359; separate targeted 13-test Windows-hosted CI job added, results pending, owner Windows not tested. No actual historical coverage, actual reference, evaluation, source bytes, hydration, AOI, imagery, Azure, native/XML, packages, customer publication or new eligibility authorized. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged; actual independent labels 0/0.

Next after merge and verified Linux/Windows CI: review final activation design, fail-closed one-shot owner runbook with exact commit/hash pins and separate explicit owner authorization before any real root GET. No live-worker integration in this PR. No new supplier request, alternate host, retry, credential, query/export, raster or AOI.


### 2026-12-19 – One-shot owner activation candidate pinned; real execution still unauthorized

PR [#1802](https://github.com/dahlinrobert-lgtm/Skog/pull/1802) verified merged at `f8fa4318bcd8c8ceb1ad8aeab00a0f29da4c999b`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50410125935) Linux job 155534152115 logs 359/359 OK, Windows job 155534151595 logs 13/13 OK; UI and snapshot green. Hosted Windows synthetic cleanup evidence, not owner host or live network. Owner continues preparation only, prior explicit real API exclusion stands.

[Owner one-shot candidate and future runbook pins](SENTINEL_LASER_OWNER_ONE_SHOT_CANDIDATE_2026-12-19.md) and [implementation](../scripts/sentinel_reference_laser_activation_candidate.py): fixed two-root order, prior actual HTTPS exchange and spawn supervisor, exact receipt checks, no retry. Default CLI inert; reviewed live branch guarded by explicit confirmation, Windows isolated Python, exact code directory/dependency hashes, matching expiring local owner approval record and create-only consumed marker before dispatch. No approval file or live command provided or executed. Local record/marker is trusted-owner non-adversarial custody, not cryptographic identity/global replay protection; OS timing, TOCTOU, native owner and live TLS unverified; unsupported framing fails closed. Code pinned at `c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b`, four files exact readback. [12 new tests](../tests/test_sentinel_reference_laser_activation_candidate.py); local isolated Python 3.12.16 69/69 laser tests including prior 57; full hosted floor 371 and Windows targeted 13+12 pending. No new supplier API request, original file, hydration, raster/query/AOI, Azure, native/XML, packages, customer publication or evaluation. Actual independent labels 0/0; historic coverage unverified. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

Next after merge/green Linux/Windows CI: ask owner for separate explicit authorization of a single attempt at the two fixed root GETs, at most one per endpoint, stop on first failure; only then deliver the exact pinned local PowerShell preflight/approval/engagement block. No real execution unless authorized, no retry or consumed-marker deletion.


### 2026-12-19 – Owner authorized one bounded metadata-root attempt; runbook staged

PR [#1805](https://github.com/dahlinrobert-lgtm/Skog/pull/1805) verified merged at `bcaf0840c275822e14d88aad9dcf3df5d4ea6e0a`; final [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478699161) Linux job 155755836568 logs 371/371 OK and Windows job 155755836403 logs 13+12 OK, UI and snapshot green. All four pinned code blobs on main match commit `c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b` and local SHA-256 verified. Owner explicitly approved one attempt from private Windows with at most two metadata requests to the two fixed roots, no raster retrieval or repetition.

[Owner runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) stages exact four commit-pinned source files with independent SHA-256, trusted local fixed-drive/ancestor and availability checks, explicit private host confirmation, isolated Python 3.12 and inert preflight. Fixed custody intent, create-only local 30-minute approval, consumed marker before dispatch, stop if approval/marker exists, no retry/deletion. At most one GET per fixed root in existing order, stop on first failure; four GitHub source downloads separate from supplier budget. No actual execution, approval file or result here; PowerShell block reviewed only, not run or parsed on Windows. Local marker is non-adversarial trusted-owner protection, not cryptographic or global replay prevention. No new supplier API request, original file, hydration, raster/query/AOI, Azure, native/XML, installation, publication or evaluation. Actual historical coverage/reference unverified, independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all existing rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

Next: after documentation merge owner executes one runbook block only, returns sanitized JSON and exit code or fixed STOP. Assess actual observed root schema and chronology limitations, no automatic second attempt, no historical/imagery/selection/evaluation inference.


### 2026-12-19 – Owner one-shot stopped before Python preflight completed

PR [#1812](https://github.com/dahlinrobert-lgtm/Skog/pull/1812) verified merged at `1ca327914ab20e46f858deb2c08e34153ff88252`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50479534236) green. Owner transcript: JA then `STOP at stage: python; do not retry or remove files.` Stop precedes custody, code staging, approval and dispatch; no supplier or GitHub code request reported by this block, no independent local machine-state proof. Exact launcher resolution/exit/assertion unknown. [Owner runbook and separate offline diagnostic](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) marks activation block historical, no retry. Read-only launcher listing and unique existing Python 3.12 executable flag probe; no installation, missing-version selection, network or source/approval access. PowerShell not parsed/executed in assistant environment; only sanitized result requested. No new authorization or historical/evaluation inference; actual independent labels 0/0. Fixed scope and all holds unchanged. Next: assess diagnostic; separately authorize any corrected activation attempt only after review, never remove markers or approval files.


### 2026-12-19 – Python launcher ambiguity established; offline direct interpreter diagnosis

PR [#1814](https://github.com/dahlinrobert-lgtm/Skog/pull/1814) verified merged at `f1b46f5e9c044d637dd04ff87f89a6da79b44eba`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50480189600) green. Owner diagnostic blocked at launcher, launcher_count=2, default_source_string=false; launcher_local_safe=false because not reached, list_exit/probe_exit null, no interpreter findings. Consistent with prior Python preflight but exact original swallowed exception not independently known. No arbitrary launcher selection. [Current offline direct interpreter diagnostic](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) reads at most eight fixed PythonCore 3.12/3.12-32 registry keys (HKCU/HKLM, 32/64 views per PEP 514), requires one distinct consistent local python.exe and fixed-drive/ancestor checks, direct isolated flag probe and SHA-256 continuity, no launcher/installation/network or source/approval access. PowerShell reviewed only; no Windows execution here. Return only sanitized result; no live retry/deletion or evaluation. Prior run remains stopped, actual historical coverage/reference unverified, 0/0 labels. Existing scope and holds unchanged. Next: review direct interpreter result and seek separate explicit authorization before any corrected live attempt.


### 2026-12-19 – Direct Python 3.12 diagnosis completed; corrected one-shot explicitly held

PR [#1816](https://github.com/dahlinrobert-lgtm/Skog/pull/1816) verified merged at `858ea5a00aad9629fe998754f128090091e14601`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50480955476) success. Owner reports `python_direct_diagnostic_complete`, stage flags, registration_hits=2, distinct_interpreters=1, interpreter_local_safe=true, probe_exit=0 and all five flags true (Windows, 3.12, isolated, no_site, dont_write_bytecode). Local executable hash `4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a` stable before/after probe. Two registrations resolved to one executable, not two Python 3.12 installations. This is owner-reported local continuity, not independent publisher/trust attestation or proof of the exact swallowed #1812 exception. No supplier requests, source reads or approval creation by the reported diagnostic; prior run stopped before custody/staging. All four pinned code blobs on current main equal the reviewed commit c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b (Git blob SHA equality). No activation or code change. [Runbook review-only correction](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) prepares direct fixed-registry resolution with observed executable digest, no launcher, fail closed on ambiguity/hash/flag/continuity or existing approval/marker; retain original intent, pins, scope and all other guards. No runnable corrected activation delivered; no new authorization assumed. Next: explicitly ask owner for a corrected single bounded attempt before assembling/delivering the live block; no repeats or deletion. Actual reference, historical coverage and evaluation still unverified; 0/0 labels. Fixed 5+5, 2022–2025, 60/360 and all source-rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


### 2026-12-19 – Corrected direct-interpreter owner one-shot explicitly authorized and assembled

PR [#1818](https://github.com/dahlinrobert-lgtm/Skog/pull/1818) verified merged at `6e17bd06daa65c5f07dc84ff5b1653bc864beba1`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50481440168) success. Owner explicitly renewed approval after the stopped attempt for one corrected run from their private Windows host with the previously diagnosed direct Python 3.12 interpreter, maximum two metadata requests to the same fixed roots, no raster retrieval or repetition. [Current corrected owner runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#aktuell-korrigerad-engångskörning) assembled from the historical authorized block and the #1818 review-only resolver. Unique fixed registry resolution with the observed executable SHA-256 pin, direct -I -S -B on all three launches, five path/digest continuity checks (after flags, before/after inert preflight, before approval creation and before dispatch). Old blocks historical; no alternative selector, intent, or retry. Existing scope/proxy, fixed-drive, four GitHub source pins, inert zero-attempt check, approval expiry/create-only/consumed-marker guards unchanged. All four main blobs match pinned commit c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b; exact SHA-256 and Python AST parse verified locally, inert candidate executed locally without arguments: status blocked, confirmation_required, exit 2, request_attempts_upper_bound=0, approval_consumed=false. Static text comparison confirms original custody-to-dispatch block unchanged except direct invocation and five continuity checks (only four of these inside custody onward), one activation call, no deletion. These checks are not a PowerShell runtime parse or Windows activation test; no PowerShell available in assistant environment. No live requests, no code changes, no approval/marker created by assistant. Owner only after merge/green checks: copy the last complete PowerShell block once, confirm private host JA, return only final sanitized JSON plus exit code or STOP line. Four GitHub pinned source downloads separate from the maximum two supplier root requests; stop on first failure, never repeat/remove files. No actual historical coverage/reference/evaluation, 0/0 labels; no original data, raster, query, AOI, Azure, native/XML, installation or customer publication. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next: review observed root schemas or blocked outcome without retry; any expansion needs separate explicit approval.


### 2026-12-19 – Corrected owner one-shot consumed; first root non-200, second not attempted

PR [#1820](https://github.com/dahlinrobert-lgtm/Skog/pull/1820) verified merged at `701ab48c1ec201a7e7a97dbaa30ed51ca0e7683b`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50481914782) success. Owner-supplied sanitized Windows transcript: JA, SHA-256 and inert preflight verified, `status=blocked, reason=http_status, request_attempts_upper_bound=1, approval_consumed=true, services=[], actual_historical_coverage_verified=false, actual_reference_verified=false, model_evaluation_authorized=false`, exit 2. Code-path review of the unchanged pinned activation/transport/receipt/schema: the first tree-height ImageServer worker was dispatched and received a response with status not equal to 200 under the candidate's reported execution; second scan-date MapServer was not attempted. The dispatch count is a conservative upper bound, not a measured wire counter. HTTP response implies progress through connect/request/getresponse under this implementation, not independent proof of server identity or source availability. The exact numerical status, headers, responder and response body were not retained or returned. Could be non-200 2xx, redirect, access denial, missing route, throttling or server error; no specific cause established. No error body read by application code; no metadata schema observed, no historical/coverage/reference evidence. Owner report indicates intent laser-two-root-metadata-20261219-v1 consumed; never repeat, delete approval/marker or switch intent/host to circumvent stop. No local custody inspection by assistant.

New [synthetic regression](../tests/test_sentinel_reference_laser_activation_candidate.py) exercises the actual pinned exchange and receipt/activation plan with fake connections for 17 non-200 statuses; exact owner-shaped result, one dispatch/GET to first root only, no headers/body read, both objects closed, no output status number. Local 38/38 transport/composed/activation tests pass (13 activation, 13 composed, 12 transport). CI floors updated to 372 and Windows activation 13; hosted verification pending. No change to production/activation code or service URLs, no real requests or new approval. [Current runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) marked consumed and historical. Next: clarify the canonical public tree-height root and access requirements with provider using existing documentary links, ask about historical raster version availability and scan-date field semantics. Prepare only offline diagnostic contract for a bounded numeric HTTP status in a future separately reviewed candidate (no raw headers/body, no retry/redirect, no activation). Do not claim exact old status can be recovered. Any later real attempt requires separate explicit authorization and a reviewed new intent, not a reset/replay of this one. Actual independent labels 0/0, fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. No source bytes, hydration, raster/query/AOI, Azure, native/XML, installation, evaluation or publication.


### 2026-12-19 – Offline bounded numeric HTTP-status diagnostic contract

PR [#1822](https://github.com/dahlinrobert-lgtm/Skog/pull/1822) verified merged at `78d7417af1fbea04b877c350066552e3cf9b011d`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50482370101) Linux job 155767006892 logs 372/372 OK; Windows job 155767006531 logs 13 composed/13 activation OK; PR UI and snapshot checks success. Owner continues offline development only. Historical consumed intent laser-two-root-metadata-20261219-v1 remains blocked; old exact HTTP status irrecoverable from sanitized transcript. Provider clarification draft in [runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) not sent by assistant; no new API requests.

New independent [offline diagnostic contract](../scripts/sentinel_reference_laser_http_status_contract.py) and [tests](../tests/test_sentinel_reference_laser_http_status_contract.py): fixed role index 0/1, exact integer 100–599 (no bool, subclass, float, string or coercion), or null when no status observed, derived category and fixed reason, strict canonical receipt shape/type/role and false authority fields. Non-200 remains blocked; 200 is explicitly http_200_unvalidated and does not permit schema/second root/activation. No response body, headers, Location, URL, exception, credential or arbitrary text accepted; invalid inputs raise fixed reasons. No transport, I/O, approval/marker/custody access, retry or redirect integration; default and arbitrary CLI invocations inert (exit 2, zero network requests). Receipt validation checks consistency, not authenticity/worker provenance; a different consistent numeric status cannot be distinguished without separate trusted worker binding. No retrospective claim. All four historical pinned code blobs on branch match c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, no modifications to them or existing service plan. Isolated local Python 3.12.16 tests 10/10 OK, exhaustive 500 statuses x 2 fixed roles plus malformed/authority/mutation/CLI cases; CI minimum 382 and separate Windows offline 10-case step (hosted pending). No real source/reference/coverage/evaluation evidence, actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after merge/green CI: provider confirms canonical anonymous root/access, historic version availability and scan-date field semantics; review synthetic-only transport/worker binding of new numeric receipt including non-200 stop-order, no headers/body/redirect/retry, 200 still subject to full schema gate. Any future live candidate needs separately reviewed code/pins and explicit fresh distinct scoped authorization; never replay/reset consumed intent. No raster, original data, hydration, query/AOI, Azure, native/XML, installation, evaluation or publication.


### 2026-12-19 – Synthetic numeric HTTP receipt binding and documentary endpoint review

PR [#1826](https://github.com/dahlinrobert-lgtm/Skog/pull/1826) verified merged at `ae591e9a6029385f85ce0d239ff0a2a2d6e92623`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50483056551) Linux job 155769102627 logs 382/382 OK, Windows job 155769102862 logs 13 composed/13 activation/10 diagnostic OK; PR UI/snapshot success. Owner prefers independent public documentary clarification rather than provider contact; no new API request, no provider communication. Prior consumed intent laser-two-root-metadata-20261219-v1 remains blocked.

Documentary recheck only: provider [product description v4, 2026-05-13 pp. 2–4](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-tradhojd-laserdata-skog---produktbeskrivning.pdf#page=3) corroborates current candidate public tree-height root and geodpags scan metadata root, describes generations 2 (2016–25) and 3 (from 2025), updates when new laser data arrive and multiple acquisition dates per 2.5-km grid cell; not a version archive or dated pixel proof. [Technical specification 2026-05-13 pp. 2,4](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-skog---teknisk-beskrivning.pdf#page=4) names layer 0 and acquisition example fields `Datum`, `Lov_Avlov`; p. 2 geodapgs spelling conflicts with p. 4 geodpags and product p. 3. Example on p. 4 describes earlier rounds, not verified current schema. [Separate NH technical description 2026-05-20 p. 3](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-nh---teknisk-beskrivning.pdf#page=3) lists Samverkan rather than Publikt; not an interchangeable public fallback. Public documents therefore support unchanged chosen URLs at documentary level; no live anonymous access or historic version availability established. No API pages opened directly, no query/export/FTP/download/credential used. Old HTTP status remains unknowable; no source-specific access/rights expansion.

New [synthetic-only numeric binding](../scripts/sentinel_reference_laser_http_status_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_http_status_rehearsal.py) use unchanged pinned exchange and supervisor with unconditional fake factory, fixed two ordered roles and synthetic fixtures, capture numeric status at fake getresponse, bind to nonce/index/contract and exact canonical diagnostic plus legacy schema receipt. Cross-check status vs legacy failure/success and synthetic fixture; no non-200 headers/body, no retry/redirect, first failure stops second; null means no response, HTTP 200 still requires full existing schema gate. Second failure retains only completed first schema; local failure does not fabricate diagnostic. CLI always inert, no live candidate or approval/custody path. Correlation/fixture consistency is not live cryptographic attestation; a compromised real worker could still forge a coherent receipt. All four historical pinned code blobs on main match c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, no modifications to them or existing service plan. Local isolated Python 3.12.16 tests 10/10 OK including real spawned fake workers, 13 non-200 variants, no response, schema failure, cross-role/same-role replay and manipulated envelopes; CI minimum 392 and Windows separate 10 tests, hosted pending. No source/reference/coverage/evaluation evidence, actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: review isolated future diagnostic activation design and independently clarify documentary historic version and field semantics; no provider contact required at present. Any new real metadata request requires separately reviewed/pinned candidate, distinct explicitly authorized intent, no repeat/reset of consumed intent. No raster, source bytes, hydration, query/AOI, Azure, native/XML, installation, evaluation or publication.


### 2026-12-19 – Staged first-root status-only candidate and historical access distinction

PR [#1830](https://github.com/dahlinrobert-lgtm/Skog/pull/1830) verified merged at `839e9c2a3285cf99f2a43d76ba484cefce2beeb1`, reconciled head f6bb38b3410a3177c33e18098cf79f8dab5e1be8 preserves both handover histories and all seven changes. [Reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50501350055) Linux job 155825191196 logs 392/392 OK, Windows job 155825190916 logs 13 composed/13 activation/10 status/10 binding OK; PR UI/snapshot success. Historical consumed intent laser-two-root-metadata-20261219-v1 remains blocked; no new approval.

[Status-only candidate](../scripts/sentinel_reference_laser_http_status_probe_candidate.py) and [tests](../tests/test_sentinel_reference_laser_http_status_probe_candidate.py) deliberately narrow a possible future distinct diagnostic to first tree-height root only (one fixed GET attempt upper bound; second role rejected before factory). No default connection factory, no activation, no approval/marker/custody path; any CLI argument inert exit 2 with zero requests. Private primitive requires explicit injected factory; not a security sandbox, a supplied real factory could access the network, do not invoke with one. Platform TLS certificate/hostname checks and TLS >= 1.2, fixed host/path, no redirect/retry/reconnect, no credential, no app-level header/Location/reason-phrase or body read even on 200. HTTP library may parse/read ahead protocol bytes; not a total wire-byte cap or a full schema probe. Exact bounded numeric status only with canonical diagnostic, all authority flags false. Missing/invalid/late status or unverified cleanup fail closed, no fabricated code, fixed reasons. Status 200 does not establish schema; first-root status only is proposed to minimize future supplier requests, not approved for live execution. Local isolated Python 3.12.16 tests 12/12 OK including fake spawned worker, status boundaries, wrong role, no-body/headers, late response, cleanup and exception sanitization; hosted CI minimum 404 and Windows targeted 12 staged, pending. Future live worker correlation, exact code/dependency pins, reviewed local create-only distinct approval/consumed record and expiry, isolation and preflight still required; no new intent issued or runnable command. Four historical pinned code blobs on current main equal reviewed c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, unchanged.

Independent public documentation review only: Skogsstyrelsen [FTP product information, updated 2026-11-10](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) lists the newer tree-height product from 2018 onward for download, but earlier NH tree-height raster 2009–2016 separately in the geodatasamverkan participation context. No claim of entitlement or that the newer downloadable product exposes all prior versions; the page identifies no such raster archive. Lantmäteriet [Geotorget FAQ, Höjddata](https://www.lantmateriet.se/sv/geotorget-produktstod/fragor-och-svar/) distinguishes fixed nationwide NH acquisition from continuously updated skog acquisition; [Laserdata Nedladdning skog product description](https://www2.lantmateriet.se/globalassets/geodata/geodataprodukter/hojddata/pb_laserdata_nedladdning_skog.pdf#page=3) is classified point-cloud data, not a prederived tree-height raster archive. These are candidate documentary tracks with separate rights/cost/processing/custody gates, not an available substitute or permission to derive/download. No FTP/API connection, login, credential, source bytes, supplier communication or new evidence of historical coverage/actual reference. Actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after merge/green CI: prepare isolated, inert owner-gate candidate for one first-root status-only intent with strict new approval binding/receipt correlation and synthetic replay/cleanup tests; obtain separate explicit authorization only after review. Independently document archival access and date/coverage limitations; do not reset old intent. No raster, query/AOI, Azure, native/XML, installation, evaluation or publication.


### 2026-12-19 – Synthetic distinct first-root owner-gate rehearsal

PR [#1835](https://github.com/dahlinrobert-lgtm/Skog/pull/1835) verified merged at `0d4e77253cf57e2fdc5eaa35c48533d5f9ecf334`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50502135127) Linux job 155827621133 logs 404/404 OK; Windows job 155827621343 logs 13 composed/13 activation/10 status/10 binding/12 candidate OK, 58 targeted total; PR UI/snapshot success. Historical consumed intent laser-two-root-metadata-20261219-v1 remains blocked. No live authorization issued.

New [synthetic-only distinct gate rehearsal](../scripts/sentinel_reference_laser_http_status_gate_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_http_status_gate_rehearsal.py): synthetic intent and confirmation are not live owner approval. Bounded strict JSON/duplicate-key and exact scope/digest/code/dependency/UTC expiry checks (max 30 min), four exact dependency SHA-256 pins, gate self digest, local path and bounded raw-byte checks. LF checkout attributes for gate, probe and status contract added, existing pins unchanged. Disposable synthetic custody only; create-only marker with fsync before dispatch, no retry/deletion by gate, existing marker/marker-write failure blocks. Concurrent test has exactly one winning marker creation. One fixed spawned fake worker, receipt bound to role/index/contract/nonce/approval digest and expected synthetic status; canonical diagnostic with all authority flags false; HTTP 200 remains blocked and unvalidated, malformed or replayed receipt discarded, supervisor timeout/cleanup failure leaves marker consumed. Default and arbitrary CLI inert exit 2, no live factory, real approval file path, owner custody access, provider requests or runnable command. Private test seams and local trusted non-adversarial custody are not OS sandbox, cryptographic owner identity, global replay ledger or live worker attestation; timestamps injected for tests, temporary marker lifecycle not a real retention policy, exact isolated staging/import-origin/owner Python and local fixed-drive preflight still required for future candidate. Local isolated Python 3.12.16 tests 13/13 OK; CI minimum 417 and Windows targeted 13 staged, hosted pending. No new historical source evidence; prior documentary distinction of 2018 onward public product vs NH separate access and raw point-cloud candidate remains, not confirmed version history/coverage or entitlement. Actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: review actual distinct owner activation candidate design including exact isolated bundle/import origin, verified direct Python, fresh Windows custody/expiry and trusted spawned real factory wiring, strict final receipt shape and no body/header read, with synthetic tests only before separate owner approval. No real intent issued, no old marker reset, no API/FTP request, supplier communication, raster, query/AOI, Azure, native/XML, installation, evaluation or publication.


### 2026-12-19 – First-root owner preflight candidate (offline)

PR [#1838](https://github.com/dahlinrobert-lgtm/Skog/pull/1838) verified merged at `4a83e3b7020e37eb6f45c3f82a7fec4942c7c823`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504172472) job 155833859365 logs 417/417 OK; Windows job 155833859141 logs 13+13+10+10+12+13 = 71/71 OK; UI and snapshot checks success.

New [first-root owner preflight candidate](../scripts/sentinel_reference_laser_first_root_owner_candidate.py) and [tests](../tests/test_sentinel_reference_laser_first_root_owner_candidate.py): inert CLI always blocked, no activation or requests. Exact isolated five-file staging layout (four unchanged dependency SHA-256 pins and externally supplied candidate SHA-256), bounded regular-file/ancestor checks with reparse/offline/recall rejection, Windows fixed drive and direct Python 3.12 isolated/no-site/no-bytecode flags and previously owner-reported interpreter digest, proxy/certificate override environment rejection. Import plan inspected with PathFinder before repository execution; rejects preloaded scripts and unexpected namespace/loader/source origin. Proposed distinct intent, strict bounded record with digest, owner confirmation, exact scope and interpreter/code/deps, max 30 min UTC lifetime; old and synthetic intent rejected. Proposed separate custody directory, read-only path/marker existence check; no real approvals or markers created/read/deleted. Proposed final child receipt bound to role/index/nonce/approval digest, exact canonical status with every authority flag false; 200 still unvalidated, no response not fabricated. 14/14 local Python 3.12.16 isolated tests (all 500 numeric statuses, mutation, stale/old approval, distinct custody, inert CLI); Linux CI minimum 431 and Windows targeted 14 staged; hosted pending. Fixed drive test actual only on Windows CI; owner interpreter and private custody not inspected here. Candidate has no wired real factory, actual import/child rechecks, approval-file read or marker consumption; private helpers are not a sandbox, owner identity proof, immutable/anti-TOCTOU guarantee or attestation. Proposed intent name is not an issued intent. Historical consumed intent remains blocked; no repeat/reset. No API/FTP call, raster, query/AOI, original data, Azure, installation, supplier contact, evaluation or publication. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: integrate fixed owner custody root and bounded approval read, actual isolated import and spawned-child origin/hash checks, create-only durable marker before a single trusted fixed HTTPS worker, then rehearse complete path with fake-only I/O and strict cleanup/receipt checks. Real activation requires separately reviewed final pins and fresh explicit owner approval; no live instructions yet.


### 2026-12-19 – Full first-root owner chain synthetic rehearsal

PR [#1840](https://github.com/dahlinrobert-lgtm/Skog/pull/1840) verified merged at `5ebae1231bcb2b45505c8fcee8cef9ea39c748b2`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50505009122) job 155836513059 logs 431/431 OK; Windows job 155836513346 logs 13+13+10+10+12+13+14 = 85/85 OK; UI and snapshot checks success.

New [full-chain synthetic owner rehearsal](../scripts/sentinel_reference_laser_first_root_owner_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_owner_rehearsal.py): separate temporary launcher/bundle/synthetic-custody layout, launcher digest and five unchanged preflight/dependency SHA-256 pins, bounded safe-path/byte checks, actual source-module imports only after namespace/spec checks and rehash; true spawned child starts from launcher target, not a preloaded repository transport module, and repeats bundle/origin, approval digest/expiry and exact marker-content checks. Isolated Python 3.12 required, fixed-drive check on Windows. Bounded synthetic-only approval envelope on disk with nested proposed candidate record as fixture, separate synthetic intent and create-only fsync marker before dispatch; concurrent separate parent processes exactly one winner, no marker deletion or retry. Fixed first-role fake factory only; actual process deadline/kill/reap rehearsal, bounded JSON receipt and exact nonce/approval/role/status validation; HTTP 200 remains blocked and unvalidated; no response not fabricated. CLI always inert. 12/12 local isolated Python 3.12.16 tests, including actual spawn/no response, concurrent process marker, parent and child code/marker mutations, replay, fsync failure, actual stalled worker timeout, malformed receipt and simulated cleanup failure; CI minimum 443 and targeted Windows 12 staged, hosted pending. No real owner approval record or custody touched, no live factory or owner interpreter verification; local fixture root trusted, checks not an OS sandbox, cryptographic owner identity/attestation, anti-TOCTOU guarantee or proof of marker survival across every filesystem/power failure. Process scheduling/cleanup not a hard realtime guarantee. Historical consumed intent and proposed distinct intent unchanged/unissued. No API/FTP call, raster, query/AOI, original data, Azure, installation, supplier contact, evaluation or publication. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: prepare reviewed actual activation candidate using fixed private Windows custody root, verified direct Python and final code pins, distinct explicit real approval bound to one first-root status-only GET, create-only marker before trusted fixed HTTPS worker and strict child rechecks/receipt/cleanup. Do not execute or deliver live run instructions until separate owner authorization and review; no retry or old intent reset.


### 2026-12-19 – First-root owner activation candidate, approval held

PR [#1842](https://github.com/dahlinrobert-lgtm/Skog/pull/1842) verified merged at `48bca37bc878c9588c6a628b8b4d9a6ccb7a087d`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50505728998) job 155838715361 logs 443/443 OK; Windows job 155838715994 logs 13+13+10+10+12+13+14+12 = 97/97 OK; UI and snapshot checks success.

New [first-root owner activation candidate](../scripts/sentinel_reference_laser_first_root_owner_activation.py) and [tests](../tests/test_sentinel_reference_laser_first_root_owner_activation.py): launcher SHA-256 `a4704269bebbc6c8228fe72ce1e84871bd41d626c65246ff3a122b975046520e` and five unchanged preflight/dependency pins; default, historical and malformed confirmation CLI inert. Fixed existing LOCALAPPDATA/Skogssikt root, GUID-named exact launcher/bundle layout and separate LaserMetadataFirstRootStatus custody, Windows fixed drive and reparse/offline/recall rejection, direct Python 3.12 isolated/no-site/no-bytecode flags and previously owner-reported interpreter digest, proxy/certificate override environment rejection. Distinct proposed intent laser-first-root-status-owner-20261219-v1, bounded exact outer approval includes explicit owner confirmation, private Windows/no employer VPN/proxy and no retry/no raster acknowledgments, launcher hash and nested pinned candidate record, raw approval digest and max 30 min UTC expiry. No record supplied or issued here. Create-only fsync marker before one spawn, no marker deletion/reset/retry; spawned launcher checks runtime, exact namespace/source/import and pins, approval/expiry and exact marker contents again before fixed stdlib HTTPSConnection is passed only to pinned first-root status-only probe. No factory/endpoint parameter through actual CLI, no second root, no redirect/retry, application no body/header read; library may parse/read ahead protocol bytes, not a wire-byte cap. Bounded receipt and parent deadline/kill/reap, HTTP 200 remains blocked and unvalidated, no response not fabricated; all evidence/authority flags false. Output attempt count is upper bound, not a measured network counter. 12/12 local isolated Python 3.12.16 tests, mocked runtime/owner path and supervisor, actual marker and bounded file/approval tests, mocked capture confirms fixed factory without invoking it, actual spawn with benign test fixture; CI minimum 455 and Windows targeted 12 staged, hosted pending. Full live Windows chain and actual owner environment/HTTPS factory untested; earlier #1842 full chain was synthetic only. Trusted local owner machine and fixed staging assumptions, not an OS sandbox, cryptographic owner identity/attestation, anti-TOCTOU guarantee or proof of marker survival across every filesystem/power failure; flags/env checks are not proof of no employer VPN/proxy; scheduling/cleanup not hard realtime. No real approval file, private custody access, supplier call, raster, query/AOI, original data, Azure, installation, evaluation or publication. Historical two-root consumed intent remains blocked, proposed new intent unissued. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: verify final pinned bytes and review an owner runbook with explicit one-time consent for exactly one first-root status-only GET from private Windows using verified direct interpreter, no retry/raster; only after fresh explicit approval stage owner command and record. No live run instructions in this PR. No repeat/reset of old intent.


### 2026-12-19 – First-root activation pins/CI verified; fresh owner consent held

PR [#1843](https://github.com/dahlinrobert-lgtm/Skog/pull/1843) verified merged at `66abcbc780759839da0d377122b8eeda390aa175`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50507162512) job 155843182379 logs 455/455 OK; Windows job 155843182064 logs 13+13+10+10+12+13+14+12+12 = 109/109 OK; UI and snapshot checks success. All six source files on observed main exactly equal merged commit contents and SHA-256 pins independently recalculated; isolated default invocation on local Python 3.12.16 returned exit 2, blocked/confirmation_required, attempt upper bound 0, approval_consumed=false, diagnostic=null and all authority flags false. This did not verify actual owner Windows runtime or live supplier access. 

**Approval held:** proposed scope exactly one first-root status-only GET to the established public tree-height service, on private Windows without employer VPN/proxy using verified direct Python 3.12; no credentials, second root, redirect, retry, application body/header read, source/raster download, query/AOI or model evaluation. New intent laser-first-root-status-owner-20261219-v1 remains unissued; historical consumed two-root intent unchanged. No real approval file created or local custody inspected, no live instructions, API/FTP call, Azure, installation, supplier contact or publication. See [review checklist and fixed pins](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md). Next: obtain fresh explicit owner consent for this exact scope; after this documentation is merged and consent recorded, assemble reviewed PowerShell owner command with six immutable GitHub source downloads (separate from provider request budget), registry-based direct interpreter re-verification, fixed staging and create-only new approval, and fail-closed sanitized output. Do not retry even on a preflight stop without a new review. Actual independent labels 0/0, existing rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


### 2026-12-19 – First-root 401 observed; account requirement documented

**Owner-reported real status-only result, 2026-12-19:** authorized first-root PowerShell transcript supplied after #1845 merge. It reports private-scope confirmation and verified inert preflight, one authorized attempt; sanitized receipt contract laser-http-status-diagnostic-v1, service tree_height/index 0, HTTP 401/client_error, reason http_status, status blocked, approval_consumed=true, request_attempts_upper_bound=1, exit 2. All evidence/authority flags false. This establishes owner-reported numeric response, not measured wire count, raw header/body, current schema, historical coverage, entitlement or authentication scheme. No second root was executed in the reported chain. No local custody/marker independently inspected. #1847 was still open at time of review; retain command as historical only. New intent laser-first-root-status-owner-20261219-v1 consumed; historical two-root intent still consumed. Do not retry, reset, delete or reuse either approval.

**Important documentary resolution:** Skogsstyrelsen [Geodata att använda i eget GIS](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) explicitly says an account is needed for raster data in own systems and the same account is used for raster REST and WMS. [Account information and order form](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/anvandarkonto/) (page marked updated 2026-01-19) states account use for each download or service connection, tree-height from 2018 onward accessible for all subject to account, earlier first scan restricted to authorities participating in geodatasamverkan. [REST overview](https://www.skogsstyrelsen.se/rest) describes newer tree-height product as open data and earlier first scan as restricted; [technical description dated 2026-05-13 p.2](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-skog---teknisk-beskrivning.pdf#page=2) names the tested public REST root. Thus account requirement is an evidenced explanation consistent with 401, not proof of precise server authentication challenge or validity of any particular credentials. Open data is not anonymous endpoint access. No direct service request, login, account order, credentials use, supplier communication, raster download, source bytes, query/AOI, Azure, installation, evaluation or publication in this review. Do not guess credentials or scheme; owner checks whether an existing raster account is available, without sharing secrets; otherwise use official order form after owner decision, then design separately approved authenticated status/metadata-only candidate with safe secret handling, no credential logging or persistence in repo, and fixed target. Historical version availability and independent reference coverage still unverified; 0/0 labels. Existing rights, scope, F03/F04/Norrbotten/Satmosaik holds remain.


### 2026-12-19 – First-root owner consent recorded, one-shot command

PR [#1845](https://github.com/dahlinrobert-lgtm/Skog/pull/1845) verified merged at `0c83c2ab904ca6c5a91256f2cd857058b037871c`. Owner explicitly approved in conversation 2026-12-19 the distinct one-shot from private Windows without employer VPN/proxy, verified Python 3.12, six pinned GitHub code downloads, maximum one tree-height status diagnostic GET, no raster, redirect or repeat. This is approval to perform precisely that owner-run scope, not evidence of execution or automatic activation. Historical consumed two-root intent unchanged. Six exact source files independently re-read from immutable `66abcbc780759839da0d377122b8eeda390aa175` and observed main, size/hash pins 6/6 again; inert default exit 2/zero attempts; synthetic 15-minute record accepted by actual parser in temporary test custody, no dispatch/marker. Reviewed PowerShell block [in runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) only: fixed registry candidates and direct interpreter pin, fixed-drive/ancestor checks, fresh separate empty custody, exact new staging, six immutable code downloads without redirect, exact byte/hash checks, inert preflight and rechecks, create-only 15-minute approval, one invocation. No actual local owner approval or marker generated by assistant, no API/FTP or source/raster request. Static review on Linux only; PowerShell not installed here, actual private Windows execution unverified, no claim of end-to-end live success. Owner must merge this docs PR, copy only newest block, execute once, return sanitized JSON/exit or STOP stage only; no retry or deletion even if preflight stops. HTTP 200 remains unvalidated; attempt upper bound not measured wire count. All authority flags false. Independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next: review owner-reported output, record evidence, choose subsequent offline investigation or separately approved action, never reset intent.


### 2026-12-19 – First-root authentication offline rehearsal

PR [#1847](https://github.com/dahlinrobert-lgtm/Skog/pull/1847) verified merged at `446f04b8a46063ab08c5a2d446a60d4f1099ab2a`; owner wishes to reuse existing supplier account. Existing account correspondence identified in private context; no personal identifiers, credential values, mail contents or validity claim published. No new account or authenticated connection authorized. Both prior intents remain consumed.

Documentary method review: [Skogsstyrelsen WMS/GIS documentation](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) confirms shared account for raster REST/WMS; older [SLU moisture technical description 2020-11-04 p.2](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-markfuktighetskarta-slu---teknisk-beskrivning.pdf#page=2) illustrates user/password for a different WMS service. This supports investigating password authentication, not proof of Basic for current tree-height REST. [RFC 7617](https://www.rfc-editor.org/rfc/rfc7617) Basic must be protected by TLS; no credentials in URL/query. [Python 3.12 getpass documentation](https://docs.python.org/3.12/library/getpass.html) describes warning on echo fallback; fail closed.

New [offline authentication rehearsal](../scripts/sentinel_reference_laser_first_root_auth_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_auth_rehearsal.py): Basic hypothesis only, private masked-input seam requiring interactive stdin/stderr and blocking getpass fallback warning/cancel, conservative printable ASCII credentials with bounded lengths and colon/whitespace username rejection, no normalization or password display; one-use redacted secret, pickle blocked, mutable buffer best-effort overwritten, Python/OS/network-library copies cannot be guaranteed erased. Fixed first-root GET only, exact headers/path, one factory/connection/request/response, TLS certificate/hostname and minimum 1.2 checks, authorization header constructed only at request, no redirect, reconnect, retry, second root, URL credentials, token endpoint or application response body/header read. Existing pinned probe remains unchanged; private factory seam accepts trusted synthetic fakes only, no default real factory, live CLI, approval, real prompt reachable via CLI or custody. Fixed sanitized receipts, HTTP 200 remains blocked/unvalidated and scheme_verified=false. 12/12 local isolated Python 3.12.16 tests, all synthetic (mocked getpass; actual Windows interactive console not tested), CI minimum 467 and targeted Windows 12 staged, hosted pending. No credential message copied to repo, real account input, secret use, live request, supplier contact, download/raster, query/AOI, Azure, installation, evaluation or publication. Actual independent labels 0/0; previous holds unchanged. Next after green CI: determine actual authentication scheme for exact first-root endpoint from authoritative instructions or separately approved bounded unauthenticated challenge observation returning only safe scheme enum (no raw headers/realm/URLs, no credential use; prior 401 did not retain challenge). Only after confirmation design isolated owner credential entry/worker custody and distinct new approval; never replay consumed intent or send credentials on guessed scheme.


### 2026-12-19 – First-root challenge census offline rehearsal

PR [#1850](https://github.com/dahlinrobert-lgtm/Skog/pull/1850) verified merged at `a61c2c5a3da9004beeefd3b3870b4b33663647dd`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50511043055) job 155855190066 logs 467/467 OK; Windows job 155855189715 logs 13+13+10+10+12+13+14+12+12+12 = 121/121 OK; UI and snapshot checks success.

New [offline first-root challenge census](../scripts/sentinel_reference_laser_first_root_challenge_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_challenge_rehearsal.py): [RFC 9110 sections 11.3/11.6.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.6.1) challenge format; conservative single-challenge subset only, bounded 4 header fields/4096 ASCII characters/16 parameters, quote-aware parameter validation, duplicate/combined/unsupported/oversize/malformed values fail closed to fixed enums. Basic requires realm parameter and optional known UTF-8 charset; no parameter value, realm, token, URL, raw header, body, exception or credential emitted. Digest/Bearer/Negotiate/NTLM diagnostic labels only, not implementation or support claim. On numeric HTTP 401 only, accesses allowlisted WWW-Authenticate header; non-401 including 407 does not access headers; no credential, Authorization/Proxy-Authorization, body read, redirect, retry, second root, token endpoint or live factory. Fixed TLS 1.2+/hostname/cert checks, single GET with fake-only injected factory, deadline and close checks, canonical numeric and scheme receipt validation; 200 still blocked; malformed/no response/late/cleanup do not fabricate scheme. http.client may parse/read ahead protocol bytes internally; application cap not total wire cap. CLI always inert, no real prompt/approval/custody path. 12/12 local isolated Python 3.12.16 tests, including malformed/multiple/challenge budget, 401-only header, no secret export, forged receipt, timeout/cleanup, hosted CI minimum 479 and Windows targeted 12 staged, pending. Receipt consistency not proof of actual server scheme or attestation, private fake seam not OS sandbox. Actual scheme unverified, both old intents consumed. No real credentials, API/FTP call, supplier contact, download/raster, query/AOI, Azure, installation, evaluation or publication. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: stage distinct credential-free scheme-only owner gate with fixed endpoint, new approval/marker and actual clean spawned worker rechecks/strict receipt; no activation without separately reviewed new explicit consent. If Basic is actually observed, review exact account and secure credential handoff before any independently approved authenticated run; if ambiguous/unknown, stop and clarify authoritative instructions.

## 2026-12-19 – First-root challenge owner gate staged; approval held

[#1852](https://github.com/dahlinrobert-lgtm/Skog/pull/1852) merged at `9a9798ca0cfb0208b3b3d9bb9dfdb25248c7eba3`. [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50511738040): Linux 479/479 (job 155857330055), Windows targeted 133/133 (job 155857329816); snapshot and UI successful. New candidate `scripts/sentinel_reference_laser_first_root_challenge_activation.py` adds a distinct intent `laser-first-root-auth-challenge-owner-20261219-v1` with separate custody and staging. No old approval or marker reset. Exact dependency bytes, direct Python 3.12 digest and isolated flags, Windows fixed local hierarchy, strict fresh approval including exact scope and credentials=false, exclusive durable consumed marker before at most one spawned worker, worker rechecks pinned bundle, approval and marker, 15-second supervisor and bound receipt. Shared challenge observer has no default factory; old rehearsal CLI remains inert and synthetic wrapper unchanged in purpose. The gated worker selects stdlib HTTPS only, fixed first-root GET, no credentials, authorization headers, redirect, retry, second root, body read, raster or token service. Application accesses only WWW-Authenticate on 401; only finite scheme label and canonical numeric status escape, no raw header or secret. http.client internal protocol parsing/read-ahead is not a wire-byte cap. Receipt validation is structural, not proof of actual server identity/scheme; reports blocked even for 200, all verification/authorization flags false. Parent upper bound conservative after worker start, not a measured network count. Gate default inert; no approval generated or execution command furnished. Local Linux isolated Python 3.12.16: 24/24 combined (12 existing + 12 new), including synthetic spawned worker, inert CLI, exact pins, expiry, old intent/scope/credential tampering, marker replay/write failure, child marker/role, forged scheme/receipt and no retry; no actual HTTPS factory invoked. CI minimum 491 and Windows targeted additional 12 staged, pending. Windows live custody/transport unverified. Next: verify hosted CI and exact final merged bytes; review runbook and request separate explicit owner consent for one credential-free scheme-only GET, as previous status-only consent does not allow header access. If Basic is observed, separately validate account and secure credential handoff before any authenticated request; ambiguous/unknown stop. Prior intents remain consumed. No live request, credential use, provider contact, Azure, original data access, model evaluation, publication or change to independent labels 0/0 and all other holds.

## 2026-12-19 – First-root challenge CI/pins verified; bulk archive option and consent held

[#1854](https://github.com/dahlinrobert-lgtm/Skog/pull/1854) merged at `d30f2091ded00096abe441dfff8ab278fabb2042` (PR head `3be311e3ae3a3e11c78af682687bf80e45648060`). [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50513025191) job logs verified: Linux 491/491 (155861310025), Windows 145/145 across 12 targeted suites (155861309810, 12 new tests); UI 50513025133 and snapshot 50513025146 successful. Exact main bytes independently fetched and hashed: launcher 16495 bytes SHA-256 `c242ef004acb4962a5ae5b7834c02bcc21e8a17d997514fd4fb07a33c92e02f0`; challenge observer 9254 bytes `e315121cf04f41f6f7162f715094ea5c2b99cad7fd347d8ff4b2d44e7a098f88`; numeric status contract 2868 bytes `a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b`. Both dependency pins match merged launcher. Inert local isolated Python -I -S -B exit 2, confirmation_required, attempts upper bound 0, approval_consumed=false, diagnostic null, scheme not_applicable. No live factory invoked; no owner custody inspected, approval created or run command furnished.

**Owner proposal / recommended candidate architecture:** If repeated height raster access is needed, prefer a bounded official bulk acquisition followed by a private, version-preserving OneDrive original archive and verified fixed-local working copy; subsequent analysis reads our copy instead of supplier per-AOI requests. [Skogsstyrelsen FTP/FTPS information, updated 2026-11-10](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) rechecked via public documentation search: tree-height raster from laserdata skog (2018 onward) listed for download; earlier NH 2009–2016 subject to geodatasamverkan participation. Public FTPS instructions exist separately from REST account instructions; do not copy credentials into source, logs or manifest, assume they apply across services or use restricted NH access. No FTP connection/login/listing or download performed. Product listed is not evidence that historic raster versions are downloadable, nor that point-in-time reference labels exist. Before separately authorized FTPS listing/acquisition: confirm rights for intended storage, processing and commercial use; confirm product, geographic/time scope, archive/file layout, version availability and scan-date provenance, size, transfer/request limits, available private OneDrive and local disk capacity; no full-country pull by default and no blind recursive downloads. Prefer small approved geographic sample if supported; inventory first. Stage downloads outside sync folder, verify size and transfer integrity, SHA-256 and provider checksum where available, bounded format/schema and CRS QA; preserve originals and distinct versions, then separately authorize private OneDrive copy; verify copied bytes, sync completion and access scope; refuse online-only/recall-required files for local analysis and do not auto-hydrate or overwrite older baselines. Manifest proposed: source/product/generation, artifact identifier and SHA-256, retrieval UTC, separately recorded acquisition date provenance, coverage/CRS/resolution, bytes, rights evidence, validation state; no private paths, credentials or sensitive file inventory in public GitHub. Missing/partial delivery never replaces baseline. No actual storage, sync, data, model, customer or publication changes; OneDrive capacity and delivery packaging unverified, no claimed entitlement. Azure serving not authorized by this proposal.

**Next authorization held:** one credential-free scheme-only GET to the established exact first-root endpoint from private Windows without employer VPN/proxy, verified direct pinned Python 3.12 with isolated flags; three immutable GitHub source fetches bound to above merged bytes; on HTTP 401 only allow finite WWW-Authenticate scheme classification, no raw header/realm, body, credentials, retry, redirect, second root, raster or token service. Separate new consent required; earlier two intents remain consumed. After recording fresh approval and scope, prepare owner runbook command with distinct custody and create-only approval, then review sanitized receipt. If Basic observed, separately consider authenticated metadata gate; if ambiguous/unknown stop. Bulk route may reduce or remove need for repeated REST raster requests; separately plan offline bounded FTPS inventory contract without actual access and review permissions/capacity before requesting listing authorization. Actual independent labels 0/0, fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. No model evaluation authorized.

## 2026-12-19 – Authorized credential-free challenge owner runbook

[#1856](https://github.com/dahlinrobert-lgtm/Skog/pull/1856) verified merged at `3d78b22a6aff8ba82ca4261b547cb16205b4e6ee`. Owner explicitly approved in conversation 2026-12-19 one private Windows run without employer VPN/proxy, verified direct Python 3.12, three pinned GitHub code fetches and at most one GET to identify the tree-height service authentication scheme, no credentials, raster, redirect or repeat. Consent covers only the distinct scheme-only intent `laser-first-root-auth-challenge-owner-20261219-v1`; previous intents remain consumed. No authenticated request, second root, body read, raw challenge export, FTP listing/download, OneDrive or Azure change authorized. Actual scheme unverified; independent labels 0/0 and all previous holds unchanged. Three source files re-read from immutable `d30f2091ded00096abe441dfff8ab278fabb2042` and current main, exact bytes and SHA-256 3/3 again; isolated inert CLI exit 2, no attempts, approval_consumed=false, challenge not_applicable. Actual parser accepted equivalent fresh 15-minute synthetic approval record (893 bytes) in temporary custody without marker or dispatch. Reviewed [new PowerShell block](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#authorized-scheme-only-owner-command) only: fixed registry candidates, interpreter pin, safe fixed drive/ancestor checks, fresh separate empty custody, three immutable GitHub source fetches without redirect, exact byte/hash rechecks, inert preflight, create-only 15-minute approval and one bounded invocation, fixed safe output. Static PowerShell review only on Linux, PowerShell unavailable here; this is not Windows end-to-end execution evidence. No live service or credential used. Owner merges this docs PR, copies only the new scheme-only block and runs it once from private Windows; returns only sanitized JSON/exit code or STOP stage, no retry or deletion even if preflight stops. HTTP 200 remains blocked and unvalidated; attempt upper bound not measured wire count. Next: review owner-reported receipt and record actual scheme observation if any. If Basic observed, separately review authenticated metadata gate; if ambiguous/unknown, stop. Separately prepare offline bounded FTPS inventory contract for potential OneDrive archive without live connection, listing/download or storage changes.

## 2026-12-19 – Owner observed Basic; offline FTPS inventory contract staged

[#1857](https://github.com/dahlinrobert-lgtm/Skog/pull/1857) verified merged at `24d9572c08f138a0c1fff7d6e7ff8f576d8768ee`; #1856 merged as previously recorded. Owner supplied local transcript of authorized challenge-only run: code and inert preflight verified per transcript, HTTP 401/client_error and `challenge_scheme_observed=basic`, approval_consumed=true, request_attempts_upper_bound=1, exit 2, all authority/reference/schema/authentication_verified flags false. Canonical numeric diagnostic revalidated with pinned status contract locally; no independent packet capture, server attestation, actual credential validity or root schema evidence. Intent `laser-first-root-auth-challenge-owner-20261219-v1` is reported consumed; both previous intents remain consumed. Do not retry/reset. No raw challenge header, account identifiers, private paths or transcript published. Basic observation supports pursuing Basic specifically at fixed first root, not an authenticated connection or FTP credential equivalence. Prior owner consent was credential-free only.

New [offline FTPS inventory contract](../scripts/sentinel_reference_laser_ftps_inventory_contract.py) and [tests](../tests/test_sentinel_reference_laser_ftps_inventory_contract.py): pure artificial JSON MLSD-like fixture only; no FTP client, real transport, actual directory, credential prompt, live listing or file operations. Strict complete fixture, unique JSON keys, exact row shape, cap 64 KiB/256 entries, conservative ASCII single names with no traversal/Windows reserved names or casefold collisions, explicit file/dir only, bounded decimal sizes (1 TiB/file and 16 TiB total synthetic arithmetic ceilings, not approved transfer budgets), validated optional whole-second modify timestamp (not scan/acquisition date), unknown facts/type/noncanonical names fail closed. No directory recursion. Aggregate-only synthetic count, declared byte sum/largest, suffix categories (not content evidence), modify presence; any invalid/truncated fixture suppresses all partial aggregates. Empty fixture is not actual absence. Inert CLI exit 2, flags false and zero source requests/downloads/storage writes. Real server MLSD support/format, fractional timestamps, non-ASCII names, extra facts, product path, listing completeness, geographic/time scope, historical coverage and total data volume all unverified; contract deliberately fails closed on unsupported input. Local isolated Python 3.12.16 tests 12/12 OK; CI floor 503 and Windows targeted additional 12 staged, pending. No code change to previously pinned authentication/activation modules. No actual provider API/FTPS requests, credentials, raster, OneDrive, Azure, original data or model evaluation.

Next: (1) after CI, offline rehearse separately scoped authenticated first-root status-only gate using existing Basic seam, new intent/approval separate from all consumed intents, no raw real credentials in chat/args/env/files/parent pipe or serialization; design worker-local masked interactive prompt (Windows console/fallback behavior still unverified), bounded human input phase separate from network deadline, consume once before potential request, exact pins/TLS/host/path, bounded sanitized numeric response only, no body/redirect/retry/second root. Explicit new consent and account/rights review before any real run; a 200 status alone remains unvalidated. (2) Separately plan minimal fixed FTPS directory inventory with explicit TLS verification and protected data channel, no downgrade, bounded directory/row/byte/time/control-operation budgets, no RETR, no crawl, no case/path guessing, no credentials persisted; confirm official root/packaging guidance and test only fake transport until specific listing authorization. If no authoritative root available, stop rather than guess. Select only later separately authorized geographic/date/size download, capacity and rights before potential original archive to private OneDrive and verified local copy. No full-country pull by default and no assumption current raster is historical. All existing scope, source rights, custody, F03/F04/Norrbotten/Satmosaik holds and actual independent labels 0/0 unchanged.

## 2026-12-19 – Authenticated two-phase gate synthetic rehearsal staged

[#1860](https://github.com/dahlinrobert-lgtm/Skog/pull/1860) verified merged at `43fb46e77de9d592766c612f92b14a3efa07b830`; [hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50514764369) job logs: Linux 503/503 (155866675045), Windows 157/157 over 13 suites (155866675304), UI 50514764374 and snapshot 50514764366 success. Owner-reported 401/Basic scheme observation remains the evidence; actual credentials, account access, root schema/history not verified; three previous intents consumed per recorded owner receipts, no retry/reset.

New [synthetic authenticated two-phase gate](../scripts/sentinel_reference_laser_first_root_authenticated_gate_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_authenticated_gate_rehearsal.py): unique synthetic intent and fixed exact status-only Basic scope, four existing SHA-256 dependency pins checked before dispatch and in child, temporary synthetic approval with exact scope/nonce/digest and create-only fsynced consumed marker, worker rechecks approval/marker before and after phase permission. Spawned worker generates random artificial secret locally, no real prompt, no caller-supplied credentials/path/factory, no secret passed through IPC, environment, arguments, or custody. Private artificial credential and encoded copy can exist in child memory until exit; no guaranteed secure zeroization. Parent/child exchange bounded strict JSON with nonce/approval digest/intent and exact ready/permit/result phases; independent bounded simulated input and request phases, conservative attempt upper bound 0 before permit and 1 afterward, timeout kill/join and no second worker. Child only fixed fake connection using existing Basic seam, fixed host/path/TLS checks and canonical numeric status; 200 still blocked/unvalidated, 302 not followed. No output of raw headers or secret; strict canonical receipt with all authorization/reference flags false. This is trusted synthetic temporary custody, not OS sandbox, cryptographic attestation, live owner approval, expiry, hostile filesystem protection or actual Windows console test. Default CLI inert including arbitrary args. Local isolated Python 3.12.16 tests 12/12 OK including actual spawn, fake 401/200/302, cancel, replay, pin/scope/receipt mutation, separate stalled input/network phases and bounded cleanup. CI floor 515 and Windows additional 12 staged, pending. No changes to prior pinned modules. No access to real supplier, credentials, actual owner custody, FTP, original raster, OneDrive, Azure, model evaluation or publication.

Next after hosted CI: implement/rehearse Windows interactive input feasibility in separate inert owner candidate, with local-only masked console source and no echo fallback, prompt cancellation and timed parent supervision; specifically verify child console access instead of assuming spawn inherits viable getpass streams. Bind actual runtime, exact source pins, fresh expiring distinct owner approval and exclusive marker in fixed private custody, preserve separate input/network deadlines and numeric-only receipt. Real credential input/HTTPS activation remains held for explicit new approval after review; no username/password requested in chat. Independently prepare bounded fake FTPS transport/listing adapter on top of merged fixture contract; confirm actual directory and rights via documented source before real listing, no guessed paths, no RETR or storage writes. OneDrive archive remains a proposed design only. Actual independent labels 0/0 and all existing scope, source rights, custody, F03/F04/Norrbotten/Satmosaik holds unchanged.

## 2026-12-19 – Windows masked console feasibility candidate staged

[#1862](https://github.com/dahlinrobert-lgtm/Skog/pull/1862) verified merged at `4118d9100a0f3c976e14d9fa2a3e80d4b081feb9`. [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50515464838) job logs verified Linux 515/515 (155868831739), Windows 169/169 across 14 targeted suites (155868831509), UI 50515464847 and snapshot 50515464831 successful. All prior intents still consumed. Owner-reported Basic/401 observation only; real account access not verified.

New [Windows masked console feasibility candidate](../scripts/sentinel_reference_laser_windows_console_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_windows_console_rehearsal.py): staged private explicit CONIN$/CONOUT$ Win32 adapter using CreateFileW, GetConsoleMode, GetNumberOfConsoleInputEvents, WaitForSingleObject, ReadConsoleInputW and fixed WriteConsoleW prompts. Microsoft [GetConsoleMode](https://learn.microsoft.com/en-us/windows/console/getconsolemode) documents echo/line modes affect ReadFile/ReadConsole, not low-level input events; [ReadConsoleInput](https://learn.microsoft.com/en-us/windows/console/readconsoleinput) reads/removes input records. No console mode edits or echo fallback, no redirected stdin/getpass reliance, no queue flush; refuses missing handles, pending input and VT input mode. Native adapter unreachable from CLI or synthetic supervisor. Fixed public dummy phrase SKOG-TEST-42 only, not a credential; bounded input/event count, ASCII keydown, reject repeated/unsupported input, fixed prompt/newline only, cancel/backspace, no typed characters or length returned, mutable buffer best-effort wiped (Python/OS copies not guaranteed erased). Spawned synthetic worker uses fixed fake console only, bounded nonce-bound strict JSON, timeout kill/join; all authority and actual-console flags false, zero network/source access. No real console API was invoked in local tests; same-console access, competing-reader behavior, actual mask/no echo and Ctrl-C/Windows terminal cancellation still unverified; adapter not a sandbox or attestation. 12/12 local isolated Python 3.12.16 tests including ABI size/offset, normalized key events, fixed writes, cancellation, budgets, actual spawn, forged receipt, timeout/cleanup. CI floor 527 and Windows additional 12 staged, pending. No changes to prior pinned code, no real prompt, approval, provider/FTP request, account credentials, source data, storage, model or publication.

Next after hosted CI: prepare distinct inert private Windows console-only feasibility launcher with exact runtime/source pins, separate expiring approval/create-only marker, explicitly bounded child console test using known public dummy phrase only, no network/credential code/real credentials. Require separate explicit owner authorization before real local test. Verify visible output/no echo, console availability, cancellation and parent cleanup with no mode changes; if unavailable, stop and reassess design, no fallback to echoed input or real secrets. Only after acceptable evidence design actual authenticated gate, with account/rights review and separate consent; do not infer credential validity from dummy test. Independently rehearse bounded fake FTPS transport/listing adapter on merged fixture contract, no real listing until fixed authorized directory and rights confirmed; OneDrive private archive remains proposed. Actual independent labels 0/0 and all previous source rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

## 2026-12-19 – Console-only dummy owner candidate staged; approval held

[#1865](https://github.com/dahlinrobert-lgtm/Skog/pull/1865) verified merged at `e1f032716d003a1ff385cffa839f91e62017367a`. [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50529197567) job logs: Linux 527/527 (155911604166), Windows 181/181 across 15 targeted suites (155911604428), UI 50529197593 and snapshot 50529197651 success. All three prior provider intents remain consumed; Basic/401 owner observation only, no account validity or actual source/history evidence.

New [console-only owner candidate](../scripts/sentinel_reference_laser_windows_console_owner_candidate.py) and [tests](../tests/test_sentinel_reference_laser_windows_console_owner_candidate.py): distinct local intent `laser-local-console-dummy-owner-20261219-v1`, fixed private Windows staging/custody separate from provider gates, verified direct Python 3.12 digest and isolated flags, exact self/dependency bytes and source-origin checks before import, LF checkout attributes for two files. Launcher 17572 bytes SHA-256 `23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1`; unchanged console adapter 12830 bytes `9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b`. Strict fresh expiring approval binds public phrase, zero network/credentials, max one worker and 60 s, exact pins; exclusive durable consumed marker before potential worker. Child rechecks approval/marker and pinned layout, checks bounded GetConsoleProcessList includes parent and itself (Microsoft [API documentation](https://learn.microsoft.com/en-us/windows/console/getconsoleprocesslist)); no PID output, no exclusive-access claim. Only then private low-level console adapter may read public dummy phrase SKOG-TEST-42. No console mode edits or echo fallback, no credential/transport module, no supplier/network requests. Parent bounds child lifetime and validates nonce/digest/finite reason/boolean receipt; same_console_observed and dummy_phrase_matched indicate bounded worker observation, visual_no_echo_verified and actual-console/credential/reference/authority flags stay false; user must separately report visual behavior, not typed input. Default CLI inert, fresh consent not yet recorded, no real approval or owner-run command issued. Local isolated Python 3.12.16: 12/12 synthetic tests (inert CLI, pins, scope/expiry, old intent/marker replay, fsync failure, shared-console requirement, fake phrase/cancel/mismatch, forged receipt, bounded spawned fake worker); no actual native console call or private host test. Hosted CI floor 539 and extra 12 Windows tests staged, pending. Process/console failure remains possible; local trusted custody not OS sandbox, exclusive keyboard access or attestation. No changes to prior activation files, data, FTP, OneDrive, Azure, model or publication.

Next: validate hosted CI and immutable final code pins; request fresh explicit owner consent for only one console-only test from private Windows with verified Python 3.12, two pin-bound GitHub code fetches, no provider calls, known public dummy phrase only, no credentials or retry. Then publish reviewed runbook; owner reports sanitized result and whether typed phrase was visible (do not enter real credentials). If console not shared, pending input, cancellation or timeout, stop without retry; assess actual terminal behavior before any separate credential-input/HTTPS gate. Independently plan fake FTPS transport/listing adapter on merged synthetic census, and verify authoritative product directory rights before any separately approved live listing; OneDrive private archive remains proposed. Actual independent labels 0/0 and all previous source rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

## 2026-12-19 – Console-only owner pins and CI verified; consent held

[#1869](https://github.com/dahlinrobert-lgtm/Skog/pull/1869) verified merged at `c199584b60e38a6dc4d450fb74a141449598fe1f` (PR head `a289b4bcc7e843887bd5917230ba67f7238dc51a`). [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50530203237) logs: Linux 539/539 (155914763517), Windows 193/193 across 16 targeted suites (155914764031), UI 50530203254 and snapshot 50530203204 success. Exact two files re-read from immutable merge commit: `sentinel_reference_laser_windows_console_owner_candidate.py` 17572 bytes SHA-256 `23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1`; `sentinel_reference_laser_windows_console_rehearsal.py` 12830 bytes SHA-256 `9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b`. Both match previous evidence, dependency pin exact; isolated Python -I -S -B inert CLI returns exit 2, confirmation_required, approval_consumed=false, console_worker_attempts_upper_bound=0, network_requests=0, all observation/authority flags false. No actual Windows console operation executed here; no approval created or run command issued.

**Consent held:** proposed single local console-only attempt on owner's private Windows computer with verified direct Python 3.12, two immutable GitHub code fetches (separate from zero provider/network requests during diagnostic), known public phrase SKOG-TEST-42 only, no account/password/token, no Skogsstyrelsen REST/FTP or other source connection, no raster, no mode changes, no retry. Distinct intent `laser-local-console-dummy-owner-20261219-v1`, fixed local staging and new separate custody, strict fresh expiring owner approval bound to exact pins, create-only durable marker, one supervised child max 60 seconds. Pending exact owner consent; previous provider approvals remain consumed and unchanged. After consent is recorded, publish reviewed owner PowerShell command, separately validate synthetic record and static review, run once, return fixed JSON/exit or STOP (no private paths, typed input, real credential or screenshot necessary), and owner reports whether characters visibly echoed; no retry on mismatch/cancel/timeout/preflight stop. Actual console/no-echo behavior and account validity remain unverified; dummy match cannot imply secure real credential handling or source access. No real request, original file, storage/OneDrive/Azure/model/publication action. All existing scope/rights/F03/F04/Norrbotten/Satmosaik holds and independent labels 0/0 unchanged. FTPS bounded offline transport adapter remains parallel work, no actual listing/download.


## 2026-12-19 – Local console dummy-only owner consent recorded

Owner explicitly approved exactly one local attempt on the private Windows PC, verified Python 3.12, two pin-bound GitHub code fetches, public fixture SKOG-TEST-42 only, no real credentials, Skogsstyrelsen calls, raster, or repeat. Supersedes only the consent hold in #1872 for intent `laser-local-console-dummy-owner-20261219-v1`; prior provider gates remain consumed/unchanged. Candidate from #1869 immutable commit `c199584b60e38a6dc4d450fb74a141449598fe1f`, exact same bytes read from main; entry 17,572 bytes SHA-256 `23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1`, dependency 12,830 bytes SHA-256 `9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b`. Prior CI #1869/#1872 evidence: 539 Linux and 193 Windows synthetic cases, green; no actual owner console observation. Fresh inert execution locally returned exit 2, confirmation_required, zero workers, zero network, approval unconsumed, verification flags false. Synthetic equivalent approval record accepted by exact pinned Python parser; four altered scope fields individually rejected, no consumption marker created. PowerShell reviewed statically against exact launcher contract, not executed or parsed by PowerShell in this environment.

Next: merge this documentation PR, owner runs [the new local dummy command](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#authorized-local-console-only-dummy-command) exactly once in ordinary interactive PowerShell on private Windows (no IDE/CI or redirected input). Owner waits for the synthetic prompt, types only public fixture once and presses Enter; report bounded JSON/exit or STOP and separately visible echo yes/no/unclear (distinguish the printed prompt from typed characters). Never retry, remove custody or enter real credentials. Exit 2 and status blocked deliberately remain even for matched dummy; actual no-echo and console feasibility pending owner evidence. No source calls, provider auth, FTPS operation, raster, OneDrive/Azure changes or model evaluation authorized; independent labels remain 0/0. Next engineering after returned observation: classify result and reconcile console constraints; separate synthetic FTPS transport work can continue without live calls.


## 2026-12-19 – Consumed dummy-console owner stop; offline preflight reason contract

[#1872](https://github.com/dahlinrobert-lgtm/Skog/pull/1872) and [#1874](https://github.com/dahlinrobert-lgtm/Skog/pull/1874) merged; #1874 merge `13b544b9d1a3d4b7c1b757056c229031cc1528e9` verified. Owner supplied bounded Windows result after code/inert preflight: exit 2, blocked, console_input_not_clean, approval_consumed=true, console_worker_attempts_upper_bound=1, same_console_observed=true, dummy_phrase_matched=false, network_requests=0; all actual/authority/visual verification flags false. This is owner-reported observation, not independent host execution. No synthetic prompt visible in supplied transcript and no separate typed-echo observation; no successful phrase input established. No local paths, raw transcript, or other private data published. Intent `laser-local-console-dummy-owner-20261219-v1` consumed; do not retry, reset or remove custody.

Exact pinned console implementation short-circuits on VT-input mode (0x0200), failed pending-count query, or nonzero count. Owner receipt cannot distinguish these three, so neither pending key-up events nor any specific terminal setting is established. New separate `scripts/sentinel_reference_laser_console_preflight_contract.py` models the reason split purely with synthetic typed observations and validates the bounded owner stop as unresolved; no Win32 adapter, keyboard/queue read, flush, mode change, secret input, network, or activation. Empty synthetic queue does not authorize prompt or retry; no counts/mode bits/records emitted. Original pinned launcher/dependency unchanged. Fourteen new unittest cases pass locally including malformed/contradictory observations, count bounds, exact short-circuit order, receipt mutations and all false authority flags; actual supplied sanitized receipt classified unresolved; inert CLI exit 2. Hosted Linux discovery minimum 553 and Windows additional exact 14-case suite (expected aggregate 207) staged, not yet observed.

Next after CI: review a distinct read-only console mode/pending-count diagnostic design without reading/removing records, changing mode, prompting or entering credentials; separate owner consent and immutable reviewed candidate required before actual local diagnostic. No replay of consumed intent or real credentials. Independent synthetic FTPS transport/listing adapter remains separate next work; no real listing/download or OneDrive upload. Independent labels 0/0 and all existing provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds unchanged.


## 2026-12-19 – Read-only console metadata binding rehearsal staged

[#1875](https://github.com/dahlinrobert-lgtm/Skog/pull/1875) merged at `9867b4e5c551403eda087cb190759b019c5b2912`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50531871331) success, Linux 553 tests (155919981504), Windows 207 (155919981938) with exact 14 new reason cases; UI and snapshot workflows success. The previous owner console stop remains ambiguous and the dummy intent remains consumed; no replay.

New `scripts/sentinel_reference_laser_console_metadata_rehearsal.py` rehearses four typed Win32 calls on **injected fabricated API only**: fixed CONIN$/CONOUT$ read-access open, GetConsoleMode, GetNumberOfConsoleInputEvents, CloseHandle; no DLL loader, real OS adapter invocation, arbitrary paths, raw queue record read, flush, mode changes, prompt, credentials, or network. Uses exact 32-bit DWORD/BOOL and pointer-sized handle signatures; both modes must be available, input VT stops before count, failed count or nonempty queue distinguished, only sanitized reason contract returned. Acquired handles closed reverse order, even after exceptions; cleanup failure overrides classification. Empty queue never authorizes input or retry. Direct isolated CLI is inert with or without arguments (exit 2). Not a real diagnostic or evidence of Windows runtime ABI/behavior; fabricated call signatures are staged for review, not live-tested. Existing pinned owner files unchanged.

Twenty new tests pass locally on Python 3.12: signature/call/access order, VT short-circuit, output mode distinct, failed/dirty/empty count, malformed BOOL, invalid/duplicate handles, exception/cleanup precedence, no forbidden API access, CLI inert. Hosted Linux minimum 573 and Windows additional exact 20 cases (expected 227) staged. Next: verify CI, review a separate immutable Windows metadata-only activation candidate and bounded one-shot approval/cleanup; no actual owner run until separately explicit consent. Real credential/no-echo gate remains held; independent synthetic FTPS listing adapter and private archive planning remain next separate work with no actual login, listing, download, cloud writes or data exposure. All prior provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds and labels 0/0 unchanged.


## 2026-12-19 – Distinct console metadata-only owner candidate staged; consent held

[#1877](https://github.com/dahlinrobert-lgtm/Skog/pull/1877) merged at `e74f804cf9c353322b1d9b3d76472abead5328fb`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50532505494) success, Linux 573 tests (155921971894), Windows 227 (155921972330); UI and snapshot workflows success. The prior dummy owner intent remains consumed; no replay.

New independent `scripts/sentinel_reference_laser_console_metadata_owner_candidate.py` (SHA-256 `79f9a1af347323e18b9c09f1aec085c5af502ab444c99cc039e4dcdfc20e4f76`) stages a distinct intent `laser-local-console-metadata-owner-20261219-v1`, separate fixed local custody/staging, direct verified Python 3.12 pin, two exact source dependency pins (metadata rehearsal `22bf4cc415439aed4d95cb5ce98d8c85dda416735c36b1c8815e032d82059bb6`, reason contract `dfee4ea65ee08dbefb033afb7b7347d1334522d3a14127692bc55b8c300db94e`); LF attributes added to preserve bytes. Default CLI and unrecognized arguments inert, exit 2. Exact separately expiring JSON approval and SHA-bound exclusive durable consumption marker required, one spawned worker max 20 seconds plus cleanup; no existing custody modification, no approval issued. Parent/worker verify fixed-drive paths, bytes, namespace origins and approval; reject replay/tampering, bound IPC and cleanup. Only the consumed worker may use same-console check and system32-only kernel32 metadata binding: fixed read-access devices, GetConsoleMode, GetNumberOfConsoleInputEvents and CloseHandle. Sanitized metadata reason only, no raw mode/count/records/PIDs, input prompt, phrase, credentials, queue reading/removal, mode changes, provider/network or raster. Empty queue maps to queue_empty_observed, not proof of safe secret input or authorization. All actual/authority flags stay false even on a clean result.

Twenty new tests pass locally on Python 3.12 including exact dependency pins, old intent rejection, expiry/scope, marker durability/replay/mismatch, mocked loader binding (no real DLL), reason/receipt forgery, deadline/no-retry, inert CLI and spawned synthetic worker. Hosted Linux minimum 593 and Windows additional exact 20 cases (expected 247) staged, not yet observed. Actual Windows metadata API path and runtime/cleanup behavior not exercised; no live owner command provided. Next after CI: independently verify immutable launcher and both dependency pins, review exact bounded owner runbook, ask for **separate explicit owner consent** for metadata-only one-shot before any local execution. No use of former consent. Independently proceed with synthetic FTPS transport/listing adapter and private archive planning without actual login/listing/download/cloud writes. All prior provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds and labels 0/0 unchanged.


## 2026-12-19 – Metadata owner pins verified; synthetic FTPS transport staged

[#1879](https://github.com/dahlinrobert-lgtm/Skog/pull/1879) merged at `56ee9a37722f4282f93f094a5d8dd11bfe21090d`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50533380152) success, Linux 593/593 (155924709374), Windows 247/247 (155924709129), UI and snapshot workflows success. Three exact files read from immutable merge, fresh byte hashes verified: metadata owner candidate 18540 bytes `79f9a1af347323e18b9c09f1aec085c5af502ab444c99cc039e4dcdfc20e4f76`; metadata rehearsal 4087 bytes `22bf4cc415439aed4d95cb5ce98d8c85dda416735c36b1c8815e032d82059bb6`; preflight contract 3514 bytes `dfee4ea65ee08dbefb033afb7b7347d1334522d3a14127692bc55b8c300db94e`. Isolated CLI exit 2 confirmation_required, zero attempts/network/queue or mode changes, all actual/authority flags false. The pinned parser accepted a fresh equivalent 15-minute synthetic approval (828 bytes) in temporary custody without marker or dispatch. Actual Windows path, metadata/cleanup and visible/no-echo remain unverified.

**Consent held** for exactly one read-only metadata-only test on owner's private Windows, verified direct pinned Python 3.12 isolated, three immutable GitHub source fetches bound to the above pins, separate custody and intent `laser-local-console-metadata-owner-20261219-v1`, fixed safe local staging, create-only 15-minute approval and one bounded worker max 20 seconds plus cleanup. No keyboard prompt/typing, account or credential, raw queue read/removed, mode changes, provider/network requests during diagnostic, raster, repeat or deletion of previous state. No previous intent reactivation. Scope and candidate reviewed; concrete PowerShell block is not yet issued and must be prepared/checked after fresh explicit consent, with exact pin/byte/inert checks and sanitized JSON/exit or STOP only. A clean reason is not authorization or proof of secure input. No actual local diagnostic performed here.

Independent new `scripts/sentinel_reference_laser_ftps_transport_rehearsal.py` exercises a finite artificial explicit FTPS transcript against the existing inventory contract. Fixed 11 phases (greeting, TLS acceptance, synthetic control peer verdict, fixture authentication, PBSZ zero, protected data, one inventory start, synthetic data peer verdict, bounded artificial JSON chunks, positive completion, clean close); exact typed phase/status and monotonic synthetic 10-second budget, max 16 chunks/64 KiB, existing 256-entry and declared-size bounds. No live host, path, callable, FTP client, socket, certificate or login; no RETR/crawl/retry; simulated TLS verdict not real peer verification, JSON is not MLSD wire format, timestamps not actual elapsed time. Invalid/incomplete/reordered transcript, TLS/protection failure, malformed data or close failure suppresses all aggregates. Inert CLI exit 2, all real source/download/storage/authority flags false. Twenty-one Python 3.12 local tests passed; Linux CI floor 614 and Windows additional exact 21 tests (expected 268) staged, not yet observed.

Next after CI: if separate metadata-only consent given, publish pinned runbook for local owner one-shot; independently design fake stream/MLSD parser and private archive manifest/capacity plan, establish official fixed directory, scope and rights before any separately approved live listing. No actual API/FTPS requests, credentials, raster, source bytes, storage or model evaluation. All previous provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds and labels 0/0 unchanged.


## 2026-12-19 – Authorized local console metadata-only owner command

[#1881](https://github.com/dahlinrobert-lgtm/Skog/pull/1881) merged at `040dbcace7386ae062153cbe5be5c22a46566507`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534127906) success, Linux 614/614 (155927039619), Windows 268/268 (155927039251), UI and snapshot workflows success. Owner explicitly approved in conversation exactly one local read-only console metadata test on private Windows, verified direct Python 3.12 and three pin-bound GitHub code fetches, no keyboard input during diagnostic, console changes, credentials, provider calls, raster or repeat. Supersedes only consent hold for `laser-local-console-metadata-owner-20261219-v1`; prior provider and dummy intents remain consumed/unchanged.

Three source files re-read from immutable #1879 merge `56ee9a37722f4282f93f094a5d8dd11bfe21090d`, hashes and byte lengths verified again 3/3 as recorded above. Isolated inert CLI exit 2 confirmation_required, zero workers/network/queue read or removal/mode changes; all flags false. The actual pinned parser accepted a fresh equivalent 15-minute synthetic approval derived from command scope (828 bytes) in temporary custody without marker or dispatch. Static PowerShell review verified three exact pins/sizes, fixed source commit, no Read-Host or old intent, fixed registry Python pin, separate new-only custody, fixed safe paths, three no-redirect code fetches, inert preflight, exact bounded JSON schema and zero/false flags, create-only durable 15-minute approval, one bounded invocation, sanitized receipt only or STOP. PowerShell unavailable in this environment; not parsed or executed by PowerShell, not actual Windows metadata evidence.

Next: merge this documentation PR then owner copies only [the new metadata-only command](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#authorized-local-console-metadata-only-command) into ordinary interactive PowerShell on private Windows once. After starting the block **do not type anything**; no test phrase, no login, no retry/remove/reset even if preflight stops. Return only sanitized JSON/exit code or STOP stage. Exit 2 and status blocked deliberate even for queue_empty_observed; no proof of masked input or real credential handling. Source requests, FTPS listing/download, raster, OneDrive/Azure writes, model/publication remain unauthorized; labels 0/0. Next engineering: classify owner receipt, then separately review any future dummy/credential feasibility steps; independently continue synthetic stream/MLSD parser and private archive planning. No actual local diagnostic or external provider traffic performed by this PR.


## 2026-12-19 – Consumed metadata owner observation; synthetic MLSD-wire census staged

[#1881](https://github.com/dahlinrobert-lgtm/Skog/pull/1881) and [#1885](https://github.com/dahlinrobert-lgtm/Skog/pull/1885) merged; #1885 immutable merge `7fa22501c7afaf4df12d3e88229e853e3d66a297` verified. Owner supplied bounded Windows result after code/inert check: exit 2, blocked, queue_has_pending_events, approval_consumed=true, console_worker_attempts_upper_bound=1, same_console_observed=true, network_requests=0, queue_records_read=0, queue_records_removed=0, console_mode_changes=0, all prompt/retry/actual/authority flags false. The supplied sanitized JSON exactly matches the pinned metadata candidate report shape/types/values; owner-reported observation, not independent host execution. No private paths/transcript published. This establishes that nonzero pending events were observed in this distinct run, not which events, their count, origin, or the cause of the earlier ambiguous dummy stop. Both local console intents consumed; no replay/reset/remove. No masked input or real secret capability established. Do not flush, drain, peek record contents, change modes or automatically retry. Future input route requires separate security/design review and fresh authorization; a separately approved official bulk route may reduce dependency on custom console authentication.

New `scripts/sentinel_reference_laser_ftps_mlsd_rehearsal.py` and tests implement a restricted synthetic MLSD-style wire subset over the existing finite artificial transport transcript. Shared internal transport validation factored without changing original public JSON fixture behavior; successful terminal transfer and clean close required before parsing. Bounded 16 chunks/64 KiB, 256 lines, 512 bytes/line, strict CRLF and printable ASCII, one separating space, semicolon facts, case-insensitive keys with duplicate rejection, explicit file/dir only, conservative existing name/size/modify contract and casefold collision checks. Unknown facts, cdir/pdir, fractional timestamps, non-ASCII, empty wire payload, incomplete lines and malformed/oversize input fail closed rather than silently normalize or infer absence. Aggregate only; no path/name publication, no partial counts on failure. No actual MLSD compatibility, certificate, directory, source presence or historical coverage established. No FTP client/network/read/write operation; CLI inert exit 2.

Local isolated Python 3.12: 55/55 tests passed across 12 existing inventory, 21 existing transport and 22 new wire tests. Workflow Linux minimum 636 and Windows additional exact 22 (expected 290) staged; hosted CI not yet observed. Next: verify CI, build synthetic private archive manifest and capacity/transfer envelope (original preservation, SHA-256, no overwrite/hydration, date provenance, explicit sample scope); verify provider directory and rights via documentary route before any distinct live listing consent. Reassess safe input with no replay, no automatic console changes; separate approval before any actual diagnostic or authentication. No real service calls/login/listing/download/raster/OneDrive/Azure writes/model/publication. Independent labels 0/0 and all existing scope, rights, custody, F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Synthetic private archive manifest and capacity envelope staged

[#1887](https://github.com/dahlinrobert-lgtm/Skog/pull/1887) verified merged at `d42b924b8a4466be93e6ad747e1972d16d680d42`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541104234) success, Linux 636/636 (155948937360), Windows 290/290 (155948937026), UI and snapshot workflows success. The previous console observations and consumed intents are unchanged; no replay.

New `scripts/sentinel_reference_laser_private_archive_contract.py` stages a pure artificial sample manifest/capacity planner for future private OneDrive original archive. Exact shape, fixture-only sample scope, max 32 proposed files/256 prior rows, synthetic generation identifier, explicit complete prior fixture, create-only generation (reject any existing generation), conservative filenames and casefold collision checks, bounded declared bytes/transfer budget, explicit SHA-256, retrieval UTC and separate remote modification UTC. Unknown scan date stays null/unverified; no inferred historical coverage or licensing/source authority. Future live prior completeness, rights, capacity, sync and source identity require independent evidence; synthetic input flags are not such evidence.

Capacity envelope conservatively requires 3x declared original bytes of local free space (staging, locally available synced original, separate working copy) plus explicit local reserve and 1x declared bytes cloud free plus cloud reserve, independent transfer cap; no dedup savings, extraction, raster working-set or storage service overhead measured. This is a proposed synthetic planning decision, not a measured OneDrive quota or authorized transfer limit. Separate bounded synthetic copy verification compares exact byte lengths and SHA-256 across three artificial byte copies, requires explicit locally available/sync-complete fixture observations, no hydration or overwrite; any error suppresses all plan/manifest output. Canonical synthetic manifest digest binds scope, generation, rows and provenance; no raw names or artifacts in output. No path, filesystem, network or storage access, no credentials. Direct CLI inert exit 2, actual/authority flags stay false.

Thirty new unittest cases pass locally on Python 3.12 covering capacity boundaries and invalid types, sample scope, incomplete prior, generation collision, names/digests/dates, unavailable copies, sync/integrity errors, manifest stability and late failure suppression. Hosted Linux minimum 666 and Windows additional exact 30 (expected 320) staged, not yet observed. Next: verify CI, bind the synthetic listing/selection receipt to exact proposed manifest and review official product/directory/rights and actual local/cloud capacity via separate read-only approved scope; prepare only a small named sample acquisition plan, no full-country pull or guessing paths. Actual FTPS login/listing, raster download, OneDrive/Azure writes, credential input/model/publication remain unauthorized; labels 0/0 and all scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Synthetic listing-to-private-archive selection binding staged

[#1890](https://github.com/dahlinrobert-lgtm/Skog/pull/1890) verified merged at `2107a166aecc9873d14b8a007e590e4862cd7939`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541806586) success, Linux 666/666 (155951134800), Windows 320/320 (155951134682); UI success and snapshot [#1912](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541806597) success after rerunning only failed jobs. Initial unrelated SQLite concurrency test lock failure, cause not independently resolved; no database/safety code changed. Consumed owner intents unchanged.

New `scripts/sentinel_reference_laser_archive_selection_contract.py` combines only fabricated complete MLSD transcripts, explicit bounded selection and the existing synthetic archive contract. Refactored MLSD row parsing internally; existing aggregate interface unchanged. Selection requires 1–32 exact case-sensitive names, casefold collision rejection, valid entire listing (including unselected rows), complete transfer and clean close, nonempty file only, no directory or inferred selection. Digest-only synthetic receipt binds exact wire bytes, generation, sample scope and sorted chosen names; stable across chunk boundaries and selection order but wire changes deliberately invalidate it. Receipt is not a signature, authority or live provenance.

Replays validated transcript and exact selection against manifest; rejects added/omitted/substituted files, size and remote-modification discrepancies (including absent timestamp), preserves unknown scan date, and requires complete three-copy size/SHA-256/sync checks and bounded capacity. Final synthetic binding digest joins receipt, verified manifest digest and capacity-plan aggregate. Not a complete capacity-observation/rights proof; raw names, partial counts or digests suppressed on failure. No live adapter, path, original-file access, network, download, cloud or local storage write by contract; CLI inert exit 2, all actual/authority flags false. Thirty new local tests and 52 existing archive/MLSD tests passed (82/82 Python 3.12 isolated); hosted Linux floor 696, Windows additional exact 30 (expected aggregate 350) staged, not yet observed.

Next after CI: independently verify official product/directory/rights from provider documentation or written confirmation, without guessing paths or issuing actual service requests; stage a separate synthetic local/cloud capacity-observation contract (no actual OneDrive inspection yet) and define fixed small named sample scope only after evidence. Any actual local/cloud capacity observation, authenticated listing, download or upload requires separate explicit approval with fixed bounds. No replay of previous intents, real credential entry, raster, original archive access, source/model/publication or production changes authorized. Independent labels 0/0 and all other scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Synthetic local/cloud capacity observation contract staged

[#1892](https://github.com/dahlinrobert-lgtm/Skog/pull/1892) verified merged at `cd248a60ebed05e0349218b4daba88808d39812d`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543058273) success, Linux 696/696 (155955039317), Windows 350/350 (155955039000), UI and snapshot #1917 success. Previous consumed intents unchanged.

New `scripts/sentinel_reference_laser_archive_capacity_observation.py` rehearses exact fabricated local volume and cloud quota observations against the existing private archive plan, with no live adapter, actual clock, path, credentials or network. Requires same synthetic fixed local volume for staging, synced originals and separate working copies (multi-volume allocation deliberately held); exact synthetic target account and generation, two complete paired observations, exact fields/types, normal quota state, consistent bounded total/free/caller-available and total/used/remaining counters. Changed total, substituted identity, incomplete/unknown data, stale/future or overlapping/replayed readings fail closed. Proposed fixture policy: each sample no older than 300 seconds relative to supplied artificial evaluation UTC, pair skew max 30 seconds; subsequent pair strictly after first. These limits are synthetic design choices, not measured provider behavior or real clock evidence.

Uses the minimum caller-available local bytes and minimum reported cloud remaining bytes across both pairs, not raw disk free or total quota minus used. Requires exact match with existing manifest capacity inputs, retains 3x original-copy local and 1x cloud space plus explicit reserves, independent transfer cap, and computes conservative original-byte ceiling. No extraction overhead, network speed, quota reservations or subsequent free-space guarantees measured. Digest binds exact validated fixture and observation inputs; not a signature, real observation certificate or authority. No identifiers/raw readings in output; failures suppress all plan/ceiling/digest. CLI inert exit 2, all actual/authority flags false. Existing archive/selection code unchanged.

Local isolated Python 3.12: 119/119 cases passed (37 new, 82 existing selection/manifest/MLSD); exact 37 standalone passed. Hosted Linux minimum 733 and Windows additional exact 37 (expected aggregate 387) staged, not yet observed.

Next after CI: review a distinct read-only local capacity candidate and cloud quota evidence route (manual owner-reported aggregate or independently reviewed read-only adapter), with exact scope, privacy, fixed targets, no hydration and separate explicit owner approval before any actual observation; no selection of an actual sample until official product/directory/rights have been corroborated through documentation or provider confirmation. Actual local disk/OneDrive quota not observed; all previous consent gates remain consumed/unchanged. No real service calls, login/listing, original files, download/raster, OneDrive/Azure/production writes, model/publication authorized. Independent labels 0/0 and all other scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Fixed-root read-only capacity and manual quota display rehearsal staged

[#1895](https://github.com/dahlinrobert-lgtm/Skog/pull/1895) verified merged at `e86f765a173d30917a56dcd0c7a22671a12076bb`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543737312) success, Linux 733/733 (155957135140), Windows 387/387 (155957134822), UI and snapshot #1922 success. Previous consumed intents unchanged.

Official Microsoft documentation reviewed, not a local/provider observation: [GetDriveTypeW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getdrivetypew), [GetDiskFreeSpaceExW](https://learn.microsoft.com/en-us/windows/desktop/api/fileapi/nf-fileapi-getdiskfreespaceexw), and [personal Microsoft cloud storage quota](https://support.microsoft.com/en-us/onedrive/what-is-microsoft-cloud-storage). Caller-available bytes and caller-scoped total can differ from volume-wide figures under quotas; do not identify caller total as physical volume total or require raw free <= caller total. Personal cloud storage may be shared with other Microsoft services; do not infer dedicated OneDrive free bytes from subscription size alone.

New `scripts/sentinel_reference_laser_archive_capacity_readonly_rehearsal.py` rehearses injected fabricated Win32 binding only: fixed C:\\ root, GetDriveTypeW (DWORD) before each of two immediate GetDiskFreeSpaceExW calls (signed BOOL, three unsigned 64-bit outputs), no other APIs, no DLL loader. Reject non-fixed drive, unsuccessful/malformed results, unwritten counters, inconsistent or excessive counters and changing caller total. Uses the smaller caller-available value, floors to whole GiB for privacy, suppresses outputs on late failure. Root choice reflects previously observed local C: path, not evidence that archive/staging/working targets share that volume, that device is physically internal, or that identity remained stable. No real clock, quota or file/path inspection; not an exact input for the earlier capacity contract.

Separate pure synthetic manual personal-account quota display classification: exact shape, explicit private account selection, normal quota state, exact byte figures total/used/remaining, reject rounded/unknown/missing/contradictory values; even exact display is owner-reported, not direct account or quota proof. Shared aggregate quota caveat retained. Only whole-GiB lower bound emitted and no account identifiers, raw counters, paths, files or credentials. CLI inert exit 2, actual/authority flags false. Prior capacity/selection contracts unchanged. No actual local/OneDrive API access, no source traffic.

Local isolated Python 3.12: 97/97 cases pass (30 new, 67 prior capacity/manifest cases); exact 30 standalone passed. Hosted Linux minimum 763 and Windows additional exact 30 (expected aggregate 417) staged, not yet observed.

Next after CI: prepare and independently review distinct local owner one-shot candidate/runbook, with fresh separate consent before actual execution: private Windows PC, verified Python 3.12, pin-bound code fetches, only fixed C: root, at most two drive-type and two disk-capacity queries, bounded elapsed time/cleanup, report coarse lower-bound aggregate or STOP only, no scanning directories, no OneDrive sync/hydration, no provider API, no retry. Proposed manual cloud route: owner may separately choose to view their existing personal Microsoft storage dashboard and report only displayed quota/used/remaining figures plus unit and whether exact or rounded, no email/account ID, screenshots or credentials. No actual dashboard visit, automatic cloud read or owner command issued here; rounded values cannot establish exact capacity. Distinct target-volume identity, usable exact cloud remainder, paired freshness, actual free space and rights remain held; official Skogsstyrelsen directory/product/rights still require independent documentary confirmation before an actual sample. No old intent replay, actual listing/login/download/raster/model/publication or storage writes authorized. Independent labels 0/0 and all other scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Distinct fixed-root capacity owner candidate staged; consent held

[#1898](https://github.com/dahlinrobert-lgtm/Skog/pull/1898) verified merged at `0ce46a1e46c59cdae7ca5d4fc970a70b5eaa98ec`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544564140) success, Linux 763/763 (155959725578), Windows 417/417 (155959725746), UI and snapshot #1928 success. Prior consumed owner intents unchanged.

New `scripts/sentinel_reference_laser_archive_capacity_owner_candidate.py` (17,984 bytes, SHA-256 `34dbdb7fc973329cf1c3677649b33559a58cf9a03474dcfabfe049eb005b2dcd`) stages distinct intent `laser-local-root-capacity-owner-20261219-v1`, separate fixed local custody LaserRootCapacityOwner and new LaserRootCapacity-code staging. Reuses prior reviewed structural owner gate pattern with direct pinned Python 3.12; three pinned source dependencies: readonly rehearsal `4b9481594548dacd3ac457f952c194bd00210bdde530083631293d73472e9a4f`, private archive contract `3cc7d3f5c5f2ed80d2946e8055ec812fd27ab2ec6017c35dcdb2fad41752cd09`, FTPS inventory contract `f075563e07611905083d91623f195d459eb37d473cf71d6d15e6e1eb88c14e2e`; LF pins staged. Default/unrecognized CLI inert exit 2. Exact expiring approval binds intent/scope/launcher/dependencies/interpreter; exclusive durable consumption marker before dispatch; no approval created here. Parent/worker verify lexical C: staging and safe ancestry (no actual drive type calls in path checks, not physical identity), hashes, namespace origins and bounded approval. Only one spawned worker after consumption, monotonic 20-second worker deadline plus bounded termination cleanup; parent preflight not included in worker deadline.

Only consumed worker may use system32-only kernel32 binding and existing reviewed fixed-root rehearsal call sequence: at most two GetDriveTypeW and two GetDiskFreeSpaceExW calls for C: root, no other capacity API, no original file or data-path scan; code/custody reads and durable approval marker separate. Suppress coarse result on failure/time/cleanup/unauthenticated IPC; exact nonce and approval digest-bound receipt, whole GiB floor of smaller caller-available reading only. Query counts are upper bounds, not actual observed counts. Root observation is not physical target identity, exact capacity input or reservation; all downstream/authority flags remain false. Actual Windows ABI/call/cleanup not executed; no code download, cloud, provider or original-file access. Manual quota route unchanged, requires owner-selected displayed aggregate, no exact remainder inferred from rounded values.

Thirty new Python 3.12 isolated local tests passed, including exact dependency hashes, inert CLI, approval shape/expiry/old intent/custody, marker replay, no dispatch before approval, worker deadline, mocked system32 loader (no actual DLL), IPC/receipt tampering and spawned synthetic success/failure/timeout; hosted Linux minimum 793, Windows additional exact 30 (expected aggregate 447) staged, not yet observed.

Next after CI: independently verify immutable launcher and three dependencies, prepare/review exact owner command; separate explicit approval required before actual one-shot on private Windows PC with verified direct Python 3.12, four immutable GitHub code fetches, C: root only, at most two drive-type and two disk-capacity queries, no scanning original directories, cloud API, credentials, Skogsstyrelsen call, raster or retry. Report sanitized JSON/exit or STOP only, no raw counters, paths or account identifiers. The worker's deadline does not bound all PowerShell staging, which requires separate command review. No live owner command provided yet. Owner may separately report personal storage display aggregate with unit and precision; no login or quota read by this PR. No target-volume identity/usable exact cloud remainder/rights corroboration yet; no live sample, source access, download, model/publication or storage writes authorized. Independent labels 0/0 and all previous gates and holds unchanged.


## 2026-12-19 – Fixed-root capacity candidate pins verified; command draft held

[#1900](https://github.com/dahlinrobert-lgtm/Skog/pull/1900) verified merged at `fcb0b069092ceeb7fb95a8eb6e2b9fe6631dcead`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50545483327) success, Linux 793/793 (155962590837), Windows 447/447 (155962591101), UI and snapshot #1934 success. All previous consumed intents unchanged.

Four source files fetched from immutable merge and separately from main, exact byte equality and SHA-256 verified 4/4: owner launcher 17,984 bytes `34dbdb7fc973329cf1c3677649b33559a58cf9a03474dcfabfe049eb005b2dcd`; readonly rehearsal 5,128 bytes `4b9481594548dacd3ac457f952c194bd00210bdde530083631293d73472e9a4f`; private archive contract 7,898 bytes `3cc7d3f5c5f2ed80d2946e8055ec812fd27ab2ec6017c35dcdb2fad41752cd09`; FTPS inventory contract 5,155 bytes `f075563e07611905083d91623f195d459eb37d473cf71d6d15e6e1eb88c14e2e`. Isolated Python 3.12 inert CLI verified exit 2, confirmation_required, zero worker/query/network/cloud/source counters, no consumption, no floor and all authority flags false. Actual pinned parser accepted a fresh equivalent 15-minute synthetic approval record (1,012 bytes) in temporary custody without marker/dispatch; four individual scope mutations (query bounds, cloud, hydration) rejected.

Prepared [held command draft](SENTINEL_LASER_ROOT_CAPACITY_OWNER_DRAFT_2026-12-19.md) SHA-256 of LF PowerShell block `b279c7de71c553474e893632f812550dd932af8169ec5800d2042933843c4155`. It deliberately stops at scope before any staging/action, with false consent guard. Do not edit/run it. Static review verified exact four pins/sizes, fixed source commit, direct registry interpreter search and existing interpreter pin, lexical C: and safe ancestry (no extra disk query in wrapper), distinct create-only custody and expiry, four no-redirect downloads with per-fetch timeout, exact preflight/report keys and approval scope, single bounded candidate invocation, sanitized aggregate only, no extra disk API or old intent. PowerShell unavailable here; not parsed/executed in PowerShell, not actual Windows ABI or runtime evidence. Parent staging remains outside worker deadline. No approval file created on owner PC, no actual Windows/OneDrive measurement, provider access, raster or storage action.

**Consent held** for distinct intent `laser-local-root-capacity-owner-20261219-v1`: exactly one future local attempt on private Windows PC without employer VPN/proxy, verified direct pinned Python 3.12, four immutable GitHub code fetches, C: root only, at most two drive-type and two disk-capacity queries, one worker max 20 seconds plus cleanup, only code/custody staging and durable consumption writes. No source directory scan, credentials, cloud/OneDrive API, hydration, Skogsstyrelsen call, raster or repeat. After separate explicit consent and merge, publish reviewed authorized command replacing draft guard through a distinct documented authorization; return only bounded JSON/exit or STOP. Do not retry/remove custody. Root floor is not exact capacity or physical target identity. Manual personal Microsoft storage quota route separate; owner may report displayed total/used/remaining plus units and precision only, no credentials/screenshot/identifier; rounded figures cannot establish exact remainder. Rights, target paths/volume identity and usable exact cloud remainder remain held before any actual sample selection. No model evaluation/source/publication authorized; independent labels 0/0 and all previous holds unchanged.


## 2026-12-19 – Authorized fixed-root local capacity owner one-shot command

[#1903](https://github.com/dahlinrobert-lgtm/Skog/pull/1903) verified merged at `7231adc9047d73ad5316156c12cfd3d72355caf7`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546318984) success. Owner explicitly approved in conversation precisely one write-protected local measurement from private Windows without employer VPN/proxy, verified Python 3.12, four pin-bound GitHub code fetches, at most two drive-type and two disk-capacity queries on C:, no original-data inventory, OneDrive API, Skogsstyrelsen call, raster or repeat. Supersedes only consent hold for `laser-local-root-capacity-owner-20261219-v1`; prior consumed intents unchanged. Code/custody staging and durable consumption writes remain as in proposed scope, not source/data writes.

Held draft re-read from immutable #1903 merge and main; exact SHA-256 `b279c7de71c553474e893632f812550dd932af8169ec5800d2042933843c4155` verified. Four exact candidate source files re-read from #1900 immutable merge `fcb0b069092ceeb7fb95a8eb6e2b9fe6631dcead` and main, all pins and byte sizes independently matched. Authorized [separate single owner command](SENTINEL_LASER_ROOT_CAPACITY_OWNER_AUTHORIZED_2026-12-19.md) is byte-identical to draft except consent guard/comment; exact LF block SHA-256 `2eecf51d7241b38eea2b86eda1a85ec09d19d9de61fd4395000fc421c0f49cbf` (13,642 bytes). Static checks repeated for exact pins/sizes, scope, preflight/report keys, fixed source commit, no extra disk API and one invocation, no old intent. Fresh equivalent 15-minute synthetic approval accepted by pinned parser in temporary custody without marker/dispatch. Inert CLI exit 2 confirmation_required and zero worker/query/network/cloud/source counters, no consumption/floor and all authority flags false. PowerShell unavailable in this environment; not parsed/executed in PowerShell, not actual Windows ABI or observation. No code download or local owner approval created here.

Next after merging this documentation PR: owner opens [authorized command](SENTINEL_LASER_ROOT_CAPACITY_OWNER_AUTHORIZED_2026-12-19.md) and copies complete single block into ordinary interactive PowerShell exactly once, no edits, no additional input. Return only sanitized JSON/exit or STOP stage; no paths, credentials, screenshots or raw counters. Exit 2 and blocked status expected even for successful floor observation. No retry/remove custody, even if preflight stops. Worker deadline 20 seconds plus cleanup; whole wrapper/staging not covered by worker deadline; each intended code fetch bounded timeout/no redirects. No actual local capacity or cloud quota yet, no physical target identity or reserved capacity. Manual personal Microsoft storage aggregate route separate; rights/product/directory and exact usable quota remain held before actual sample. No source/provider requests, credentials, raster, OneDrive/Azure data writes, model/publication authorized. Independent labels 0/0 and all other holds unchanged.


## 2026-12-19 – Consumed fixed-root owner receipt and offline capacity screening

PR #1905 merged (6728f2551a62c904d99dc92f164d8dd27957c129); its customer UI CI run 50547065927 succeeded. The owner supplied a bounded Windows result after pinned/inert preflight: exit 2, blocked, root_capacity_observed, approval_consumed=true, worker upper bound 1, each drive-type/disk-capacity query upper bound 2, network/cloud/source counters zero, downstream authority and actual-verification flags false. The full receipt matched the pinned candidate's positive report shape and types and the new offline classifier. This is owner-reported evidence, not independent host execution. The observed coarse GiB floor remains private; no raw transcript, private paths or account identifiers are published. The fixed-root capacity intent is consumed: do not retry, reset or remove custody files.

New pure offline module `scripts/sentinel_reference_laser_archive_owner_capacity_receipt.py` and corresponding tests classify the exact positive receipt and exit code and provide a hypothetical local-only, whole-GiB screening bound (floor minus explicit positive reserve, divided by three, rounded down). No independent host, freshness, target-volume or cloud-quota verification; no disk or cloud calls, no authority grant. A separate exact manual quota-report gate rejects rounded, missing or contradictory values and requires the intended personal account and normal quota state. CLI remains inert. All 23 focused tests passed locally in isolated Python 3.12; CI staged, pending (Linux minimum 816, Windows expected 470). No production data was tested.

Next: manually obtain the intended personal Microsoft storage quota display (total/used/remaining, units and rounding status; no identifier, screenshots or credentials). Rounded figures are planning hints only. Verify provider product/directory/rights and actual selected target volume, reserve and working-space requirements before any separately approved real sample. No source requests, download, raster, OneDrive/Azure writes, model evaluation or production activation authorized. Previous one-shot gates remain unchanged; reference labels remain 0/0.


## 2026-12-19 – Rounded personal quota observation and staged archive plan

[#1908](https://github.com/dahlinrobert-lgtm/Skog/pull/1908) verified merged at `8c117fd4533a69a72416bee837864734cc2b1d9c`; [synthetic CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50547741126) both Linux and laser-windows-synthetic succeeded; customer UI 50547741157 and snapshot storage 50547741109 succeeded. Owner supplied a personal OneDrive UI display of total and used storage in rounded GB, without an exact remaining-byte measurement. Approximate difference is useful for planning only; private values, account identifiers and screenshot are not published. No direct account/volume observation, quota reservation or authoritative rounding model. Existing exact-byte quota classifier must continue to reject this observation as exact evidence; no code or gate change. Previous local floor is owner-reported historical evidence only. Consumed owner intent remains closed.

Planning recommendation: separate bounded geographic sample(s) rather than national collection by default. Keep original downloads in a fixed local staging area outside sync, then hash and validate declared sizes/format/CRS and provenance; only separately authorized verified immutable originals and manifest may enter private cloud archive. Keep derived working copies local; do not assume compressed/extracted sizes or duplicate/previous-generation space. Local and cloud reserves must be independently selected; cloud quota is the preliminary tighter constraint, not a proof of feasibility. Preserve historical generations, no overwrite/delete to free space, no automatic hydration or upload. Exact fresh usable capacity, physical target identity, provider directory/product/rights, listing scope and size, generation overlap, approved sample limits, and safe authenticated transport remain prerequisites. Official FTPS documentation previously recorded is not evidence of an actual directory or historical raster coverage.

Next: resolve documentary product/directory/rights evidence and select a small geographic pilot proposal without live access; obtain fresh appropriate exact capacity evidence before any actual sample decision. If exact cloud quota is unavailable, keep cloud placement held and consider a separately approved local-only pilot; do not weaken the exact gate. No service request, login, listing, raster, original file, storage write, model evaluation or production activation authorized. Independent labels 0/0 and all previous holds unchanged.


## 2026-12-20 – Documentary laser product evidence and local-first pilot proposal

[#1914](https://github.com/dahlinrobert-lgtm/Skog/pull/1914) verified merged at `6768a846f83349bfebfb8d897914ac7a8568c023`; customer UI workflow 50553029508 succeeded. [Documentary evidence and pilot proposal](SENTINEL_LASER_PRODUCT_EVIDENCE_AND_LOCAL_PILOT_2026-12-20.md) records official product v4.0/technical specification, current FTPS information and open-data/REST pages. Newer laser tree-height explicitly described as open data (default CC0 absent exception); NH access separately conditioned; exact package terms and project authorization still held. Generation 2 MRF versus generation 3 COG, 1 m signed 16-bit decimeter raster, scan dates in 2.5 km index cells (may have multiple dates), possible broader Luleå generation-3 footprint. Neither index-cell size nor broad footprint establishes physical files, actual coverage, historical availability or pixel/date correspondence. Provider directory, packaging and actual byte count unresolved; no guessed path or credentials copied.

Proposed engineering-only first sample: one Luleå-area metadata cell and one corresponding self-contained COG if exact product/directory/coverage/size evidence supports it. Theoretical base pixels for one full 2.5 km square = 12,500,000 bytes, not a transfer estimate or authority. Exact cell/file selection unset. Next: resolve authoritative directory and package-specific terms; prepare/review separately bounded listing-only intent and get distinct explicit owner consent before activation; no RETR. Fresh exact target capacity, reserve, file/generation/date binding and separate sample approval before any download. Cloud quota remains rounded, placement held; no code or gate changes. No actual source/service request, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Synthetic initial-directory discovery and separate documentary review

[#1922](https://github.com/dahlinrobert-lgtm/Skog/pull/1922) verified merged at `e73d24eaae7b87c57c71d418ed349ef4028fc7d8`; customer UI workflow 50554632806 succeeded. Exact product directory still not established in public documentary evidence. A proposed initial-login-directory discovery is distinct from a resolved product directory or assumed "/" root. No guessed CWD, recursion, download or follow-up listing.

New `scripts/sentinel_reference_laser_ftps_directory_discovery.py` and tests rehearse only artificial scope and complete bounded MLSD transcript using unchanged existing inventory, transport and wire validators. Exact synthetic scope: initial login directory, one simulated MLSD, zero CWD/RETR/retry, 256 rows, 64 KiB wire and 10 seconds synthetic elapsed, existing chunk/line/declared-size limits. No real transport, actual host/path, credential, custody or file adapter. After synthetic completion and clean close, census plus SHA-256 of exact artificial wire bytes; no names emitted. Separate artificial documentary review requires exact wire digest, exact listed single directory name (not a file, case variant or guess), both product and terms fixture assertions; no automatic choice or second command. Digest is fixture correlation, not authenticity, authority or a real directory/rights observation. Failures suppress aggregates and digest. CLI inert exit 2, all actual/authority flags false. Local isolated Python 3.12: 17 new and 22 existing MLSD tests passed (39 total); CI Linux floor 833 and Windows +17 expected 487 staged, pending.

Next: review a distinct, inert initial-directory discovery owner candidate and explicit TLS/credential handling with bound control/data operation limits. Confirm that provider public account/scope and product-specific terms permit this discovery; if unable, resolve by documentary guidance, no guessed directory. Seek separate owner approval before any actual initial-directory listing. Any later product-directory listing requires independent review and fresh authorization. Exact file, fresh capacity, sample and cloud approval remain held, no source requests, login, listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Synthetic strict FTPS control/data sequencing candidate

[#1925](https://github.com/dahlinrobert-lgtm/Skog/pull/1925) verified merged at `c72022cd5ae950c09e41e6a0c57f506b2fa3e6dc`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555716287), customer UI 50555716267 and snapshot storage 50555716361 succeeded. Public [FTP information](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) rechecked via indexed documentation: newer tree-height product and FTPS access described, but no confirmed port, explicit/implicit TLS mode, EPSV support, initial directory or exact product directory; no credentials copied. Public access description is not observed entitlement or actual service evidence. Do not guess or probe alternate ports/modes.

New `scripts/sentinel_reference_laser_ftps_control_candidate.py` and tests model a finite artificial explicit-TLS/EPSV control/data sequence: nine command labels AUTH TLS, USER/PASS fixture-only, PBSZ 0, PROT P, TYPE I, EPSV, MLSD without argument, QUIT. Exact order/replies, certificate/hostname and TLS 1.2/1.3 fixture verdicts on both connections, same-peer fixture, integer EPSV port, bounded simulated elapsed time 10s, prior 64 KiB/256-row limits and clean closure required before projecting to existing initial-directory discovery. All input is artificial, no actual connection or socket/SSL/FTP library, actual port selection, credentials/secret entry, control parser, real certificate validation, execution/approval/custody or path accepted. No downgrade/PASV fallback, CWD, RETR, repeat or second listing. Fixture verdicts do not establish actual transport safety. Any invalid or partial result suppresses aggregates and digest, CLI remains inert exit 2, all actual/authority flags false. Local isolated Python 3.12: 20 new + 39 previous focused cases passed (59 total); Linux floor 853 and Windows +20 expected 507 staged, pending.

Next: resolve documentary explicit/implicit mode and port or obtain provider guidance, review public account and scope/terms before actual discovery. Then implement and independently review a separate bounded real adapter (control response lengths/counts, EPSV parsing, same-peer TLS/data connection, secret capture and cleanup, absolute deadlines, exclusive durable one-shot approval and all pins); get fresh owner approval before any activation. No live transport yet; no guessing or fallback. Product directory, exact file, fresh capacity, sample and cloud approval remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Bounded FTPS control and listing stream reader

[#1929](https://github.com/dahlinrobert-lgtm/Skog/pull/1929) verified merged at `ca06620a5e66516c548578dfdabbf235e687b559`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50556458139), customer UI 50556458122 and snapshot storage 50556458140 succeeded. Reviewed [RFC 959 reply framing](https://www.ietf.org/ietf-ftp/rfc/rfc959.txt.pdf#page=36) and [RFC 2428 EPSV](https://datatracker.ietf.org/doc/html/rfc2428.html) as protocol documentation, not provider capability evidence. Public provider port/mode and product-specific directory remain unresolved; no alternate port or mode probed.

New `scripts/sentinel_reference_laser_ftps_control_reader.py` implements bounded ASCII CRLF reply framing, numeric-only status plus canonical pipe-delimited EPSV port, multiline same-code termination, fixed local reasons, never emits raw control response. Conservative subset: 512 bytes/line, 32 lines, 8 KiB/reply, 64 KiB/session, 11 replies, 64 reads/reply, port 1024–65535; rejects nested/ambiguous replies, other EPSV delimiters, coalesced trailing replies and non-ASCII. Some valid FTP server variants may stop; no silent fallback. One data stream read after 125/150, max 64 KiB and 64 reads; no replay, shared absolute monotonic 10-second budget, per-read remaining timeout, fail-closed latch. Stream reader accepts supplied recv/settimeout objects only; it creates no socket, sends no commands, receives no credentials, does not verify TLS or addresses, close streams, attest EOF/226 or authenticate the provider. Data bytes remain private intermediate input pending completion/cleanup and existing MLSD parser. Timeouts rely on supplied stream; outer hard process deadline/cleanup remains a requirement. CLI always inert exit 2.

Local isolated Python 3.12: 32 new + 59 previous focused tests passed (91); only fake streams/clocks exercised, no socket or real runtime/TLS test. CI Linux floor 885 and Windows +32 expected 539 staged, pending. Next: resolve provider mode/port/scope and review fixed peer/TLS adapter with strict command send, credential handling and cleanup; integrate bounded reader, final 226/QUIT and exact MLSD census with separate owner approval/custody and hard supervisor deadline before any activation. No source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Staged TLS connected-stream peer boundary

[#1931](https://github.com/dahlinrobert-lgtm/Skog/pull/1931) verified merged at `121b079bed7fb44cec4967fd47634e7dbb94c610`; Sentinel synthetic contract, customer UI and snapshot storage workflows completed successfully. Indexed [provider FTP documentation](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) confirms the documented FTPS hostname, not a port, TLS mode, EPSV support, actual entitlement or product-directory name. No provider credentials reproduced. Reviewed [Python 3.12 SSL documentation](https://docs.python.org/3.12/library/ssl.html) for the connected-stream wrapper.

New `scripts/sentinel_reference_laser_ftps_tls_peer.py` stages an explicit-TLS boundary on supplied already-connected streams only: control upgrade after numeric 234, fixed documented hostname, client SSLContext with default CA verification, hostname verification (no common-name fallback), TLS 1.2/1.3, rejects SSL trust/key-log environment overrides, explicit handshake with remaining shared reader deadline, numeric peer consistency and one EPSV-bound data stream after 125/150. Rejects ragged TLS EOF rather than interpreting it as ordinary EOF; closes both data handles before returning private intermediate bytes. Failure latches and attempts cleanup of all owned handles; cleanup errors block. No socket creation, DNS, connect, command sending, credential handling, actual trust-store read, real TLS or provider contact in tests. No success/authentication or listing verdict, final 226/QUIT enforcement, session reuse validation or full sequencing yet; caller must not treat intermediate bytes as evidence. CLI inert exit 2. Local isolated Python 3.12: 24 new + 91 previous focused tests passed (115); fake contexts/streams/clocks only, no real handshake. CI Linux floor 909 and Windows +24 expected 563 staged, pending.

Next: implement fixed command-send and strict end-to-end control sequencing integrated with the bounded reader and TLS boundary, test final 226/221 and MLSD projection with cleanup and hard supervisor deadline; review native TLS runtime/trust policy and data-session reuse compatibility separately. Documentary mode/port/scope/terms unresolved: no guessing, fallback or probe. Secret capture, durable one-shot approval/pins and separate fresh owner authorization required before any actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Fixed-command connected-stream synthetic FTPS composition

[#1934](https://github.com/dahlinrobert-lgtm/Skog/pull/1934) verified merged at `16832e68ca74c40e9a88e56b7b7364e625458135`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557935744), customer UI 50557935719 and snapshot storage 50557935723 succeeded. No new provider documentary or live observation.

New `scripts/sentinel_reference_laser_ftps_connected_rehearsal.py` composes the prior bounded reader, TLS peer boundary and restricted MLSD parser using exact in-memory FixtureStream objects and an internal fake context only. A small context-factory seam in TLSBoundary preserves the existing native default; the fixture subclass overrides it, never reading trust roots. Exact nine-command sendall sequence (AUTH TLS, USER/PASS hardcoded artificial fixture strings, PBSZ 0, PROT P, TYPE I, EPSV, MLSD no argument, QUIT), one send invocation per command with remaining shared deadline and no resend after ambiguous failures. Require 220 greeting, exact phase replies, control TLS upgrade before artificial credentials, numeric EPSV matching data peer before MLSD, 125/150, protected data EOF and close, 226, 221, control cleanup and remaining deadline before aggregate/digest projection. Failure suppresses synthetic census/digest, emits fixed reason and attempt count only. Fixture input is already supplied; no data connect or timing of actual data connect proven, no native TLS/real certificate, no real credentials or paths accepted, no real network, no commands sent to service, no hard process supervisor, no actual listing verdict; CLI inert exit 2. Conservative exact reply subset; no fallback or second listing. Local isolated Python 3.12: 32 new + 115 previous focused tests passed (147); CI Linux floor 941 and Windows +32 expected 595 staged, pending.

Next: implement an isolated spawned synthetic supervisor with hard wall-clock timeout, bounded safe receipt, cleanup on child termination, and no authority/activation; review real TLS runtime/trust, actual data connection timing and session reuse separately. Provider mode/port/scope/terms unresolved; no guesses/probes. Real secret capture, durable one-shot custody/pins and fresh owner authorization required before an actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Spawned fixed-fixture FTPS supervisor

[#1936](https://github.com/dahlinrobert-lgtm/Skog/pull/1936) verified merged at `79a7f1c55f60c6d1a15873c5d7fb473f427a0a68`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50558580110), customer UI 50558580066 and snapshot storage 50558580242 succeeded. No new provider documentary or live observation.

New `scripts/sentinel_reference_laser_ftps_supervisor_rehearsal.py` starts one spawn-context daemon worker with a fixed synthetic scenario only, no arbitrary target, secret, path or real stream. Calls the #1936 composition on a fixed artificial payload; parent monitors an independent monotonic wall-clock budget (max 10s), bounded join, terminate then kill escalation with 0.5s grace each, checks actual exit and releases process handle. Receipt is at most 4096 bytes in lock-free fixed shared memory, not child-output pickle/pipe/queue; parent reads only after normal child exit within deadline and compares exact canonical bytes to independently specified fixture totals/expected digest and false authority flags. No aggregate/digest if child hangs even after publishing a valid receipt, crashes, returns malformed/oversize/altered result or cleanup unverified. Only artificial hang markers after observed exit; no raw output. CLI inert exit 2. Reviewed [Python 3.12 multiprocessing](https://docs.python.org/3.12/library/multiprocessing.html). OS process creation/termination cannot be guaranteed to complete on an unhealthy OS; no hard real-world descendant-tree or OS resource containment claimed, forced kill does not prove child finally blocks ran. Worker has no descendants or actual connections by design. No native TLS, credentials, actual service calls or production/storage changes.

Local isolated Python 3.12 Linux: 18 new + 147 previous focused tests passed (165), including actual spawned timeout in send and after receipt with observed fixture markers, normal exit, crash before/after receipt, receipt corruption, mocked cleanup failure and kill escalation; no surviving worker observed in the checked cases. CI Linux floor 959 and Windows +18 expected 613 staged, pending; Windows behavior not locally verified. Next: review offline native TLS runtime/trust-store policy and test with locally generated certificates in a separate synthetic no-provider rehearsal (including data TLS session reuse feasibility and actual connection timing design); then review documentation for provider mode/port/scope/terms, no guesses/probes. Real secret capture, durable one-shot custody/pins and separate fresh owner authorization required before any actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Native TLS in-memory rehearsal and ephemeral test PKI

[#1937](https://github.com/dahlinrobert-lgtm/Skog/pull/1937) verified merged at `820d48ce37d215d6efbdc6e09770191a17065318`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50613378309), customer UI 50613378299 and snapshot storage 50613378255 succeeded. No new provider documentary or live observation.

Refactored `scripts/sentinel_reference_laser_ftps_tls_peer.py` to share native client policy setup independently of explicit system-trust loading; default live-candidate behavior still loads system trust when explicitly invoked, checks policy before/after, TLS 1.2/1.3, CERT_REQUIRED, hostname verification, no CN fallback, no key log and existing trust environment override rejection. New `tests/test_sentinel_reference_laser_ftps_native_tls_rehearsal.py` uses locally generated two-day artificial CA and leaf certificates for .invalid names in a temporary directory, local OpenSSL CLI with fixed arguments/no shell and per-call timeout, cleaned at test class exit; no keys/certs committed, no system trust installation. Native Python SSLObject/MemoryBIO bounded pump, no sockets/DNS, test guards reject socket creation/resolution; real TLS 1.2/1.3 encryption and verification, SAN mismatch with matching CN, CN-only, unknown CA, wrong EKU, tampered ciphertext, abrupt EOF, clean TLS close, control/data fixture payloads and shared-context session resumption for both versions (TLS 1.3 after processing ticket); cross-context reuse rejected and fresh context not resumed. Actual current TLSBoundary still creates separate contexts and does not implement session reuse; this demonstrates only same-context feasibility in memory, not provider requirements nor native SSLSocket/EPSV timing. Reviewed [Python 3.12 SSLObject/MemoryBIO](https://docs.python.org/3.12/library/ssl.html).

Initial local exact-empty-store assertion failed: managed Python runtime preloads one distrust CA record. Preserved that runtime safeguard, no trust-store bypass; changed test to verify policy factory does not call default trust loading, fixture CA not in baseline and exactly one artificial CA added, untrusted fixture rejected. Local isolated Python 3.12 Linux/OpenSSL: 18 new + 165 previous focused cases passed (183), including actual TLS 1.2 and 1.3 resumption. Runtime baseline is not an attestation of Windows/owner trust; CI Linux floor 977 and Windows +18 expected 631 staged, pending. OpenSSL CLI availability required, missing generator fails rather than silently skipping; Windows Git OpenSSL fallback staged, not locally tested. No actual provider TLS or socket calls, no credentials, original data or archive/storage changes, CLI still inert. Temporary fixture files and local OpenSSL subprocesses are test artifacts only.

Next: design and rehearse native connected control/data transport on isolated artificial local endpoints with verified EPSV connection timing, same-context session reuse policy (no provider assumptions), strict bounded closure and spawned supervisor; separately pin documentary provider explicit/implicit mode, port, scope and terms before any real connection. Real secret capture, durable one-shot custody/pins and separate fresh owner authorization required before actual directory listing; no guesses/probes. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Native TLS explicit-FTPS loopback fixture

[#1940](https://github.com/dahlinrobert-lgtm/Skog/pull/1940) verified merged at `d3ce2dccb2293e245bab16e2c9919cbe2a11ff8d`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615100094), customer UI 50615100101 and snapshot storage 50615100126 succeeded after conflict resolution. No new provider documentary or live observation.

New `tests/test_sentinel_reference_laser_ftps_loopback_rehearsal.py` is a test-only fixed artificial server/client with actual native SSLSocket control/data transport, using #1940 ephemeral .invalid PKI, prior native policy factory, bounded ControlReader, numeric peer helper, fixed nine-command sequence and restricted MLSD parser. Listeners exclusively bind ephemeral numeric 127.0.0.1, guards block non-loopback bind/connect and DNS; no arbitrary endpoint, external network, provider credentials or real files. Explicit AUTH TLS 234, fixture USER/PASS, PBSZ/PROT/TYPE, EPSV listener created after EPSV request, advertised port must equal fixture-owned listener, data TCP connect/accept before MLSD, 150 before protected data handshake; same client/server contexts and session verified reused on both sides for TLS 1.2 and 1.3. Require protected EOF and bilateral TLS unwrap/close on data, 226, QUIT/221 and bilateral TLS unwrap/close on control. One shared 5s monotonic socket deadline, bounded thread join with 0.5s cleanup grace, only project aggregate after both endpoints finish, no raw result/digest or authority on failure. Failure cases include rejected greeting/auth/MLSD/QUIT, invalid or different EPSV port (no data connection), absent resumption, ragged data/control EOF, oversized data, failed transfer, invalid listing and stalled greeting. Actual local sockets were used only in the test fixture; no real source calls. This is separate from the existing TLSBoundary and spawned synthetic supervisor: no change to production candidate, no integration into owner activation, no provider port/mode assumptions, no general network isolation or hard process-tree containment claimed.

Local isolated Python 3.12 Linux: 16 new + 183 previous focused tests passed (199), including actual loopback TLS 1.2/1.3, both-end resumption and observed server-thread exit; CI Linux floor 993 and Windows +16 expected 647 staged, pending. OpenSSL temporary certificate generation and Windows Git fallback inherited from #1940. Windows behavior not locally verified. Next: compose a fixed loopback worker with independent spawned supervisor, bounded receipt and hard timeout on artificial stalls, establish socket/handle cleanup evidence; review native real-candidate adapter design and documentary provider mode/port/scope/terms separately without guessing/probing. Real secret capture, durable one-shot custody/pins and separate fresh owner authorization required before actual directory listing; product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, archive/storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Spawned native FTPS loopback supervision

[#1944](https://github.com/dahlinrobert-lgtm/Skog/pull/1944) verified merged at `cd4e7026a77a65ae43febb691d79a5a8e0b2edcc`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615997761), customer UI 50615997766 and snapshot storage 50615997736 succeeded. No new provider documentary or live observation.

New `tests/test_sentinel_reference_laser_ftps_supervised_loopback.py` composes #1944 native local SSLSocket fixture with #1937 fixed shared-memory receipt and terminate/kill escalation. Parent owns and generates only artificial temporary PKI before spawn (outside worker deadline, no child OpenSSL generation/descendants). Fixed scenario/version and bounded 10s maximum worker budget, local-only numeric 127.0.0.1 bind/connect and DNS guards inside worker. Parent observes actual native control TLS marker, resumed data TLS marker or valid-receipt marker before forced stall; 3s actual timeout tests for each, no acceptance after timeout/crash even with valid receipt. Child result is compared to exact independently specified canonical fixture receipt within 4096-byte shared buffer, only after normal worker exit; no unpickling/parsing child output. Parent checks process exit and handle release, then makes one bounded TCP-only refusal probe per observed ephemeral local listener (no data sent, no retry); valid completion requires two closed listener observations and matching TLS stage before census. Probe failure, malformed/oversize/missing/tampered receipt, negative transfer, wrong EPSV port or absent TLS reuse fail closed. Refusal and active-child census are bounded observations, not proof of all OS handles or general egress/descendant-tree containment; forced termination need not execute child finally. No arbitrary endpoint, credentials, real provider requests or production code/activation changes. Test-only worker, no hard guarantee against unhealthy OS startup/termination.

Local isolated Python 3.12 Linux: 17 new + 199 previous focused tests passed (216), including actual TLS 1.2/1.3 normal completion, established control/data stalls, valid-receipt stall/crash, loopback listener refusal and no surviving worker observed in checked cases. CI Linux floor 1010 and Windows +17 expected 664 staged, pending; Windows behavior not locally verified. Next: consolidate documentary provider mode/port/scope/terms and exact native candidate architecture; identify remaining owner Windows trust, session reuse/cleanup and credential capture requirements before a distinct inert owner candidate. No guesses/probes. Durable one-shot custody/pins and separate fresh owner authorization required for actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, archive/storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


### 2026-12-20 – #1954 Windows CI correction (run 80)

[Sentinel run 80](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50627955017) Linux synthetic job succeeded, Windows job failed in the new supervised-loopback step: 12/17 cases had confirmed child exit and released process handle, correct fixture markers, but no accepted listener refusal. Old probe used a single 0.3s wait; actual Winsock return codes were not logged, so short wait is a plausible cause, not a confirmed error-code diagnosis. Correction: single bounded 3.0s wait per observed loopback listener (maximum two, no retry), explicit ECONNREFUSED/WSAECONNREFUSED (10061) only, status/errno diagnostic without endpoint or exception text. Timeout, would-block, successful connection, access error and exception still fail closed. Worker deadline, strict receipt, closure and handle checks unchanged; cleanup wait bounded separately and no late success allowed. Three regression tests cover POSIX and Winsock refusal, timeout/would-block/other codes, exception and one-attempt behavior; 20 new-module tests plus 199 prior focused tests passed locally (219). Linux floor 1013, Windows expected 667, rerun pending. [Python socket](https://docs.python.org/3.12/library/socket.html) and [Winsock error codes](https://learn.microsoft.com/en-us/windows/win32/winsock/windows-sockets-error-codes-2) distinguish refusal from timeout. No actual provider requests, production changes, authority or safety relaxation.


## 2026-12-20 – FTPS documentary profile boundary and remaining activation prerequisites

[#1954](https://github.com/dahlinrobert-lgtm/Skog/pull/1954) verified merged at `0c72e1ee0d43d44438af43a8c701573be55edc78`. Corrected [Sentinel run 81](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50630098613), snapshot storage 50630098584 and customer UI 50630098653 all completed successfully. This confirms hosted synthetic Windows/Linux CI, not provider or owner-machine behavior.

Public documentary index reviewed 2026-12-20: [provider FTP page](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) (page updated 2026-11-10) identifies host ftpsks.skogsstyrelsen.se, FTPS address and download availability for newer tree-height raster from laserdata skog (2018 onward); legacy NH 2009–2016 has separate geodatasamverkan access. [Open data](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/oppna-data/) and [REST information](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/rest/) support newer product open-data classification; exact package terms, account directory exposure and project use remain unverified. No explicit provider port or explicit-vs-implicit connection mode found in reviewed indexed pages. Scheme, client recommendation and customary ports do not independently establish a server configuration. No credentials copied, no provider service connection, port guess/probe or communication. A separately documented [Atom tree-height download catalogue](https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=Tradhojd_omdrev2.xml) is an alternative documentary lead only, not a verified acquisition route or authority.

New `scripts/sentinel_reference_laser_ftps_documentary_gate.py` / `tests/test_sentinel_reference_laser_ftps_documentary_gate.py`: immutable-in-use offline report of documentary gaps, pure synthetic exact-field review and evidence-byte digest binding, fixed artificial .invalid host, explicit direct-fixture provenance per field; reject defaults/inference, unknown mode/port, legacy/broad scope, unreviewed terms, expanded operations, extra credential/approval fields and mismatched native candidate profile. Implicit TLS remains unsupported by the explicit-mode native rehearsal, even if a fixture documents it. One initial login directory MLSD only; zero CWD, RETR or retries. Even consistent artificial review remains blocked; digest binds supplied bytes, not truth/interpretation/authenticity of documents. No real endpoint dispatch or owner activation is implemented; CLI inert even with arguments. Local Python 3.12 isolated Linux: 17 new tests and 219 prior FTPS focused tests passed (236 total); Linux CI floor 1030 / Windows targeted +17 (684 expected) staged, not yet verified.

Next: (1) establish direct documentary mode and port, intended newer-product account scope and exact applicable terms; if unavailable keep HOLD and review existing public catalogue documentation (no live acquisition or automatic fallback). Do not use shared credentials until specifically approved. (2) In parallel stage inert native candidate architecture only: peer binding and bounded one control/data connection with fixed EPSV profile, production trust policy using verified TLS hostname/certificate and no fixture CA, same-context session reuse policy with no relaxation upon failure, supervised timeouts/cleanup, bounded receipts. Different provider mode would require separate rehearsal. Native test PKI is not production trust. (3) Resolve local Windows masked credential feasibility separately; no real secret input, storage or export, no environment/CLI secret fallback. Pin exact bundle and durable fresh one-shot custody only after review; no earlier consent/marker reused. (4) Fresh explicit owner approval for one initial-directory listing after all prerequisites, never download or automatically descend; separate directory evidence, small pilot selection, fresh exact local/cloud capacity and later separately approved transfer. No raster, original file, archive, OneDrive/Azure change, evaluation or publication. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert native connected-stream FTPS candidate

[#1964](https://github.com/dahlinrobert-lgtm/Skog/pull/1964) verified merged at `055e8323b144816242520988b977fa3e5729e1a1`; [Sentinel run 82](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486897), [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486782) and [snapshot storage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486922) completed successfully. Provider mode/port, account scope, exact package terms and actual rights remain HOLD; no new external documentary or live observation.

New `scripts/sentinel_reference_laser_ftps_native_candidate.py` extracts a reusable native-client boundary from the prior test-only loopback sequence, without changing historical synthetic modules/fixtures or implementing a live adapter. Only exact already connected native IPv4 TCP loopback sockets, independently supplied artificial listener port, fixed fixture TLS hostname and fixed synthetic user/password command literals. No socket creation/connect/DNS, actual endpoint, selectable commands, real credential parameter, trust-root loading or owner activation. Context must use native client policy (certificate/hostname verification, no CN fallback/keylog/SSL override environment, TLS 1.2/1.3); supplied fixture CA context is not evidence of production trust source. First seven fixed commands deliver one bounded EPSV fixture port only; no data custody before that phase. Data must match independently known fixture port and control loopback peer, distinct from control port, same native context/control session and TLS version, resumed handshake mandatory with no downgrade or retry. Exactly one initial-directory MLSD, strict prior reader budgets, positive 226/221, native TLS close_notify exchange on both channels, observed adopted descriptor closure and terminal deadline before digest/aggregate only; failure latches closed and exposes no raw data or exception text. Invalid phase/type does not accept a new socket; caller retains custody. No hard process deadline or proof of general containment from this class; fixture server and test harness supply listener ownership and separate cleanup checks. Even successful artificial receipt is blocked, never authority.

New `tests/test_sentinel_reference_laser_ftps_native_candidate.py`: 24 tests on ephemeral artificial TLS PKI and numeric loopback only (TLS 1.2/1.3, both-end session reuse normal and missing reuse rejection, untrusted certificate, EPSV mismatch, independent port binding, incorrect control port, malformed/oversize listing, negative transfer/QUIT, ragged close, stall, context/timeout/phase rejection and inert CLI). Local Python 3.12 isolated Linux: 24 new +236 previous FTPS focused tests passed (260 total); Linux CI floor 1054 / Windows targeted +24 (708 expected) staged, not yet verified.

Next: compose this exact native connected candidate (not only the older test client) with the fixed spawned supervisor, bounded receipt and hard timeout; observe native control/data stall cleanup, client/server listener closure, late/forged receipt rejection and no surviving worker. Then review separate inert production connection/trust policy and documentary mode/port/account scope/package terms; if unavailable maintain HOLD, no guessed endpoint/port/mode, automatic fallback or production trust overrides. Resolve real Windows masked credential feasibility separately; no real secret input/storage/export or environment/CLI fallback. Fresh owner approval, pinned exact bundle and durable one-shot custody required before any actual initial-directory listing. Product-directory listing, sample selection, fresh exact local/cloud capacity, transfer/archive, original file, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Native connected-stream candidate under spawned fixture supervisor

[#1967](https://github.com/dahlinrobert-lgtm/Skog/pull/1967) verified merged at `199ad3cff5a62dc6801c54f114d52b8e04f01c88`. Corrected [Sentinel run 85](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743509), [Snapshot run 2056](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743538), [Windows benchmark run 2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743633) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743514) all completed successfully. No new provider documentary or live observation.

Extended `tests/test_sentinel_reference_laser_ftps_supervised_loopback.py` in place. Exactly two fixed synthetic client variants (legacy test client and actual #1967 NativeFixtureSession), never arbitrary worker target, provider endpoint or real credentials. Parent-owned ephemeral PKI; worker numeric IPv4 loopback only, DNS guard, one independent control/data listener pair; independently observed ephemeral data port compared before connect. Native candidate owns already-connected raw sockets and returns its original complete blocked receipt (exact digest, census, nine attempts, resumed session, verified adopted handle closure and all authority fields false), not a lossy normalization. Separate expected canonical receipt includes fixture server completion/thread exit, both-end reuse, exact nine-command sequence and raw descriptor closure; parent checks exact bytes after normal child exit and deadline, no deserializing child object. Marker follows actual native _wrap return for verified control TLS or resumed data TLS; artificial stalls after those markers or complete receipt exercise external deadline/terminate/kill. Late/crash, failed transfer, wrong EPSV port, missing data reuse, authority tampering, oversize/missing receipt and failed listener refusal all held. Strengthened both clients' missing/oversize/tampered controls: require exact valid artificial receipt before injecting fault and separate marker 4; no vacuous failure. Parent observes worker exit, released process handle, bounded explicit refusal per recorded ephemeral listener; no surviving worker observed in tests, not general OS process-tree containment or proof of all handles. No native production code or existing transport rules relaxed; synthetic credentials and certificate fixtures only.

Local isolated Python 3.12 Linux: entire 260-test FTPS suite passed (47.983s); existing 20 named supervisor tests retained, 12 existing worker scenario tests and one cleanup-failure test each run both variants (13 additional native subcases, not 13 extra top-level identities). Existing invalid selector test additionally rejects non-fixture client before spawn. Ordinary Sentinel workflow bytes, benchmark pin/profile and 38 commands/708 reported Windows pass identities unchanged; new work intentionally extends existing cases without changing discovery counts or dropping legacy cases, preventing cross-PR workflow-pin drift. Historical benchmark advisory durations not measurements of this expanded workload and top-level identity parity does not measure new subcases. Hosted Linux/Windows regression and actual duration pending. No new workflow or triggers.

Next: review separate inert production connection/trust boundary with explicitly supplied documented mode/port, direct verified account scope/exact terms, strict fixed endpoint and no fixture CA, bounded resolution/peer binding and no fallback. If documentary gaps remain, keep HOLD and review existing public catalogue documentation only; no guessed port/mode, provider probes or automatic alternative. Work on masked Windows credential feasibility only with synthetic local test evidence; no real secret input/storage/export or environment/CLI fallback until separate explicit consent. Exact reviewed native bundle, durable one-shot custody and separate fresh owner authorization before any actual initial-directory listing. Product-directory listing, sample selection, fresh exact local/cloud capacity, transfers/archive, original file, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert documentary-to-connection and trust-policy rehearsal

[#1974](https://github.com/dahlinrobert-lgtm/Skog/pull/1974) verified merged at `4818333ae8d872aebb6a3212ad8abce25268a403`. [Sentinel run 87](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640700976), [Snapshot run 2060](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640700986) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640700968) all completed successfully. No new provider documentary or live observation; provider documentary mode, port, account scope, exact package terms and actual rights remain HOLD.

Extended existing pure offline `scripts/sentinel_reference_laser_ftps_documentary_gate.py` with separate `connection_policy_status` / `rehearse_connection_policy`. Prior documentary binding is prerequisite; artificial evidence digest/field/provenance checks unchanged. Read-only synthetic policy contract requires system-default-only trust source, verified certificate and hostname, no CN fallback, custom/fixture CA, certificate override, keylog, proxy or environment override, TLS 1.2/1.3, one proposed resolution/control/data attempt and no fallback. Exactly one canonical artificial IPv4 documentation-range A answer of fixed .invalid fixture host; no multiple/duplicate answers, real/public/private/loopback/IPv6 address, ambiguous or noncanonical address, selection/retry. These are fixture addresses only, not a production address allowlist. Control observation bound to exact documented fixture port/address, data to same address and independently supplied distinct numeric EPSV observation, same artificial context ID and TLS version, resumed data session required; exact field types, fixed certificate/hostname verdicts, no extra authority or credential fields. Conservative artificial timing budgets (2s resolution, 2s maximum resolution-to-control observation age, 10s total; ordered observations) are not measured provider limits or approved production settings. No resolver, socket creation, context factory, system trust loading, certificate reads, credential access, caller-provided executable or production activation. Observations supplied by tests attest no real DNS/peer/TLS/trust; symbolic context ID and certificate verdict are not cryptographic proof. Even positive synthetic policy remains blocked with all actual verification and authorization flags false, no endpoint output.

Extended 17 existing named documentary tests with synthetic policy subcases for exact documentary prerequisites, both TLS versions, IP/answer/peer/port/context/reuse and timing failures, each trust relaxation, malformed data and authority/credential additions. Positive offline tests guard socket creation, connection, DNS and TLS context construction; read-only policy mutation rejected. Local isolated Python 3.12 Linux full FTPS suite 260/260 passed (46.901s). Existing names/counts, ordinary Sentinel workflow and benchmark pins unchanged; no CI trigger or route change. Hosted regression pending. Test evidence is synthetic policy consistency, not a production connection/trust implementation. Previous runtime weights advisory only.

Next: make a separately inert production trust/bootstrap design for Windows with native system trust provenance, verify the intended certificate-loading and environment behavior locally only in a synthetic or explicitly authorized read-only rehearsal; no trust store modification or real trust loading from this module. Separately verify exact provider documentary mode/port, intended account scope and exact applicable terms; if not established HOLD, no guessed configuration, live DNS/port probe, automatic alternative or fallback. Then stage bounded fixed-endpoint resolver/connection candidate only after scope review, and independently resolve masked Windows credential feasibility, exact pins/durable one-shot custody and fresh owner authorization before any actual initial-directory listing. No real secret input/storage/export or CLI/environment fallback. Product-directory listing, sample selection, fresh exact local/cloud capacity, transfers/archive, original file, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.
