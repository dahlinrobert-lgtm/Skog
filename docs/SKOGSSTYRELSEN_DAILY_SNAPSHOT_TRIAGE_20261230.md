# Skogsstyrelsen — gemensam daglig snapshot-triage (2026-12-30)

## S1: verifierad read-only drift- och kodrevision

Main vid revision: `c374611ca9688bb762d992c9eec379ab7def512c`. #2705 verifierad mergad: båda Kungjort-workflows saknar cron och sync-jobben är PR-only. Ingen återaktivering. SKOGSKOLL_SOURCE_STATUS.md och SKOGSKOLL_DATA_OVERVIEW.md lästa tillsammans med AI_HANDOVER.md.

| Källa | Schemalagda körningar 28–30 dec (UTC-datum), alla failure | Senaste kontrollerade jobblogg | Befintlig klient |
|---|---|---|---|
| Samråd (prioriterad) | #100–102 | [#102](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52770896731): requests ConnectTimeout, port 443 | GET 90 s, tre lager |
| Återvätningsavtal | #60–62 | [#62](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52756161126): urlopen timeout efter fyra försök | urllib GET/POST 90 s, normalt fyra försök |
| Brända ytor | #69–71 | [#71](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52753930855): urlopen timeout efter fyra försök | urllib GET/POST 90 s, normalt fyra försök |
| Laserskanningsmetadata | #57–59 | [#59](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52753134088): ConnectTimeout 30 s, port 443 | requests GET/POST timeout (30,180) s |

12/12 senaste schemalagda körningar failed; endast fyra senaste jobbloggar granskade för felorsak, inte samtliga tolv loggar. Samtliga fyra befintliga Python-insamlare pekar på `geodpags.skogsstyrelsen.se`. Samråd och laserskanning visar explicit samma värd/anslutningstimeout. Timeout i de andra två är förenlig med samma transportproblem men bevisar inte exakt samma nätverksfel. Ingen ny kontakt med källan; ingen bekräftad leverantörsblockering.

