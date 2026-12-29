# P0.6A – valt privat avverkningsanmälansprov; samlad dokumentär förhandsgranskning (2026-12-29)

**Ägarbeslut:** efter [#2652](https://github.com/dahlinrobert-lgtm/Skog/pull/2652) (verifierat mergad, PR-head customer UI success) väljer ägaren uttryckligen Skogsstyrelsens avverkningsanmälningar som pilot, dvs P0.6 kandidat A. Ägaren uppger därefter att han sitter vid jobbdatorn eller saknar tillgång till den privata datorn. Detta är inte ett nytt råbytes-/körnings-/moln-/publiceringsgrant. Föreslagen exakt befintlig historisk snapshot, Boden, max 20 privata minimerade visningsposter enligt PM-035 032B/032; privat dator krävs. **HOLD före faktisk läsning: device/residency/qualified evidence pending. 0/20 verkliga poster.** Ingen ny källinhämtning, kontakt eller åtkomst via alternativa kanaler.

## 1. Återanvänd exakt redan mergad väg; inte ny pilotpipeline

- [031/032](PM_035_REAL_HARVEST_ARCHIVE_PREFLIGHT_20261226.md): metadata-PASS, en separat tidigare godkänd OneDrive raw-fetch 26 dec gav HTTP 403/accessDenied/serviceReadOnly; inget innehåll, 0/20, mandat förbrukat. Ingen retry/fallback eller slutsats om saknad/korrupt fil.
- [032 projektor](PM_035_LOCAL_HARVEST_PROJECTION_20261226.md) + [032B owner-local preflight](PM_035_LOCAL_HARVEST_OWNER_PREFLIGHT_20261226.md) + [GD9.2b](SKOGSSIKT_STORAGE_ROLE_AND_CUSTODY_PLAN_20261227.md) innehåller samma avsedda privata Windowsrutt, inte ytterligare syntetisk utvecklingskedja. Först 032B metadata/code-only, sedan separat realdata-körningsbeslut, sedan 033 separat output-/visningsacceptans. Main på #2483 merge har nu återverifierat båda push-flödena success (Snapshot 52020868453, UI 52020868516).
- [PM-035 real-data bridge](PM_035_EVENT_ROW_AND_REAL_DATA_BRIDGE_20261226.md) och [P0.6](SKOGSSIKT_SHARED_FIELD_PRIVACY_P06_PILOT_READINESS_20261229.md) matchar en källa först. Ingen J01/J02/fastighetskoppling, diarier, Sentinel, GIS/kartmarkör eller kundrelease. Befintliga original och historik oförändrade; inga falska borttagningar eller baseline-larm.

## 2. Utförd dokumentär kontroll, exakt historisk källa

Produkt: Yttre gränser för avverkningsanmälda områden. Käll-ID `skogsstyrelsen.harvest_notifications`, produkt-ID `skogsstyrelsen.avverkningsanmalan`. [Main manifest](../data/national/latest-manifest.json) har samma Git-blob `ba0a90671f0ac33802a8630f54f50f04111fba2d` som 031, schema 2, nationellt where 1=1 utan spatialfilter; snapshot `20261202T180727Z`, observerad `2026-12-02T18:07:27.261546Z`, 133809 poster, complete/inventory_stable, två inventeringar. **536/536 rapporterade batchrader** jämförda: sekventiell numrering, lika requested/returned/unique counts och ID-hashpar, samtliga tre summor 133809, inga rapporterade missing/unexpected/transfer-limit flags. Canonical state SHA matchar historiskt census och manifest, head path oförändrad. Detta är dokumentär rapportkonsistens, inte nytt bevis för rå ID, faktiskt urval, aktuell täckning eller färskhet; latest attempt nu ej verifierat, den exakta äldre generationen används som historisk observation och aldrig "nyaste aktuella händelse".

[Historiskt census](NATIONAL_ARCHIVE_CENSUS_RECEIPT_20261219.json) COMPLETE/HOLD: canonical `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, export 319998857 byte SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`. 031 dokumenterar tidigare ZIP 103771805 byte, SHA-256 `c6d40a95259fd342d91a3777070393a029f8d8d4995666b3df00d0a1879f76d3`; historisk tidigare Boden 939 polygon-typ-poster, inte aktuell verifiering. Exakt tidigare privata ZIP:s nuvarande residency/identity **okänd**, ej hämtad, öppnad eller hashad.

## 3. Verifierad oförändrad kandidat och faktisk läsram

- Mergad [projektor](../scripts/pm035_local_harvest_projection.py) och [test](../tests/test_pm035_local_harvest_projection.py) hämtade från main med exakt Git-blob `f800924a7015f66a485f3f98d73699d706590a5f` / `3abdde2b1f25b19c25ef53e3c7fda921234d5153`; lokala kopior matchade båda Git-blob och tidigare SHA-256 `c97d2127114ec0414b216ada8ce730823ce1ddac6cce9e256420fa2312c6e530` / `9d8151947898ac70b0d08b7103025ec2407877409c67f07c29a1c1f5ad74d1b4`.
- Exakt befintliga 18/18 riktade syntetiska Python 3.12.16 tester omkörda PASS, compileall PASS. Inert CLI utan path/flagga: exit 2, fast HOLD separate_owner_approval_required och 0 projected_rows, ingen verklig fil. Ingen ny kod eller nya syntetiska teststeg. Ingen faktisk Windows-/native-/timeout-/minnes-/offline-isolationsverifiering.
- **Rå input är INTE max 20**: verifierad kod läser/hashar hela pinnade ZIP-filen, kontrollerar tre medlemmar, läser de två metadatafilerna (vardera högst 65536 B) och hela JSON-medlemmen (exakt 319998857 B; läsbegäran pin+1), parse i minne, full canonical hash, kontrollerar alla feature-properties och kommun-/polygon-typscope mot historiska 939. Ingen ZIP-extraktion eller ny outputfil i kandidat; källan skrivs inte. Ingen bevisad hård total fysisk läsbytegräns, hard RSS eller hela-process-livscykel/tidsgaranti; ZIP läses åter för tolkning efter hash. Logiska medlemstak, 8 GiB fri RAM-guard, 540 s kooperativ check/600 s subprocess-timeout är inte OS-hård isolering. Scope för föreslaget första privatprov måste uttryckligen täcka **nationell mottagning/materialisering** av just denna tidigare redan residenta arkivversion och privat visning i en kommun. Inget sådant godkännande nu. Går det inte att motivera nödvändigheten/avskilja faktiska råbytes-, resurs- och riskgränser HOLD; inte köra ändå eller dölja full input bakom 20 rader.
- Vid full intern kontroll producerar kandidaten högst 20 lokala rader, identiska förutom lokalt ordinalt nummer: Boden, anmälan, källa, historiskt observationsdatum, notification_date/area null, execution unknown. Ingen rå ID, geometri, fritext eller postlänk; inga larm. Lokalt diagnostiskt objekt har även snapshot och verifierade käll-/kommuncounts; **hela objektet får inte kopieras ut**, inga externa AI-/Git-/Library-/UI-utskrifter; separat granskad minimerad metod för resultatöverföring krävs. Det är riktiga källbaserade radsurrogat vid framtida PASS, inte 20 distinkta fullständiga händelsebeskrivningar, inte geometri-QA, aktuell täckning eller kunddata. Inkomdatum och AnmaldHa får inte uppgraderas från null utan separat faktisk fält-/länknings- och semantikgranskning. Kvalitativ riskbedömning kan motivera en annan exakt avgränsad profil senare, inget numeriskt anonymitetsantagande.

## 4. Samlat evidensläge för A – inga påstådda rättsliga avgöranden

Dokumentär produktspecifik CC0-bedömning daterad 12 dec enligt [rättighetsmatris](rights-and-restrictions-matrix.md), aktuell villkors-/produktversionsbindning ej nyverifierad. CC0-dokumentation är inte påstående om automatisk dataskyddsklarering eller att rådata är icke-personuppgift. Följ tydliga licens-/villkorskrav; övrig risk bedöms kvalitativt för exakt privat operation. Ingen ny legal bedömning eller extern rådgivning här.

| Krav ur P0.6 | Dokumentär progression för A | Återstår före faktisk 032 |
|---|---|---|
| controller_and_role | Ägaren har valt A, avsedd mottagare privat ägargranskning | Faktisk ansvarig/operatör/biträden, roll- och rättighetsbekräftelse |
| purpose_and_necessity | Avgränsad historisk korrekthets-/visningskontroll, en källa, 20 preview-rader | Kvalificerad nödvändighet även för hela nationella mottagningen, mindre ingripande alternativ och faktisk fältnödvändighet |
| identifiability_and_join_risk | Projektorkod utesluter ID, fritext, geometri, datum/areal i visning | Faktiska mottagna råfält, geometri/länkning, kumulativ exponering och lokal diagnostik / riskbedömning |
| source_rights_and_method | Exakt produkt, tidigare villkorsdokument, snapshot och historisk exportpin | Aktuellt tillämpligt villkors-/versions-/metodunderlag för privat original och avsedd läsning; separat rights review |
| lawful_basis_or_documented_non_personal_scope | Ingen ny vald grund | Kvalificerad bedömning av exakt faktisk rå och härledd behandling |
| article_9_10_screen | Urvals-/minimeringskod är inte faktisk innehållsscreening | Kvalificerad screening av faktisk och potentiell rå exponering |
| retention_and_review_date | Original oförändrat, projektor ingen outputfil | Beslut om faktiskt handhavande, minne/loggar/kopior och retention/omprövning/städning samt backup/recovery |
| access_security_and_recipients | Historiska pin, syntetisk test-PASS, privat/offline avsikt | Privat dator ej tillgänglig nu; residency/runtime/RAM/disk, isolering/egress, fysisk resursram, oberoende aktuellt ankare/custody, granskad outputgräns |
| transparency_and_rights_workflow | Ingen extern mottagare eller ny kundrelease vald | Faktisk tillämplighets- och arbetsflödesgranskning |
| impact_assessment_screen | Ingen legal slutsats från syntetiska tester | Kvalificerad risk-/konsekvensscreening för faktisk behandling |
| independent_approval_and_revision | Ägarens pilotkandidatbeslut nu registrerat | Kvalificerad oberoende granskning och **separat exakt engångsbeslut** innan rå läsning |

Inga elva faktiska krav verifierade/stängda här. Detta är en sammanhållen arbetskö, inte elva kod-PR. De tidigare P0.5a/P0.2c statusarna ändras inte; 15 actual display flags false, J03–J07 inga positiva rader. P0.3c/P0.5b.2 gemensam rollback med stale expectation, P0.4b cumulative disclosure och P0.5b.3 post-lock external visibility kvarstår; faktiskt oberoende custody och räckvidd ska kvalificeras för privat scope och separat för all senare kundrelease.

## 5. Uppdaterad ordning och konkret stopp

1. **P0.6A/032B:** kandidat vald, repo-dokument/kod/manifest preflight utförd, aktuell owner-device-disposition jobbdator/privat dator ej tillgänglig; pausa privat fil- och runtimearbete. När privat dator tillgänglig, bekräfta (endast ja/nej/vet ej, inga paths eller filer till chatten) att exakt tidigare ZIP redan finns lokalt utan synk/recall. Ingen öppning/hash/kopiering/hydration/hämtning. Följ 032B code-only pin, befintlig Python 3.12, verifierad fast disk, minst 8 GiB fri fysisk RAM och 1 GiB fri disk, offline möjlig. Före actual run behöver dessutom ovanstående kvalificerade bevis och konkret hård kontroll-/resursbedömning; om saknat HOLD. Ingen installation, policybypass eller användning av arbetsgivarens dator/miljö.
2. **P0.6A/032:** därefter och endast efter separat godkänd exakt råinput/åtkomst/1 försök/10 min/max20 Boden, granskad offline host och outputgräns, privat ägarlokal körning. Detaljerad aktiveringsinstruktion ej given. Ingen retry/fallback/migrering/ny Azure-, OneDrive- eller Drive-åtkomst/kostnad. Privata bytes och resultat stannar lokalt. Vid avvikelse eller oklart läge STOP/HOLD.
3. **P0.6A/033:** separat granskning av minimerat verkligt resultat och privat visningsacceptans. Om 032 godkänt men endast identiska radsurrogat, utvärdera exakt ytterligare fältbehov före utökning; inga automatiska försök eller verklig publik UI. Kundrelease, J01 och diary B/C oberoende.

Ingen generisk ny syntetisk utveckling krävs bara för att privat dator saknas. Fortsätt andra oberoende jobbdatoruppgifter eller vänta på konkret preflight-bevis; nytt dataåtkomstbeslut krävs om alternativ transport föreslås. Ingen ny myndighetskontakt; Life2Taiga paus, diary B offline och övriga faktiska HOLD kvarstår.

## Dokumentkontroll

Tre obligatoriska main-filer lästa på `c7656ba2d9ed071d000d70078da30f3295342a00`. Exakta lästa dokumentära/kod-/manifestblobbar:

- `docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P06_PILOT_READINESS_20261229.md`: `bc8d5442184a2bb118992cb37234a46a0c7679ed`
- `docs/PM_035_EVENT_ROW_AND_REAL_DATA_BRIDGE_20261226.md`: `3db6aadb4801923e0ae240f8e1ffbf14dcf36bcd`
- `docs/NATIONAL_ARCHIVE_CENSUS_RECEIPT_20261219.json`: `e264fecb7f2db3fe9c8d212dbba7112765d3b077`
- `docs/rights-and-restrictions-matrix.md`: `0180dea06e8107d6a62205acc8516b5c42c889f9`
- `docs/PM_035_REAL_HARVEST_ARCHIVE_PREFLIGHT_20261226.md`: `a6d21bc81fefcfff152f781e61c68b1c0a474193`
- `docs/PM_035_LOCAL_HARVEST_PROJECTION_20261226.md`: `25f707c534782740bc4813d5bb04523944af4e3c`
- `docs/PM_035_LOCAL_HARVEST_OWNER_PREFLIGHT_20261226.md`: `7d53618036218d8bce892e4fd4210f3a37b7e7cb`
- `docs/SKOGSSIKT_STORAGE_ROLE_AND_CUSTODY_PLAN_20261227.md`: `8247f8d0e390d1a8b506ef774bd8babe0a87f56c`
- `docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P05A_V1.json`: `f0c6e9c05df60c20488cdcb329106dc95b30a755`
- `data/national/latest-manifest.json`: `ba0a90671f0ac33802a8630f54f50f04111fba2d`
- `scripts/pm035_local_harvest_projection.py`: `f800924a7015f66a485f3f98d73699d706590a5f`
- `tests/test_pm035_local_harvest_projection.py`: `3abdde2b1f25b19c25ef53e3c7fda921234d5153`

Nio direkta metadata-/pin-/censuskontroller PASS; 536 batchrader jämförda; 18/18 oförändrade riktade tests PASS, compileall PASS, default HOLD. 23 observerade öppna PR sets, nio äldre handover-only REVIEW, inga observerade andra målöverlapp; advisory, inte atomisk reservation. Full central handover tilläggsvis bevarad. SOURCE_STATUS/DATA_OVERVIEW oförändrade eftersom ingen ny käll-/dataoperation. Ingen ny faktisk data, privat lagring, workflow/dispatch, programändring, kostnad eller auto-merge.