Tidigare oberoende evidens i källstatus: [nätverksprobe #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48861086219) den 11 dec och lokal Windows-probe samma datum gav samma DNS/IP men GitHub TCP/TLS timeout och Windows TLS/REST HTTP 200 samt ZIP Range HTTP 206. Den 12 dec lokala create-only officiella planerad/utförd ZIP gav HTTP 200 och complete manifest. Detta är historisk åtkomstevidens, inte verifierad nutida åtkomst för de fyra lagren eller alternativ transport. Både REST och dessa ZIP-kandidater använder samma värd.

## Exekveringsgränser

- Jobbdator: använd GitHub-webb/ansluten integration för kod, loggar, syntetiska tester och PR-granskning, förutsatt arbetsgivarens IT-regler. Ingen installation, credential-hantering, rådatahämtning, privat arkivåtkomst, arbetsgivar-VPN som alternativ datahämtare, eller nätverkskringgående.
- Samråd-workflow testar på PR men gör livehämtning vid push/schedule/dispatch. Återvätnings-workflow kör insamlaren även på PR med matchande paths (publicering endast main). Brända ytor har PR-skydd för insamling; laserskanningsworkflow schedule/dispatch. Regional monitor har dokumenterad bred push-trigger scripts/**. Ändra inte dessa filer eller kör workflows i S1; isolering och triggerkontroll före kod-PR.
- Statisk kodrevision: samråd avbryter vid kastat insamlingsfel, men kan skriva resultat med partial/unknown manifest om insamlaren returnerar normalt; verifiera konsumentens completeness-gate separat. Återvätning och brända ytor avvisar tom ID-lista och ofullständigt exportantal; laserskanning avvisar tom ID-lista och kontrollerar exporterad mängd. Ingen end-to-end-verifiering av senaste giltiga baslinje, inga nya tester i S1. Ingen observation av faktisk borttagning infereras från failures.
- Inga ändringar på schema, workflow, scripts, originaldata, credentials, Azure, kostnad eller kundvisning. Ingen omkörning eller ny nätverksprobe. Tidigare regional monitor/avverknings- och privacy-HOLD samt GBIF-HOLD består.

## Nästa utvecklingsordning

1. **S2 (jobbdator):** isolerad repo-only revision av samråds completeness-gate, senast giltiga manifest/arkividentitet (endast metadata) och publicerings-/triggergränser för alla fyra; åtgärdsförslag mot PR-livehämtning och stale/failed status. Föreslå sedan specifikt offline-test i väg utan live trigger; kontrollera breda workflow-paths innan ändring. Behåll befintlig drift oförändrad tills avgränsad ändring godkänts/verifierats.
2. **S3 (jobbdator):** syntetisk test av transportfailure, ofullständigt innehåll och första baslinje; bevara senaste giltiga data, fullständig scope och inga falska borttagningar/historiska larm. Separat metadata för daglig observation vs faktisk källpublicering.
3. **S4 (separat godkännande):** nominera en begränsad, tillåten jämförelse av åtkomst från godkänd privat miljö eller officiell leveransväg; ingen live probe från jobbdator, ingen bypass, ingen rådataproduktion. Utred källans drift/åtkomstvillkor innan alternativ används. Privat värd/auktoriserad infrastruktur behöver separat rättighets-, kostnads- och integritetsbedömning.
4. **S5:** efter verifierad transport och fullständighetskontrakt, ett avgränsat samrådsprov först, därefter planerade avverkningsanmälningar enligt tidigare vinterprioritet och explicit privacy-gate; återvätningsavtal, brända ytor och laser därefter. Utförda avverkningar fortsatt lägre vinterprioritet. Ingen automatisk backfill eller kundpublicering.

S1 status: read-only revision PASS, transport/recovery HOLD. S2 kan börja utan privat dator. 

## S2: offline completeness-, metadata- och triggerrevision (2026-12-30)

#2706 verifierad mergad, main `fc644bbb46d656d0caaf04e75b62f56c1dfa3813`. Aktuell kod och metadata kontrollerade på denna commit; inga rådatablobbar, nätverksprober, workflow-dispatcher eller källanrop. S1:s tidigare uppgift om bred regional monitor push-trigger är **historisk**, inte aktuell: nuvarande `.github/workflows/monitor.yml` har enbart workflow_dispatch, main och confirm_network_ready == true. Regional HOLD kvarstår.

### Senast synlig arkiv-/manifestidentitet på main

| Källa | Metadataobservation | Arkiv-/historikidentitet (Git blob SHA, bytes; inte verifierad payload-SHA256) |
|---|---|---|
| Samråd | 2026-12-23 14:05:29 UTC, success, complete_for_configured_scope, source_total_reconciled=false, 0 punkter / 9 linjer / 12 ytor i pilotscope; 45 daterade arkivfiler | `data/samrad_snapshots/samrad_20261223T140529Z.json.gz`, 400414 B, Git blob aa7e92d850e868b51147b7a59671c6bceefed4d4; manifest anger SHA256 1a7b353fe620451ee8650f37b5eec5e43ec2d023f10d18829a602e10f3dec317, ej omberäknad. Manifestets path/bytes matchar katalogmetadata. |
| Återvätningsavtal | inget latest-report.json på main; tidpunkt och fullständighet ej verifierade | `data/skogsstyrelsen-atervatning/current.json.gz` 127832 B, 6dd32b4ed30d71c72c9e29bbd8251ce1e4be0c88; history/events.jsonl 492360 B, 9bb4aa9b8eb5efc34f5965870229f168aa693e33 |
| Brända ytor | latest-report 2026-12-02 00:23:09 UTC, 1751 förväntade/returnerade, inga missing/unexpected IDs, 0 ändringar | `data/skogsstyrelsen-brandomraden/current.json.gz` 837977 B, 2e06b6e6aecf79bd2834aa47ac19aa78bd68824; history/events.jsonl 7342 B, 4c99b1a77aa3bd58fdc6b67368d8a67ba1f6cc59. Report saknar arkivhashbindning. |
| Laser | latest.json 2026-11-26 16:27:20 UTC, 146637 features, initial_baseline, previous_snapshot=null | `data/skogsstyrelsen/laser_scan_metadata/snapshots/20261126T162720Z_53946c72a00f.json.gz` 6498496 B, 55ea606456596b5d5ecd6da6baa223dc96cd230e; exakt namn matchar latest.json. |

Metadata är inte bevis för färsk data, byteintegritet, faktisk fullständighet eller rättigheter. Laser write/PR endast vid ändrat innehåll, så latest.json är *senast arkiverad ändring*, inte nödvändigtvis senaste lyckade poll. Brända ytor rapport kan vara senare än oförändrad current; återvätning publicerar inte rapporten i git add-listan. Bevara samtliga original, inga ersättningar eller inferred deletions.

### Verifierade exekveringsgränser (aktuell main)

| Workflow | PR | Push | Schedule / dispatch | Publiceringsväg |
|---|---|---|---|---|
| collect-samrad.yml | tester | main + matchande paths: live | live | automatiserad data-PR, non-PR |
| skogsstyrelsen-monthly-source-audit.yml | tester | ingen | live, även samråd | automatiserad data-PR |
| skogsstyrelsen-rewetting-archive.yml | **tester + liveinsamling** | ingen | live | direkt main-push endast på main; always report artifact även PR |
| skogsstyrelsen-burn-area-archive.yml | tester, insamling/artifact skip | ingen | live | data-PR endast main |
| poll-skogsstyrelsen-scan-metadata.yml | ingen | ingen | live | data-PR vid changed |
| monitor.yml | ingen | ingen | endast dispatch, main + bekräftelse | separat gated, HOLD |

301 workflow-filnamn inventerade, inte alla workflowinnehåll verifierade; ingen global garanti för sökvägsisolering. Samråds workflow har både daglig och månadsvis live-väg, inkludera båda i framtida isoleringskontroll. Skilj test, insamling, bulkpublicering och rättighetsgräns.

### S2 syntetisk diagnostik: 7/7 förväntade observationer (inte 7 korrekta beteenden)

Python AST-extraktion av exakt main-funktioner `timestamp`, `samrad_snapshot_is_complete` (scripts/build_harvest_event_bundle.py) och `build_small_manifest` (scripts/collect_samrad.py), utan att importera hela insamlaren, läsa källpayload eller nätverksåtkomst. En syntetisk trelagers nollbaslinje, isolerade mutationer, inga riktiga poster. Utfall:

| Fall | Historikgate | Manifest status |
|---|---|---|
| giltigt tomma lager | true | success |
| partial lager | false | partial |
| geometry_error=1 | false | partial |
| fetched=1, pages=1, in/out=0 | false | **success (gap)** |
| fetched=-1, outside=-1, pages=1 | **true (gap)** | **success (gap)** |
| pages=True | **true (gap)** | **success (gap)** |
| top-level status=partial, lager success | false | **success (gap)** |

Historikbyggaren skippar snapshots som historikgaten avvisar, och bygger stabila versioner utan att tolka frånvaro som cancellation/deletion/completion. Men manifestgaten är svagare än historikgaten; båda accepterar vissa ogiltiga typer/värden. Collector main skriver latest/manifest och returnerar 0 om collect returnerar normalt även med partial status. Därför är partial-diagnostik inte strikt skild från latest. Ingen påvisad faktisk falsk borttagning eller felaktig aktuell snapshot; detta är syntetiskt reproducerade risker. Ingen full integrerad testsvit körd.

### Nästa S3, inom fortsatt jobb-PC/offline-gräns

S3a: separat syntetiskt regressionstest med de sju fallen och strikt icke-negativa heltal (bool exkluderas), scope/lager-/count-rekonsiliering, top-level success och samstämmiga manifest/history-gates. Bevara legitimt tomt lager. Första isolerade test-PR ska inte ändra live-collector, publiceringsfiler eller trigga samråd-push; inventera samtliga relevanta workflow-paths innan placering (alternativt rent lokal testrepetition innan PR).
S3b: nominera liten separat workflow-PR: återvätning insamling/report endast schedule eller explicit main dispatch, PR endast tests; samråd push endast tests (behåll cron, manuell main dispatch, månadsgräns). Kontrollera event/ref-matris och befintliga tester utan att dispatcha, ingen uppstart/ny liveprobe. Förändringen kräver verifierad triggerscope och review/merge; inga sådana ändringar i S2.
S3c: skilj last_attempt, last_success och last_complete_archive från källans publiceringstid; fail/partial explicit diagnostik utan att flytta senaste giltiga baslinje, inga false deletes eller retroaktiva larm. Testa syntetiskt med stale success och första baslinje, därefter S4 separat godkännande.
S2 metadata-/triggerrevision genomförd, syntetisk diagnostik reproducerad; gates ej reparerade, transport/real-data HOLD. 

## S3a: isolerat strikt completeness-kontrakt (2026-12-30)

#2707 verifierad mergad vid `9b8e8e60a027a6f1f085b313cfbaa986ce728e81`. Rehearsal-kandidat och unittest i [snapshot-rehearsals](snapshot-rehearsals/). Avsiktligt ej importerade i scripts, tests/ eller workflows; ingen driftsättning. Kandidaten har en gemensam ren beslutsfunktion för history eligibility och manifeststatus: exakt tre lager, explicit source/status, tidsstämpel med tidszon, scope_hash som icke-tom sträng, sex icke-negativa heltalsräknare per lager (bool exkluderas), list-/feature-object-typ, in-scope antal mot listlängd, fetched = in + outside, noll sidor endast vid noll fetched, inga geometry errors/missing. Detta är strukturell fullständighet för konfigurerad scope, inte nationell källtotal/leveransverifiering. Scope-hashbindning, geometrivalidering, dedup/identiteter, faktisk archive-integritet och historisk kompatibilitet på riktiga arkiv återstår och kan inte infereras här.

Lokalt Python 3.12.16: `python -B test_samrad_s3a_contract.py`, 16/16 unittest-metoder PASS, inklusive 108 subtestkombinationer (3 lager × 6 counters × 6 felvärden), de sju S2-fallen, korrekt tomma lager och giltig utanför-scope, ingen mutation, samt en ren in-memory modell där invalid attempt inte ersätter previous. Testet av modellen är inte verifiering av befintlig filskrivning/atomicitet eller serving. Ingen faktisk history/manifestfunktion har ändrats eller ersatts. Testad med syntetiska objekt, ingen import av nätverk/collector, inga rådatablobbar, workflow-dispatcher, beroendeinstallationer eller nya källanrop.

Aktuell main-workflowkatalog 301 namn inventerade; åtta relevanta triggerfiler lästa (samråd daglig/månadsvis/inventory, återvätning, brand, laser, regional och nationell monitor); inga ändrade docs-paths träffar deras pathfiltrerade PR/push. Inte global verifiering av alla 301 innehåll. Ingen CI autoaktivering av kandidaten skapad. S3a kandidat PASS, integration och transport fortsatt HOLD.

Nästa S3b: isolera PR/push-test från live, först explicit guard-matris och kontroll av workflow-paths och befintliga tester. Föreslå liten separat guard-PR för återvätning och samråd, schema kvar; ingen live-integration av S3a förrän triggergräns verifierats och kompatibilitets-/syntetisk regressionsplan finns. S3c: separera last attempt/last success/last complete archive och atomisk pointerväxling; bevara original, tyst första baslinje, inga false deletes. S4 fortsatt separat ägargodkännande för transport.

## S3b: isolera live-steg från PR/push (2026-12-30)

#2709 verifierad mergad. Initial main `0e21a094aaf1e0cfd8a435927edb07710c9ad7b2`, branch base `f4d78e7d7035bc2e68c365ef094919530b39bba9` efter parallell Älgdata-dokumentation; exakt senaste handover bevarad. 301 workflow-namn/blob-SHA oförändrade från S3a. Tre workflows ändrar endast 11 stegvillkor: collect-samrad.yml (3), skogsstyrelsen-rewetting-archive.yml (3), skogsstyrelsen-monthly-source-audit.yml (5). Samtliga live-steg kräver `github.ref == 'refs/heads/main' && (github.event_name == 'schedule' || github.event_name == 'workflow_dispatch')`; två report-steg behåller always() med samma event/ref-guard. PR och main-push kan därmed testa men inte göra dessa live-steg; annan ref/tag dispatch blockeras. Cron, event/path-triggers, teststeg, concurrency, permissions, source code, data-paths och publiceringskommando oförändrade. Månadsvis audit behåller sitt schema och får explicit main-gate, inga föregående HOLD upphävs.

Offline [guard test](snapshot-rehearsals/test_s3b_workflow_guards.py) med befintlig PyYAML 6.0.3 BaseLoader: 11 steg × 7 events × 5 refs × 2 prior states = 770 subtests PASS. Exakt villkorssträng och cron/trigger/teststeg verifierade, restricted model över parsad villkorssträng (ej faktisk Actions-runtime). Jämförelse av de tre parsade workflows före/efter med step-if borttagna visar likhet. Återvätningens befintliga enhetstester 5/5 PASS med syntetiska fixtures. Första statiska körningen upptäckte dubbelguard vid patchgenerering; fixad före commit, slutlig matris PASS. Samråds fulla suite ej lokal (requests saknas); ordinarie PR-teststeg kvar. Ingen global 301-workflow safety-garanti. Report upload kan ske efter misslyckad legitim livekörning; den är inte bevis för färsk/fullständig data. Inga nya källanrop, dispatch, installationsåtgärder eller snapshotdata.

Efter merge: kontrollera att eventuellt Samråd main-push-run endast testar, PR-runs visar live-steg skipped och ordinarie scheman finns kvar. Verifiera hosted CI före S3c. Nästa: avgränsad integration av S3a completeness-gate för samråd, separat last_attempt/last_success/last_complete_archive, skydda senaste giltiga baslinje vid partial/fail och verifiera historisk kompatibilitet syntetiskt utan riktiga arkiv; fil-/pointer-atomicitet separat. Ingen live-omkörning, ny åtkomst eller kundpublicering; transport HOLD.

## S3c1: samråd collector completeness + preserve-on-failure (2026-12-30)

#2711 verifierad mergad vid `4d3a73642d9c06cbb6ddcdfec044a6b25b58ea1a`. Hosted PR [daily](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52803851952), [monthly](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52803852200), [rewetting](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52803852179) success, samtliga 11 live-/report-steg skipped. Post-merge [daily main push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52804085596) success, test success och tre live-steg skipped. S3b effective.

S3c delas för att historikbyggarändring matchar inventory-samrad-archives.yml som vid PR läser verkliga arkivfiler. S3c1 integrerar S3a:s rena assess i scripts/samrad_completeness.py och collector/manifest; samma funktion stoppar main före snapshot/current/manifest write om partial/invalid, exit 1 med status och begränsade reason codes + attempt time i stdout. Befintlig exception failure exit 1 kvar. Manifest har completeness_reason_codes; per-lager status härledd från reason codes inkl globala fel. Giltiga tomma lager accepteras; source_total_reconciled förblir false. Två redan isolerade daily/monthly workflows får modul-path i befintliga path-filters så framtida ändringar testas, ingen Änderung av cron/guards/live-job. Inga produktionsdata, faktisk arkivläsning eller manuell omkörning.

Lokalt 16/16 S3a unittest med import riktad till nya produktionsmodulen, inklusive 108 counter-subtestkombinationer. 6/6 utvalda faktiska collector-testmetoder körda via AST-extraktion av exakt kandidatens main, manifest, filskrivnings- och hashfunktioner (requests/pyproj/shapely inte importerade; full suite ej lokal). Syntetisk valid write i TEMP matchade latest, arkivstorlek och SHA256; partial och simulerad transportfailure återgav exit 1 och byteexakta previous latest/manifest/archive, ingen ny arkivfil. Båda YAML parse PASS. Testerna tillagda i befintlig test_collect_samrad.py för hosted CI. Full suite, event bundle och verkliga arkiv ej omverifierade. Giltig snapshot använder befintlig sekventiell pointer-write (inte cross-file atomic); tidig failure bevarar previous, ingen garanti för avbrott mellan två lyckade pointer-writes eller arkivnamnskollision. Ingen beständig last_attempt-pointer implementerad, endast stdout partial. Inga falska borttagningar verifierade i syntetiskt failure-fall, ingen verklig release eller rättighetsändring.

Nästa S3c2: granska inventory-triggern och definiera isolerad syntetisk compatibility-guard för historik/manifest så strikt gate inte tyst tappar gamla observationer. Ingen automatisk rebuild över råarkiv innan lämplig åtkomst-/scope-bedömning. S3c3: separat atomisk publicerings-/freshnessmodell (last_attempt vs last_success/last_complete_archive, collision-safe create), regression vid avbrott efter archive-write. S4 transport HOLD, S5 först efter verifierad tillåten anslutning och fullständighetskontrakt. S3c1 PR CI inväntas.

## S3c2: gemensam history-gate och kompatibilitets-HOLD (2026-12-30)

#2712 verifierad mergad vid `357a5144e48d9ba0c06bab5e71f2ab3e445693ae`. Hosted [daily PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52804888236), [monthly PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52804888182), [snapshot storage PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52804888326) och [UI PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52804888330) success; daily/monthly live-steg skipped. Post-merge [daily push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52832396647) success, tester success och live-steg skipped.

S3c2 integrerar samma assess från scripts/samrad_completeness.py även i history eligibility. Äldre gate frysas oförändrad som separat compatibility predicate. Om ett snapshot var eligible enligt gamla gate men avvisas av strikt gate, höjs ValueError compatibility HOLD och rebuild avbryts före eventfilens write. Nytt partial/failed eller redan icke-eligible snapshot fortsätter att exkluderas som tidigare utan absence evidence. Giltiga snapshots fortsätter med befintliga event-ID/observationer; ingen policy för borttagning ändrad. Inventeringsreport visar strict_reason_codes, legacy_gate_complete, compatibility_hold utöver tidigare diagnostics; en sådan HOLD är inte ett beslut att ta bort ett event.

Inventory-workflow har fortsatt PR-tester, men verklig archive inventory och report-upload kräver explicit workflow_dispatch från main med confirm_archive_inventory=true (default false). Ingen dispatch utförd. PR checkout kan fortfarande innehålla befintliga repo-data, men inventory-steg för verkligt arkiv är spärrat; syntetiska tests använder TEMP. Ny common module ingår i inventory path-filter. Originaldata, eventfil, övriga workflow-scheman och kundpolicy oförändrade.

Lokal verifiering: Python AST-extraktion av exakt kandidatens builder/inventory-funktioner (utan geospatial imports/full suite), 10/10 utvalda unittest-metoder PASS inklusive fyra compatibility-mutationer (negative, bool, naive timestamp, extra layer), partial skip, invalid zero-page, inventering av syntetiska gzip-fixtures och main failure med tidigare bundle byteexakt bevarad. Main-test använder mock build_bundle som anropar verklig build_samrad_history, ingen komplett produktionsrebuild. YAML parse och 36 modellerade event/ref/confirm kombinationer PASS, default false bekräftad. Full hosted suite/PR skip-evidens kvar, faktisk historisk paritet ej verifierad; ingen verklig arkivinventering, källanrop eller rådatahämtning. Ingen warrant att historiska snapshots passerar den nya gaten; vid mismatch ska rebuild stoppa, inte tyst tappa events.

Nästa S3c3: atomisk publicerings-/freshnessmodell med last_attempt, last_success och last_complete_archive; kollisionssäker create-only, simulerat avbrott mellan archive och pointer. Därefter separat nominerad read-only compatibility-audit i godkänd miljö innan real-data transport/prov (S4/S5). Ingen manuell archive inventory utan separat godkännande.

## S3c3a — create-only archive and single-pointer interruption rehearsal (2026-12-30)

#2714 merged; five PR workflow conclusions success. Daily push [52834605384](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52834605384) tests success and collect/build/PR steps skipped. Inventory PR actual archive read/upload skipped. Other push event-bundle/UI success; snapshot storage push queued at observation. Real historical compatibility not established.

Collector write_snapshot delegates to create_archive: deterministic gzip, temporary sibling fsync, atomic hard-link create-only, exact byte replay allowed, differing existing archive fails closed (including incompatible older gzip bytes), no destructive overwrite. Unsupported hard links fail closed. Existing archive naming and JSON payload unchanged; gzip encoding can differ from legacy bytes. No change to source URL, scope, cron, event policy, or rights. New test demonstrates collision preserves previous archive, latest and manifest byte-for-byte. Existing sequential latest/manifest publication remains non-transactional; this is not a full freshness/pointer fix.

Isolated standard-library candidate state tracks last_attempt, last_success and last_complete_archive (name/size/SHA256); a complete strict-gate snapshot commits a single JSON receipt via atomic replacement only after archive verification. Failed/partial attempts preserve last success. Injected interruption before pointer commit retains old pointer and orphan; exact replay commits the same archive. First state has no baseline, scope/stale and terminal attempts rejected. Single-writer synthetic model only; not wired into current collector, history or customer readers. No cross-run lock/CAS, migration, crash/power-loss guarantee, remote or real-archive validation claimed.

Local Linux: 11/11 new standard-library tests PASS; 6/6 selected existing/new collector tests PASS using AST-extracted exact collector functions (geometry dependencies unavailable, full suite not run); two YAML files parsed. Existing daily and monthly CI now include new test and path triggers; live gates unchanged. Hosted CI pending for this PR. No new source or archive access, workflow dispatch, data write or release.

Next S3c3b: audit all consumers, define single authoritative receipt and migrate compatible readers with legacy recovery, stale/partial diagnostics, and independent concurrency guard; verify old pointer preservation and initial-baseline behavior on synthetic data. Then separately approved read-only real archive compatibility audit, S4 transport qualification and S5 controlled live recovery. Keep production source HOLD until relevant evidence/gates pass.

## S3c3b1 — pinned legacy preflight and committed reader (2026-12-30)

#2716 verified merged at `99d28211aae879877dfbdbeeef397acf33be962a`. Four PR workflow conclusions success, [daily](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52835494762) and [monthly](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52835494746) tests success and live collection/build/publication steps skipped; [daily push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52836266686) success/live skipped.

Consumer audit: connector code search returned an older index (`d54c0712`), so matching code was reopened at pinned current main; coverage is targeted, not exhaustive. scripts/build_harvest_event_bundle.py uses dated archive glob plus latest fallback when no history; a staged but uncommitted gzip could therefore enter history if integrated naively. scripts/inventory_samrad_snapshots.py inventories dated files, not a publication authority. Daily and monthly use separate concurrency groups and PR branches; local hard links/single-pointer replacement do not ensure cross-run CAS or prevent conflicting PR bases. Existing PM-033 custody/receipt/writer/SQLite ledger and offline latest-pair checks must be reused, not replaced. Earlier pair mismatch and retained original repair documented in .github/ci/daily-delta/SAMRAD_LATEST_COHERENCE_20261226.md and SAMRAD_REPAIR_MAIN_AND_REGIONAL_CUSTODY_20261226.md; no real archive or current pair read/replayed here.

New scripts/samrad_snapshot_reader.py: candidate reader accepts one exact committed archive from explicit state only, validates strict receipt shape, expected scope, observation/order, name/size/SHA, bounded gzip/JSON, native counters and existing validate_payload; no scan or implicit fallback. Last attempt and caller-selected age policy are separate; an older complete observation remains stale after failed attempt. No-baseline yields no payload, not deletion. Legacy migration preflight requires independently authenticated SHA-256 pins for manifest/latest/gzip, exact archive/legacy rendering and scope; rejects existing state or mismatched latest even if pins match. Returns candidate only, never creates a receipt, invents attempt, or writes history. Existing protected receipt/ledger remains independent authority. Candidate publish_complete now reuses the same payload guard before archive creation (native counter mismatch reproduced and rejected), live create_archive unchanged. Reader assumes immutable checkout/quiescent writer; no hostile concurrent filesystem guarantee or authenticated state pin claim.

12/12 new synthetic reader tests, 11/11 updated state/archive tests and 18/18 existing archive receipt tests (including synthetic separate git reader + ledger) PASS locally, 41 total. Daily/monthly CI adds reader tests and relevant path filters; live conditions/schedule unchanged. Hosted PR suite pending. Production collector state publishing, history membership, legacy mirrors and separate cross-run coordination are NOT activated. No actual source/archive access, manual dispatch, customer publication or data writes. Next S3c3b2: integrate validated candidate with explicit committed history membership (reuse protected archive seed/receipt ledger, no orphan glob admission), pinned legacy baseline and cross-run head/tail CAS; ensure both producer workflows use same safe handoff, preserve all original history and first-baseline no alarm. Then S3d separately authorized actual archive compatibility audit, S4 transport qualification (original upstream timeout unresolved), S5 bounded live recovery.
