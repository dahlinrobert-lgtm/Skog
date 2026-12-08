## 2026-12-08 – Monitor #746 godkänd; omnumrering av utförda avverkningar identifierad

- Regional forest-change monitoring validation [#746](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48159039297) avslutades `completed/success` på main-commit `2ccaaedaa87ea828164cfb9f817738d6a0407d4b`. Samtliga monitorsteg passerade: historikåterställning, monitoranalys, datasetbygge, snapshot av utförda polygoner, notifikationshistorik, förändringsanalys, event bundle, historikpersistens och snapshot-PR.
- Körningen skapade/uppdaterade den automatiska data-PR:en [#1137](https://github.com/dahlinrobert-lgtm/Skog/pull/1137). Den är fortfarande öppen och får **inte** mergas innan nedanstående ID-omnumreringsproblem är korrigerat och ett nytt snapshotförslag har granskats.
- Jämförelse av kompletta utförda-avverkningar-inventeringar `2026-12-08T16:48:29Z` och `2026-12-08T21:15:12Z`: båda har 1 631 features och samma query-scope-fingerprint. ID-jämförelsen rapporterade 1 057 nya och 1 057 saknade ID:n. Innehållsfingeravtryck exklusive GeoJSON `id` och ArcGIS `OBJECTID` matchade däremot samtliga 1 631 poster exakt, inklusive attribut och geometri. Detta verifierar att skillnaden i dessa inventeringar beror på omnumrerade OBJECTID, inte på 1 057 verkliga tillägg/borttagningar.
- Den senaste arkivövergången gav 27 `new_completed_detection_overlap`-händelser enbart på grund av ID-omnumreringen. Händelserna får inte tolkas som ny skogsförändring.
- Korrigerings-PR [#1158](https://github.com/dahlinrobert-lgtm/Skog/pull/1158) är öppen på branch `fix/completed-harvest-objectid-renumbering-20261208`. Den lägger till innehållsbaserad avstämning över OBJECTID-omnumrering, redovisar `rekeyed_ids` separat och filtrerar identiska omnumrerade poster från evidensövergångar. Verkliga innehålls-/geometriförändringar och befintliga scope-/baseline-skydd behålls.
- PR #1158:s [Completed snapshot storage tests #48174488467](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48174488467) och [Test completed evidence transitions #48174488386](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48174488386) är `completed/success`. Den bredare [Snapshot storage tests #48174488204](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48174488204) kör fortfarande hela testsamlingen vid senaste kontroll.
- Ingen ny monitor-livekörning, ny källhämtning, Azure-write eller kundpublicering har utförts efter #746. Befintliga arkiv och originaldata är oförändrade.
- **Nästa konkreta steg:** invänta grön #48174488204 och slutför granskning/merge av PR #1158. Merge på main ska utlösa monitor-workflowen via ändringen under `scripts/**`; kontrollera därefter att PR #1137 uppdateras med `rekeyed_ids` i stället för falska nya/saknade objekt och att de 27 falska evidenshändelserna försvinner. Mergas inte PR #1137 innan denna kontroll.

---

## 2026-12-08 – Sentinel acquisition-group coverage: metadata-only liveverifiering #6 godkänd

- Manuell [Sentinel planned-harvest STAC metadata pilot #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095) kördes från `main` på commit `b18e0b5b7af094a3c37d15624465f04a58ce1644` och avslutades `completed/success` 2026-12-08 21:48:47 UTC. Jobbet `probe` passerade checkout, Python 3.12.16, beroendeinstallation, metadata-probe och artifact-uppladdning. Bekräftelsesteget var `skipped` eftersom bekräftelsevillkoret var uppfyllt.
- Rapportartifact [sentinel-planned-harvest-stac-metadata-report](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095/artifacts/16221532782), artifact ID `16221532782`, ZIP 79 050 byte. JSON-rapporten är 891 850 byte; SHA-256 `4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96`. Rapportstatus `complete`, `event_count=5`, urval kommun 2580: 3 och 2582: 2. Källsnapshot `20261202T180727Z`, SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Samtliga 5 händelser är `metadata_inventory_complete`; båda collections `sentinel-1-grd` och `sentinel-2-l2a` är `complete` för varje händelse. Totalt 488 STAC-item (256 S1, 232 S2) och 451 acquisition groups. Alla 10 inventories är en sida. Item-ID:n är unika per event/collection och rapporterat itemantal stämmer med faktisk listlängd. Gruppantal stämmer och summan av gruppers item_count motsvarar itemantalet i varje event/collection.
- Samtliga 488 item har `spatial_coverage_status=measured`; alla 451 grupper har `union_coverage_status=measured` och `invalid_item_count=0`. Varje grupp har `union_event_polygon_coverage_percent=100.0`. Totalt förekommer 35 grupper med flera item; dessa täcks också fullt av gruppunionen. Sentinel-1 händelse `6151317` har två item med partiell individuell täckning (16,8197 % respektive 80,6916 %), men de ingår i samma 4-item acquisition group (2025-04-29, Sentinel-1A, descending, relative orbit 95) vars union täcker 100 % av händelsepolygonen. Ingen grupp slås ihop mellan olika datum/plattformar/relativa omlopp enligt de rapporterade gruppnycklarna.
- Säkerhetsräknare: `metadata_only=true`, `asset_requests=0`, `raster_downloads=0`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`. Ingen rå geometri/koordinat sparas i JSON-rapporten.
- **Tolkning och begränsning:** acquisition-group footprintunion löser den observerade partiella footprint-täckningen för dessa fem utvalda polygoner. 100 % avser endast geografisk STAC-footprintöverlappning, inte moln-/skugg-/snöfria pixlar, radiometrisk användbarhet, faktisk skogsförändring eller avverkningsdatum. `Inkomdatum + 42 dagar` är fortsatt endast ett provisoriskt sökankare. Urvalet är fem händelser i två kommuner, inte nationell validering.
- **Teknisk varning:** Shapely 2.2.0 avger `DeprecationWarning` för `shapely.ops.transform` på flera ställen i proben. Körningen lyckades, men API-anropet bör moderniseras i separat liten underhållsändring med regressionstester.
- **Nästa konkreta steg:** genomför offlineanalys av rapportens acquisition-date-serier och planera retrospektiv detektionskohort med oberoende granskade avverkningshändelser, faktiska referensdatum och geometrier. Innan pixelbaserad klassning behövs ett separat beslut om begränsad asset-/rasteråtkomst och produkt-/rättighetsfrågor. Ingen sådan åtkomst eller ändring görs av denna verifiering.

---

## 2026-12-08 – Sentinel acquisition-group coverage PR #1153 mergad

- PR [#1153](https://github.com/dahlinrobert-lgtm/Skog/pull/1153) mergades 2026-12-08 21:39:36 UTC. Merge commit: 2978061d6e70a59730d81c142c219a765a3226d9.
- Implementationen grupperar Sentinel-1 GRD konservativt efter UTC-förvärvsdatum, plattform, omloppsriktning och relativt omlopp; saknad omloppsidentitet innebär att scenen hålls separat. Sentinel-2 L2A grupperas efter exakt förvärvstid och plattform.
- Footprints unioneras i EPSG:6933 medan STAC-geometrierna finns i minnet. Rapporten sparar endast gruppmetadata och härledda täckningsmått, inte råa koordinater. En grupp med saknad/ogiltig geometri blir unavailable.
- Offlineanalysen validerar gruppantal och summerar mätta/tillgängliga täckningsmått. Syntetiska regressionstester täcker kompletterande partiella Sentinel-1-scener och att olika relativa omlopp inte slås ihop.
- **CI-status:** samtliga tre kontroller på merge commit avslutades `completed/success`: [build #48167702458](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48167702458), [test #48167705060](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48167705060) och [customer-ui-tests #48167705229](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48167705229).
- **Liveverifiering:** den nya gruppberäkningen har ännu inte liveverifierats. Femhändelsekörning #5 verifierar den tidigare per-item-versionen, inte gruppmåtten.
- **Säkerhet:** ingen ny STAC-livefråga, asset-/rasterhämtning, arkivändring, Azure-write, larmgenerering eller kundpublicering har utförts.
- **Nästa steg:** invänta gröna merge-commit-kontroller. Därefter krävs separat uttryckligt godkännande för en metadata-only-livekörning på femhändelseurvalet. Först efter den verifieringen utformas den retrospektiva detektionskohorten med oberoende granskade referensdatum/geometrier. Inkomdatum + 42 dagar är fortsatt endast ett provisoriskt sökankare, aldrig ett faktiskt avverkningsdatum.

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

## 2026-12-08 – Spatialpilot #4: nästa diagnostiksteg avgränsat

- [Spatialpilot #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48157286024) kördes på main-commit `520fe5d7da8888bf583bccdf136013b19eea73f6`. Checkout, Python 3.12.16 och installation av pinnade geospatiala beroenden passerade. Jobbet misslyckades i `read_validated_package_features` för kommun 2580 med `RuntimeError`; inga artifacts skapades.
- Loggen visar `azure_writes=0` och `customer_publication=false`. Ingen matchningsrapport eller matchningsgrad producerades. Körningen nådde inte ett verifierat resultat för Boden.
- Kodgranskningen visar att arkiv-/GeoPackage-läsaren redan har säkra subfasmarkörer. Två efterföljande kontroller i pilotens callback saknade däremot egna diagnosfaser: tom featurelista och avvikande/trasig featureproveniens (kommunkod eller arkivhash). Även en oväntad oklassificerad läsarexception rapporterades tidigare endast på den generiska callbackfasen.
- Ny branch `fix/cadastre-safe-feature-read-diagnostics-20261208` inför explicita, sanerade faser för ogiltig feature collection, tom featuremängd, ogiltig feature/proveniens, provenienskonflikt och kommunkod utanför tillåten omfattning. Felrapporten innehåller inte feature-ID, fastighetsreferens, hash, sökväg eller undantagsmeddelande.
- Detta är en diagnostikförbättring, inte en rotorsakskorrigering. Den verkliga orsaken till #4 är fortsatt **inte fastställd**; det går inte att avgöra från den gamla loggen om den föll på tom lista eller provenienskontroll.
- Regressionstester tillagda för tom lista, felaktig feature collection, provenienskonflikt och giltig proveniens. PR-CI återstår.
- Ingen ny Lantmäteriet-hämtning eller pilotkörning ingår i denna ändring. Baslinjen `20261202T180727Z` (2580=692, 2582=939, totalt 1 631; SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`) är oförändrad. Ingen Azure-write, beständig matchningslagring eller kundpublicering.
- **Nästa steg:** invänta grön PR-CI. Om diagnostikändringen mergas krävs separat uttryckligt beslut innan en ny verklig Lantmäteriet-pilot/GET-körning; den ska då kunna skilja mellan de nya säkra delfaserna.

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

## 2026-12-08 – Lantmäteriet ZIP-filnamn #1142: merge och post-merge CI verifierad

- PR [#1142](https://github.com/dahlinrobert-lgtm/Skog/pull/1142) är mergad i `main`, merge commit `af2e56a163a49f1ba2537ca7176ba34fe7bd527c`.
- Ändringen accepterar Windows-dubblettsuffixer som `fastighetsindelning_kn2580(1).zip` endast när anroparen skickar en matchande, redan validerad fyrsiffrig kommunkod. Konflikt mellan filnamn och explicit kod avvisas; saknad/ogiltig kod för suffixnamn avvisas. Kanoniska namn och temporära filnamn omfattas av separata regressionsfall.
- Båda post-merge-kontrollerna på merge commit är nu `completed/success`:
  - [Snapshot storage tests #968](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144071617), jobb `test`: hela `python -m unittest discover -s tests -v` passerade.
  - [Regional forest-change monitoring validation #742](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48144071708), jobb `monitor`: samtliga steg passerade, inklusive historikåterställning, `monitor.py`, datasetbygge, snapshot-/notifikationshistorik, analys, event bundle, persistens och snapshot-PR.
- Lokal kontroll av den befintliga uppladdade ZIP-kopian gjordes utan ny Lantmäteriet-hämtning. ZIP-storlek 28 033 470 byte; SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`, oförändrad. En isolerad lokal reproduktion av validerings-/läslogiken gav `validation.status=complete`, sju lager och 208 930 rader totalt; `registerenhetsomradesyta` gav 34 599 polygoner. Relationstestet gav 713/713 kopplade outrettposter, 0 orphan. Läsresultatet omfattade 32 336 konventionella `fastighetsområde`; övriga objekttyper exkluderades enligt befintliga regler. 0 ogiltiga geometrier observerades i ytskiktet.
- **Viktig verifieringsgräns:** den lokala körningen var en isolerad reproduktion, inte direkt import/körning av projektets moduler. Lokalt fanns Shapely 2.1.2 medan QA-kravet anger 2.2.0. CI verifierar testsviten på merge commit, men varken CI eller den lokala reproduktionen bevisar ännu att en fullständig spatial matchningspilot lyckas.
- **Datagränser:** ingen ny Lantmäteriet-hämtning, ingen spatialpilot, ingen Azure-write, ingen ändring av original-ZIP eller baslinje och ingen kundpublicering. Baslinjen är fortsatt snapshot `20261202T180727Z`: Luleå 692 + Boden 939 = 1 631; SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- **Nästa steg:** fortsätt med befintliga lokala/syntetiska kontroller om de kan göras utan nätverksanrop. Den uttryckliga spärren mot ny verklig Lantmäteriet-pilot gäller fortfarande; en sådan pilot kräver ett separat nytt godkännande.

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

## 2026-12-08 – Befintlig Luleåkopia lokalt granskad utan ny hämtning

- Användaren tillhandahöll den tidigare nedladdade ZIP-filen `fastighetsindelning_kn2580(1).zip`. Filstorlek 28 033 470 byte och SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`, vilket matchar den tidigare dokumenterade kopian. Original-ZIP har inte ändrats.
- ZIP CRC-kontroll passerade; exakt en GeoPackage-medlem finns i arkivroten: `fastighetsindelning_kn2580.gpkg` (74 293 248 byte). Extrahering gjordes endast till temporär arbetskopia.
- GeoPackage SQLite `PRAGMA integrity_check` gav `ok`. Sju datalager finns. `registerenhetsomradesyta` innehåller 34 599 features och har 2D Polygon i EPSG:3006. Samtliga 34 599 geometri-BLOB:ar passerade samma GeoPackage-header-/WKB-avkodningslogik som projektets decoder; inga tomma geometrier eller ogiltiga polygoner hittades i detta lager. Pyogrio läste också hela lagret (34 599 rader, 0 nullgeometrier, 0 ogiltiga geometrier).
- De centrala SQL-operationerna från läsaren fungerade: frågan mot `outrettomradesinformation` gav 713 referenser; featurefrågan mot `registerenhetsomradesyta` fungerade. Läsarens identitetskoppling hittade 713 outrett-features, samtliga 713 saknade `registerenhetsreferens`. Relationstabellens 713 rader var kopplade till polygon-FID enligt kontrollfrågan; 0 orphan-rader och 0 outrett-polygoner utan relation.
- Objekttyper i ytskiktet: 32 336 `fastighetsområde`, 1 517 `samfällighetsområde`, 489 `outrett samfällighetsområde`, 224 `outrett fastighetsområde`, 17 `sämjedelad fastighet`, 10 `fastighetsutrymme`, 6 `fiskesamfällighet`.
- **Tolkning:** de relevanta ZIP-, SQLite-, SQL- och geometriläsningsstegen kan inte reproducera det tidigare felet på den här kopian i den lokala miljön. Det fastställer inte varför GitHub Actions-körningarna misslyckades. Vi har ännu inte kört projektets fullständiga `validate_archive` mot den lokala filen med hela schemafixturen eller kört hela matchningsflödet. Orsaken kan exempelvis bero på skillnad i miljö, paketversion eller körningskontext; detta är hypoteser, inte fastställda fakta.
- Ingen ny Lantmäteriet-hämtning, verklig pilot, Azure-write eller kundpublicering har gjorts. Den låsta baslinjen `20261202T180727Z` (2580: 692; 2582: 939; totalt 1 631) och originaldata är oförändrade.
- **Nästa steg:** genomför full lokal körning av projektets validerare och `read_parcels_from_archive` mot denna befintliga ZIP-kopia, med samma beroendeversioner som workflowet. Fortsätt utan nätverksanrop och utan att häva spärren mot ny verklig pilot.

---

## 2026-12-08 – PR #1136 verifierad; äldre spatialpilotloggar uttömda

- PR [#1136](https://github.com/dahlinrobert-lgtm/Skog/pull/1136) är mergad i `main`, merge commit `f375cbad3d025f511ba683eb4cbc4d2246a9add2`. PR-CI passerade hela unittest-samlingen, Lantmäteriets GeoPackage-valideringstester och kund-UI-tester.
- Samtliga tre post-merge-körningar på merge commit passerade: [Snapshot storage tests #965](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48120346090), [Customer UI tests #1287](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48120346105) och [Regional forest-change monitoring validation #741](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48120346047). Respektive jobb `test`, `customer-ui-tests` och `monitor` avslutades `completed/success`.
- Efterkontroll av [Spatialpilot #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48117768901) och [Spatialpilot #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48098973424): båda körningarna saknar Actions-artifacts. Jobbloggarna visar lyckad checkout, Python 3.12 och installation av pinnade geospatiala beroenden; båda misslyckades i steget `Run bounded ephemeral spatial matching` med `RuntimeError`, kommun 2580, fas `read_validated_package_features`.
- Båda körningarna checkade ut äldre main-commits (`3fc603fb1d1b4996b9fe4eff46ac63417cedc127` respektive `c2b2b82553310c6d88f3195a4c0e8d62998da57d`), före PR #1136:s arkivsubfasdiagnostik. Därför kan de äldre loggarna inte identifiera ZIP-/GPKG-operationen som felade. De visar inte heller någon matchningsgrad.
- Nuvarande kod på main innehåller säkra subfasmarkörer i `read_parcels_from_archive` och `read_parcels_from_geopackage`. PR #1136 verifierar diagnostikkoden syntetiskt, men den fastställer inte rotorsaken i det verkliga Luleåpaketet.
- **Datagränser:** ingen ny Lantmäteriet-hämtning eller verklig pilot har gjorts i denna utredning. Baslinjen är oförändrad: snapshot `20261202T180727Z`, Luleå 692, Boden 939, totalt 1 631, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. Originaldata, Azure och kundpublicering har inte ändrats.
- **Nästa steg / spärr:** ingen ny verklig Lantmäteriet-pilot startas enligt uttrycklig instruktion. Befintliga loggar och artifacts är uttömda; konkret paketrotorsak kan inte fastställas med nu tillgängligt underlag. Fortsätt endast med redan tillgänglig lokal kopia av det ursprungliga kommunpaketet om sådan finns och kan undersökas utan ny hämtning. Om ingen sådan kopia finns krävs ett nytt uttryckligt beslut om att häva pilotspärren innan ny diagnostisk GET-körning kan göras.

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

## 2026-12-08 – Spatialpilot #3: utökad säker diagnostik för ZIP/GPKG-läsning

- PR [#1134](https://github.com/dahlinrobert-lgtm/Skog/pull/1134) är mergad. Snapshot-PR [#921](https://github.com/dahlinrobert-lgtm/Skog/pull/921) är också mergad; den tidigare texten längre ned som beskriver #921 som öppen är historisk och ersätts av denna status.
- Spatialpilot [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48117768901) misslyckades på äldre commit `3fc603fb1d1b4996b9fe4eff46ac63417cedc127`, innan #921:s merge. Felet rapporterades vid `read_validated_package_features` för kommun 2580. Baslinjens 1 631 händelser matchades inte; inga matchningsgrader finns.
- Diagnostikluckan är verifierad i kod: `read_parcels_from_archive` saknade säkra subfaser runt ZIP-validering, SHA-256, kommunupplösning, ZIP-medlemsval och temporär extrahering. Dessutom kunde fel vid stängning av SQLite-anslutningen skriva över ett tidigare läsfel.
- Ny branch `fix/cadastre-archive-read-diagnostics-20261208` inför `ParcelArchiveReadError`, separata säkra arkivfaser, streaming SHA-256 med oförändrat digestinnehåll och rapportering av arkivsubfas i spatialpilotens fail-closed-diagnostik. Råa undantagsmeddelanden, fil-/medlemsnamn, sökvägar, hashvärden och källidentifierare exponeras inte.
- Syntetiska regressionstester täcker fel i arkivvalidering, ZIP-öppning och GeoPackage-medlemsurval. Befintliga kontroller och krav kring originaldata, schema, geometrier och baslinje ändras inte.
- **Verifieringsstatus:** implementationen är committad på separat branch. PR/CI ska ännu köras och granskas. Ingen ny Lantmäteriet-nedladdning eller verklig spatialpilot har gjorts.
- **Nästa steg:** kör hela testsviten och full PR-CI. Om diagnostikändringen godkänns ska nästa manuella pilot fortfarande kräva båda explicita bekräftelserna och använda exakt samma baslinje: snapshot `20261202T180727Z`, Luleå 692, Boden 939, totalt 1 631. Ingen Azure-write, beständig matchningslagring eller kundpublicering.

---

## 2026-12-08 – Efterkontroll efter PR #1133 och beslut om regional körning

- PR [#1133](https://github.com/dahlinrobert-lgtm/Skog/pull/1133) är mergad i `main`, merge commit `3fc603fb1d1b4996b9fe4eff46ac63417cedc127`. GeoPackage-läsaren rapporterar nu säkra subfaser utan råa undantagsmeddelanden eller källidentifierare.
- Post-merge [Snapshot storage tests #958](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48101311773) är grönt. Jobbet körde `python -m unittest discover -s tests -v`; därmed kördes även de nya regressionstesterna för `decode_area_geometry` och `read_outrett_relation`.
- Post-merge [Skogskoll customer UI tests #1277](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48101311708) är grönt.
- [Regional forest-change monitoring validation #737](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48100269263) är grönt på föregående commit `918c404e36ccbd695744d9965f6eb6b05ad38c8d`. Alla monitorsteg passerade, inklusive historikåterställning/-persistens, `monitor.py`, analys och snapshot-PR. Den verifierar regional övervakning men inte GeoPackage-läsningen i #1133.
- Regional körning [#738](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48101311599) på #1133-commit avslutades `cancelled` innan jobb kördes. Den behöver inte köras om: #737 täcker regional pipeline och #958 täcker den ändrade kodens regressionstester.
- [Snapshot-PR #921](https://github.com/dahlinrobert-lgtm/Skog/pull/921) skapades/uppdaterades av #737 och är öppen. Den innehåller nya regionala snapshot-/scene-index-/notifikationshistorikdata och ska granskas separat; den är inte automatiskt godkänd för merge.
- **Nästa konkreta steg:** kör den manuella, read-only spatialpiloten för den låsta baslinjen 1 631 händelser (Luleå 2580: 692; Boden 2582: 939) efter explicit bekräftelse av både spatial analys och färska temporära Lantmäteriet-GET-anrop. Granska endast aggregerad rapport. Inga Azure writes, beständig matchningslagring eller kundpublicering.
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

## 2026-12-08 – Spatial fastighetspilot #2: säker subfasdiagnostik för GeoPackage-läsning

- Manuell körning [#48098973424](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48098973424) avslutades `failure`. Checkout, Python 3.12 och installation av geospatiala beroenden passerade. Felet inträffade i `read_validated_package_features` för kommun 2580; den aggregerade runnerdiagnostiken angav `RuntimeError`.
- Körningen avslutades fail-closed. `azure_writes=0` och `customer_publication=false`. Spatial matchning av baslinjens 1 631 händelser genomfördes inte och inga matchningsgrader finns.
- Viktig korrigering av tidigare felsökningshypotes: GeoPackage-tabellen `outrettomradesinformation` är inte belagd som saknad. Schema v1 kräver tabellen och kolumnerna `omradesreferens` samt `registerenhetsomradesytaid`; valideraren kontrollerar dessutom relationen till `registerenhetsomradesyta.fid`. Tidigare dokumenterad QA av 12 paket inkluderade Luleå och Boden. Den tidigare hypotesen om en saknad tabell ska därför inte behandlas som rotorsak.
- Jobbloggen exponerar avsiktligt inte undantagsmeddelandet. Exakt felande operation inne i paketläsningen är därför ännu okänd. Ingen ändring av källdata eller valideringskrav görs på antagande.
- PR-branch `fix/cadastre-package-read-diagnostics` delar nu upp läsningen i säkra subfaser: öppna read-only-anslutning, läsa outrett-relation, fråga arealfeatures, avkoda geometri, klassificera feature samt iterera features. Runnern rapporterar endast subfas och undantagstyp, aldrig undantagsmeddelande eller källidentifierare. Regressionstester täcker säker subfasdiagnostik för geometriavkodning och relationsfråga.
- **Nästa steg:** låt PR-kontrollerna köra. Om de passerar, mergea diagnostikändringen och kör om samma manuella tvåkommunspilot med båda bekräftelserna. Använd nästa säkra subfasutfall för att göra en riktad rotorsaksfix. Ändra inte originaldata, gör inga Azure writes och publicera inga kundresultat.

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

## 2026-12-07 – Ärendeidentitet och primär fastighetskandidat

- Beslut: behåll varje avverkningsanmälan/händelse som egen källhändelse. Samordnad entreprenör eller resursanvändning över flera fastigheter får inte slå ihop ärenden.
- Skilj eventuell fastighetsuppgift från källärendet, alla geometriska fastighetsöverlapp och den härledda primära fastighetskandidaten.
- Den nationella pilotens nuvarande attribut-allowlist saknar verifierad fastighetsreferens från anmälan; `Beteckn` är händelse-/ärendeidentitet, inte fastighetsbeteckning. Nuvarande pilot kan därför bara härleda kopplingen spatialt.
- Föreslagen analys: gruppera överlapp på unik `registerenhetsreferens`, beräkna andel av händelsepolygonen per referens, välj största andel som primär kandidat och bevara alla övriga som sekundära överlapp. Undvik dubbelräkning mellan flera områdesfeatures med samma referens; flagga överlapp mellan olika referenser och normalisera inte andelar till 100 %.
- 99/1 är ett tydligt dominansfall; 51/49 ska kunna flaggas som tvetydigt. Ingen numerisk marginal beslutas före verklig pilot och analys. Primärkandidaten är inte juridiskt ägandebevis eller källans uppgift om anmäld fastighet.
- Ingen kodändring gjord i detta steg. Hierarkidokumentet uppdateras via separat PR. Nästa steg: verifiera post-merge CI för #1127, kör read-only spatialpilot med båda manuella bekräftelserna, utvärdera verkliga överlapp och utforma därefter separat implementation/test för primär/sekundär kandidat.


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

- PR [#1123](https://github.com/dahlinrobert-lgtm/Skog/pull/1123) är mergad till `main` 2026-12-07 21:45 UTC. Merge commit: `458b2f2488ef6599aa1240e3aba8da5cf462ae6c`.
- Workflow `.github/workflows/cadastre-spatial-matching-pilot.yml` och runner `scripts/cadastre_spatial_matching_pilot.py` finns nu på `main`.
- Piloten är avgränsad till den låsta baslinjen `20261202T180727Z`: Luleå 692, Boden 939, totalt 1 631 händelser. Den hämtar kommunpaketen temporärt och gör spatial matchning efter paket-QA.
- Workflowet kräver två manuella bekräftelser: `confirm_spatial_match=true` och `confirm_download=true`. Endast `contents: read`; inga Azure writes, beständiga matchningsresultat, artifacts eller kundpublicering.
- **Status:** PR är mergad, men verklig spatial matchning är ännu inte körd. Post-merge CI för merge commit är pågående vid dokumentationstillfället; resultat ska kontrolleras innan dispatch.
- **Nästa konkreta steg:** verifiera att post-merge CI är grön. Därefter dispatcha workflowet manuellt på `main` med båda bekräftelserna true och granska den aggregerade rapporten.

---

## 2026-12-07 – Sammanhängande spatial fastighetspilot för 1 631 händelser (PR-branch)

- PR-branch `feat/cadastre-full-spatial-pilot-1631` förbereder ett sammanhängande manuellt workflow `.github/workflows/cadastre-spatial-matching-pilot.yml` och runner `scripts/cadastre_spatial_matching_pilot.py`.
- Flödet återställer det nationella arkivet och fail-closed-kontrollerar exakt baslinje `20261202T180727Z`, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, Luleå 692, Boden 939 och totalt 1 631 polygonhändelser.
- Samma process gör färsk, avgränsad Lantmäteriet STAC-inventering och temporär GET av endast kommun 2580/2582. Efter strukturell och geometrisk QA används paketen via callback innan den temporära katalogen rensas.
- Matchningen körs mot separata källfeatures i `registerenhetsomradesyta`; endast konventionella fastighetsområden med registerenhetsreferens blir kandidater. Gruppering på unik referens bevarar skillnaden mellan featureträff och fastighetskandidat.
- Rapporten är aggregerad och utesluter händelse-ID, registerenhetsreferenser, FID och asset-URL:er. Den redovisar status per kommun, enkel/multipel kandidat, unmatched, gränskontakt, undertröskel samt semantiska specialfall som 3D, samfällighet och outrett.
- Två manuella booleska grindar krävs: `confirm_spatial_match=true` och `confirm_download=true`. Workflowet har endast `contents: read`, skapar inga artifacts eller commits och utför 0 Azure writes, 0 beständiga matchningsfiler och 0 kundpublicering.
- PR-branchen innehåller nya tester för baslinjelåsning, aggregerad rapportering och callbackens temporära livscykel. **Ingen verklig spatial matchning är ännu körd**; implementationen och CI måste först granskas och mergas.
- **Nästa konkreta steg:** granska och mergea PR när CI är grön. Kör därefter det manuella workflowet på main med båda bekräftelserna true och granska endast den aggregerade rapporten. Om baslinje, paketvalidering eller matchning inte är komplett ska körningen avbrytas utan resultatpublicering.

---

## 2026-12-07 – Sentinel STAC metadata-pilot implementerad och mergad (PR #1124)

- PR [#1124](https://github.com/dahlinrobert-lgtm/Skog/pull/1124) är mergad till `main` 2026-12-07 21:41 UTC. Merge commit: [`f174620b43c676f568ae7bc8c89b387201de61d8`](https://github.com/dahlinrobert-lgtm/Skog/commit/f174620b43c676f568ae7bc8c89b387201de61d8).
- Implementation: `scripts/probe_sentinel_planned_harvest_stac.py`. Den återanvänder `prepare_national_harvest_event_pilot.prepare_events`, som verifierar den kompletta nationella full-/deltakedjan, manifestpekare och canonical hash före urval.
- Deterministiskt arealstratifierat urval: fem verkliga polygoner, tre från Luleå (2580) och två från Boden (2582). Polygonbaserade STAC-sökningar görs mot Sentinel-1 GRD och Sentinel-2 L2A.
- Tidsankaret `Inkomdatum + 42 dagar` är endast provisoriskt. Sökfönstret går från 14 dagar före till 42 dagar efter ankaret. Det är inte ett verifierat avverkningsdatum; saknat datum ger `insufficient_time_anchor`.
- STAC-paginering är begränsad och fail-closed. Endast metadata sammanställs; inga assets/raster hämtas. Koden rapporterar 0 asset-GET, 0 rasterhämtningar, 0 arkivändringar, 0 Azure writes och 0 kundpublicering.
- Manuellt workflow `.github/workflows/sentinel-planned-harvest-stac-pilot.yml` kräver `confirm_metadata_only_probe=true` och laddar upp en metadata-rapport med 30 dagars retention.
- Testfixture för saknat `Inkomdatum` korrigerades i commit `816f0cfea96c5b6d9ef1b0bb94c49af1ea93a4a4`: testet väljer först ett faktiskt urvalt event och tar sedan bort datumet. Produktionsurvalet ändrades inte.
- Post-merge CI på merge commit startade: build [#47925651386](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47925651386), snapshot storage tests [#47925653845](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47925653845), customer UI [#47925653494](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47925653494) och regional forest-change validation [#47925653893](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47925653893). Vid dokumentationstillfället var de inte färdigverifierade.
- **Ej genomfört:** ingen live STAC-metadatafråga har ännu körts med workflowet. Merge och CI verifierar implementation/integration, inte Copernicus täckning eller före-/efter-observationer.
- **Nästa konkreta steg:** invänta grön post-merge CI och få separat uttryckligt klartecken att starta det manuella metadata-only-workflowet. Granska sedan sceninventering per polygon och collection. Ingen rasterhämtning, fastighetsmatchning, permanent analyslagring eller kundpublicering i detta steg.

---


## 2026-12-07 – Grupperade fastighetskandidater i matchningsrapporten (PR #1121)

- PR [#1121](https://github.com/dahlinrobert-lgtm/Skog/pull/1121) är mergad i `main` 2026-12-07 21:25 UTC. Merge commit: `baf8744e3ade11c9f303b83fe7eb70e4e8c4ae63`.
- `scripts/match_forest_events_to_cadastral_areas.py` redovisar nu `property_candidates` separat från `matches`. Kandidater grupperas på unik `registerenhetsreferens`; varje kandidats underliggande arealfeatures och proveniens behålls.
- Ingen union/dissolve eller summering av arealträffar görs. Individuella featureträffar finns fortsatt kvar.
- Regressionstestet för två arealfeatures med samma referens verifierar en kandidat och två separata featureträffar.
- Post-merge CI: [Snapshot storage tests #936](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47922754210) är startad men ännu inte färdig vid dokumentationstillfället. [Regional forest-change monitoring validation #733](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47922754309) är också utlöst och väntar.
- **Aktuell begränsning:** verklig matchning av de 1 631 händelserna mot kommunpaketen för Luleå/Boden är ännu inte utförd.
- **Nästa konkreta steg:** verifiera post-merge CI och därefter bygga en manuell, temporär read-only-pipeline som i samma runner återskapar det nationella urvalet, hämtar kommunpaketen, kör matcharen och skriver endast aggregerad pilotstatistik till loggen. Ingen Azure-write, beständig rådatapersistens eller kundpublicering.

---

## 2026-12-07 – Område-först-hierarki för fastighetsmatchning beslutad och mergad (PR #1119)

- PR [#1119](https://github.com/dahlinrobert-lgtm/Skog/pull/1119) är mergad i `main` 2026-12-07 21:18 UTC.
- Beslutad matchningshierarki: skogshändelsepolygon → separata arealfeatures i `registerenhetsomradesyta` → fastighetskandidat genom gruppering på `registerenhetsreferens` → kundens bevakade fastighet.
- Områdesfeatures bevaras separat med källproveniens (bland annat FID). Flera features med samma icke-tomma referens räknas som en fastighetskandidat, inte flera fastigheter. Flera olika referenser ska fortsatt ge `multiple_matches_review`; ingen automatisk vinnare väljs.
- Ingen primär dissolve/union görs. Eventuell union för visning eller prestanda måste vara en separat, versionsbunden härledd produkt och får inte ersätta källfeatures. Summera inte överlappsarealer utan särskild kontroll mot dubbelräkning.
- PR:n lade till `docs/FOREST_EVENT_CADASTRAL_MATCHING_HIERARCHY.md` och regressionstestet `test_multiple_area_features_of_same_property_remain_separate_but_one_property_candidate` i `tests/test_match_forest_events_to_cadastral_areas.py`.
- Testet använder syntetiska geometrier. Merge bekräftar att ändringen integrerats, men det är inte evidens för en verklig matchning eller för matchningsgrad i Luleå/Boden.
- **Aktuell begränsning:** verklig spatial matchning mellan de 1 631 nationellt urvalda händelsepolygonerna (Luleå 692, Boden 939) och kommunernas Lantmäteriet-arealfeatures har ännu inte genomförts.
- **Nästa konkreta steg:** genomför en avgränsad read-only-pilot för 2580 och 2582 med det verkliga händelseurvalet och de redan QA-kontrollerade kommunpaketen. Den manuella Lantmäteriet-hämtningen är separat grindad och får endast startas efter uttryckligt klartecken. Ingen beständig lagring, Azure-write eller kundpublicering i piloten.

---

## 2026-12-07 – Verkligt nationellt händelseurval för Luleå och Boden (#1115 körning #2)

- GitHub Actions [Prepare bounded national harvest event sample #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47919622554) kördes på `main` commit `7ffcfdc8d6fffb021226776667e4f9e0c504d236` och avslutades `completed/success` 2026-12-07 21:12 UTC. Jobbet `prepare` och samtliga steg passerade, inklusive rekonstruktion av arkiv och urval av polygonhändelser.
- Arkivstatus `complete`. Källsnapshot `20261202T180727Z`, fångad `2026-12-02T18:07:27.261546Z`, 133 809 nationella poster. Återskapad källtillstånds-SHA-256: `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Verkligt urval: Luleå (2580) 692 polygonhändelser; Boden (2582) 939 polygonhändelser; totalt 1 631. `skipped_non_polygon_or_missing_geometry=0`.
- Skyddsindikatorer: `read_only=true`, `archive_modified=false`, `azure_writes=0`, `customer_publication=false`. GeoJSON skapades i runnerns temporära katalog, kontrollerades som icke-tom och togs därefter bort. Inga artifacts laddades upp.
- Detta verifierar att arkivet innehåller ett användbart geografiskt underlag för båda kommunerna. Det är ännu inte en fastighetsmatchning och säger inget om matchningsgrad, korrekt registerenhetsreferens eller om avverkning faktiskt genomförts.
- **Nästa konkreta steg:** genomför en avgränsad read-only-matchning av dessa temporära händelser mot Lantmäteriets `registerenhetsomradesyta` för 2580 och 2582. Den separata manuella Lantmäteriet-hämtningen kräver uttryckligt klartecken innan workflowet startas. Ingen beständig lagring, Azure-write eller kundpublicering i piloten.

---

## 2026-12-07 – Nationellt urval av avverkningshändelser för fastighetspilot (PR #1112 mergad)

- PR [#1112](https://github.com/dahlinrobert-lgtm/Skog/pull/1112) är mergad i `main` 2026-12-07 21:02 UTC. Merge commit [`1c6562bda715ba8d787e94f20e9327077ac14a17`](https://github.com/dahlinrobert-lgtm/Skog/commit/1c6562bda715ba8d787e94f20e9327077ac14a17).
- Ny `scripts/prepare_national_harvest_event_pilot.py` återskapar den daterade nationella full-/delta-arkivkedjan via befintliga funktioner och kräver godkänd `audit_archive`, manifestpekare till rekonstruerad head och matchande canonical SHA-256 innan urval.
- Urvalet är hårt begränsat till kommun 2580 och 2582 och polygon-/multipolygongeometrier. Endast allowlistade attribut förs vidare till ett GeoJSON-underlag. Om någon kommun saknar polygoner, kedjan är ofullständig eller integritetskontrollen misslyckas avbryts körningen fail-closed.
- Syntetiska tester finns i `tests/test_prepare_national_harvest_event_pilot.py`; riktad workflow finns i `.github/workflows/national-harvest-event-pilot-tests.yml`.
- PR-CI passerade: [National harvest event pilot preparation tests #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47917990984) och [Snapshot storage tests #929](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47917990727), båda `completed/success`; samtliga jobb/steg passerade.
- **Ej verifierat ännu:** inget verkligt eventurval eller någon matchning mot Lantmäteriets kommunpaket har körts. PR:n skapar endast förberedelsekomponenten; den läser lokalt befintligt arkiv och utför ingen ny källhämtning.
- Säkerhetsgränser: inget arkiv ändras, ingen Azure-write, ingen beständig lagring och ingen kundpublicering.
- **Nästa konkreta steg:** kör först den nya urvalskomponenten mot main-arkivet och kontrollera att verkliga polygoner finns i båda kommunerna. Därefter, efter separat uttryckligt klartecken, kör den redan manuellt grindade Lantmäteriet-hämtningen för 2580/2582 och matcha det temporära urvalet med befintlig read-only-matchare. Ingen kundintegration innan kvalitet, rättigheter och produktnytta bedömts.

---

## 2026-12-07 – Read-only matchning mellan skogshändelser och fastighetsarealer (PR #1108 mergad)

- PR [#1108](https://github.com/dahlinrobert-lgtm/Skog/pull/1108) är mergad i `main` 2026-12-07 20:52 UTC. Merge commit: [`349f11bb59242df5905d464c98ae29a955177066`](https://github.com/dahlinrobert-lgtm/Skog/commit/349f11bb59242df5905d464c98ae29a955177066).
- Ny modul `scripts/match_forest_events_to_cadastral_areas.py` och syntetisk testmodul `tests/test_match_forest_events_to_cadastral_areas.py` finns nu på main. Modulen läser `registerenhetsomradesyta` från strukturellt validerat kommunpaket och matchar skogliga GeoJSON-polygoner mot källpolygonerna i EPSG:3006. RFC 7946 GeoJSON antas vara EPSG:4326 om inget annat anges.
- Automatisk kandidatmatchning begränsas till `objekttyp=fastighetsområde` med icke-tom `registerenhetsreferens`. Samfälligheter, 3D, fiskeri, outrett, saknad referens och oklassificerade objekt exkluderas och redovisas separat. Flera registerenhetsreferenser markeras `multiple_matches_review`; ingen vinnare väljs.
- Utfall skiljer `matched`, `multiple_matches_review`, `boundary_touch_only`, `subthreshold_overlap_only` och `unmatched`. Överlapp redovisas per källfeature med areal och andelar; inga geometrier unioneras, repareras, förenklas eller dedupliceras.
- Standardtröskeln 0,01 m² är endast en analysparameter, inte officiell tolerans. Matchning bevisar inte äganderätt eller att avverkning utförts.
- PR-kontrollerna passerade: [Lantmäteriet GeoPackage validation tests #147](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916088831), [Skogskoll customer UI tests #1229](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916088649) och [Snapshot storage tests #926](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916088626) avslutades alla `completed/success`. GeoPackage-testjobbet installerade QA-beroenden och körde den utökade syntetiska testsviten.
- **Ej verifierat ännu:** ingen verklig kommunfil eller verklig skogshändelse har matchats med den nya motorn. Ingen Azure-write, beständig lagring eller kundpublicering sker.
- **Nästa konkreta steg:** genomför en avgränsad read-only-matchning med temporära Luleå (2580) och Boden (2582)-paket och ett litet urval verkliga händelsepolygoner. Redovisa antal träffar, flera referenser, gränskontakter, under-tröskel-överlapp och ej matchade. Jämför gärna med befintlig punktbaserad resolver. Rensa temporära källpaket efter körningen; inga resultat går till kundflödet innan kvalitet, rättigheter och produktnytta bedömts.

---


## 2026-12-07 – Lantmäteriet: geometrisk QA liveverifierad i tvåkommunerspilot (#5)

- Manuell workflow [Lantmäteriet confirmed two-municipality read-only pilot #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47899048237) kördes på `main`, commit `898c18981e535ac18022286cf94001405dd3d163`, event `workflow_dispatch`, och avslutades `completed/success` 2026-12-07 19:12 UTC. Jobbet `bounded-read-only-download` och samtliga steg passerade.
- Runnerns status är `complete_read_only_ephemeral_validation`. Exakt kommun 2580 (Luleå) och 2582 (Boden) hämtades och analyserades. Båda geometrirapporterna har status `complete`, `geometry_audit_read_only=true`, `source_geometry_modified=false`, och ingen reparation/union/förenkling/deduplicering utfördes.
- Luleå 2580: 28 042 797 byte, lokal SHA-256 `fec9b3c66d5ffd2338ca679c1190f33440c181812fc149c3b6d2bf98c3e36d41`, 7 lager, 208 945 rader, SQLite integrity `ok`. Samtliga sex geometrilager har 0 ogiltiga geometrier och 0 typavvikelser. Icke-simpla linjer: 0 i alla linjelager. Relationskontroll för `outrettomradesinformation`: 713 rader; 0 null-referenser, dubbletter eller orphan-referenser. Överlapp: `registerenhetsomradesyta` 45 positiva 2D-par över analysgränsen 0,01 m² (45 av 85 816 kandidatpar), varav 10 med 3D-inblandning, 19 konventionella 2D, 13 fiskeri och 3 outrett; `traktyta` 2 positiva par (2 av 1 375).
- Boden 2582: 16 967 307 byte, lokal SHA-256 `4a213d02ca3bc10fb8e0d6bb0147ae943a70e940e52b617a7ded88c01ba04626`, 7 lager, 113 839 rader, SQLite integrity `ok`. Samtliga sex geometrilager har 0 ogiltiga geometrier och 0 typavvikelser. Ett icke-simpelt linjeobjekt registrerades i `registerenhetsomradeslinje` (1 av 402); inga andra linjeavvikelser. Relationskontroll: 501 rader; 0 null-referenser, dubbletter eller orphan-referenser. Överlapp: `registerenhetsomradesyta` 171 positiva 2D-par över 0,01 m² (171 av 48 247 kandidatpar), varav 14 med 3D-inblandning, 136 fiskeri och 21 outrett; `traktyta` 0 positiva par (0 av 1 053).
- Överlappsräknarna är diagnostiska, inte felklassning. Gränsen 0,01 m² är en analysparameter och inte en officiell tolerans. 2D planimetri avgör inte om en 3D-konflikt föreligger. Överlapp ska därför inte automatiskt tolkas som fel eller lösas genom geometrireparation.
- Båda källpaketens checksumma saknades i STAC; SHA-256 ovan är lokalt beräknade. Rapporten anger `persistent_files=0`, `azure_writes=0`, `active_versions_changed=0`, `asset_urls_logged=0`. Inget artifact skapades; paketen hanterades temporärt och katalogen städades efter körningen. Ingen import eller publicering genomfördes.
- **Avgränsning:** den geometriska QA:n är nu liveverifierad för just dessa två kommunpaket. Det är inte ett beslut om beständig lagring, rådatahistorik, vidareexport, OAPIF eller kundvisning. Ingen geometri har reparerats eller ändrats.

**Prioriteringsbeslut:** ingen ytterligare detaljgranskning av Bodens icke-simpla linje planeras nu. Samma objekt (`KN2582`, `registerenhetsomradeslinje`, FID `287000104`) ingick redan i den tidigare feature-granskningen och Shapely 2.2.0-reproduktionen: en kontaktpunkt, `is_valid=true`, `is_simple=false`. Det finns därför ingen ny indikation på ett blockerande geometrifel och ingen grund för reparation.

**Nästa konkreta steg med högre produktnytta:** verifiera den faktiska kopplingen mellan skogliga händelsepolygoner och fastighetsarealer. Utgå från `registerenhetsomradesyta` som arealrepresentation; håll punkt-/linjeobjekt, 3D, fiskeri, samfälligheter och outrett åtskilda enligt importdesignen. Granska den befintliga read-only-resolvern och utforma ett avgränsat, reproducerbart test av spatial matchning med tydliga utfall för träff, tvetydighet och ej matchad händelse. Ingen permanent lagring, Azure-write eller kundpublicering i detta steg.

---

## 2026-12-07 – Lantmäteriet: geometrisk QA integrerad i tvåkommunerspiloten (PR #1104)

- PR [#1104](https://github.com/dahlinrobert-lgtm/Skog/pull/1104) är mergad i `main`, merge commit [`898c18981e535ac18022286cf94001405dd3d163`](https://github.com/dahlinrobert-lgtm/Skog/commit/898c18981e535ac18022286cf94001405dd3d163).
- Pilotrunnern `scripts/lantmateriet_confirmed_pilot_download.py` kör nu den befintliga read-only geometriska QA:n via `audit_archive` för varje paket medan ZIP-filen fortfarande finns i pilotens temporära katalog. Geometrisk QA måste rapportera `complete`; annars avbryts piloten fail-closed.
- Säker rapportering filtrerar geometrisammanfattningen till aggregerade lager-/relations-/överlappsräknare och utesluter feature-ID:n, objektidentiteter, provpar och lokala sökvägar. Originalgeometrier ändras inte; ingen reparation, union, förenkling eller deduplicering utförs.
- Ett syntetiskt test verifierar att aggregerade värden bevaras och identifierande detaljuppgifter filtreras bort.
- PR-kontrollerna på head `2f58d957ec2835eb2b504b300ab3282a7c84633e` passerade: båda `test`-checkarna avslutades `success` ([run #47898115146](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47898115146), [run #47898114487](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47898114487)). Post-merge-kontrollerna på merge commit startade; vid dokumentationstillfället var de inte alla färdiga.
- **Viktigt:** detta är en kodändring och CI-verifiering, inte en ny livehämtning. De tidigare paketen var temporära och har rensats. Ingen ny geometrisk QA av Luleå/Boden har ännu körts med den uppdaterade runnern; inga Azure writes, beständig lagring, import eller publicering har utförts.
- Workflowen `.github/workflows/lantmateriet-confirmed-two-municipality-download.yml` är fortsatt manuell och kräver `confirm_download=true`. Den enda godkända omfattningen för nästa livekörning är en engångs-GET för kommun 2580 (Luleå) och 2582 (Boden), med temporär QA och rensning.

**Nästa konkreta steg:** starta manuellt workflowet efter att post-merge CI är grön, välj `main` och `confirm_download=true). Granska den aggregerade geometrirapporten för båda kommunerna. Permanent lagring, import, vidareexport och kundvisning kräver separata rättighets-/retentionsbeslut.

---

## 2026-12-07 – Lantmäteriet tvåkommunerspilot livekörd (#4)

- Manuell workflow [Lantmäteriet confirmed two-municipality read-only pilot #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47895316699) kördes på `main` via `workflow_dispatch` med uttrycklig `confirm_download=true`. Run ID `47895316699`, head commit `0ea08cc93d129d524c02db62a20ac6ce73440aa6`, avslutad `completed/success` 2026-12-07 18:52 UTC. Ett jobb `bounded-read-only-download` och samtliga steg passerade.
- Runnerns säkra rapport hade status `complete_read_only_ephemeral_validation`; inventeringen omfattade exakt kommun 2580 (Luleå) och 2582 (Boden). Båda paketen hämtades och validerades i tillfällig katalog.
- Luleå: 28 042 797 byte, lokal SHA-256 `fec9b3c66d5ffd2338ca679c1190f33440c181812fc149c3b6d2bf98c3e36d41`, 7 lager, 208 945 rader totalt, SQLite integrity `ok`, status `complete`.
- Boden: 16 967 307 byte, lokal SHA-256 `4a213d02ca3bc10fb8e0d6bb0147ae943a70e940e52b617a7ded88c01ba04626`, 7 lager, 113 839 rader totalt, SQLite integrity `ok`, status `complete`.
- Båda paketen har samma sju lagernamn och SRS ID 3006 för de geografiska lagren. Relationstabellen för `outrettomradesinformation` rapporterar 0 orphan-info och 0 unlinked polygons i båda kommunerna. Källans SHA-256 saknades i STAC-metadata för båda paketen; rapporten innehåller därför lokalt beräknade hashvärden men ingen källjämförelse.
- Viktig QA-avgränsning: `geometry_validity_checked=false` för båda paketen. Körningen verifierade GeoPackage/SQLite-struktur, lagerinventering, feature counts, SRS och relationssummering, men inte topologisk/geometrisk giltighet. `import_performed=false` och `publication_performed=false`.
- Skyddsräknare: `persistent_files=0`, `azure_writes=0`, `active_versions_changed=0`, `asset_urls_logged=0`. Inga Actions artifacts skapades. Tillfälliga paket låg i `TemporaryDirectory` och katalogen rensades vid avslut.
- Detta är en lyckad teknisk GET-/QA-pilot för den godkända produkten Fastighetsindelning Nedladdning, vektor, och de två avgränsade kommunerna. Det innebär inte automatiskt godkännande av permanent retention, historiskt rådataarkiv, OAPIF, vidareexport eller kundpublicering. Fortsätt skilja åtkomst, bearbetning, lagring och kundvisning.

**Nästa konkreta steg:** genomför separat geometrisk/topologisk QA av de två kommunernas källpaket på en kontrollerad arbetskopia, med originalfilerna oförändrade. Därefter dokumentera eventuell härledd normalisering och gör ett separat rättighets-/retentionsbeslut innan någon beständig lagring eller kundvisning övervägs.

---

## 2026-12-07 – Sentinel: grid-code metadatajämförelse livekörd (#2)

- PR [#1098](https://github.com/dahlinrobert-lgtm/Skog/pull/1098) är mergad i `main`, merge commit `8002c53c140733b96ca053a9ffd28f833577f01f`.
- Manuell workflow [Sentinel – historical grid-code metadata comparison #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47893740200) kördes på `main` via `workflow_dispatch` och avslutades `completed/success` 2026-12-07 18:44 UTC. Både `offline-tests` och `metadata-comparison` passerade; rapportvalidering och artifact-uppladdning passerade.
- Artifact `sentinel-grid-code-metadata-comparison`, ID `16093946365`, 141 210 byte, SHA-256 `2c74e337076c1ea4bd8937a46a9637b55da4194b47256113d171d99a950b126c`; ZIP innehåller JSON-rapporten. Rapportstatus `complete`, fem referenser, 20 logiska item-frågor och 24 faktiska HTTP-anrop (inklusive återförsök).
- Korrigerad `grid:code`-filtrering gav exakt en kandidat per referens och collection (L1C/L2A). Referens 1 gav `MGRS-33VWK`; referens 2–5 gav `MGRS-34VDR`. Kandidaternas acquisition datetime ligger på respektive parsade kandidatdatum och deras bbox/geometrier finns i artifacten.
- Datum-breda sökningar gav 100 kandidater i varje collection för samtliga fem referenser och markerades därför `possibly_truncated=true`. Filtrerade Item-ID:n finns inte bland de 100 returnerade datum-breda objekten. Detta är förenligt med trunkering; det är inte en motsägelse och visar att datum-breda svaret inte var komplett.
- Första granskningen av artifacten kontrollerade dessutom de filtrerade kandidaternas grid code mot förväntat värde. Resultaten är lovande men de fem råa historiska referenserna kvarstår `unresolved`: kandidat-ID:n, acquisition datetime och geografisk täckning måste jämföras oberoende med ursprungliga källidentifierare och referenspolygoner innan status kan uppgraderas.
- Säkerhetsräknare: `asset_links_followed=0`, `asset_get_requests=0`, `quicklook_requests=0`, `raster_requests=0`, `azure_writes=0`, `redirects_followed=0`. Endast item-metadata/bbox/geometri lästes; ingen asset-/rasterhämtning eller Azure-write.

**Nästa konkreta steg:** genomför en separat oberoende jämförelse av de fem råreferenserna mot respektive filtrerat Item-ID, exakta acquisition datetime inklusive avvikelse mot källans inbäddade tidsstämpel, samt överlapp/täckning mellan Item-geometrin och ursprungspolygonen. Bevara rapport och ursprungsdata; uppgradera inte någon referens automatiskt.

---

## 2026-12-07 – Lantmäteriet tvåkommunerspilot: preflight-granskning

- Aktuell main har granskats. PR #1096 och riktad GeoPackage-workflow #141 är mergade/godkända; PR #1099 dokumenterar detta.
- Pilotworkflow .github/workflows/lantmateriet-confirmed-two-municipality-download.yml är manuell (workflow_dispatch), har confirm_download som obligatorisk boolean med default false, och kör endast när den uttryckligen är true. Den skickar LANTMATERIET_USERNAME och LANTMATERIET_PASSWORD från GitHub Secrets till runnern. Secret-namn/värden kunde inte verifieras via den tillgängliga GitHub-åtkomsten; inga värden har lästs eller exponerats.
- Runner scripts/lantmateriet_confirmed_pilot_download.py gör färsk autentiserad STAC-inventering för exakt collection fastighetsindelning, väljer endast kommun 2580 (Luleå) och 2582 (Boden), kräver komplett inventering och exakt SCB-täckning, exakt en ZIP-dataasset per kommun, allowlistad HTTPS-host dl1.lantmateriet.se, storleksgränser (64 MiB/paket, 128 MiB totalt) och verifierar file:size samt käll-SHA-256 när sådan finns.
- Asset Basic-auth är separat och begränsad till https://dl1.lantmateriet.se/; STAC Basic-auth är begränsad till katalogens origin. Redirects för asset-hämtning får inte byta origin. ZIP-filer valideras i TemporaryDirectory; inget artifact, Azure-write, permanent fil eller kundpublicering skapas. Säker summering utelämnar lokala paths och okända strängfält.
- Rättighetsgranskningen docs/source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md anger bifall för exakt produkten Fastighetsindelning Nedladdning, vektor, ärende LM2026/171968, och tillfällig bearbetning inom det godkända ändamålet. Den anger också GDPR-/retention-/bolagsfrågor som separata och att beslutet inte omfattar OAPIF. Detta ska inte utvidgas till rådataexport eller permanent historiskt rådataarkiv.
- Befintlig pilotrapport docs/LANTMATERIET_FASTIGHETSINDELNING_PILOT.md avser tidigare lokalt tillhandahållna paket och strukturell/geometrisk QA; den är inte bevis för att den nya live-STAC/asset-workflowen har körts.
- Bedömning: kod- och workflowgrindarna är förberedda och riktad offline-CI är grön. Livepilot är inte körd. Credentials kan inte verifieras från denna granskning. Den manuella workflowen får inte startas med confirm_download=true utan separat uttryckligt klartecken i chatten.
- Nästa konkreta steg: efter användarens uttryckliga godkännande kan den manuella tvåkommuners-workflowen startas med confirm_download=true. Granska därefter endast säker rapport (status, kommun, bytes, lokala SHA-256, valideringssummering); spara inte ZIP:arna eller asset-URL:erna och gör ingen Azure-write.

---

## 2026-12-07 – Lantmäteriet GeoPackage push-trigger verifierad efter PR #1096

- PR [#1096](https://github.com/dahlinrobert-lgtm/Skog/pull/1096) är mergad i `main` (merge commit `9ba51ff7d4136373c868b16e08aac34674483e99`). Den lade till `scripts/lantmateriet_confirmed_pilot_download.py` och `tests/test_lantmateriet_confirmed_pilot_download.py` i workflowens `push.paths`.
- Ändringen verifierades direkt efter merge: [Lantmäteriet GeoPackage validation tests #141](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47892639518) startade automatiskt från push till `main` och avslutades `completed/success`.
- Jobbet `test` passerade samtliga steg: checkout, Python 3.12, installation av QA-beroenden, Azure Blob SDK och syntetiska GeoPackage-/geometri-tester. Detta verifierar både triggern och den riktade testsviten.
- Ingen riktig Lantmäteriet asset-GET, pilotkörning, Azure-write, permanent lagring, import eller kundpublicering har utförts. PR #1096 ändrade endast workflowens push-path-filter.
- Tidigare status om att pilotrunnern och dess test saknades i `push.paths` är därmed åtgärdad.

**Nästa konkreta steg:** behåll pilotrunnern som uttryckligen bekräftad och avgränsad operation. Innan eventuell manuell pilot ska rättigheter/credentials, tillåtna kommuner och att nedladdade bytes hanteras enligt pilotens temporära/raderande modell kontrolleras. Ingen pilot-GET utan separat beslut.

---
## 2026-12-07 – Sentinel: grid:code-metadatajämförelse implementerad på PR-branch

- STAC Grid Extension anger `grid:code` som `{grid designation}-{grid square code}`; MGRS-exemplet från ESA:s CDSE-katalogdokumentation är `MGRS-56NNG`, medan OData tileId är `56NNG`. Därmed är den dokumenterade formatmappningen `34VDR → MGRS-34VDR` och `33VWK → MGRS-33VWK`. Detta belägger formatet, inte att äldre Skogsstyrelsen-referenser säkert identifierar samma tile.
- Separat branch `feat/sentinel-grid-code-metadata-probe-current-main` innehåller `scripts/probe_sentinel_grid_code_metadata.py`, syntetiska tester, manuellt workflow och metodnot `docs/SENTINEL_GRID_CODE_METADATA_COMPARISON_2026-12-07.md`.
- Diagnostiken gör för var och en av fem råreferenser och båda collections (L1C/L2A) en datum-bred sökning och en separat `grid:code=MGRS-{tile}`-sökning: totalt 20 logiska item-frågor. Datum-bred och filtrerad resultatuppsättning jämförs per collection.
- Varje fråga har UTC-dagsintervall och `limit=100`; exakt 100 markeras potentiellt trunkerat. HTTP 429 får högst två återförsök. Ofullständig körning rapporteras `partial` och ger felkod efter att artifact kan laddas upp.
- Endast whitelistad item-metadata och geometri sparas. `assets`/`links` exkluderas, redirects följs inte. Inga asset-GET, quicklooks, raster, pixelåtkomst eller Azure-writes.
- **Status:** PR-branch skapad från aktuell main; offline-CI och manuell livekörning återstår. Ingen live item-sökning har utförts av denna implementation. De fem historiska referenserna förblir `unresolved`.
- **Nästa konkreta steg:** granska och köra offline-testsviten via PR-CI. Efter merge startas workflowet manuellt med `confirm_grid_code_probe=true`; granska artifactens date-wide kontra grid-filter-resultat innan någon referens kan uppgraderas.

## 2026-12-07 – Lantmäteriet PR #1082: slutlig post-merge CI verifierad

- PR [#1082](https://github.com/dahlinrobert-lgtm/Skog/pull/1082) är mergad i `main` (merge commit `f3ac56d0f721baaf62bb509abc68d38d7826894b`). Den ändrade endast testinjektionen: de syntetiska asset-HTTP-feltesterna fick en inert `asset_opener=object()`; produktionskodens credential-scope ändrades inte.
- Snapshot storage tests [#905](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47877616849) passerade med `python -m unittest discover -s tests -v`: 695 tester, `OK`. Customer UI tests [#1182](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47877615960) passerade.
- Regional forest-change monitoring validation [#723](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47877615919) avslutades därefter `completed/success`. Jobbet `monitor` och samtliga steg passerade, inklusive återställning/sparande av regional snapshot-historik, `scripts/monitor.py`, completed-harvest snapshot, historiskt notifikationsregister, analys, event bundle och snapshot-PR.
- PR [#1083](https://github.com/dahlinrobert-lgtm/Skog/pull/1083) är mergad, men GitHub rapporterar `0 files changed`. Den här uppföljningen för in den saknade dokumentationsändringen i faktiska filer på `main`.
- Den separata Lantmäteriet GeoPackage validation-workflowen utlöstes inte på main-push eftersom dess `push.paths` inte omfattar pilotrunnern och dess testfil. Den breda 695-testsviten passerade dock. Detta är fortsatt en separat CI-triggerförbättring, inte ett testfel.
- Ingen verklig Lantmäteriet asset-GET, pilotkörning, Azure-write, permanent lagring, import eller kundpublicering har utförts.

**Nästa konkreta steg:** granska och vid behov skapa en separat, avgränsad PR som kompletterar `.github/workflows/lantmateriet-gpkg-tests.yml` `push.paths` för pilotrunnern och dess tester. Starta inte en riktig pilot/asset-GET utan separat beslut.

---

## 2026-12-07 – Sentinel: live queryables-schema verifiering genomförd (workflow #4)

- PR [#1093](https://github.com/dahlinrobert-lgtm/Skog/pull/1093) är mergad i `main`. Merge commit: `bf336eea5af44e1d20f67af27945449940343396`.
- Manuell livekörning [Sentinel – STAC queryables schema diagnostic #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47890404961) kördes på `main` med commit `bf336eea5af44e1d20f67af27945449940343396`, event `workflow_dispatch`, conclusion `success`.
- Både `offline-tests` och `metadata-diagnostic` passerade. Alla fem fasta metadataendpoints svarade HTTP 200. L2A queryables krävde två försök; faktisk request count blev 6 av 5 logiska endpoints. Rapportstatus är `complete`.
- Artifact [sentinel-stac-queryables-diagnostic-47890404961](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47890404961) ID `16091726268`, 11 027 byte, SHA-256 `c3b68dbb5099b658cd42ab0547bec8babdff2c4f90a88ad559eee04e6a990a00`. ZIP innehåller root, båda collection-metadata, båda queryables-scheman och rapport.
- Både `sentinel-2-l1c` och `sentinel-2-l2a` deklarerar `grid:code`, `datetime`, `platform` och `product:type`. Varken `s2:mgrs_tile` eller `processing:level` är deklarerade queryables i någon av dessa två collection-scheman.
- L1C:s `grid:code` hänvisar till Grid extension schema definition. L2A har pattern `^[A-Z0-9]+-[-_.A-Za-z0-9]+$`. En rå tile-kandidat som `34VDR` får därför inte skickas direkt som `grid:code` utan belagd mapping/value.
- Säkerhetsräknare: `asset_urls_followed=0`, `asset_get_requests=0`, `thumbnail_or_quicklook_requests=0`, `raster_requests=0`, `azure_writes=0`, `item_search_requests=0`, `redirects_followed=0`.
- Detta bekräftar att den äldre historiska proben använde ett icke-deklarerat queryable (`s2:mgrs_tile`). De tidigare nollträffarna kan därför inte användas som belägg för att historiska scener saknas.
- **Nästa konkreta steg:** utred och dokumentera formatet/mappningen mellan den extraherade MGRS-tile-kandidaten och CDSE:s `grid:code` utifrån officiell schema-/itemmetadata. Därefter kan en separat, begränsad datum-bred item-metadatafråga med schema-verifierat filter och `limit=100` utformas. Inga assets/quicklooks/raster. Behåll de fem historiska referenserna som `unresolved` tills Item-ID, acquisition datetime och geospatial täckning mot ursprunglig referenspolygon verifierats oberoende.

## 2026-12-07 – Sentinel: live historisk STAC-metadata-probe #7 verifierad; filtergranskning pågår

- PR [#1088](https://github.com/dahlinrobert-lgtm/Skog/pull/1088) är mergad i `main` (merge commit `cefa442237ddce1b71ac62176d1b98d52eed96e3`). Den korrigerar artifact-sökvägen, gör saknad rapport till hårt fel och validerar fem referensposter samt nollvärden för asset-/raster-/Azure-räknare.
- Manuell livekörning [#47886494603](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47886494603) på `main` passerade. Både `offline-tests` och `metadata-probe` är success; validering och uppladdning av artifact passerade.
- Artifact `sentinel-historical-stac-metadata` (ID `16089087397`, 1 058 byte) är hämtad och innehållet granskat. Rapporten innehåller fem unika råreferenser; samtliga fick HTTP 200 men noll träffar i de använda datums-/tile-frågorna över L1C/L2A. Samtliga fem kvarstår därför som `unresolved`, inte som belägg för frånvarande scener.
- Säkerhetsräknare i rapporten: `asset_links_followed=0`, `asset_get_requests=0`, `quicklook_requests=0`, `raster_requests=0`, `azure_writes=0`. Ingen pixelhämtning eller kundvisning.
- Repo-kodkontrollen visar att sökningen fortfarande använder `query: {"s2:mgrs_tile": {"eq": tile}}`. CDSE:s aktuella dokumentation anger att queryables är kollektionsspecifika och visar `grid:code` som ett centralt Sentinel-2 tile-attribut. Officiell docs har dessutom direkt Item-ID-läsning när ett exakt ID är känt. Det är ännu inte live-verifierat om `s2:mgrs_tile` är queryable i de två använda kollektionerna; webbläsarverktyget kunde inte läsa själva schema-endpointen.
- **Nästa konkreta steg:** skapa en separat read-only metadata-diagnostik som hämtar/registrerar L1C- och L2A-queryables samt collection metadata, och jämför ett datum-brett sökresultat med tile-filtrering via det schema-verifierade fältet (t.ex. `grid:code` endast om det finns i respektive schema). Hämta inga assets/quicklooks/raster. Behåll råreferenser och tidigare rapport orörda; ingen status får uppgraderas till `verified` utan full Item-ID-, acquisition-time- och geospatial kontroll.

---

## 2026-12-07 – Sentinel: historisk STAC-metadata-probe mergad

- PR [#1086](https://github.com/dahlinrobert-lgtm/Skog/pull/1086) är mergad i main, merge commit `1c1175d89181c1f8ac0abb2520f1a9c3fee5ded6`.
- PR-körningens offline-test för Sentinel-proben passerade: [run #47881649090](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47881649090). Metadata-jobbet var korrekt `skipped`, eftersom PR inte får starta livefrågor.
- Snapshot storage tests [#47881648988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47881648988) och Customer UI tests [#47881648852](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47881648852) passerade på PR-head.
- På merge commit körningarna Customer UI [#47881865374](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47881865374) och Snapshot storage [#47881865063](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47881865063) pågår; Regional forest-change validation #47881865047 är köad vid dokumentationsuppdateringen.
- **Ingen live STAC-fråga har körts.** Nästa steg är att invänta post-merge CI och därefter starta den manuella workflowen med `confirm_metadata_probe=true`. Granska kandidater och queryable-fält; ingen träff är automatiskt verifierad. Ingen asset-GET, quicklook, raster, Azure-write, pixelanalys eller kundvisning.

---

## 2026-12-07 – Sentinel: historisk STAC-metadata-probe implementerad på PR-branch

- PR-branch `feat/sentinel-historical-stac-metadata-probe` innehåller en separat read-only-probe för de fem unika råa bildidentifierarna i de fyra Gräsmyr-bildparen.
- Proben parsar explicita datum-/tile-mönster, bevarar råvärden och söker CDSE STAC L1C/L2A med datum och `s2:mgrs_tile`.
- STAC-svaret exkluderar `assets` och `links`; redirects följs inte. Endast whitelistad item-metadata sparas. En träff är endast `candidate`, flera/trunkerade `ambiguous`, noll `unresolved`. Ingen automatisk `verified`.
- Pull request kör endast offline-tester. Manuell workflow-dispatch kräver `confirm_metadata_probe=true`; offline-tester körs före nätverksanrop.
- **Status:** PR/CI ej ännu verifierad och ingen live STAC-körning har startats. Ingen asset-GET, quicklook, raster, Azure-write, pixelanalys eller kundvisning.
- **Nästa steg:** granska PR och CI. Efter merge startas workflow manuellt med explicit bekräftelse; granska artifactens kandidater och queryable-fält innan någon spatial matchning godkänns.

---

## 2026-12-07 – Sentinel: gruppering av unika referensbildpar inför STAC-matchning

- Read-only analys av main-snapshoten `data/completed_latest.json` (1 631 objekt, snapshot 2026-12-02) identifierade 375 objekt med minst en Sentinel-2-liknande `Forebild`/`Efterbild`-referens och 318 objekt med sådana referenser i båda fälten.
- Exakt gruppering efter råvärdena `Forebild` + `Efterbild` ger endast fyra unika bildpar (107, 60, 84 respektive 67 objekt). De fyra paren representerar alltså 318 polygonobjekt, inte 318 oberoende bildpar.
- De fyra råa bildparen och representativa OBJECTID finns i `docs/SENTINEL_REFERENCE_IMAGE_PAIR_AUDIT_2026-12-07.md`.
- `data/scene_index.json` har 400 poster, men Sentinel-2-delen består av de senaste katalogobjekten från 2026. Den innehåller inte de historiska 2016–2020-bilderna och kan inte användas som facit för dessa referenser.
- Officiell Copernicus STAC-dokumentation beskriver temporal/geografisk item-sökning. Ingen av de äldre källsträngarna är ännu live-matchad mot ett STAC Item. Datum/tile-liknande substring är endast kandidatsignaler.
- PR #1078 (premium action monitoring concept) är verifierad mergad. Konceptet förblir arkitektur/dokumentation och aktiverar inte rasteranalys eller kundfunktioner.
- **Nästa konkreta steg:** separat read-only STAC metadata-probe för de fyra unika bildparen, med syntetiska tester för parsning, noll-/flerträffar, geospatial matchning och garanterad frånvaro av asset-GET. Kör via manuell workflow-dispatch först efter kodgranskning. Ingen rasterhämtning, Azure-write, pixelanalys, schemaläggning eller kundvisning i denna fas.

---

## 2026-12-07 – Sentinel: live ImageServer-kataloginventering verifierad

- PR #1077 är mergad. Post-merge-körningarna på merge-commit `7f30b2d22db32424d347f39328800cfc63d1725d` passerade: Snapshot storage tests #897, Sentinel ImageServer metadata probe och Regional forest-change monitoring validation #721.
- Sentinel-proben [#47864608104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104) gav HTTP 200 för service metadata, rasterFunctionInfos, catalog count och catalog inventory. Count=22, features=22, `exceededTransferLimit=false`, `matches_catalog_count=true`.
- Katalogen innehåller en primär mosaik per år 2004–2025. Mission: SPOT 2004–2008, 2010–2013; LANDSAT 2009, 2014–2015; Sentinel-2 2016–2025 (Mission-fältets råa stavning bevaras). Ingen Sentinel-1-post finns i denna katalog.
- Tjänsten rapporterar 10 m, fem band, U8 och EPSG:3006. Live rasterfunktionslista innehåller 29 funktioner. `Forandringsanalys` kräver `first`/`last`, har `marktyp` (Skogsmark/Produktiv/Improduktiv/Allt) och `difftyp` (SWIR1/RED/NDVI), och beskriver output som 8-bitars differens plus metadata för äldsta/yngsta bild.
- Artifactrapporten är arkiverad som verifieringsunderlag i Actions-run #47864608104. Ingen geometri, rasterpixel eller bildexport hämtades; `raster_export_performed=false`.
- Ny dokumentation finns i `docs/SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md`. Den tidigare formuleringen att live JSON-metadata inte kunde hämtas är därmed supersederad.
- **Nästa steg:** verifiera semantiken för `ProductionDate` och om mosaikobjekten kan kopplas till `Forebild`/`Efterbild` eller Copernicus STAC. Välj därefter 3–5 referensfall för en separat godkänd metodjämförelse. Ingen rasterexport, pixelhämtning, Azure-write, schemaläggning eller kundvisning utan separat beslut.

## 2026-12-07 – Lantmäteriet: kompletterad testinjektion efter CI #136/#901

- CI på PR #1082:s tidigare head `a95b6f40583cbba6f2e6a5a5f5ca67bf58999bf9` visade att de fyra asset-HTTP-deltesten (401/403/429/500) fortfarande anropade `run_confirmed_pilot()` utan `asset_opener`. De stoppades därför av credential-kontrollen innan mockad HTTPError nåddes. Samma fel gav GeoPackage validation #136 och Snapshot storage #901; Customer UI #1178 passerade.
- Testanropet har nu kompletterats med inert `asset_opener=object()`, i linje med övriga offline-tester. Produktionsvägen och credential-scope ändras inte av denna testkorrigering.
- **Verifiering återstår:** nya PR-körningar för GeoPackage validation och Snapshot storage måste passera. Ingen Lantmäteriet-request, asset-GET, pilot-rerun, Azure-write, permanent lagring, import eller publicering har utförts.

## 2026-12-07 – Lantmäteriet: CI-fel i Basic-auth-PR och testinjektion

- PR #1081:s riktade GeoPackage validation #135 och Snapshot storage #900 misslyckades; Customer UI #1177 passerade.
- Båda misslyckade testsviterna visar samma åtta testfel: syntetiska asset-/valideringsfelstester anropar `run_confirmed_pilot()` utan asset-opener och träffar därför den nya credential-kontrollen före den mockade HTTP-felkällan. Det är ett isolerat test-fixture-/dependency-injection-fel, inte belägg för fel i GeoPackage-validering eller Snapshot storage-funktionerna.
- På separat branch `fix/lantmateriet-asset-basic-auth-test-injection` har `run_confirmed_pilot` fått ett valfritt `asset_opener`-beroende. Produktionsvägen bygger fortfarande en credential-scoped opener när ingen injiceras. Syntetiska tester injicerar nu en inert opener så att de simulerade HTTP-felen nås utan riktiga credentials eller nätverk.
- Nästa steg: verifiera ny CI på PR. Ingen riktig asset-GET, pilot-rerun, Azure-write, permanent lagring, import eller publicering har utförts.

## 2026-12-07 – Lantmäteriet: avgränsad Basic-auth för asset-host på PR-branch

- Officiell produkt-/supportinformation anger att Fastighetsindelning Nedladdning, vektor nås via STAC och att Basic-inloggning används för geodatatjänster. FAQ:n beskriver Basic som generell metod för geodatatjänster, men anger inte uttryckligen auth-headern för asset-host `dl1.lantmateriet.se`.
- En oberoende STAC-browserimplementation dokumenterar att nedladdning av faktiska asset-filer kräver Geotorget-konto/produktbehörighet och skickar Basic Auth direkt till `dl1.lantmateriet.se`. Detta är teknisk kompletterande evidens, inte ett officiellt Lantmäteriet-besked.
- Separat branch `fix/lantmateriet-asset-basic-auth-scoped` lägger därför till HTTP Basic challenge-handler med credential scope enbart till `https://dl1.lantmateriet.se/`. STAC-klientens auth förblir separat. Redirects är fortsatt same-origin-only; credentials ska inte skickas till annan host.
- Syntetiska tester kontrollerar att credential manager matchar den godkända asset-hostens URL men inte STAC-origin eller annan host, samt att saknade credentials stoppar körningen. CI inväntas.
- **Ingen riktig asset-GET eller pilotkörning har startats efter #47872039294.** Ingen ny autentisering mot Lantmäteriet har utförts. Nästa steg är att granska PR/CI och, om det passerar, separat besluta om ett enda manuellt bekräftat pilotförsök. Vid HTTP 401 ska försöket stoppas och behörighet/credentials utredas; ingen automatisk retry.

## 2026-12-07 – Lantmäteriet: pilot #3 nådde asset-GET men stoppades av HTTP 401

- Manuellt bekräftad körning [#47872039294](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47872039294) avslutades med `failure` på commit `4d80aed20d88e9ae788a51ba25b588f4fc41440a` (`main` vid dispatch).
- Checkout, Python 3.12 och installation av QA-beroenden passerade. Nya säkra diagnostiken gav `phase=asset_download`, `http_status=401`, `municipality_code=2580`, `asset_urls_logged=0`, `azure_writes=0`.
- Felet inträffade alltså efter STAC-inventeringen, under GET för Luleåpaketet. Ingen uppgift visar att Bodenpaketet (2582) hämtades eller validerades.
- Loggen visar inga Azure-skrivningar. Workflowet publicerade inga artifacts. Processen avslutades med exit code 2 och temporärkatalogens `TemporaryDirectory`-scope lämnades. Ingen import, permanent lagring eller kundpublicering har skett.
- Kodinspektion visar att STAC-kataloganropet använder Basic Authorization mot `api.lantmateriet.se`, medan asset-GET mot separat host endast skickar Accept och User-Agent. Detta är ett verifierat skillnadsmönster, men det bevisar inte vilken autentiseringsmetod asset-host kräver. Orsaken till 401 är inte fastställd.
- Felsökning ska nu ske utan nya asset-GET:ar: kontrollera produkt-/tjänstevillkor och Lantmäteriets besked om autentisering för paket-host, redirect-/hostbeteende och om separat nedladdningsbehörighet/credential krävs. Utgå inte från att STAC Basic credentials ska skickas till asset-host.
- En separat branch `fix/lantmateriet-asset-download-401-investigation` är skapad för endast diagnostisk kod-/dokumentationsutredning. Inga ytterligare GET-anrop har utförts.
- **Nästa steg:** fastställ autentiseringskravet för `dl1.lantmateriet.se` från officiell dokumentation eller Lantmäteriet-support och gör syntetiska tester för godkänt/icke-godkänt authflöde, redirects och credential-isolering innan någon ny nätverkskörning. Skicka inte STAC Basic Authorization till asset-host utan uttryckligt verifierat stöd.

## 2026-12-07 – Lantmäteriet: pilotredo efter verifierad diagnostik

- PR #1070 (säker HTTP-fasdiagnostik) och PR #1074 (dokumentationsuppföljning) är mergade i `main`.
- Riktad Lantmäteriet GeoPackage validation tests #134 ([run 47715622855](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47715622855)) passerade. Snapshot storage #885, customer UI #1163 och regional forest-change monitoring #719 är också verifierade som success.
- Arbetsflödet `.github/workflows/lantmateriet-confirmed-two-municipality-download.yml` är manuellt `workflow_dispatch` och kräver `confirm_download=true`. Det utför färsk STAC-inventering och en begränsad GET/ephemeral QA för endast kommun 2580 och 2582. Programmet begränsar asset-host till `dl1.lantmateriet.se`, använder storleksgränser, skriver inte artifacts eller Azure och tar bort temporära filer efter körning.
- Användaren har i chatten sagt ”ok fortsätt” efter att syftet och säkerhetsgränserna för den nya piloten presenterats. Detta är godkännande av nästa pilotsteg. Ingen körning har dock startats från ChatGPT: GitHub-integrationen i denna session exponerar ingen `workflow_dispatch`-åtgärd.
- **Nästa konkreta steg:** starta workflowet manuellt i GitHub Actions med `confirm_download=true` på `main`, granska fas/statusdiagnostiken och rapportera resultatet. Starta inte om automatiskt vid fel. Ingen Azure-write, beständig lagring, import eller kundpublicering ingår.

## 2026-12-07 – Lantmäteriet: säker HTTP-fasdiagnostik mergad

- PR [#1070](https://github.com/dahlinrobert-lgtm/Skog/pull/1070) är mergad i `main`; merge commit [df2ac8e](https://github.com/dahlinrobert-lgtm/Skog/commit/df2ac8e19060ce47a9d57239a71aeba4b62e1072).
- Pilotrunnern klassificerar HTTP-fel i `stac_inventory`, `asset_download` och `geopackage_validation`. Diagnostiken begränsas till fast fasetikett, numerisk HTTP-statuskod och kommun-ID för asset-/valideringsfel. Rå URL, headers, body och signerade parametrar exponeras inte.
- Regressionstester för 401/403/429/500 i dessa faser samt sanerad CLI-utdata och tempstädning finns i main.
- Efter merge har Snapshot storage tests #885 och customer UI tests #1163 passerat. Regional forest-change monitoring validation #719 pågick vid kontrollen. Den riktade Lantmäteriet GeoPackage validation tests #134 ([run 47715622855](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47715622855)) passerade, inklusive installation av QA- och Azure SDK-beroenden samt det samlade syntetiska GeoPackage-/geometri-teststeget.
- Ingen ny Lantmäteriet-pilotkörning eller asset-GET har startats. Ingen Azure-write, permanent lagring, import eller kundpublicering har utförts.
- **Nästa steg:** verifiera Lantmäteriets riktade testsvit/PR-kontroller. Om den passerar, gör ett separat operatörsbeslut om en ny manuellt bekräftad, avgränsad pilot för 2580/2582. Kör inte nedladdningsworkflow automatiskt.

Kompletterande fynd: Skogsstyrelsens separata produkt **Årliga förändringsbilder** innehåller år-till-år-differenser för Röd, SWIR1 och NDVI samt metadatafälten `ImageDate`, `Mission`, `GridRef` och `Instrument`. Detta kan ge en väg till ursprungliga satellitscener och bilddatum och bör undersökas före egen modellträning. Produkten är årsvis, 8-bitarskomprimerad och inte automatiskt samma sak som `Forebild`/`Efterbild`. Skogsstyrelsens REST-översikt pekar också på ett separat Sentinel-2-molninfo-API. Se metodinventeringen.
## 2026-12-07 – Sentinel: metod- och datakällsinventering för bildtolkning

PR #1069 är mergad. En read-only inventering av aktuell main visar att repot redan har STAC-katalogbevakning för Sentinel-1 GRD och Sentinel-2 L2A, men ingen rasterbaserad pixelanalys eller tränad avverkningsmodell. `data/scene_index.json` innehåller 400 kompakta scenposter (200 per collection), med acquisition dates 2026-04-15–2026-11-30. `scripts/monitor.py` är fortsatt en Gräsmyr-baserad katalogmonitor, inte en bildtolkare.

Skogsstyrelsens tekniska PDF för Satellitdata 2.0 beskriver en 10 m ImageServer med RED/NIR/SWIR1, metadataindex, molnmask, NDVI och `Forandringsanalys` med SWIR1/RED/NDVI. Det är en relevant benchmarkkandidat. Skogsstyrelsens årsredovisning 2023 säger samtidigt att AI i deras försök inte gav större fördelar för att upptäcka avverkningar än traditionella metoder, men kan hjälpa till att hitta gallringar. AI-arbetet omfattar satellitbilder, ortofoton och drönarbilder; det bevisar inte att Utförda avverkningar-lagret är AI-tolkat från flygbilder. Se `docs/SENTINEL_IMAGE_METHOD_INVENTORY_2026-12-07.md`.

**Nästa konkreta steg:** genomför en avgränsad metadata-/semantikprobe av Skogsstyrelsens Satellitdata 2.0 ImageServer (service metadata, rasterFunctionInfos, katalog-/mosaic metadata och tillgängliga objekt-ID:n) samt kontrollera dess produktvillkor. Parallellt välj ett litet representativt urval `Forebild`/`Efterbild` från Gräsmyr och verifiera dem mot Copernicus STAC. Ingen rasterexport, modellträning, Azure-write, schemaläggning eller kundvisning före separat godkännande.
## 2026-12-07 – Lantmäteriet: säker fasdiagnostik för bekräftad pilot (PR under validering)

- Separat branch `fix/lantmateriet-pilot-safe-http-diagnostics` tillför säker HTTP-diagnostik i `scripts/lantmateriet_confirmed_pilot_download.py`.
- HTTP-fel från STAC-inventeringen rapporteras som `phase=stac_inventory`; asset-GET rapporteras som `phase=asset_download` med kommun-ID; HTTP-fel under GeoPackage-validering rapporteras separat som `phase=geopackage_validation` med kommun-ID. Endast numerisk HTTP-statuskod, fast fasetikett och vid behov fyrsiffrigt pilotkommun-ID exponeras.
- HTTP-undantagets text, URL, headers, body och signerade parametrar serialiseras inte. Fel fortsätter att fail-closed ge exit code 2. Tempkatalogen är fortsatt omsluten av `TemporaryDirectory`.
- Regressionstester har lagts till för HTTP 401/403/429/500 i samtliga tre faser, säker utdata och städning vid valideringsfel. PR/CI är ännu inte verifierad; ingen ny pilotkörning har startats.
- **Nästa steg:** invänta PR-kontrollerna, granska eventuella fel och verifiera att diagnostikens fas/status matchar rätt felkälla. Kör inte om bekräftad nedladdningspilot innan PR är granskad och separat operatörsbeslut fattats.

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

Nästa steg: verifiera ett representativt urval av `Forebild`/`Efterbild` mot officiell Sentinel-2 STAC-produktmetadata (fullständigt produkt-ID, acquisition datetime, tile och collection). Kontrollera därefter om de två bilderna verkligen ger en giltig före-/eftergräns för förändring. Ingen rasterhämtning eller produktionskörning har utförts.

## 2026-12-07 – Sentinel: preliminär granskning av utförd-avverkning-referensdata

- Granskade befintlig `data/completed_latest.json` från main (snapshot `checked_at=2026-12-02T19:26:31.876283Z`): 1 631 objekt inom Gräsmyr 10 km. Detta är inte nationell täckning.
- `Avvdatum` är ifyllt för samtliga 1 631 objekt och lagrat som epoch-millisekunder. `KallaDatum` har fem värden (Förändringsanalys 1 048, Bildanalys 517, Uppgift saknas 64, SKS annan uppgift 1, Extern uppgift 1). `Forebild`/`Efterbild` är ifyllda för 1 621 objekt vardera.
- `Avvdatum`-året skiljer sig från `Arendear` för 1 380/1 631 (84,61 %). Fälten får därför inte blandas ihop. Detta fastställer inte vilket datum som är faktisk avverkningsstart; fältdefinition, tidszon och precision måste verifieras hos källan.
- Audit dokumenterad i `docs/SENTINEL_REFERENCE_DATA_AUDIT_2026-12-07.md`. Ingen livehämtning, rasterhämtning, Azure-write eller produktionsfunktion utförd.
- Nästa steg: verifiera ArcGIS-fältmetadata och datumsemantik för MapServer/1, därefter välja ett begränsat geografiskt urval av matchade planerade/utförda polygoner och först sedan inventera Sentinel-scener för de polygonerna. Använd inte `Avvdatum` som facit innan semantiken är bekräftad.

## 2026-12-07 – Sentinel: principbeslut för historisk kalibrering och löpande framåtblickande bevakning

- Arkitekturprincip: skilj historisk kalibrering från operativ bevakning. Historisk kalibrering använder tillgängliga planerade anmälningar, utförda-avverkning-referenser och historiska Sentinel-observationer för att uppskatta när förändring blir synlig. Osäkerheter i historiska datum och referensmatchningar ska redovisas, inte döljas.
- När det historiska tidsglappet mellan planerade anmälningar och registrerade utförda avverkningar har bearbetats tillräckligt ska operativ bevakning arbeta framåtblickande: jämför varje ny användbar Sentinel-observation med aktuella planerade polygoner och deras senast etablerade referensläge. En anmälan är en prioriteringssignal, inte bevis på att avverkning skett.
- Undvik kalenderbias: inget fast avverkningsdatum eller fast antal dagar får antas. Använd verifierade datum när de finns, annars tydligt märkta provisoriska tidsankare. Faktiska satellitförvärvstider styr jämförelsen; observationsintervall kalibreras empiriskt.
- Undvik efterklokhetsbias i utvärderingen: varje analysresultat ska kunna knytas till vad som var känt och tillgängligt vid analystillfället, inklusive anmälningsstatus/-version, satellitens acquisition time och när observationen blev tillgänglig, referensdata och dess tillgänglighetstid, algoritmversion samt geometri-/maskversion. Senare referensinformation får inte skrivas bakåt som om den varit känd tidigare.
- Bevara källobservationer och tidigare analysresultat append-only. Första kompletta baslinjen får inte skapa historiska larm. Ofullständig körning, saknad scen eller otillräcklig observerbarhet får aldrig tolkas som oförändrad skog eller bortfall.
- Detta är ett dokumenterat mål och metodbeslut, inte en aktiverad produktionsfunktion. Ingen rasterhämtning, Azure-write, schemaläggning, produktionslarm eller kundvisning ingår i dokumentationsändringen.
- Nästa steg: fortsätt med read-only pilotinventering och semantikvalidering av referensdata; utvärdera därefter ett versionsmärkt urval och mät upptäcktsfördröjning utan att använda framtida information i historiska bedömningar.


## 2026-12-07 – Lantmäteriet: två bekräftade pilotförsök stoppade av HTTPError

- Manuella workflow-körningar [#47713767932](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47713767932) och [#47714310099](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47714310099) avslutades med `failure`.
- I båda körningarna passerade checkout, Python 3.12 och installation av QA-beroenden. Felet inträffade i steget `Run fresh STAC inventory, bounded GET and ephemeral validation`, där programmet returnerade `{"status":"failed_closed","error_type":"HTTPError","asset_urls_logged":0,"azure_writes":0}`.
- Programmet sanerar avsiktligt HTTP-undantag och loggar inte URL:er. Nuvarande logg anger därför inte HTTP-statuskod eller om felet inträffade under STAC-inventeringen eller vid någon av asset-hämtningarna. Orsaken är ännu inte fastställd; anta inte att det rör sig om autentisering, behörighet eller nedladdningshost.
- Körningarna rapporterade noll Azure-skrivningar. De rapporterar inte tillräcklig fasinformation för att fastställa om någon asset-GET hann genomföras före felet. Eventuella temporärfiler hanteras av `TemporaryDirectory` och städas när processen lämnar blocket.
- **Nästa steg:** förbättra felsökningen med en explicit intern fasmarkör och säker diagnostik för `HTTPError.code` (utan URL, headers, body eller signerade parametrar). Lägg till tester som verifierar att statuskod och fas kan rapporteras utan att känslig information exponeras. Kör inte om piloten innan detta är på plats och granskad.

## 2026-12-06 – Lantmäteriet: manuellt bekräftad tvåkommuners read-only-hämtning (PR #1061)

- PR [#1061](https://github.com/dahlinrobert-lgtm/Skog/pull/1061) är mergad i `main` (merge commit `fff0d7a92350530a860575a93c757166e5211fc0`). Den tillför ett separat `workflow_dispatch`-workflow för en engångshämtning av endast Luleå (2580) och Boden (2582); befintligt inventory/plan-only-workflow är oförändrat.
- Varje körning kräver att indata `confirm_download` uttryckligen sätts till `true` (standard `false`). Merge startade inte workflowet och utförde ingen asset-GET.
- Runnern hämtar en färsk komplett autentiserad STAC-inventering i minnet, kräver exakt 290/290 kommuner, exakt två valda paket och allowlistad host `dl1.lantmateriet.se`. Därefter körs befintlig byte-/checksumme-/ZIP-/GeoPackage-validering.
- Asset-URL:er, lokala paths och råa HTTP-undantag skrivs inte ut. Paket lagras endast i temporärkatalog och tas bort vid processavslut. Inga artifacts, Azure-writes, aktiva versionsändringar, importer eller kundpubliceringar ingår.
- STAC saknar källchecksumma för båda paketen; runnern redovisar därför lokalt beräknad SHA-256, tydligt skild från källchecksumma.
- Post-merge CI på merge-commit `fff0d7a` är nu verifierad: GeoPackage validation #131, Snapshot storage #881 och Customer UI #1112 avslutades samtliga med `success`. Även Pages build/deployment passerade. Regional forest-change monitoring #716 var fortfarande `pending` vid senaste kontroll och är inte en av pilotens tre nödvändiga kontroller.
- Dokumentations-PR [#1062](https://github.com/dahlinrobert-lgtm/Skog/pull/1062) är mergad i `main` (merge commit `e55485304901fa29a32221804a2301d212014bac`).
- **Nästa steg:** när operatören uttryckligen beslutar att genomföra engångs-GET:en kan det separata [bekräftade pilot-workflowet](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/lantmateriet-confirmed-two-municipality-download.yml) startas manuellt med `confirm_download=true`. Granska båda kommunernas lokalt beräknade SHA-256 och GeoPackage-QA-resultat. Detta är fortfarande endast temporär lokal validering; ingen Azure-write, permanent lagring, import eller kundpublicering ingår.

- PR [#1061](https://github.com/dahlinrobert-lgtm/Skog/pull/1061) lägger till ett separat `workflow_dispatch`-workflow för en engångshämtning av endast Luleå (2580) och Boden (2582). Detta ersätter inte det befintliga inventory/plan-only-workflowet.
- Varje körning kräver att indata `confirm_download` uttryckligen sätts till `true` (standard `false`). Själva PR:n startar inte workflowet och utför ingen GET.
- Runnern hämtar en färsk komplett autentiserad STAC-inventering i minnet, kräver exakt 290/290 kommuner, exakt två valda paket och allowlistad host `dl1.lantmateriet.se`. Därefter körs befintlig byte-/checksumme-/ZIP-/GeoPackage-validering.
- Asset-URL:er, lokala paths och råa HTTP-undantag skrivs inte ut. Paket lagras endast i temporärkatalog och tas bort vid processavslut. Inga artifacts, Azure-writes, aktiva versionsändringar, importer eller kundpubliceringar ingår.
- STAC saknar källchecksumma för båda paketen; runnern redovisar därför lokalt beräknad SHA-256, tydligt skild från källchecksumma.
- Tester för bekräftelsegrind och sanerad valideringsutdata är tillagda i `tests/test_lantmateriet_confirmed_pilot_download.py` och kopplade till Lantmäteriets GeoPackage-testworkflow. CI-resultat inväntas.
- **Nästa steg:** granska och mergea PR #1061 efter gröna CI-kontroller. Därefter startas workflowet manuellt endast när operatören aktivt bekräftar `confirm_download=true`. Ingen GET ska ske via plan-only-workflowet.

## 2026-12-06 – Lantmäteriet: rättighetsgrind korrigerad efter beviljat beslut

- Rättighetsunderlaget är redan dokumenterat i `docs/rights-and-restrictions-matrix.md`: beslut LM2026/171968, bifall 2026-12-04 för **Fastighetsindelning Nedladdning, vektor**, den beskrivna kommersiella kart-/analystjänsten och Azure Blob StorageV2 i Sweden Central/LRS. Detta ska inte längre beskrivas som en generell olöst kommersiell rättighetsfråga för den beviljade produkten och det ansökta ändamålet.
- Beslutets omfattning är avgränsad: rådata får inte säljas vidare eller erbjudas som fristående nedladdningsprodukt; kundnytta sker genom den beskrivna kart-/analystjänsten. CC BY 4.0-attribution och bearbetningsangivelse ska implementeras där data publiceras/sprids. Personuppgifter får endast behandlas för det godkända ändamålet och i nödvändig omfattning.
- Beslutet omfattar inte Fastighetsindelning Direkt/OAPIF. OAPIF hålls separat.
- Kvarvarande frågor är konkreta genomförande- och kontrollpunkter, inte en generell rättighetsblockering: (1) dokumentera Skogs egen GDPR-rättsliga grund/roller och uppgiftsminimering, (2) fastställ retention/gallring för original, versioner, historik, staging, backup/PITR/WAL, (3) verifiera faktisk Azure-konfiguration mot ansökan (StorageV2, Sweden Central, LRS, åtkomstkontroller) samt relevanta avtals-/underbiträdesvillkor, och (4) implementera och testa attribution.
- Run #5 plan-only är verifierad. Nästa tekniska fas kan förbereda en uttryckligt begränsad read-only hämtning och lokal QA av Luleå/Boden enligt den redan beviljade produkten. Ingen faktisk asset-GET, permanent lagring, Azure-write eller kundpublicering sker utan separat uttryckligt operatörsbeslut för just den åtgärden. Källans STAC-checksumma saknas för båda paketen; beräkna egen SHA-256 efter hämtning och dokumentera att den inte är en källchecksumma.

## 2026-12-06 – Lantmäteriet: in-memory plan-only verifierad i live-run #5

- PR [#1056](https://github.com/dahlinrobert-lgtm/Skog/pull/1056) är mergad i `main` (merge commit `cbe129cc9844c3e0482f9261e512f5f0c47b20c5`). PR [#1057](https://github.com/dahlinrobert-lgtm/Skog/pull/1057) är också mergad (dokumentations-merge `98ac1733e53cfe6cb4cdafc9804e10f22bd463e4`).
- Post-merge CI på slutlig PR #1056-head `8f0cce15c8ca867fe3040543f8156a095993b40e`: båda `test`-jobben och `customer-ui-tests` avslutades med `success`.
- Manuell live STAC item inventory run #5 ([run 47711581654](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47711581654)) avslutades med `success`; jobbet `stac-item-inventory` passerade. Inventeringen läste 290 items, `COVERAGE_EXACT=true`, enda validerade asset-host var `dl1.lantmateriet.se` och `ASSETS_WITHOUT_VALID_HTTPS_HOST=0`.
- Plan-only verifierades i samma körning direkt från live-inventory-resultatet i minnet: `status=plan_only`, `selected_count=2`, kommuner 2580 och 2582, `planned_bytes=45011914`. Båda posterna har `expected_sha256: null`.
- Säkerhetsvärden verifierade i loggen: `network_requests=0`, `persistent_files=0`, `azure_writes=0`, `ASSET_DOWNLOADS=0` och `AZURE_WRITES=0`. Run #5 publicerade inga artifacts. Fullständiga hrefs redovisades inte i de kontrollerade loggutdragen.
- **Nästa steg:** plan-only-piloten är verifierad. Innan eventuell faktisk asset-GET krävs separat skriftlig bedömning/godkännande av användningsrättigheter, ändamål, dataskydd och retention. Källans STAC-checksumma saknas för båda paketen; nedladdningsgrinden måste uttryckligen hantera detta. Ingen ZIP-GET, ZIP-innehållsvalidering av dessa aktuella paket, Azure-write, permanent lagring, produktionsimport eller kundpublicering har utförts.

- PR #1055 är mergad i main (merge commit `80a4ca9f23b162407b7e00538493b1277e05e9b0`). Read-only STAC item inventory run #4 (`47710360534`) avslutades med success.
- Körningen verifierade 290 items, exakt 290/290 kommuntäckning, inga dubbletter/ogiltiga/saknade/okända kommunkoder, en validerad HTTPS-host (`dl1.lantmateriet.se`) och noll assets utan giltig HTTPS-host.
- Luleå 2580: 28 044 604 byte; Boden 2582: 16 967 310 byte. Båda har `checksum: null` i STAC-metadata.
- Inventory-runnern skrev avsiktligt aldrig ut asset-hrefs. Körningen publicerade inte heller någon artefakt. Därför ska plan-only byggas direkt i minnet från samma kompletta STAC-resultat, inte från rekonstruerade loggar eller en exponerad URL-fil.
- PR [#1056](https://github.com/dahlinrobert-lgtm/Skog/pull/1056) är mergad i `main` (merge commit `cbe129cc9844c3e0482f9261e512f5f0c47b20c5`, head `8f0cce15c8ca867fe3040543f8156a095993b40e`). Inventory-workflowet bygger nu plan-only direkt från det kompletta live STAC-resultatet i minnet för Luleå/Boden med explicit allowlist `dl1.lantmateriet.se`. Planutdata filtrerar bort `asset_href` och redovisar `network_requests=0`, `persistent_files=0` och `azure_writes=0`. Post-merge CI på slutlig head: båda `test`-jobben och `customer-ui-tests` avslutades med `success`.
- Plan-only använder befintlig `build_download_plan()`, vilket kräver komplett 290/290-täckning, exakt en ZIP-dataasset per kommun, positiv filstorlek, HTTPS och storleksgränser. Saknad checksumma visas som saknad; ingen checksumma fabriceras.
- **Nästa steg:** kör manuellt [Lantmäteriets read-only STAC item inventory-workflow](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/lantmateriet-stac-readonly-item-inventory.yml) på `main` och verifiera exakt två planposter (2580/2582), summerad storlek 45 011 914 byte, `expected_sha256: null` och noll nätverksanrop, beständiga filer och Azure-skrivningar. Ingen ZIP-GET ingår.
- **Säkerhetsgräns:** ingen asset-GET, ZIP-nedladdning, Azure-write, beständig lagring, produktionsimport eller kundpublicering har utförts. Kommersiella rättigheter, ändamål, dataskydd och retention är fortsatt separata grindar före eventuell hämtning.

## 2026-12-06 – Lantmäteriet: post-merge CI och nästa säkra asset-host-steg

- PR #1053 är mergad i `main` (merge commit `c45bebcd88cae21325ea18ee3928162b7201947b`). Dokumentationstilläggen är verifierade i PR-diffen och på main.
- Adapter PR #1052: post-merge GeoPackage validation #121, Snapshot storage #870 och Customer UI #1112 har alla avslutats med `success`. Den separata regionala monitoring-körningen #715 var fortfarande `in_progress` vid senaste kontroll; den är inte en av de tre adapterkontrollerna.
- STAC item inventory run #2 (`47672729812`) är `success`: 29 item-sidor, 290 items, exakt 290/290 kommunkodsmatchning mot SCB 2026. En `application/zip` data-asset per kommun. Luleå 2580: 28 044 604 byte; Boden 2582: 16 967 310 byte. Båda saknar checksumma i STAC-metadata (`checksum: null`).
- Workflowets loggutskrift utelämnar avsiktligt fullständiga asset-hrefs. Därför går asset-host inte att verifiera från den befintliga körningens loggar. Host får inte gissas eller allowlistas från asset-titel.
- PR [#1054](https://github.com/dahlinrobert-lgtm/Skog/pull/1054) är mergad i `main` (merge commit `fb0ad1462c615b4937a7292ec8f0ecb007ede7c9`). Item-inventory-runnern skriver nu endast validerade HTTPS-hostnamn och antal asset-hrefs som inte uppfyller hostkraven; fullständiga URL:er, sökvägar och query-parametrar exponeras inte.
- PR #1054:s tre huvudkontroller (GeoPackage validation, Snapshot storage och Customer UI) startade efter merge och var ännu inte klara vid senaste kontroll. Regional monitoring #715 var också fortfarande `in_progress` vid senaste statuskontroll.
- **Nästa steg:** invänta gröna kontroller för PR #1054; kör därefter det manuella read-only STAC item inventory-workflowet och kontrollera host för Luleå/Boden. Använd sedan plan-only med verifierad host och kommunerna 2580/2582.
- **Säkerhetsgräns:** ingen asset-GET, ZIP-nedladdning, Azure-write, permanent lagring, produktionsimport eller kundpublicering har utförts. Checksumma saknas i källmetadata för pilotpaketen; plan-only kan fortfarande kontrollera storlek/host, men eventuell nedladdningsgrind måste uttryckligen hantera avsaknad av källchecksumma.

## 2026-12-06 – Lantmäteriet: bounded ephemeral read-only ZIP-adapter – MERGAD PR #1052

- PR [#1052](https://github.com/dahlinrobert-lgtm/Skog/pull/1052) är mergad i `main`. Merge commit: `7080b291754b4752782909bacc20c92f113b3212`; slutlig PR-head: `acc57136697767d59c7dcc53e7232f2eb61f99b2`.
- Adaptern `scripts/lantmateriet_bounded_readonly_download.py` är nu del av main. Standard är plan-only utan nätverksanrop; faktisk GET kräver uttryckliga flaggor, host-allowlist och en/två kommuner. Komplett STAC-inventering, exakt 290/290-kodtäckning, ZIP-asset, HTTPS, storleksgränser, byteantal och stödd SHA-256 kontrolleras. ZIP valideras med befintlig validator i temporär katalog; ingen Azure-write eller aktiv versionsändring ingår.
- CI-fix på PR-head separerade testet för avkortad body från testet för felaktig HTTP Content-Length. Fixen ändrade testfixturen och lade till ett separat header-regressionstest; adapterimplementationen ändrades inte.
- Post-merge CI startade: GeoPackage validation #121, Snapshot storage #870 och customer UI #1112. Vid dokumentationstillfället är alla tre fortfarande `in_progress`; merge ska inte beskrivas som bevis på att dessa post-merge-körningar passerat.
- **Nästa steg:** invänta och verifiera samtliga tre post-merge CI-körningar. Därefter ta fram fullständig STAC-inventering med faktiska asset-hrefs, verifiera asset-host enbart från källmetadata och kör plan-only för Luleå (2580) och Boden (2582). Ingen faktisk GET före separat rättighets-, ändamåls-, dataskydds- och retentionkontroll.
- **Avgränsning:** ingen live asset-GET, ZIP-download, Azure-write, permanent lagring, produktionsimport eller kundpublicering har utförts.

---

## 2026-12-06 – Lantmäteriet: bounded ephemeral read-only ZIP-adapter (PR under arbete)

- En separat adapter `scripts/lantmateriet_bounded_readonly_download.py` är tillagd. Standardläge är plan-only utan nätverksanrop; faktisk hämtning kräver både `--download` och `--confirm-authorized-download`, explicit host-allowlist och en/två explicita kommuner.
- Adaptern kräver komplett STAC-inventering och exakt 290/290-kodtäckning mot SCB-registret, exakt en ZIP-dataasset per vald kommun, känd positiv storlek, HTTPS och storleksgränser (64 MiB/paket, 128 MiB totalt som standard). Den verifierar byteantal och stödd SHA-256-checksumma.
- ZIP-filer hämtas endast till temporär katalog, valideras med befintlig `validate_archive()` och raderas vid processens slut. Ingen Azure-write, permanent lagring, publicering eller aktiv versionsändring ingår.
- Syntetiska tester har lagts till och kopplats till GeoPackage CI; de har ännu inte körts på denna PR-head.
- **Nästa steg:** verifiera CI; använd därefter endast plan-only mot fullständig sparad STAC-discovery JSON. Identifiera och verifiera asset-host från faktisk STAC-data innan någon GET. Rättighets-/GDPR-/retentiongrind måste godkännas separat före faktisk nedladdning.

---

## 2026-12-06 – Lantmäteriet: nationell release kopplad till validerat inventory-envelope – MERGAD PR #1047

- PR [#1047](https://github.com/dahlinrobert-lgtm/Skog/pull/1047) är mergad i `main`. Merge commit: `51b171bc1bca5f9c179b2379b323aa7178bb737f`; slutlig PR-head: `8116729eb2c88738b58f6c1a7c843380f31e7b93`.
- `NationalReleaseStore.publish()` tar ett enda SHA-256-validerat `inventory_envelope`. Kommunmedlemskap och inventory-digest härleds från envelopet; release-manifestet bevarar envelopet och binder source ID, collection ID, inventory-run ID, skapandetid och medlemskap. Readback verifierar manifestets medlemskap och digest mot envelopet.
- JSON-serialiseringen använder exakt de kanoniska bytes som skrivs för både manifest och aktiv pekare; SHA-256 beräknas över samma byteinnehåll. Regressionstestet kontrollerar att aktiv pekare är giltig JSON utan suffixbytes.
- Post-merge CI på slutlig PR-head: Lantmäteriet GeoPackage validation, Snapshot storage tests och Skogskoll customer UI tests – samtliga `success`.
- Tidigare CI-fel i PR-historiken är därmed åtgärdade och ska inte beskrivas som aktuellt blockerande fel.
- **Avgränsning:** detta är fortsatt en lokal metadata-/referensmodell. Ingen STAC-livehämtning, ZIP-download, Azure-write, produktionsimport eller kundpublicering utfördes. Kommersiella/GDPR-rättigheter och eventuell 290-paketsimport är separata grindar.
- **Nästa steg:** bygg en separat read-only/torrkörningsadapter för avgränsad ZIP-hämtning och exakt main-validator, först efter separat granskning av rättigheter och dataskydd. Ingen produktionswrite före uttryckligt godkännande.

---

## 2026-12-06 – Lantmäteriet: kompletterad LF-hantering efter CI #114/#862 (PR #1047)

- GeoPackage validation #114 och Snapshot storage #862 verifierade att write-steget nu lade till LF korrekt, men readback/hashningen tog fortfarande bort literal-sekvensen backslash+n i stället för en faktisk LF-byte.
- Följdfel: `json.loads(active.json)` fick trailing LF kvar efter att hashberäkningen inte normaliserat bytes på avsett sätt. Regressionstestets egna bytes-literal förväntade också fel sekvens.
- Ny commit använder `removesuffix(b"\\n")` för både aktiv pekares readback-hash och manifesthash, och testet kontrollerar riktig LF-terminator samt frånvaro av literal backslash-n.
- Ändringen är pushad till PR-branchen; ny CI-verifiering återstår. Ingen produktionsrelease eller Azure-resurs är ändrad.

## 2026-12-06 – Lantmäteriet: andra CI-felsvängen för active pointer

- Körningarna GeoPackage validation #111 och Snapshot storage #859 på head `ae4a10b31cda03bed28b25a56a6822c3dfb69f42` föll åter på samma serialiseringsrad: filen innehöll fortfarande Python-litteralen `b"\\\\n"`, vilket skriver två byte (backslash och n) i stället för LF. Det visar att föregående ersättning inte ändrade den faktiska källrepresentationen.
- Ny commit korrigerar radens exakta källtext till `b"\\n"` (Python bytes-literal för LF) och lägger till testassertioner för att active pointer slutar med LF och inte innehåller literal backslash-n.
- Snapshot storage-testet rapporterade 668 tester, 7 fel/failures; huvuddelen är följdfel från ogiltig active.json. Tom-envelope-testets feltext är redan anpassad.
- Ny CI för den nya committen måste verifiera den faktiska källtexten och testutfallet. Ingen merge, Azure-write eller produktionsimport har skett.

## 2026-12-06 – Lantmäteriet: korrigering efter CI-fel i nationell release (PR #1047)

- CI-körningarna GeoPackage validation #109 och Snapshot storage #857 på head `59ad3578a1d412aabbb65107b399f5b1a56b6ef9` hittade samma rotorsak i den nya `scripts/lantmateriet_national_release.py`: active-pointerns JSON-radbrytning skrevs som bokstavliga `\\n`-tecken i stället för en radbrytning. Efterföljande `json.loads(active.json)` gav `JSONDecodeError: Extra data`.
- Samma körningar visade ett testkontraktsfel: tomt envelope avvisas först med `invalid source_id`, men testet förväntade `non-empty`. Testförväntningen är justerad till validerarens faktiska kontrakt.
- CI-loggen visar att GeoPackage-jobbets övriga setup/beroendeinstallation passerade; Snapshot storage körde 668 tester och hade 8 fel/failures i den nya release-testsviten, där huvudparten följde av ogiltigt active.json.
- Korrigeringarna är gjorda på PR-branch och behöver ny CI-körning. De har inte mergats.
- Ingen Azure-write, källdataimport, kundpublicering eller ändring av aktiv produktionsrelease har utförts.

## 2026-12-06 – Lantmäteriet: nationell release binds till inventory-envelope (PR under arbete)

- Efter merge av PR #1046 (merge commit `3559f3af8bd6507647fbe82900fbb83eaee61084`) kopplas den lokala nationella release-referensmodellen till `scripts/lantmateriet_inventory_envelope.py`.
- `NationalReleaseStore.publish()` tar nu ett enda `inventory_envelope`; kommunkodslista och inventory-digest härleds från envelope efter SHA-256-validering och kan inte längre skickas in separat.
- Release-manifestet bevarar hela det validerade envelope-underlaget och binder digest, source ID, collection ID, inventory-run ID, skapandetid och exakt kommunmedlemskap. Läsning av aktiv release kontrollerar även att manifestets medlemslista matchar envelopet.
- Syntetiska tester täcker komplett publicering/readback, tampering, ogiltigt envelope, saknad kommun, idempotent retry, release-ID-konflikt, korrupt aktiv release, pointer-fel och att kommunernas aktiva versioner inte ändras.
- Ändringen är fortfarande en lokal metadata-/referensmodell. Ingen STAC-livehämtning, ZIP-download, Azure-write, produktionsimport eller kundpublicering ingår.
- **Nästa steg:** invänta och granska CI för PR:n. Vid grönt CI kan nästa fas vara read-only/torrkörningsadapter för avgränsad ZIP-hämtning och exakt main-validator, separat från rättighetsgrinden. 290-paketsimport och Azure-write kräver fortsatt uttryckligt separat godkännande.

---
## 2026-12-06 – SCB:s befintliga kommungeometrier: 2024–2026 QA

- Read-only QA har nu genomförts på OneDrive-originalen `Kommun_2024.gml`, `Kommun_2025.gml` och `Kommun_2026.gml`.
- Alla tre har 290 features, EPSG:3006, 290 unika kommunkoder med exakt mängdmatchning mot SCB 2026-korsreferensen, korrekt årsvärde, välformad XML och inga null-/tomma geometrier.
- Ogiltiga topologier: 2024 6/290 (Leksand, Heby, Berg, Örebro, Vara, Strängnäs); 2025 1/290 (Leksand); 2026 1/290 (Leksand). Leksands självskärning ligger vid samma rapporterade koordinat i samtliga tre år.
- 2026 är därmed den bästa aktuella basen av de undersökta årgångarna, men ska inte godkännas för produktion förrän Leksandsavvikelsen har en explicit policy. Original ska bevaras; eventuell `make_valid`-geometri blir separat härlett derivat.
- QA-CSV:ns tidigare ERROR/0-byte-status för 2024–2026 motsäger de nu lästa råfilerna. Bevara historisk QA och dokumentera ny QA knuten till SHA-256.
- **Nästa steg:** bedöm Leksands självskärning och gör separat licens-/villkorskontroll för SCB WFS. Därefter kan en kommungeometri-referens byggas från 2026 med original + eventuellt godkänt derivat, utan ny SCB-hämtning.
## 2026 års GML – read-only geometrisk QA genomförd 2026-12-06

Den befintliga OneDrive-filen `raw/Kommun_2026.gml` hämtades via filanslutningen till en tillfällig analysmiljö och lästes utan att originalet ändrades.

- Filstorlek: 16 187 762 byte.
- SHA-256: `5b4d0d1833ef7ff2a01beed59fa1494cc8350bb901991606d7c830f5fff17121`.
- XML är välformad.
- GDAL/pyogrio identifierar lagret `Kommun_2026`, 290 features och EPSG:3006.
- Exakt 290 unika fyrsiffriga `Kommunkod`; mängden matchar exakt samtliga 290 koder i `data-platform/reference/municipality_codes_scb_2026.csv` (0 saknade och 0 okända koder).
- Alla 290 årsvärden är 2026. 0 saknade kommunkoder, kommunnamn eller geometrier; 0 tomma geometrier.
- Geometrityper: 148 Polygon och 142 MultiPolygon; totalt 959 polygonkomponenter och 534 701 koordinatpar.
- Topologisk giltighet: 289/290 giltiga. Den enda ogiltiga geometrin är Leksands kommun (2029), med `Self-intersection[6742425.268 521414.457]`.
- En separat, icke-beständig `make_valid`-diagnostik gav en giltig MultiPolygon med 11 delar. Areaskillnaden mot originalgeometrin var cirka +11 808 m² (+0,000833 %). Ingen reparation har skrivits tillbaka eller godkänts som produktionsderivat.

**Reviderad slutsats:** 2026 års fil är en faktisk, läsbar SCB WFS GML med fullständig 290/290-kodtäckning och rätt CRS. Den tidigare QA-CSV:ns `ERROR`/0-byte-rad för 2026 motsvarar alltså inte den nuvarande råfilens innehåll. Rapportavvikelsen ska bevaras och förklaras, inte skrivas över. Filen är nästan godkänd som geometriskt referensunderlag, men en topologisk avvikelse återstår. Exakt kodmängd, CRS och innehåll är nu verifierade; extern användningslicens är fortfarande separat ej verifierad.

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
## 2026-12-06 – Kontroll av befintlig SCB-kommungeometri

- GitHub `main` har kontrollerats före fortsatt arbete. Den befintliga `data-platform/reference/municipality_codes_scb_2026.csv` innehåller 290 kommuners kod/namn och CC0-metadata, men ingen geometri.
- Lantmäteriets Ortnamn-GeoPackage/index innehåller kommunmärkta ortnamnspunkter/etikettpositioner, inte kommunpolygoner.
- Ingen verifierad kommun-/länsgränsgeometri hittades i den riktade sökningen i GitHub `main`. Tidigare geometri-audit anger också att nationell kommungräns-/adjacensdata inte användes.
- Lantmäteriets kommunvisa fastighetsindelningspaket är inte automatiskt administrativa kommungränser.
- **Nästa steg:** kontrollera lagringsinventeringen/OneDrive efter befintlig SCB- eller Lantmäteriet-administrativ geometri. Om den saknas, hämta officiell SCB-geometri read-only och QA-verifiera CRS, lager, täckning, kodnycklar, topologi och checksummor innan Sentinel-inventeringen.
- Ingen extern geometri hämtades och ingen kod, källdata eller drift ändrades.

## 2026-12-06 – Sentinel-baserad skogsförändringsbevakning: förstudie påbörjad

- GitHub `main` har kontrollerats före arbetet. Förstudien finns i `docs/SENTINEL_FOREST_CHANGE_FEASIBILITY_2026-12-06.md` på en separat dokumentationsbranch/PR.
- Korrigerad pilotgeografi: utvalda kommuner och/eller län, inte jaktområden. Älgdata-pilotens områden ska inte återanvändas som skogsövervakningens analysområden.
- Befintlig `scripts/monitor.py` använder redan CDSE STAC för `sentinel-1-grd` och `sentinel-2-l2a`, men den nuvarande Gräsmyr-konfigurationen hämtar endast scenmetadata. Ingen rasterhämtning eller pixelbaserad förändringsanalys finns verifierad i detta flöde.
- Sentinel-data är fri/full/öppen enligt EU:s Sentinel-villkor; CDSE API:er och bearbetning har separata kvoter. Maxar-inköp skjuts åt sidan.
- Ingen kod, rasterdata, Azure-resurs, schemaläggning eller kundfunktion har ändrats. Ingen satellitbild har laddats ned i denna förstudie.
- **Nästa steg:** fastställ pilotens kommunkoder/län och bygg en separat read-only STAC-inventering med komplett pagination och kvalitets-/täckningsmått. Första körningen ska vara baslinje utan larm. Därefter väljs referensavverkningar för rasteranalys.

## 2026-12-06 – Lantmäteriet: inventory-envelope och strikt typning under implementation

- Efter merge av readiness-audit PR #1045 har en separat branch skapats för ett kanoniskt, SHA-256-bundet STAC-inventory-envelope. Envelopet binder source, collection, inventory-run, tidpunkt och sorterade kommunkoder till asset-nyckel, byteantal och valfri käll-SHA-256.
- Kommunmodellens numeriska manifestfält ändras till strikt typkontroll så att bool inte accepteras som int.
- Syntetiska tester täcker digest, manipulerat innehåll, dubbletter, sortering och boolvärden.
- Ändringen är ännu inte mergad och behöver CI-verifiering. Detta är metadata-/referenskod; ingen STAC-livehämtning, ZIP-download, Azure-write eller produktionsimport ingår.

---

## 2026-12-06 – Lantmäteriet: read-only granskning av produktionskedjan

- Efter lyckad syntetisk Azure-probe och merge av PR #1044 granskades på `main` publiceringsmodellerna `scripts/lantmateriet_municipal_publication.py` och `scripts/lantmateriet_national_release.py`, Azure-adaptern, QA-/STAC-dokumentation och rättighetsunderlaget. Rapport: `docs/LANTMATERIET_PRODUCTION_PIPELINE_READINESS_AUDIT_2026-12-06.md`.
- Kommun- och nationell publiceringsmodell är uttryckligen lokala referensmodeller som lagrar manifest/metadata, inte payload och inte Azure-/Supabase-produktionsadaptrar. Ingen komplett produktionskedja från STAC till nationell release är verifierad.
- Identifierade luckor: nationell kodlista/digest tillhandahålls av anroparen och binds inte själv till ett verifierat inventory-envelope; kommunmodellens numeriska fält kan acceptera bool som int; 50-paket-QA är ett urval och får inte extrapoleras till 290; QA-varningar behöver explicita publiceringsregler.
- Rättighetsgrinden för LM2026/171968 kvarstår separat: GDPR-rättslig grund, nödvändig retention/gallring, attribution, Azure-konfiguration, bolagsövergång och spärr mot fristående rådataexport. OAPIF ingår inte.
- Ingen kod, källdata, Azure-resurs eller aktiv release ändrades. Ingen produktionsimport eller kundpublicering utfördes.
- **Nästa steg:** implementera en versionsbunden inventory-envelope som kanoniskt binder komplett STAC-inventory till kommunkodslista och digest; lägg till strikt typvalidering/tester; bygg därefter read-only/torrkörningsadapter för begränsad ZIP-hämtning och exakt main-validator. Ingen Azure-write för produktionspaket före separat godkännande.

---

## 2026-12-06 – Lantmäteriet Azure synthetic create-only upload probe: liveverifierad

- GitHub Actions-körning [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47703995155) slutfördes med `success` på `main`, commit `208eb5e7db40dc782dac0be9ca8174a37feaea84`, workflow `.github/workflows/lantmateriet-azure-synthetic-upload-probe.yml`.
- Loggen verifierar explicit `confirm_synthetic_write=true`, OIDC-login med den separata Lantmäteriet-identiteten och exakt förväntad subscription `e758647f-da18-4063-adfd-f1ce79d5d2af`. Installerad SDK var `azure-storage-blob 12.31.1` och `azure-identity 1.27.1`.
- Den faktiska adaptern `publish_delivery` kördes mot containern `lantmateriet-fastighetsdata` med leverans-ID `synthetic-run-47703995155`. Första publiceringen rapporterade `newly_uploaded_packages=1`, `manifest_created=true`, `package_count=1`, status `published`. Manifestet skrevs alltså efter paketet.
- Adaptervägen verifierar både metadata och nedladdat innehåll för nyuppladdade objekt (SHA-256 och byteantal). Körningen returnerade pakethash `9f4605f4f048c2fd44a5dc0b341893532fbc8619925b1129235c6806f8cd3ff4` och manifesthash `ba25d3a8cb3fb3dd1672a14bb160c763faacb57edc4ede5140662c25ef94579f`.
- Identisk andra körning rapporterade `newly_uploaded_packages=0` och `manifest_created=false`, med samma manifesthash. Det verifierar idempotent retry för identisk leverans.
- Exakt två beständiga objekt redovisades: `deliveries/synthetic-run-47703995155/packages/synthetic.zip` och `deliveries/synthetic-run-47703995155/manifest.json`. Loggen anger `cleanup: none; objects retained for audit`. Workflowkoden utför ingen listning, delete, overwrite eller automatisk cleanup.
- **Verifierad slutsats:** verklig Azure create-only-upload, readback av paket/manifest och identisk retry har nu passerat med den dedikerade identiteten och den faktiska adaptern. Detta är inte en produktionsimport.
- **Avgränsning:** testet täcker en syntetisk ZIP och manifest i en leverans. Det verifierar inte parallella skrivkonflikter, storleks-/volymbeteende för 290 paket, immutability/WORM-policy i sig eller fullständig inventering av alternativa Azure-behörighetsvägar. De två testobjekten ska ligga kvar för audit.
- **Nästa steg:** uppdatera adapter-/statusdokumentation (denna notering). Därefter gör en separat, read-only granskning av produktionsleveransens källvalidering, package inventory och rättighetsgrind. Importera inte de 290 kommunpaketen eller aktivera kundvisning förrän separat godkännande och kommersiell rättighetskontroll är klara.

---

## 2026-12-06 – Lantmäteriet importadapter: förberedelse för syntetisk Azure-write

- Senaste `main` har granskats efter merge av dokumentations-PR #1042. Den faktiska adaptern finns i `scripts/lantmateriet_azure_blob_import.py`; den tar en komplett lokal leverans, verifierar fillista/storlek/SHA-256, laddar upp med `overwrite=False`, läser tillbaka metadata och innehåll och skriver manifest sist. Den skapar ingen Azure-anslutning själv.
- Testerna i `tests/test_lantmateriet_azure_blob_import.py` använder fake-container plus offline Azure SDK-kontrakt. De har inte bevisat den verkliga SDK:ns readback-stream eller Azure-serverns create-only-beteende.
- Kodgranskningen identifierade ett kompatibilitetsgap: Azure SDK:s `StorageStreamDownloader` exponerar chunk-API; adapterhashningen förutsatte `read()`. PR:n lägger till stöd för både `read()` och `chunks()`, och hårdnar sökvägs-/symlinkvalidering för att hindra path traversal, symlink-escape och att extra nästlade `manifest.json` undantas från fillistekontrollen.
- Nytt manuellt workflow `.github/workflows/lantmateriet-azure-synthetic-upload-probe.yml` är avsett att skapa exakt två syntetiska blobbar per unikt GitHub run ID (ett ZIP och ett manifest), köra adaptern två gånger och verifiera create-only första körningen samt idempotent retry. Det har explicit boolean-gate `confirm_synthetic_write`, använder bara den dedikerade Lantmäteriet-identiteten och har ingen list-/delete-/overwrite-/cleanup-operation.
- **Ingen Azure-write har genomförts av detta steg.** Workflowet ska inte köras förrän användaren uttryckligen godkänt den beständiga syntetiska uppladdningen. De två objekten kommer att lämnas kvar för audit.
- Nästa steg efter PR-merge och gröna CI-kontroller: användaren godkänner och startar den manuella syntetiska write-proben. Först därefter bedöms verkligt Azure create-only/readback/retry. 290 kommunpaket och produktionsdata förblir utanför denna fas.

---

## 2026-12-06 – Lantmäteriet Azure OIDC och containerbehörighet verifierade live (körning #4)

- Lantmäteriets workflow använder den separata GitHub repository secret `AZURE_CLIENT_ID_LANTMATERIET_FASTIGHET`. Entra-portalskärmbilden visar appregistreringen `skogskoll-lantmateriet` med Application (client) ID `785588a0-e338-4040-a18f-3631fd2be2ba`; GitHub Settings-skärmbilden visar att secret med motsvarande namn skapats. Secret-värdet visas maskerat i Actions-loggen.
- Körning #3 ([run 47702419399](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702419399)) bevisade att OIDC-inloggning och val av förväntad subscription lyckades. Azure nekade containerlistning, men Azure CLI använde texten `You do not have the required permissions needed to perform this operation.` som den dåvarande workflowmatchningen inte kände igen. PR #1041 ändrade endast matchningen av förväntade behörighetsnekanden.
- Efter merge av PR #1041 slutfördes manuell main-körning #4 ([run 47702664405](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702664405), commit `9d45d9a63b64ed5221aebeebf023ba7360dcda40`) med conclusion `success`. Alla jobbsteg passerade: klient-ID-konfiguration, main-/RBAC-bekräftelse, Azure OIDC-login, verifiering av subscription, nekad containerenumerering, nekad `Blob.List` i målcontainern, nekad bloblistning i annan container (`metadata`) och positiv läsning av den namngivna canaryn.
- Canary-objektet `__permission_probe__/oidc-canary.txt` finns i containern `lantmateriet-fastighetsdata` och lästes framgångsrikt av den dedikerade identiteten. Azure-loggen verifierar `contentLength=204`, blobnamnet, och SHA-256 för den nedladdade testfilen: `61d6a71bebf38337f2fb631fe9baa6096491a034240bd05dd2334bde70ec0ed8`. Innehållet är syntetiskt testinnehåll, inte Lantmäteriet-produktionsdata.
- **Verifierad slutsats:** GitHub OIDC-federeringen fungerar från repo `dahlinrobert-lgtm/Skog` på `main`, mot tenant `1aca8cf3-88c0-4883-8e34-7ef391fec619` och subscription `e758647f-da18-4063-adfd-f1ce79d5d2af`. Den dedikerade identiteten kan läsa en namngiven blob i den avsedda containern men nekas containerlistning, bloblistning i den avsedda containern samt bloblistning i annan container.
- **Avgränsning:** testet verifierar de specificerade operationerna och den aktuella identitetens tilldelade behörigheter. Det är inte en fullständig inventering av alla möjliga Azure-åtkomstvägar, gruppbaserade/ärvda behörigheter eller andra principals. Ingen ZIP-/originaldata har laddats upp, ingen produktionsimport eller kundpublicering har utförts. Canary lämnas kvar tills separat städningsbeslut; testet utförde ingen delete-operation.
- **Nästa steg:** behåll den dedikerade identiteten och container-scope RBAC/ABAC som verifierad teknisk grund. Före produktionsimport ska pipelineoperationer, create-only/immutability-strategi och rättighetsvillkor för kommersiell lagring/visning granskas separat. Återanvänd inte denna read-only-probe som produktionsimporttest.

---

## 2026-12-06 – Lantmäteriet Azure OIDC och containerbehörighet verifierade live (körning #4)

- Efter PR #1039/1040 separeras Lantmäteriets identitet från de gemensamma Azure-identiteterna. Workflowet hämtar nu `AZURE_CLIENT_ID_LANTMATERIET_FASTIGHET` från GitHub repository secret. Entra-portalskärmbilden visar appregistreringen `skogskoll-lantmateriet` med Application (client) ID `785588a0-e338-4040-a18f-3631fd2be2ba`; GitHub Settings-skärmbilden visar att secret med motsvarande namn skapats. Secret-värdet är maskerat i Actions-loggen.
- PR #1041 rättade felklassificeringen av Azure CLI:s textbaserade behörighetsnekande. Körning #3 ([run 47702419399](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702419399)) bevisade att OIDC-inloggning och val av förväntad subscription lyckades. Azure nekade containerlistning, men workflowet kände då inte igen CLI-texten `You do not have the required permissions needed to perform this operation.` och stoppade innan resterande prober.
- Efter merge av PR #1041 slutfördes manuell main-körning #4 ([run 47702664405](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702664405)) med conclusion `success`. Alla jobbsteg passerade: dedicated client-ID-konfiguration, branch-/RBAC-bekräftelse, Azure OIDC-login, verifiering av subscription, nekad containerenumerering, nekad `Blob.List` i målcontainern, nekad bloblistning i annan container (`metadata`) och positiv läsning av den namngivna canaryn.
- Canary-objektet `__permission_probe__/oidc-canary.txt` finns i containern `lantmateriet-fastighetsdata` och lästes framgångsrikt av den dedikerade identiteten. Objektet är syntetiskt testinnehåll (204 byte enligt Azure Portal), inte Lantmäteriet-produktionsdata.
- **Verifierad slutsats:** den dedikerade appregistreringens GitHub OIDC-federering fungerar från repo `dahlinrobert-lgtm/Skog` på `main`, mot tenant `1aca8cf3-88c0-4883-8e34-7ef391fec619` och subscription `e758647f-da18-4063-adfd-f1ce79d5d2af`. Testidentiteten kan läsa en namngiven blob i avsedd container men nekas containerlistning, bloblistning i avsedd container och bloblistning i annan container.
- **Avgränsning:** testet verifierar de specificerade operationerna och den aktuella identitetens tilldelade behörigheter. Det är inte en fullständig inventering av alla tänkbara Azure-åtkomstvägar, gruppbaserade/ärvda behörigheter eller andra principals. Ingen ZIP-/originaldata har laddats upp, ingen kundpublicering eller produktionsimport har utförts. Canary lämnas kvar tills separat städningsbeslut; ingen delete-operation ingick i testet.
- **Nästa steg:** behåll den dedikerade identiteten och container-scope RBAC/ABAC som verifierad teknisk grund. Innan produktionsimport planeras, verifiera separat faktisk pipelineoperationer, create-only/immutability-strategi, rättighetsvillkor för kommersiell lagring/visning samt att inga övriga behörighetsvägar ger bredare åtkomst. Återanvänd inte denna read-only-probe som produktionsimporttest.

---

## 2026-12-06 – Lantmäteriet Azure OIDC-test #2: blockerad vid appidentifiering

- Manuell GitHub Actions-körning [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47699188917) på `main` (`0e57c58e22e37d638ca002b1d45d401f44d2d2cb`) misslyckades i steget `azure/login@v2` med `AADSTS700016`: applikationen med angivet client-id hittades inte i tenant `1aca8cf3-88c0-4883-8e34-7ef391fec619`.
- Branch-/bekräftelsegrindarna passerade. OIDC-tokenen utfärdades för subject `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main` och workflow-ref för `.github/workflows/lantmateriet-azure-readonly-access-test.yml`.
- Jobbstegen för subscription, containerlistning, Blob.List-kontrollerna och canary-read hoppades över. Därmed har varken RBAC-conditionens faktiska effekt eller namngiven blob-read verifierats. Körningen visar inte om canary-blobben finns eller har skapats.
- Felorsaken är ännu inte isolerad mellan felaktigt/otillgängligt app client-ID, tenantkontext eller appregistrering. Kontrollera i Entra app registration att Application (client) ID, Directory (tenant) ID och Service Principal stämmer med workflowets fasta env-värden. Kontrollera federerad credential `lantmateriet-main` med exakt issuer, subject och audience från jobbloggen. Ändra inte RBAC eller skapa ny identitet innan denna jämförelse är klar.
- Cloud Shell-sessionen kopplades ned enligt användarens bild. Det finns ingen Cloud Shell-output som bekräftar att canary-uploadkommandot slutfördes. Betrakta därför canary som ej verifierad; kontrollera fil/objektexistens innan eventuell ny create-only upload. Återanslutning i Cloud Shell är normal sessionshantering; inget indikerar att detta orsakade GitHub OIDC-felet.
- Nästa steg: verifiera appregistreringens IDs och federerade credential i Entra, därefter korrigera endast den felaktiga workflow-/Entra-inställningen. Kontrollera om canary finns och skapa den endast om den saknas, utan overwrite. Kör sedan read-only-workflowet igen. Ingen ZIP-/originaldata-upload ingår.

---
## 2026-12-06 – Lantmäteriet Azure RBAC: roll och tilldelning verifierade

- Användarens Cloud Shell-utskrift visar att customrollen `Skogsspan Lantmateriet Blob Writer` skapades med ID `76b62011-4b1f-48f1-a03c-fa556d4a8897`. Den har endast DataActions för blob read/write och inga Actions, NotActions eller NotDataActions.
- Rolltilldelning skapad: ID `1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2`, principal `ef30cf06-9d72-49f9-b3f1-256882a442ba`, exakt container-scope `.../containers/lantmateriet-fastighetsdata`, condition version `2.0` med `!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'})`.
- En separat `az role assignment list --all`-inventering filtrerad på principal-ID returnerade exakt denna enda tilldelning. Detta verifierar att ingen ytterligare direkt rolltilldelning till principalen finns i den aktuella prenumerationens inventering. Det är inte en fullständig kontroll av eventuella gruppbaserade behörigheter eller andra åtkomstmekanismer.
- Read-only OIDC-workflowet efter PR #1036 är ännu inte kört. Ingen canary har skapats och ingen blob har skrivits. En beständig syntetisk canary under `__permission_probe__/` kräver uttryckligt användargodkännande innan write.
- Nästa steg: efter godkännande skapa endast den syntetiska canaryn, därefter köra manuellt read-only OIDC-workflow och kontrollera både förväntade 403-svar och lyckad läsning av namngiven blob. Ingen ZIP-/originaldata-upload ingår.

---

## 2026-12-06 – Lantmäteriet Azure RBAC: rolltilldelning skapad med ABAC

- Användarens Cloud Shell-utskrift visar att rolltilldelningen nu skapades framgångsrikt. Assignment ID: `1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2`.
- Principal: Service Principal Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba`; role definition ID `76b62011-4b1f-48f1-a03c-fa556d4a8897` (`Skogsspan Lantmateriet Blob Writer`).
- Scope är exakt containern `lantmateriet-fastighetsdata` under storage account `stskogkolldata` i resource group `rg-skogskoll-data`.
- Tilldelningen innehåller condition version `2.0`: `!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'})`. Azure CLI returnerade assignment-objektet med rätt principal, roll, scope och condition.
- Den föregående inventeringskommandoraden med `--all` plus `--scope` gav CLI-felet att group/scope inte ska anges med `--all`; därför är en fullständig inventering av andra/ärvda tilldelningar ännu inte verifierad. Gör separat inventering med `az role assignment list --all` och filtrera principal-ID, och kontrollera även eventuella bredare grupp-/ärvda behörigheter innan åtkomsttest.
- Read-only OIDC-workflowet efter PR #1036 är ännu inte kört. Canary saknas enligt tidigare status. Ingen Azure-blob har skrivits; syntetisk canary-write kräver uttryckligt godkännande.

---

## 2026-12-06 – Lantmäteriet Azure RBAC: custom role skapad, tilldelning blockerad av Bash

- Cloud Shell-utskriften från användaren visar att custom role definition skapades i prenumerationen: `Skogsspan Lantmateriet Blob Writer`, role definition ID `76b62011-4b1f-48f1-a03c-fa556d4a8897`. Liveutskriften visar exakt två DataActions: blob `read` och `write`; Actions, NotActions och NotDataActions är tomma.
- Försöket att skapa role assignment kördes inte färdigt: interaktiv Bash avbröt vid `bash: !: event not found` när ABAC-villkoret innehöll `!`. CLI:s meddelande om `--condition-version` är följdfel eftersom `--condition` inte skickades vidare. Därmed är ingen ny rolltilldelning verifierad eller skapad genom detta försök.
- Tilldelningsmålet är fortsatt service principal Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba` på exakt container-scope för `lantmateriet-fastighetsdata`, med condition version `2.0` och villkoret `!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'})`.
- Nästa steg: i samma Cloud Shell kör `set +H` (stänger av Bash history expansion), kontrollera först befintliga tilldelningar för principalen på scope, och skapa därefter tilldelningen med samma condition. Kontrollera efteråt tilldelningens principal, roll-ID, scope, condition och conditionVersion. Kontrollera även ärvda/andra direkta behörigheter innan positiv åtkomsttestning.
- Read-only OIDC-workflowet finns efter PR #1036 men är ännu inte kört. Ingen canary har skapats och ingen Azure-blob har skrivits. Syntetisk canary-write kräver fortsatt uttryckligt godkännande.

---

## 2026-12-06 – Lantmäteriet: Azure-importpilot, ABAC-villkor krävs före RBAC

- Rättighetsunderlaget för Fastighetsindelning Nedladdning, vektor, ärende LM2026/171968, är dokumenterat i `docs/rights-and-restrictions-matrix.md`: bifall för den beskrivna kommersiella kart-/analystjänsten och den angivna Azure-miljön Sweden Central/LRS. Följ CC BY 4.0-attribution och behandla personuppgifter endast för godkänt ändamål och nödvändig omfattning. Rådata får inte erbjudas som fristående nedladdningsprodukt eller vidareförsäljas. OAPIF är separat.
- Den privata containern `lantmateriet-fastighetsdata` är skapad och portalverifierad tom. Den tidigare nio-containersinventeringen är en historisk ögonblicksbild; se kompletteringen i `docs/LANTMATERIET_AZURE_CONTAINER_INVENTORY_2026-12-06.md`.
- Appregistrering/service principal `skogskoll-lantmateriet` och federerad credential `lantmateriet-main` är skapade. Client ID `785588a0-e338-4040-a18f-3631fd2be2ba`; service principal Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba`; tenant `1aca8cf3-88c0-4883-8e34-7ef391fec619`.
- Container-IAM-inventeringen visar ännu ingen egen rolltilldelning för denna service principal. Den föreslagna customrollen med Blob read/write men utan delete/move är endast en JSON-specifikation; den är inte skapad eller tilldelad. `blobs/read` inkluderar `Blob.List`, vilket måste nekas med ABAC-condition på rolltilldelningen. Ingen separat Azure-importworkflow finns.
- PR [#1033](https://github.com/dahlinrobert-lgtm/Skog/pull/1033) är mergad i main med merge commit `0790891748a61b2c77b829eaa7a50fd28dcee7d3`. Readback-verifiering av nyskapade paket och manifest är nu implementerad; metadata, byteantal och SHA-256 jämförs med källan innan publicering. Syntetiska tester täcker lyckad readback, mismatch fail-closed och att ofullständiga/orphan-objekt inte raderas. PR-kontrollerna Lantmäteriet QA #97 (run 47688706688) och Snapshot storage #849 (run 47688706675) passerade. Post-merge-kontrollerna Lantmäteriet QA #99 (47688871294), Snapshot storage #851 (47688871377) och customer UI #1054 (47688871258) är nu `success`. Regional monitoring #711 (47688871336) var fortfarande `in_progress` vid senaste kontroll.
- Ingen Azure-upload, tokenutväxling, RBAC-ändring eller kundpublicering har utförts. Readback-kod och SDK-kontrakt är ännu inte verifierade mot Azure Storage-servern.
- **Säkerhetskorrigering före RBAC:** Microsofts Azure ABAC-dokumentation visar att DataAction `.../blobs/read` även tillåter `Blob.List`. Customrollen ensam kan därför inte beskrivas som listningsfri. Tilldelningen måste ha condition version `2.0` med `!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'})`, så att läsning av namngivna blobbar tillåts men listning av blobbar nekas. Se `docs/LANTMATERIET_CUSTOM_BLOB_ROLE_2026-12-06.md`. Denna condition är ännu inte tilldelad eller liveverifierad.
- **Nästa steg:** kontrollera aktuell container-IAM och ärvda behörigheter, skapa/tilldela customrollen på exakt container-scope med den obligatoriska ABAC-conditionen, och verifiera att conditionen visas på tilldelningen. Ett manuellt, read-only OIDC-kontrollworkflow är nu förberett i `.github/workflows/lantmateriet-azure-readonly-access-test.yml`; det testar nekad container-/bloblistning utanför rätt scope och positiv läsning av en namngiven syntetisk canary. Workflowet får köras först efter rolltilldelning och efter att en canary finns. Ingen syntetisk Azure-write eller verklig ZIP-upload förrän användaren uttryckligen godkänt testskrivning och testobjektets beständiga plats.

---

## 2026-12-06 – Lantmäteriet STAC coverage audit: PR #1029 mergad och CI verifierad

- PR [#1029](https://github.com/dahlinrobert-lgtm/Skog/pull/1029) är mergad till `main`, merge commit `5a91f4f284fc300a8c5146b60888449b568eb6c9`.
- Samtliga fyra post-merge-workflows på merge-commiten slutfördes med `success`: Snapshot storage tests #847 (run 47673238231), Lantmäteriet GeoPackage validation #95 (run 47673238281), Skogskoll customer UI tests #1046 (run 47673238282) och Regional forest-change monitoring #710 (run 47673238229).
- PR #1029:s auditfunktion är nu del av main och skriver täckningssummering i det manuella read-only STAC item-inventory-workflowet. Syntetiska tester ingår i Lantmäteriets GeoPackage QA.
- Efter merge verifierades den manuella livekörningen [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47686869990) på `main` (`8a0c685fcc692535f6891bea0d419cb408c2b77d`), status `success`. Jobbet `stac-item-inventory` passerade inklusive autentiserad läsning av hela item-/assetkatalogen.
- Liveauditens logg visar `COLLECTION_ID=fastighetsindelning`, `COLLECTION_PAGES=1`, `ITEM_PAGES=29`, `ITEM_COUNT=290`, `EXPECTED_MUNICIPALITIES=290`, `OBSERVED_ITEM_COUNT=290`, `DISTINCT_VALID_CODES=290` och `COVERAGE_EXACT=true`. Avvikelselistorna `DUPLICATE_CODES`, `INVALID_ITEM_IDS`, `MISSING_CODES` och `UNKNOWN_CODES` är tomma. `ASSET_COUNT=290`, `KNOWN_ASSET_SIZE_BYTES=4077655370`, `ASSETS_MISSING_SIZE=0` och `ITEMS_WITHOUT_EXACTLY_ONE_DATA_ASSET=[]`.
- Körningen avslutades med `STATUS=complete_read_only_item_inventory`, `ASSET_DOWNLOADS=0` och `AZURE_WRITES=0`. Därmed är den fullständiga efter-merge-katalogbaslinjen liveverifierad. Storleken 4 077 655 370 byte är STAC-metadata, inte verifierad nedladdad filvolym.
- Ingen assetnedladdning, Azure-write eller kundpublicering ingår. Teknisk metadataåtkomst är inte kommersiellt lagrings-/visningsbesked.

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

## 2026-12-05 – Lantmäteriet: interaktiv HTML-karta för kontaktpunkter

- Read-only diagnostisk karta tillagd: [lantmateriet-contact-points-map.html](../lantmateriet-contact-points-map.html). Den visar de 13 kontaktpunkterna från Shapely 2.2.0-rapporten, filtrering per kommun/FID/objekttyp, koordinater i EPSG:3006 och länk till Min karta.
- Kartans punktkoordinater kommer från `docs/LANTMATERIET_12_LINE_CONTACT_AUDIT_SHAPELY_2_2_0_2026-12-05.md`; koordinaterna projiceras till WGS84 endast för bakgrundskartans visning. Originalgeometrier ingår inte i HTML-filen.
- Kartan är ett orienterings-/granskningshjälpmedel, inte en geometri-QA, juridisk gränskontroll eller verifiering av att kontaktpunkterna är fel. Visuell jämförelse mot originalpaket/feature återstår.
- CI för PR #986:s merge-commit `3a8b258dba12f984c53f963d63558693f5d80505` har nu verifierats: GitHub Pages build/deploy och customer-ui-tests avslutades `success`.
- **Nästa konkreta steg:** använd kartan för att orientera dig och jämför vid behov punkterna med originalfeatures i Min karta/QGIS. Dokumentera endast observerade förhållanden. Därefter verifiera 2026.12-attributsemantik. Ingen geometriändring eller grannrelationsberäkning ingår.

---

## 2026-12-05 – Lantmäteriet: kontaktpunkter reproducerade med Shapely 2.2.0

- Rapporten `non_simple_line_contacts.json` hämtades direkt från OneDrive `Skogskoll/lantmateriet/feature-contact-audit-shapely-2.2.0` och granskades.
- Körningen är `complete`, read-only, Python 3.12.10, NumPy 2.3.5 och Shapely 2.2.0; 11/11 paket och 12/12 features, `errors=[]`.
- Samtliga 12 FID från featuregranskningen återkommer. Alla har `is_valid=true` och `is_simple=false`.
- 13 unika kontaktpunkter reproduceras: KN0480/FID 36000182 har två; övriga elva features har en vardera. Totalt 32 icke-angränsande segmentpar rapporteras. Se [Shapely 2.2.0-rapporten](LANTMATERIET_12_LINE_CONTACT_AUDIT_SHAPELY_2_2_0_2026-12-05.md).
- Den äldre feature-rapporten redovisar antal per FID men inte koordinater. Reproduktion kan därför bekräftas på feature-/antalnivå, inte som koordinat-för-koordinat-jämförelse mot Shapely 2.1.2.
- Alla 13 koordinater finns i den nya rapporten. Inga originalgeometrier eller källdata ändrades; ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering.
- **Nästa konkreta steg:** GIS-visuell kontroll av de 12 originalfeaturesen utan redigering; därefter fortsätt med verifiering av 2026.12-attributsemantik. Grannrelationsberäkning är inte godkänd eller påbörjad.

---

## 2026-12-05 – Lantmäteriet: efterkontroll av 12 linje-FID mot pin:ad QA-batch

- De 11 berörda original-ZIP-paketen hämtades på nytt från OneDrive och SHA-256/storlek verifierades mot `download_manifest.csv`: 11/11 matchade.
- De 11 paketvisa JSON-rapporterna från den kompletta 50-paketsbatchen granskades. Batchen är dokumenterad med Python 3.12, NumPy 2.3.5 och Shapely 2.2.0 samt QA-modulens main-blob `30bebf37165ebe734118141cb1796cd4ff57dff8`.
- Samtliga 11 rapporter hade `geometry_qa.status=complete`. Alla 12 tidigare utpekade FID återfinns i respektive `non_simple_line_fids`; inga ogiltiga geometrier rapporterades i de berörda paketen.
- Avgränsning: den pin:ade QA-modulen rapporterar icke-enkla FID och geometri-validitet men beräknar inte antal unika självkontakt-/skärningspunkter. De 13 kontaktpunkterna i feature-rapportens tabell är fortfarande endast kompletterande diagnostik från Shapely 2.1.2 och har inte reproducerats med 2.2.0.
- Den aktuella exekveringsmiljön hade Shapely 2.1.2; installation av 2.2.0 misslyckades eftersom paketindexet inte kunde nås (DNS). Ingen ny lokal 2.2.0-körning på originalen påstås.
- Ingen geometri eller källdata ändrades. Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering.
- **Nästa konkreta steg:** få tillgång till en fungerande pin:ad Python 3.12/Shapely 2.2.0-runner och reproducera just kontaktpunktsanalysen; därefter GIS-visuell kontroll och 2026.12-attributsemantik.

---

## 2026-12-05 – Lantmäteriet: featuregranskning och kundfrågemodell för fastigheter

- OneDrive Graph-hämtning återställdes genom exakta drive-item-ID:n. De 11 ZIP-paketen med de 12 rapporterade icke-enkla linjerna hämtades read-only.
- Alla 12 FID granskades mot original-GeoPackage. I den kompletterande inspektionen var samtliga `is_valid=True` men `is_simple=False`; 13 unika självkontakt-/skärningspunkter identifierades. KN0480 hade två punkter, övriga features en vardera.
- Viktig reproducerbarhetsbegränsning: feature-inspektionen kördes med Python 3.13.5, NumPy 2.3.5 och Shapely 2.1.2, inte projektets pin Shapely 2.2.0. Resultatet ska reproduceras i 2.2.0 före slutligt QA-godkännande. Ingen geometri ändrades.
- Representativa polygonpar i KN0123/1480 involverar 3D-objekttyper; i KN2029/2080 involverar paren fastighetsområden och fiskesamfälligheter. Samma `registerenhetsreferens` kan förekomma på olika objekttyper; det är inte en dubblett- eller grannskapsregel.
- Kundmålet är nu uttryckligen dokumenterat: kunden ska kunna söka på en eller flera fastighetsbeteckningar, se data på valda fastigheter och separat se grannfastigheter. Grannar måste härledas med en tydlig, versionsbunden topologisk regel för godkända fastighetsarealer; generell `intersects` mot blandlagret är inte tillräckligt.
- Nya dokument: [feature-nivårapport](LANTMATERIET_50_PACKAGE_FEATURE_REVIEW_2026-12-05.md) och [kundfrågemodell](LANTMATERIET_CUSTOMER_PROPERTY_QUERY_MODEL.md).
- Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering. Kommersiell rättighetsgrind kvarstår.
- **Nästa konkreta steg:** reproducera de 12 feature-resultaten i pin:ad Shapely 2.2.0-miljö; därefter verifiera 2026.12-beteckningssemantik och prototypa read-only uppslag av en respektive flera fastigheter innan grannrelationsimplementation.

---

## 2026-12-05 – Lantmäteriet: komplett pin:ad geometrisk QA för 50 paket

- Full batchkörning av exakt 50 förväntade ZIP-paket slutfördes i `OneDrive/Skogskoll/lantmateriet/geometry-qa-shapely-2.2.0-20261205-211226`.
- Körningen använde Python 3.12, NumPy 2.3.5 och Shapely 2.2.0 samt QA-modulen från `main` (blob SHA `30bebf37165ebe734118141cb1796cd4ff57dff8`). Direktberoenden finns pin:ade i `requirements-lantmateriet-qa.txt` (blob SHA `0a58d5231e7c98c968823555ba39f3b98c2247fd`).
- 50/50 exit code 0, strukturell status `complete`, geometrisk status `complete`; 0 ogiltiga geometrier och 0 typavvikelser.
- 12 icke-enkla linjer i 11 paket. De ska granskas på feature-nivå men inte repareras automatiskt.
- Summa av paketvisa positiva arealöverlapp över analysparametern 0,01 m²: `registerenhetsomradesyta` 15 271 par och `traktyta` 40 par. Detta är inte en nationell overlay eller antal unika nationella objekt. 0,01 m² är inte officiell tolerans; överlapp är diagnostik, inte automatiskt fel.
- Tid: 541,4 sekunder totalt. Längst var KN0980 (137,1 s), därefter KN2580 (57,2 s).
- De fyra tidigare ofullständiga paketen är nu kompletta: KN0980 (137/19 överlapp), KN1480 (1 825/0), KN2182 (26/3), KN2514 (0/0), där talen avser `registerenhetsomradesyta`/`traktyta`.
- Rapport: [LANTMATERIET_50_PACKAGE_GEOMETRY_QA_2026-12-05.md](LANTMATERIET_50_PACKAGE_GEOMETRY_QA_2026-12-05.md). OneDrive innehåller sammanställnings-CSV, 50 JSON-rapporter och 50 körloggar.
- Körningen är lokal mot main-modulen, inte en GitHub Actions-körning av de 50 datafilerna. Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering. Rättighetsfrågan kvarstår.

**Nästa konkreta steg:** granska de 12 icke-enkla linjerna och representativa överlapp på feature-nivå i paketens JSON-rapporter. Prioritera paket med flest överlapp, men behandla samtliga observationer som diagnostik. Därefter beslutas om urvalet ska utökas; ingen nationell import eller kundvisning innan rättighetsgrinden är löst.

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

## 2026-12-05 – Lantmäteriet: KN0684 och avgränsning av outrett-relation

- 50-paketsurvalet är filintegritetsverifierat: 50/50 storlek, SHA-256 och ZIP CRC matchar manifestet; varje ZIP innehåller ett GeoPackage.
- Strukturell QA mot schema v1 gav 49/50 `complete`. KN0684 stoppades av en null-`registerenhetsreferens` för objekttypen `fiskesamfällighet` utan relation i `outrettomradesinformation`.
- Read-only SQL-kontroll av alla 50 GeoPackage visar att samtliga `outrett fastighetsområde` och `outrett samfällighetsområde` har relation. Endast KN0684 innehåller den extra fiskesamfälligheten utan sådan relation.
- Produktsemantiken i befintlig dokumentation beskriver `fiskesamfällighet` som samfällt fiske, skilt från outredda områden. Validatorns tidigare antagande att varje polygon med null `registerenhetsreferens` måste ha outrett-relation är därför för generellt.
- PR-branch `fix/lantmateriet-outrett-relation-object-types` begränsar relationstvånget till de två explicita outrett-objekttyperna, behåller kontroller för orphan-rader och en-till-en-relation samt redovisar övriga null-referenspolygoner separat. Syntetiska regressionstester täcker både tillåten fiskesamfällighet utan outrett-relation och fortsatt stopp för orelaterat outrett-område.
- Ändringen är inte mergead förrän CI har verifierats. Ingen ZIP, GeoPackage, geometri eller originaldata har ändrats. Ingen import, deduplicering, Azure-write eller publicering har utförts.
- Nästa steg: verifiera PR-CI, kör om strukturell QA för samtliga 50 paket med den korrigerade validatorn och fortsätt därefter med geometrisk QA i pin:ad miljö.

---

## 2026-12-05 – Lantmäteriet: cross-package-audit och QA-beroenden

- Ny read-only modul `scripts/audit_lantmateriet_cross_package.py` jämför `objektidentitet` inom samma lager mellan kommunpaket och redovisar paket/FID-proveniens. Ingen deduplicering utförs.
- Nytt syntetiskt testpaket `tests/test_lantmateriet_cross_package.py` täcker lika gränsgeometri, olika/icke-skärande traktyta-geometri och att identiteter endast jämförs inom samma lager.
- QA-direktberoenden har pin:ats i `requirements-lantmateriet-qa.txt` till NumPy 2.3.5 och Shapely 2.2.0. Detta är inte en fullständigt hash-låst transitive lockfil.
- GitHub Actions-workflow `lantmateriet-gpkg-tests.yml` installerar nu dessa pin:ade versioner och kör cross-package-testerna.
- Ny lokal read-only kontroll av 21 ZIP-filer fann ytterligare 512 delade identiteter i lagret `granspunkt`, med 514 paketöverskridande jämförelser; alla geometrier var exakt lika. En identitet förekommer i tre paket. Detta är en separat punktklass från `registerenhetsomradespunkt`, där inga delade identiteter hittades.
- Bekräftat: 2 419 delade gränslinjeidentiteter med lika geometri; 30 delade `traktyta`-identiteter med olika, icke-skärande geometrier; inga delade identiteter i övriga tre lager.
- Reproducerbarhetsbegränsning: den lokala körningen använde Shapely 2.1.2/NumPy 2.3.5 och lokala kopior av validator/decoder vars Git-blob-SHA inte matchade senaste main. Den är inte en byte-identisk main-körning. Syntetiska tester ska verifieras i GitHub Actions med pin:ade direktberoenden.
- Rapport: [LANTMATERIET_21_PACKAGE_CROSS_PACKAGE_IDENTITY_AUDIT_2026-12-05.md](LANTMATERIET_21_PACKAGE_CROSS_PACKAGE_IDENTITY_AUDIT_2026-12-05.md).
- Ingen källdata ändrades; ingen deduplicering, import, Azure-write, gallring eller kundpublicering.
- Nästa steg: invänta CI för den nya modulen; därefter körs den mergade koden mot samma 21 paket i exakt kontrollerad miljö innan utökning till fler grupper.

---

## 2026-12-05 – Lantmäteriet: 21-pakets grann- och identitetsanalys

- OneDrive-mappen `Skogskoll/lantmateriet/validation-sample` innehåller nu 21 ZIP-paket: tidigare 12 plus grannpaketen 0461, 0488, 0586, 1472, 2029, 2082, 2326, 2514 och 2581.
- Alla 21 filer verifierades mot `download_manifest.csv`: storlek och nyberäknad SHA-256 matchade 21/21; ZIP CRC 21/21 OK; exakt ett GeoPackage i arkivroten per ZIP.
- Lokal QA: alla 21 strukturvalideringar `complete`; 2 754 014 lagerrader och 2 745 750 spatiala objekt; 0 ogiltiga geometrier, 0 geometritypsavvikelser, 7 icke-enkla linjer; 8 264 outrett-rader. Per-paketöverlapp: 7 800 polygonpar och 5 traktytappar över analysgränsen 0,01 m².
- Cross-package identitetskontroll: 2 419 delade `registerenhetsomradesgrans`-identiteter över 11 paketpar; alla 2 419 geometrier exakt lika. Detta ser ut som återgivna gränsfeatures i angränsande paket och ska bevaras med flera källprovenienser, inte klassas som felaktiga dubbletter.
- `traktyta`: 30 delade identiteter över 8 paketpar; alla geometrier olika och icke-skärande. Identitet ensam är inte global dedupliceringsnyckel.
- Inga delade identiteter hittades i `registerenhetsomradesyta`, `registerenhetsomradespunkt` eller `registerenhetsomradeslinje` i detta urval.
- Nya icke-enkla linjen i 2082: `registerenhetsomradeslinje/fid=232000381`. Totalt sju i 21 paket. Rapport: [LANTMATERIET_21_PACKAGE_NEIGHBOR_AUDIT_2026-12-05.md](LANTMATERIET_21_PACKAGE_NEIGHBOR_AUDIT_2026-12-05.md).
- Reproducerbarhetsbegränsning: lokal QA kördes i tidigare isolerad arbetskatalog; dess Python-moduler är inte verifierade byte-identiska med senaste main-blobbarna och ingen vanlig git-checkout användes. Schemafilen matchar main. Resultaten är lokal QA, inte CI-verifiering av exakt checkout.
- Ingen data eller geometri ändrades; ingen deduplicering, import, Azure-write, retention/gallring eller kundpublicering.
- Nästa steg: byte-identisk checkout med låsta beroenden och automatiserat cross-package-test för delade gränsidentiteter; därefter fortsätt i grupper mot 290 paket.

---

## 2026-12-05 – Lantmäteriet: grannkommunkoder och paketöverlapp i 12 paket

- Read-only kontroll av kommunkodsfält i 12 verifierade paket hittade 25 rader med kommunkod skild från paketets kod, i sju paket: 0480, 0584, 1473, 2080, 2380, 2580 och 2582. Tio olika främmande koder förekommer.
- Fem främmande polygoner har en `traktyta` i samma paket med exakt lika geometri. 2582 har dessutom två traktobjekt med samma `objektidentitet` som objekt i 2580, men geometrierna skiljer sig och skär inte varandra. Intern identitet ensam får därför inte användas för geometri-deduplicering över paket.
- Fyra punktobjekt i 2582 har kommunkod 2580; ingen identitetsmatchning finns i 2580. Gemensam `registerenhetsreferens` i två fall avser andra features och är inte tillräcklig dedupliceringsnyckel.
- Fem främmande outrett-informationsrader har korrekt lokal relation till polygon via `registerenhetsomradesytaid` och `omradesreferens = objektidentitet`; de länkade polygonerna har null kommunkod/registerenhetsreferens.
- `registerenhetsomradesgrans` saknar `kommunkod` och omfattas inte av kontrollen.
- Produktdokumentationen anger kommunleveransens avgränsning vid kommunenklaver, men kontrollen saknar auktoritativ gränsgeometri och fastställer inte varför dessa rader finns i respektive paket. Inför inte strikt `kommunkod == paketkod`.
- Rapport: [LANTMATERIET_CROSS_MUNICIPALITY_PACKAGE_AUDIT_2026-12-05.md](LANTMATERIET_CROSS_MUNICIPALITY_PACKAGE_AUDIT_2026-12-05.md).
- Ingen källdata/geometri ändrades; ingen deduplicering, import, Azure-write, gallring eller kundpublicering.
- Nästa steg: komplettera med grannpaketen 0461, 0488, 0586, 1472, 2029, 2082, 2326, 2514 och 2581; jämför identitet och geometri och begär sedan förtydligande från Lantmäteriet om paketurval/kommunenklaver.

---

## 2026-12-05 – Lantmäteriet: full 12-pakets auditflöde genomfört

- PR [#971](https://github.com/dahlinrobert-lgtm/Skog/pull/971) är mergad i commit `482893cd8f77f58f386cf44df9c50d7a2e763d57`.
- Tolvpaketsurvalet har nu körts genom hela `audit_archive()`-flödet i en lokal arbetskatalog baserad på de aktuella källfilerna hämtade från GitHub `main`: strukturvalidator, schema v1, SQLite-integritet, geometri-QA och semantisk överlappsklassificering.
- **Reproducerbarhetsbegränsning:** containern kunde inte göra en vanlig git-klon. Källmodulerna återställdes från GitHub-innehållet i en isolerad arbetskatalog; det är inte en byte-identisk git-checkout. Körmiljö: Shapely 2.1.2, NumPy 2.3.5. En exakt checkout med projektets låsta beroenden återstår.
- SHA-256 och storlek mot `download_manifest.csv`: 12/12 match. ZIP CRC: 12/12 OK. Varje arkiv innehöll ett GeoPackage. Alla 12 strukturvalideringar: `complete`; SQLite integrity_check: `ok`; schema v1: sju förväntade lager per paket.
- Totalt: 1 916 910 lagerrader, varav 1 912 278 spatiala objekt. 0 ogiltiga geometrier, 0 geometritypsavvikelser, 6 icke-enkla linjer.
- Polygonöverlapp över 0,01 m²: 4 451 (1 680 3D, 2 234 fiskerätt, 504 outrett, 33 konventionella 2D). `traktyta`: 4 par. Lika-geometri-par: 28. Outrett-relation: 4 632 rader; inga null-, dubblett- eller orphan-referenser.
- Resultaten matchar piloten dokumenterad i PR #971. Detaljer per kommun: [LANTMATERIET_2026_12_FULL_AUDIT_12_PACKAGES_2026-12-05.md](LANTMATERIET_2026_12_FULL_AUDIT_12_PACKAGES_2026-12-05.md).
- Originalfiler, geometrier och publiceringsytor ändrades inte. Ingen reparation, import, Azure-write eller kundpublicering utfördes.
- Nästa steg: byte-identisk körning i vanlig git-checkout med låsta beroenden; därefter utöka urvalet kontrollerat innan 290 paket.


---

## 2026-12-05 – Lantmäteriet: ZIP-hämtning återställd via Graph och geometri-QA för 12 paket

- ZIP-hämtningen via den vanliga OneDrive-connectorvägen gav fortsatt 403 `Database Is Read Only`. Genom att använda den exakta Microsoft Graph-`/content`-adressen för respektive redan listat drive item kunde samtliga 12 ZIP-arkiv hämtas till en tillfällig lokal arbetsyta. Originalfilerna i OneDrive ändrades inte.
- SHA-256 jämfördes på nytt mot `download_manifest.csv`: 12/12 matchade. ZIP CRC passerade 12/12 och varje arkiv innehöll exakt ett GeoPackage i arkivroten.
- Geometri-QA-logiken från `scripts/audit_lantmateriet_fastighetsindelning_geometry.py` reproducerades lokalt mot alla 12 GeoPackage-filer. Körmiljö: Shapely 2.1.2 och NumPy 2.3.5. Detta är en funktionskörning av geometri-QA-logiken, inte ännu den fullständiga `audit_archive()`-CLI-körningen med repo-validatorn.
- Totalt granskades 1 912 278 spatiala objekt. Resultat: 0 ogiltiga geometrier, 0 geometritypsavvikelser och 6 icke-enkla linjegeometrier. De sex linjerna är samma som i föregående pilot: 0480 `registerenhetsomradeslinje/fid=36000182`; 1480 `registerenhetsomradesgrans/fid=164183504,164186294`; 2080 `registerenhetsomradeslinje/fid=230000240`; 2580 `registerenhetsomradeslinje/fid=285000148`; 2582 `registerenhetsomradeslinje/fid=287000104`. De ska rapporteras, inte repareras automatiskt.
- Polygonöverlapp över analysgränsen 0,01 m²: 4 451 par, fördelade på 1 680 3D-involverade, 2 234 fiskerättsinvolverade, 504 outrett-involverade och 33 konventionella 2D-par. `traktyta`: 4 par. Lika-geometri-par i `registerenhetsomradesyta`: 28. 0,01 m² är en analysparameter, inte en officiell tolerans.
- Den semantiska relationen för outredda områden omfattade 4 632 rader; 0 nullreferenser, 0 dubblerade referenser, 0 orphan-referenser och 0 dubblerade ytskiktsidentiteter.
- Resultaten matchar totalsiffrorna från den tidigare lokala 12-pakets-piloten. Ingen avvikelse identifierades i denna jämförelse. Sammanlagd körtid för de 12 geometri-QA-körningarna var cirka 118 sekunder; största paketet 1480 tog cirka 30 sekunder och 2580 cirka 40 sekunder.
- Per kommun och objekttal finns i rapporten [LANTMATERIET_2026_12_GEOMETRY_QA_12_PACKAGES_2026-12-05.md](LANTMATERIET_2026_12_GEOMETRY_QA_12_PACKAGES_2026-12-05.md).
- Viktig avgränsning: den exakta fullständiga `audit_archive()`-CLI:n med strukturvalidatorn är ännu inte körd mot de 12 lokala ZIP-filerna. Den tidigare dokumenterade schema-v1-strukturkontrollen passerade 12/12; denna omgång bekräftade SHA-256 och ZIP CRC 12/12. Lokal geometri-QA använde Shapely 2.1.2, medan PR-CI tidigare körde syntetiska tester med Shapely 2.2.0.
- Ingen källdata, OneDrive-originalfil, geometri eller publiceringsyta har ändrats. Ingen reparation, union, förenkling, deduplicering, import, Azure-write eller kundpublicering har genomförts.
- Nästa steg: kör den faktiska mergade `audit_archive()`-CLI:n mot alla 12 lokala ZIP-arkiv i en miljö med projektets avsedda beroendeversioner. Bekräfta att struktur- och geometriresultaten sammanfaller; skala först därefter till samtliga 290 paket.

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

## 2026-12-04 – Lantmäteriet: exakt main-validator och kommunvis torrkörning verifierade

- GitHub main-blobbar verifierade före körning: validator `673488a1cc2ad0e8804444abf5bb25f28de11492`, schema `84493dd2fa2054d99127de858975b0c6719b4aea`, publiceringsmodul `75bc811d08c4c2dd80633177d775a4c75361b177` och testfil `4051c0f61da10bca750b57f9e0006ca85f5c80c7`.
- Exakt main-validator kördes read-only mot pilotpaketen: Luleå 2580 `complete`, 7 lager, 208 930 poster, outrett-relation 713/713; Boden 2582 `complete`, 7 lager, 113 839 poster, outrett-relation 501/501. Båda SQLite integrity `ok`; inga orphan eller olänkade nullreferenspolygoner.
- Publiceringsmodellens 7 befintliga syntetiska tester passerade. Metadata-only torrkörning i temporär lokal katalog publicerade separata aktiva kommunmanifest för 2580/2582, med ZIP-SHA-256 och utan payload. Idempotent retry passerade; partial validation avvisades och aktiv version bevarades.
- Detta är en lokal torrkörning av referensmodellen, inte Azure/Supabase eller nationell release. Ingen källpayload skrevs till beständig lagring.
- Nästa steg: nationell release-manifestmodell och syntetiska tester som kräver fullständig kommunmängd, behåller föregående release vid ofullständighet och kontrollerar kommunversionernas integritet. Därefter stratifierad kommunanalys.

---

## 2026-12-04 – Lantmäteriet: exakt main-validator och kommunvis torrkörning verifierade

- Validatorn från GitHub main verifierades byte-identiskt före körning: Git blob SHA-1 `673488a1cc2ad0e8804444abf5bb25f28de11492`. Schemafixture v1 verifierades med blob SHA-1 `84493dd2fa2054d99127de858975b0c6719b4aea`.
- Exakt repository-validator kördes read-only mot de faktiska pilotpaketen. Luleå 2580: `complete`, 7 lager, 208 930 lagerposter, SQLite integrity `ok`, outrett-relation 713/713, noll orphan och noll orelaterade nullreferenspolygoner. Boden 2582: `complete`, 7 lager, 113 839 lagerposter, SQLite integrity `ok`, relation 501/501, noll orphan och noll orelaterade nullreferenspolygoner.
- Validatorn rapporterar uttryckligen `geometry_validity_checked=false`; geometrivaliditet ingick alltså inte i denna körning.
- Exakt main-version av `MunicipalPublicationStore` verifierades byte-identiskt (blob SHA-1 `75bc811d08c4c2dd80633177d775a4c75361b177`) och kördes metadata-only i en isolerad temporär katalog. Båda kommunmanifesten publicerades och lästes tillbaka. ZIP SHA-256: 2580 `f3c7ff06256a5f810737253ee921476de3b045f8966fdf4b5a46fedce075e1f9`; 2582 `bbd90f391e31e240c86dfc0ee0ac6717e0dc83daf90d44317e5559c5f2a90693`.
- Negativa kontroller: `partial` avvisades; syntetiskt fel vid active-pekarskrivning lämnade föregående aktiva version oförändrad för båda kommunerna. Ingen GeoPackage-payload lagrades.
- Nästa tekniska steg: syntetisk nationell release-modell som kräver en komplett aktiv kommunversion för varje kod i den auktoritativa förväntade kommunmängden. Ingen verklig import, Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning.

---

## 2026-12-04 – Lantmäteriet: nationell fastighetsmodell dokumenterad (PR-branch)

- Efter PR [#956](https://github.com/dahlinrobert-lgtm/Skog/pull/956) är merge commit `b8265f646f2798986429b58bf90d9874aeb804e0` verifierad på main.
- Nytt arkitekturdokument i denna PR-branch: [LANTMATERIET_NATIONAL_CADASTRAL_MODEL.md](LANTMATERIET_NATIONAL_CADASTRAL_MODEL.md). Det definierar målet som ett nationellt logiskt fastighetslager, med kommunpaket som käll-/uppdateringsenheter.
- Modellen skiljer registerenhetsidentitet, källfeatures, relationen mellan identitet och representation samt nationell release. Den bevarar de sju källagren, flera polygoner per referens, nullreferenser, kommunöverskridande objekt och källproveniens.
- Föreslår immutable nationellt release-manifest som listar en godkänd kommunversion per förväntad kommun. Detta är design, inte implementation; nuvarande publiceringskod hanterar endast kommunvis lokal metadata-publicering.
- Nästa steg: verifierad main-validator-körning mot pilotpaketen, read-only identitets-/relationsanalys och syntetisk testmodell för nationell release. Ingen import, Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning.

---

## 2026-12-04 – Lantmäteriet: PR #955 mergad och push-CI verifierad

- PR [#955](https://github.com/dahlinrobert-lgtm/Skog/pull/955) är mergad till main; merge commit `c83f1c803f122c2c3fc3ffce08f20ea22c0f9071`.
- Workflowets `pull_request.paths` och `push.paths` omfattar nu både validatorn och den kommunvisa publiceringsmodulen med respektive tester. Dubblerade sökvägar är borttagna.
- Push-triggern efter merge verifierades genom [Lantmäteriet GeoPackage validation run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47421902924), avslutad med `success`. Teststeget `Run synthetic GeoPackage validator tests` passerade.
- **Kvarstående pilotsteg:** den direkt uppladdade lokala validatorfilen är inte byte-identisk med main-versionen och får inte redovisas som repository-scriptkörning. GitHub-checkout i den lokala körmiljön kunde inte hämtas på grund av DNS/nätverksfel. Tidigare read-only-körning av återställd validatorlogik passerade Luleå 2580 och Boden 2582, men är fortsatt separat evidens.
- Nästa steg är att köra exakt main-version av validatorn mot de två pilotpaketen i en gemensam checkoutmiljö och därefter genomföra read-only torrkörning med publiceringsmodulen. Ingen import, Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning.

---

## 2026-12-04 – Lantmäteriet: PR #953 mergad och CI verifierad

- PR [#953](https://github.com/dahlinrobert-lgtm/Skog/pull/953) är mergad till main. Kod, sju syntetiska tester, publiceringsmodellens designnot och CI-anslutning finns i main.
- PR-headens efterkontroller avslutades samtliga `success`: Lantmäteriet GeoPackage validation [run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47420770384), Snapshot storage [run #762](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47420770470) och Customer UI [run #852](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47420770365).
- Main-filer verifierade: `scripts/lantmateriet_municipal_publication.py`, `tests/test_lantmateriet_municipal_publication.py`, `docs/LANTMATERIET_FASTIGHETSINDELNING_PUBLICATION_MODEL.md` samt `.github/workflows/lantmateriet-gpkg-tests.yml`.
- Publiceringsmodellen är en syntetisk lokal filesystem-referensmodell med metadata-only manifest och kommunvis atomisk active-pekare. Den är inte en Azure-/Supabase-adapter och lagrar ingen fastighets-payload. Sju regressionstester täcker initial publicering, partial-validering, pekarfel, idempotens, versionskonflikt, oberoende kommunpekare och ogiltig identitet/hash.
- PR #953 aktiverar ingen import, Azure-write, Supabase-tabell, retention, schemaläggning eller kundpublicering.
- **Kvarstående pilotsteg:** repository-validatorn har ännu inte verifierats direkt mot de faktiska ZIP-paketen i en gemensam checkout-miljö. Tidigare pilotkontroller och lokal återställd validatorlogik ska hållas åtskilda från en sådan körning.
- Nästa tekniska steg: kör repository-validatorn direkt mot Luleå 2580 och Boden 2582 och därefter en read-only torrkörning som bygger syntetiska publiceringsmanifest från valideringsresultaten. Håll rättighets-, GDPR- och gallringsgrindarna separata.

---

## 2026-12-04 – Lantmäteriet: syntetisk kommunvis publiceringsmodell

- PR #952 är mergad. De tre projektstatusdokumenten på main har lästs inför detta steg.
- Luleå 2580 och Boden 2582 har passerat en lokal körning av en återställd kopia av validatorlogiken från main: båda gav status complete, sju lager, SQLite integrity ok, 208 930 respektive 113 839 lagerposter och kompletta outrett-relationer (713/713 respektive 501/501).
- **Verifieringsgräns:** den lokala validatorfilen kunde inte verifieras byte-identisk med GitHubs main-fil. Resultatet ska därför inte beskrivas som en körning av en verifierad checkout av repository-scriptet. Geometrivaliditet ingick inte i denna validator.
- Fem syntetiska validatorregressioner kördes lokalt och passerade. De kördes från en lokalt återställd testversion; PR-CI för exakt repositoryfiler är nästa kontroll.
- Ny separat branch `feat/lantmateriet-atomic-municipal-publication` innehåller en lokal, metadata-only referensmodell för kommunvis publicering och sju syntetiska tester. Modellen publicerar immutable manifest först och byter sedan kommunens active-pekare atomiskt; test vid pekarfel bevarar föregående aktiva version.
- **Avgränsning:** modellen använder lokalt filsystem och en skrivare per kommun. Den är inte Azure-/Supabase-adapter, inte distribuerad transaktion och lagrar ingen fastighets-payload. Ingen import, Azure-write, schemaläggning eller kundpublicering.
- Nästa steg: granska PR och CI, därefter utöka lokal torrkörning med faktiska pilotpaket i read-only-läge. Håll rättighets-, GDPR- och gallringsgrindarna separata.

---

## 2026-12-04 – Lantmäteriet: read-only efterkontroll av pilotpaket efter PR #951

- PR [#951](https://github.com/dahlinrobert-lgtm/Skog/pull/951) är mergad till main; merge commit `4673a35ccf035bd309749caf2d38335a5e28a482`. PR-CI: Lantmäteriet GeoPackage tests, Customer UI tests och Snapshot storage tests avslutades med success på PR-head.
- Efter merge har de uppladdade ZIP-paketen för Luleå (2580) och Boden (2582) kontrollerats read-only i en separat kontroll som återger validatorns centrala kontroller: ZIP CRC, exakt ett GPKG i arkivroten, SQLite integrity, sju lager, data-/geometrimetadata och outrett-relationen. Båda paketen passerade.
- Lagerantal: Luleå 208 930, Boden 113 839. Outrett-relationer: 713/713 respektive 501/501; noll orphan och noll nullreferenspolygoner utan relation.
- **Verifieringsgräns:** den mergade Python-validatorn har ännu inte körts direkt som repository-script mot paketen; körningen gjordes som oberoende read-only kontroll med motsvarande centrala SQL-/ZIP-invarianter. Den fullständiga fältordnings-/datatypsjämförelsen och geometri-validitetskontrollen kommer från tidigare manuella pilotkontroller.
- Nästa tekniska steg: kör repository-scriptet direkt mot båda paketen i en miljö där main-filerna och uppladdningarna finns samtidigt. Därefter komplettera en isolerad syntetisk import/publiceringsmodell med atomisk kommunvis publicering och rollback till senaste godkända version. Ingen Azure-write, Supabase-tabell, schemaläggning eller kundpublicering.
- Rättighetsgrindar kvarstår: skriftligt besked om bolagsövertagande och permanent historik; GDPR-roller, rättslig grund, dataminimering och gallring; CC BY-attribution och rådataexportspärr. Beslut LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor, inte OAPIF.

---

## 2026-12-04 – Lantmäteriet: Luleå/Boden-pilot validerad, read-only validator i PR

- Luleå (2580) och Boden (2582) har kontrollerats från faktiska kommunvisa ZIP/GeoPackage-paket. ZIP CRC och SQLite `PRAGMA integrity_check` passerade för båda.
- Samtliga sju lager, fältordningar och deklarerade datatyper matchar mellan kommunerna och nationella `gpkg_layer_inventory.csv`. Sex spatiala lager har EPSG:3006; `outrettomradesinformation` är attributdata utan geometri.
- Alla geometrier i de sex spatiala lagren var giltiga, icke-tomma och icke-null i båda paketen. Detta är inte topologisk eller juridisk gränsvalidering.
- Outrett-relationen `outrettomradesinformation.registerenhetsomradesytaid -> registerenhetsomradesyta.fid` är komplett: 713/713 i Luleå och 501/501 i Boden; inga orphan- eller orelaterade nullreferenspolygoner.
- Luleå: 208 930 lagerposter. Boden: 113 839. Antalen är lagerposter, inte unika fastigheter. Luleå har 33 886 polygoner med registerenhetsreferens, 26 038 unika referenser och 2 409 referenser med flera polygoner.
- Kommunöverskridande kommunkoder förekommer i båda paketen och ska bevaras; leveranskommun får inte användas som automatiskt filter. Checksummor och detaljer finns i [pilotrapporten](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md).
- PR-branch `feat/lantmateriet-gpkg-pilot-validator` innehåller schemafixture v1, read-only ZIP/GeoPackage-validator och syntetiska tester. Validatorn kontrollerar ZIP CRC, SQLite integrity, lager/schema/CRS och outrett-relationen. Den utför ingen import/publicering och kontrollerar inte geometri-validitet.
- **Nästa konkreta steg:** kör PR-CI och verifiera validatorn mot båda verkliga pilotpaketen. Därefter komplettera syntetiska tester för kommunvis atomisk publicering/bevarande av senaste godkända version och gör en lokal torrkörning. Ingen Azure-write, Supabase-tabell, schemaläggning eller kundpublicering.
- Rättighetsgrindarna kvarstår: GDPR-roller/rättslig grund/gallring, CC BY-attribution, spärr mot rådataexport, bolagsövertagande och separat bedömning av permanent historik. Beslut LM2026/171968 gäller inte OAPIF.

---

## 2026-12-04 – Lantmäteriet beviljar Fastighetsindelning Nedladdning, vektor (ärende LM2026/171968)

- Geotorget visar leveransstatus **Lyckad**, orderstatus **AVSLUTAD**, typ **Behörighet**, avgift **0,00 kr** och beslutsdatum **2026-12-04**. Beslut: **Bifall**, ändamål 2 § 4 p. lagen om fastighetsregister (fastighetsförvaltning, byggande eller liknande åtgärd).
- Beslutet gäller den specifika produkten **Fastighetsindelning Nedladdning, vektor** och den ansökan som beskriver en digital kart- och analystjänst för skogs- och markägare, fastighetsidentifiering, koppling av geografiska observationer, bevakning av planerade/genomförda avverkningar och presentation av resultat för registrerade användare. Geografiskt område: hela Sverige.
- Ansökan anger Azure Blob Storage (StorageV2), Sweden Central, LRS och lagring inom EU/EES. Detta är den lagringslösning som beskrevs i ansökan och omfattas av beslutets redovisade upplägg; faktisk teknisk konfiguration och åtkomst ska verifieras separat.
- Tillhörande användningsvillkor anger CC BY 4.0 även för värdefulla datamängder som innehåller personuppgifter. Kommersiell bearbetning är möjlig inom licensens och beslutets ramar. Attribution vid publicering/spridning ska ange produktnamn, ©Lantmäteriet, att informationen bearbetats (om relevant) och CC BY 4.0.
- Personuppgifter får endast behandlas för det ändamål Lantmäteriet godkänt och endast i den omfattning som är nödvändig. Användaren ansvarar för sin personuppgiftsbehandling enligt GDPR. Beslutets ändamål enligt FRL är inte i sig ett fastställande av användarens rättsliga grund enligt GDPR.
- Ansökan anger att rådata inte ska erbjudas som fristående nedladdningsprodukt eller vidareförsäljas. Kundpresentation av kartor, analyser och bevakningsfunktioner för registrerade användare ingår i den beskrivna användningen.
- Beslutet anger inte uttryckligen en obegränsad bevarandetid eller ett separat tillstånd för permanent historiskt rådataarkiv. Långtids-/permanent historik ska därför fortsatt bedömas separat mot ändamål, nödvändighet och GDPR; fråga Lantmäteriet om tveksamhet.
- Behörigheten är kopplad till den beviljade ansökan/kontot. Det är inte verifierat att ett framtida aktiebolag automatiskt kan överta beslutet eller åtkomsten. Begär skriftligt besked innan bolagsövergång.
- Skilj denna produkt från **Fastighetsindelning Direkt (OAPIF)**. Beslutet för Nedladdning, vektor ska inte automatiskt appliceras på OAPIF eller andra Lantmäterietprodukter. Ortnamn- och kommun/län/rike-orderna har egna beslut/villkor.
- Evidens och detaljerad användningsmatris: [rättighetsgranskning 2026-12-04](source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md) och [rättighets- och begränsningsmatris](rights-and-restrictions-matrix.md).
- **Kvarstående rättighetssteg:** (1) få skriftligt besked om aktiebolagsövertagande/ny ansökan, (2) dokumentera GDPR-roller, rättslig grund, dataminimering och gallring, (3) implementera CC BY-attribution och spärr mot rådataexport, (4) håll permanent historiskt råarkiv separat tills dess omfattning är klarlagd. Pilotpaketen 2580/2582 är fil- och strukturverifierade; full nationell import är inte genomförd.

---

## 2026-12-03 – PM-033: syntetiskt Azure-smoketest mergat (PR #944)

- PR [#944](https://github.com/dahlinrobert-lgtm/Skog/pull/944) är mergad till `main` 2026-12-03 21:43:53 UTC; merge commit `d7088de9210d1c46c465b18ef62841d687f941b1`.
- Scriptet `scripts/azure_staging_synthetic_smoke.py` och syntetiska regressionstester finns nu i main. Smoketestet är opt-in och kräver en i förväg skapad dedikerad testcontainer, explicit `SKOG_PM033_AZURE_TEST_APPROVED=YES` och containeravgränsad identitet.
- Efterkontroller på merge commit: Snapshot storage tests #758, Customer UI tests #836 och Regional forest-change monitoring validation #687 hade startat men var fortfarande `in_progress` vid dokumentationsuppdateringen. CI är därför ännu inte verifierat grönt.
- Ingen Azure-livekörning eller Azure-resursändring har genomförts. Inga verkliga Skogsstyrelsen-data har skrivits. Recovery-copy verifierar applikationsnivåns kopiering/återläsning, inte Azure-native soft-delete/version/WORM-restore.
- **Nästa steg:** kontrollera att samtliga tre efterkontroller på merge commit avslutas med `success`. Därefter kan en separat dedikerad testcontainer, container-scoped identitet, retention och kostnadsram godkännas och konfigureras innan en manuell syntetisk Azure-körning. Ingen verklig payload före skriftliga tillfälliga bearbetningsvillkor.

---

## 2026-12-03 – PM-033: opt-in syntetiskt Azure-smoketest förberett

- PR [#944](https://github.com/dahlinrobert-lgtm/Skog/pull/944), branch `feat/pm033-azure-synthetic-smoke-test`, innehåller `scripts/azure_staging_synthetic_smoke.py`, isolerade regressionstester och uppdaterad lagringsdesign.
- Smoketestet kräver en redan skapad dedikerad testcontainer, `AZURE_STORAGE_ACCOUNT_URL`, `SKOG_PM033_AZURE_TEST_CONTAINER` och explicit `SKOG_PM033_AZURE_TEST_APPROVED=YES`. Autentisering sker med `DefaultAzureCredential`; avsedd roll är containeravgränsad `Storage Blob Data Contributor`.
- Testsekvens: create-only + readback/byteantal/SHA-256, avvisad overwrite, ocommittat block som inte ska synas som blob samt recovery-copy med ny readback/hash. Syntetiska testobjekt behålls för audit.
- Scriptet skapar inte resurser, ändrar inte RBAC, raderar inte objekt, anropar inte källor och publicerar inte manifest/latest. Ingen Azure-livekörning har gjorts och inga Azure-resurser har ändrats.
- **Verifieringsgräns:** recovery-copy verifierar applikationsnivåns läs/skriv-återställning, inte Azure soft-delete/version restore eller WORM. Ocommittat block verifierar synlighet efter utebliven commit, inte alla former av nätverksavbrott.
- Nästa steg: granska PR och låt CI verifiera syntetiska tester. Skapa/godkänn separat testcontainer, container-scoped identitet, retention och kostnadsram utanför PR. Kör därefter manuellt. Ingen verklig Skogsstyrelsen-payload före skriftliga tillfälliga bearbetningsvillkor.

---

## 2026-12-03 – PM-033: kapacitetsram dokumenterad från 10k stagingbenchmark

- Granskad benchmark [run #13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087) och artifact `completed-harvest-staging-metrics-46978581087`: 10 000/10 000 features i 100 kompletta batchar; inventeringen var stabil med 1 385 484 ObjectID.
- Uppmätt: 19 388 607 komprimerade byte och 105 132 026 okomprimerade byte. Enkel linjär extrapolering till hela ID-inventeringen är cirka 2,50 GiB komprimerat / 13,57 GiB okomprimerat. Detta är endast ett estimat från 0,72 % av inventeringen.
- Empirisk batchstorlek: komprimerad median 152 291 B, p95 425 762 B, max 472 957 B; okomprimerad median 772 862 B, p95 2 427 151 B, max 2 668 622 B.
- Partitionplanen motsvarar 139 partitioner och 13 855 batchar. Det säger inget om full körtid eller källkapacitet.
- Lagringsdesignen föreslår 2× marginal (ca 5 GiB) för syntetiska kapacitetstester, inte som godkänt produktionsutrymme. Full nationell körning är fortsatt blockerad av skriftliga tillfälliga bearbetningsvillkor, separat Azure/RBAC/retention/restore-grind och rättighetsbedömning.
- **Nästa konkreta steg:** genomför endast syntetiskt Azure write/readback/audit/restore-test efter att en separat testcontainer och least-privilege-identitet är godkända. Ingen verklig källdata får skrivas innan tillfälliga bearbetningsvillkor är bekräftade.

---

## 2026-12-03 – Länsstyrelsen Pages-publicering och read-only datakontroll

- Pages build/deployment [#2463](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47206104863) avslutades med `success` på merge commit `405ec6cf380428484a3eb25101f057e91a0dd345` (PR #939). Därmed är publiceringen efter data-PR #939 verifierat färdig.
- Read-only kontroll av [burn-event-tidslinjen](https://github.com/dahlinrobert-lgtm/Skog/blob/main/docs/data/burn-event-timeline.json): schema v2, 4 434 poster (samma som `event_count`), 63 352 kandidatpar i granskningsstatistiken; samtliga 4 434 poster har `link_status=unlinked` och har `source_record_id` samt `source_url`.
- Den publika tidslinjen innehåller sammanfattande kandidatstatistik och ett begränsat antal exempel, men inte den fullständiga kandidatparslistan, rå evidenstext eller källgeometrier. Fullständiga granskningsdetaljer hör hemma i workflow-artifact. Kandidatförslag är inte verifierade relationer.
- Read-only kontroll av [geokodningskartan](https://github.com/dahlinrobert-lgtm/Skog/blob/main/docs/data/lansstyrelsen-geocoding.json): GeoJSON FeatureCollection, schema v1, 81 Point-features av 4 096 källposter; samtliga publicerade features har `feature_id` och `source_url`. Kartpunkterna är geokodnings-/referenspunkter, inte verifierade bränningsytor.
- Dessa kontroller bekräftar filernas struktur och publicerade innehåll, inte utökade kommersiella rättigheter, permanent arkivrätt eller generell kundvisningsrätt.

## 2026-12-03 – Länsstyrelsen data-PR #938 och #939 mergade

- Användaren bekräftade att både [PR #938 – diary geocoding map](https://github.com/dahlinrobert-lgtm/Skog/pull/938) och [PR #939 – burn event timeline](https://github.com/dahlinrobert-lgtm/Skog/pull/939) är mergade.
- GitHub API verifierar merge: #938 kl. 21:23:09 UTC, merge commit `def85aca8f0581503756480b56700e3ddd67d58b`; #939 kl. 21:23:24 UTC, merge commit `405ec6cf380428484a3eb25101f057e91a0dd345`. Main HEAD är #939:s merge commit.
- Därmed är både kod-/workflowändringen i #937 och de två efterföljande datauppdateringarna #938/#939 mergade. De fyra efterkontrollerna på #937:s merge commit är fortsatt verifierade gröna (se länkar nedan).
- Dokumentations-PR #940 är också mergad; dess customer UI-test [#47205819446](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47205819446) och Pages build [#47205817191](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47205817191) avslutades båda success.
- Efter data-PR-mergerna: Pages build för #938 [#47206056445](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47206056445) avbröts när nästa merge kom in; Pages build för #939 [#47206104863](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47206104863) var fortfarande pågående vid kontrollen. Detta är inte ett verifierat Pages-slutresultat för #939.
- **Rättighets-/tolkningsgräns:** merge av data-PR:erna bekräftar att datafilerna publicerats i repot, inte att kommersiella rättigheter, permanent arkivrätt eller bred kundvisningsrätt har utökats. Burn timeline-kandidater är fortsatt granskningsunderlag; källhändelsernas `unlinked`-status ska inte tolkas som verifierade länkar.
- **Nästa konkreta steg:** kontrollera att Pages build #47206104863 slutförs och gör därefter read-only verifiering av main-filerna för geokodningskartan och tidslinjen (schema, antal, käll-ID/URL, `unlinked`-status och att review-payload inte ligger i publik JSON).
## 2026-12-03 – Länsstyrelsen geokodning/tidslinje: PR #937 mergad och efterkontroller gröna

- PR [#937](https://github.com/dahlinrobert-lgtm/Skog/pull/937) mergades 2026-12-03 13:34:24 UTC till `main`; merge commit `af2acef9ab6e14d4bd6142a35450cab035d24cfb`. Ändringen ersätter otillåten direktpush med PR-publicering för Länsstyrelsens geokodnings- och burn-event-timeline-workflows.
- Samtliga fyra efterkontroller på merge commit `af2acef` avslutades `success`:
  - [Burn event timeline #47117123798](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123798) – success.
  - [Diary geocoding integration #47117123988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123988) – success.
  - [Regional forest-change monitoring validation #47117123946](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123946) – success.
  - [Skogskoll customer UI tests #47117123847](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123847) – success.
- Efter merge skapades automatiska data-PR:er: [#938 geocoding map](https://github.com/dahlinrobert-lgtm/Skog/pull/938) och [#939 burn event timeline](https://github.com/dahlinrobert-lgtm/Skog/pull/939). Båda var öppna vid dokumentationstillfället; detta dokumenterar skapandet, inte att data-PR:erna är granskade eller mergade.
- Review-artifacts finns för efterkörningarna: [geocoding review artifact/run #47117123988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123988) (10 261 283 byte) och [burn timeline review artifact/run #47117123798](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47117123798) (3 951 121 byte). Artifacterna innehåller granskningsunderlag; de är inte i sig bevis på källrättigheter eller kundpubliceringsrätt.
- Tidslinjens publika JSON använder schema version 2 och utesluter fullständiga kandidatpar, rå evidenstext och duplicerade källgeometrier. Fullständig kandidatgranskning hålls som workflow artifact. Alla källhändelser förblir `unlinked`; inga matchningar verifieras automatiskt.
- Den regionala monitor-körningen avslutades också success och uppdaterade den öppna snapshot-PR:n [#921](https://github.com/dahlinrobert-lgtm/Skog/pull/921). Körningsframgången innebär inte att en frånvarande notifikation bevisar avverkning eller borttagning.
- **Verifieringsgräns:** CI-efterkontrollerna på merge commit är gröna. Data-PR:erna #938 och #939 behöver fortsatt separat granskning av innehåll innan merge. Tekniskt lyckad körning ändrar inte bedömningen av teknisk åtkomst, permanent historik, kommersiella rättigheter eller kundvisning.
- **Nästa konkreta steg:** granska data-PR #938 och #939 (diff, genererade data, metadata och artefakter), kontrollera att exporten är kompakt och att statusen `unlinked` bevaras; mergea inte utan den granskningen.
## 2026-12-02 – PM-033: provider-kontrakt för varaktig staging mergat (PR #932)

- PR [#932](https://github.com/dahlinrobert-lgtm/Skog/pull/932) är mergad i `main`; merge commit `849caf40a0264906959da581e962b96bbcd720c0`.
- Nya filer: `scripts/completed_harvest_staging_provider.py` och `tests/test_completed_harvest_staging_provider.py`. Ändrar även AI_HANDOVER, dataöversikt och nationell lagringsdesign.
- Kontraktet binder logiskt run-ID till källa, plan-/inventerings-/schemafingerprint och partitionsversion. Batchreceipts verifierar SHA-256 och byteantal; framtida backend måste erbjuda atomisk create-only commit, readback-verifiering och checkpoint compare-and-swap.
- PR-headens kontroller är verifierade gröna: [Snapshot storage tests #46984798988](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46984798988) och [Customer UI tests #46984798778](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46984798778).
- Efter merge avslutades samtliga tre kontroller på merge commit med `success`: [Snapshot storage #46985148829](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46985148829), [Customer UI #46985149078](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46985149078), [Pages build #46985146755](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46985146755).
- **Gräns:** endast protokoll, valideringshjälpare och syntetisk in-memory fixture. Ingen konkret Azure-/Blob-/filsystemadapter, ingen workflowintegration, ingen verklig payloadlagring, ingen nationell insamling och ingen publicering/latest.
- **Nästa konkreta steg:** granska befintliga Azure Blob-/lagringskonventioner och ta fram en isolerad adapterdesign med mockade/syntetiska tester. Ingen verklig payload får skrivas innan tillfälliga bearbetningsvillkor och godkänd stagingplats är dokumenterade. Permanent historik, kommersiell användning och kundvisning är separata rättighetsbeslut.
- Gräsmyr-piloten och befintliga arkiv är orörda.

- Separat branch `feat/pm033-durable-staging-provider-contract` introducerar `scripts/completed_harvest_staging_provider.py` och syntetiska kontraktstester.
- Kontraktet definierar oföränderlig körningsidentitet (källa, plan-/inventerings-/schemafingerprint och partitionsversion), batchnycklar, receipts med storlek/SHA-256 samt ett `DurableStagingProvider`-protokoll.
- Krav på framtida adapter: atomisk create-only batchcommit, identiska retries idempotenta, konflikter avvisade, read-after-write verifiering, atomiska compare-and-swap checkpoints och synlighet endast efter full commit.
- Syntetiska tester täcker avbruten skrivning utan synlig batch, idempotens, konflikt vid overwrite, korrupt readback, checkpoint-CAS, hash och avvisad resume vid ändrad plan/schema.
- **Viktig gräns:** endast protokoll, valideringshjälpare och in-memory testfixture. Ingen Azure-/Blob-/filsystemadapter, ingen nätverksåtkomst, ingen verklig payload, ingen workflowintegration och ingen publicering/latest.
- Nästa steg efter CI: granska kontraktet och först därefter välja separat godkänd lagringsbackend. Tillfällig fullskalig bearbetning och lagringsplats måste vara klarlagda innan verklig payload får skrivas. Permanent historik, kommersiell användning och kundvisning är separata rättighetsbeslut.
- PR ska invänta granskning/merge; Gräsmyr-piloten och befintliga arkiv lämnas orörda.

## 2026-12-02 – PM-033: partitionsprototypen mergad och CI verifierad (PR #930)

- PR [#930](https://github.com/dahlinrobert-lgtm/Skog/pull/930) är mergad i `main` med merge commit `4ed28fa5ed794019d6a62374ec25f29dde0c3656`.
- GitHub Actions på PR-head `179966342f8f4e2da559e7fcf235b3405fadc9de` är verifierade: [Snapshot storage tests #46982534091](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46982534091) och [Skogskoll customer UI tests #46982534055](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46982534055) avslutades båda `success`.
- `scripts/completed_harvest_partition_plan.py` och `tests/test_completed_harvest_partition_plan.py` finns nu i main. Komponenten skapar deterministiska arbetspartitioner och gör exakt ObjectID-reconciliation mot inventering före/efter.
- Syntetisk kapacitetskontroll: 1 385 484 ID → 139 partitioner och 13 855 batchar.
- Prototypen är endast planering/avstämning. Ingen nätverksåtkomst, payload-I/O, varaktig checkpoint/resume, livehämtning, snapshot, delta, arkivpublicering eller latest-uppdatering ingår.
- **Nästa konkreta steg:** utred och designa en separat varaktig staging-/checkpoint-provider med atomisk batchskrivning, readback/hashverifiering och säker resume över workflow-körningar. Börja med syntetiska tester och ett provider-kontrakt; implementera inte verklig payloadlagring eller liveinsamling innan lagringsplats och rätt till tillfällig fullskalig bearbetning är klarlagda.
- Rätt till tillfällig fullskalig hämtning/staging är fortsatt en separat grind. Permanent historisk lagring, kommersiell användning och kundvisning är separata beslut. Gräsmyr-piloten är orörd.

## 2026-12-02 – PM-033: isolerad nationell partitionsprototyp (PR #930)

- Branch `feat/pm033-national-partition-prototype` utgår från main efter PR #929.
- Ny ren Python-modul `scripts/completed_harvest_partition_plan.py` bygger deterministiska arbetspartitioner från en inventering, binder plan och partitioner till SHA-256-fingerprints och gör exakt ID-avstämning per partition samt mot inventeringen efter körning.
- Prototypen gör ingen nätverksåtkomst, filskrivning, staging, Azure/GitHub-payloadlagring, snapshot, delta, manifestpublicering eller latest-uppdatering. Den är en planerings-/reconciliation-komponent, inte en insamlare eller durable resume implementation.
- Syntetiska tester omfattar determinism, 10 000-gräns, batchräkning, dubbletter, saknade/extra ID, saknad/korrupt partition, okänd partition, ändrad inventering samt 1 385 484 ID → 139 partitioner / 13 855 batchar.
- Rättighetsgrinden för tillfällig fullskalig hämtning/staging kvarstår. Ingen livehämtning har startats; Gräsmyr-piloten är orörd.
- Nästa steg efter PR: CI-verifiera och därefter designa varaktig staging/checkpoint-provider separat, först när tillfälliga bearbetningsvillkor och godkänd lagringsplats är klarlagda.

## 2026-12-02 – PM-033: konservativ nationell kapacitets- och partitionsplan framtagen

- Utgångspunkt: benchmark #13 verifierade 10 000/10 000 features i 100 batchar à 100; inventeringen var 1 385 484 ObjectID och stabil före/efter.
- Linjär uppräkning av samplet ger cirka 14.57 GB okomprimerat och 2.69 GB gzip för hela inventeringen. Detta är ett osäkert planeringsestimat, inte verifierad nationell payloadstorlek; ObjectID-urvalet är inte geografiskt stratifierat.
- Föreslagen arbetsindelning: 139 partitioner om högst 10 000 ID (138 × 10 000 + 5 484), batchstorlek fortsatt högst 100, totalt högst 13 855 batchar. Ingen nationell latest-publicering per partition.
- Nuvarande workflow-timeout är 30 minuter och runner-temp är flyktig; en full insamling får inte köras som ett enda benchmarkjobb eller förlita sig på runner-temp för återupptagning.
- **Nästa grind:** bekräfta rätt till tillfällig fullskalig hämtning/staging separat från rätt till permanent historik och kommersiell kundvisning. Därefter kan en isolerad partitionerings-/resume-prototyp byggas med varaktig, godkänd staging och fail-closed reconciliation.
- Planen startar ingen nationell insamling, publicering eller schemaläggning. Gräsmyr-piloten är orörd.

## 2026-12-02 – PM-033: 10 000-feature live stagingbenchmark verifierad (run #13)

- Manuell [Completed-harvest temporary staging benchmark #13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087) på `main` avslutades `success` (head `b35aa380a0dcd0a36f25a419ccefc8e40d216d2e`). Samtliga jobbsteg passerade: staging-/resume-tester, bounded read-only stagingbenchmark och metrics-only artifact upload.
- Granskad rapportartifact [completed-harvest-staging-metrics-46978581087](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087), artifact ID `15660780164`, rapport `completed-harvest-staging-benchmark.json`: `status=complete`, `mode=read_only_bounded_staging`, run_id `46978581087-1`.
- Urval: 10 000/10 000 deterministiskt jämnt fördelade OBJECTID från sorterad inventering inklusive endpoints; batchstorlek 100, 100/100 batchar kompletta, 100 features i varje batch.
- Källinventeringen var stabil före/efter: 1 385 484 ID i båda fallen, identisk SHA-256 `beab64d858537563e599eb1e48b72f1d25e2af8840a79f446e62a90317041a96`.
- Temporär staging: 105 132 026 okomprimerade byte (cirka 100,3 MiB), 19 388 607 komprimerade byte (cirka 18,5 MiB), kompressionskvot 0,184422. Attribut: 4 254 489 byte; geometri: 100 597 537 byte.
- Endast JSON-mätetalrapporten laddades upp som artifact; featurepayload låg kvar i run-scoped temporär runner-staging. Inga produktionssnapshots, manifest, latest-pekare, permanent historik, kunddata eller larm skrevs.
- **Verifieringsgräns:** detta verifierar en bounded sample om 10 000 av 1 385 484 objekt (cirka 0,72 %), inte full nationell featurehämtning, fullständig datakvalitet eller nationell arkivkapacitet. Stabil före-/efter-inventering gäller ID-mängden, inte full nationell featurepayload.
- **Nästa konkreta steg:** använd mätningen för att förfina en separat partitions-/kapacitetsplan för nationell insamling. Innan full nationell hämtning/lagring ska villkor för tillfällig bearbetning, permanent lagring och kommersiell användning bedömas separat. Bevara fail-closed, historik och Gräsmyr-piloten orörd.

- PR [#927](https://github.com/dahlinrobert-lgtm/Skog/pull/927) är mergad i `main`; merge commit `b35aa380a0dcd0a36f25a419ccefc8e40d216d2e`.
- Höjer stagingbenchmarkens tak från 1 000 till 10 000 features. Batchtaket är fortsatt 100; workflowet är manuellt, staging ligger i run-scoped temporär katalog utanför repot och endast mätetalrapport laddas upp.
- Regressionfixen separerar benchmarkens deterministiska urval från completed-batchprobens avsiktliga 1 000-tak. Den fristående batchproben är därmed oförändrad.
- PR-CI passerade på head `58ced72be23a13d19defd42233ab794adbc54fb6`: [stagingbenchmark #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285887), [snapshot storage tests #740](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285889), [customer UI tests #797](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285942).
- **Nästa steg:** genomför en separat kontroll av att villkoren täcker den utökade, tillfälliga bearbetningen innan manuell livebenchmark med `sample_size=10000` och `batch_size=100`. Ingen sådan 10 000-feature livekörning är ännu verifierad eller startad.
- Ingen produktionssnapshot, manifest, latest-pekare, permanent historik, kundvisning eller larm skapas av denna ändring. Gräsmyr-piloten är orörd.

## 2026-12-02 – PM-033: utökat tak för temporär stagingbenchmark till 10 000 (PR under arbete)

- Utgångspunkt på main: commit `3d2843c75748f3487b815f6f76f19569669d890f`; den tidigare livebenchmarken verifierade 1 000 av 1 385 484 OBJECTID.
- Separat branch `feat/pm033-10k-staging-benchmark` höjer endast benchmarkens tillåtna sample från 1 000 till 10 000. Batchtaket ligger kvar på 100. Workflowet är fortsatt manuellt och laddar endast upp mätetalrapport.
- Regressionstester tillkommer för att köra exakt 10 000 syntetiska features över 100 batchar samt avvisa 10 001 innan något källanrop.
- **Säkerhets-/rättighetsgrind:** denna kodändring ger inte i sig klartecken att köra större livehämtning. Innan en 10 000-feature livebenchmark startas ska villkoren för den tillfälliga bearbetningen av detta källager vara bekräftade. Ingen livekörning, permanent lagring, produktionssnapshot, manifest, historik, kundvisning eller larm ingår i denna PR.
- Gräsmyr-piloten lämnas orörd.
- Nästa steg: verifiera PR-CI och invänta/fastställ tillfälligt bearbetningsutrymme innan manuell workflow_dispatch med sample 10 000 och batch 100.

## 2026-12-02 – PM-033: första live stagingbenchmarken lyckades (run #7)

- Dokumentations-PR [#925](https://github.com/dahlinrobert-lgtm/Skog/pull/925) är mergad i main. Merge commit: `07c9fd2f4dc0fbd0b22f1b5fdcd96bbb01200579`.
- Manuell [Completed-harvest temporary staging benchmark #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46975658336) avslutades `success`. Jobbets tester, bounded livebenchmark och steget `Upload metrics report only` passerade.
- Artifact `completed-harvest-staging-metrics-46975658336`, ID `15657362413`, granskad. Rapporten anger `status=complete`, `mode=read_only_bounded_staging` och run_id `46975658336-1`.
- Urval: 1 000/1 000 deterministiskt valda OBJECTID, batchstorlek 100, 10/10 batchar kompletta, 100 features i varje batch.
- Källinventeringen var stabil före/efter: 1 385 484 ID i båda fallen och identisk SHA-256 `beab64d858537563e599eb1e48b72f1d25e2af8840a79f446e62a90317041a96`.
- Stagingmängden för samplet: 14 172 996 okomprimerade byte, 2 469 472 komprimerade byte; kompressionskvot 0,174238 (cirka 82,6 % storleksminskning). Attribut: 424 614 byte; geometri: 13 720 382 byte.
- Payloadfilerna låg endast i temporär runner-staging. Artifacten innehöll endast JSON-mätetalrapporten (ZIP 2 575 byte); inga featurepayloads laddades upp.
- **Verifieringsgräns:** detta verifierar endast ett bounded sample om 1 000 av 1 385 484 objekt. Det bevisar inte full nationell featurehämtning eller nationell arkivkapacitet. Ingen produktionssnapshot, manifest, latest-pekare, permanent historik, kunddata eller larm skrevs.
- **Nästa konkreta steg:** utvärdera om samplet är representativt nog för en större, fortfarande temporär och begränsad benchmark/partitionerad kapacitetsmätning, med oförändrade fail-closed-krav och endast metrics-uppladdning. Bekräfta först om juridiska och operativa förutsättningar täcker den större tillfälliga bearbetningen. Behåll Gräsmyr-piloten orörd.
- Permanent lagring, kommersiella rättigheter, kundvisning och schemaläggning är separata beslut och aktiveras inte av denna benchmark.

---

## 2026-12-02 – PM-033: stagingbenchmarkens importfel korrigerat (PR #924)

- PR [#924](https://github.com/dahlinrobert-lgtm/Skog/pull/924) är mergad i `main` med merge commit `16740741993c8c2aac42c13305e4d586ee0f7f74`.
- Importen i `scripts/benchmark_completed_harvest_staging.py` stöder nu både direkt körning av scriptet och import via testsviten: relativ package-import med fallback till sys.path-baserad syskonimport.
- Regressionstest kör CLI med `--help` i subprocess för att verifiera direkt körningsläge.
- Båda senaste PR-kontrollerna på head `c0ec7ac96890b85db0d2f7bf905491152d55b9b7` passerade: [completed-harvest staging benchmark #46974435956](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46974435956) och [snapshot storage tests #46974435830](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46974435830).
- Föregående livebenchmark [run #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46972885337) misslyckades innan källanrop eller staging, på grund av importfelet. Den körningen hämtade ingen källdata och skapade ingen stagingpayload.
- **Nästa konkreta steg:** kör manuellt workflowet `.github/workflows/completed-harvest-staging-benchmark.yml` med sample 1 000 / batch 100 efter bekräftade villkor för tillfällig bearbetning. Granska endast mätetalrapporten; rå stagingpayload ska inte laddas upp.
- **Verifieringsgräns:** PR #924 och CI är gröna, men själva live-stagingbenchmarken är ännu inte verifierad. Ingen nationell import, produktionssnapshot, manifest, historik, kundvisning eller larm har skapats.
- Bevara fail-closed, oförändrad Gräsmyr-pilot och separat bedömning av teknisk åtkomst, permanent lagring och kommersiell kundvisning.

---

## 2026-12-02 – PM-033: temporär stagingbenchmark för utförda avverkningar (PR #923)

- PR [#923](https://github.com/dahlinrobert-lgtm/Skog/pull/923) lägger till `scripts/benchmark_completed_harvest_staging.py`, isolerade tester och ett manuellt workflow `.github/workflows/completed-harvest-staging-benchmark.yml`.
- Prototypen hämtar ett begränsat deterministiskt urval och skriver batchvis gzip-komprimerad JSONL till en run-scoped stagingkatalog utanför repot. Checkpoint är bundet till källa/lager, ObjectID-fält, inventeringshash, sample, batchstorlek, fälturval, output-SR och partitionsversion. Återupptagning verifierar befintliga batchers ID-set och SHA-256; mismatch/korruption stoppar fail-closed.
- Rapporten innehåller antal, komprimerade/okompresserade byte, attribut-/geometribyte, payload-/filhashar och kompressionskvot. Workflow laddar endast upp mätetalrapporten, aldrig featurepayload eller stagingfiler.
- Extra skydd: staging-root avvisas om den ligger inuti repositoryt. Staging sker under `runner.temp` i workflow.
- PR-testkörning på föregående kodcommit [#46970778302](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46970778302) passerade. En efterföljande commit lade till skyddet mot staging inuti repot; dess CI-körning är ännu pågående vid dokumentationstillfället. Ingen livebenchmark har körts.
- **Verifieringsgräns:** detta är en bounded stagingprototyp, inte en nationell insamlare. Ingen produktionssnapshot, manifest, latest-pekare, historik, kundvisning eller larm skrivs. Gräsmyr-piloten är oförändrad.
- **Nästa konkreta steg efter merge:** kontrollera senaste CI på PR #923 och kör därefter manuellt benchmarkworkflow med sample 1 000 / batch 100, först efter att villkoren för tillfällig bearbetning av källdata är bekräftade. Granska endast mätetalrapporten; stagingpayload ska inte laddas upp.

---
## 2026-12-02 – PM-033: completed-harvest read-only batchprobe liveverifierad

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

## 2026-12-02 – PM-033: completed-harvest batch probe metadatafel korrigerat

- PR [#918](https://github.com/dahlinrobert-lgtm/Skog/pull/918) är mergad i `main` (merge commit `c46e8579abd837a99c0a9e63875b6d8fc3612a22`).
- Korrigeringen ersätter det tidigare metadataanropet mot ArcGIS `/query`-endpointen med en minimal tom ID-fråga (`where=1=0`, `returnIdsOnly=true`, `returnGeometry=false`). Query-svaret behöver inte innehålla `geometryType`; varje returnerad feature kontrolleras i stället för användbar polygonringsgeometri.
- PR-kontroller på korrigerad head passerade: completed-harvest batch probe [run #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46965968984) och snapshot storage tests [run #728](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46965969403). I PR-körningen hoppades liveprobe och artifact-upload över, enligt workflowets avgränsning.
- **Verifieringsgräns:** ingen ny livehämtning har ännu verifierats efter merge. Tidigare manuell run #4 stoppade vid metadataanropet innan ObjectID-inventering eller batchhämtning. PR #918 skapar inte snapshots, manifest, historik, kunddata eller larm.
- **Nästa konkreta steg:** kör manuellt workflowet [Skogsstyrelsen completed-harvest batch probe](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/skogsstyrelsen-completed-batch-probe.yml) på `main` med `sample_size=1000` och `batch_size=100`. Granska artifacten och verifiera två kompletta hämtningar, exakt ID-avstämning, polygongeometri och identisk payload-hash innan någon scanner eller nationell import planeras.
- Bevara fail-closed-beteendet. Ingen schemaläggning, historiksklassificering, kundvisning eller kundavisering aktiveras av denna probe. Kommersiella rättigheter bedöms separat.

---

## 2026-12-02 – Nationellt planerade avverkningsanmälningar: arkivkedja liveverifierad efter PR #907

- Nationell arkivkörning [#27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46935593703) publicerade snapshoten `20261202T180727Z.json.gz`; data-PR [#907](https://github.com/dahlinrobert-lgtm/Skog/pull/907) mergades i main med merge commit `afacba6c0a7bcfb4b5012ee609cf827772e16d1d`.
- Main-manifestet `data/national/latest-manifest.json` använder schema v2 och anger 133 809 poster, `complete_scan=true`, `inventory_stable=true`, två inventeringskontroller, 0 saknade efter retry, 0 dubbletter och 0 oväntade ID.
- Snapshoten är `feature-delta-v1`, baserad på `20261129T001104Z.json.gz`: 1 916 added, 28 updated och 1 499 removed. Filen är 2 026 984 byte och dess SHA-256 är `2a05ac7824b5a012d81e5e6db5b1c9bd8a9771c55ae3bc8395e2d58892dd7d02`.
- Manifestets kanoniska slutlägeshash är `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`; slutläget byggs från arkivkedjan (`reconstructed_from_archive_chain`), inte en separat latest-payload.
- Read-only-audit [#29](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46946853587) och [#30](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46949847399) kördes efter merge på samma main-commit och avslutades `success`. Båda auditrapporterna har `status=ok`, `manifest_integrity.status=ok`, 5/5 giltiga daterade snapshots (2 fulla + 3 delta), `latest_matches_last_dated_snapshot=true`, 133 809 rekonstruerade poster, identisk kanonisk SHA-256 och `errors=[]`. Snapshotens deklarerade filstorlek och SHA-256 matchar faktisk fil.
- Lagringsrapporten omfattar 303 262 056 komprimerade byte i daterade snapshots totalt (204 434 568 byte fullsnapshots; 98 827 488 byte delta). Det senaste deltat är cirka 1,93 MiB. Detta verifierar delta-kedjans integritet och aktuella rekonstruktion, men är inte skäl att gallra historik eller äldre fullsnapshots.
- **Nästa konkreta steg:** behåll befintliga full-/delta-snapshots och Git-historik. Följ nästa nationella körning, granska dess fullständighetsdiagnostik och data-PR, och kontrollera att efterföljande audit åter ger matchande postantal/hash. Utvärdera separat framtida arkivlagring/checkpointstrategi utan att förväxla komprimeringsvinst i ett delta med total arkivkostnad.
- Källans `removed`-antal är en skillnad mellan kompletta observationer och får inte ensamt tolkas som avverkning, avbokning eller historisk borttagning. Kommersiella villkor och kundvisning ändras inte av teknisk insamling eller audit.

---

## 2026-12-02 – Nationellt planerade avverkningsanmälningar: read-only-diagnostik #3

- PR [#905](https://github.com/dahlinrobert-lgtm/Skog/pull/905) är mergad i main (merge commit `8bc9e9f9a7f8b9e779cb1018337d27e5b9ec305c`). Utökad diagnostik [run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46935157243) avslutades `success`; artefakt `missing-harvest-feature-id-diagnostics` (ID `15637078497`) granskad.
- Run #3 inventerade 133 809 ID före och efter med identisk SHA-256 `7ebaf203479d2a3e35168870a058561112a641457a43e3194ea8d6033c71be02`.
- **Samtliga 69 OBJECTID från national-monitor #26 saknas i den aktuella inventeringen (0/69 finns kvar).** `where OBJECTID IN (...)` utan geometri returnerade 0 features både via GET och POST. Alla 64 automatiskt valda kontroll-ID finns i inventeringen och returnerade korrekt en feature vardera i samtliga fyra kombinationer (GET/POST × GeoJSON/ArcGIS JSON).
- Detta ger stark evidens för att de 69 gamla OBJECTID har utgått ur källans nuvarande inventering mellan körningarna, inte att den aktuella query-metoden generellt misslyckas för dessa ID. **Det bevisar inte varför källan tog bort ID:na och får inte tolkas som att objekten är avverkade, avbokade eller historiskt borttagna.** Källans inventering kan ändras över tid.
- Diagnostikkörningen var read-only: inga snapshots, manifest, arkivobjekt, kunddata eller larm skrevs.
- **Nästa konkreta steg:** kör en ny fullständig [Nationwide planned harvest archive](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/national-monitor.yml) mot aktuell inventering. Verifiera att 133 809 (eller den nya vid körningstillfället aktuella inventeringen) samtliga hämtas, att två ID-inventeringar är identiska inom körningen, att v2 full-/delta-kedjan rekonstrueras och att audit/hash/postantal godkänns. Granska data-PR innan merge. Om ny körning åter misslyckas: jämför endast den körningens olösta ID med dess egen inventering och artefakt; återanvänd inte de 69 föråldrade ID:n som aktuella fel.
- Bevara fail-closed-skyddet och all historik. Frånvaro i senare inventering får inte i sig generera raderings-/avverkningslarm.

---

## 2026-12-02 – Nationellt planerade avverkningsanmälningar: kompletterad read-only-diagnostik

- National-monitor run [#26](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46932650149) hämtade 133 737 av 133 806 inventerade features; 69 OBJECTID kunde inte hämtas efter retries. Körningen stoppade fail-closed före snapshot/manifest/arkivpublicering.
- Read-only-diagnostik [run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46934366966) testade alla 69 ID med GET/POST och GeoJSON/ArcGIS JSON: 276 förfrågningar, HTTP 200 men tom feature-lista i samtliga. ID-inventeringen var stabil före/efter denna diagnostik (133 806 och SHA-256 `dcac4dd7cd3d50b3ae566bd543e2f6969ff3e5049098e38aed8e805c78828df1`). **Viktig jämförelse:** national-monitor #26:s ursprungliga inventeringshash var `e76dc73c7f6b24cfd2d24da77b48cb15b807f4dcc2650014ad5e5cafd7c69067`; den skiljer sig från hash i diagnostik #2 trots samma antal ID. ID-mängden har alltså ändrats mellan körningarna, och vi får inte anta att de 69 fortfarande ingår i aktuell inventering. Inga närliggande kontroll-ID skickades i den första diagnosen.
- Diagnostikrapportens `status=complete` betyder att diagnostikkörningen och inventeringsavstämningen slutfördes; det betyder inte att de saknade features återfanns.
- **Nästa steg:** öppen PR [#905](https://github.com/dahlinrobert-lgtm/Skog/pull/905) utökar read-only-diagnostiken och testar `where OBJECTID IN (...)` utan geometri i GET/POST, verifierar om fel-ID fortfarande ingår i aktuell ID-inventering och väljer automatiskt närmaste existerande OBJECTID på var sida om varje ID-kluster som kontroll. Ingen ändring av national-monitor-insamling eller arkivdata ingår.
- Bevara fail-closed-skyddet. Saknade features får inte hoppas över, och ofullständigt uttag får inte skapa snapshot, manifest, historikhändelser eller kundlarm.

---

## 2026-12-02 – Nationellt avverkningsarkiv: delta-kedjan auktoritativ efter PR #891

- PR [#891](https://github.com/dahlinrobert-lgtm/Skog/pull/891) mergades 2026-12-02 10:19:01 UTC (11:19 svensk tid), merge commit `68586790c5337a02519b993932fbe02913536a60`.
- Ändringen i `scripts/monitor_national.py` skriver manifest schema v2 med `latest_complete_state.storage=reconstructed_from_archive_chain`, kedje-head, postantal och kanonisk SHA-256. Nästa körning ska utgå från rekonstruerat tillstånd i den daterade full-/delta-kedjan. Den redundanta `data/national/latest.json.gz`-kopian skapas/uppdateras inte längre.
- `scripts/audit_national_archive.py` behåller stöd för schema v1 och v2. För schema v2 verifieras arkiv-headens payload och hela rekonstruerade tillståndets postantal/hash. En kvarliggande äldre `latest.json.gz` ignoreras av v2-auditen. Workflowet `.github/workflows/national-monitor.yml` publicerar manifest och daterade snapshots, inte latest-payload.
- PR-kontroller verifierade efter merge: Snapshot storage tests [run #710](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46852674966) **success**; national archive read-only audit [run #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46852674809) **success**; nationwide planned harvest archive [run #24](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46852674719) testjobbet **success**. Dess livearkiveringsjobb var **skipped** eftersom detta var en PR-körning.
- **Viktig verifieringsgräns:** merge och tester är verifierade, men ännu ingen fullständig nationell livekörning med schema v2 har verifierats. Main-manifestet är fortfarande schema v1 från 2026-11-29 (133 392 poster); den gamla latest-payloaden är fortsatt 104 600 699 byte i Git-trädet tills en ny komplett körning publicerar ett v2-manifest. Detta är förväntat under övergången.
- **Nästa konkreta steg:** kontrollera nästa schemalagda/manuella `national-monitor`-körning. Bekräfta att den avslutas utan publiceringsfel, skapar ett komplett schema v2-manifest och att read-only-audit rekonstruerar kedjan med matchande postantal och SHA-256. Granska eventuell data-PR innan merge. Om körningen misslyckas ska felet prioriteras; återgå inte till att publicera latest-payload som workaround utan separat analys.
- Bevara äldre snapshots och Git-historik. Ofullständig körning eller frånvaro i senare uttag får inte skapa falska borttagningar, avbokningar eller avverkningslarm. Ingen Azure-överföring, kundvisning eller kundavisering ingår i PR #891.

---

## 2026-12-02 – PM-033: verifierat befintligt nationellt avverkningsarkiv och publiceringsblockerare

- Korrigering av den första PM-033-planen: nationell insamling av **planerade avverkningsanmälningar finns redan** i `scripts/monitor_national.py` med workflow `.github/workflows/national-monitor.yml`. Bygg inte en parallell scanner.
- Senaste publicerade kompletta manifest i main är från 2026-11-29, run ID `46205050488`: 133 392 poster, 534 batchar à 250, två identiska ObjectID-inventeringar, 133 392/133 392 features, 0 saknade efter retry, 0 dubbletter, 0 oväntade ID:n och 0 transfer-limit-fel. Manifestet anger nationellt Sverige-scope och `complete_scan=true`.
- **P0/P1 driftblockerare:** schemalagd national-monitor run [#23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46778745369), 2026-12-02 00:25 UTC, klarade tester och nationell insamling men misslyckades vid PR-publicering. Loggen visar att `data/national/latest.json.gz` var 100.02 MB och överskred GitHubs filgräns 100.00 MB. Ingen ny data-PR kunde publiceras. Main-manifestet är därför fortsatt senast publicerade observation 2026-11-29; körningens färska payload är inte publicerad.
- Nuvarande latest i manifestet är 104 600 699 byte (99,76 MiB), mycket nära gränsen. Run #23 bekräftar att marginalen nu är förbrukad. Ändra inte `add-paths` så att latest-payload utelämnas utan att samtidigt införa och verifiera en auktoritativ alternativ lagring och en liten manifestpekare; annars blir manifestet inkonsistent.
- Viktig kodprecisering: `CHECKPOINT_DAYS=30` i `monitor_national.py` styr när en **full arkivkontrollpunkt** skapas. Den är inte en återupptagbar per-batch-checkpoint. En avbruten scan måste i nuläget köras om från början; resumable staging/checkpoints saknas i den granskade koden.
- Lagringsdesignen `docs/NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md` föreslår Azure Blob för payload och GitHub för små manifest/pekare. `docs/NATIONAL_HARVEST_AZURE_IDENTITY_DESIGN.md` anger dock att nationalcontainer, separata identiteter/RBAC och verklig dataöverföring inte är verifierade. Inga riktiga payloads flyttas till Azure innan rättighets- och RBAC-grindarna är dokumenterat godkända.
- PM-033 ska därför omfatta: (0) konsolidera befintlig nationell planned-harvest; (1) lösa arkivpublicering/storleksgräns och verifiera restore; (2) utvärdera återupptagbara batch-checkpoints; (3) nationell insamling av utförda avverkningar; (4) nationell Samråd point/line/area; (5) minst två kompletta jämförbara observationer innan ny schemaläggning eller historisk klassificering.
- Utförda avverkningar är fortfarande Gräsmyr 10 km via `scripts/snapshot_completed.py`; Samråd är fortfarande Gräsmyr 10 km via `scripts/collect_samrad.py`. Dessa är ännu inte nationella.
- **Nästa konkreta steg:** isolerad lagrings-/publiceringsåtgärd för den redan nationella planned-harvest-kedjan. Bevara Git-historiken; ta inte bort eller skriv om befintliga snapshots. Utred Azure först med verifierad rätt till permanent historisk lagring och containeravgränsad identitet. Därefter fortsätt med nationellt utförda avverkningar och Samråd.
- Ingen kundvisning eller kundavisering aktiveras. Frånvaro i senare uttag får inte i sig tolkas som borttagning, avbokning eller utförd avverkning.

---

## 2026-12-02 – PM-033: nationell insamlingsmotor planerad

- GitHub-issue [#888 – PM-033](https://github.com/dahlinrobert-lgtm/Skog/issues/888) skapad för att stegvis bygga nationell insamling av Skogsstyrelsens avverkningsanmälningar, utförda avverkningar och Samråd point/line/area.
- Nuläge verifierat från main: månadskontrollen för Samråd och utförda avverkningar är Gräsmyr 10 km. `collect_samrad.py` har paginering, exakt EPSG:3006-cirkelfilter och manifest men en enda pilotgeografi; `snapshot_completed.py` använder en geografisk 10 km-fråga utan nationell partitionering; `probe-source.mjs` hämtar avsiktligt endast 3 × 100 poster.
- Nationella brandområdesarkivet används som referens för ObjectID-inventering, batchhämtning, avstämning, snapshot, append-only historik och PR-publicering, men varje källager får eget verifierat kontrakt.
- Fasordning: (0) read-only källinventering/design, (1) fullständig scanner för planerade avverkningsanmälningar, (2) nationellt utförda avverkningar, (3) nationellt Samråd, (4) minst två kompletta jämförbara körningar och därefter separat schemaläggningsbeslut.
- Säkerhetskrav: checkpoints binds till source/scope/schema-fingerprint; ofullständig körning får inte ersätta senaste kompletta snapshot; frånvaro får aldrig tolkas som borttagning, avbokning eller utförd avverkning. 300-radersproben förblir bounded QA och får aldrig kallas komplett.
- Ingen nationell liveimport, ny schemaläggning, kundvisning eller kundavisering aktiveras i designfasen. Kommersiella rättigheter och kundpublicering bedöms separat per exakt lager.
- **Nästa konkreta steg:** read-only inventera ArcGIS metadata och querybeteende för planned-harvest-lagret (OID, maxRecordCount, returnIdsOnly, pagination, transfer-limit, edit tracking, schema och geometri), därefter implementera och testa en separat fullständig scanner på branch/PR.

## 2026-12-02 – AI Business & Growth planerad som framtida kommersiellt spår

- Ny plan [AI_BUSINESS_GROWTH_PLAN.md](AI_BUSINESS_GROWTH_PLAN.md) beskriver en framtida AI Business Manager med logiska roller för Sales, Marketing, Customer Success och Business Analyst.
- Planen är införd i roadmapens framtida Fas 6 och backloggpost PM-032 (P3). Den är planering, inte aktiverad implementation.
- Nuvarande styrning kvarstår: P0/P1 drift och datakvalitet, säkerhets- och rättighetsblockerare samt M1–M5 går före tillväxtspåret.
- Källstatusrapporten vid planeringstillfället anger 0 datakällor uttryckligen godkända för kundvisning. Inget kundlöfte får bygga på teknisk åtkomst eller planerad release.
- Inga agenter, CRM, integrationer, prospekteringsflöden, kundkontakter, kampanjer, annonser, priser eller betalningsflöden har skapats eller aktiverats.
- **Status efter merge:** dokumentations-PR [#883](https://github.com/dahlinrobert-lgtm/Skog/pull/883) mergades 2026-12-02 (merge commit `6e67dc7f4d989db87277da9284f5892bff875162`). Planen, PM-032 och roadmapens Fas 6 finns därmed i `main`.
- **Nästa steg:** ingen separat tillväxtimplementation aktiveras nu. Fortsätt prioritera P0/P1 drift, källfullständighet och säkerhets-/rättighetsblockerare. Marknadsvalidering med kundintervjuer och positionering blir aktuell först efter separat beslut och när erbjudandets funktioner och rättigheter kan beskrivas korrekt.

## 2026-12-02 – Skogsstyrelsens nationella brandområdesarkiv: PR-publicering verifierad

- Schemalagd körning [#41](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46774347307) misslyckades 2026-12-01 efter att insamling/validering lyckats men direktpush till skyddade `main` avvisats (GH013).
- PR [#880](https://github.com/dahlinrobert-lgtm/Skog/pull/880) ersatte direktpush med `peter-evans/create-pull-request@v7`, behöll `contents: write` och lade till `pull-requests: write`. Vid `pull_request` körs tester men ingen liveinsamling. PR #880 mergades 2026-12-02.
- Manuell körning [#43](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46777754341) på `main` avslutades `success`. Test, nationell insamling/validering, data-PR-publicering och rapportartifact passerade.
- Data-PR [#881](https://github.com/dahlinrobert-lgtm/Skog/pull/881) granskades och mergades 2026-12-02 (merge commit `68234925921f89b2e8be661c347fab0f00bc993f`). Den enda ändrade filen var `data/skogsstyrelsen-brandomraden/latest-report.json`.
- Rapporten visar 1 751 förväntade och 1 751 returnerade objekt, inga saknade eller oväntade ObjectIDs, 0 nya/ändrade/borttagna objekt, `baseline_created=false` och 0 skrivna historikhändelser. Detta är en komplett oförändrad observation, inte en ny baslinje eller en förändringshändelse.
- Insamlingsscriptet och dess historik-/fullständighetsskydd ändrades inte. Ingen borttagning härleddes från en ofullständig körning.
- **Status:** PR-publicering och en manuell nationell körning är verifierade. Schemalagd post-fix-körning återstår för att bekräfta den automatiska kadensen. Kommersiell användning/kundvisning måste fortsatt bedömas separat enligt källregistret.
- **Nästa steg:** följ upp nästa schemalagda körning av `.github/workflows/skogsstyrelsen-burn-area-archive.yml`; kontrollera att den avslutas `success` och vid förändringar granskas den automatiska data-PR:n innan merge.

## 2026-12-01 – S1 spatial_ref_sys: live-migration blocker efter PR #875

- PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) är mergad i `main` (merge commit `ea885a8fe34f5ee8ca65f8a1b56434e937c87b7b`). Dokumentations-PR [#876](https://github.com/dahlinrobert-lgtm/Skog/pull/876) är också mergad (merge commit `3c3a268d8d5d6316c0a5f42ece974ac62278e93d`); dess `build`, `customer-ui-tests`, `deploy` och `report-build-status` avslutades `success`.
- Migration `skogskoll/db/migrations/007_spatial_ref_sys_read_only.sql` och regressionstest `skogskoll/db/tests/spatial-ref-sys-security.sql` finns i main. CI-testet körs mot en isolerad PostGIS-container.
- **Liveförsök 2026-12-01 i endast testprojektet** `skogskoll-test` (`jdfekakdxmltaccslrkp`, PostgreSQL 17.12, PostGIS 3.3.7) stoppades av databasen med `ERROR: 42501: must be owner of table spatial_ref_sys`. Ingen del av migrationen tillämpades.
- Read-only-efterkontroll bekräftade oförändrat läge: RLS av, ingen policy, `anon`/`authenticated`/`service_role` har fortsatt SELECT/INSERT/UPDATE/DELETE. Migration 007 finns inte i Supabase migrationslista.
- Orsak verifierad: `public.spatial_ref_sys` ägs av `supabase_admin` och är medlem i PostGIS-extensionen (`pg_depend.deptype='e'`). Anslutningen kör som `postgres`, som inte är superuser och inte är medlem i `supabase_admin`. ACL visar att tabellprivilegierna har beviljats av `supabase_admin`.
- **Säkerhetsgräns:** byt inte ägare, koppla inte loss tabellen från PostGIS-extensionen och försök inte kringgå Supabase-rollmodellen. Gör inga fler DDL-försök på tabellen utan en plattformsstödd väg.
- **Nästa steg:** eskalera till Supabase Support och fråga om de kan säkra skrivbehörigheterna/RLS på extension-ägda `spatial_ref_sys` i hosted-projekt utan att ändra extensionens ägarskap eller medlemskap. Om det inte stöds, utred en alternativ riskreducering och dokumentera kvarstående risk; kalla inte S1 åtgärdad. S2–S9 kvarstår separat.

# Skog / Skogssikt – överlämning för fortsatt arbete

**Senast uppdaterad:** 2026-12-01  
**Syfte:** Detta dokument är en kompakt startpunkt för fortsatt utveckling, även när arbetet fortsätter i en ny ChatGPT-chatt.

> Läs detta dokument först i en ny chatt. Läs därefter den automatiska källstatusrapporten och den fullständiga datakälleöversikten. Kontrollera alltid aktuella filer och GitHub Actions innan du påstår att en körning eller status fortfarande gäller.

## 2026-12-01 – Teknisk design för entitlements och kund-API framtagen

- PR #867 (inventering av kundytor/åtkomst) och PR #869 (entitlement- och kund-API-design) är mergade i `main`. Den tekniska målbilden finns i [SKOGSSIKT_ENTITLEMENT_API_DESIGN.md](SKOGSSIKT_ENTITLEMENT_API_DESIGN.md).
- Designen föreslår en gemensam produkt-/funktionskatalog, användarbaserade abonnemang med modultillägg, server-side entitlement-evaluator och separat publiceringspolicy per exakt dataset och ändamål. Saknad eller okänd behörighet/policy ska ge avslag.
- Kund-API ska kontrollera JWT, funktionstillgång, datasetpublicering, attribution och ägarskap innan data returneras. Befintliga observations-, scan-, snapshot- och historiktabeller förblir interna; worker-RPC:er ska inte öppnas för klienter.
- **Status:** endast design och dokumentation. Ingen SQL, migration, RLS-policy, Edge Function, kund-UI, betalningsintegration, prisnivå eller kundvisning har implementerats genom PR #869.
- **Nästa steg:** genomför en separat hotmodell-/RLS-granskning och fatta beslut om kund-API:ts exekveringsmodell. Välj därefter ett första dataset och dokumentera evidensbaserad policy för `customer_display` och relevanta andra ändamål. Först efter uttryckligt godkännande tas minimal migration och testsvit fram.

## 2026-12-01 – Skogssikt kundytor och åtkomstmodell inventerade

- Read-only-inventering genomförd från main efter merge av PR #866; inventeringsrapport: [docs/SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md](SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md).
- Kundappen är en enda HTML-sida med sektionerna flöde, bevakningsområden, sparade områden, historik, konto och karta. Endast konto/Auth och CRUD för bevakningsområden är anslutna till Supabase-testprojektet; flöde/händelser, riktig historik, aviseringar och kundkopplad ortnamnssökning är inte aktiverade.
- Supabase-projektet som kunde identifieras är `skogskoll-test` (ref `jdfekakdxmltaccslrkp`). Ingen separat produktionsmiljö visades i ansluten projektlista. Databasen har bevakningsområden, alert-/push-tabeller samt interna observation-, scan- och snapshot-tabeller. Ingen produktkatalog, abonnemangsmodell eller entitlement-implementation finns.
- RLS är aktiverat på applikationstabellerna. Ägarpolicy finns för watch_areas, alert_events (SELECT) och push_subscriptions. Interna tabeller saknar klientgrants/policies. Åtta worker-RPC:er är SECURITY DEFINER och EXECUTE är begränsad till service_role.
- `search-ortnamn` är nu verifierat som ACTIVE version 1 i testprojektet med `verify_jwt=true`; detta korrigerar äldre anteckningar om att den inte var deployad. Giltig JWT, privat Storage-read, CORS och faktisk sökrespons är ännu inte liveverifierade. Kund-UI är frånkopplat.
- Nästa steg: ta fram en separat databas-/API-design med entitlement- och dataset-publiceringsgrindar, hotmodell och RLS-matris. Ingen schemaändring, betalningsintegration eller kundpublicering innan designen har granskats och godkänts.
- **Dokumentationsstatus:** inventeringen dokumenterad; ingen implementation ändrad.

## 2026-12-01 – Skogssikt produktbehörighet och publiceringsgrind dokumenterad

- Ny målarkitektur dokumenterad i [docs/SKOGSSIKT_PRODUCT_ACCESS_MODEL.md](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md).
- Skiljer stabila ID:n för moduler, funktioner, sidor/sektioner, datakällor, dataset/lager, händelsetyper och källobjekt.
- Entitlements kopplas primärt till funktioner/moduler; sid- och sektions-ID:n är normalt UI-identiteter och inte betalbehörigheter.
- Kundens effektiva behörighet och datakällans exakta publicerings-/rättighetsstatus är två oberoende grindar. Aktiv betalning får aldrig kringgå saknad eller okänd rättighet.
- Dokumentet beskriver logisk datamodell och implementeringsordning men ändrar inte SQL, Supabase, RLS, Edge Functions, kund-UI, priser eller betalningsintegration.
- Nästa steg: read-only inventering av befintliga kundsidor/funktioner, Supabase-schema, RLS och Edge Functions; mappa befintliga funktioner mot ID-taxonomin och identifiera luckor innan implementation.

## 2026-12-01 – Skogssikt Auth: lösenordsåterställning mergad

- PR [#863](https://github.com/dahlinrobert-lgtm/Skog/pull/863) är mergad till `main` 2026-12-01 16:55:48 UTC. Merge commit: `50ad9f6407dc293ed640d86e4492156dc48f092b`.
- Både `docs/skogskoll/index.html` (publicerad GitHub Pages-sida) och `skogskoll/index.html` (källsida) innehåller återställningsflödet: ”Glömt lösenord?”, Supabase `resetPasswordForEmail`, `PASSWORD_RECOVERY`, formulär för nytt/bekräftat lösenord, `updateUser({ password })` samt hantering av utgångna/ogiltiga länkar.
- Kund-UI-regressionstesterna täcker både källsidan och publicerad HTML.
- **Verifierat:** PR-kontrollerna `customer-ui-tests` och `probe` avslutades med success på PR-head `ad7d2f36c673e7ef7113d279fa02257142efe55f`. Main-pushens motsvarande kontroller och GitHub Pages-publiceringen hade startat men var ännu `in_progress` vid senaste kontrollen.
- **Inte verifierat ännu:** faktisk leverans av uppdaterad GitHub Pages, utskick av återställningsmejl, länkens återkomst till rätt sida och genomfört lösenordsbyte med befintligt konto. Ingen Supabase URL Configuration, Edge Function, secret eller användardata ändrades i PR:n.
- **Nästa steg:** kontrollera att main-kontrollerna och Pages-deployen blir gröna. Därefter användaren testar ”Glömt lösenord?” med sitt befintliga konto. Efter bekräftat lösenordsbyte hämtas JWT för ortnamnssmoketestet. Håll kundkopplingen till ortnamn frånkopplad tills Edge Function separat har deployats och säkerhets-/prestandatesterna är godkända.

## 2026-12-01 – Ortnamn Edge Function PR #859 mergad

- PR [#859](https://github.com/dahlinrobert-lgtm/Skog/pull/859) är mergad i `main` med merge commit `3932e4b91cbf5cce2ef44339596fcb59ea204468`. Head commit `79199edc2e27b9c28db5869695f71f7c1030e7d4`.
- Efter rättning av testimporten (`createHash` från `node:crypto`, `gzipSync` från `node:zlib`) passerade båda relevanta GitHub Actions-körningarna på PR-head: source probe #348 och customer UI tests #696. Båda avslutades med success.
- Kod och tester finns nu i main: gemensam domänlogik, `search-ortnamn` Edge Function, strikt JWT-/Auth-kontroll före privat Storage-läsning, manifest-/SHA-256-/gzip-/JSON-kontroller, Luleå-scope, attribution, 503 vid indexfel och `verify_jwt=true`.
- **Viktigt: merge innebär inte deployment.** Senaste dokumenterade Supabase-inventering visade ingen deployad Edge Function och inga secrets för funktionen. Ingen deployment har genomförts i samband med PR-merge. Kund-UI är fortsatt frånkopplat.
- Nästa steg: kontrollera aktuell Supabase-konfiguration/Edge Functions på nytt; granska Deno-runtime och deploymentfilpaketering; bestäm allowlist för `ORTNAMN_ALLOWED_ORIGINS`; sätt endast nödvändiga server-secrets; därefter separat testmiljödeployment med anonym/ogiltig/giltig JWT, felaktig/saknad partition, Storage-avbrott, hashverifiering och faktisk sökrespons. Gör ingen kundkoppling innan dessa tester och prestandamätning är godkända.

## 2026-12-01 – Ortnamn: privat index verifierat och Edge Function implementerad i PR

- Användaren flyttade manifestet till `reference-data/ortnamn/20261130-lulea-test/manifest.json`. Liveinventering av `storage.objects` bekräftade versionssatt path och att den tidigare felaktiga `ortnamn/manifest.json`-pathen inte längre finns. Luleåpartitionen ligger kvar på `ortnamn/20261130-lulea-test/places/2580.json.gz`, 89 091 byte.
- Användaren laddade upp manifest och partition för oberoende readback. Manifestets version, kommun 2580, antal 6 239, partitionens filnamn, byteantal och SHA-256 matchar. Gzip/JSON, 6 239 poster, fältschema, kommunidentitet, koordinatintervall och frånvaro av exakta dubblettposter verifierades. SHA-256: `77f9b5c5d0369a9919422fd0ab3fe373ff48d16fd4e866833a88675873a45785`.
- Supabaseprojekt `skogskoll-test` har privat bucket `reference-data`, MIME allowlist JSON/gzip och inga Edge Functions vid senaste inventering.
- PR-branch `feat/ortnamn-search-edge-function` förbereder `search-ortnamn`: gemensam domänmodul under `supabase/functions/_shared/ortnamn-search.mjs`, återexport från befintlig klientmodul, autentiserings-/Storage-handler, Edge Function entrypoint, explicit `verify_jwt=true` och Node-regressionstester.
- Handlern begränsar prototypen till Luleå (2580) och indexversion `20261130-lulea-test`; autentiserar JWT via Auth `/user` före service-role Storage-läsning; verifierar manifest, filstorlek, SHA-256, gzip, JSON, antal och kommunomfång; avvisar okända requestfält; max 12 resultat; skickar attribution; indexfel returneras som 503, aldrig `no_results`. CORS kräver uttrycklig `ORTNAMN_ALLOWED_ORIGINS`-allowlist. Service-role finns endast som Edge Function environment secret.
- **Inte driftsatt.** Inga secrets har satts och ingen Edge Function har deployats. PR och tester måste granskas/köras innan eventuell deployment. Behåll kund-UI frånkopplat.
- Nästa steg: verifiera kod och Node-tester i CI; granska import-/deploykompatibilitet för Deno och Supabase; skapa PR; därefter separat, uttryckligt godkännande innan testmiljödeployment och säkerhetsprov med anonym/ogiltig/giltig JWT.

## 2026-11-30 – Ortnamn Storage-uppladdning verifierad, manifestplacering behöver korrigeras

Efter PR #851 (mergad) har Supabase `storage.objects` kontrollerats direkt i `skogskoll-test`. Privat bucket `reference-data` har `public=false`. Följande objekt finns:
- `ortnamn/20261130-lulea-test/places/2580.json.gz` – 89 091 byte, MIME `application/x-gzip`.
- `ortnamn/manifest.json` – 1 431 byte, MIME `application/json`.
- `ortnamn/20261130-lulea-test/places/.emptyFolderPlaceholder` – 0 byte, Dashboard-mappmarkör, inte data.
Avvikelse: manifestet ska enligt versionskontraktet ligga i `ortnamn/20261130-lulea-test/manifest.json`. Flytta det i Dashboard innan Edge Function byggs. Metadata verifierar filstorlek och existens, inte innehåll eller SHA-256. Inga Edge Functions finns i projektet. Nästa steg: flytta manifestet, därefter server-side readback av manifest + partition, verifiera SHA-256/gzip/6 239 poster och först sedan implementera `search-ortnamn` med JWT-verifiering.

## 1. Projektets uppdelning

- **Skog** är den bredare dataplattformen: källinventering, insamling, snapshots, historik, analys, validering och dokumentation.
- **Skogssikt** är kundprodukten: fastighets-/områdesbevakning för privata skogsägare, geografisk matchning, historik och relevanta aviseringar.
- Skog-repot innehåller flera pilot- och analysflöden som inte automatiskt är produktionsklara eller avsedda för kundvisning.

Repository: https://github.com/dahlinrobert-lgtm/Skog  
GitHub Pages: https://dahlinrobert-lgtm.github.io/Skog/

## 1A. Namn och migreringsprinciper (beslutade 2026-12-01)\n\n- **Skog** är dataplattformen och det övergripande GitHub-projektet.\n- **Skogssikt** är kundprodukten och ska användas i publikt material, kundgränssnitt och ny produkt-/processdokumentation.\n- **Skogskoll** är ett äldre tekniskt namn. Det behålls tills vidare i befintliga kataloger, URL:er, workflow-/miljövariabler, Supabase-projekt/schema/RPC, localStorage-nycklar, Azure-identiteter, snapshot-/persistenskontrakt och historiska dokument där ett byte kan bryta kompatibilitet eller historik.\n- Ett tekniskt legacy-namn är inte ett alternativt publikt produktnamn. Nya kundtexter ska säga Skogssikt. Nya tekniska komponenter ska använda neutrala eller Skogssikt-baserade namn när det inte skapar migrationsrisk.\n- PR [#854](https://github.com/dahlinrobert-lgtm/Skog/pull/854) införde första publika namnfasen och är mergad 2026-11-30 (merge commit `5519f3b6fb5848d1687ff933dab8180c2c92e8ce`). Kundens befintliga Pages-sökväg och localStorage-nycklar bevarades.\n- Fortsatt migrering ska ske beroende för beroende, med tester och bakåtkompatibilitet. Katalog-/URL-byte, auth-redirects, databasidentiteter och externa konton kräver separata verifierade planer. Se [migreringsissue #853](https://github.com/dahlinrobert-lgtm/Skog/issues/853).\n\n## 2. Läsordning i en ny chatt

1. [Automatisk status för datakällor](SKOGSKOLL_SOURCE_STATUS.md) – sammanfattning av maskinläsbara statusfält.
2. [Datakällor, åtkomst och användning](SKOGSKOLL_DATA_OVERVIEW.md) – den fullständiga källinventeringen, nuläget och färdplanen.
3. [Data platform architecture](data-platform-architecture.md) – teknisk målarkitektur.
4. [Open data and commercial use](open-data-and-commercial-use.md) – rättighetsprinciper och bedömningar.
5. [Data platform README](../data-platform/README.md) – register, scheman, scripts och flöden.
6. [Produktversioner och releaseplan](PRODUCT_RELEASE_ROADMAP.md) – versioner, moduler, källplacering och lanseringsgrindar.
7. Vid behov: [Product inspiration and roadmap](product-inspiration-and-roadmap.md).

## 3. Viktiga arkitektur- och säkerhetsbeslut

## 3C. Projektledarens dokumentationsgrind

Projektledarens styrande dokumentations- och Definition of Done-regel finns i det privata projektledarrepot: [Project manager rules – documentation and completion](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/blob/main/docs/PROJECT_MANAGER_RULES.md). Den gäller vid tydliga delmål, färdig uppgift, PR-granskning/merge, driftsättning eller manuell konfigurationsändring samt överlämning – även när arbetet inte avslutas genom en PR. Varje meningsfull uppgift ska få statusen `Documented`, `Assessed – no update required` eller `Documentation outstanding`. Dokumentation ska bygga på verifierad kod, konfiguration eller evidens; små ändringar utan bestående påverkan behöver inte skapa dokumentationsarbete. PR-livscykeln ska ange dokumentationsstatus och får inte markera en leverans helt färdig medan nödvändig dokumentation återstår.



## 3A. Styrande prioritering – dagligt snapshotinformationsflöde först (fastställt 2026-11-22)

**Primär leverans:** ett tillförlitligt dagligt informationsflöde som sammanställer senaste snapshotstatus och förändringar per källa/produkt/lager. Det ska visa senaste kompletta observation, senaste körningsförsök, running/success/partial/failed, aktualitet, täckning/antal, jämförbarhet, avvikelser och granskningsbehov med länkar till manifest, artifact, workflow-run och PR där sådana finns.

Det dagliga informationsflödet är en daglig sammanställning och kontrollpunkt; det betyder **inte** att varje datakälla ska hämtas dagligen. Insamlingsfrekvensen bestäms per källa utifrån uppdateringsmönster, tekniska gränser, kostnad och rättigheter. Visa när källan senast kontrollerades och när nästa kontroll förväntas.

**Sekundärt:** håll en lång, strukturerad backlogg över framtida datakällor, nationell täckning, analys, kundfunktioner, drift, kvalitet, säkerhet och teknisk skuld. Backloggen ska vara omfattande men inte skapa parallellt aktivt arbete. Vid konflikt prioriteras daglig driftinformation och befintliga insamlingars tillförlitlighet före nya funktioner och backloggexpansion.

- Bevara rådata och ursprungliga snapshots oförändrade; bearbetade produkter ska kunna spåras till källa och körning.
- Varje snapshot ska ha källa, produkt/lager, hämtningstid, körnings-ID, status, täckning, antal, format och kontrollsumma när det är relevant.
- Skilj källans händelsedatum, publiceringsdatum och Skogskolls första upptäckt.
- Första kompletta baslinjen ska inte skapa aviseringar för historiska poster.
- En misslyckad eller ofullständig körning får aldrig markera objekt som saknas/inaktiva.
- Frånvaro i ett senare uttag är inte bevis för borttagning, avbokning eller genomförd avverkning.
- Bevara historik när källobjekt försvinner ur tjänsten.
- Slå samman/unionera genomförda avverkningspolygoner innan arealer summeras, så att överlapp inte dubbelräknas.
- Tekniskt åtkomlig data är inte automatiskt godkänd för kommersiell användning, historisk lagring, bearbetning, kundvisning eller vidare distribution. Bedöm dessa separat per exakt produkt/lager.
- Inga kundaviseringar ska aktiveras innan ingestion, baslinje, fullständighet, databas och rättighetsläge är verifierade.
- Hemligheter, API-nycklar, lösenord och åtkomsttoken får aldrig läggas i Git eller källregistret.

- Nationell ÄFO-karta i Jakt-läget byggs i samma Leaflet-karta som skogshändelserna. Den hämtar polygongeometrier från Länsstyrelsernas JaktAdm ArcGIS REST Feature Layer 1 (`LST Älgförvaltningsområden`) med ID-inventering och chunkad geometrihämtning; WMS-försöket i PR #394 visade endast bakgrundskartan utan synliga gränser och ersätts därför.
- Vid byte till Jakt visas ÄFO-polygonerna samt två separata valbara lager för licensområden och älgskötselområden; skogliga avverknings-, satellit- och samrådsgeometrier rensas. Vid byte till Viltolyckor rensas också skogslagren; ÄFO-lagret visas endast i Jakt. Vid återgång till Skog visas skogslagren igen.
- I älgstatistikvyn visas inte längre det nationella ÄFO-polygonlagret automatiskt; kartan är fri från de stora bakgrundsgränserna tills användaren väljer en statistikrad. Tabellen visar inte kolumnerna Jaktområde och Län; raderna behåller områdesidentitet i tillgänglighetsnamn/titel och är fortfarande klickbara. De fyra återstående kolumnerna får plats inom tabellens bredd med radbrytande rubriker.
- Direkt hämtning av enskild JaktAdm-geometri i webbläsaren har visat `NetworkError` i publicerad GitHub Pages-vy. För att undvika CORS-begränsningen använder områdesvalet nu ArcGIS JSONP (`f=json&callback=...`) och konverterar Esri JSON-geometrier via `arcgisGeometryToGeoJSON`. I älgstatistikläget döljs den separata `casePreview`-panelen helt; kartan får hela layoutbredden och status/fel visas endast i kartans sammanfattningsrad. JSONP-vägen är implementerad men behöver verifieras live i webbläsare mot JaktAdm.
- Efter PR #419 rapporterade användaren fortfarande att klick på exempelvis raden med ÄFO `Norra Hälsingland` inte centrerade kartan. Ny fixgren `fix/elk-row-direct-selection-and-geometry-zoom`: ersätter delegerad radinteraktion med direkta click/keydown-lyssnare som binds efter varje tabellrendering; uppslag sker i den aktuella `matchingAreas`-samlingen. Kartans `fitBounds` körs efter `requestAnimationFrame` och fördröjd `invalidateSize`, med giltiga bounds som krav och `animate:false`. Detta angriper både eventuell händelsedelegering och timing/layout vid kartzoom. JavaScript-syntax och regressionskontroller behöver köras; livehämtning av geometri från JaktAdm och faktisk kartcentrering måste fortfarande verifieras i webbläsaren.
- Efter PR #418 rapporterade användaren att klick på statistikrad inte gav någon synlig kartreaktion och att en tom resultatbadge låg kvar bredvid kartbakgrundsknapparna. Ny fixgren `fix/elk-area-row-selection-and-map-header`: flyttar radinteraktion till delegerade click/keydown-händelser på `#feed` (i stället för att binda per renderad rad), byter primär SQL-matchning från `UPPER(omrnum)` till exakt `omrnum = ...`, visar laddnings-/resultatstatus i `#imageryDate` och döljer tom `#mapSummary`-badge i jaktläget. JavaScript-syntax kontrollerad lokalt; geometrihämtning i riktig webbläsare mot JaktAdm måste fortfarande bekräftas.
- Senaste felsökningen av områdesvalet: tidigare JSONP-flöde gjorde först ID-sökning och därefter en separat objekt-ID-hämtning. Det är ersatt med direkta JSONP-frågor med geometri och attribut i samma ArcGIS-query, primärt matchad med `UPPER(omrnum)` och reservmatchning på områdesnamn/ÄFO. JSONP-timeout sänkt till 12 sekunder. I älgstatistikläget tas den generella jaktlagerkontrollen bort; endast vald geometri ska visas. `mapSummary` döljs i detta läge så inget felmärke visas; tekniska fel loggas i konsolen. Liveverifiering mot JaktAdm återstår.
- I älgstatistiktabellen kan användaren klicka på en rad för att isolera just det jaktområdet på kartan. Matchning sker i första hand via statistikens områdesnummer mot JaktAdm-fältet `omrnum`, med namn/ÄFO som reservmatchning. Vid val döljs övriga jaktområdeslager och ÄFO-lagret; endast den valda områdesgeometrin visas och kartan zoomar till den. Valt område ligger kvar isolerat när tabellen renderas om. Den generiska urvalslogiken ska återanvändas när kronhjortsdata och dess verifierade geometrier tillkommer; kronhjortsstödet är inte implementerat ännu.
- Älgjaktsområden hämtas från JaktAdm MapServer Layer 0 (`LST Älgjaktområden`) som oförenklade originalgeometrier. Licensområden och älgskötselområden har separata valbara lager. Klienten avgränsar ID-sökningen till aktuell kartvy och hämtar geometrier i chunkar först vid zoomnivå 8 eller närmare; den förenklar, klipper eller reparerar inte koordinaterna.
- ÄFO-gränserna hämtas som GeoJSON i EPSG:4326 för Leaflet-visning, med klick/zoom per polygon. Standard/Flygfoto och kartans gemensamma layout återanvänds. Statistikunderlaget är fortfarande regionalt (30 jaktområden för 2026/2027) och är inte joinat till polygonerna; kartan ska därför inte färgsättas som avskjutningskarta ännu.
- Källan är registrerad som `lansstyrelsen.elk_management_areas`. Teknisk åtkomst via REST ska verifieras i webbläsare/CI; datasetsspecifika villkor för extraktion, cache, bearbetning, kommersiell användning och kundvisning är inte verifierade. Behåll attribution till Länsstyrelserna och behandla visning, lagring och vidareanvändning separat.

## 3B. AI-projektledarens obligatoriska arkitekturpassning (2026-11-22)

Före varje ny funktion, workflow, integration, agent eller lagringslösning ska projektledaren först kontrollera om befintliga komponenter och processer i aktuell `main` redan löser hela eller delar av behovet. Föredra återanvändning eller utökning av befintlig arkitektur framför parallella arbetsflöden och dubbla sanningskällor. Varje lösningsförslag ska klassificeras som återanvänt, utökat, ersatt eller nytt separat. Ny separat komponent kräver evidensbaserad motivering, överlapps-/konsekvensanalys, systemgräns, auktoritativ datakälla, integrationspunkt och eventuell avvecklingsplan. Saknad analys anges som okänd och får inte behandlas som att befintligt saknas. Regeln är dokumenterad i [PROJECT_MANAGER_RULES.md](PROJECT_MANAGER_RULES.md) avsnitt 4A och ska användas som obligatorisk beslutsgrind. Den deterministiska agentrapporten påminner om kontrollen men gör inte självständig arkitekturgranskning.

## 4. Källregister och automatisk rapport

Maskinläsbart register: `data-platform/config/sources.yml`  
Validerare: `data-platform/scripts/validate_source_registry.py`  
Rapportgenerator: `data-platform/scripts/build_source_status_report.py`  
Rapport: `docs/SKOGSKOLL_SOURCE_STATUS.md`

Källregistret har 54 källposter. Den uppdaterade automatiskt genererade källstatusrapporten i PR [#727](https://github.com/dahlinrobert-lgtm/Skog/pull/727) redovisar 17 poster med ett operativt `operations`-block och 37 utan. PR #727 är mergad 2026-11-30 i commit `eef97bb0c232bde68319ec99632ed1341c402d11`; den uppdaterade rapporten finns på `main`. Rapportens `registry_checked_on` är fortfarande 2026-11-18; enskilda källrader har verifierats/uppdaterats senare, bland annat Älgdata 2026-11-25. Datumet ska därför inte tolkas som senaste verifieringsdatum för varje rad. Saknat operations-block betyder **inte bedömd**, inte nekad åtkomst eller förbjuden användning.

Rapporten visar åtkomst, snapshots, historik, kommersiell användning, kundvisning och nästa åtgärd. Den ska uppdateras automatiskt när källregistret ändras via workflowet för källregistervalidering. Om rapporten blir inaktuell kan den byggas lokalt:

```bash
python -m pip install PyYAML==6.0.2
python data-platform/scripts/build_source_status_report.py --write
python data-platform/scripts/build_source_status_report.py --check
```

Statusar är operativ projektinformation, inte juridiska beslut.

## 5. Viktiga källspår just nu

### Skogsstyrelsen
- Avverkningsanmälningar: högsta prioritet. Fullständig paginering och minst två kompletta jämförbara körningar behöver verifieras innan frånvaro eller nyhet används som larm.
- Samråd: punkt-, linje- och polygonlager samlas separat. Kontrollera täckning och fullständighet per lager.
- SIS: metadataövervakningen hade misslyckade körningar 13–14 november 2026. Felsök workflow och verifiera rasterhämtning och produktvillkor.
- Skogliga grunddata/volym: bevara produktversioner och metadata; jämför endast jämförbara raster.
- **Laserskanningsmetadata – baslinje och stabil publicering verifierade (2026-11-26):**
  - [Actions #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45846159692) visade HTTP 404 för ArcGIS GET med 500 `objectIds` i URL:en. PR [#670](https://github.com/dahlinrobert-lgtm/Skog/pull/670) flyttade feature-batcherna till POST, lade till `pipefail` och skyddade tomma commits.
  - [Actions #24](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45856597506) hämtade komplett 146 637 objekt och skapade `initial_baseline`, men direktpush till skyddad `main` blockerades av GH013. Ingen beständig snapshot publicerades från den körningen.
  - PR [#671](https://github.com/dahlinrobert-lgtm/Skog/pull/671) mergades 2026-11-26 16:22:22 UTC (merge commit `95297a2ef334902572dfafcdbc1ea691ad3e836f`). Workflowet använder nu `peter-evans/create-pull-request@v7`, separat automation-branch och manuell granskning/merge av data-PR. Ingen automatisk merge.
  - [Actions #25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45858538660) kördes från main efter PR [#672](https://github.com/dahlinrobert-lgtm/Skog/pull/672) (mergad 16:24:38 UTC; merge commit `542d8ad9034837b4296231efd153a101d84418ec`). Insamlingen hämtade 146 637 objekt, status `initial_baseline`, content SHA-256 `53946c72a00f21ed7e638203e07898c41622478a00dc55e43eea4481146f95b9`. Den skapade data-PR [#673](https://github.com/dahlinrobert-lgtm/Skog/pull/673) med `latest.json` och `snapshots/20261126T162720Z_53946c72a00f.json.gz`.
  - PR [#673](https://github.com/dahlinrobert-lgtm/Skog/pull/673) mergades 2026-11-26 16:30:06 UTC, merge commit `3f90e181d08ddf4da178f8552bca6809c9d3e6e9`. Båda arkivfilerna verifierades därefter på `main`. `latest.json` anger 146 637 objekt, samma SHA-256 och `change_type: initial_baseline`; första baslinjen är tyst och ska inte generera historiska larm.
  - [Actions #26](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45859405953) kördes efter data-PR:ns merge och avslutades `success`. Resultatet var uttryckligen `unchanged`, 146 637 objekt och samma content SHA-256, med senaste snapshot `snapshots/20261126T162720Z_53946c72a00f.json.gz`. Ingen ny snapshot eller data-PR skapades.
  - **Verifierad omfattning:** teknisk hämtning, skapande av första baslinjen, PR-baserad arkivering till `main` och en efterföljande oförändrad kontroll. Långsiktig bevakning av verkliga källförändringar återstår att observera över tid. Arkivering eller generell källtillgång innebär inte i sig kommersiell rätt, kundvisningsrätt eller distributionsrätt; bedöm exakt produkt/lager och villkor separat.
  - **Nästa konkreta steg:** låt den schemalagda pollern fortsätta. Vid nästa observerade ändring ska körningen granskas för fullständighet, förändringstyp, feature count och hash; granska den automatiskt skapade data-PR:n innan merge. Bevara baslinjen och tidigare snapshots oförändrade.


### SLU Torvkarta
- SLU lämnade 2026-11-02 ett skriftligt besked om fri kommersiell användning av nuvarande Torvkarta med angiven källhänvisning.
- Beskedet innebär inte automatiskt rätt att distribuera underliggande Lantmäteriets originaldata.
- En ny produkt har aviserats till december 2026; kontrollera slutlig produkt, metadata och licens när den publiceras.

### Trafikverket – håll tre produkter separata
- `trafikverket.miljoweb_landskap`: miljö-/landskapslager, veckovis Gräsmyr-pilot med daterade GeoJSON-snapshots och manifest.
- `trafikverket.nvdb.wildlife_collision_frequency`: aggregerad olycksfrekvens per vägsegment, inte individuella olyckor.
- `trafikverket.nvdb.road_network_lastkajen`: lokalt vägnätsunderlag med dokumenterad baslinje; återkommande versionshistorik är ännu inte verifierad.
- `trafikverket.open_data` är endast en katalog-/paraplypost, inte ett bevis på en gemensam insamling eller licens.

### NVR – viltolyckor
- Fristående read-only frånvarokontroll är mergad till `main` via [PR #817](https://github.com/dahlinrobert-lgtm/Skog/pull/817) (merge commit `75a64860894ebb7977ae9a18b8693e2b04442785`): `scripts/audit_nvr_multiday_absence.py`. Den verifierar båda manifesttypernas olika scopeformat (djurpostens valda år/filter och råexportens år-till-datum-intervall), byteantal, SHA-256, kolumnschema, radantal och unika DjurID innan en observation räknas. Syntetiska tester: 12/12 NVR-tester passerade i [Police–NVR workflow #39](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46315825169); full svit 492/492 i [Snapshot storage tests #689](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46315825156); Skogskoll UI-test #602 passerade. Rapporten är separat från produktionsimporten; se `docs/nvr-multiday-absence-audit.md`. **Kvarstående verifiering:** kör verktyget mot en lokal kopia av det faktiska OneDrive-arkivet och granska rapporten. Merge och syntetiska tester verifierar inte i sig det verkliga arkivets körningar.
- **Verifierad felsökning och rättning av lokal NVR-audit (2026-11-29):** den första körningen av auditen avvisade samtliga 10 observationer eftersom verktyget läste `byte_identical` på JSON-rotnivå, medan arkivets faktiska `comparison.json` placerar fältet under `comparison.byte_identical`. Samtliga 10 arkivfiler visar `status=identical`, `comparison.byte_identical=true`, samma SHA-256 för rå-/djurpostexport, samma kolumnordning och noll ID-skillnader. Rättningen i [PR #819](https://github.com/dahlinrobert-lgtm/Skog/pull/819) är mergad 2026-11-29 i commit `66a72d19b219e9b303aefe1d2507a1c887c8f290`. Den läser nästlad metadata, uppdaterar regressionstestfixturen och behåller övriga integritetskrav. Police–NVR-testerna, kund-UI-testerna och snapshot storage-testerna för PR-revisionen avslutades samtliga `success`. **Nästa steg efter PR #819:** kör auditen mot den faktiska OneDrive-kopian. Den första omkörningen avvisade samtliga 10 körningar med CSV column order differs from manifest. Lokal inspektion av körning 44738940365 visade att manifestet har 22 kolumner medan CSV använder semikolon och har ett extra avslutande tomfält i både rubrik och datarader; kodningen är Windows-1252. Fixen är mergad via [PR #821](https://github.com/dahlinrobert-lgtm/Skog/pull/821), merge commit `fd8117b366696b9f3ce34b428f76ae4820f53350` (2026-11-29). Parsern matchar avgränsaren entydigt mot manifestets kolumnlista och accepterar endast ett konsekvent avslutande tomfält i rubrik och samtliga rader; radbredds-, radantal-, DjurID-, dubblett-, SHA-256- och byteidentitetskontroller behålls. CI för PR #821: Police–NVR #48 (93 tester), Snapshot storage #699 (495 tester) och Skogskoll customer UI #616 passerade samtliga `success`. **Faktisk arkivverifiering genomförd (2026-11-29):** Efter merge av parserfixen i [PR #821](https://github.com/dahlinrobert-lgtm/Skog/pull/821) och dokumentations-PR [#822](https://github.com/dahlinrobert-lgtm/Skog/pull/822) uppdaterades lokal `main` till merge commit `25f6b4843bf4882abce4d9a7a9c9046298aaa1d6`. Read-only-auditen kördes mot den verkliga OneDrive-katalogen med `--djurid 793921` och avslutades `status=completed`, `complete_observations_used=10`, `rejected_run_count=0`, `read_only=true`. Rapporten visar närvaro 2026-11-20–22 och frånvaro i sju godkända observationer 2026-11-23–29: `first_absent_date=2026-11-23`, `last_confirmed_present_date=2026-11-22`, `classification=LONG_TERM_ABSENCE`, `valid_missing_observations=7`, inga stängda frånvaroperioder. Körningarna 44738940365, 44903604249, 45022206476, 45192773150, 45417248856, 45630244718, 45831805500, 46009095487, 46146623041 och 46265951172 godkändes; inga körningar avvisades. Rapporten anger `production_import_performed=false` och `source_files_modified=false`. Detta verifierar långvarig frånvaro i källans exporter, inte radering, avbokning, avslut eller orsak. Fortsätt dagliga observationer inom det avtalade testet till 2026-12-10; bevara råexporter och manifest oförändrade. Ingen produktionsimport, borttagningshändelse eller kundavisering ska skapas från denna diagnostik.
- Historiskt material 2015–2026 finns arkiverat; legacy-händelser 2015–2021 och djurpostdata 2022–2026 hålls åtskilda. Backup med SHA-256-verifiering genomfördes 2026-11-10.
- Det avtalade 30-dagarstestet löper 2026-11-11–2026-12-10 och ska inte ändra månatlig produktionsimport eller historisk checkpoint.
- OneDrive `Skogskoll/viltolycka_NVR/daily-observation/runs` innehåller 10 verifierade, sammanhängande dagkörningar 2026-11-20–29: 68 625 (baseline), 69 071, 69 341, 69 641, 70 156, 70 590, 71 026, 71 377, 71 680 och 71 929 djurposter. Run-ID:n finns i `docs/SKOGSKOLL_DATA_OVERVIEW.md`.
- Alla 10 dagars råexport jämfördes med djurpostexporten: byte-identiska, samma kolumner, unika `DjurID`, inga saknade ID:n eller dubbletter. Samtliga auditfiler anger read-only och ingen produktionsimport.
- ID-nivågranskning av CSV 20–29 nov identifierade `DjurID=793921` / `OlycksID=377670`: närvarande 20–22 nov, frånvarande i både rå- och djurpostexport 23–29 nov. Posten avser en dovhjort i Lund 2026-11-15 02:35 och var märkt "Bedöms oskadat" den 22 nov. Ihållande frånvaro bevisar inte radering eller avslutad händelse.
- Deltafilen jämför bara två på varandra följande dagar: den visar en frånvaro 23 nov och noll 24–29 nov eftersom posten redan saknas i föregående dags export. Noll frånvaro i senare delta är inte en återkomstsignal; historisk frånvaro måste jämföras mot äldre referens.
- Körningar 2026-11-11–19 har inte återfunnits. OneDrive visar att `daily-observation`-katalogen skapades först 2026-11-20 12:49:53 UTC; den överordnade `viltolycka_NVR`-mappen och `history/runs` skapades 2026-11-09, medan `history/legacy-event-snapshots` skapades 2026-11-13. Inventeringarna 15–18 nov visar NVR-arbete men inget dagligt observationsarkiv. Detta stöder att den särskilda dagliga arkivstrukturen etablerades 20 nov, men utesluter inte oarkiverade/ad hoc-exporter. Testdagarna 11–19 ska markeras ej verifierade, inte som misslyckade körningar eller rekonstrueras.
- 2026-11-29-exporten innehöll 71 929 poster och senast registrerade händelsedatum 2026-11-28 trots begärt slutdatum 2026-11-29. Beakta källans rapporterings-/publiceringsfördröjning.
- Importen 2026-11-09 hade status `partial`; den får inte användas som komplett baslinje. Frånvaro i senare uttag är inte bevis på borttagning eller avslutad olyckshändelse.
- Polismyndighetens skriftliga besked tillåter återkommande hämtning/arkivering för egen geografisk analys och statistik med källhänvisning NVR; vidare distribution av rådata är inte uttryckligen godkänd.

### Luleå Police–NVR geografisk granskning (intern pilot)
- Separat arbetsbranch: `feat/nvr-police-geographic-review`. Kontrollera alltid branchens relation till aktuell `main` före fortsatt arbete.
- Polisurvalet omfattar både `wildlife_text_line_v1` och `wildlife_time_segment_v2`; `explicit_count_v1` hålls separat som antal, inte individuella olyckor.
- Temporal matchning och geografisk evidens är separata. Geografi får inte ändra temporal score/status eller `geographic_match_used`.
- Geografiberikningen jämför närmaste väg, angivet vägnummer, namngivna NVDB-objekt och – för vägsegment med två ortsankare – avstånd till sammanhängande väggeometri mellan ankarna. Resultatet är review-only.
- Senaste manuellt granskade urvalet omfattade 8 primära kandidatpar och 6 fördröjda kandidatpar. Ingen kandidat är bekräftad. Bland de starkaste geografiska observationerna finns riksväg 97/Notviken, länsväg 383/Smedsbyn och E4/Rutvik–Måttsund.
- `2026-358465` ligger geografiskt nära E4 och Måttsund-referensen; det ger starkare platsstöd för polisuppgift `509449:2` (Måttsund) än för `509449:1` (Norra Rutvik). Behåll båda kandidatkopplingarna i granskningsunderlaget tills manuell bedömning är gjord.
- Fördröjda kandidater ska ligga i separat fil och får inte tolkas som fynd-/eftersökstid; semantiken för NVR-fältet `Datum` är inte verifierad.
- Regression-workflowen `.github/workflows/police-nvr-matching-tests.yml` har passerat 57 riktade tester och den breda `snapshot-store-tests.yml`-workflowen har passerat 272 tester (2026-11-15). Den senare behövde kompletteras med GeoPandas/Pyogrio eftersom den kör hela testsviten.
- Lokal read-only-analys av väg 97-sträckan Sunderbyn–Notviken har genomförts med användarens separata vägnummer-GPKG och ortnamns-GPKG (EPSG:3006). Två ortankare låg 14,3 m respektive 26,45 m från väg 97-objekt.
- Den manuellt konstruerade vägsträckan omfattade 22 vägobjekt och blev 9 260,48 m efter klippning mellan ankarpunkterna. Geometrin var MultiLineString. Det är ett lokalt diagnostiskt resultat, inte en verifiering av den befintliga NVDB-berikningspipelinen.
- NVR-händelse `2026-348394` (2026-07-20 00:30) låg 3,0 m från den härledda sträckan; temporal status var `temporal_candidate_review`, tidsband `within_15m` och koordinatstatus `consistent`. Detta är endast geografiskt stöd för manuell granskning, inte en bekräftad match.
- NVR-händelse `2026-348777` (2026-07-20 20:16) låg 11 478,39 m från sträckan och hade temporal status `same_date_time_conflict_review`; den ska inte användas som geografiskt stöd för sträckan.
- Viktig avgränsning: polisens text anger Södra Sunderbyn, men den använda ortnamnsankarpunkten för sträckberäkningen var Sunderbyn TRAKTTX. Södra Sunderbyn BEBTÄTTX låg cirka 984 m från väg 97 i den separata vägnummerfilen. Ankare och ortnamnsdetaljtyp måste därför granskas innan sträckan kan betraktas som korrekt tolkad.
- Den lokala vägnummerfilen har annat schema än skriptets förväntade NVDB-lager `NVDB_DK_O_111_Vagnummer` och `NVDB_DK_O_22_Korsning`. Analysen bevisar därför inte att pipeline-skriptet kan reproducera resultatet med sin avsedda NVDB-produkt.
- Nästa steg: inventera lokala Luleå-kandidat- och NVR-filer med fullständiga filnamn, storlekar och datum; välj sedan flera positiva, negativa och tvetydiga geografiska testfall. Kör därefter temporal regression före/efter separat geografisk berikning. Ingen nationell NVDB-utökning i detta steg.

### Lantmäteriet – Fastighetsindelning Direkt
- Beställnings-/ärende-ID: LM2026/171963 och LM2026/171968 (registrerade 2026-11-13).
- Hämta och granska det faktiska beslutet och villkoren i Geotorget. Verifiera behörighet och omfattning för kommersiell användning, lagring, historik, bearbetning och kundvisning.
- Teknisk probe är inte ett beviljat produktions- eller återanvändningstillstånd.

### Länsstyrelsernas diarier

- Källan är fortsatt pilot: åtkomst och historik är delvis verifierade, kommersiell användning är villkorad per handling/post och kundvisning inväntar dokumentgranskning. Två avgränsade Norrbottenkörningar är nu verifierade; detta är inte nationell täckning.
- **PR #610 – paginering i webbdiariet (mergad 2026-11-25):** [PR #610](https://github.com/dahlinrobert-lgtm/Skog/pull/610) korrigerar framåtriktad glidande sidfönster-ellipsis (`Page$1`); logiskt sidindex behålls vid fönsterförflyttning, bakåtriktade ellipser avvisas och `Page$Last` används inte. PR-kontroller: [diary history audit #64](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45646210303) och [snapshot storage tests #544](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45646210196), båda godkända.
- **Livekontroll #1:** [körning #45647225093](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45647225093), group_06, kategori B, oktober 2026. 18/18 intervall avstämda; Kalmar 23/23, Gotland 6/6, Blekinge 19/19 (48/48). Diagnostics-only; inga snapshots/manifest ändrades.
- **Livekontroll #2:** [körning #45649334402](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45649334402), group_07, kategori B, oktober 2026. 18/18 intervall avstämda; Skåne 15/15, Halland 12/12, Västra Götaland 56/56 (83/83). Diagnostics-only; inga snapshots/manifest ändrades.
- **Samlad status efter fyra livekontroller:** de tre ursprungliga fraskörningarna omfattade 54/54 avstämda intervall (group_06/B, group_07/B och group_07/A). Därefter kördes [datumtest #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45662180296), date-only för 2026-10-15 i group_01: Norrbotten 60/60 över två sidor, Västerbotten 44/44 på en sida och Jämtland 27/27 på en sida. Alla tre datumintervall hade `pager_complete=true`, `reconciled=true` och inga ärendedubbletter. Norrbottens siddiagnostik innehåller 50 unika ärenderader på sida 1 och 10 på sida 2; `pages_read=2`. Detta verifierar live flersideshämtning och avstämning, men inte i sig att den specifika glidande sidfönster-ellipsisövergången (`Page$1`) inträffade. PR för explicit pager-diagnostik är under arbete: insamlaren ska spara sidnummer före övergång, vald etikett, postback-target/argument, om POST-respons sågs och om resultatsidan ändrades. Detta gör det möjligt att bevisa en faktisk `Page$1`-övergång i en senare livekörning. Koden och testerna är ännu inte verifierade i CI eller live; datumtestet var diagnostics-only och publicerade inga snapshots eller manifest.

- PR #397 och #399 är sammanslagna i `main`. Den aktuella insamlaren skickar både `seen` och `seen_diary_numbers` till fyrargumentsfunktionen `extract_grid`.
- **Pilot #16:** [GitHub Actions #16](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43964781619), Norrbotten, oktober 2026, kategori B. Sex intervall passerade med `pager_complete=true`, `reconciled=true` och utan fel. Resultaten var vattenverksamhet 15, markavvattning 0, dikesrensning 0, trumma 2, våtmarksanläggning 0 och omgrävning 0. De två trumma-posterna överlappar vattenverksamhet; totalt 15 unika diarienummer. Sex snapshots och sex manifestposter publicerades i `main`; publiceringscommit `dcd75e090ff2c49ad013b2cc2246b1f0d145b97f`.
- **Pilot #17:** [GitHub Actions #17](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43971226392), Norrbotten, september 2026, kategori B. Samtliga fem testmoduler passerade och alla sex intervall var kompletta och avstämda. Resultaten var vattenverksamhet 21, markavvattning 0, dikesrensning 0, trumma 1, våtmarksanläggning 0 och omgrävning 0. Posten under trumma överlappar vattenverksamhet; totalt 21 unika diarienummer. Sex snapshots och sex manifestposter publicerades i `main`, inklusive explicita nollresultat.
- Båda piloternas snapshots ligger under `data/lansstyrelsen-diary/snapshots/2026/11/`; manifestet är `data/lansstyrelsen-diary/snapshot-runs.jsonl`. Tillsammans omfattar de tolv avstämda län/fras-intervallobservationer för två olika registreringsmånader, men bara ett län och kategori B.
- **Manuell nationell diagnostikworkflow (PR #406 mergad):** `.github/workflows/lansstyrelsen-national-diary-discovery.yml`. Den delar de 21 länen i sju grupper om tre län och kör en kategori (sex fraser) per workflowkörning. Varje körning omfattar högst 18 län/fras-intervall. Livekörningar #1–#3 är verifierade: group_06/B, group_07/B och group_07/A för oktober 2026, sammanlagt 54/54 avstämda intervall. Körningarna har endast läst data och laddat upp diagnostikartefakter i 30 dagar; workflowen anropar inte persistensskriptet, ändrar inte snapshots/manifest och har endast `contents: read`.
- Fortsätt använda workflowen som kontrollerad, manuell discovery, en länsgrupp per körning. Workflowen har ett valfritt fält `search_term` som, när det fylls i, ersätter kategori A/B:s sex fraser med en enda validerad fras och kör tre länsintervall.
- **PR #647 – pager-DOM-diagnostik (mergad 2026-11-25):** [PR #647](https://github.com/dahlinrobert-lgtm/Skog/pull/647), merge commit `3b44a507f01c79fe6114905a61afd8f38e0e06ef`. Den befintliga read-only-insamlaren sparar nu `pager_states` före varje pagerbeslut: logiskt sidindex, synlig pager-rad, alla parsade postback-kandidater samt pager-radens `outerHTML` (max 12 000 tecken med trunkeringsflagga och ursprunglig längd). Befintliga `pager_actions` behålls. Två fokuserade enhetstester täcker insamling av tillstånd och HTML-gränsen. Merge verifierad i `main`; PR-kontrollerna efter merge var fortfarande pågående vid kontrollen. Liveverifiering av faktisk `Page$1`-övergång återstår. Diagnostikworkflowen är fortsatt manuell och read-only; inga snapshots eller manifest publiceras.
- **Livekontroll #11 – postbackfix och fokuserade tester verifierade:** [GitHub Actions #45674022616](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45674022616), group_01 (Norrbotten, Västerbotten, Jämtland), oktober 2026, sökordet `skog`. Alla 34 fokuserade tester passerade. Norrbotten 16/16, Västerbotten 39/39 och Jämtland 14/14; totalt 69/69 unika diarienummer, tre av tre intervall avstämda, `pager_complete=true`, inga dubbletter eller insamlingsfel. Detta verifierar live att länsvalet/postbacken fungerar efter PR #638 och att testmockfixen i PR #641 fungerar. Alla tre län hade en resultatsida; körningen bevisar därför inte en verklig `Page$1`-övergång. Körningen var diagnostics-only och publicerade inga snapshots eller manifest.
- **PR #638 – vänta på Länsstyrelsens länspostback:** [PR #638](https://github.com/dahlinrobert-lgtm/Skog/pull/638), mergad. Väljer län och väntar på navigation/asynkron postback samt verifierar att valt län behållits. Liveverifierad i körning #11.
- **PR #641 – korrigera Playwright-navigationmockar:** [PR #641](https://github.com/dahlinrobert-lgtm/Skog/pull/641), mergad. Testerna mockar navigationens context manager korrekt. 34 fokuserade tester passerade i körning #11.
- **Livekontroll #17 – upprepad resultatsida med diagnostikförlust:** [GitHub Actions #45705354336](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705354336), Blekinge isolerat, oktober 2026, custom phrase `av`. De 34 befintliga fokuserade testerna passerade. Insamlingen avbröts vid sidvisning 7 med `Repeated page signature at 7`; ingen intervall-JSON hann skrivas och artifacten innehöll endast den lilla sammanfattningen. Detta är en skyddad avbrytning, inte ett godkänt komplett uttag. Ingen snapshot/manifest ändrades.
- **PR #661 – bevara diagnostik vid upprepad sida (mergad 2026-11-25):** [PR #661](https://github.com/dahlinrobert-lgtm/Skog/pull/661), merge commit `a4e5b5df95e2e7c56a91da755e6b11b5d75fa02b`. Pager-state och DOM samlas nu in före signaturkontrollen. En upprepad sida returnerar ett uttryckligt ofullständigt intervall med tidigare poster, `pager_states`/`pager_actions` samt upprepad sidas diarienummer, radrader, pager-HTML (12 000 tecken med trunkeringsmetadata) och body-utdrag. Upprepade sidor räknas inte som nya sidor; `pager_complete=false` och `reconciled=false`. Ett fokuserat test täcker diagnostikobjektet och HTML-trunkeringen. PR är mergad; ingen separat workflow-run hittades på merge-commitens SHA vid kontrollen, så CI-status för ändringen är inte verifierad här.
- **Livekontroll #18 – Blekinge pagerfönster återgår bakåt:** [GitHub Actions #45706692645](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45706692645), oktober 2026, custom phrase `av`. 34 fokuserade tester passerade. Artifacten visar 254/254 unika diarienummer mot källtotalen 254, men intervallet är korrekt ofullständigt (`pager_complete=false`, `reconciled=false`) efter upprepad sida vid logisk sida 7. Pager-DOM på sida 6 var `<< ... 2 3 4 5 6`; ellipsen hade `Page$1` men var bakåtriktad. Den tidigare selectorregeln accepterade den ändå och återförde sidfönstret till `1 2 3 4 5 ... >>`. Artifact ID `15065143691`, SHA-256 `1d419ba46ea62cb0c64a8ae7cf1d0ffa64d4d6690441402a7a8136b391cf93a1`. Inga snapshots/manifest ändrades.
- **Livekontroll #15 – Blekinge isolerat, en sida:** [GitHub Actions #45703349664](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45703349664), 2026-10, `single_county=blekinge`, custom phrase `tomt` (kategori B vald men överskriven av sökfrasen). Jobbet, fokuserade valideringstester och artifact-uppladdning passerade. Artifact `lansstyrelsen-national-group_06-B-2026-10` (ID `15064327567`) redovisar `expected_intervals=1`, `observed_files=1`, `reconciled_intervals=1`, Blekinge 3/3 unika diarienummer (`5249-2026`, `5327-2026`, `5330-2026`), `pager_complete=true`, inga dubbletter och inga fel. En sida lästes; `pager_states` innehåller en state utan kandidater och `pager_actions=[]`. Detta verifierar att `single_county=blekinge` isolerar rätt län och att en liten custom-phrase-sökning kan stämmas av. Det verifierar **inte** flersidespaginering eller `Page$1`-övergången. Körningen var `diagnostics_only_no_persistence`; inga snapshots/manifest publicerades.
- **PR #656 – isolerad Blekinge-discovery (mergad 2026-11-25 21:14:25 UTC):** [PR #656](https://github.com/dahlinrobert-lgtm/Skog/pull/656), merge commit `00217176bbf98ed168b297a7aca0828d2841507d`. Den befintliga diagnostics-workflowen har valet `single_county=blekinge`, vilket åsidosätter `county_group` och kör endast Blekinge; standardvärdet `all` behåller befintliga grupper om tre län. Förväntat intervallantal beräknas från faktiskt antal län × fraser. Samma collector, fokuserade tester och diagnostics-only-artifact återanvänds. Workflowen publicerar fortfarande inga snapshots/manifest och har ingen schemaläggning. Arkitekturdokumentationen beskriver valet. Liveverifierat i körning #15 nedan.
- **Pager-riktningsfixen finns i `main`:** `scripts/lansstyrelsen_pager.py` skiljer framåt-/bakåt-ellipsis med hjälp av pager-DOM och regressionstesterna i `tests/test_lansstyrelsen_pager.py` täcker både bakåtriktad `<< ... 2 3 4 5 6` och framåtriktad `1 2 3 4 5 ... >>`. Discovery-workflowen kör detta test. Livekörning #19 verifierade en vanlig sexsidig sökning (253/253), men inte framåtriktad fönsterförflyttning. Run #20 av `vattenverksamhet` gav 18/18 på en sida och verifierade inte regressionen 143/135. [Run #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46068669201) verifierade därefter åtta sidor och 392/392 poster; framåtriktad ellips `Page$6` valdes från sida 5, svar mottogs och sidinnehållet ändrades. Bakåtriktad `Page$3` efter `Page$First` valdes inte. Detta livebevisar glidande pagerfönster, men inte särskilt `Page$1`-argument och inte överlappsfallet 143 råa/135 unika. Nästa verifieringssteg är därför begränsat till att fånga ett livefall med framåtriktad `Page$1` om portalen exponerar det, samt ett livefall med verkligt överlapp för 143/135-avstämningen.

- Den befintliga `.github/workflows/lansstyrelsen-monthly-snapshots.yml` publicerar fortfarande godkända snapshots direkt till `main`. Använd inte den för nationella gruppförsök. Ingen återkommande schemaläggning ska aktiveras.
- Källornas historik är ojämn; äldre ärenden kan försvinna ur webbdiariet. Bevara metadata, skilj dokument/bilagor från metadata och granska sekretess, personuppgifter, upphovsrätt och tredje mans rättigheter per handling.
- Länsstyrelsens tidigare besked om tekniska begränsningar kvarstår. Teknisk åtkomst är inte ett godkännande för obevakad insamling, kommersiell användning eller kundvisning. Frånvaro i ett senare sökresultat får aldrig tolkas som att ett ärende har tagits bort.

### 2026-11-27 – Länsstyrelsen: live flersidespaginering verifierad i run #21

[Discovery run #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46068669201) kördes från `main` commit `1e350af783f0195fe89ddacafd2c434924a0a5dc`, med Blekinge, sökfrasen `an` och registreringsperiod oktober 2026. Fokuserade valideringstester, insamling, avstämning och artifactuppladdning passerade.

Artifact [15231658044](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46068669201/artifacts/15231658044) verifierades: källtotal 392, 392 unika diarienummer, åtta sidor, `pager_complete=true`, `reconciled=true` och noll processfel. Råa resultatrader per sida var 50, 50, 50, 50, 50, 50, 50 och 42 (summa 392); inga dubbletter av diarienummer eller case-ID rapporterades. Två icke-diarienummerrader per sida var pager-/navigationsrader och ingick inte i resultaträknaren.

**Pagerbeteende:** på sida 1–5 valdes nästa numeriska sida fram till att framåtriktad ellips med argument `Page$6` blev nästa kontroll. Den valdes från logisk sida 5; diagnostiken visar `response_seen=true` och `page_changed=true`. Portalen visade därefter det senare fönstret med `<< ... 4 5 6 7 8`; dess `Page$3`-ellipsis låg efter bakåtknappen `Page$First` och valdes inte. Sidorna 6, 7 och 8 hämtades via numeriska länkar och uttaget stämdes av komplett.

Detta är ett verkligt livebevis för vanlig flersidespaginering, framåtriktad fönsterförflyttning med portalens `Page$6`-kommando samt avvisning av bakåtriktad ellips. Det bevisar **inte** en liveövergång med särskilt `Page$1`-argument: den syntetiska regressionstesten finns, men just den kommandovarianten observerades inte i denna körning. Run #21 innehöll inte heller dubblettöverlapp och återtestade därför inte ursprungliga 143 råa rader/135 unika poster. De separata avstämningsreglerna har dock nu passerat live för 392 råa rader = 392 unika poster.

Körningen var `diagnostics_only_no_persistence`; inga snapshots eller manifest publicerades och ingen historik ändrades. Den ändrar inte källans kommersiella villkor, historiska lagringsrätt, kundvisningsrätt eller distributionsrätt.

### 2026-11-27 – PM-027 inventory #42: Länsstyrelsens diarier

[Project manager read-only inventory #42](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46064154483) avslutades `success` 2026-11-27 20:31 UTC: 3/3 repositories, 0 fel. Collector-tester, JavaScript-syntaxkontroll, repository-insamling och artifactuppladdning passerade. Artifact [15230022338](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46064154483/artifacts/15230022338) granskades. Inventeringen använde Skog `main`-commit `66a1eb32b9b908cebc79c8dd6090e7d6c2fd31bc` och var read-only; inga feature collections hämtades och inga källrepositorier skrevs.

För `lansstyrelsen.public_diary` hittade metadata-only-adaptern 36 manifestrader och 36 daterade snapshotfiler. Samtliga 36 intervall klarade adaptervillkoren: en query per manifestrad, komplett körning, publicerad snapshot som finns i Git-trädet, uttömd paginering, avstämt intervall utan fel samt `source_total = extracted_unique_ids = snapshot_unique_record_count`. Detta är 36 kompletta läns-/fras-/registreringsperiodintervall i arkivet; det är inte nationell täckning, inte en uttömmande diarieförteckning och inte 36 jämförbara återkommande driftkörningar.

Den tidigare problemkörningen [Skog run #46011210069](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46011210069) rapporterade 143 träffar men extraherade 135 när pagineringen avbröts; ingen snapshot publicerades. Efter korrigeringarna har två read-only livekontroller genomförts: [run #19](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46067066036) för Blekinge/`av`/oktober 2026 läste sex sidor och stämde av 253/253 unika diarienummer, med `pager_complete=true` och inga processfel. Pagerdiagnostiken visade dock endast en bakåtriktad `Page$1`-ellipsis på terminaltillståndet; den framåtriktade fönsterövergången användes inte. [Run #20](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46067888304) körde åter `vattenverksamhet`, men källan rapporterade då endast 18 träffar; 18/18 extraherades på en sida, utan dubbletter eller pager-actions. Den tidigare 143/135-regressionen är därför ännu inte live-reproducerad efter fixen. Båda körningarna var `diagnostics_only_no_persistence` och publicerade inga snapshots.

Senaste kompletta arkiverade observation förblir 2026-11-16: Norrbotten, frasen `omgrävning av vattendrag`, registreringsperiod 2026-09-01–2026-09-30, 0/0 poster. Det är ett komplett nollresultat för just det avgränsade intervallet, inte belägg för frånvaro i andra fraser, perioder eller län.

Den registrerade källprofilen saknar fortfarande `operations_profile`; drift-/riskbedömning och pilot readiness är därför `unknown/not_assessed`. Inventory #42 ändrar inte källans kommersiella villkor, rättighet till historisk lagring, kundvisning eller distributionsrätt. Dessa ska fortsätta bedömas separat.

Pager-riktningsfixen och regressionstesterna finns redan i aktuell `main`; den gamla arbetsbranchen ska inte användas som leverans. Nästa steg är en kontrollerad livekörning med ett flersidesresultat där framåtriktad `Page$1` faktiskt väljs, svaret tas emot och sidfönstret ändras. Försök åter fånga 143/135 om källan erbjuder ett jämförbart resultat, men om källtotalen har förändrats ska vi inte jämföra olika uttag som om de vore samma population. Behåll den senaste kompletta observationen och alla tidigare snapshots.

## Viltdata – nationell avskjutningsstatistik (uppdaterad 2026-11-18)

### Verifierade kompletta snapshots

- **Körning #1:** [GitHub Actions #44394070179](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44394070179), snapshot `20261118T204420Z`, 49 arter, 21 län, 550/550 lyckade statistikförfrågningar, noll fel och 552 filer SHA-256-verifierade. Artifact ID `14470426808`, 423 726 byte, SHA-256 `e7c4076bc5b62a0e05b58df6803b416e57e38b255a34b273efdc3e2678a2f069`, retention till 2026-12-18.
- **Körning #2:** [GitHub Actions #44408345762](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44408345762), snapshot `20261118T220720Z`, 49 arter, 21 län, 550/550 lyckade statistikförfrågningar, noll fel och 552 rå-/metadatafiler SHA-256-verifierade. De 550 statistikfilerna tillsammans innehåller 73 255 datapunkter (datasetvärden). Artifact ID `14475804318`, 423 705 byte, ZIP-SHA-256 `31ef0b6ac7c16fa524adaa9f1e5ed9037f19bd3a9cb714bdea16e6ad8264e0b2`, manifest-SHA-256 `ed7937c8f83657b51af98f88566cce675555d0a4d017111f3fb7a24ecdc72088`, retention till 2026-12-18 22:24:19 UTC.
- Körning #2 kompilerade båda skripten och passerade 10/10 riktade snapshot-/diff-tester. Manifestet har `status=complete`, `complete=true`, `statistics_requests_ok=550`, `statistics_requests_expected=550` och `errors=[]`. Artifacten innehåller 553 ZIP-poster (552 manifeststyrda källfiler samt manifest). Den har laddats ned och manifest, filantal, körnings-ID och SHA-256 har granskats.
- Båda snapshots är separata tidsstämplade observationer. De är tillfälliga GitHub Actions-artifacts med 30 dagars retention, inte permanent backup eller Azure-arkiv. Värden från rapporteringsår som ännu inte är slutrapporterade kan ändras vid senare uttag.
- Fortsatt manuell insamling kan köras oberoende av Azure-arkivering. Workflowen `.github/workflows/viltdata-kill-statistics-manual.yml` har ingen schedule och skriver inte till Azure.

### Azure och arkivering

- PR #427 är mergad i `main` (merge commit `7f4077b53ccb2d9d8308daa278d7fcb6674e79ee`). `scripts/viltdata_azure_archive.py` och `.github/workflows/viltdata-azure-archive.yml` erbjuder manuell upload/audit/restore. Upload kräver komplett manifest, samtliga råfiler och SHA-256/bytekontroll; create-only-semantik används. `rights_approved` är default false. PR-CI #476 och main-CI #483 passerade båda 322 tester, inklusive 8 arkivtester.
- Azure syntetiskt write/readback-test passerade i [run #44401688469](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44401688469). Endast syntetiska testobjekt skrevs; inga Viltdata-original har laddats upp.
- Storage Account `stskogkolldata` har verifierad Azure Portal-location `swedencentral` (Sweden Central).
- IAM visar tjänstens huvudnamn `skogskoll-github-actions` med rollen `Storage Blob Data Contributor` på scope `This resource` (Storage Account-nivå). Identiteten delas av flera Skog-workflows, bland annat Kungjort och polisdata. Ändra inte dess roll/scope utan konsekvensanalys; separat containeravgränsad identitet kan övervägas senare.
- Användaren har skickat mejl till dataleverantören. Skriftligt besked om historisk lagring och avsedda användningar inväntas. Fortsatt manuell hämtning till tidsbegränsade artifacts fortsätter; permanent Azure-arkivering är separat och `rights_approved` ska inte kringgås.

### Historik och nästa steg

- Första kompletta snapshot ska vara tyst baslinje utan historiska larm. Ofullständiga uttag får inte användas som baslinje eller jämförelse.
- Nästa tekniska steg är att jämföra snapshot `20261118T220720Z` med `20261118T204420Z` med befintligt diff-script. Kontrollera först att båda manifest och observationstäckning godkänns av skriptet. Spara diffen separat och tolka 2026-förändringar som rapporteringsvärden, inte automatiskt som avslutade årsvärden.
- Därefter fortsätt manuella kompletta snapshots. När skriftligt rättighetsbesked finns, besluta om Azure-upload och eventuell separat least-privilege-identitet; live-verifiera sedan upload, audit och restore.
- Ingen schemaläggning eller kundvisning är aktiverad.
## 6. Prioriterad arbetsordning

1. Verifiera de senaste schemalagda körningarna och snapshotmanifesten för avverkningsanmälningar, Samråd, Trafikverkets pilotflöden, SIS och NVR.
2. Felsök SIS-metadataövervakningen från 13–14 november.
3. Följ upp NVR:s 30-dagars test, jämför exporter och kontrollera att ofullständiga uttag inte ger falska borttagningar.
4. Hämta och granska Lantmäteriets beslut/villkor för LM2026/171963 och LM2026/171968.
5. Fortsätt utöka `operations`-fält i källregistret endast när det finns konkret evidens.
6. Håll den automatiska statusrapporten och denna överlämningsfil uppdaterade när beslut eller arbetssätt ändras.



## 8. Bevakningsflöde – experimentell scrollprototyp

- En separat testvy finns i `docs/bevakning-test.html`; den ordinarie `docs/bevakning.html` är oförändrad.
- Prototypen har en vertikal händelsetidslinje, läsprogress, diskreta scrollövergångar och synkronisering mellan aktiv händelse och kart-/ärendepanel. På mobil staplas flöde och karta.
- Kartan/ärendepanelen förhandsvisar automatiskt den händelseruta som läsaren stannar vid i 250 ms. Hela händelserutan är klickbar och fungerar även med Enter/mellanslag; länken ”Öppna kartan” är separat. Kartan använder Esri World Imagery och hämtar bilddatum samt källuppgift för kartans mittpunkt från Esris metadata när kartutsnittet ändras.
- Prototypen använder befintlig datainläsning, filter och kartfunktioner. Animationer respekterar `prefers-reduced-motion`.
- PR #370, #373, #374 och #378 är sammanslagna. PR #374 gör hela händelserutan klickbar och behåller ”Öppna kartan” som separat länk. PR #378 bytte till Esri World Imagery och visar bilddatum/källa från metadata för kartans mittpunkt. En efterföljande textfix tar bort parentesen ”(kartans mittpunkt)” från den synliga etiketten; datumfrågan hämtas fortfarande för kartans mittpunkt. Bilddatumetiketten reserverar höjd för två textrader så att kartsektionen inte hoppar när datum-/källtexten radbryts.
- **Nästa steg:** granska testvyn manuellt avseende scrollkänsla, kartkoppling, mobil, tangentbordsnavigering och prestanda. Ersätt inte den officiella sidan innan användaren har godkänt resultatet.

## 9. Hur en ny chatt ska arbeta vidare

- Börja med att läsa denna fil, statusrapporten och datakälleöversikten.
- Kontrollera sedan relevanta filer, senaste commits och GitHub Actions i repot. Dokumenterade datum är inte bevis för aktuell driftstatus.
- Fortsätt praktiskt i befintliga filer och workflows i stället för att skapa parallella system.
- Gör små, validerbara ändringar och dokumentera varför.
- Kör relevanta tester/validerare. Säg tydligt om CI inte har kunnat verifieras; anta aldrig att en workflow-körning lyckats.
- Uppdatera källregistret och dokumentationen tillsammans när ett nytt faktum har verifierats.
- Fråga bara när ett nödvändigt beslut, en behörighet eller ett användningsval inte kan härledas från projektets dokumentation.

### Startprompt för en ny chatt

> Fortsätt arbetet med Skog/Skogskoll i GitHub-repot dahlinrobert-lgtm/Skog. Börja med att läsa docs/AI_HANDOVER.md, docs/SKOGSKOLL_SOURCE_STATUS.md och docs/SKOGSKOLL_DATA_OVERVIEW.md. Kontrollera aktuellt repo- och workflowläge innan du ändrar något. Följ befintliga arkitektur- och säkerhetsbeslut, arbeta konkret i GitHub och uppdatera överlämningsdokumentationen när nuläget ändras.


### Lantmäteriet Ortnamn – tillägg till Luleå Police–NVR-piloten (2026-11-15)
- Ortnamn Nedladdning, vektor är tekniskt åtkomlig via användarens Geotorget-behörighet.
- Verifierad STAC collection/item: `ortnamn` / `ortnamn_se`; nationell GeoPackage EPSG:3006. Autentiserad ZIP-nedladdning fungerade 2026-11-13 (58 553 634 byte; innehåller `ortnamn_se.gpkg`, 156 000 256 byte).
- Ortnamn ska komplettera NVDB vid tolkning av ort-/områdesnamn i polisens fritext, särskilt Sunderbyn/Södra Sunderbyn och Notviken. Ortnamnspunkter kan vara kartografisk textplacering och får inte användas som exakta olyckspositioner eller ortsgränser.
- Ny read-only inspektionskod: `scripts/inspect_ortnamn_geopackage.py`; tester: `tests/test_inspect_ortnamn_geopackage.py`.
- Lokal GeoPackage-inspektion kördes 2026-11-15: ett lager (`ortnamn`), 990 073 objekt, EPSG:3006 och 53 textträffar för Sunderbyn/Notviken. Fyra riktade tester passerade.
- Kommunfiltrering på `kommunkod=2580` gav 11 lokala träffar i det granskade utdraget: Norra Sunderbyn (1), Sunderbyn (1), Södra Sunderbyn (2), Notviken (6) och Notvikens badplats (1). De lokala Notviken-posterna har flera observerade `detaljtyp`-värden; behåll källkoderna utan att hårdkoda semantik innan produktens officiella kodlista har verifierats.
- `lopnummer` behålls endast som källattribut och får inte antas vara stabilt eller unikt. `source_row_index` är endast en positionsreferens i aktuell snapshot.
- PR #376 är sammanslagen i `main` (merge commit `de0f3f3181b8ae53eeb5d5f7a058afda9d2ab17a`). Read-only-exportskriptet `scripts/export_ortnamn_municipality_reference.py` och testerna `tests/test_export_ortnamn_municipality_reference.py` finns nu i `main`.
- Full kommunexport kördes lokalt 2026-11-15 med status `completed_read_only`: 6 239 objekt för kommunkod 2580 från 990 073 nationella objekt, EPSG:3006. Källfilens SHA-256: `3a3d26bc3ec95142f47208cc6afaff45a70e5ee04417f770d058777a5465a92d`.
- Fördelning per källans `detaljtyp`: TERRTX 2 314; TRAKTTX 866; BEBTX 806; SANKTX 680; VATTTX 568; VATTDELTX 435; VATTDRTX 371; ANLTX 68; NATTX 58; KULTURTX 48; BEBTÄTTX 19; KYRKATX 6. Koderna bevaras som råa källvärden; semantik ska verifieras mot Lantmäteriets aktuella kodlista.
- Kommunexportens CSV och JSON-rapport ligger i användarens OneDrive working-mapp och har inte committats. Käll-GeoPackage har inte ändrats.
- Lokala tester för exportskriptet: 4/4 passerade. Lokal körning mot GeoPackage: `completed_read_only`, 6 239 objekt exporterade för Luleå (2580), SHA-256 ovan. Detta verifierar exporten för den aktuella filen, inte framtida snapshots eller rättigheter.
- Nästa steg: analysera kommunexportens relevanta namn och detaljtyper mot NVDB:s väg 97-ankare. Behåll Ortnamn som namn-/områdesreferens; inga automatiska matchningar eller bekräftelser. Kommersiell användning, lagring, bearbetning och kundvisning är fortsatt ej bedömda. Kommersiell användning, lagring, bearbetning och kundvisning är fortsatt ej bedömda.
- Kommersiell användning, historisk lagring, bearbetning och kundvisning är inte bedömda genom den tekniska nedladdningen.


## NVR – rättighetsbesked 2026-11-15
- Polismyndigheten har i ett skriftligt mejlsvar (utdrag tillhandahållet 2026-11-15) bekräftat att NVR-materialet är offentlig information, att CSV-uttaget omfattar de djurposter myndigheten har tillgång till från 2015 och framåt och att återkommande hämtning/arkivering för egen geografisk analys och statistik är tillåten med källhänvisningen **Nationella viltolycksrådet**.
- Beskedet omfattar inte uttryckligen vidare distribution av rådata eller en fristående rådatatjänst. Se `docs/source-rights-reviews/2026-11-15-nvr-public-information-attribution.md`.
- Historik 2015–2026 finns arkiverad, men importen 2026-11-09 var `partial`; ofullständiga körningar får inte ge falska borttagningar.

## Bevakningsprototyp – nästa filterstruktur
- Separata filtergrupper ska finnas: skogliga aktiviteter (Alla/Planerade/Utförda/Samråd) samt vilt och jakt (Alla/Viltolyckor/Jakt).
- Samråd ska visas med Skogsstyrelsens tre geolager: punkt, linje och polygon, och visa källans datum.
- Älgstatistiken flyttas till Jakt. Viltolyckor ska visa individuella NVR-händelser med datum och geometri samt källtexten **Källa: Nationella viltolycksrådet (NVR)**.
- Älgvyn i testprototypen visar en förändringshistorik från varje jaktområdes `snapshots`: varje rad är en icke-noll differens mellan två tillgängliga snapshots. Både ökningar och minskningar visas med tecken och respektive snapshots totalvärde/datum. Baslinjer med `delta: null` och oförändrade snapshots visas inte. Saknade snapshots ger ingen interpolerad dagsförändring. En minskning presenteras som observerad ändring/rättelse, inte som bevis för att tidigare fällda djur tagits bort.
- Älgvyns informationsruta har särskild dark-mode-styling; negativa och positiva differenser har separata färger.
- Filtersektionen har två rubrikrutor: **Skog** med minimalistisk trädillustration ovanför Planerade/Utförda/Samråd och **Djur** med minimalistisk djurillustration ovanför Viltolyckor/Jakt. Rubrikrutorna matchar filtergruppernas bredd och har samma 37 px höjd som filterraden. Skog-gruppen döljs i Djur-lägena. Dark mode har särskild färgsättning.
- Den godkända scrollprototypens UI har flyttats till den skarpa sidan `docs/bevakning.html`; sidan har kvar sin ordinarie URL och är inte längre märkt som test. `docs/bevakning-test.html` behålls som separat prototyp-/referenssida.
- Kartan har växling mellan **Flygfoto** (Esri World Imagery) och **Standard** (OpenStreetMap). Kartgeometrier får bakgrundsanpassade färger: flygfoto använder orange för planerad avverkning, cyan för satellitindikation/utförd och gul för samråd; standard behåller de tidigare färgerna (orange planerad, grön övrig). Bilddatum hämtas bara i flygfotoläget och pågående metadataförfrågningar ogiltigförklaras vid byte till standard.
- I filtersektionen ska både **Skog**- och **Djur**-rubrikrutor alltid vara synliga. När viltolyckor eller jakt väljs markeras Djur-rubriken som aktiv, medan Skog-rubriken och dess filterrad ligger kvar synliga. I skogsläget markeras Skog-rubriken. Aktiv rubrik har tydligare bakgrund, kant och kontrast även i dark mode.
- Aktiv markering av kategorirubriker är separat från datalägets `animalMode`: `activeFilterCategory` sätts av den senast använda filtergruppen. Klick i Skog-gruppen aktiverar Skog och återgår till skogsläget; klick i Djur-gruppen aktiverar Djur. Därmed kan Djur-knappen **Alla** inte av misstag få Skog-rubriken att lysa. 
- NVR-arkivet finns i OneDrive. GitHub Pages saknar ännu en verifierad publik, skrivskyddad läsendpoint; publicera inte OneDrive-rådata eller autentiseringsuppgifter direkt. Etablera en kontrollerad endpoint med manifest och fullständighetsstatus först.
- Fortsätt endast i `docs/bevakning-test.html`; ändra inte `docs/bevakning.html` innan prototypen har godkänts.

## Police–NVR geografisk matchningsmodell – designarbete (2026-11-15)
- Ny designfil i branch `feat/police-nvr-geographic-match-model`: `docs/police-nvr-geographic-match-model.md`.
- Målet är en förklarbar, review-only modell som kombinerar temporal evidens, art, vägkontext, avstånd från NVR-koordinat till oberoende konstruerad vägkorridor och platsnamn.
- Polisens informella vägtext ska kunna matchas mot ramp/anslutningsväg när verifierad NVDB-topologi visar kopplingen till angiven huvudväg. En ramp mellan två större vägar kan behålla båda vägidentiteterna; närhet ensam får inte skapa anslutning.
- En preliminär 0–100-poäng diskuteras endast som ordinal prioritering för manuell granskning, inte som sannolikhet. Kalibrering kräver manuellt märkta positiva, negativa och tvetydiga exempel.
- Ingen kod för matchningslogik, temporal logik, källdata eller produktionsflöde har ändrats i detta designsteg.
- Aktuell begränsning: `scripts/enrich_police_nvr_geography.py` läser vägnummerattributen `ELEMENT_ID`, `Europavag`, `Huvudnummer`, `Lankroll` och korsningsattribut, men etablerar inte verifierad topologisk koppling mellan ramper och huvudvägar.
- Nästa steg: verifiera NVDB:s faktiska nätverksfält och ramp-/anslutningsobjekt i den använda produkten. Först därefter implementera och testa separat vägkontext/avståndsmodell, med invarians att temporal kandidatlista, poäng och status är oförändrade.

## NVDB-topologi för Police–NVR – nästa verifieringssteg (2026-11-15)
- PR #385 är enligt användaren merged till main. Matchningsmodellens design finns i `docs/police-nvr-geographic-match-model.md`.
- Trafikverkets offentliga NVDB-dokumentation har nu kontrollerats: vägnätets topologi representeras av referenslänkar, noder och portar. Referenslänkar har start-/slutnoder och portkopplingar representerar anslutning mellan nätelement. Enskilda företeelselager/linjegeometrier är inte automatiskt ett komplett routningsnät.
- Officiella referenser: Trafikverkets dataproduktspecifikationer för vägdata, introduktion till NVDB:s vägnät och företeelser, NVDB:s aktuella datamängder (bl.a. Vägnummer och Vägtrafiknät) samt Trafikverkets dokument om ruttnning med NVDB. Se länkar i `docs/police-nvr-geographic-match-model.md`.
- Ny read-only-inspektör i branch `feat/inspect-nvdb-network-topology`: `scripts/inspect_nvdb_network_schema.py`. Den listar GPKG-lager, geometri, antal objekt, CRS och fält, samt markerar fältnamn som kan vara topologirelaterade. Den läser inte ut feature-rader, ändrar inte källfilen och drar inga slutsatser om faktisk anslutning.
- Nytt test: `tests/test_inspect_nvdb_network_schema.py`; Police–NVR-workflowen har uppdaterats så att testet körs.
- Inspektören har ännu inte körts mot användarens lokala NVDB-GPKG. Nästa steg är att köra den mot det exakta vägnäts-GPKG som innehåller referenslänkar/noder/portar (inte enbart vägnummer- eller korsningslager), och därefter jämföra faktiska fält och värden med rätt dataproduktspecifikation.
- Ingen matchningskod eller temporal logik har ändrats. Ingen geometri har kopplats ihop automatiskt. Nästa implementeringsbeslut väntar på schema- och topologiverifiering.


## Nationell NVDB-närmaste-väg-matchning – första prototyp (2026-11-16)

- Beslut: prioritera **A. Nationell automatisk vägmatchning**. Grundmetoden ska hitta närmaste NVDB-vägnummerobjekt till en händelsekoordinat och redovisa vägnummer, avstånd och alternativa kandidater. Full nätverksrekonstruktion används bara vid särskilt tvetydiga fall.
- Separat branch från aktuell main: `feat/national-nvdb-road-proximity`.
- Nytt skript: `scripts/match_points_to_nvdb_roads.py`. Det accepterar flera länsvisa GeoPackage-filer, läser vägobjekt via lokalt bbox-filter runt varje WGS84-koordinat och skriver en ny review-CSV. Indata ändras inte.
- Ny testfil: `tests/test_match_points_to_nvdb_roads.py`; Police–NVR-testworkflowen har uppdaterats för att köra dessa tester.
- Ny metodbeskrivning: `docs/national-nvdb-road-proximity.md`.
- Matchningen är review-only. Temporal kandidatgenerering, score, status och `geographic_match_used` ska förbli oförändrade. Ett misslyckat källuttag ger `partial_source_read`; inga träffar i sökfönstret är inte bevis för att väg saknas eller att positionen inte hör till en väg.
- Nationell drift är inte verifierad. Lastkajens faktiska GPKG-filer, lager, CRS, fullständig täckning, länsgränsöverlapp, prestanda och användningsvillkor måste kontrolleras.
- Nästa steg: kör riktade tester och en liten Luleå-pilot med den faktiska NVDB-GPKG-filen. Därefter testa flera länsfiler och representativa positiva, negativa och tvetydiga fall. Kör separat temporal regression före/efter; ändra inte temporal matchningslogik.


## NVDB – nationell länsarkivsinventering (2026-11-16)
- OneDrive-mappen `Skogskoll/Lastkajen/Länsfiler NVDB data` inventerades via Microsoft Graph: 21 länsvisa GeoPackage-ZIP-filer, 10 677 114 317 byte totalt. Samtliga 21 länsfiler fanns i molnmappen vid kontrollen.
- Detta verifierar endast arkivmetadata (namn, storlek och existens), inte innehållet, NVDB-lager, CRS, schema eller geografisk täckning.
- Ny read-only-inspektör i arbetsbranch `feat/national-nvdb-archive-inventory`: `scripts/inventory_nvdb_county_archives.py`. Den använder ZIP-medlemsmetadata och GDAL `/vsizip/` för att lista GeoPackage-lager och läsa lagerdefinitioner utan att extrahera eller ändra källarkiven.
- Målager: `NVDB_DK_O_111_Vagnummer`; obligatoriska fält: `ELEMENT_ID`, `Europavag`, `Huvudnummer`, `Lankroll`. Rapporten ska markera saknat lager/fält eller läsfel som avvikelse/partial, aldrig som bevis på att en väg saknas.
- Testfil: `tests/test_inventory_nvdb_county_archives.py`. Testerna är tillagda men har ännu inte körts i denna arbetsmiljö. Ingen nationell matchning har körts.
- OneDrive-originalen ska lämnas orörda. Rapporten ska sparas separat i OneDrive working-/inventory-yta. Nationell matchning startar först när kompatibilitetsinventeringen är genomförd och granskad.
- Nästa steg: användaren kör inspektören lokalt mot `C:\\Users\\dahli\\OneDrive\\Skogskoll\\Lastkajen\\Länsfiler NVDB data`; granska JSON-rapportens status per län och därefter besluta om ett gemensamt spatialt index eller direkt flerkällefråga.

## NVDB – direktinspektion av länsarkiv och nästa steg (2026-11-16)

- Den första arkivinventeringen fann 21 ZIP-arkiv (10 677 114 317 byte). `pyogrio.list_layers()` misslyckades i samtliga med `Geometry type is not supported: -2147483648`; detta är inte bevis för skadade arkiv eller saknade vägdata.
- Lokal miljö som användes: Python 3.12.10, Pyogrio 0.13.0, GDAL 3.12.4 via Pyogrio och SQLite 3.49.1. Python-paketet `osgeo` och kommandot `ogrinfo` saknas, men behövs inte för den fungerande metoden.
- Read-only-prober via `pyogrio.read_dataframe(..., sql_dialect="SQLITE")` kunde läsa `gpkg_contents` och `gpkg_geometry_columns` direkt ur Gotlands ZIP-medlem via `/vsizip/`.
- Direkt `pyogrio.read_info(path, layer="NVDB_DK_O_111_Vagnummer")` fungerade i två län:
  - Gotland: 6 203 objekt, EPSG:3006, obligatoriska fält finns.
  - Västerbotten: 26 902 objekt, EPSG:3006, obligatoriska fält finns.
  - Båda rapporterade geometrityp `Unknown`; faktisk geometri ska verifieras separat. Det är inte i sig bevis för att geometrin saknas.
- Branch `fix/nvdb-direct-layer-inventory` har skapats från main commit `acecd548b4da041766381b5ac07d306a1e7fa93b`. Den ersätter lagerlistning med en riktad fråga mot `gpkg_contents` och direktinspektion av vägnummerlagret. Den kontrollerar obligatoriska fält och EPSG:3006, behåller partiell status vid tekniska fel och bevarar originalarkiven.
- Tester har uppdaterats för direktinspektion, Unknown-geometri, saknat lager, saknade fält, fel CRS och tekniska läsfel. CI och faktisk körning mot samtliga 21 län återstår att verifiera.
- Nästa steg: granska PR och CI, låt användaren uppdatera sin lokala branch utan att skriva över ocommittade filer, kör inventeringen mot alla 21 ZIP och analysera rapporten. Nationell matchning är fortfarande inte körd; den ska förbli review-only. Temporal matchning, kandidatlista, score, status och `geographic_match_used` får inte ändras av geografi.


## NVDB – nationell metadata- och geometristickprovskontroll (2026-11-17)

- Användarens read-only-inventering av samtliga 21 länsvisa Lastkajen-arkiv är slutförd: 21/21 har status `compatible`, utan arkivfel. Arkivens sammanlagda storlek är 10 677 114 317 byte (cirka 9,94 GiB).
- Mållager: `NVDB_DK_O_111_Vagnummer`. Metadata visar totalt 456 444 features i de 21 länsarkiven. Obligatoriska attributfält `ELEMENT_ID`, `Europavag`, `Huvudnummer` och `Lankroll` finns enligt den genomförda kompatibilitetsinventeringen.
- Geometristickprov genomfördes read-only med 500 distribuerade features per län, totalt 10 500. Samtliga 21 län rapporterade EPSG:3006, exakt 500 av 500 förväntade stickprovsfeatures, endast `LineString`, 500 giltiga geometrier, 0 null, 0 tomma, 0 ogiltiga och 0 stickprovsfel.
- Geometristickprovsrapport: `OneDrive\\Skogskoll\\Lastkajen\\nvdb-geometry-national-sample-20261116.json`. Inspektionsskript: `OneDrive\\Skogskoll\\Lastkajen\\inspect_nvdb_geometry_national.py`. Körningen rapporterade `completed`, 21 arkiv, 0 fel, `read_only=true` och `source_archives_modified=false`.
- Detta är metadata-/schema-kompatibilitet och ett distribuerat geometristickprov, inte fullständig geometri-validering av samtliga 456 444 features, verifierad vägkilometer-/nätverkstäckning, sömlös länsgränsöverlappning eller bevis på att alla NVDB-produkter/versioner är jämförbara.
- Kommersiell användning, historisk lagring, bearbetning, kundvisning och vidare distribution är fortsatt separata rättighetsfrågor och inte godkända genom denna tekniska kontroll.
- Nästa steg: genomför en avgränsad nationell vägmatchningspilot med representativa positiva, negativa och tvetydiga testfall, mät prestanda och kontrollera länsgränser/täckning. Behåll strikt review-only: geografi får inte ändra temporal matchning, kandidatlista, score, status eller `geographic_match_used`. Kör temporal regression före/efter.


### NVDB – ZIP-baserad vägmatchningspilot (2026-11-17)
- PR #409 och PR #410 är sammanslagna. Windows/GDAL `/vsizip/`-fixen är CI-verifierad (Snapshot storage tests #465 och Police–NVR matching tests #19 enligt användaren).
- Efter uppdatering av lokal `main` kördes `scripts/match_points_to_nvdb_roads.py` mot `nvdb-nearest-road-review-v1.csv` och Norrbottens + Västerbottens Lastkajen ZIP.
- Faktiskt underlag: **8 indata-/utdataposter**. Äldre dokumentation nämnde 9; korrigera den uppgiften, eftersom lokal `Import-Csv` och matcharens rapport båda visar 8 poster.
- Körstatus: `completed`; 2 källor; 0 källinitialiseringsfel; per post `geo_nvdb_sources_queried=2`, `geo_nvdb_sources_failed=0`; samtliga 8 har `completed_with_candidates`.
- Närmaste vägavstånd: 1,01–464,91 m. `geo_nvdb_candidate_count` varierade mellan 1 och 26 (totalt antal deduplicerade kandidater före begränsning till högst 5 returnerade kandidater).
- Temporal-/icke-geografisk regression: användaren jämförde samtliga 39 icke-`geo_*`-fält rad för rad mellan indata och utdata; **0 skillnader**. Detta verifierar att matcharskriptet bevarade indatans övriga fält i utdata, men ersätter inte separat regression av en eventuell senare temporal matchningspipeline.
- Resultatet är fortsatt endast review-only. Ingen nationell produktionskörning eller kundvisning är aktiverad.
- Nästa steg: manuellt granska vägkandidaterna mot karta/ort och kontrollera särskilt den längsta distansen. Därefter bygg ut testunderlaget med manuellt bedömda positiva, negativa och tvetydiga fall och fler län. Mät körtid och kontrollera länsgränser/täckning innan nationell pilot.
- Geografisk evidens får inte påverka temporal kandidatgenerering, kandidatlista, score, status eller `geographic_match_used`. Bevara originalarkiv och historik.



### NVDB – GeoJSON för manuell väggranskning (2026-11-17)
- Nästa steg efter den verifierade tvålänspiloten är manuell kartgranskning av 8 händelsepunkter och närmaste/alternativa vägkandidatlinjer.
- Branch `feat/nvdb-road-review-geojson` lägger till valfri `--geojson-output` i `scripts/match_points_to_nvdb_roads.py`. Den separata WGS84 GeoJSON-filen innehåller händelsepunkter och de valda kandidatvägarnas faktiska geometrier, med egenskaper för radnummer, kandidatordning, närmaste kandidat, vägnummer, roll, avstånd, element-ID och källfil.
- CSV-resultatets befintliga kandidatschema hålls oförändrat; geometri läggs endast i den separata GeoJSON-exporten. Indata ändras inte. Exporten är review-only och innehåller koordinater, så filen ska hanteras som lokal arbetsdata.
- PR #411 är sammanslagen i main (merge commit `29b2cf6b1838236fcbef57fb2ddd0d1ce2969422`). Det riktade testet för EPSG:3006 till WGS84 ingår i den sammanslagna ändringen.
- Lokal två läns körning har därefter verifierats: 8/8 händelser, två källor, noll initialiseringsfel och 43 GeoJSON-features. Händelse 6 har 464,91 m till närmaste kandidat och ska prioriteras i kvalitetsgranskningen. Ingen kandidat får bekräftas automatiskt.
- Ingen ändring i temporal matchning, score, status eller `geographic_match_used`. Ingen ny beständig lagringsplats i repot; därför ingen ändring av `STORAGE_INVENTORY.md`.



## NVDB – nationell valideringsrapport (2026-11-17)

En första fristående, standardbiblioteksbaserad rapportbyggare har lagts till i utvecklingsbranch `feat/nvdb-national-validation-report`:
- `scripts/build_nvdb_validation_report.py` läser matchningsskriptets CSV-utdata och skriver en JSON-kvalitetssammanfattning samt en separat CSV-kö för manuell granskning.
- Alla flaggade poster behålls. Icke-flaggade poster tas dessutom ut med ett deterministiskt stickprov per förekommande `source_file`.
- Rapporten innehåller sökstatusar, källäsningsfel, avståndsfördelning, kandidatantal och urvalsparametrar. Flaggor omfattar icke-standardstatus, långa avstånd och nära alternativa kandidater.
- Testfil: `tests/test_build_nvdb_validation_report.py`.
- Dokumentation: `docs/nvdb-national-validation-report.md`.

Viktiga begränsningar: källfilernas förekomst i kandidatlistor bevisar inte geografisk täckning; rapporten mäter inte precision/recall eller faktisk vägträffsäkerhet utan manuellt facit. Radnummer är endast körningslokal referens. En stabil händelse-ID-kolumn bör anges när sådan finns. Trösklarna är granskningsurval, inte automatiska kvalitetsbesked. Ingen temporal logik, kandidatlista, score/status eller `geographic_match_used` ändras.

**Verifiering återstår:** kör riktade tester och rapportbyggaren lokalt mot den befintliga åttahändelsepiloten. Därefter benchmarka med representativa urval från flera län och kalibrera urvalsreglerna mot manuellt bedömda fall. Nationell drift är inte godkänd eller aktiverad.


## NVDB – nationell valideringsrapport (2026-11-17)

PR #412 är sammanslagen i main: [Add scalable NVDB validation report and review queue](https://github.com/dahlinrobert-lgtm/Skog/pull/412), merge commit `c33ea60f92f94b6b6326851b42a492517a550f12`. GitHub Actions är verifierad: Police–NVR matching and geographic evidence tests #24 och Snapshot storage tests #470 slutfördes med `success`.

Implementation:
- `scripts/build_nvdb_validation_report.py` läser matchnings-CSV och skriver JSON-kvalitetssammanfattning samt separat CSV-kö för manuell granskning.
- Alla flaggade poster behålls; icke-flaggade poster tas med genom deterministiskt stickprov per förekommande källfil.
- Testfil: `tests/test_build_nvdb_validation_report.py` (fem riktade tester), kopplad till Police–NVR-workflowen.
- Dokumentation: `docs/nvdb-national-validation-report.md`.

**Nästa konkreta steg:** kör rapportbyggaren lokalt mot den befintliga åttahändelsepiloten och granska JSON/CSV-resultatet. Därefter skapa ett manuellt bedömt referensurval från flera län, benchmarka körtid/minne och kalibrera urvalsregler. Rapporten mäter inte precision/recall eller faktisk vägträffsäkerhet utan oberoende facit. Källfilernas förekomst bland kandidater bevisar inte geografisk täckning.

Ingen temporal matchningslogik, kandidatlista, score/status eller `geographic_match_used` ändras. Ingen nationell produktionskörning eller kundvisning är godkänd genom PR #412.


## NVDB – nationell egenskapsanalys (2026-11-17)

Användarens inriktning är att prioritera storskalig nationell analys framför manuell rad-för-rad-granskning av den första åttahändelsepiloten. En ny separat feature-extraktor har därför lagts till i branch `feat/nvdb-national-feature-analysis`:
- `scripts/build_nvdb_candidate_features.py` skapar en händelsenivåfil, en kandidatnivåfil och en JSON-sammanfattning från matcharens befintliga CSV.
- Funktioner omfattar närmaste/näst närmaste avstånd, avståndsgap och kvot, kandidatantal, vägnummer, vägroll, element-ID, källproveniens, sökstatus och källfel.
- `tests/test_build_nvdb_candidate_features.py` testar extraktion, trasig JSON och nollavstånd.
- `docs/nvdb-national-feature-analysis.md` beskriver metod och begränsningar.
- Police–NVR-workflowen utökas för att köra de nya testerna.

Detta är beskrivande feature-extraktion, inte en klassificerare eller kvalitetsmärkning. Utan oberoende facit kan klustring och statistik identifiera samvariation men inte bevisa korrekt väg. Kandidatlistans maxgräns begränsar vilka alternativ som går att analysera. Inga temporala fält eller matchningsbeslut ändras.

**Nästa steg:** invänta CI för PR, kör extraktorn mot åttahändelsepiloten för schema-/funktionskontroll och planera därefter benchmarkad nationell matchning mot de 21 länsarkiven. Mät körtid/minne och redovisa partiella källfel separat. Nationell matchning ska fortsatt vara analys/review-only.


## NVDB – nationell egenskapsanalys PR #413 sammanslagen (2026-11-17)

PR #413 [Add national NVDB candidate feature analysis](https://github.com/dahlinrobert-lgtm/Skog/pull/413) är sammanslagen i main. Merge commit: `408b098bbfa405d8cfe58f8e4c40f3e2295a18f8`.

Implementationen innehåller:
- `scripts/build_nvdb_candidate_features.py`: extraherar händelse- och kandidatnivåegenskaper ur matchnings-CSV och skriver två CSV-filer samt JSON-sammanfattning.
- `tests/test_build_nvdb_candidate_features.py`: tre tester för normal extraktion, felaktig kandidat-JSON och nollavstånd.
- `docs/nvdb-national-feature-analysis.md`: körinstruktioner, analysidé och begränsningar.
- Police–NVR-workflowen kör de nya testerna.

Användarens beslutade inriktning är nationell, datadriven analys av återkommande egenskaper – inte manuell rad-för-rad-granskning av åttahändelsepiloten. Extraktorn beskriver bland annat avståndsgap/kvot mellan de två närmaste kandidaterna, vägnummer, vägroll, kandidatantal, element-ID, källproveniens och sökstatus.

**Verifieringsstatus:** PR är bekräftat merged. Workflowresultat för merge commit behöver kontrolleras separat. Ingen nationell matchningskörning eller träffsäkerhetsmätning är ännu verifierad. Nästa steg är att köra extraktorn mot pilotfilen för att verifiera utdataformatet och därefter förbereda en benchmarkad nationell matchningskörning mot de 21 länsarkiven.

Begränsningar: egenskaper och kluster är inte facit; de kan visa samvariation men inte ensamma bevisa rätt olycksväg. Ingen temporal kandidatlista, score, status eller `geographic_match_used` ändras. Ingen automatisk bekräftelse eller kundvisning aktiveras.


## Rovbase – initialt dataintag (2026-11-18)

- Originaluttag mottaget och arkiverat oförändrat i OneDrive `Skogskoll/Rovbase/raw/rovbase_originaluttag_2026-11-18.zip` (65 735 567 byte; SHA-256 finns i datakvalitetsrapporten).
- 15 561 unika poster i fyra artfiler: björn 9 620, lodjur 4 652, varg 855, järv 434.
- Kvalitetsunderlag och skript finns i OneDrive `Skogskoll/Rovbase/quality/`; årsvis fullständighetsfil har 162 art-årsrader med antal och andelar.
- 35 RT90-poster avviker >10 m mot leverantörens SWEREF99-kolumner vid preliminär transformation (EPSG:3021). Avvikelsen är inte klassad som fel.
- 32 poster har dödsorsaken `Skyddsjakt enskilds initiativ`; kräver förtydligande från källägaren.
- Befintliga kommungränser ska återanvändas: Lantmäteriets `kommun-lan-rike_2025.gpkg` i OneDrive (290 kommunpolygoner, EPSG:3006; lager kommun/lan/rike). SCB:s `Kommun_2016.gml`–`Kommun_2026.gml` finns också för historisk jämförelse.
- Geografisk polygonvalidering är ännu inte genomförd eftersom GPKG-filen inte varit tillgänglig i denna körmiljö. Skriptet `validate_rovbase_geography.py` är uppladdat i OneDrive quality/ och har testats för ZIP-inläsning, 15 561 unika ID och koordinattransformationer.
- Rovbase är inte registrerad i `sources.yml`; rättigheter för kommersiell användning, historisk lagring, bearbetning och kundvisning är inte bedömda.

**Nästa konkreta steg:** kör skriptet lokalt mot OneDrive-originalarkivet och befintligt Lantmäteriet-GPKG. Granska kommun-/länsmissar och koordinatavvikelser innan någon normaliserad produkt eller automatiserad insamling byggs.


## Rovbase – första geografiska körningen och korrigerad namnmatchning (2026-11-18)

Den lokala körningen av `validate_rovbase_geography.py` mot det befintliga Lantmäteriet-`kommun-lan-rike_2025.gpkg` slutfördes med **15 561 poster**, 290 kommunpolygoner och 21 länspolygoner. Samtliga 15 561 transformerade källkoordinater och levererade SWEREF99-koordinater träffade exakt en kommunpolygon och exakt en länspolygon. Ingen punkt rapporterades utanför eller i flera kommun-/länspolygoner.

Den första körningen gav 9 396 granskningsrader. Av dessa flaggades 9 379 på kommunnamn och 35 på koordinatskillnad över 10 meter; tre länsnamnsavvikelser rapporterades. Analys av CSV-exempel visade ett systematiskt falskt positivt mönster: Rovbase anger exempelvis `Filipstad`, medan polygonlagret anger `Filipstads kommun`. Den dåvarande normaliseringen tog bort `kommun` men inte genitiv-s. Granskningskön ska därför inte tolkas som 9 396 geografiska fel.

Skriptet i OneDrive `Skogskoll/Rovbase/quality/validate_rovbase_geography.py` har uppdaterats för att godta exakt namnlikhet eller en begränsad genitiv-s-variant. Sex riktade tester passerade (bland annat Filipstad/Filipstads, Köping/Köpings, Västerås/Västerås och negativa kontroller för Krokom/Strömsund). Den korrigerade fullständiga körningen mot GPKG återstår; den första körningens utdata ska bevaras som diagnostik och inte skrivas över.

35 koordinatpar skiljer fortfarande mer än 10 meter mellan oberoende transformation och leverantörens SWEREF99-koordinat. RT90 antas vara EPSG:3021 och behöver bekräftas av Rovbase. Enstaka verkliga kommunavvikelser kan finnas; exempelvis finns en rad med deklarerad kommun Krokom där polygonträffen är Strömsund. Den och de tre länsavvikelserna ska granskas efter den korrigerade körningen.

**Nästa konkreta steg:** kör den uppdaterade skriptversionen till en ny separat outputmapp, exempelvis `geographic-validation-2026-11-18-v2`. Granska därefter kvarvarande kommun-/länsavvikelser och de 35 koordinatskillnaderna. Import/normalisering till `processed/` ska inte påbörjas innan dessa avvikelser och Rovbases koordinatsystem är utredda. Rovbase är fortfarande inte registrerad som operativ källa i `data-platform/config/sources.yml`; teknisk mottagning innebär inte kommersiellt användnings- eller kundvisningsgodkännande.


## Viltdata – förberedelse för Azure Blob smoke test (2026-11-18)

Azure-inventeringen i main visar att Skog redan använder kontot `stskogkolldata`, GitHub Actions OIDC via `azure/login@v2`, secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` och `AZURE_SUBSCRIPTION_ID`, samt `DefaultAzureCredential` och Azure Blob SDK. Befintliga containrar/prefix används separat för Kungjort och polisarkiv.

PR #424 är sammanslagen i main (merge commit `f979e4c675194316a1f91b56ad3c7071c1364397`). Den breda Snapshot storage tests-workflowen #474 passerade 313 tester, inklusive fem nya Viltdata Azure-smoketester. Följande finns nu i main:
- `.github/workflows/viltdata-azure-storage-smoke-test.yml`: manuell workflow, `contents: read`, `id-token: write`, befintlig OIDC-identitet, ingen schedule.
- `scripts/viltdata_azure_storage_smoke_test.py`: syntetisk payload och manifest i avsedd container `viltdata-kill-statistics`, create-only, readback, byteantal, SHA-256 och metadata.
- `tests/test_viltdata_azure_storage_smoke_test.py`: isolerade tester av payload och immutable upload-beteende.
- `docs/viltdata-azure-storage.md`: arkitektur, säkerhetsgränser och nästa steg.

Container `viltdata-kill-statistics` skapades i Azure av den manuella workflowen. Körning [#44401688469](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44401688469) avslutades `completed/success`. OIDC-login, container creation, payload-/manifestupload, readback och artifact upload passerade. Payloaden var syntetisk, 235 bytes; SHA-256 för källpayload och readback matchade: `3e5aaf7b3ce1607252a07b3bf1b7959d0c556f805aff3847666aa29a4a325063`. Artifact ID `14474565285`, 467 bytes, SHA-256 `6a44de686d0a1812ff52a71fccb14411f90e902404c1993fe821b7c5338b7530`, retention till 2026-12-18. Artifacten har laddats ned och rapporten granskats. Inga Viltdata-original skrevs till Azure.

Azure CLI skrev ut `Region: westus2` vid login. Detta är ännu inte verifiering av Storage Account-resursens `location`; stäm av den faktiska regionen i Azure Portal mot tidigare inventeringsuppgift Sweden Central. Praktiskt skriv-/lässtöd är verifierat för den aktuella identiteten, men exakt RBAC-roll och scope är inte inventerade. En lyckad teknisk kontroll ändrar inte källans rättighetsstatus. Ingen schemaläggning eller kundvisning aktiveras.

**Nästa steg:** verifiera Storage Account-resursens region och identitetens RBAC-roll/scope i Azure Portal. Därefter byggs separat snapshot-upload-, audit- och restore-flöde med fullständighetskrav, oförändrade rå-JSON-filer, manifest, create-only-skydd och SHA-256. Ingen schemaläggning eller uppladdning av riktiga Viltdata-snapshots innan rättighetsfrågorna för historisk lagring/kommersiell användning/visning är bedömda. Första kompletta snapshot ska vara en tyst baslinje utan historiska larm.


## AI-projektledare – grundimplementation (2026-11-18)

Användaren har beslutat att bygga en AI-projektledare för hela Skog/Skogskoll. Mandatet är **föreslå och planera; användaren godkänner åtgärder**. Arbetet pågår i branch `feature/ai-project-manager-foundation`; ändringarna ska granskas via PR och inte skrivas direkt till `main`.

Nya dokument:
- `docs/PROJECT_MANAGER_RULES.md` – uppdrag, mandat, evidensregler, prioriteringsmodell och säkerhetsgränser.
- `docs/PROJECT_STATUS.md` – första nulägesbaslinje baserad på GitHub main och dokumenterad evidens 2026-11-18.
- `docs/PROJECT_BACKLOG.md` – prioriterade arbetsområden och länkade befintliga issues.
- `docs/PROJECT_ROADMAP.md` – föreslagna utvecklingsfaser.
- `docs/PROJECT_DECISIONS.md` – uttryckliga beslut om omfattning och mandat.
- `docs/PROJECT_DEPENDENCIES.md` – externa och tekniska blockerare.

Första baslinjen är dokument-/issuebaserad, inte en fullständig kodrevision. Åtta öppna issues identifierades vid GitHub-sökningen; några beskriver redan genomförda delmoment och måste synkas mot aktuell kod/Actions innan de kan stängas. PR-sökningen gav poster vars öppna/stängda status inte kunde klassas säkert, så ingen PR-status har antagits.

**Viktig avgränsning:** Detta är projektledarens styr- och dokumentationsgrund, inte ännu en autonom AI-agent. Ingen modell/API-integration, schemalagd inventering eller automatisk issue-/PR-skrivning är implementerad. Nästa steg är read-only inventering av issues, PR, workflows och dokumentens aktualitet. Därefter kan en veckorapport genereras som utkast. Modellval, API-nyckel/secret, kostnadsram och körfrekvens kräver separat beslut.

Fortsättningsinstruktion:
1. Läs projektledardokumenten och kontrollera att de är förenliga med aktuell main.
2. Bygg read-only GitHub-inventering med tester och minsta behörighet.
3. Lägg inte till schedule eller AI-modell/API innan användaren godkänt kostnad, frekvens och secret-/behörighetsmodell.
4. Uppdatera denna överlämning när PR-status och nästa implementation är verifierade.


## AI-projektledare – agent v1 liveverifierad (2026-11-18)

PR #432 är mergad i `main` (merge commit `9c8be18276396f3c53ff30d0dbe91c57e69a293c`). Agentens kod, tester och manuella workflow finns i huvudgrenen.

- **Manuell livekörning #5:** [GitHub Actions #44413951767](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44413951767), körd på `main` vid commit `9c8be18276396f3c53ff30d0dbe91c57e69a293c`.
- Jobben `tests` och `inventory` avslutades båda med `success`. Steget för read-only inventering och artifact-uppladdningen passerade.
- Artifact `skogskoll-project-manager-report`, ID `14479221503`, innehåller `inventory.json` och `report.md`. Storlek 31 063 byte; SHA-256 från Actions-artifactmetadata: `e8376f26d807a961b801e177f756fb3a4b4018bc46ec7d62299a92514d4cce33`. Retention till 2026-12-02 22:42:32 UTC.
- Rapporten redovisar 6 issues i insamlingsfönstret (5 öppna), 300 PR-poster (5 öppna, 292 mergade), 100 workflows, 50 senaste workflowkörningar och 14 misslyckade/avbrutna körningar. Samtliga nio projektledardokument hittades.
- **Viktig begränsning:** issues och PR hämtas med högst tre sidor vardera och workflowhistoriken omfattar 50 körningar. Rapporten är därför en avgränsad nulägesinventering, inte en fullständig inventering av GitHub-historiken eller alla öppna objekt om fler sidor finns.
- Misslyckade/avbrutna körningar är granskningssignaler, inte automatiskt bevis på källfel. Den tidigare misslyckade agentkörningen #44411646613 finns kvar som historisk signal trots att körning #5 lyckades.
- Agent v1 är deterministisk och read-only. Ingen LLM/API, ingen schedule och inga GitHub-skrivoperationer. Agenten ändrar inte backlogg, issues, PR eller källstatus.

**Nästa steg:** granska inventeringens avgränsningar, förbättra pagination och lägg till jämförelse mot föregående inventering med tydlig historik/proveniens. Separat modell-/kostnads-/databehandlingsbeslut krävs innan LLM eller schedule övervägs.

## AI-projektledare – v2 planerad (2026-11-18)

- PR #434 är mergad i `main`; merge commit `57453875cff3f1e7d5e0597deed1ae2cc0bdb3a7` dokumenterar liveverifierad v1.
- PR #435 är sammanslagen i `main` (merge commit `eb32aebbac949390998a9b2ab5c6901cf905709a`); den fastställde v2-planen.
- v2a implementeras på separat branch `feature/project-manager-agent-v2a-pagination`: GitHub Link-pagination för issues/PR, hård gräns 10 sidor/1 000 poster per lista och täckningsmetadata.
- API-fel ska avbryta inventeringen; trunkerade listor redovisas och får inte användas för frånvarobaserade slutsatser.
- v2b (append-only-baslinjelagring) kräver fortfarande separat beslut. Ingen historisk jämförelse, schedule, LLM/API eller skrivbehörighet införs i v2a.


**Nästa konkreta steg:** v2b-beslutet är mergat i PR #438. Teknisk design för Git-historik finns i [PROJECT_MANAGER_AGENT_V2B_TECHNICAL_DESIGN.md](PROJECT_MANAGER_AGENT_V2B_TECHNICAL_DESIGN.md). Nästa steg är en ren Python-modul och syntetiska tester för manifest, SHA-256, append-only, idempotens och restore. Ingen workflow eller skrivbehörighet införs i detta steg.


## AI-projektledare v2b – beslut fattat, implementation spärrad (2026-11-19)

Användaren har valt separat skyddad Git-historikbranch och indefinite retention (bevara tills vidare utan automatisk gallring). Beslutet gäller målbild och planering, inte aktivering. Inventeringsjobbet ska fortsatt vara read-only. Eventuell `contents: write` ska endast finnas i separat persistence-jobb och begränsas till historikbranchen. Före aktivering krävs syntetiska tester, verifierat branchskydd, verifierad behörighetsisolering, checksumme-/readback-/restore-test samt ett separat uttryckligt godkännande efter granskning. Ingen persistens, skrivbehörighet eller schedule har ännu införts. Se [v2b-beslutsunderlaget](PROJECT_MANAGER_AGENT_V2B_STORAGE_DECISION.md).


## AI-projektledare v2b – säkerhetsgranskning (2026-11-19)

PR #441 är mergad och dess CI-checkar passerade. Därefter genomfördes read-only granskning av GitHub-lagringsskydd. Repository rulesets-endpointen returnerade `[]`. Klassisk branch protection för `main` kunde inte läsas: GitHub-integrationen returnerade HTTP 403 (`Resource not accessible by integration`). Historikbranchen `project-manager-history` finns inte (404), vilket är avsiktligt före aktivering. Nuvarande project-manager-workflow har fortsatt endast `contents: read`, `issues: read`, `pull-requests: read`, `actions: read`; inget persistensjobb eller `contents: write` finns.

**Slutsats:** skyddet av `main` och branchspecifik skrivisolering är inte verifierade. Persistens får inte aktiveras. Administrativ kontroll i GitHub Settings krävs. Se [säkerhetsgranskningen](PROJECT_MANAGER_AGENT_V2B_SECURITY_AUDIT.md). En mindre CI-korrigering läggs också till så att ändringar i `project_manager_history.py` och dess tester triggar testworkflow vid push till main.


## Verifierat skydd för main (2026-11-19)

Repository ruleset `Protect main` är nu verifierat via GitHub Rulesets API, ID `27619735`, `enforcement: active`, target `~DEFAULT_BRANCH` (main), tom bypass-lista och `current_user_can_bypass: never`. Aktiva regler: `pull_request` före merge (0 obligatoriska approvals; inga krav på Code Owners, senaste push eller trådlösning), `deletion` blockerad och `non_fast_forward` blockerad. Tillåtna merge-metoder: merge, squash och rebase. Regeln kräver alltså PR men inte mänskligt godkännande; det är avsiktligt i nuläget. Inventeringsworkflowet har fortsatt endast read-permissions och ingen persistens. Nästa blockerare är separat skydd och verifierad skrivmodell för historikbranchen; inget `contents: write` har lagts till.


## v2b – skrividentitetens säkerhetsdesign (2026-11-19)

Ny design finns i [PROJECT_MANAGER_AGENT_V2B_WRITE_IDENTITY_DESIGN.md](PROJECT_MANAGER_AGENT_V2B_WRITE_IDENTITY_DESIGN.md). Rekommendationen är en separat GitHub App installerad endast på Skog, med endast Contents read/write och obligatorisk Metadata read. Detta är fortfarande repository-scope, inte branch-scope. `Protect main` med PR-krav, tom bypass-lista och blockering av deletion/force-push är verifierat; Appen ska inte ha bypass, Administration eller Pull requests-write. Historikbranchens ruleset ska rikta sig endast mot exakt branch, blockera deletion/force-push och tillåta fast-forward append. Innehållsmässig append-only måste säkras i kod och tester. Ingen App, secret, branch, persistence-workflow eller `contents: write` har skapats/aktiverats. Nästa steg: granska designen och implementera syntetiska tester utan livepersistens.

## v2b – syntetiskt Git-append under CI-verifiering (2026-11-19)

Ny separat branch feature/project-manager-v2b-synthetic-git-append lägger till ett syntetiskt test i tests/test_project_manager_history.py. Testet använder en temporär lokal Git-repository utan remote eller credentials: skapar main, skapar historikbranch, committar en enda syntetisk run-katalog och verifierar att main förblir oförändrad, att committen endast innehåller run-filerna, att identisk dubblett blir no-op och att avvikande byte ger konflikt utan ny commit. Befintligt project-manager-workflow triggas av testfilens ändring och behåller endast read-permissions.

Detta verifierar Git-commitmodellen lokalt, inte GitHub rulesets, App-tokenens faktiska scope eller livepersistens. Ingen historikbranch i GitHub, GitHub App, secret, contents: write, persistence-jobb eller schedule har skapats. Nästa steg är att låta PR-CI köra testen, granska resultatet och därefter vid behov utöka negativa tester. Persistens förblir spärrad tills separata GitHub-säkerhetskontroller och uttryckligt aktiveringsgodkännande är klara.

## v2b – PR #445 syntetiskt Git-test verifierat (2026-11-20)

PR #445 mergades till main med merge-commit e3a3ff72c3867043a4a91e2a24dfd96c534fe9b4. CI-run 44615910647 (Skogskoll AI project manager) avslutades success: tests-jobbet passerade; inventory-jobbet skipped enligt PR-flödet. CI-run 44615910611 (Snapshot storage tests) avslutades success och körde `python -m unittest discover -s tests -v`. Därmed är testsviten grön i PR-CI. Testet använder temporär lokal Git-repository utan remote/credentials. Det verifierar lokal branch-/commitlayout, oförändrad main, idempotens och konflikt vid avvikande innehåll. Det verifierar INTE GitHub rulesets eller App-tokenens faktiska behörighetsgräns. Ingen App, secret, GitHub-historikbranch, contents: write eller persistensworkflow har aktiverats. Nästa steg är att utforma/testa negativt skydd och separat ruleset utan att skapa produktionspersistens.

## v2b – nästa steg: historikbranchens ruleset (2026-11-20)

PR #456 är mergad (merge-commit `4b03cfe6dbde67cd3bbd861d156d0f154d3a4e2d`). GitHub-repositoryinventeringen visar flera separata projekt i samma ägarkonto; Skog är huvudrepot för Skogskoll. README har även verifierats för `alg-grasmyr` (Länsstyrelsens älgdata), `mark` (kommunal mark-/planinformation), `mark_gr-smyr` (separat Gräsmyr-projekt) och `bear-data` (björn-/Rovbase/GBIF-pipeline). Dessa repos ska inte antas dela behörigheter, dataflöden eller releasecykler. Denna v2b-uppgift och dess regler gäller endast `dahlinrobert-lgtm/Skog`.

Read-only ruleset-listning på Skog visar endast aktivt `Protect main` (ID 27619735); inget historikbranch-ruleset finns ännu. Branch protection-detaljendpoint gav 403 för integrationen. Nästa steg är att förbereda och granska ett separat ruleset för exakt `project-manager-history` enligt verifieringsmatrisen i `PROJECT_MANAGER_AGENT_V2B_WRITE_IDENTITY_DESIGN.md`. Ingen branch, App, secret eller write permission har skapats. Livepersistens är fortsatt spärrad.

## Beslut: separat privat historikrepository för v2b (2026-11-20)

Efter avvägning väljs ett separat privat Git-repository för projektledaragentens persistenta historik, i stället för en historikbranch i det publika Skog-repot.

Skäl:
- Skog-repot är publikt. En branch i samma repository ärver både repositoryns synlighet och dess befintliga Git-objekthistorik; att lägga till en ny branch ger inte en fristående/orphan-historik.
- En separat privat repository ger separat synlighet, separat ruleset och en GitHub App-installation vars Contents-write kan begränsas till just historikrepot. Det ger en starkare teknisk gräns än branchregler i Skog.
- Git behåller append-commits, SHA-1 objektidentitet och full historik; indefinite retention blir naturligt så länge repot och dess backup bevaras.

Nackdelar och hantering:
- Ytterligare repository att administrera, övervaka och säkerhetskopiera.
- Historik och inventeringskod blir två separata resurser; persistensjobbet måste verifiera artifact-proveniens och skriva endast till historikrepot.
- Git är inte i sig WORM/immutability: en administratör kan ändra rulesets eller radera repot. Kräv aktivt ruleset, ingen bypass för Appen, deletion/force-push-skydd, extern backup/restore-test och audit av administratörsåtgärder.
- Repositorynamn föreslås `skogskoll-project-manager-history`; skapa som Private. Indefinite retention är ett verksamhetsbeslut, inte en garanti mot kontoförlust eller administrativ radering.

Alternativet branch i Skog avvisas eftersom Skog är publikt och innehåller redan befintlig kod-/dataprojektshistorik. Separat privat repo ger bättre sekretess och credential-isolering. Azure Blob med container-scope-identitet är ett möjligt framtida alternativ om krav på objektlås/WORM eller kostnad/tillväxt gör Git olämpligt, men väljs inte i detta steg.

**Aktiveringsgräns:** Detta är ett arkitekturbeslut, inte tillstånd att skapa repo, App, nyckel, secret eller persistence-workflow. Nästa steg är att skapa det privata tomma historikrepot först efter uttryckligt godkännande av själva repo-skapandet; därefter ruleset och syntetiska tester med separat identitet. Ingen historik skrivs före verifiering och separat godkännande.

## Nästa steg

Förbered separat privat repository `skogskoll-project-manager-history`. Ingen branch i Skog ska skapas. Invända på separat godkännande innan repo skapas; inventeringsworkflow förblir read-only.


## AI-projektledare v2b – privat historikrepo skapat (2026-11-20)

PR #458 är sammanslagen. Arkitekturbeslutet är separat privat Git-repository, inte historikbranch i det publika Skog-repot. Användaren har skapat `dahlinrobert-lgtm/skogskoll-project-manager-history`.

**Verifierat via GitHub API 2026-11-20:**
- Repository-ID `1465873025`, visibility `private`, default branch `main`.
- `README.md`, `docs/HISTORY_FORMAT.md` och `docs/SECURITY_AND_OPERATIONS.md` finns i repot. De två sistnämnda beskriver schema/append-only-regler respektive säkerhets- och driftkrav.
- Repository rulesets-endpointen för det privata repot returnerar `[]`: inget ruleset är konfigurerat.
- Klassisk branch protection för `main` kunde inte läsas av integrationen (HTTP 403 `Resource not accessible by integration`). Detta är okänt, inte bevis på att skydd saknas eller finns.
- Repot innehåller endast bootstrap-dokumentation. Ingen produktionshistorik har skrivits.

**Säkerhetsgräns:** Ingen GitHub App, installation, privat nyckel, Actions-secret, skrivbehörighet eller persistensworkflow har skapats/aktiverats. Inventeringsworkflowet i Skog förblir read-only.

**Nästa konkreta steg:** konfigurera ett aktivt repository ruleset på historikrepots `main` som blockerar deletion och non-fast-forward/force push, utan bypass för framtida automationsidentitet. Verifiera exakt target och effektiv policy via API/UI. Därefter planera backup/restore-test och negativa tester. Först efter dessa kontroller kan separat skrividentitet diskuteras; livepersistens kräver ytterligare uttryckligt godkännande.

De tidigare daterade avsnitten nedan om historikbranch i Skog beskriver historiska designsteg och ska inte användas som aktuell målarkitektur. Det separata privata repot enligt PR #458 ersätter dem.


## AI-projektledare v2b – historikrepots main-ruleset verifierat (2026-11-20)

Användaren har konfigurerat rulesetet `Protect history main` i det privata historikrepot. GitHub Rulesets API verifierar:
- Ruleset ID: `27761134`
- Enforcement: `active`
- Target: exakt `refs/heads/main`
- Regler: `deletion` och `non_fast_forward`
- Bypass actors: tom lista; `current_user_can_bypass: never`

Detta är verifierad ruleset-konfiguration, inte ett utfört negativt push-/delete-test. Klassisk branch-protection endpoint ger fortfarande 403 för integrationen, men repository ruleset-detaljerna är läsbara och bekräftar ovanstående policy.

**Nästa steg:** planera extern backup och ett återställningstest till tom katalog. Därefter syntetiska tester av acceptanslogik och Git-operationer. Ingen App, credential, Actions-secret, skrivbehörighet, persistensworkflow eller produktionshistorik är skapad/aktiverad. Persistens kräver separat uttryckligt godkännande.


## Nationell älgavskjutningskarta per ÄFO – återuppbyggnad 2026-11-21

- Original PR #393 var 448 commits bakom aktuell `main` och byggs därför om separat; den gamla grenen ska inte mergas.
- Korrigerad nationell ÄFO-batch från alg-grasmyr run #43952789564 verifierades med 129/129 AFO, 129 snapshots och 3 237 råa ÄJO-rader. Oberoende kontroll gav noll avvikelser mellan dashboard och råsummor för `ShotTotal`/`AssignedTotal`, samt noll avvikelser mot parentesvärdena i HTML-Summa.
- Alg-grasmyr PR #79 återinför insamlare och dagligt snapshotflöde på aktuell main. En ny full körning från main krävs innan kartan publiceras.
- Skog-kartan använder nationella dashboarden och JaktAdm layer 1, matchar exakt på sammansatt `afo_id`, visar separat nationell ÄFO-statistik och regional ÄJO-pilot, och skiljer noll från saknade värden.
- Rättighetsbedömningen för JaktAdm-lagret är fortfarande villkorad tills exakt metadata kan granskas. Kartan ska ha attribution och ingen rågeometri-nedladdning.


## Projektledardashboard – privat Azure Blob-läsning (2026-11-22)

Projektledargränssnittet utvecklas i det separata privata repot `dahlinrobert-lgtm/skogskoll-project-manager-history`. MSAL-baserad autentisering och läsning av en fast run-scoped snapshot är implementerad och mergad där i PR #37; dess CI passerade. Den publika Pages-skalfilen finns nu i detta repo under `docs/project-manager/`, mergad via PR #472 den 2026-11-21. GitHub Pages build och deploy för merge-commit `dd461eeff66bb77aa1eda7722f624f067ae7954a` slutfördes med success i run `44961792629`. Skalet innehåller endast klient-ID/tenant/offentlig konfiguration; ingen snapshot eller hemlighet publiceras.

Användaren har uppgett att Blob service CORS har konfigurerats för GitHub Pages-origin. Exakta portalvärden och faktisk browser-preflight är ännu inte oberoende verifierade. Publicera inte eller betrakta läsvägen som verifierad förrän PR-granskning/CI passerat och live-test visar: ingen data före inloggning, lyckad Entra-token och Blob-läsning för behörig användare samt nekad anonym/obehörig åtkomst. Den nuvarande klienten läser endast `snapshots/44958916377/dashboard-data.json`; den har ingen latest-snapshot-upptäckt. Schemalagd publicering, kundvisning och historik är fortsatt avstängda.


## Projektledardashboard – korrigerad MSAL CDN-referens (2026-11-22)

- Live-testet i användarens webbläsare visade att MSAL-biblioteket inte laddades; gränssnittet visade därför att inloggningsbiblioteket eller appkonfigurationen saknades.
- Den tidigare HTML-filen pekade på alcdn.msauth.net/browser/2.39.0. Den ersätts med Microsoft Learn-dokumentationens CDN-exempel för MSAL Browser v2.35.0 på Europe North-domänen alcdn.msftauth.net.
- Script-taggen versionslåses och använder Microsofts publicerade SRI-hash för den minifierade 2.35.0-builden samt crossorigin=anonymous.
- Ändringen påverkar inte MSAL v2-API, Entra-konfiguration, Blob-scope, Blob-URL eller RBAC.
- En testkontroll verifierar version, URL, SRI och CORS-attribut. CI och live-webbläsartest återstår efter PR-merge.
- Lokal hosting av MSAL är fortsatt ett alternativ men behövs inte för denna korrigering. Ingen token eller hemlighet läggs i Git.

Nästa steg: verifiera CI, invänta Pages-deploy och testa i webbläsaren att MSAL laddas, Microsoft-inloggningen fungerar och behörig användare kan läsa den privata Blob-snapshoten. Bekräfta separat att anonym/obehörig läsning nekas.


## Projektledardashboard – MSAL CDN-fix sammanslagen och CI verifierad (2026-11-22)

- PR #474 är sammanslagen i Skog main. Merge commit: 46eaeb19a88579ee3450bc09b68b76805c1af9ec.
- PR #39 är sammanslagen i det privata history-repot. Merge commit: 5fb467d852189bca85515303506c5437f4500ecd.
- Skog JavaScript-kontroll passerade i Actions run 44962834896; hela Snapshot storage tests passerade i run 44962834889.
- History-repots Project manager tests passerade i run 44962844181; Synthetic append-only tests passerade i run 44962844143.
- Verifierat i båda repornas main att dashboardens HTML använder MSAL Browser v2.35.0 på alcdn.msftauth.net med SRI och crossorigin=anonymous.
- CI verifierar kod/tester och metadata. Den bevisar inte att GitHub Pages-deployen är klar eller att MSAL kan ladda i den aktuella webbläsaren.

**Nästa konkreta steg:** verifiera Pages-deploy för Skog main och testa därefter den publicerade projektledarsidan i privat webbläsarsession: MSAL ska laddas, Entra-inloggningen ska lyckas och den behöriga användaren ska kunna läsa den privata Blob-snapshoten. Testa separat att anonym/obehörig läsning nekas. Ändra inte Azure RBAC eller slå på schemalagd publicering som del av detta test.


## Projektledardashboard – separat lista för workflow-avvikelser (2026-11-22)

History-repots PR #40 är sammanslagen (merge commit `d65618c107b5dbfe61f8e7f8598418e6e74ebe42`). Dashboarden har nu en egen sektion `Workflow-körningar att följa upp` som listar körningar med `status=completed` och `conclusion` annat än `success`, med direktlänk till respektive GitHub Actions-körning. Sammanräkningen benämns `Avvikande senaste körningar` eftersom listan även kan innehålla avbrutna eller andra icke-success-avslut, inte bara tekniska fel.

**Begränsning:** Insamlaren hämtar fortfarande endast de 20 senaste workflow-körningarna per aktivt repository. Ett äldre fel kan därför falla ur översikten när fler körningar tillkommer. Dashboarden visar en ögonblicksbild från Azure Blob; den uppdateras inte automatiskt och är inte en fullständig eller realtidsbaserad körhistorik. GitHub-mejlen är fortsatt en separat och snabb notifieringskanal.

Skog Pages-kopian under `docs/project-manager/` ska hållas synkroniserad med det privata history-repots `dashboard/`-filer. Den här uppdateringen kopierar den granskade UI-ändringen; autentisering, Blob-URL, RBAC och publiceringsflöde ändras inte.

**Nästa steg:** verifiera GitHub Pages build/deploy och öppna dashboarden igen. Kontrollera att den nya sektionen visar avvikande körningar och att länkarna leder till rätt Actions-run. Därefter kan insamlaren utökas med en separat, tidsavgränsad fellista så att fel inte försvinner bara för att fler än 20 senare körningar tillkommer.


## Projektledardashboard – prioritering av schemalagda körningar (2026-11-22)

History-repots PR #41 är sammanslagen (commit `043f42bd168f9756fda3f4b6e79226a5a8194189`). Insamlaren bevarar nu workflow-ID, workflow-sökväg, trigger-event och faktisk starttid. Dashboarden har separata sektioner för pågående schemalagda körningar och schemalagda fel utan senare lyckad körning, samt återhämtade fel där en senare lyckad körning av samma workflow finns i det insamlade urvalet. Återhämtade fel visas separat och räknas inte som olösta avvikelser.

Jämförelsen är begränsad till de 20 senaste körningarna per repository. Ett fel kan därför felklassificeras som olöst om den senare lyckade körningen fallit utanför urvalet. GitHub-mejlen är fortsatt snabb separat notifiering.

**Geografisk testnivå:** GitHub Actions run-metadata ger inte i sig en tillförlitlig standardiserad uppgift om körningens geografiska omfattning. Dashboarden visar körningens display title/workflow-sökväg som ledtråd, men ska inte gissa liten geografi eller nationell omfattning. Nästa utvecklingssteg är en verifierad metadata-/workflowkatalog som kopplar utvalda workflows till testnivå (lokal/regional/nationell), avsedd uppskalningsnivå och om körningen är ett pilot-/förtest eller produktionsflöde.

Skog Pages-kopian under `docs/project-manager/` synkroniseras med history-repots granskade dashboardfiler. Ingen workflow-schedule, Azure-behörighet, insamlingsfrekvens eller publiceringsfrekvens har ändrats.


### Projektledardashboard – geografisk testnivå (2026-11-22)

PR #477 innehåller dashboardsektioner för pågående/olösta schemalagda körningar och återhämtade fel. Dubblering av schemalagda fel i den generella fellistan har tagits bort och felaktiga bokstavliga \\n-sekvenser i HTML har korrigerats. History-repots PR #42 lägger till en explicit katalog som mappar exakta workflow-sökvägar till granskad geografisk nivå och utvecklingsfas; oregistrerade workflows får värdet unknown. Katalogen innehåller verifierade poster för Gräsmyr, Norrbotten och nationell insamling. PR #42 är ännu inte verifierad/mergad; efter merge ska collector-data och dashboard synkroniseras och testas tillsammans.

Ingen schedule, insamlingsfrekvens, geografi, Azure-behörighet eller kundpublicering har ändrats.


### Projektledaragent – inventory #3 publicerad till Azure (2026-11-22)

- Read-only inventory [#3](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45002255351) kördes manuellt från `main` på commit `fc1c91d3204e0add22b5ef1bdcc446c83802a7fe`; status success, 3/3 aktiva projekt, 0 fel. Python-tester och dashboard-JavaScript-syntaxkontroll passerade i samma körning.
- Artifact `project-manager-inventory-45002255351` (6 548 byte) hämtades från GitHub Actions och inspekterades. Inventeringen innehåller exakt tre aktiva projekt: Skog, alg-grasmyr och project-manager-history. Workflow-run-data annoteras från `data/workflow_metadata.json`; oregistrerade workflow-sökvägar får `unknown`.
- Azure-publicering [#2](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45002466042) verifierades i jobbloggen: provenienskontroll, validering, Azure OIDC-inloggning och upload/read-back för både `snapshots/45002255351/dashboard-data.json` och `snapshots/45002255351/manifest.json` lyckades. Båda filerna jämfördes byte-för-byte efter Azure read-back. Publiceringen är run-scoped och append-only; äldre snapshot `44958916377` är orörd.
- En separat branch `feat/project-manager-snapshot-45002255351` uppdaterar den fasta Blob-referensen i `docs/project-manager/auth-config.js` till snapshot `45002255351`. Detta ska inte mergas/deployas innan Blob CORS för exakt GitHub Pages-origin är verifierad och riktig MSAL-inloggning samt Blob-läsning har testats.
- Kvarvarande aktiveringsgrindar: verifiera/configurera Blob-service CORS för `https://dahlinrobert-lgtm.github.io` med minsta nödvändiga metoder/headers; granska PR för snapshotreferensen; efter CORS-godkännande deploya statiskt skal och testa autentiserad läsning, anonym nekad åtkomst, saknad blob, gammal/partiell snapshot och nätverksfel. Ingen schemaläggning, publikering till kund eller automatisk latest-pekare aktiveras.


### Projektledardashboard – verifierad Azure-läsning och återstående säkerhetskontroll (2026-11-22)

- Efter merge av PR #478 och GitHub Pages deployment [#45002654191](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45002654191) har användaren bekräftat i webbläsaren att Microsoft-inloggning fungerar och att dashboarden hämtar den privata Azure Blob-snapshoten `45002255351`. Skärmen visar 3/3 projekt, 15 öppna poster, 0 olösta avvikelser och 56 lyckade körningar i urvalet. Detta verifierar den autentiserade läsvägen i den aktuella sessionen.
- Negativ åtkomstkontroll är ännu inte genomförd: utloggad/anonym åtkomst till dashboard och direkt Blob utan token ska nekas. Detta ska testas separat; fungerande inloggning bevisar inte i sig att alla obehöriga vägar är stängda.
- Azure CORS-regeln har enligt användarens bekräftelse uppdaterats med GitHub Pages-origin och begränsade metoder/headers. Den faktiska webbläsarläsningen fungerar nu. Spara inga token eller hemligheter i dokumentationen.
- Dashboardens roadmap uppdateras i en separat PR: privat hosting flyttas från planerat till verifierad; kvarstående anonym/obehörig nekad åtkomst visas som återstående; schemalagd insamling förblir planerad; run-scoped append-only-snapshot, manifest, SHA-256 och read-back är verifierade medan retention/restore-test återstår.
- Den synliga bokstavliga `\\n` mellan HTML-sektioner tas bort. Ingen auth-konfiguration, Azure RBAC, CORS, insamlingsfrekvens eller publiceringsfrekvens ändras i denna PR.


### Slutlig verifiering av projektledarens privata Azure-läsning (2026-11-22)

Denna notering ersätter tidigare punkter ovan som anger att anonym åtkomstkontroll, CORS eller snapshotkopplingen återstår.

- **Autentiserad läsning:** användaren har verifierat i webbläsaren att Microsoft-inloggning lyckas och att dashboarden läser privat Azure Blob-snapshot `45002255351`. Dashboarden visade 3/3 projekt och innehåll från det privata historikrepot.
- **Utloggad vy:** efter Microsoft-utloggning visade GitHub Pages `Inte inloggad`, enbart knappen `Logga in` och texten att ingen projektdata hämtas före autentisering. Ingen privat projektdata visades.
- **Direkt anonym Blob-åtkomst:** användaren öppnade den exakta URL:en för `snapshots/45002255351/dashboard-data.json` utan token. Azure svarade med `PublicAccessNotPermitted` och meddelandet `Public access is not permitted on this storage account.` Därmed är anonym direktläsning av snapshoten nekad på lagringskontonivå.
- **CORS:** användaren konfigurerade Blob service-regeln för GitHub Pages-origin med endast `GET`, `HEAD`, `OPTIONS` och nödvändiga headers. Den efterföljande autentiserade webbläsarläsningen fungerade.
- **Bedömning:** autentiserad webbläsarläsning, utloggad UI och anonym direkt Blob-åtkomst är manuellt verifierade. Detta verifierar den avsedda läsvägen och att publik Blob-åtkomst är avstängd. Det ersätter inte en fullständig penetrationstestning eller separat kontroll av alla möjliga identitets-/RBAC-scenarier.
- **Driftstatus:** dashboarden är publicerad och fungerar med den fasta run-scoped snapshoten. Automatisk schemalagd inventory/publicering, retention och återställning är fortfarande separata planerade arbetssteg. Ingen kundpublicering eller kundåtkomst är aktiverad.


### Skogskoll – kundwebbens arkitekturgranskning (2026-11-22)

- Användaren har valt att Skogskoll ska vara den enda kundprodukten; Skog är den bakomliggande interna dataplattformen. Skogs interna Gräsmyr-, analys- och pilotvyer ska inte ingå i kundnavigationen.
- Granskningen finns i [SKOGSKOLL_WEB_ARCHITECTURE.md](SKOGSKOLL_WEB_ARCHITECTURE.md). Den bygger på aktuell `main` och inventerar publiceringsstruktur, kundprototyp, befintliga domänmoduler, schema/RLS och källstatus.
- Verifierat problem: GitHub Pages-roten `docs/index.html` är en Gräsmyr-/Nordmaling-orienterad intern analysvy; kundprototypen ligger i `skogskoll/index.html` och dess huvudnavigation länkar tillbaka till interna Skog-sidor. Skogskoll-sidan är en monolitisk prototyp med lokal lagring och syntetisk matchning, inte en produktionsansluten kundapp.
- Befintliga worker-/domänmoduler, tester och Supabase/PostGIS-schema ska bevaras och hållas separerade från publika frontend-assets. Ingestion, service-role-nycklar och källspecifik hämtning får inte flyttas till webbläsaren.
- Källstatusrapporten anger noll källor uttryckligen godkända för kundvisning vid senaste rapporterade registerkontroll. Kundwebben ska därför stödja rättighetsstyrd publicering per exakt produkt/lager; teknisk åtkomst räcker inte.
- En separat dokumentationsbranch `docs/skogskoll-web-architecture-review` har skapats för granskningen. Nästa kodsteg enligt dokumentet: isolera kundnavigationen, lägga grund för gemensamt designsystem och testa relativa länkar utan att ändra befintlig datalogik eller interna Skog-sidor.
- Inga produktionskopplingar, datakällor, aviseringar eller kundvisningar har aktiverats i detta arbete.

## Skogskoll – dag-för-dag-flödet som produktens USP (2026-11-22)

Användaren har bekräftat att snapshot- och dag-för-dag-visningen i ett sammanhängande flöde är Skogskolls främsta särskiljande värde. Kundupplevelsen ska därför utgå från ett kronologiskt förändringsflöde byggt av daterade snapshots; karta, bevakningar och historik ska vara kopplade till samma tidsmässiga sammanhang.

- Startsidan ska vara **Flöde**, inte en generell statistiköversikt.
- Flödet ska skilja mellan tillkommet, ändrat och eventuellt försvunnet, men försvunnet får endast visas när två kompletta och jämförbara snapshots ger tillräcklig evidens.
- Varje händelse ska visa källans händelsedatum, publiceringsdatum och Skogskolls första upptäckt separat.
- Dagval och jämförelse ska kunna spåras till snapshot, källa, körnings-ID, status, täckning och kontrollsumma när relevant.
- Kartan ska synkroniseras med vald dag/händelse. Historiken ska visa samma objekts utveckling över flera snapshots.
- Syntetiska testposter får aldrig visas som verkliga kundhändelser. Ingen riktig feed är ansluten i första UI-steget.
- Källstatusrapporten som granskades 2026-11-18 anger noll källor uttryckligen godkända för kundvisning; status måste uppdateras och bedömas per exakt lager innan publicering.

Första UI-implementationen ligger i branch `feat/skogskoll-daily-change-feed-shell`: kundnavigation, primär flödesyta, dagväljare med tydlig frånvaro av anslutna snapshots, kartplaceholder utan länk till intern Skog-karta samt riktade UI-regressionstester. Backend, riktiga snapshots, källvisning och aviseringar aktiveras inte i detta steg.


## Skogskoll change-feed – kontrakt implementerat i utvecklingsbranch (2026-11-22)

- PR #483 är mergad till `main`: kundskalet har snapshotbaserat dag-för-dag-flöde och ren kundnavigation. Det betyder inte att verkliga snapshots eller kundhändelser är anslutna.
- Ny branch `feat/skogskoll-change-feed-contract` innehåller ett första fristående kontrakt och ren domänfunktion: `docs/SKOGSKOLL_CHANGE_FEED_CONTRACT.md`, `skogskoll/src/change-feed-contract.mjs` och `skogskoll/tests/change-feed-contract.test.mjs`.
- Jämförelse kräver kompletta snapshots med samma source, product, layer, coverage_key, schema_version och identity_version samt distinkta snapshot-/run-ID och strikt senare captured_at.
- Första kompletta baslinjen är tyst. Efter baslinje skapas endast first_seen/changed när kundvisningsstatus är approved och rights_evidence_ref finns. Oförändrad hash skapar ingen händelse.
- Frånvaro i aktuell snapshot skapar aldrig borttagningshändelse. Okänd/partiell/failed status och saknad rättighet stänger grinden.
- Funktionen är ren och skriver inte till databas, anropar inte API, aktiverar inte ingestion eller aviseringar. Den befintliga ingestionen är fortsatt Skogsstyrelsen-specifik.
- Testerna är tillagda i den befintliga Node-testkatalogen; de behöver verifieras av GitHub Actions innan kontraktet betraktas som CI-verifierat.
- Källstatusrapporten var senast genererad 2026-11-18 och angav inga källor uttryckligen godkända för kundvisning i den sammanfattande bedömningen. Rättighetsgrinden är därför avsiktligt stängd tills en exakt källa/produkt/lagerpost och evidens godkänts.

**Nästa steg:** verifiera PR-CI och granska kontraktet mot befintliga snapshotmanifest och databasens historikfält. Därefter kan ett separat API-/persistensförslag tas fram; ändra inte databasschema eller koppla verklig kundfeed innan den granskningen och rättighetsbedömningen är klar.


## Skogskoll change-feed-kontrakt – merge verifierad (2026-11-22 14:44 CET)

**Korrigering av föregående statusnotering:** PR #484 är nu verifierat mergad. GitHub REST visar `state=closed`, `merged=true`, `merged_at=2026-11-22T13:44:18Z` och merge commit `8f44a442e3e0eafb8055b03769e3d2877b05f725`. Användarens skärmbild bekräftar också GitHubs Merged-status.

- Kontraktet finns nu på `main`: `docs/SKOGSKOLL_CHANGE_FEED_CONTRACT.md`.
- Domänkärna och tester finns på `main`: `skogskoll/src/change-feed-contract.mjs`, `skogskoll/tests/change-feed-contract.test.mjs`.
- CI för kund-UI och hela Node-testsviten passerade i [run #45028806338](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45028806338).
- Befintlig source probe och relaterade ingestion-/SQL-kontroller passerade i [run #45028806343](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45028806343).
- Testworkflowens path-filter omfattar nu `skogskoll/src/**`, `skogskoll/tests/**` och kontraktsdokumentationen vid pull requests samt push till main.
- Ingen databas, kund-API, riktig kundfeed, ingestion eller avisering aktiverades.

**Nästa steg:** inventera befintliga snapshotmanifest och historikfält mot kontraktet. Identifiera vad som redan finns och vad som saknas innan någon databas-/API-mappning föreslås. Källstatusrapporten från 2026-11-18 anger fortfarande noll uttryckligen godkända kundvisningskällor; rättighetsgrinden förblir stängd.


## Skogskoll snapshot- och historikinventering (2026-11-22)

PR #486 är mergad (merge commit `31300a91b29f323a4f2ea677942de79594259a21`). En kod- och filbaserad inventering har genomförts och dokumenterats i [SKOGSKOLL_SNAPSHOT_INVENTORY.md](SKOGSKOLL_SNAPSHOT_INVENTORY.md).

Huvudfynd:
- Befintlig Skogskoll-DB har `source_observations` (current state), append-only `source_observation_history`, `poll_runs`, `scan_sessions` och `scan_seen_ids`. Atomisk sidcommit och strikt fullständighetskontroll finns i migrations 002–003. Finish av scan inaktiverar inte poster som saknas.
- Observationens identitet/hash och första baseline/efterföljande inserted/changed är redan modellerade, men worker/adaptern är källspecifik för Skogsstyrelsens avverkningsanmälningar.
- DB saknar uttryckliga snapshot-/produkt-/lager-/coverage-/schema-/identity-/rights-envelope-fält och history rows refererar poll_run_id, inte snapshot_id.
- Repot innehåller flera filbaserade format: 380 spårade planerade-avverknings-snapshots, 377 utförda-avverkningsarkiv, 22 samrådssnapshots, 36 diariefiler och Trafikverkets lager-manifest i pilotkatalogen. Dessa är separata format och scope; filantal avser GitHub-trädet, inte privata molnarkiv.
- Deltafältet `removed` används i arkivrekonstruktion och får inte mappas direkt till kundhändelse.
- Källstatusrapporten från 2026-11-18 anger noll källor uttryckligen godkända för kundvisning.

**Nästa steg:** bygg och testa en ren adapter-mappning för Skogsstyrelsens nuvarande `poll_runs` + `scan_sessions` + observationshistorik till snapshot-envelope. Kräv verifierad komplett scan, stabilt coverage key och rättighetsevidens. Ingen migration, livefeed eller kundvisning innan adapterkontraktet är granskat och testat.

## Skogsstyrelsen – månatlig källkontroll (2026-11-22)
- Ny PR-branch `feat/skogsstyrelsen-monthly-source-audit` etablerar `.github/workflows/skogsstyrelsen-monthly-source-audit.yml` och `docs/SKOGSSTYRELSEN_CASE_CHANGE_MONITORING.md`.
- Månatligt workflow: första dagen i månaden kl. 07:17 UTC. Det kör tester, hämtar fullständiga Samråd point/line/polygon inom befintligt Gräsmyr-pilotscope, tar snapshot av utförda avverkningar inom samma scope och kör read-only-proben för planerade avverkningsanmälningar.
- Viktig avgränsning: planerade avverkningsanmälningar har i denna första version endast en begränsad probe (högst tre sidor), inte en fullständig månadssnapshot. Befintlig probe är schemalagd var sjätte timme. Nationell täckning är inte etablerad.
- Samråd har redan ett separat dagligt pilotflöde. Månadskontrollen är en extra avstämning, inte ersättning för daglig insamling.
- Månatlig kontroll får inte tolka saknade ID som borttagning/avbokning/utförd åtgärd. Jämför endast samma källa/lager/scope och bevara originaldata.
- Nästa steg efter PR: verifiera workflow manuellt och kontrollera samtliga steg/artifact/commits; därefter granska metadata för edit tracking och bygg full paginerad snapshot för planerade anmälningar om kapacitet och fält stöder det. Skala inte nationellt innan pilotens fullständighet är verifierad.

## Skogsstyrelsen monthly audit – publiceringsfel och korrigering (2026-11-22)

- Första manuella run #4: https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45031069869
- Alla tester och tre insamlingssteg lyckades: Samråd point/line/polygon, completed-harvest snapshot och planned-harvest read-only probe. Probe-rapporten laddades upp som artifact.
- Publiceringssteget skapade lokalt fyra ändrade filer (bl.a. Samråd snapshot `samrad_20261122T140801Z.json.gz` och utförd-avverkning snapshot `completed_20261122T140801Z.geojson.gz`) men push till main blockerades fem gånger av GH013 eftersom main kräver PR. Dessa snapshotfiler publicerades alltså inte till main.
- Korrigerings-PR skapas på branch `fix/skogsstyrelsen-snapshot-pull-request`: ersätt direktpush med `peter-evans/create-pull-request@v7`, automation branch `automation/skogsstyrelsen-monthly-source-audit`, och rättigheten `pull-requests: write`. Snapshot-PR ska granskas och mergas manuellt; ingen auto-merge.
- **Nästa steg:** merge korrigerings-PR, kör månadsaudit manuellt igen, verifiera att snapshot-PR skapas och granska innehåll/manifest innan den mergas.


## Skogsstyrelsen monthly audit – PR-publicering mergead (2026-11-22)

- Korrigerings-PR #489 är mergad till main: https://github.com/dahlinrobert-lgtm/Skog/pull/489
- Merge commit: `4c62e11b58c213e715bd9c4d939d514626cc2359`.
- PR-kontroll run #5 (45031856059) passerade testerna. Eftersom det var en `pull_request`-körning hoppades samtliga källinsamlingar och snapshot-PR-steget av enligt workflowvillkoren. Den verifierar alltså workflowets testgrind, inte publicering eller källinsamling.
- Nästa steg: kör workflow_dispatch manuellt från main och verifiera att Samråd, utförda avverkningar och planned-harvest probe körs samt att en separat snapshot-PR skapas. Granska snapshot-PR:n före merge.


## Skogsstyrelsen monthly audit – första lyckade publiceringskörningen (2026-11-22)

- Manuell `workflow_dispatch` run #6 lyckades: https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45033322810
- Alla jobb/steg passerade, inklusive tester, Samrådinsamling, completed-harvest snapshot, planned-harvest probe, skapande av snapshot-PR och artifact-uppladdning.
- Automatiska data-PR:n [#491](https://github.com/dahlinrobert-lgtm/Skog/pull/491) mergades 2026-11-22 kl. 14:38:33 UTC (merge commit `e83b9d3059f91099497ad65d66dd35015d0c4cec`). Snapshotfilerna samt `data/samrad_latest.json` och `data/completed_latest.json` finns nu beständigt i `main`. Den separata `data/samrad_latest_manifest.json` ingick inte i PR #491 (filen saknades i PR:ens basref och fanns inte bland de fyra ändrade filerna); månadskontrollens publiceringslista behöver därför omfatta manifestet separat.
- Samråd, Gräsmyr-pilotens 10 km cirkulära scope: points 0; lines 20 hämtade i envelope, 11 kvar efter exakt cirkelfilter; areas 14 hämtade i envelope, 12 kvar efter exakt cirkelfilter. Status success för samtliga lager. Snapshot: `data/samrad_snapshots/samrad_20261122T143240Z.json.gz` (401 155 byte); scope hash `9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a`.
- Utförda avverkningar: 1 631 objekt i aktuell fullständig kontroll inom 10 km-scope. Föregående latest fanns (`baseline=false`), så jämförelsen gjordes mot föregående snapshot; 0 nya, 0 saknade och 0 geometriändrade ID:n. Arkivfilen `completed_20261122T143240Z.geojson.gz` är en delta på 479 byte med 0 tillagda/uppdaterade/borttagna objekt; detta betyder oförändrat läge, inte att lagret är tomt. Full komprimerad motsvarighet uppskattades till 6 217 406 byte.
- Planerade avverkningsanmälningar: read-only-probe lyckades men är uttryckligen inte fullständig. Källan rapporterade 132 594 poster; proben läste 300 poster (3 sidor), capped=true, complete_scan=false, 300/132 594 = 0,2262 % av rapporterat totalantal. Artifactens äldre `bounded_sample_coverage` på 0,0754 % avser bara första sidan (100 poster), inte alla tre sidor; mätfältet korrigeras i [PR #887](https://github.com/dahlinrobert-lgtm/Skog/pull/887). Den får inte användas som fullständig historik eller larmunderlag.
- Probe-artifact: `skogsstyrelsen-monthly-source-audit-45033322810`, artifact ID 14758965735, SHA-256 `c7a63d038d180ace683e90f086b790857b63f9adfe293cf93506805516c987de`.
- **Verifieringsstatus:** den PR-baserade publiceringsvägen är verifierad och snapshotinnehållet från run #6 är beständigt i `main` efter merge av PR #491. Planerade avverkningsanmälningar är fortfarande endast en begränsad probe.
- Rättighetsgrinden för kundvisning påverkas inte. Ingen kundfeed eller larmfunktion aktiveras av denna körning.


**Nästa konkreta steg:** bygg och verifiera en fullständig, paginerad och auditerbar snapshotlösning för planerade avverkningsanmälningar. Nuvarande 300-radersprobe är inte komplett.


## Statuskorrigering efter merge av PR #491 och #492 (2026-11-22)

- PR #491 är mergad till `main` med merge commit `e83b9d3059f91099497ad65d66dd35015d0c4cec`; snapshots/latest-filerna från run #6 är beständiga.
- Dokumentations-PR #492 är mergad till `main` med merge commit `950df85b3f6ded7b586b346815a80547e76cd348`.
- Run #6 verifierar insamling, snapshotgenerering, PR-publicering och artifact-uppladdning för Samråd och utförda avverkningar i Gräsmyr 10 km-piloten.
- Planerade avverkningsanmälningar är fortsatt endast en bounded probe: 300 av cirka 132 594 poster. Fullständig paginering, historik och ändringsspårning återstår.
- Nästa konkreta tekniska steg är att undersöka ArcGIS metadata/edit tracking och implementera/testa fullständig paginering för planerade avverkningsanmälningar. Ingen kundvisning eller kundavisering aktiveras.


## Status efter merge av Samråd- och Life2Taiga-publiceringsfixar (2026-11-22)

- PR #494 (Samråd) mergades till `main` med merge commit `740a481436004537c277b5bdc91e004ab4f6627f`.
- PR #495 (Life2Taiga) mergades till `main` med merge commit `88bd4bad06496340d3aec1f3f6ebab83d37049a1`.
- Efter merge körde Samråd-workflowet på push till main och lyckades: [run 45037391885](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45037391885). Tester, insamling av point/line/polygon, event-bundle och PR-publicering passerade.
- Efter merge körde Life2Taiga-workflowet på push till main och lyckades: [run 45037447855](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45037447855). Collector-test, hämtning, GeoJSON-validering och PR-publicering passerade.
- Dessa körningar skapade granskningsbara data-PR:er: [Samråd #496](https://github.com/dahlinrobert-lgtm/Skog/pull/496) och [Life2Taiga #497](https://github.com/dahlinrobert-lgtm/Skog/pull/497). Båda är öppna och ska granskas manuellt; ingen automatisk merge används.
- Viktig avgränsning: körningarna efter merge utlöstes av push till `main`, inte av cron. Schemalagd drift är därför ännu inte bekräftad efter korrigeringen. Nästa kontroll ska verifiera en faktisk schemalagd körning och att den skapar/uppdaterar respektive data-PR.
- Ingen kundvisning eller kommersiell rättighet följer av att data hämtas och publiceras i granskningsbara PR:er.

**Nästa konkreta steg:** granska PR #496 och #497:s filinnehåll, manifest, täckning och datadiff innan merge. Därefter invänta/utvärdera nästa cron-körning för båda flödena. Separat kvarstår fullständig paginering och historik för planerade avverkningsanmälningar.


## Statuskorrigering efter merge av data-PR #496 och #497 (2026-11-22)

- Samråd snapshot-PR #496 är mergad till `main` kl. 15:20:45 UTC, merge commit `f442d6a24832a347319bd7c70fa08e331b2a0674`.
- Life2Taiga data-PR #497 är mergad till `main` kl. 15:21:08 UTC, merge commit `467322df3f1c591717e58b0f650717471d2b80cc`.
- Därmed är båda datauppsättningarnas aktuella PR-baserade publicering genomförd till `main`, efter manuell granskning/merge.
- Efterföljande körningar #45037391885 (Samråd) och #45037447855 (Life2Taiga) var push-utlösta av workflow-fixarnas merge och skapade PR #496/#497. De är inte bevis på senare cron-körning.
- PR #498 dokumenterar publiceringsfixarna och är fortfarande öppen; dess kund-UI-test passerade.
- **Nästa steg:** verifiera nästa verkliga schemalagda körning för Samråd och Life2Taiga. Granska därefter resultat, manifest, täckning och PR-diff. Fullständig planerad-avverkning-paginering är fortsatt separat kvarstående arbete.


## Statuskorrigering efter merge av PR #498 (2026-11-22)

- Dokumentations-PR [#498](https://github.com/dahlinrobert-lgtm/Skog/pull/498) är mergad till `main` kl. 15:26:24 UTC med merge commit `21cfa30af358588eb6889d27f78b4e8bffc1fa9a`.
- Kundgränssnittstesterna passerade efter merge: [run 45038321932](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45038321932).
- Samråd-data-PR #496 och Life2Taiga-data-PR #497 är båda mergade. Deras snapshot-/datasetinnehåll finns beständigt i `main`.
- Samråd- och Life2Taiga-workflowfixarna (#494/#495) har verifierats med push-utlösta körningar som skapade data-PR:erna #496/#497. Det finns ännu ingen senare cron-utlöst lyckad körning efter dessa ändringar i den kontrollerade Actions-historiken.
- Nästa steg är att granska kommande schemalagda körningar och kontrollera att de skapar eller uppdaterar PR #496/#497-flödena utan direktpush. Därefter fortsätter arbetet med fullständig paginering av planerade avverkningsanmälningar.


## Gräsmyr – snapshot reconcilerad och publicerad via PR #502 (2026-11-22)

- Ersättnings-PR [#502](https://github.com/dahlinrobert-lgtm/Skog/pull/502) mergades 2026-11-22 kl. 15:50:22 UTC. Merge commit: `62a4d0d471409ae4af544128bc1dcef6bf30ae94`.
- Ursprunglig data-PR #485 stängdes utan merge efter att den visat sig ligga efter aktuell `main`. PR #502 byggdes från då aktuell `main` och förde över Gräsmyr-pilotens snapshot utan att skriva över senare Samråd-data eller senare data för genomförda avverkningar.
- Planerade avverkningsanmälningar: lyckad körning 2026-11-22 13:20:19 UTC, status `ok`, 165 objekt och 165 unika ID:n inom Gräsmyr 10 km-scope. Snapshot `data/snapshots/20261122T132019Z.json`; `initial_run=false`, befintlig baseline `20261121T155530Z.json`, 165 objekt före och efter, inga tillagda/uppdaterade/borttagna objekt i denna jämförelse.
- Change analysis skapad 2026-11-22 13:44:18 UTC: 381 planerade snapshots lästa, 0 oläsbara; 1 631 genomförda geometrier laddade. Analysens kategorier är evidens-/uppföljningsklassningar, inte bevis för att en viss planerad avverkning har genomförts.
- Sammanfogat `data/harvest_event_bundle.json` och `docs/data/harvest_event_bundle.json`: 188 observationer, 188 händelser, 188 evidensposter, 11 relationer och 165 kedjor. Gräsmyrs planerade avverkningskörning (165 poster) och aktuell Samrådskörning från main (23 poster) finns kvar som separata källkörningar. Båda bundle-filerna har samma innehåll.
- Ny daterad arkivfil för genomförda avverkningar `data/snapshots/completed_20261122T132033Z.geojson.gz` lades till. Befintlig `data/completed_latest.json` och senare genomförda-avverkningsdata från main behölls oförändrade.
- PR #502 omfattade nio filer. Efter merge verifierades att main pekar på merge committen och att ovanstående snapshot-/manifestdata finns på main. JSON-parsning och unika ID:n kontrollerades före PR. Ingen separat CI-körning/check-run utlöstes för denna data-only PR; gzip-arkivets innehåll har inte verifierats separat.
- PR-baserad publicering och databevarande är verifierade för denna körning. Detta etablerar inte nationell täckning, fullständig paginering av planerade anmälningar eller kommersiell rätt/kundvisning.

**Nästa konkreta steg:** fortsätt enligt prioriteringen att undersöka ArcGIS metadata/edit tracking och bygg fullständig, paginerad och auditerbar insamling av planerade avverkningsanmälningar. Verifiera sidantal, totalantal, stabila ID:n, fullständighetsmanifest och minst två jämförbara kompletta körningar innan frånvaro används som förändringssignal. Bevaka samtidigt nästa faktiska cron-körningar och deras data-PR:er. Ingen kundfeed eller kundavisering aktiveras.


## Komplett pagineringsflöde för planerade avverkningsanmälningar – kod mergad (2026-11-22)

- PR [#504](https://github.com/dahlinrobert-lgtm/Skog/pull/504) mergades 2026-11-22 kl. 16:02:26 UTC, merge commit `f75f5ac0832c4823da18fe88de1f516b5d7774f5`.
- Nya filer: `scripts/snapshot_harvest_notifications_pilot.py`, `tests/test_snapshot_harvest_notifications_pilot.py` och `.github/workflows/skogsstyrelsen-complete-harvest-pilot.yml`.
- Flödet är separat från befintlig sex­timmarsprobe och körs manuellt via `workflow_dispatch`. Scope är Gräsmyr 10 km (center 19.66455, 63.74646). Det är inte nationell insamling.
- Insamlingsmetod: ArcGIS `returnIdsOnly` inventerar alla ID:n för scopet; varje ID hämtas därefter via object-ID-batcher. Antal och ID-inventering kontrolleras före och efter uttaget. Batchar med transfer-limit, saknade/duplicerade ID:n eller källförändring under körningen avbryter hela körningen. Fel skriver inte latest-manifest och rör inte tidigare snapshots.
- Godkända PR-checkar: riktat workflow [run 45040997464](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45040997464) och bred snapshot storage-testsvit [run 45040997430](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45040997430). Den riktade PR-checken hoppade avsiktligt över själva insamlingen och data-PR-publiceringen; endast skyddstesterna kördes. En första körning #45040980543 misslyckades eftersom workflowet checkade ut main i stället för PR-grenen; checkout korrigerades och omkörningen passerade.
- Efter merge startade push-utlösta körningar för Gräsmyr monitoring [45041585086](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45041585086) och snapshot storage tests [45041585043](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45041585043). De är inte den manuella kompletta insamlingen och inte cron-verifiering.
- **Operativ verifiering återstår:** starta `.github/workflows/skogsstyrelsen-complete-harvest-pilot.yml` manuellt på `main` med `workflow_dispatch`. Kontrollera fullständig ID-inventering, count_before/count_after, ID-inventory stability, feature_count, snapshot SHA-256 och att data-PR skapas. Inga frånvarosignaler eller larm förrän minst två kompletta, jämförbara körningar finns.
- Ingen kundfeed, kundavisering eller rättighetsstatus ändras. Teknisk fullständighet inom pilotscopet är inte nationell täckning eller kommersiellt godkännande.

**Nästa konkreta steg:** kör workflowet manuellt efter att push-utlösta main-kontroller är klara. Granska den skapade data-PR:n och manifestet. Kör sedan en andra komplett körning vid senare tidpunkt med samma scope och jämför antal, ID:n och SHA-256. Först därefter bedöms om frånvaro kan bli en säker förändringssignal.


## Första kompletta Gräsmyr-hämtningen arkiverad på main (2026-11-22)

- Efter korrigeringen i PR [#506](https://github.com/dahlinrobert-lgtm/Skog/pull/506) lyckades manuell workflow-körning [#5 / run 45042577564](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45042577564). Alla steg passerade: skyddstester, komplett ArcGIS-hämtning, artifact-uppladdning och data-PR-publicering.
- Data-PR [#507](https://github.com/dahlinrobert-lgtm/Skog/pull/507) mergades 2026-11-22 16:15:13 UTC. Merge commit: `565a1134ac973bcf963e5269681792bb726a4054`; main verifierades på samma SHA.
- Arkiverade filer: `data/skogsstyrelsen/harvest_notifications/grasmyr/latest.json` och `data/skogsstyrelsen/harvest_notifications/grasmyr/snapshots/grasmyr_10km_20261122T161347Z.geojson.gz`.
- Manifest: fångad 2026-11-22 16:13:47 UTC; scope Gräsmyr 10 km, center 19.66455, 63.74646; OBJECTID; returnIdsOnly + object-ID-batcher om 200; count före/efter 165/165; ID count 165; feature count 165; unika ID 165; stabil inventering true; complete_scan true. Okomprimerad storlek 303 866 byte. SHA-256 för okomprimerad GeoJSON: `21df361fbef8b0151e7a01e06d2377fe1f5cb42a1d5265217c1e7b7ea3d6bbee`.
- Workflow-run skapade ett artifact (92 642 byte, artifact digest `sha256:c7f8f75d1847fd7a18d8059ccf86d0fb56aee45c8fe212614e11e32c120994d7`).
- Den tidigare körningen #3 misslyckades efter lyckad hämtning p.g.a. felaktigt tokenuttryck. PR #506 korrigerade autentisering och flyttade artifact-uppladdningen före PR-publicering. Körning #5 bekräftar att den korrigerade kedjan fungerar.
- Detta är första kompletta arkiverade observationen för scopet. En andra komplett körning vid senare tidpunkt krävs för att mäta förändringar. Ingen frånvaro får ännu klassas som borttagning och inga larm/kunddatabas-skrivningar sker.
- Ingen nationell täckning har verifierats. Kommersiella rättigheter och kundvisning ändras inte av den tekniska arkiveringen.

**Nästa konkreta steg:** kör samma manuella workflow igen vid nästa lämpliga kontrolltillfälle. Jämför ID-inventering, antal, objektinnehåll och manifest. Om källan är komplett och jämförbar, dokumentera differenser utan att ännu skapa kundlarm. Behåll sex­timmarsproben som separat monitor.


## Gräsmyr analys prestanda – strömmad arkivhantering (2026-11-22)

- PR [#509](https://github.com/dahlinrobert-lgtm/Skog/pull/509) mergades till main i commit `adac73f7d960330aa4a00f9612e99823b4fa8979`.
- Bakgrunden var att Gräsmyr monitoring-run [45041585086](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45041585086) hade stått länge i steget `Analyze planned and completed changes`. Vid kontroll 16:30 UTC var den fortfarande markerad in_progress; loggar kunde inte hämtas via GitHub-loggendpointen.
- Inventering av arkivfiler på main visade 379 genomförda-avverkning-arkiv under `data/snapshots/completed_*.geojson.gz`, cirka 194,8 MB komprimerat. 38 var större kontrollpunkter och 341 små deltaarkiv.
- `completed_snapshot_store.py` har nu `iter_completed_archive_transitions`, som strömmar giltiga arkivtillstånd och lämnar vidare endast tillagda/ändrade objekt från deltaarkiv. Fulla kontrollpunkter jämförs med föregående jämförbara tillstånd. `read_latest_completed_archive` återskapar endast senaste giltiga tillstånd för aktuell analys.
- `analyze_changes.py` använder dessa funktioner i stället för att materialisera samtliga historiska fullständiga tillstånd två gånger. Första arkivet förblir baslinje. Saknad/ogiltig delta-bas och ändrat scope får inte bli borttagningar eller förändringshändelser. Arkivparens räknare och scope-diagnostik behålls.
- Tester passerade på PR-grenen: [completed evidence transitions #45044134864](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45044134864), [completed snapshot tests #45044134796](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45044134796), [full snapshot storage tests #45044134896](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45044134896), [geometric union #45044134822](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45044134822) och [monthly source audit checks #45044134806](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45044134806).
- Workflowet `.github/workflows/completed-snapshot-store-tests.yml` har avgränsats till relevanta tester och installerar projektets beroenden före testning.

**Operativ verifiering återstår:** main-push startade en ny Gräsmyr monitoring-run [45044260811](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45044260811), som vid dokumentationstillfället stod i pending på grund av den tidigare körningen med samma concurrency-grupp. Följ den nya körningen och verifiera att analyssteget avslutas och att data-PR skapas. Jämför faktisk körtid med den tidigare körningen. Därefter körs den andra kompletta Gräsmyr 10 km-snapshoten separat. Ingen kundavisering eller frånvaroklassning aktiveras före jämförbara kompletta observationer.


## Projektstyrning mot slutmålet – uppdatering 2026-11-22

Slutmålet är en driftsäker och kommersiellt hållbar Skogskoll-tjänst för privata skogsägare: registrera fastighet/bevakningsområde, upptäcka och verifiera relevanta skogshändelser, matcha dem geografiskt, visa spårbar historik och – först efter godkända datakällor och verifierad baslinje – skicka valbara aviseringar.

Arbetet styrs nu i fyra parallella men begränsade huvudspår:
1. Tillförlitlig kärnbevakning av avverkningsanmälningar, samråd och utförda avverkningar.
2. Gemensamt snapshot-/historikflöde med fullständighetsgrindar, manifest, proveniens och återställning.
3. Produktionsverifiering av Skogskolls databas, autentisering, RLS, PostGIS och serverbaserad ingestion i separat testmiljö.
4. Källspecifika rättighetsbesked för lagring, bearbetning, kommersiell användning och kundvisning.

Projektets roadmap och backlogg är styrande planeringsunderlag; en merge eller lyckad teknisk körning innebär inte automatiskt produktions- eller kundberedskap. Se `PROJECT_ROADMAP.md`, `PROJECT_BACKLOG.md` och `PROJECT_STATUS.md`.

Senast verifierad Gräsmyr-status 2026-11-22: PR [#514](https://github.com/dahlinrobert-lgtm/Skog/pull/514) rättade arkivrekonstruktionen så att `base_snapshot` följs explicit i stället för att anta föregående filnamn. PR:n mergades i `2ee3159902e70b6dc8c92598d852178d620a6ee5`; riktade arkiv-/evidenstester, full testsvit och audit passerade. Main-monitor-run [#45048859162](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45048859162) avslutades `success` efter 30m22s och samtliga steg passerade, inklusive `Analyze planned and completed changes` och data-PR-publicering. Efter körningen lästes 383 planerade snapshots utan oläsbara filer; 165 aktuella planerade objekt och 1 631 genomförda objekt analyserades. Planerade ID:n jämfördes mellan observationerna 16:42 och 17:20 UTC: exakt samma 165 ID:n återfanns. Analysrapporten rekonstruerade 381 genomförda arkiv, varav 370 jämförbara övergångar, 10 övergångar hoppades över på grund av saknat/ändrat query scope och 702 unika `new_completed_detection_overlap`-händelser återfanns. PR [#515](https://github.com/dahlinrobert-lgtm/Skog/pull/515) granskades och mergades 2026-11-22 i `db4aca33642812ee69a6bff5cf7083b50f320de6`.

Detta verifierar att den korrigerade arkivkedjan når fram till den senaste kompletta observationen och återger historiska evidensövergångar som tidigare saknades. De 702 händelserna är satellitbaserade överlappskandidater för manuell granskning, inte bevis för utförd avverkning. Äldre övergångar med saknat/ändrat scope är fortsatt exkluderade (10 st); inga frånvaroslutsatser får dras från dem. Planerade ID:n matchar exakt, men separat ID-/manifestjämförelse av samtliga genomförda polygoner återstår innan hela 10 km-piloten godkänns. Ingen kundavisering eller frånvaroklassning aktiveras.


## Gräsmyr – jämförelse av genomförda polygoner efter PR #516 (2026-11-22)

Efter PR [#516](https://github.com/dahlinrobert-lgtm/Skog/pull/516) gjordes en separat read-only-jämförelse av `data/completed_latest.json` på föregående monitor-commit `2ee3159902e70b6dc8c92598d852178d620a6ee5` och aktuell `main` efter data-PR #515.

- Observationer: 2026-11-22 16:42:36.002386 UTC respektive 17:21:11.807095 UTC.
- Query-scope SHA-256 var identisk i båda: `35078c26165a03b506f0cd0c7c32ed8dca9beab6ddc10413447d01b47a17bbca` (Gräsmyr, 10 km).
- Båda filerna hade `count=1631` och exakt 1 631 poster i `features_by_id`.
- Jämförelse av samtliga ID:n: 0 tillagda och 0 saknade.
- Jämförelse av samtliga `geometry_sha256`: 0 ändrade geometrier.
- Jämförelse av samtliga objektproperties: 0 ändrade attribut.
- Båda observationerna hade `baseline=false`; detta är en jämförelse mellan två icke-baslinjeobservationer.

**Slutsats:** Den genomförda polygonmängden var exakt oförändrad mellan dessa två observationer, både avseende ID, geometrihash och attribut, inom identiskt query scope. Detta kompletterar den tidigare jämförelsen av planerade ID:n. Det är inte en oberoende SHA-256-kontroll av varje historisk gzip-fil och ska inte beskrivas som en fullständig kontroll av samtliga 381 arkivfiler.

**Kvarstående arkivundantag:** De 10 äldre övergångarna från 2026-10-24 har fortsatt saknat tillräcklig scope-proveniens. Analysrapporten anger att scope saknas i båda ändar för de första nio paren och saknas i den äldre änden för det tionde. De förblir exkluderade från evidensjämförelser. De får inte repareras genom antagande, och de får inte skapa borttagnings- eller förändringshändelser. Bevara originalarkiven och utred endast om oberoende historisk scope-evidens kan hittas.

**Drift:** Monitor-run [#45048859162](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45048859162) var push-utlöst (inte cron) och avslutades success. Workflowet `.github/workflows/monitor.yml` har cron `17 5 * * *` (05:17 UTC dagligen). Nästa schemalagda körning ska verifieras separat; en push-utlöst körning bevisar inte schemalagd drift.

Ingen kundavisering, frånvaroklassning eller ändring av källrättigheter följer av denna kontroll.


## Skogskoll Operations Center – daglig projektinventering (2026-11-22)

Den första automatiserade projektledarkontrollen är implementerad i det separata privata repot `dahlinrobert-lgtm/skogskoll-project-manager-history` genom PR [#43](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/43), mergad 2026-11-22 i commit `30052942d061c32fb41615328af60895b0384823`.

- Workflow: `.github/workflows/project-manager-inventory.yml` i det privata historikrepot.
- Måltid: varje dag 07:00 Europe/Stockholm.
- GitHub cron körs i UTC och triggar 05:00 samt 06:00 UTC; `scripts/check_local_schedule.py` tillåter endast den trigger som motsvarar 07 lokal tid. Enhetstester täcker UTC+1, UTC+2 och den trigger som ska hoppas över.
- Inventeringen fortsätter använda `PROJECTS_READ_TOKEN` som read-only mot registrerade källrepon.
- Ett centralt driftärende skapas/uppdateras i det privata historikrepot vid fel. Samma öppna ärende återanvänds; senare komplett lyckad inventering dokumenterar återhämtning och stänger ärendet.
- Körningsunderlag laddas upp som artifact med 14 dagars retention. Ingen partiell körning får behandlas som komplett.
- Workflowets `GITHUB_TOKEN` har `issues: write` i det privata historikrepot; inga skrivbehörigheter till Skog eller andra inventerade källrepon har lagts till.

**Verifiering:** PR-CI för [#43](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/43) passerade både `unit-tests` och `synthetic-append-only`. Merge är verifierad. Den första faktiska schemalagda körningen har ännu inte inträffat/verifierats; kontrollera den 2026-11-23 kl. 07:00 svensk tid innan funktionen klassas som operativt verifierad.

Uppföljande PR [#44](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/44) är också mergad. Den inkluderar misslyckad artifact-uppladdning i samma centrala driftlarm och korrigerar README/driftdokumentationens status efter merge.

Uppföljande PR [#45](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/45) är mergad. Projektregistret valideras nu fail-closed före API-anrop: icke-objekt, saknade fält, dubbletter och okända lifecycle-värden stoppar inventeringen i stället för att kunna ge en falskt komplett täckningsbild. Kandidatprojekt är fortsatt exkluderade. PR-CI:s Python-tester och synthetic-append-only-kontroller passerade.

Uppföljande PR [#46](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/46) är mergad. Artefaktsteget använder nu `if-no-files-found: error`, så en utebliven inventeringsfil registreras som fel och hamnar i samma centrala driftärende i stället för att tyst ignoreras. PR-CI:s `unit-tests` och `synthetic-append-only` passerade.

PR [#47](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/47) är mergad. Dashboardens KPI för olösta avvikelser räknar nu även olösta schemalagda fel. Återhämtade fel visas separat och räknas inte som olösta; pågående schemalagda körningar visas i egen prioriterad sektion. PR-CI passerade.

Nästa steg: verifiera första schemalagda inventering, artifact, tidsgrind och central issue-hantering. Ingen Azure-publicering, historikpersistens eller kundavisering aktiveras av denna implementation.

## Nationell insamling – övergripande projektmål (beslut 2026-11-22)

**Mål:** För varje relevant och registrerad datakälla ska Skog utreda, bygga och verifiera en insamling med nationell geografisk täckning där källan erbjuder sådan täckning och där tekniska villkor och rättigheter medger det. Gräsmyr är en pilotgeografi för kvalitetssäkring, inte slutlig geografisk målbild.

Nationell täckning ska redovisas separat per källa och produkt/lager. Katalogposter, nationella kartvyer, metadata-prober eller lyckade regionala piloter räknas inte som nationell insamling.

Gemensamma acceptanskriterier per källa/lager:
- dokumenterad källomfattning, geografi, objekt-/tidsomfång och eventuella exkluderingar,
- komplett paginering eller annan verifierad uttagsmetod, stabila ID:n och avstämning av antal/täckning,
- manifest med källa, produkt/lager, körnings-ID, tidpunkt, status, scope, antal och SHA-256 där relevant,
- fail-closed publicering: partial/failed körning får inte ersätta senaste kompletta observation eller skapa borttagningsslutsatser,
- återkommande körningar och minst två kompletta, jämförbara observationer innan förändringsklassning,
- separat bedömning av teknisk åtkomst, lagring, bearbetning, kommersiell användning och kundvisning.

**Senaste verifierade framsteg:** Skogsstyrelsens planerade avverkningsanmälningar har en komplett read-only Gräsmyr 10 km-snapshot från 2026-11-22. 165/165 ID:n och geometrier stämdes av, ID-inventeringen var stabil under körningen, complete_scan=true, och snapshoten arkiverades genom PR #524 (mergad). Detta är endast en verifierad pilotobservation – inte nationell täckning och ännu inte två observationer för förändringsanalys.

**Nästa steg:** genomföra en andra komplett jämförbar Gräsmyr-observation; därefter designa nationell insamling med hänsyn till källans maximala uttagsmängd, begränsningar, paginering, belastning och lagringsvolym. Samråd ska verifieras separat för punkt-, linje- och polygonlager. Ingen kundvisning eller avisering följer av teknisk insamling.

## 2026-11-23 – PM-022 adaptersteg och metadatarevision

PR [#531](https://github.com/dahlinrobert-lgtm/Skog/pull/531) är mergad; sex adaptertester samt PR-kontrollerna customer UI tests och source probe passerade. PR [#532](https://github.com/dahlinrobert-lgtm/Skog/pull/532) uppdaterade denna överlämning och är mergad.

Metadatarevision mot `data-platform/config/sources.yml`, `skogskoll/src/supabase-adapters.mjs`, `skogskoll/src/observation-core.mjs` och `skogskoll/src/scan-worker-core.mjs` visar: källregistret har source_id/provider/access_method/connector/cadence/geography och villkorad rights-status, men saknar explicita snapshotfält för product, layer, coverage_key, schema_version och identity_version. Worker-adaptern pekar på Skogsstyrelsens ArcGIS MapServer layer 0, frågar `where=1=1`, hämtar hela attribut/geometri i EPSG:4326 och använder OBJECTID (med GeoJSON id-varianter) som stabil source_id. `normalizeFeature` hash:ar kanoniserade properties + geometry; mottaget datum `Inkomdatum` är inte verifierat publicerings-/ändringsdatum. Detta är kodverifierade observationer, men de versionsstyrda metadataidentiteterna är ännu inte beslutade. `coverage_key` bör inte hårdkodas som "Sweden" enbart från källregistrets geography; den behöver representera den faktiska query/scope-semantiken. Nästa steg: definiera explicit, versionsstyrd metadata för denna exakta workerkonfiguration och tester för att ändringar i endpoint/lager/query/schema/identitet ger ny jämförelsebas.

## Produktutvecklingsprincip – iterativ kundupplevelse

Skogskolls webb/app ska kunna itereras ofta utan att dataplattformen behöver ändras. UI/navigation/designsystem hålls frikopplade från worker, DB och rättighetslogik via stabila kontrakt och klientgräns. Bygg små vertikala, reversibla steg; prototypa med syntetiska data; testa centrala uppgifter, responsivitet och tillgänglighet; använd manuell UX-feedback utöver CI. Webb först och eventuell PWA/native app efter verifierat behov. Detaljerade regler finns i `PROJECT_MANAGER_RULES.md` avsnitt 4B och PM-021 i `PROJECT_BACKLOG.md`.


PR [#531](https://github.com/dahlinrobert-lgtm/Skog/pull/531) är mergad till `main` (merge commit `3db38bd8198eefc8c57d572e39663fe4963c362a`). Den rena adaptern `skogskoll/src/snapshot-envelope-adapter.mjs` mappar befintliga `poll_runs` + `scan_sessions` till change-feed-kontraktets snapshot-envelope. PR #535 är mergad (merge commit `429c15a000bdbe22f80275b2e55c042c82b30400`) och dess customer UI-test passerade. Jämförbarhetsnyckeln omfattar source, product, endpoint, layer, query definition, coverage, schema och identity version. Metadata måste vara explicit; saknad metadata kan inte ge complete. `customer_visibility` defaultar till `not_assessed`. Ingen DB-migration, ingestion, kundfeed eller avisering har aktiverats.
PR [#534](https://github.com/dahlinrobert-lgtm/Skog/pull/534) är mergad (merge commit `65f3ba9deea95e7ae781926ee807a7a605455a8e`) och `Skogskoll customer UI tests` passerade. Designagentens mandat och granskningsprocess är dokumenterade i `docs/SKOGSKOLL_DESIGN_AGENT.md` och `PROJECT_MANAGER_RULES.md` avsnitt 4C. Agenten är fortfarande en dokumenterad arbetsroll, inte en autonom tekniskt driftsatt agent.

**PM-022 status efter PR #538:** metadata är nu kopplad till worker/store-flödet och migration 005 är mergad i `main`. `runScanBatch` hämtar och fail-closed-validerar metadata före scan-start; metadataidentiteten sparas med run-/scan-sessionen och jämförs vid återupptagning. Terminala körningar mappas till det oföränderliga `snapshot_envelopes`-registret. Fullständighetsräkning och `captured_at` kontrolleras även av registrerings-RPC:n. CI för PR #538 passerade: 85/85 UI-tester, read-only probe 300/300 unika ID:n i en begränsad sample och migration 005/SQL-smoketest i disponibel PostgreSQL/PostGIS. Live Supabase-migration och liveanrop av metadatafunktionen mot ArcGIS är inte verifierade.

## 2026-11-23 – Designagent för iterativ produktutveckling

PM-028 har lagts till som styrningsuppgift. En separat designagent föreslås som produktdesigner/UX-granskare för Skogskolls webb och mobil webb, med eventuell PWA/native app först efter verifierat behov. Uppdrag, arbetsmodell, granskningsformat och mandatgränser finns i `PROJECT_MANAGER_RULES.md` avsnitt 4C. Agenten är i detta skede en dokumenterad arbetsroll/instruktionsspecifikation, inte en tekniskt driftsatt autonom agent. Den ska föreslå och granska; mänskliga användartester och projektledarens godkännande kvarstår.

**Nästa steg:** använd designagentens granskningsmodell i PM-021:s första konkreta UI-iteration. Välj en avgränsad vy eller användaruppgift, dokumentera nuläge och testuppgift, ta fram designförslag och granska innan implementation. Håll UI-iterationer separata från PM-022:s snapshotmetadata-/jämförbarhetsarbete.


## 2026-11-23 – Designagent för iterativ produktutveckling

PM-028 har lagts till som styrningsuppgift. En separat designagent föreslås som produktdesigner/UX-granskare för Skogskolls webb och mobil webb, med eventuell PWA/native app först efter verifierat behov. Uppdrag, arbetsmodell, granskningsformat och mandatgränser finns i `PROJECT_MANAGER_RULES.md` avsnitt 4C. Agenten är i detta skede en dokumenterad arbetsroll/instruktionsspecifikation, inte en tekniskt driftsatt autonom agent. Den ska föreslå och granska; mänskliga användartester och projektledarens godkännande kvarstår.

**Nästa steg:** använd designagentens granskningsmodell i PM-021:s första konkreta UI-iteration. Välj en avgränsad vy eller användaruppgift, dokumentera nuläge och testuppgift, ta fram designförslag och granska innan implementation. Håll UI-iterationer separata från PM-022:s snapshotmetadata-/jämförbarhetsarbete.


## 2026-11-22 – Metadataidentitet från Skogskoll ArcGIS-worker

En separat implementation på branchen `feat/skogskoll-arcgis-snapshot-metadata` lägger till `source.getSnapshotMetadata()` i den befintliga ArcGIS-källadaptern.

- Produkt-ID är explicit konfigurerat som `harvest_notifications`; endpoint och MapServer/FeatureServer-lagernummer härleds från den faktiska adapterkonfigurationen.
- Query-definitionen beskriver samma ofiltrerade feature-query som `getPage`: `where=1=1`, alla attribut, geometri, EPSG:4326, GeoJSON och sortering på det metadatahämtade OID-fältet. Paginering (`resultOffset`/`resultRecordCount`) exkluderas eftersom den inte ändrar den logiska mängden.
- `coverage_key=unfiltered-layer-query-v1` betyder endast att queryn saknar attribut-/geografiskt filter. Det är **inte** ett påstående om nationell täckning eller fullständighet.
- `schema_version` är SHA-256 över kanoniserad ArcGIS-fältmetadata, geometri-typ/dimensioner och spatialreferensinformation.
- `identity_version` identifierar det metadatahämtade ArcGIS OID-fältet och konverteringen till strängbaserat GeoJSON feature-id. Den påstår inte att OID är permanent stabilt över tid.
- `customer_visibility` är fortsatt `not_assessed`; `rights_evidence_ref` är null. Metadatafunktionen skapar inga rättigheter.

Metadatafunktionen var först fristående i PR #537 och kopplades därefter in i worker/store-flödet genom PR #538. PR #538:s implementation och migration 005 är mergade. Liveanrop av `getSnapshotMetadata()` mot ArcGIS metadata är fortfarande inte verifierat; metadataidentiteterna testades med mockad metadata. Den begränsade read-only-proben är inte ett fullständighetsbevis.

## 2026-11-23 – PM-022 worker-/snapshotregisterintegration (PR #538 mergad)

PR #537 är mergad i main (merge commit 8ad923d9d4f5b2ef3b4e995c0b9aa15035e8256a). Nästa integrationssteg finns på branchen feat/skogskoll-worker-snapshot-envelope-integration:

- runScanBatch hämtar och validerar metadata från samma ArcGIS-source-adapter innan scan startar. Ofullständig metadata stoppar körningen före databasallokering.
- Metadata skrivs vid scan-start till både poll_runs.diagnostics.snapshot_metadata och scan_sessions.diagnostics.snapshot_metadata. Den följer den ursprungliga scan-sessionen, inte varje workflowförsök.
- Återupptagning jämför kanoniserad metadata mot den sparade identiteten. Ändrad endpoint/query/schema/identitet gör att den gamla sessionen failas och en ny startas; redan committade observationer och historikrader bevaras.
- Migration 005 skapar det worker-only, append-only snapshot_envelopes-registret och RPC:n skogskoll_register_snapshot. Endast terminala scan-/run-poster kan registreras. En komplett envelope kräver fortfarande full count/offset/seen-ID-avstämning.
- Efter lyckad eller fatal avslutad scan läser store tillbaka run/session, mappar via mapWorkerScanToSnapshotEnvelope och registrerar envelope idempotent. En separat pending-RPC hittar terminala sessioner där registrering saknas; nästa workerstart försöker registrera dem igen efter ett transient registreringsfel. Saknad metadata ger inget snapshot; felaktig envelope stoppar registreringen.
- Kundvisning är fortsatt not_assessed, rättighetsevidens null. Ingen alert, kundfeed, schemalagd ingestion eller live-databasändring aktiveras av PR:n.

**Slutlig verifiering på PR-head 72c02f9c9ca293426335ee819f7e4e7584cf4e54:** customer UI-tests passerade 85/85 (run 45079711302); source probe passerade (run 45079711280) med 300/300 unika ID:n, 0 dubbletter och 0 saknade ID:n av källans rapporterade 132 589 (complete_scan=false). Databastesterna passerade (run 45079711277): migration 005 applicerades i disponibel PostgreSQL/PostGIS och både PostGIS-matchning samt transaktionellt ingestion-/snapshot-smoketest passerade med rollback, inklusive kontroll av captured_at mot persistad sluttid. Source-proben anropar inte getSnapshotMetadata mot live metadata; metadatafunktionen testas med mockad ArcGIS-metadata. Ingen live Supabase-anslutning eller produktionsmigration har gjorts. Källstatusrapporten ändras inte eftersom rättighets-/kundvisningsstatus är oförändrad.

**Verifiering på PR-head 7a7531de245d6ec87d4cb7f0e1d0ff530322fc33:** customer UI-tests passerade 85/85 ([run 45079498457](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45079498457)); source probe passerade ([run 45079498474](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45079498474)) med 300/300 unika ID:n, 0 dubbletter och 0 saknade ID:n av källans rapporterade 132 589. Proben var avsiktligt begränsad (complete_scan=false). Databastesterna passerade ([run 45079498504](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45079498504)): migration 005 applicerades i disponibel PostgreSQL/PostGIS och både PostGIS-matchning samt transaktionellt ingestion-/snapshot-smoketest passerade med rollback. Source-proben anropar inte den nya getSnapshotMetadata-funktionen mot live metadata; den funktionen testas med mockad ArcGIS-metadata. Ingen live Supabase-anslutning eller produktionsmigration har gjorts. Källstatusrapporten ändras inte eftersom rättighets-/kundvisningsstatus är oförändrad.

**Historiskt nästa steg – ersatt:** verifieringen i disponibla Supabase-testmiljön har genomförts och utökats med migration 006 och privilegiekontroller enligt avsnittet nedan. Återstående steg är en kontrollerad worker smoke-test i `skogskoll-test`, efter att nödvändiga GitHub Actions-secrets och en manuell, strikt avgränsad körväg har etablerats. Livehämtning av ArcGIS-lagermetadata read-only ska ingå som första kontroll. Produktionsmigration, schemalagd ingestion, full nationell scan, kundfeed och avisering kräver separata beslut och godkännanden.


## 2026-11-23 – Supabase-test behörighetsrevision och migration 006

En separat Supabase-testinstans `skogskoll-test` har skapats av användaren i region West EU (Ireland), Free/Nano. Användaren rapporterar att `schema.sql` och migrationerna 002–005 har körts. Read-only objektinventering i Supabase visade de sju förväntade tabellerna och åtta RPC-funktionerna; RLS var aktiverat på samtliga sju inventerade tabeller. Två SQL-integrationstester kördes manuellt i testprojektet och användaren visade `Success. No rows returned`: PostGIS-matchning och atomisk ingestion/snapshot-smoketest. Dessa resultat är användarrapporterade skärmbildsverifieringar, inte en oberoende anslutning från GitHub Actions till Supabase.

Behörighetsrevisionen visade att `anon`, `authenticated` och `service_role` saknade direkta tabellprivilegier. Kodgranskning av `skogskoll/src/supabase-adapters.mjs` på main visade att workeradaptern gör direkta REST-SELECT på `scan_sessions` och `poll_runs`, medan skrivningar sker via befintliga SECURITY DEFINER-RPC:er. Grundschemat har redan ägarbaserade RLS-policyer för `watch_areas`, `alert_events` och `push_subscriptions`, men saknade explicita GRANTs.

**Föreslagen migration 006** finns på branchen `fix/skogskoll-explicit-api-grants-rls-20261123`:
- `skogskoll/db/migrations/006_explicit_api_grants.sql`: authenticated får CRUD på egna watch areas och push subscriptions via befintliga RLS-policyer, SELECT på egna alert events, och endast service_role får direkt SELECT på poll_runs/scan_sessions. Övriga interna tabeller och snapshot_envelopes förblir utan direkt API-åtkomst. Service_role får inte direkta tabellskrivningar.
- `skogskoll/db/tests/api-grants-rls.sql`: testar privilegier, ägarisolering, push-sekvensbehörighet och workerläsning i transaktion med ROLLBACK.
- `.github/workflows/skogskoll-db-test.yml`: applicerar migration 006 och kör det nya RLS-testet i den befintliga disponibla PostGIS-testdatabasen.

Historisk statusnotering från före PR #540/#541; aktuell status dokumenteras i avsnittet **Supabase-test migration 006 och RPC-behörigheter verifierade** nedan. Migration 006 är nu mergad och användaren har installerat den i `skogskoll-test`. Ingen worker är ännu ansluten och ingen ingestion, kundfeed eller avisering är aktiverad.


### CI-fel och korrigering i PR #540 (2026-11-23)

Första CI-körningen för migration 006 stoppade i steget som skapar den minimala Supabase-kompatibla auth-miljön. Felet låg i test-workflowens SQL-definition av `auth.uid()`: dollarquoting-blocket hade blivit felaktigt återgivet som en ensam `$`, så PostgreSQL kunde inte parsa funktionen. Det var ett fixture-/workflowfel före applicering av schema och migrationer; det gav alltså inget resultat om migration 006 eller RLS-testets funktion.

Workflowet har korrigerats på PR #540:s branch genom att använda en vanlig citerad SQL-funktionskropp i stället för dollarquoting. Ny CI körs på commit `a7a1634081ac9f7048b98f991c9fdb1a20ea5e65`. Vid dokumentationstillfället är databas-, UI- och source-probe-workflows startade men ännu inte färdiga. Föregående source probe och UI-test passerade; databasjobbet på föregående commit misslyckades i auth-fixture-steget.


## 2026-11-23 – Supabase-test migration 006 och RPC-behörigheter verifierade

Användaren har installerat `skogskoll/db/migrations/006_explicit_api_grants.sql` manuellt i den separata Supabase-instansen `skogskoll-test`. Supabase SQL Editor visade `Success. No rows returned`.

Efter installationen visade privilegiekontrollen 27 rader med förväntat resultat:
- `anon`: inga direkta privilegier på de nio kontrollerade tabellerna.
- `authenticated`: CRUD på `watch_areas` och `push_subscriptions`, endast SELECT på `alert_events`; inga direkta privilegier på interna worker-/snapshot-tabeller.
- `service_role`: endast SELECT på `poll_runs` och `scan_sessions`; inga direkta INSERT/UPDATE/DELETE där och ingen direkt åtkomst till observations-/historik-/snapshotregister.

Separat RPC-kontroll visade åtta `skogskoll_*`-funktioner: `anon` och `authenticated` saknar EXECUTE, `service_role` har EXECUTE. Samtliga åtta är `SECURITY DEFINER` med fast `search_path=public, extensions`. Detta omfattar även `skogskoll_match_observations`, som enligt migration 004 är en serversidig matchningsprimitiv och inte direkt kund-RPC.

Tidigare manuellt visade resultat i samma testinstans: objektinventering med sju tabeller/åtta RPC-funktioner och RLS på samtliga sju tabeller; PostGIS watch-area matching-test samt atomiskt ingestion/snapshot smoke-test returnerade `Success. No rows returned`. PR #540 och dess CI-databastest inklusive migration 006 är mergade/godkända enligt GitHub-status.

**Verifierad avgränsning:** detta är schema-, privilegie- och SQL-testverifiering. En riktig workeranslutning, REST-läsning med service_role, RPC-körning från workern, ArcGIS metadata-provider live-anrop och end-to-end test är ännu inte verifierade. Ingen nationell insamling, produktionsanslutning, kundfeed eller kundavisering har startats. Källstatus och kundvisningsrättigheter ändras inte.

**Nästa steg:** förbered en isolerad worker smoke-test mot `skogskoll-test` med en separat testidentitet/secret. Bekräfta först att befintligt workflow och adapter kan återanvändas, att Supabase URL och service_role secret finns som GitHub Actions secrets (hemligheten får aldrig visas eller läggas i Git), och kör därefter en liten, uttryckligen avgränsad testkälla. Kontrollera RPC start/commit/finish samt snapshotregistrering och att inga kundaviseringar skapas. Håll nationell insamling avstängd.


## 2026-11-23 – Skogskoll live metadata och Supabase-anslutningsgrind

PR [#543](https://github.com/dahlinrobert-lgtm/Skog/pull/543) är mergad. Det befintliga sex-timmarsworkflowet `.github/workflows/skogskoll-source-probe.yml` har utökats med `skogskoll/scripts/probe-worker-metadata.mjs`. Skriptet anropar den riktiga `createArcGisSource().getSnapshotMetadata()` mot Skogsstyrelsens ArcGIS layer 0, kontrollerar obligatoriska metadatafält och fail-closed-värden för rättighet/kundvisning och sparar en separat rapport i samma artifact. PR-körning #283 och main-körning #284 passerade. Main-run [#45223866754](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45223866754) verifierar både den befintliga read-only-källproben och live metadata-adaptern. Inga Supabase-hemligheter används, inga databasoperationer utförs och ingen ingestion eller avisering sker.

Körning [#282](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45222656938) passerade samtliga steg. Artifacten visade 132 777 rapporterade objekt och en begränsad sample på 300/300 unika ID:n, 0 dubbletter och 0 saknade ID:n; `complete_scan=false`. Artifacten innehöll samtidigt `max_source_date=2026-11-23T17:41:09Z` trots att `checked_at=2026-11-23T17:00:03Z`. Samma maxdatum återkom i PR-körning #283 och main-körning #284, vars kontroller gjordes omkring 17:05 respektive 17:06 UTC. Detta är en observerad avvikelse i fältet `Inkomdatum`; dess orsak och semantik är inte fastställda. Behandla inte värdet som publiceringsdatum eller verifierad händelsetid. Följ upp med en oberoende observation och källsemantisk kontroll.

**Nästa tekniska steg:** PR [#544](https://github.com/dahlinrobert-lgtm/Skog/pull/544) är mergad och har infört ett separat manuellt workflow `.github/workflows/skogskoll-supabase-connection-check.yml`. Det är avsiktligt separat från det schemalagda publika source-probe-workflowet eftersom det använder `SUPABASE_SERVICE_ROLE_KEY`. Kontrollskriptet gör endast HTTPS REST-SELECT med `select=id&limit=1` mot `scan_sessions` och `poll_runs`; det skriver aldrig ut hemligheter eller svarsdetaljer och gör inga RPC-/databasskrivningar. PR-CI passerade. Nästa steg är att användaren manuellt startar workflowet och verifiera att de användarskapade GitHub Actions-secrets fungerar. Detta verifierar endast autentisering och de två SELECT-behörigheterna – inte skrivande RPC:er eller worker-ingestion.

**Viktiga gränser:** ingen live Supabase-anslutning är ännu bekräftad från GitHub Actions. Ingen scan har startats, ingen observation har skrivits, ingen snapshot-envelope har registrerats och inga kundaviseringar har skickats. Kundvisning för avverkningsanmälningar är fortsatt `not_assessed`/inväntar lagerkontroll enligt källstatusrapporten. Produktionsanslutning och nationell ingestion är fortsatt avstängda.


## 2026-11-23 – Supabase read-only connection check: URL endpoint failure

Manuell workflow-körning [#45225415712](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45225415712) misslyckades i skriptet `skogskoll/scripts/probe-supabase-connection.mjs`. Jobbloggen visar att både `SUPABASE_URL` och `SUPABASE_SERVICE_ROLE_KEY` injicerades i steget (GitHub maskerar värdena), men första REST-anropet gav HTML från Supabase Studio (`<!DOCTYPE html>`) i stället för JSON. Node kastade `SyntaxError: Unexpected token '<'` när svaret parsades. Detta talar starkt för att `SUPABASE_URL` är dashboard-/fel URL eller på annat sätt inte pekar på projektets REST API. Det avslöjar inte vilket konkret värde som finns i secret. Det är inte verifierat att REST-autentisering eller tabellbehörighet fungerade.

PR [#546](https://github.com/dahlinrobert-lgtm/Skog/pull/546) är mergad (merge commit `86a4f222ee14ea67240697b7052f135ddb5e87c1`). Kontrollskriptet validerar nu att `SUPABASE_URL` är en HTTPS-origin med standardhost `*.supabase.co`, utan path/query/fragment, kontrollerar svarens Content-Type före JSON-parsning och visar säkra diagnostikfält utan att skriva ut nyckel, full URL eller response body. PR-CI passerade. En ny körning av Supabase-anslutningsworkflowet har ännu inte utförts efter korrigeringen.

**Användaråtgärd före nästa test:** öppna Supabase-projektet `skogskoll-test`, gå till Project Settings → API och kopiera projektets **Project URL** (API URL), normalt `https://<project-ref>.supabase.co`. Uppdatera GitHub repository secret `SUPABASE_URL` i Skog-repot med exakt den adressen, utan `/dashboard`, extra sökväg eller snedstreck utöver eventuell avslutande slash. Låt `SUPABASE_SERVICE_ROLE_KEY` vara oförändrad om den kommer från samma projekt; verifiera i så fall endast att den är testprojektets service_role-nyckel. Visa eller skicka inte nyckelvärdet i chatt eller logg.

Efter uppdateringen körs det manuella workflowet `.github/workflows/skogskoll-supabase-connection-check.yml` igen. En godkänd körning verifierar endast service-role REST-auth och read-only SELECT på `scan_sessions` och `poll_runs`; den verifierar inte skrivande RPC eller ingestion. Fortsatt inga scans, observation writes, snapshot registrations, produktionsanslutningar, kundfeed eller aviseringar före separat steg och godkännande.

## 2026-11-23 – Supabase read-only connection check: successful authentication

Manuell workflow-körning [#45228866495](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45228866495), run #3, avslutades `completed/success` på main-commit `86a4f222ee14ea67240697b7052f135ddb5e87c1`. Jobbloggen verifierar att `SUPABASE_SERVICE_ROLE_KEY` autentiserar mot projektets REST API och att båda read-only-anropen lyckades:
- `scan_sessions`: HTTP-success, JSON, 0 exempelrader returnerade.
- `poll_runs`: HTTP-success, JSON, 0 exempelrader returnerade.

Detta bekräftar fungerande GitHub Actions → Supabase REST-anslutning och de två SELECT-behörigheterna. Noll returnerade exempelrader är förenligt med att testdatabasen ännu saknar workerposter. Körningen utförde endast GET/SELECT; inga RPC-anrop, tabellskrivningar, scan-sessioner, observationer, snapshot envelopes eller kundaviseringar skapades.

Den tidigare misslyckade körningen #45225415712 och 401-körningen #45228136142 är historiska felsökningsresultat. Den senare returnerade HTTP 401 för `scan_sessions`; efter korrigering av `SUPABASE_SERVICE_ROLE_KEY` passerade körning #3. Hemlighetens värde har inte lästs ut eller loggats.

**Aktuell verifierad status:** Supabase testprojektets read-only REST-anslutning fungerar från GitHub Actions. Skrivande RPC från worker, atomiskt page commit, finish, snapshot-envelope-registrering och end-to-end workerflöde är fortfarande inte verifierade. Ingen riktig ArcGIS-skanning, nationell ingestion, produktionsanslutning, kundfeed eller kundavisering har startats.

**Nästa steg:** granska aktuell workeradapter och samtliga migrationer på main. Utforma därefter ett separat, syntetiskt worker-smoketest med tydligt isolerad testidentitet och verifierad återställnings-/städstrategi. Testet ska omfatta start, sidcommit, finish och snapshotregistrering utan att använda produktionskällans identitet eller skapa kundaviseringar. Kör inte `run-scan` mot den riktiga ArcGIS-källan som anslutningstest.

## 2026-11-23 – Synthetic Supabase worker smoke test prepared

The worker/store review confirmed that the existing `runScanBatch` orchestration and `createSupabaseStore` adapter can be reused for a synthetic integration test. A source-identity mismatch was found: `runScanBatch` loads/allocates a scan using `source.key`, while `normalizeFeature` previously stamped every normalized observation with the fixed production `SOURCE_ID`. The worker now explicitly binds normalized records to the injected source identity; the production ArcGIS source continues to use the existing `SOURCE_ID`.

A dedicated manual workflow and fixture script are prepared on branch `feat/synthetic-supabase-worker-smoke-20261123`. The workflow requires an explicit boolean confirmation before any job runs and uses the existing Supabase secrets. The fixture uses the reserved source key `skogskoll:synthetic:worker-smoke-test`, two fixed synthetic IDs, a `.invalid` metadata endpoint and one bounded page. It does not call ArcGIS, customer matching, alert or notification code.

**Important persistence boundary:** this is a real write test, not a rollback test. The SQL RPCs commit each operation independently through PostgREST. Synthetic poll runs, scan sessions, seen IDs, observations, initial history rows and immutable snapshot envelopes are retained in `skogskoll-test` for audit; the workflow deliberately does not delete them. Repeated runs reuse the same fixture source and IDs, so they do not create a new observation identity set each time. Do not point this workflow at production.

Local automated tests cover the source-identity binding. The live Supabase workflow has not been run. A successful run will verify the existing adapter's start, atomic page commit, finish and snapshot registration against the test project; it will not verify ArcGIS ingestion, production, customer visibility or notifications.

**Next step:** review and merge the PR after CI; then manually dispatch the synthetic workflow with confirmation only after verifying that `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` still point to `skogskoll-test`. Inspect the resulting synthetic records and envelope before any further worker expansion.

## 2026-11-23 – Synthetic worker smoke test merged; CI green

PR [#551](https://github.com/dahlinrobert-lgtm/Skog/pull/551) was merged to main in commit `15380835ff6488393738c0552ba8ef5ddc1d4d5f`. The `Skogskoll customer UI tests` run [#45254523110](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45254523110) and `Skogskoll source probe` run [#45254522745](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45254522745) both completed successfully on the PR head.

The merged implementation includes the source-identity binding fix, regression test, a manually dispatched synthetic worker workflow and a fixture script restricted to the verified test-project API host `jdfekakdxmltaccslrkp.supabase.co`. The workflow requires `confirm_synthetic_write=true`; the script independently requires `SKOGSKOLL_ENABLE_SYNTHETIC_SMOKE_TEST=YES` and the exact test API hostname.

**Live status:** the synthetic Supabase worker workflow has not yet been dispatched. Thus worker RPC start, atomic page commit, finish and snapshot-envelope registration through the real Supabase adapter remain unverified. No synthetic database writes have been made by this workflow. No production ArcGIS scan or customer notification has been run.

**Next step:** obtain explicit confirmation before dispatching the workflow because it creates durable test records (poll run, scan session, seen IDs, observations/history and snapshot envelope) in `skogskoll-test`. These records are intentionally retained, not rolled back or deleted. After a confirmed run, inspect the records and envelope before planning any broader integration test.

## 2026-11-23 – Syntetiskt worker-smoketest genomfört med framgång

GitHub Actions-körning [#45259733480](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45259733480) kördes manuellt (`workflow_dispatch`) på `main`, commit `a29bf69e6b2ede4997ab233abcea45ea1a2132b7`. Workflow och enda jobbet `synthetic-worker-smoke` avslutades `completed/success`; steget `Run isolated synthetic worker against Supabase test project` passerade.

Jobbloggen visar att `run-synthetic-worker-smoke-test.mjs` kördes med testprojektets GitHub Actions-secrets (värden maskerade) och gav `status=complete`, `fetchedCount=2`, `pagesFetched=1`, `pagesExpected=1`, källa `skogskoll:synthetic:worker-smoke-test`, fixture `skogskoll-worker-smoke-v1`, `alertsEnabled=false` och `productionSourceUsed=false`. Worker-resultatet innehåller scan ID `1a53c3b2-fad4-47d1-afb4-9340dc50f15c`.

**Verifierat:** den verkliga worker-orchestreringen och Supabase-adaptern genomförde en komplett syntetisk körning med två fixtureposter på en sida. Genom kodgranskning av den version som kördes framgår att adaptern använder RPC:erna `skogskoll_register_snapshot`, `skogskoll_start_scan`, `skogskoll_commit_page` och `skogskoll_finish_scan`; ett komplett resultat kräver att workerflödet når finish efter full täckning. Detta verifierar inte ArcGIS, produktionskälla, kundmatchning, kundvisning eller aviseringar.

**Databasinsynens begränsning:** workflowlogg/resultat bekräftar worker-resultatet men innehåller inte en separat efterföljande SQL-inventering av alla lagrade rader. Skrivflödet ska betraktas som genomfört via adaptern, medan oberoende kontroll av varje tabellrad och snapshot-envelope i Supabase Dashboard/SQL ännu återstår.

Testet behåller de syntetiska poll runs, scan session, seen IDs, observations, historikrader och snapshot envelope i `skogskoll-test`; inget städades bort. Ingen produktionskälla användes och inga kundaviseringar aktiverades.

**Nästa steg:** gör en read-only efterkontroll i `skogskoll-test` av scan ID ovan och fixture-ID:na `worker-smoke-feature-001`/`worker-smoke-feature-002`, inklusive snapshot-envelope-status och antal observationer/historikrader. Därefter bedöms eventuella idempotens-/omkörningsfrågor innan en avgränsad källspecifik worker-probe övervägs. Fortsätt hålla produktionsingestion och alerts avstängda.


## 2026-11-23 – Read-only SQL audit prepared for synthetic worker run

Review of migration 006 confirms the worker service role has direct REST SELECT grants only on `scan_sessions` and `poll_runs`. It intentionally has no direct SELECT on `source_observations`, `source_observation_history`, `scan_seen_ids` or `snapshot_envelopes`. Therefore the GitHub Actions log cannot independently enumerate those protected rows through the current adapter permissions.

Added `skogskoll/db/diagnostics/verify-synthetic-worker-smoke.sql`, a SELECT-only script for Supabase SQL Editor. It inspects the known scan ID `1a53c3b2-fad4-47d1-afb4-9340dc50f15c`, the two fixed fixture IDs, linked poll run, seen-ID ledger, observation history, snapshot envelope and count reconciliation. It performs no writes or deletes. Run it only in the dedicated `skogskoll-test` project.

**Next step:** execute the diagnostic in Supabase SQL Editor and review all six result sets. Do not broaden service-role table grants merely for diagnostics; retain the current least-privilege boundary. Use observed results to decide whether a narrowly scoped, service-role-only audit RPC is warranted.


## 2026-11-23 – Oberoende SQL-antal verifierade för syntetiskt worker-test

Användaren körde den aggregerade SELECT-kontrollen i Supabase SQL Editor mot det dedikerade `skogskoll-test`-projektet. Resultatet var:

- `seen_id_count=2`
- `observation_count=2`
- `history_row_count=2`
- `snapshot_envelope_count=1`

Antalen stämmer med den syntetiska körningens två fixture-ID:n och en förväntad snapshot-envelope. Detta är oberoende verifiering av radantal i databasen, utöver workerloggens `status=complete`.

**Begränsning:** användaren har endast delat det aggregerade resultatradsetet. Scan-/poll-status, observationsfält och aktiv-status, historikens `event_type` samt envelope-status och `customer_visibility` är därför ännu inte verifierade genom delade SQL-resultat. Antalen ensamma bevisar inte dessa fält.

**Nästa steg:** kör och dela resultatraderna från diagnostikens frågor 1, 2, 4 och 5 för scan/poll run, observationer, historik och snapshot-envelope. Gör ingen andra workeromkörning förrän den första körningens innehåll och envelope har granskats. Behåll testdata; ändra inte grants och håll produktion/aviseringar avstängda.


## 2026-11-23 – Detaljerad read-only SQL-granskning av första syntetiska worker-körningen

Användaren delade SQL-resultat från Supabase SQL Editor i det dedikerade `skogskoll-test`-projektet för scan `1a53c3b2-fad4-47d1-afb4-9340dc50f15c`.

Verifierade uppgifter:
- Scan-sessionen har `status=complete`, `source_count=2`, `next_offset=2` och `fetched_count=2`.
- Seen-ID-ledgern innehåller exakt `worker-smoke-feature-001` (offset 0) och `worker-smoke-feature-002` (offset 1).
- Observationstabellen innehåller exakt två visade fixture-observationer. Båda har `active=true`, samma första/senaste observationstid vid baslinjen, och fixture-attribut med sekvens 1 respektive 2.
- Historiktabellen innehåller två rader, en per fixture-ID, båda med `event_type=baseline`. De är kopplade till poll-run `b7ce384f-d9fb-4240-ab6e-2bdee386a287`.
- Snapshot-envelope har `status=complete`, `customer_visibility=not_assessed`, `rights_evidence_ref=null`, produkten `synthetic_worker_smoke` och scope `synthetic-fixture-only-v1`.
- Aggregerad avstämning: seen IDs 2, observationer 2, historikrader 2, snapshot envelopes 1.

**Kvarstående kontroll:** SQL-resultatbilden för fråga 1 visar scan-kolumnerna men inte den horisontellt dolda delen med poll-run-status, fetched_count och finish-tid. Poll-run-ID kan bekräftas från historikraderna, men poll-run-status ska inte markeras verifierad förrän den synliga resultatraden har delats.

**Bedömning:** första körningens scan, baslinjehistorik, observationer och envelope är verifierade. Baslinjen har inte genererat inserted/changed-händelser eller kundaviseringar. Kör inte om worker ännu; kontrollera först poll-run-statusen och därefter genomförs en avgränsad idempotensomkörning i testprojektet. Behåll befintliga testposter och ändra inte grants. Produktion och kundaviseringar förblir avstängda.


## 2026-11-23 – Poll-run-status verifierad för första syntetiska worker-körningen

Användaren delade den fullständigt horisontellt synliga SQL-resultatraden för scan `1a53c3b2-fad4-47d1-afb4-9340dc50f15c` och poll run `b7ce384f-d9fb-4240-ab6e-2bdee386a287`.

Verifierade poll-run-fält:
- `status=success`
- `fetched_count=2`
- `inserted_count=2`
- `updated_count=0`
- `finished_at=2026-11-23 20:28:53.695946+00`

Tillsammans med tidigare delade SQL-resultat är första körningens scan och poll run terminalt lyckade, båda fixture-objekten är aktiva, båda historikraderna är `baseline`, och snapshot-envelope är `complete` med `customer_visibility=not_assessed` och `rights_evidence_ref=null`.

**Nästa steg – idempotenskontroll:** kör samma isolerade manuella workflow en gång till, endast med den explicita `confirm_synthetic_write=true`-bekräftelsen och fortsatt låst till `skogskoll-test`. Workflowet använder samma två fasta fixture-ID:n och samma innehåll. Förväntat resultat är en ny komplett scan/poll-run och ett nytt immutable snapshot-envelope, medan befintliga observationer förblir två och historikraderna förblir två eftersom båda posterna ska klassas `unchanged`. Detta är ett förväntat testresultat, inte ännu verifierat. Efter körningen ska SQL-kontrollen utökas/köras mot det nya scan-ID:t och de totala observation-/historikantalen jämföras. Testposter behålls; inga grants ändras. Produktion, kundmatchning och aviseringar förblir avstängda.


## 2026-11-23 – Idempotency audit prepared for second synthetic worker run

Reviewed the existing main-branch workflow, fixture script, worker core and SQL persistence logic. The existing manually dispatched workflow is reusable without code or workflow changes: it uses the same two stable fixture IDs, the same synthetic source identity, the same content and the host guard for the dedicated skogskoll-test project. The worker's observation classifier maps equal content hashes to unchanged; migration 003 does not append history for unchanged records and increments poll-run inserted/updated counts only for inserted/changed records.

Added skogskoll/db/diagnostics/verify-synthetic-worker-idempotency.sql, a SELECT-only audit for the second run. It identifies the latest scan dynamically and checks the linked poll run, latest seen-ID count, current observation count, retained history rows, current observation fields and both snapshot envelopes. Expected results are documented in the SQL file; they are not yet observed.

**Execution status:** no workflow dispatch has been made in this step. The available GitHub integration exposes read operations but no workflow_dispatch action. The second run creates durable records and must be manually dispatched in GitHub Actions with confirm_synthetic_write=true, after confirming the workflow is on main and the repository secrets still target only skogskoll-test. Do not use production credentials. After a successful run, execute the new SELECT-only audit in the test project's Supabase SQL Editor and review all five result sets.

No workflow, worker code, database schema, grants, source registry or customer-facing behavior was changed. No production ingestion, customer matching or alerts were enabled.


## 2026-11-23 – Third synthetic worker run confirms idempotency

The user supplied Supabase SQL Editor result screenshots for the latest synthetic run. The latest scan is `879f0071-68e4-462a-a0ff-216c10a8c6cf`, source `skogskoll:synthetic:worker-smoke-test`, with `source_count=2`, `page_size=2`, `next_offset=2`, `fetched_count=2`, `status=complete`, and a populated `snapshot_registered_at`. Its poll run is `6613004d-8f05-4de1-8c39-964014148eed`, `status=success`, `fetched_count=2`, `inserted_count=0`, `updated_count=0`.

The independent aggregate query reports 2 seen IDs in the latest scan, 2 current observations, 2 total observation-history rows, and 3 snapshot envelopes across the three completed synthetic runs. Both current fixture observations remain active; their original `first_seen_at` values remain unchanged, while `last_seen_at` and `last_run_id` reflect the latest successful poll. The only two history rows remain `baseline` events linked to the first poll run; the repeated unchanged polls did not append history. All three snapshot envelopes are `complete`, with coverage key `synthetic-fixture-only-v1`, customer visibility `not_assessed`, and no rights evidence reference.

**Assessment:** idempotency is verified for repeated identical fixture content: no duplicate current observations and no extra history rows were created. The new scan, poll run and snapshot envelope were persisted successfully. This is a test-project synthetic verification only; it does not establish production-source readiness, commercial rights, customer visibility, alert delivery, or production operational readiness. Keep test records and existing grants; no cleanup or privilege changes.


## 2026-11-23 – Controlled synthetic worker change-event test verified

PR [#560](https://github.com/dahlinrobert-lgtm/Skog/pull/560) added the explicit `change_feature_001` fixture variant to the existing synthetic worker workflow. The workflow was manually dispatched as [run #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45270531634) on `main`, commit `30a96696ae97179d3e60e33a2a1479020c128bee`, and completed successfully. The log confirms fixture variant `change_feature_001`, scan ID `9fddb92c-8ea0-444c-b4aa-9b8cff79d019`, `status=complete`, `fetchedCount=2`, one page, expected changed ID `worker-smoke-feature-001`, `alertsEnabled=false`, and `productionSourceUsed=false`.

The user's read-only Supabase SQL results from the dedicated `skogskoll-test` project independently verify the database effects:

- Latest scan `9fddb92c-8ea0-444c-b4aa-9b8cff79d019`: complete, source_count=2, page_size=2, next_offset=2, fetched_count=2, and snapshot registered.
- Linked poll run `7f5345d3-8f2c-46a1-a935-db87f1f92cb5`: success, fetched_count=2, inserted_count=0, updated_count=1.
- Latest scan seen-ID count=2; current observations=2; total history rows=3; snapshot envelopes=4.
- Current observation `worker-smoke-feature-001` has `sequence=101`; `worker-smoke-feature-002` remains at `sequence=2`. Both remain active.
- History contains the two original `baseline` rows from the initial poll run and exactly one new `changed` row for feature 001, linked to the latest poll run. No baseline history was overwritten.
- All four snapshot envelopes are `complete`; `customer_visibility=not_assessed` and `rights_evidence_ref=null`.

**Assessment:** the controlled single-observation change path is verified end-to-end in the isolated test project: the worker updated one existing observation, appended exactly one `changed` history row, retained the other observation and both original baseline rows, and registered the fourth complete snapshot envelope. Test records are durable and retained; no cleanup was run.

This does not establish production ingestion readiness, source rights, customer visibility, customer matching or alert delivery. No production source or customer notification was used. Keep the test project and its evidence isolated; do not change grants or delete test history.

**Next concrete step:** continue with the existing worker/adapter architecture and plan the next narrowly scoped validation only after checking current source readiness and rights. Do not enable production ingestion or customer alerts based solely on this synthetic test.


## 2026-11-23 – National ÄFO snapshot pipeline correction in alg-grasmyr

The separate repository `dahlinrobert-lgtm/alg-grasmyr` already owns the national Länsstyrelsernas Älgdata collection. Do not create a parallel collector in Skog. The national collector correction was merged in [alg-grasmyr PR #81](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/81): dated per-ÄFO snapshots remain immutable, while the derived national dashboard may advance only to a newer complete batch. Identical same-day retries are idempotent; changed same-day snapshots/dashboard content and attempts to move the dashboard backwards are rejected.

Verification on PR head `77f23545c38ea0a684f9086047c98d40621955f9`:
- National ÄFO test workflow passed, including four new dashboard regression tests.
- Full stored-snapshot validator passed.
- Post-merge validation workflow passed on alg-grasmyr main commit `6ee9d450e54677b801fa673a1a16ade7191565a2`.

The prior national scheduled run #12 (2026-11-23) failed because the old implementation refused to update the 2026-11-21 dashboard. Its uploaded artifact was retained; no snapshot batch was committed. The correction is merged, but a fresh complete 129/129 national run has not yet been performed after the fix.

**Next concrete step:** manually dispatch [Daily national ÄFO avskjutning snapshots](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/workflows/daily-national-afo-avskjutning.yml) on `main`. Verify 129/129 active AFOs, exact match against current JaktAdm boundary IDs, raw ÄJO row preservation and aggregate sums from `ShotTotal`/`AssignedTotal`, then verify that the dashboard date advances without changing any earlier dated snapshots. Only after that run succeeds should Skog's source status and integration planning be revisited. No Skog worker integration, customer display, or alerts have been enabled.


## 2026-11-23 – Nationell ÄFO-avskjutning: fullständig snapshot verifierad

GitHub Actions [körning #13](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/45273303393) avslutades `completed/success` på `main`, commit `3cba0cd17e17ae839f11a66b185cbc6cc47a6ac3`. Körningen passerade parser-/arkivregressionstester, full nationell insamling, artifact-uppladdning och commit av snapshots. Workflowet skapade därefter commit `8d78cdfd7eed017040b7ab74ce96b1c724f84d73` på alg-grasmyr `main`.

Oberoende granskning av artifact `national-afo-snapshot-batch` (ID `14867345764`, SHA-256 `0d0f812962051acb1893c4c0410aee690acf2bce0d5c031ca1d9c43e16046c3d`) verifierade:

- Dashboarddatum `2026-11-23`, säsong `2026/2027`, `afo_count=129` och `areas_with_data=129`.
- 129 daterade snapshotfiler för 2026-11-23 och 129 unika `afo_id`; ID-mängden motsvarar dashboardens 129 områden.
- Samtliga 129 snapshots innehåller bevarade `raw_area_rows`; totalt 3 237 råa ÄJO-rader.
- Summering direkt från de råa raderna ger `ShotTotal=57 687` och `AssignedTotal=79 704`. Dessa värden matchar exakt dashboardens summerade `fallda_totalt` respektive `avskjutningsmal_totalt`.
- Git-trädet efter körningen innehåller 129 filer daterade 2026-11-21 och 129 daterade 2026-11-23. De tidigare daterade filerna finns kvar separat; dashboarden har avancerat till 2026-11-23.
- Insamlaren kontrollerar att JaktAdm:s aktuella boundary `afo_id`-mängd exakt matchar den nationella säsongskatalogen före arkivering. Den lyckade fullkörningen innebär att denna kontroll passerade. Råa ÄJO-rader och HTML `Summa`-rad bevaras i varje snapshot.

Detta verifierar en fullständig nationell observation och den korrigerade summerings-/dashboardvägen. Värdena är kumulativa rapporterade säsongsvärden, inte individuella älghändelser eller exakta fälldatum. Teknisk åtkomst och insamlingsfullständighet ger inte automatiskt rätt till kommersiell användning, historisk lagring, bearbetning, kundvisning eller vidare distribution. Ingen Skogskoll-worker, kundfeed eller avisering har aktiverats.

**Nästa steg:** slutför rad-för-rad-jämförelse av samtliga råa ÄJO-rader mellan 2026-11-21 och 2026-11-23 med stabila registreringsnummer och separera ändrade värden från statusändringar. Behåll alla daterade snapshots. Genomför separat rights assessment för teknisk åtkomst, historisk lagring, bearbetning, kommersiell användning och kundvisning innan integration i Skogskoll övervägs.




## 2026-11-23 – Första nationella differensgranskningen 21–23 november

Dashboarderna i alg-grasmyr har jämförts direkt från Git-historiken: 2026-11-21 (`c16495a638a12f3e55a8e41ba94e01a3d7f9c6f2`) mot 2026-11-23 (`8d78cdfd7eed017040b7ab74ce96b1c724f84d73`). Båda avser säsong 2026/2027 och 129 unika ÄFO-ID:n. På dashboardnivå verifierades:

- Rapporterat kumulativt `fallda_totalt`: 56 715 → 57 687, differens +972.
- `avskjutningsmal_totalt`: 79 704 → 79 704, differens 0.
- 109 av 129 ÄFO har högre rapporterat fälltal; 20 är oförändrade; inget ÄFO har lägre aggregat.
- Största observerade ÄFO-differenser: 25-003 +76, 25-006 +55, 25-004 +46, 25-005 +45 och 07-001 +23.
- Antalet råa ÄJO-rader per ÄFO är oförändrat i dashboardmetadata för samtliga 129 områden. `FinishedReporting`-antalet ändras däremot i 10 områden; i 14-005 minskar det från 5 till 4. Detta visar att rapporteringsstatus inte ska behandlas som monotont eller som en händelsehistorik.

Detta avsnitt dokumenterar dashboard-/ÄFO-aggregatjämförelsen. Den fullständiga råa ÄJO-rad-för-rad-jämförelsen slutfördes senare och verifierades i alg-grasmyr PR #83 och Actions run 45283539790; resultat och stabil identitet dokumenteras i avsnittet **2026-11-23 – National ÄJO row-level comparison verified** längre ned i denna överlämning. De kumulativa differenserna ska inte tolkas som exakta fälldatum eller dagliga händelser. Bevara snapshots och skapa ingen automatisk borttagningshändelse vid frånvaro.
## 2026-11-23 – Azure prenumeration, budget och dataskydd verifierade

Användarens Azure Portal-skärmbilder verifierar att prenumerationen `Azure subscription 1` (ID `e758647f-da18-4063-adfd-f1ce79d5d2af`) visas som aktiv efter uppgradering till Pay-As-You-Go. En månadsbudget `Skogskoll-budget` på 200 SEK har skapats med faktiska kostnadsaviseringar vid 50/75/90 procent (100/150/180 SEK). Budgeten är en notifiering, inte ett hårt kostnadstak.

Storage Account `stskogkolldata` är `StorageV2`, standardprestanda, Sweden Central (`swedencentral`) och LRS. Dataskyddsbilden visar blobversionering aktiverad med alla versioner behållna, soft delete för blobbar och behållare aktiverat i 14 dagar, permanent borttagning inaktiverad samt Azure Backup, point-in-time restore, Change Feed och immutability inaktiverade. TLS-miniminivå är 1.2. Offentlig blobåtkomst är inaktiverad på kontonivå; offentlig nätverksåtkomst är däremot aktiverad för alla nätverk. Den senare inställningen ska inte förväxlas med anonym blobåtkomst.

Azure Monitor visade cirka 754,7 MiB och 770 MiB Used capacity vid två ögonblicksbilder samt 310 summerade transaktioner för den valda senaste 24-timmarsperioden. Detta är inte en tillväxtserie eller fakturaverifiering. En specifik blob `project-manager/snapshots/45002255351/dashboard-data.json` hade inga tidigare versioner listade vid kontrollen; detta är förenligt med att versionering är aktiverad men att filen saknar tidigare versioner.

Detaljer, begränsningar och kvarstående kontroller finns i [Azure – konto- och kostnadsdrift](azure-storage-operations.md). Även [STORAGE_INVENTORY.md](STORAGE_INVENTORY.md) och [viltdata-azure-storage.md](viltdata-azure-storage.md) har uppdaterats med kontots aktuella konfiguration. Ingen kod, workflow, behörighet, källdata eller kundavisering ändrades i detta dokumentationsarbete.

**Nästa konkreta steg:** följ faktisk kostnad och budgetaviseringar efter normal drift, och planera ett separat restore-test. Behåll nuvarande dataskydd; inför ingen automatisk gallring av historiska snapshots utan konsekvensanalys.


## 2026-11-23 – Plan för publik lansering av Skogsspan.se dokumenterad

GitHub-issue [#566 – Planera och förbered lansering av Skogsspan.se](https://github.com/dahlinrobert-lgtm/Skog/issues/566) är den samlade uppgiften och auktoritativa checklistan för lanseringsförberedelserna. Den omfattar:

- inventering av befintlig webbplats, Skogskoll-prototyp, GitHub Pages och återanvändbara komponenter;
- separat publik marknadswebbplats och inloggad kundapplikation;
- branch/PR-baserad utveckling med förhandsvisning så design och UX kan itereras utan att påverka produktion;
- GitHub Pages, domänkoppling för `skogsspan.se`, DNS och HTTPS samt eventuell framtida `app.skogsspan.se`;
- säkerhets- och sekretessinventering av relevanta GitHub-repon före eventuella visibility-beslut;
- robots-/indexeringsstrategi, där `robots.txt` och `noindex` inte behandlas som åtkomstskydd;
- verifiering av att publikt innehåll och kundvisning endast omfattar funktioner och datakällor med tillräckligt underlag och rättigheter.

**Beslutade arbetsprinciper:** använd GitHub för kod och historik, PR-baserad granskning och separerad förhandsvisning/produktion. Gör inga repos privata, ändra inte DNS/domän/Pages och publicera inte robots- eller åtkomständringar utan separat konsekvensbedömning och uttryckligt godkännande. Bevara nuvarande fungerande publicering tills ersättande lösning är verifierad.

**Status vid dokumentation:** issue #566 är skapad. Ingen repo-visibility, domän, DNS, Pages-konfiguration, robots.txt eller kundapplikationsåtkomst har ändrats. Project Manager-dashboarden använder en separat Azure Blob-snapshot och en fast snapshotreferens i klientkonfigurationen. Snapshotuppdatering och dashboardens livevisning är därför separata steg; uppdatera inte den fasta klientreferensen/deploya inte en ny dashboardversion förrän den dokumenterade CORS-, Entra-inloggnings- och behörighetskontrollen är genomförd. Den privata snapshotpubliceringsmiljön kunde inte läsas via aktuell GitHub-integration vid denna kontroll; dess workflowstatus och publicering är därför inte verifierade.

**Nästa konkreta steg:** genomför säkerhets-/sekretessinventering av befintliga publika repos och granska beroenden för Pages innan beslut om målstruktur eller synlighet. Separat: återställ åtkomst till det privata project-manager-history-repot, verifiera dess snapshotworkflow och CORS-/autentiseringsgrindar och uppdatera därefter dashboardens snapshot på ett append-only sätt utan att skriva över äldre snapshots.


## 2026-11-23 – National ÄJO row-level comparison verified

The national collector and immutable snapshot archive remain owned by `dahlinrobert-lgtm/alg-grasmyr`; Skog does not create a parallel collector. [alg-grasmyr PR #83](https://github.com/dahlinrobert-lgtm/alg-grasmyr/pull/83) was merged on 2026-11-23 (merge commit `bec3edb2f2cee4c1122b6b38e105ae842c26bd0a`).

The read-only row-level audit compared all 129 ÄFO snapshot pairs for 2026-11-21 and 2026-11-23 using the portal `drillDownToAjoReport` ID scoped by `afo_id`. [GitHub Actions run 45283539790](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/45283539790) passed and uploaded artifact 14870128151.

Verified: 3,237 raw ÄJO rows on each date; 2,841 unchanged; 396 rows with one or more changed attributes; zero added and zero missing portal IDs. `ShotTotal` changed on 378 rows. `FinishedReporting` changed on 42 rows (41 `Nej`→`Ja`, one `Ja`→`Nej`). Dashboard cumulative `ShotTotal` rose by 972 (56,715→57,687), while `AssignedTotal` remained 79,704. These are cumulative season-report differences, not individual kill events or exact dates. The report confirmed that source snapshots were not modified.

The audit implementation, tests and run instructions are documented in [alg-grasmyr NATIONAL_AJO_ROW_DIFF.md](https://github.com/dahlinrobert-lgtm/alg-grasmyr/blob/main/docs/NATIONAL_AJO_ROW_DIFF.md). Missing rows are classified as unconfirmed absences, never as deletions. No Skog worker, customer feed or alerts are enabled.

**Next concrete step:** continue scheduled/controlled national snapshots and compare later dates using the same immutable row-level audit. Separately review the existing rights evidence for exact commercial/customer-display scope before any product integration. Do not interpret cumulative differences as event-level harvests.


## 2026-11-24 – Project Manager: drift-, täcknings- och källriskvy under utveckling

En separat staging-implementation finns i det privata repot [skogskoll-project-manager-history PR #52](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/52). Den utökar Project Manager-källvyn med explicit driftklassificering, geografisk täckning och risk-/kontinuitetsprofil per source_id.

Viktiga skydd:
- Fullständigt verifierad drift kräver exakt koppling till workflow, explicit produktionsstatus och scope samt minst två lyckade, kompletta och jämförbara körningar.
- Saknade uppgifter visas som okända/ej bedömda; inga servergränser eller täckningsnivåer får antas.
- Riskprofilen ska omfatta anropsintervall, samtidighet, sidstorlek, timeout, retry/backoff, kända servergränser, felpolicy och återhämtning.
- Vid driftstörning bevaras senaste kompletta snapshot. Partial/failed får inte skapa falska borttagningar; återhämtning ska vara kontrollerad och idempotent.

PR #52 ligger i privat staging-repo. Profilregistret är initialt tomt eftersom källspecifika servergränser, anropsbudgetar och återhämtningsbeteenden ännu inte har verifierats. CI för Python-enhetstester, JavaScript-syntax och syntetiska append-only-tester passerade på kodcommit 2f7464dcf3149b3d9ec82ba99d8fd982ea185109; en senare ändring uppdaterade endast profilmodellens dokumentation. PR är öppen och inte mergad.

Ingen Azure-publicering, latest pointer, GitHub Pages-deploy, auth/CORS-ändring eller ändring av befintlig produktionsdashboard har gjorts. Befintlig snapshot och manuell publiceringsgrind är oförändrade.

**Nästa steg:** granska och mergea staging-PR efter kodgranskning. Därefter koppla faktiska källor till exakta workflows och dokumentera risk-/kontinuitetsprofiler från API-dokumentation, leverantörsvillkor, befintlig kod och kontrollerad driftsevidens. Först därefter kan en ny komplett inventering och separat manuellt godkänd Azure-publicering ge dashboarden nya uppgifter.
## 2026-11-24 – Mobilappspublicering registrerad i projektbackloggen

GitHub issue [#573](https://github.com/dahlinrobert-lgtm/Skog/issues/573) och backloggpost PM-024 registrerar kommande arbete för att förbereda Skogskoll för Google Play och Apple App Store. Detta är planering/kravinsamling, inte ett beslut att börja bygga eller publicera.

Omfattningen inkluderar beslut om juridisk utgivare och kontoägare, read-only inventering av befintlig frontend, jämförelse av PWA/Capacitor/React Native, butikarnas integritets-, behörighets-, kontoraderings- och granskningskrav, testning samt drift och releaseförvaltning. Tidigare angivna butikskontoavgifter (Google Play 25 USD engångsvis, Apple Developer Program 99 USD/år) är endast preliminära budgetvärden och måste verifieras mot officiella aktuella villkor före registrering eller betalning.

Nästa konkreta steg är att inventera aktuell Skogskoll-frontend, mobilanpassning, auth, kartor och notifieringsflöden. Ingen utvecklarkontoregistrering, ny produktionsaktivering eller kundavisering ska ske som del av detta planeringssteg. Se [PROJECT_BACKLOG.md, PM-024](PROJECT_BACKLOG.md).


## 2026-11-24 – PM-027 arkitekturpassning och read-model-inventering

PM-027 är P0. Inventering mot aktuell Skog `main` och privata `skogskoll-project-manager-history` verifierar att det redan finns en repo-/workfloworienterad projektinventering, ett källregister med operativa fält, en daglig schemalagd inventory-workflow i det privata repot samt en separat manuell Azure-publisher med run-scopade snapshots och manifest. Den första Azure-publiceringen (`44958916377`, publisher run `44959260856`) verifierades byte-för-byte i samma workflow enligt det privata repots driftdokumentation.

Den befintliga projektledarinventeringen visar de senaste 20 workflow-körningarna per repo och läser källregistrets kadens, geografi och operations-fält. Den visar däremot inte ett verifierat senaste komplett snapshot per `source_id`/produkt/lager. Ingen generell source-to-workflow/manifest/snapshot-koppling har ännu verifierats. Azure-publishern är dokumenterad som manuell och run-scopad; den första publiceringen bevisar inte en återkommande daglig publicering. Skogs Project Manager-klient använder en fast Blob-referens och har schema-/freshness-/partial-kontroller, men live Azure-innehåll och webbläsarens Entra/CORS-flöde kunde inte verifieras genom GitHub-integrationen.

**Arkitekturval:** utöka befintlig privat collector/read-model och befintlig Azure snapshot/publisher efter kontraktsdesign. Återanvänd `data-platform/config/sources.yml` som auktoritativ källa till source/product/layer-identitet och källägda manifest/snapshots som evidens. Ingen parallell collector eller historikmodell.

**Nästa konkreta steg:** inventera exakta manifest-/snapshotindexformat för prioriterade befintliga källflöden; definiera versionsstyrd source-to-workflow-mappning och minsta normaliserade rapportkontrakt. Därefter implementera en read-only adapter med syntetiska tester för success, partial, failed, stale och unknown. Ingen ändring av schema, publicering, behörighet eller kundflöde är godkänd i detta inventeringssteg.


## 2026-11-24 – PM-027 källmanifest- och snapshotformat inventerade

Fortsatt read-only-granskning av Skog `main` identifierade konkreta format för:
- Skogsstyrelsens avverkningsanmälningar: `latest.json` manifest med scope, före/efter-ID-inventering, count, complete_scan, SHA-256 och gzip-GeoJSON-referens; workflow manuell och Gräsmyr 10 km pilot.
- Samråd: gzipade tidsstämplade snapshots samt `samrad_latest.json`; payload har source_id, scope_hash, per-lager status/paging/counts. Daglig workflow. Inget separat snapshotfil-SHA-fält i det granskade payloadkontraktet.
- Torvkarta/SIS: veckovis `geodata_timeline` JSON-snapshot, NPZ-sampel, metadata-/pixelhash och append-only events. Per-tjänst status; samplebaserat change detection, inte nationell full rasterdump.
- Länsstyrelsens diarier: append-only JSONL manifest per försök och immutable JSONL snapshot per county/phrase/interval. Fullständighet kräver paging och källtotal/unik-ID-reconciliation; delkörning är inte nationell fullständighet.
- Trafikverket Miljöwebb: datumpartitionerat manifest med per-lager antal, geometri/ID-fält, filreferens, storlek och SHA-256.
- Event bundle schema är en separat semantisk händelse-/evidensmodell, inte ersättning för råsnapshotmanifest.

**Viktig slutsats:** PM-027 behöver en källspecifik adapter/mapping, inte ett nytt universellt snapshotarkiv. Normaliserad read model måste behålla lager-/tjänstgranularitet, scope, source-specific completeness basis, run-/manifest-/snapshotreferenser och null/unknown där underlag saknas. Latest attempt och latest complete snapshot hålls åtskilda.

**Nästa steg:** skapa versionsstyrd mapping mellan source_id, produkt/lager, workflow, manifest locator och scope. Implementera därefter read-only adapter för avverkningsanmälningar och Samråd först, med fixtures och tester för complete/partial/failed/stale/unknown. Ingen ny snapshotlagring eller ändring av källinsamling.


## 2026-11-24 – PM-027: formell kontraktsdesign uppskjuten

Efter att ha granskat aktuell `main` i Skog och den privata `skogskoll-project-manager-history` är arbetsordningen justerad. Ett minsta rapportfältförslag finns redan i `PROJECT_BACKLOG.md`, men formell versionsstyrd kontraktsdesign bedöms vara för tidig innan den befintliga read modellen har prövats mot riktiga källmanifest.

**Verifierat i projektledarrepot:** `scripts/collect_github.py` samlar repo-/issue-/PR-/workflowmetadata och läser `data-platform/config/sources.yml` som `source_registry`. `data/workflow_metadata.json` klassar workflow paths. `scripts/validate_inventory.py` validerar inventorypayloaden. `scripts/append_history.py` och `docs/HISTORY_FORMAT.md` avser projektinventeringens append-only-historik, inte ett universellt kontrakt för källsnapshots. Dashboarden visar källregisterstatus och senaste 20 workflow-körningarna per repo; en verifierad koppling från varje source/product/layer till senaste kompletta källsnapshot saknas fortfarande.

**Nästa konkreta steg:** en avgränsad read-only genomförbarhetsprototyp i befintlig collector/read model för Skogsstyrelsens avverkningsanmälningar och Samråd. Använd befintliga källmanifest/snapshotformat och explicit workflow-/scope-evidens. Ingen ny collector, snapshotlagring, historikmodell, schedule, Azure-publicering eller kundfunktion. Unknown ska förbli unknown; latest attempt och latest complete snapshot ska hållas isär.

**Beslutspunkt:** efter prototypen avgörs om en liten utökning av befintlig payload räcker eller om ett separat versionsstyrt kontrakt behövs. Kontraktsdesign ska alltså inte vara ett självständigt förarbete innan denna konkreta prövning.


## 2026-11-24 – Projektledarens dagliga inventory-schema säkrat

I det privata repot `dahlinrobert-lgtm/skogskoll-project-manager-history` är PR [#55](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/55) mergad (commit `ccda5189e83deec96df5f0262412208fe1fdb3a3`).

- Inventory-workflowet använder en enda GitHub Actions-trigger kl. 07:17 med tidszonen `Europe/Stockholm`. Den tidigare dubbla UTC-triggern och exakta lokala entimmesgrinden är borttagna, så försenad start leder inte längre till att insamlingen hoppas över på grund av klockslaget.
- Schemalagda körningar kan enligt GitHubs dokumentation fortfarande försenas eller tappas vid hög belastning. Schemat är flyttat från hel timme, men faktisk körning och artifact måste fortsatt verifieras.
- Collector-jobbet har endast `contents: read`. Issue-sidoeffekten ligger i separat jobb med `issues: write`; manuella körningar har den avstängd som standard och kräver explicit `manage_alert_issue=true`.
- PR-CI passerade: Project manager tests run `45440389309` och Synthetic append-only tests run `45440389414`.

**Kvarstående:** ingen live inventory-körning eller nytt artifact efter merge är verifierat. GitHub-integrationen i denna session kan läsa workflow-runs och artifacts men erbjuder inte dispatch av workflow. Starta därför en manuell körning från projektledarrepots `main` via GitHub Actions, lämna `manage_alert_issue` avmarkerad och granska artifact innan PM-027:s två källor och dashboard verifieras. Ingen Azure-publicering, källskrivning eller kundavisering ingår.


## 2026-11-24 – PM-027 collectorimport korrigerad och mergad

I det privata projektledarrepot [skogskoll-project-manager-history PR #58](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/58) är importfixen för PM-027-adaptern mergad till `main` i commit `02e2ee876bf2a8293d8c7ab2ad0600c35a750f44`.

Collector använder nu paketrelativ import när den körs som modul och syskonimport som reserv när workflowet kör `python scripts/collect_github.py`. Regressionstestet reproducerar direkt skriptkörningsmiljön genom att lägga `scripts/` på `sys.path`, importera collector-modulen utan paketkontext och verifiera att befintlig `collect()`-väg faktiskt kopplar in adapterevidensen.

Verifiering:
- Korrigerad PR-CI: Project manager tests [45442219024](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45442219024) och Synthetic append-only tests [45442219569](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45442219569) passerade.
- Post-merge main-test: [45442304488](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45442304488) passerade.
- Tidigare manuella inventory-försök [45441579231](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45441579231) och [45440849681](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45440849681) misslyckades före denna korrigering (först dubblett i workflow-metadata, därefter importfel). De är inte live-verifiering av PM-027-adaptern.

**Kvarstående:** kör den befintliga read-only inventory-workflowen manuellt från projektledarrepots `main`. Lämna `manage_alert_issue` avmarkerad. Granska collector-status, fullständighet för aktiva projekt, source registry, de två `source_snapshot_evidence`-posterna (avverkningsanmälningar och Samråd) samt artifact. Latest attempt och latest complete snapshot ska fortsatt hållas isär; okänd evidens ska förbli `unknown`. Denna kodfix ändrar inte källinsamling, källrättigheter, Azure-publicering eller kundbeteende.

Ingen ny källstatus eller rättighetsbedömning följer av merge eller CI. Kundvisning och kommersiell användning förblir enligt källregistret oförändrade.


## 2026-11-24 – PM-027 live inventory #11 verifierad

Projektledarrepots [inventory run #11](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45443506944) är `completed/success` efter merge av PR #60. Collector rapporterade 3/3 aktiva projekt, 0 fel. Artifact [project-manager-inventory-45443506944](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45443506944/artifacts/14944607060) har laddats ned och granskats.

Verifierade resultat:
- Källregistret: 51 källposter, 14 operations-block, 37 utan operativ status; registerkontrolldatum 2026-11-18.
- PM-027-adaptern returnerade `status=success`; Skog Git tree var inte trunkerat.
- `skogsstyrelsen.harvest_notifications`: manifeststatus `manifest_complete` för Gräsmyr 10 km-pilot, 165 poster. Detta innebär inte nationell täckning. SHA-256 i manifestet är inte omräknad av adaptern.
- `skogsstyrelsen.samrad`: 24 daterade metadataidentifierade snapshots. Fullständighet, scope och punkt-/linje-/polygonantal är fortsatt `unknown`.
- `latest_attempt` var `unknown` för båda källorna, eftersom matchande workflows inte fanns bland de senaste 20 workflow-körningarna för repot. Det är en begränsning i lookup-fönstret, inte bevis för att körning saknas.
- Artifact uppladdades och dess SHA-256 digest var `256c010207f7719da4aa53e55c910f3dab63774e1db08c1b87d67007cb486fb8`. Alert-jobbet var överhoppat; inga källfeatures laddades ner.

PM-027 är därmed live-verifierad för befintlig read-only collector/read model och dess uttryckliga evidensgränser. Ingen rättighetsstatus, kommersiell användning, kundvisning eller kundfeed har ändrats.

**Nästa konkreta steg:** förbättra hämtningen av senaste matchande workflow-försök utan att skrapa all workflow-historik, därefter undersöka en liten separat Samråd-manifestfil med per-lager antal, paging och fullständighet. Behåll `unknown` där evidens saknas. Autentiserad dashboardvisning är inte verifierad av artifactkontrollen och ska testas separat.


## 2026-11-24 – PM-027 riktad latest-attempt-uppslagning mergad

Projektledarrepot [skogskoll-project-manager-history PR #62](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/62) är mergad i commit `c3f94216c07d2496e1a64cd44b739288e0682908`. PM-027-adaptern använder nu riktade read-only GitHub Actions-uppslag: lista workflow-metadata, matcha exakta konfigurerade workflow-sökvägar, hämta `per_page=1` för varje workflow-ID och välj senaste körning per källa. Den generella dashboardens latest-20-lista är oförändrad.

Saknat workflow eller tom körningshistorik ger fortsatt `unknown`. API-fel och felaktiga svar failar adaptern stängt så inventory blir partiell. Inga källors feature-data hämtas, inga källrepon skrivs och inga rättighets- eller kundvisningsstatusar ändras.

Verifierade tester på PR-commit `7573a7c87c975e93534c52b8bc3d3ae795055ab2`: [Project manager tests #45449073568](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45449073568) och [Synthetic append-only tests #45449073704](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45449073704) passerade. Post-merge [main tests #45449310070](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45449310070) passerade.

**Nästa konkreta steg:** kör den befintliga manuella read-only projektinventeringen från projektledarrepots `main`, lämna `manage_alert_issue` avstängd och granska artifactet. Verifiera `latest_attempt` för både `skogsstyrelsen.harvest_notifications` och `skogsstyrelsen.samrad` mot exakta workflow-run-ID:n. Om inget matchande workflow/run finns ska `unknown` bevaras. Liveinventering efter ändringen är ännu inte genomförd/verifierad.


## 2026-11-24 – Länsstyrelsernas eldningsförbud: metadata-connector förberedd

Ny källpost `lansstyrelsen.fire_ban` har lagts till i `data-platform/config/sources.yml` på branch `feat/lansstyrelsen-fire-ban-connector`, tillsammans med en manuell read-only metadata-inspektör:
`data-platform/scripts/inspect_lansstyrelsen_fire_ban_service.py`.

Källan är Länsstyrelsernas externa WebbGIS **LST Eldningsförbud i skog och mark (EXT)**. Metadata-ID `53514d5d-b1ea-4162-bc56-58e496f0f4f7`. FeatureServer:
https://ext-geodata-nationella-visning.lansstyrelsen.se/arcgis/rest/services/LST/LST_eldningsforbud_EXT/FeatureServer

Användarens metadata-skärmbild visar revision 2026-08-26, underhåll årligen/kontinuerligt, fem statusvärden och att inga användnings-/åtkomstvillkor anges i metadata. Maskinläsbar metadata, exakt lagerstruktur, fält, geografisk täckning, stabil identitet, paginering och villkor är ännu inte verifierade. Status är därför fail-closed: åtkomst ej verifierad, snapshots ej startade, historik ingen, kommersiell användning okänd, kundvisning ej bedömd.

Connectorn hämtar endast service- och lager/tabellmetadata, sekventiellt med timeout och säkerhetstak. Den frågar inte efter feature-poster eller geometrier och skapar inga snapshots. Ingen schemaläggning/workflow har lagts till.

**Användarbeslut:** schemaläggning och operativa snapshots får tidigast börja om två månader, satt till 2027-01-24. Före det datumet kan endast manuell metadata-inspektion och teknisk förberedelse göras. Första operativa snapshot ska bli tyst baslinje utan historiska larm. Saknad information/”ej angivet” får aldrig tolkas som inget eldningsförbud.

**Nästa steg efter PR:** granska och merg:a connectorn, kör därefter den manuella metadata-only-proben när endpointen är åtkomlig. Uppdatera sedan dokumentationen med faktiska lager-/fält-/scope-/pagineringresultat. Vänta med featurehämtning, schemaläggning och snapshots till tidigast 2027-01-24 och separat godkännande.


## 2026-11-24 – Eldningsförbud metadata-connector mergad

Skog PR [#590](https://github.com/dahlinrobert-lgtm/Skog/pull/590) är mergad i main (merge commit `ea5e65a947c239d7100b15171e4f532975ab7413`). PR-headens tre GitHub Actions-kontroller passerade: `test`, `validate` och `customer-ui-tests` (commit `fd44ea344d70ca7e7d02a71449b054703b3b5f01`).

Main innehåller nu:
- källposten `lansstyrelsen.fire_ban` i `data-platform/config/sources.yml`,
- manuell metadata-only connector `data-platform/scripts/inspect_lansstyrelsen_fire_ban_service.py`,
- tester `tests/test_inspect_lansstyrelsen_fire_ban_service.py`,
- uppdaterad datakälle- och statusdokumentation.

**Runtime-status:** connectorn är inte körd mot FeatureServer ännu. Ett försök att öppna den direkta REST-metadataadressen via tillgänglig webbläsarhämtning gav inte åtkomst. Därför finns ännu inga verifierade liveuppgifter om lager-ID:n, fält, extent/täckning, objektidentitet, maxRecordCount eller paginering. CI verifierar kod/tester och register, inte extern endpoint.

**Nästa konkreta steg:** kör manuellt från en miljö med nätverksåtkomst:

    python data-platform/scripts/inspect_lansstyrelsen_fire_ban_service.py --out /tmp/lansstyrelsen-fire-ban-metadata.json
Granska resultatet och uppdatera `SKOGSKOLL_DATA_OVERVIEW.md` och källregistrets evidens först när de faktiska metadataresultaten finns. Behåll källstatus fail-closed tills dess.

Ingen feature-query, geometrihämtning, snapshot, schemaläggning eller kundvisning är aktiverad. Enligt användarens beslut får schemaläggning och operativa snapshots tidigast övervägas 2027-01-24, efter separat beslut. Första operativa snapshot ska vara en tyst baslinje utan historiska larm.


## 2026-11-24 – Älgdata: öppna data-villkor preciserade

Länsstyrelsen Västerbottens officiella öppna data-sida beskriver Älgdata som statistik över fällda älgar och inrapporterad avskjutning, anger att databasen får användas helt fritt, att villkor saknas och att formatet är Microsoft XLSX. Samma uppgift har kontrollerats på Länsstyrelsen Stockholm och Jämtland. Detta ger starkt stöd för fri återanvändning av den publicerade statistiken, inklusive historisk jämförelse, bearbetning, kommersiella analyser och kundvisning inom statistikens scope. Attribution anges inte som villkor; källhänvisning rekommenderas ändå.

**Viktig avgränsning:** detta villkorsbesked dokumenterar inte portalens interna API som ett stabilt automatiseringsgränssnitt, dess anropsfrekvens eller SLA. Innan högfrekvent/produktionskritisk maskinhämtning bör Länsstyrelsen bekräfta den tekniska hämtvägen. JaktAdm-geometrier är en separat produkt och omfattas inte automatiskt av Älgdata-statistikens villkor.

Se [rättighetsgranskningen](source-rights-reviews/2026-11-16-lansstyrelsen-elk-afo.md), avsnitt 5. Nästa konkreta steg: begär ett kort tekniskt besked från Länsstyrelsen om återkommande maskinell hämtning via den använda statistikportalen/API-vägen och eventuella frekvensbegränsningar. Ingen kod, worker eller kundfeed aktiveras i detta dokumentationssteg.



## PM-029 – Projektledarens uppdateringskadens (beslut 2026-11-24)

Användaren har godkänt följande målbild för den privata projektledarsidan:
- Europe/Stockholm, vardagar 16.00–01.00: read-only GitHub-inventering var femte minut.
- Helger 10.00–01.00: read-only GitHub-inventering var femte minut.
- Övrig tid: inventering en gång per timme.
- Webbläsaren kontrollerar efter ny publicerad snapshot varje minut under de aktiva tiderna och en gång per timme övrig tid.

Detta är ett beslutat schema, inte implementerad eller verifierad drift. Befintlig arkitektur ska återanvändas: read-only collector och validator i `skogskoll-project-manager-history`, separat OIDC-publisher med containerbegränsad Azure-behörighet, privata run-scopade snapshots och autentiserad Entra/MSAL-läsare. Ingen publik projektdata, containerlistning i browsern eller parallell collector.

Viktiga nulägesfynd:
- Inventeringsworkflowet kör för närvarande dagligen 07.17 Europe/Stockholm.
- Azure-publishern är manuell och skriver run-scopade snapshots/manifest; ingen latest-pointer eller schemalagd publicering är verifierad.
- Pages-konfigurationen i Skog pekar på snapshot `45002255351`, medan staging-konfigurationen i det privata projektledarrepot pekar på `44958916377`. Referenserna måste jämkas genom en säker latest-mekanism, inte genom att hårdkoda ytterligare run-ID.
- Den publicerade browserklienten saknar automatisk polling.
- GitHub Actions schematriggers kan försenas eller tappas; actual run/artifact freshness måste kontrolleras.

Nästa konkreta arbetssteg:
1. I det privata projektledarrepot: implementera/testa en DST-säker tidsgrind (Europe/Stockholm), femminuterskadens i aktiva fönster och timkadens övrig tid. Undvik att alert-jobbet får onödiga issue-sidoeffekter vid varje femminuterskörning.
2. Lägg till en atomiskt publicerad latest-manifest/pekare först efter komplett validering och byte-for-byte read-back; behåll alla run-scopade snapshots oförändrade.
3. Uppdatera den publicerade Pages-klienten att kontrollera pekaren enligt minut-/timkadensen och endast läsa ny snapshot vid ändrat run-ID. Behåll Entra-autentisering och fail-closed-visning.
4. Testa midnatt, veckodagsgräns, helg, sommar-/vintertid, parallella körningar, misslyckad/partial insamling, saknad pekare, stale data och återhämtning.
5. Genomför liveverifiering av Azure CORS/RBAC/browser read före aktivering. Uppdatera PM-029 och denna handover med faktisk evidens efter varje steg.

Dokumentationsbedömning: PM-029 är registrerad i `docs/PROJECT_BACKLOG.md`. Källstatus och datakälleöversikt behöver inte ändras eftersom inga källor, källrättigheter eller datainsamlingsflöden har ändrats.


## 2026-11-24 – Lokal miljöinventering och befintlig Windows-lagringsinventering

**Verifierat nuläge:**
- Lokal miljöinventering är genomförd i avgränsade steg. Windows 10 Home/build 26200, Windows PowerShell 5.1.26100.9818, Git 2.56.0.windows.4, Python 3.12.10 och 3.15.2 samt Node.js/npm identifierades.
- Python 3.12 är den fungerande Skog-miljön vid kontrollen: 42 installerade paket, alla åtta direkta krav i `requirements.txt` uppfyllda, `pip check` utan fel. Python 3.15 har 8 paket och saknar minst Shapely i no-index-kontrollen av projektkraven. Ingen virtuell miljö hittades i Skogs projektträd.
- Lokala Git-repon: Skog på `main` med 34 ospårade poster och bear-data på `audit/nvr-rt90-coordinate-recovery` med 15 ospårade poster. Inga spårade ändringar rapporterades. Ospårade data/skript ska bevaras tills de klassificerats.
- Avgränsad skanning fann 3 107 filer i `data` (cirka 702,86 MiB), 11 filer i `data-platform`, 3 analys-CSV i `road_network_endpoint_analysis`, 2 154 filer i `data/viltdata` och 1 fil i `data/police_events/external_import`. Detta är inte en fullständig diskinventering.
- Befintlig Windows Task Scheduler-aktivitet `Skogskoll - local storage inventory` kör dagligen kl. 21:00 med `powershell.exe` och `scripts/inventory-local-storage.ps1`. Senaste kontrollerade körning 2026-11-23 21:00:01 hade resultatkod 0 och 0 missade körningar. Nästa körning vid kontrollen var 2026-11-24 21:00.
- Schemalagda parametrar: standardrötter och standardoutput; `-IncludeRemovableDrives` aktiv; `-HashFiles` inaktiv. Inga anpassade rötter/outputkataloger. Ingen aktivitet eller fil ändrades.

**Kodgranskning – öppna risker:**
- `Get-ChildItem -Recurse -ErrorAction SilentlyContinue` kan dölja underkatalogfel.
- `missing` skapas utan krav på komplett inventering.
- Förra och nuvarande root-set jämförs inte; ändrat scope kan ge falska bortfall.
- JSON-rapporter innehåller dator-/användaridentitet och fullständiga lokala sökvägar.
- Resultatkod 0 är inte bevis på fullständig inventering eller filintegritet.

**Projektledare:** Issue [#597](https://github.com/dahlinrobert-lgtm/Skog/issues/597) skapad med mål, risker och acceptanskriterier. Skog är aktivt i projektledarens register och dess collector läser öppna issues. Den befintliga Project Manager-webbklienten visar `open_work_items`; issue #597 bör visas efter nästa kompletta inventory och publicerade dashboard-snapshot. Ingen webbklientkod eller publicering ändrades här.

**Nästa konkreta steg:**
1. Läs senaste lokala inventeringsrapporten från den faktiska outputkatalogen och kontrollera roots, errors, antal och tidigare snapshot.
2. Utforma fail-closed-status per rot och root-set-jämförelse i `inventory-local-storage.ps1`; `missing` får bara beräknas mellan kompletta jämförbara inventeringar.
3. Lägg till tester för nekad katalogåtkomst, partiell inventering, ändrat root-set, baseline och komplett jämförbar körning.
4. Behåll daglig Task Scheduler-konfiguration, read-only-egenskaper och tidigare rapporter. Ingen SHA-256-aktivering eller schemaläggningsändring utan separat beslut.

**Dokumentationsstatus:** Documented för inventeringsnuläge och riskbedömning; implementation är öppen via issue #597.


### PM-029 – implementation update 2026-11-24

Den första runtime-delen är nu mergad i det privata projektledarrepot `dahlinrobert-lgtm/skogskoll-project-manager-history`.

- PR #66: https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/66
- Merge commit: `1317798385eff9a9eafd3998b1d27b36a77fb75a`.
- `.github/workflows/project-manager-inventory.yml` triggar nu en lättviktig schedule-gate var femte minut i `Europe/Stockholm`.
- `scripts/schedule_gate.py` använder `zoneinfo` för att avgöra om read-only collector ska köras var femte minut under vardagarnas 16.00–01.00 och helgernas 10.00–01.00, eller endast vid hel timme övrig tid.
- Alert-jobbets `issues: write` är separat och schemalagt endast vid hel timme. Manuella dispatchar hanterar inte ärenden om inte `manage_alert_issue=true` uttryckligen väljs.
- Collector behåller `contents: read`, separat read-only-token och run-scoped artifact. Ingen Azure-publicering, latest-pointer eller browser-polling ingår ännu.

**Verifiering:** Merge-commitens main-run #117 (Actions run 45483671689) passerade. Python-enhetstester och dashboardens JavaScript-syntaxkontroll är gröna. En tidigare testkörning hittade ett felaktigt UTC-testvärde för helggränsen; testet korrigerades före merge. Detta verifierar kod och testsvit, inte långvarig faktisk schedule-drift. GitHub schedule events kan försenas eller tappas; kadensen är inte en SLA.

**Nästa konkreta steg:** bygg och testa den separata OIDC-baserade Azure-publiceringen i projektledarrepot. Publicera först immutable run-scoped snapshot och manifest efter komplett inventory-validering och read-back. Inför därefter en skyddad latest-pekare som endast flyttas efter verifierad publicering. Efter det uppdateras Pages-klienten med autentiserad polling och tydlig freshness/stale-status. Behåll senaste kompletta snapshot vid partial/failed och bevara historiska snapshots.


### PM-029 – Azure-publicering och latest-pekare mergad 2026-11-24

Den andra runtime-delen av PM-029 är nu mergad i det privata projektledarrepot `dahlinrobert-lgtm/skogskoll-project-manager-history`.

- PR #68: https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/68
- Merge commit: `44c2bfa73b14193c7d7fb364084b69c791819ca8`.
- Main CI run #45486205149 passerade Python unit tests och dashboardens JavaScript-syntaxkontroll.
- Publiceringsworkflowet triggas automatiskt efter avslutad inventory-workflow via `workflow_run`, och behåller manuell dispatch som operatörsväg.
- Källkörningen måste vara lyckad, färdig, komma från exakt inventory-workflow på `main` i rätt repo och ha ett enda namngivet/oexpirerat artifact. Gate-tick utan inventory-artifact hoppas över.
- Payload och deterministiskt manifest lagras run-scopat. Byte-för-byte read-back krävs innan `latest.json` uppdateras. Äldre run får inte flytta latest bakåt; samma run kräver matchande manifestreferens och payload-SHA-256.
- Befintlig OIDC-identitet och privat Azure Storage återanvänds. Ingen anonym blobåtkomst, containerlistning, källfeaturedata eller kunddata införs.

**Verifieringsgräns:** merge och CI är verifierade. Automatisk trigger efter en verklig schemalagd inventory-run, OIDC/RBAC, Azure-upload/read-back, latest-pekarens liveinnehåll samt Entra/CORS/browserläsning är ännu inte verifierade. Ingen browser-polling är implementerad eller aktiverad.

**Nästa konkreta steg:** invänta nästa lyckade inventory-run på `main`; verifiera att publishern triggas och att payload, manifest och `latest.json` läses tillbaka korrekt i privat Azure. Testa också att partial/failed-run inte kan flytta latest. Först därefter implementeras autentiserad Pages-polling mot latest-pekaren och dashboardens freshness/stale-visning.


## 2026-11-24 – Fail-closed lokal lagringsinventering mergad

PR [#600](https://github.com/dahlinrobert-lgtm/Skog/pull/600) är mergad i `main`, merge commit `670b8dd5cfad60f7a1eb0a26ef1c91e2921bb599`. Issue [#597](https://github.com/dahlinrobert-lgtm/Skog/issues/597) stängdes automatiskt vid merge.

**Implementation i main:**
- `scripts/inventory-local-storage.ps1` producerar schema 2.0 med `inventory_status`, `comparison_status`, `comparison_reason`, rotstatus och antal rötter/kataloger/filer/fel.
- Enumereringsfel fångas. Saknade rötter behålls i scope och kan inte tyst försvinna ur jämförelsen.
- Diff beräknas endast när aktuell inventering är komplett, föregående schema 2.0-rapport är komplett och rotuppsättningen är identisk. Annars undertrycks diffen.
- Schema 1-rapporter är avsiktligt icke-jämförbara och ger en tyst baseline.
- PowerShell 5.1-parsning och regressionstest passerade i [Actions run 45486453158](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45486453158). Testfallen täcker baseline, komplett jämförelse, ändrat rot-set och saknad rot.

**Viktiga kvarstående begränsningar:**
- ACL-test med nekad åtkomst till en underkatalog saknas; befintligt partielltest använder en saknad rot.
- JSON-rapporten har inte längre dator-/användaridentitetsfält, men innehåller fortfarande fullständiga lokala filsökvägar. Markdownrapporten innehåller datornamn. Rapporterna ska hållas lokalt och inte publiceras utan separat granskning.
- Den nya versionen är inte manuellt körd på användarens dator. Task Scheduler-aktiviteten, dess dagliga 21:00-schema, removable-drive-inställning och SHA-256-inställning har inte ändrats.

**Nästa konkreta arbetssteg:**
1. Bevara en kopia av lokalt `scripts/inventory-local-storage.ps1` och hela rapportmappen innan lokal uppdatering.
2. Uppdatera den lokala arbetskopian från `main` och kör skriptet manuellt en gång. Ändra inte Task Scheduler och aktivera inte `-HashFiles`.
3. Granska schema 2.0, samtliga rotstatusar, `error_count`, `comparison_status` och `comparison_reason`. En första schema 2.0-körning ska vara baseline; äldre schema 1 ska inte skapa historiska missing-händelser.
4. Lägg till ett isolerat ACL-regressionstest för nekad underkatalogåtkomst och utred minimering av filsökvägar/datornamn i lokala rapporter.
5. Efter godkänd manuell kontroll: låt befintlig schemalagda aktivitet vara oförändrad och verifiera en senare schemalagd körning.

**Dokumentation:** `docs/STORAGE_INVENTORY.md`, `docs/PROJECT_BACKLOG.md` och denna handover uppdateras i dokumentations-PR efter implementationens merge. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms inte behöva ändras: inga källor, källrättigheter eller datainsamlingsflöden ändrades.


## 2026-11-24 – PM-030: lokal lagringsinventering schema 2.1 mergad

**GitHub main:** PR [#604](https://github.com/dahlinrobert-lgtm/Skog/pull/604) är mergad i commit `a08163a8bee42848ed27d76c381103105fed9d7d`. Föregående delar: PR #600 (fail-closed schema 2.0) och PR #603 (ACL-test för nekad underkatalog) är också mergade. Main Actions [run 45491349781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45491349781) har genomfört Windows PowerShell 5.1-parsning och regressionstester med success på jobbet; kontrollera workflowets slutliga conclusion om körningen fortfarande var in progress vid dokumentationstillfället.

**Schema 2.1:** JSON-/Markdownrapporter innehåller `root_id` och relativa sökvägar i stället för absoluta lokala sökvägar; datornamn har tagits bort. `root_id` är SHA-256-baserad och deterministisk för samma rot, alltså pseudonymisering snarare än anonymisering. Filnamn och relativa katalogvägar finns kvar. Schema 2.0 och äldre rapporter är icke-jämförbara; första schema 2.1-körningen blir tyst baseline. Jämförelse kräver kompletta rapporter och identiskt root-ID-set.

**Kvarstående lokal driftsättning – ej genomförd/verifierad:** användaren har inte lämnat bekräftelse på backup av det lokala skriptet och hela rapportkatalogen. Fastställ först den faktiska rapportkatalogen; kopiera den separat till en backupplats utanför katalogen. Bevara alla lokala ospårade filer. Uppdatera därefter lokal main-kopia, kör skriptet manuellt och granska schema 2.1, rotstatus, error_count och `comparison_status=baseline`. Ändra inte Task Scheduler (dagligen 21:00, `-IncludeRemovableDrives`) och aktivera inte `-HashFiles`. Efter godkänd manuell körning: verifiera en senare schemalagd körning. Råa lokala inventeringsrapporter ska inte laddas upp till GitHub.

**Nästa konkreta arbetssteg:** invänta användarens backupkörning/output; verifiera att både skriptbackup och hela faktiska rapportkatalogen finns innan några lokala uppdateringskommandon körs. Därefter ge en säker, stegvis lokal uppdaterings-/baselineprocedur.

**Dokumentationsbedömning:** `STORAGE_INVENTORY.md`, `PROJECT_BACKLOG.md` och denna handover uppdateras i dokumentations-PR. `SKOGSKOLL_SOURCE_STATUS.md` och `SKOGSKOLL_DATA_OVERVIEW.md` är kontrollerade på main och lämnas oförändrade eftersom inga källor, källrättigheter eller insamlingsflöden ändrats.


## 2026-11-24 – PM-027 inventory #13 och Samråd-manifest

Projektledarrepots manuella read-only inventory [run #13](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45495087348) avslutades `completed/success`. Artifacten `project-manager-inventory-45495087348` granskades. Collector rapporterade 3/3 aktiva projekt, 0 fel; tester och dashboardens JavaScript-syntaxkontroll passerade. Det separata write-enabled alert-jobbet var `skipped`. Ingen kundwrite eller källrepo-skrivning utfördes.

Riktad latest-attempt-lookup visar:
- `skogsstyrelsen.harvest_notifications`: senaste matchande workflow är `.github/workflows/national-monitor.yml`, run [43881404640](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43881404640), `completed/failure`, 2026-11-16. Den andra konfigurerade workflow-sökvägen saknas. Senaste kompletta snapshot som adaptern kan verifiera är fortfarande Gräsmyr 10 km-pilotens manifest, 165 poster, 2026-11-22; inte nationell täckning. SHA-256 är källans manifestpåstående och räknas inte om av adaptern.
- `skogsstyrelsen.samrad`: senaste matchande workflow är `.github/workflows/collect-samrad.yml`, run [45454250815](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45454250815), `completed/success`, 2026-11-24. Jobbloggen redovisar 0 punkter, 11 linjer och 12 polygoner inom Gräsmyr-pilotens 10 km-scope. 20 linjeposter och 14 polygonposter hämtades i query-envelope; punkterna gav 0. Totalt 23 poster behölls inom scope. Alla 5 Samråd-tester och 6 händelsekedjetester passerade. Gzip-snapshoten var 401 176 byte och data-PR [#549](https://github.com/dahlinrobert-lgtm/Skog/pull/549) uppdaterades.
- Samråd-adaptern har fortsatt `latest_complete_snapshot=unknown`, eftersom nuvarande `samrad_latest.json` kombinerar manifestmetadata med featuredata och adaptern avsiktligt inte laddar ned den stora filen. Scope och lagerfullständighet är därför fortfarande okända i projektledarens read model. Körningsloggen är verifierad evidens för den enskilda körningen, inte en källtotalavstämning eller nationell täckning.

**Pågående ändring i denna gren:** `feat/samrad-small-snapshot-manifest` i Skog lägger till en separat liten `data/samrad_latest_manifest.json` med snapshotreferens, SHA-256 för den komprimerade snapshotfilen, scope-hash samt status och antal per punkt-/linje-/polygonlager. Geometrier som saknas eller inte kan behandlas räknas explicit och hindrar status `complete_for_configured_scope`. Manifestet anger `source_total_reconciled=false`; komplett betyder alltså endast paginerad och geometriskt klassificerad inom konfigurerat scope, inte verifierad mot en separat auktoritativ total. Tester och workflow-arkivering ingår. Detta är ännu inte mergat eller liveverifierat.

**Nästa konkreta steg:** granska och merge:a manifest-PR efter CI. Därefter uppdatera projektledarrepots befintliga PM-027-adapter att läsa endast den lilla manifestfilen, verifiera att refererad gzip-snapshot finns i Skog main-trädet och exponera per-lager evidens utan att ladda ned features. Kör därefter en ny read-only inventory och granska artifact. Behåll okända värden som unknown; manifestet ändrar inte källans kommersiella användning eller kundvisningsstatus.

**Dokumentationsstatus:** Documentation outstanding tills manifestimplementeringen är mergad och adapterintegrationen är liveverifierad.


## 2026-11-24 – Samråd small manifest och PM-027-adapter mergade

Båda beroendeimplementationerna är nu mergade:
- Skog PR [#606](https://github.com/dahlinrobert-lgtm/Skog/pull/606), merge commit `917fa445559413385a0c995d448c1203d0520c2a`: separat liten `data/samrad_latest_manifest.json`, per-lager pagination-/antal-/geometristatus, explicit räkning av saknad/felaktig geometri och SHA-256 av den skrivna gzip-snapshoten. `complete_for_configured_scope` kräver att alla tre lager är framgångsrikt paginerade och att samtliga hämtade geometrier kan klassificeras. `source_total_reconciled=false` bevaras.
- Projektledarrepo PR [#70](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/70), merge commit `9f27cc7b61761b09cba37bf84ccb7b24a6d45a5b`: PM-027-adaptern läser endast det lilla manifestet och Git-trädets metadata, kräver samtliga tre kompletta lager samt att refererad snapshot finns. Den laddar inte ned featuredata eller gzip-snapshot. SHA-256 exponeras som manifestets påstående (`checksum_verified_by_adapter=false`), inte som omräknad checksumma.
- Projektledarens post-merge CI [run 45497224654](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45497224654) passerade. PR-testet omfattade 75 Python-tester och JavaScript-syntaxkontroller.

**Liveverifiering återstår:** manifestfilen har ännu inte verifierats på Skog `main` efter en körning av produktionsworkflowet, och projektledarens nya adapter har ännu inte verifierats i en ny read-only inventory/artifact efter merge. Den senaste verifierade read-only inventory är fortfarande run #13 [45495087348](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45495087348), som föregick merge av dessa två PR:er. Ingen automatisk workflow-dispatch är tillgänglig i denna session.

**Nästa konkreta steg:** kör `.github/workflows/collect-samrad.yml` från Skog `main` för att skapa och verifiera `data/samrad_latest_manifest.json`. Kontrollera att manifestets status och per-lagerfält är rimliga och att snapshotreferensen finns. Kör därefter projektledarens read-only inventory från `main` med `manage_alert_issue` avstängd; granska artifacten och verifiera att Samråd exponeras som `manifest_complete_for_configured_scope` endast om manifestet klarar adapterns grindar. Om manifest saknas/är partiellt ska status förbli `unknown`.

**Dokumentationsstatus:** Documentation outstanding tills båda post-merge-körningarna och artifactgranskningen är klara. Rättighetsbedömning, nationell täckning och kundvisning har inte ändrats.


## 2026-11-25 – Viltdata första differensanalys verifierad

Två kompletta nationella Viltdata-snapshots från 2026-11-18 har jämförts: baslinje `20261118T204420Z` (Actions #44394070179) och senare observation `20261118T220720Z` (Actions #44408345762). Båda har 49 arter, 21 län, 550/550 statistikförfrågningar och 552 råfiler vars byteantal/SHA-256 har verifierats. Täckningen matchar exakt med 73 255 observationsnycklar per snapshot.

Resultat: 73 252 oförändrade och 3 ändrade observationer; inga tillkomna/saknade nycklar, inga nya värden, inga nya nollvärden och inga värden som blivit saknade. Alla tre ändringar avser Älg 2026: nationellt 18 158→18 163 (+5), län 7 1 025→1 026 (+1), län 17 2 014→2 018 (+4). De två länsdifferenserna summerar till den nationella differensen. Null (3 364) och explicita nollvärden (24 950) är bevarade separat.

Detaljer och reproducerbar körinstruktion: [docs/viltdata-kill-statistics-diff-20261118.md](viltdata-kill-statistics-diff-20261118.md). Första snapshoten är tyst baslinje; inga historiska larm har skapats. Original-artifacts och rådata har inte ändrats. GitHub Actions-artifacts är tidsbegränsade och inte permanent arkiv. Rättigheter för permanent lagring, bearbetning, kommersiell användning, kundvisning och distribution är fortsatt inte bedömda/godkända.

**Nästa konkreta steg:** invänta skriftligt rättighetsbesked för exakt Viltdata-statistikprodukt. Vid nästa manuella uttag krävs åter fullständigt manifest, 550/550 (dynamiskt enligt källmodell), råfilernas SHA-256/bytekontroll och jämförbar täckning innan diff. Ingen schedule, permanent arkivering eller kundvisning aktiveras.


## 2026-11-25 – Samråd-historik från daterade snapshots (PR #612 mergad)

- Separat branch `feat/samrad-snapshot-event-history` utökar den befintliga `scripts/build_harvest_event_bundle.py`; ingen parallell historikmodell eller nytt workflow införs.
- Byggaren läser de oföränderliga `data/samrad_snapshots/samrad_*.json.gz`-filerna. Varje komplett snapshot blir en `source_run` med daterad `snapshot_ref`; varje distinkt innehållsversion blir en `observation` som pekar på rätt gzip-snapshot.
- Kanoniska Samråd-händelser grupperas med befintliga Beteckn-/UUID-/källobjektsnycklar. `first_observed_at` och `last_observed_at` beskriver arkiverad observationstid. En post som saknas i ett senare uttag tas inte bort ur historiken och får ingen avslutsstatus.
- Historikbehörighet kräver `status=success`, tidsstämpel, scope-hash, alla tre lager, sidräknare och avstämda antal; saknad geometri och geometrifel måste vara noll. Partiella/okända snapshots hoppas över och används aldrig som frånvaroevidens. En oläsbar gzip-fil avbryter byggandet (fail-closed).
- Exakt identiskt snapshot dedupliceras. Oförändrade objektversioner dedupliceras enligt befintligt event-bundle-kontrakt; ändrat innehåll ger ny observation.
- Ändringen påverkar endast härledd event bundle. Rådata, daterade snapshots, insamlingskadens, kundvisning och aviseringar ändras inte.
- Status: PR #612 är mergad till `main`. Regressionstestets textassertion korrigerades i commit `1833f172` utan att ändra historiklogiken. Den mergade implementationen bevarar daterade snapshotreferenser och frånvarande poster utan att skapa avslutsstatus. Ändra inte källans rättighetsstatus på grund av denna tekniska historikförbättring.

## Samråd – historik och snapshotarkiv verifierade efter PR #613 (2026-11-25)

- PR [#613](https://github.com/dahlinrobert-lgtm/Skog/pull/613) är mergad till `main` 2026-11-25 16:20:51 UTC, merge commit `e224a7fd9102095059eb60e8293a4296ab79be3b`. Den uppdaterade snapshotgrenen innehöll daterat snapshot och härledd event bundle.
- Föregående push-körning [Collect Samråd pilot snapshots #47](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45650638344) hade lyckad insamling, tester och event-bundle-byggande men misslyckades i sista steget för create/update pull request. PR #613 och dess automation-branch hade ändå uppdaterats; PR:n mergades därefter manuellt.
- I den körningen rapporterade event-bundlen 26 arkiverade Samråd-snapshots, 21 Samråd-observationer och 21 Samråd-händelser. Regressionstesterna för tomt punktlager med 0 sidor passerade. Event bundle contract [#22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45650638711) och snapshot storage tests [#552](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45650638347) passerade.
- Snapshotmanifestet var `success` och `complete_for_configured_scope`, med points 0 poster/0 sidor, lines 9 poster inom scope/1 sida och areas 12 poster inom scope/1 sida. `source_total_reconciled=false`; detta är inte nationell avstämning.
- PR-merge gör snapshots och bundle beständiga i `main`; den bekräftar inte att Samråd-workflowets sista PR-skapandesteg fungerar felfritt. Följ upp nästa schemalagda/manuella körning och kontrollera särskilt det steget.
- Rättighetsstatusen ändras inte: teknisk åtkomst och historik är inte i sig godkännande för kommersiell användning, kundvisning eller vidare distribution.

**Nästa konkreta steg:** kontrollera nästa Samråd-körning efter merge, inklusive insamling, manifest, event-bundle och PR-automationen. Håll nationell täckning och kundrättigheter som separata öppna frågor.


## Samråd – PR-automation verifierad och run #48 arkiverad (2026-11-25)

- Efter att PR [#617](https://github.com/dahlinrobert-lgtm/Skog/pull/617) dokumenterat det tidigare arkivet kördes [Collect Samråd pilot snapshots #48](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45656496498) manuellt från `main` (commit `3b1f6a0ee03d078932225ed1c3a9429c323f95da`). Alla jobbets steg passerade, inklusive `Create or update Samråd snapshot pull request`.
- Loggen bekräftar att workflowet skapade data-PR [#619](https://github.com/dahlinrobert-lgtm/Skog/pull/619). Därmed är felet i sista PR-steget från run #47 inte reproducerat i run #48; run #48 verifierar att steget fungerar för denna körning.
- Run #48-manifestet: `success`, `complete_for_configured_scope`, scope hash `9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a`, `source_total_reconciled=false`. Gräsmyr-pilotens 10 km-scope: points 0 poster/0 sidor; lines 18 hämtade i envelope, 9 inom scope och 9 utanför; areas 14 hämtade, 12 inom scope och 2 utanför. Inga saknade geometrier eller geometrifel.
- Snapshot `data/samrad_snapshots/samrad_20261125T164133Z.json.gz`, 400 407 byte, manifest-SHA-256 `fe502340f2fc3301e9cb9bc486a0292867c0c8de6f83bd26befa8701c7876c5f`. Event bundle byggdes med 27 arkiverade Samråd-snapshots, 21 Samråd-observationer och 21 Samråd-händelser; totalt 186 observationer och 186 händelser i bundle.
- PR #619 granskades före merge. Den lade till en daterad råsnapshot och uppdaterade latest-filer samt härledd event bundle; tidigare arkiverade snapshots behölls. PR:n mergades 2026-11-25 16:44:28 UTC med merge commit `e4aaf853f4b16e79c4b744784dabd3bb3295d8e5`. Snapshoten finns verifierat i `main`.
- Detta verifierar endast den aktuella manuella körningen och pilot-scope. Det bevisar inte nationell täckning, avstämning mot källans totaler eller kommersiell/kundvisningsrätt. Källstatus och rättighetsbedömning ändras inte av att snapshoten har arkiverats.
- Historikprincipen kvarstår: saknade objekt i senare uttag får inte tolkas som avbokning, borttagning eller genomförd åtgärd.

**Nästa konkreta steg:** verifiera nästa schemalagda Samråd-körning, inklusive att workflowet skapar eller uppdaterar PR utan fel och att snapshot, manifest och event bundle är konsistenta. Granska data-PR:n före varje merge.


---

## Gräsmyr – reconciliation av monitoring run #604 mergad (2026-11-25)

- Reconciliation-PR [#623](https://github.com/dahlinrobert-lgtm/Skog/pull/623) är mergad till `main` 2026-11-25 17:04:57 UTC. Merge commit: `af0877f69bc1efa2975fcc161435b7133f56d03c`. PR #530 användes inte; dess äldre bas ersattes av en ny reconciliation från aktuell `main`.
- Publiceringen omfattar Gräsmyrs planerade snapshot från monitoring run #604 (163 objekt), completed snapshot och tillhörande analys-/vyfiler. Daterad planned snapshot: `data/snapshots/20261125T161908Z.json`; completed snapshot: `data/snapshots/completed_20261125T161924Z.geojson.gz`.
- Event bundle publicerades i både `data/harvest_event_bundle.json` och `docs/data/harvest_event_bundle.json`. PR-granskningen verifierade 4 source runs, 184 observationer, 184 händelser, 184 evidence-poster, 8 relationer och 163 kedjor; 21 Samråd-händelser och 163 planned-harvest-händelser. ID-unikhet, observationernas run-referenser samt relationers och kedjors event-referenser kontrollerades utan avvikelser. De två bundle-filerna var identiska.
- Samtliga tre Samråd source runs och den daterade snapshotreferensen `data/samrad_snapshots/samrad_20261125T164133Z.json.gz` finns med i den reconcilerade bundle-versionen. Historiska snapshots bevarades. Observationernas ursprungliga provenance-referenser behölls; händelsernas senaste geometri pekar på den senaste arkiverade snapshoten.
- Merge bevarar databaslinjen för Gräsmyr 10 km-piloten. Den innebär inte nationell täckning, fullständig nationell avstämning eller rättighetsgodkännande för kommersiell användning/kundvisning. Frånvaro i jämförbara uttag får inte tolkas som avbokning, borttagning eller utförd avverkning.
- **Verifieringsgräns:** manuell integritetsgranskning genomfördes före merge. PR #623 hade inga registrerade CI-statuskontroller i den tillgängliga kontrollen; ingen ny fullständig testsvit ska därför påstås ha passerat för just denna data-only PR.
- **Dokumentationsbedömning:** `Assessed – no update required` för `SKOGSKOLL_SOURCE_STATUS.md` och `SKOGSKOLL_DATA_OVERVIEW.md`: ingen källåtkomst, källomfattning, rättighet eller arkitektur ändrades. Denna överlämningsnotering dokumenterar däremot den nya beständiga snapshot-/event-bundle-publiceringen.

**Nästa konkreta steg:** kontrollera nästa schemalagda Gräsmyr-monitoringkörning och verifiera att planned/completed snapshots, analysfiler och event bundle publiceras konsistent ovanpå aktuell `main`. Behåll Samråd-historiken och jämför endast kompletta, jämförbara uttag. Granska eventuell data-PR före merge.

## Projektledarsidan – latest-snapshot-koppling mergad (2026-11-25)

PR [#626](https://github.com/dahlinrobert-lgtm/Skog/pull/626) är mergad till `main` 2026-11-25 kl. 17:13:38 UTC. Merge commit: `787482dc22c20d0742834f5c52876a844d59f73a`.

**Verifierad implementation på main:**
- `docs/project-manager/auth-config.js` pekar nu på Azure-containern och `latest.json`, inte längre på den fasta snapshoten `45002255351`.
- `docs/project-manager/app.js` hämtar den senaste publiceringspekaren, validerar schema och run-scopade blobreferenser, kontrollerar payloadens byteantal och SHA-256 samt observationstid innan den renderar data. Vid fel visas ingen projektdata.
- Sidan visar inventeringskörning och publiceringstid.
- `docs/project-manager/index.html` har versionsparametrar för cache-busting.
- `.github/workflows/project-manager.yml` inkluderar dashboardfilerna i relevanta triggers och kör Node syntaxkontroll.
- `docs/PROJECT_STATUS.md` innehåller rotorsak, implementation och verifieringsgräns.

**CI före merge:** projektledartester och Website JavaScript syntax passerade för PR #626 (Actions runs [45662337875](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45662337875) och [45662337807](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45662337807)). Även de två tidigare körningarna för föregående PR-commit passerade.

**Post-merge ännu inte verifierat vid dokumentationstillfället:** workflowet för projektledartester och GitHub Pages deployment hade startat på merge commit `787482d` men var fortfarande pågående. Kontrollera att båda slutförs framgångsrikt. Därefter krävs livekontroll i webbläsare av Microsoft-inloggning, Azure CORS, hämtning av `latest.json` och visning av aktuell snapshot. Publisher-run #6 hade före merge bekräftat att snapshot `45644895332` och `latest.json` laddats upp och lästs tillbaka byte-för-byte.

**Dokumentationsbedömning:** `docs/PROJECT_STATUS.md` och denna handover uppdaterade (Documented). `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedömda Assessed – no update required: ändringen gäller projektledarens read-only driftvy, inte källåtkomst, datatäckning, rättigheter eller kundvisning.

**Nästa konkreta steg:**
1. Kontrollera post-merge Actions för projektledartester och Pages deployment.
2. Öppna [projektledarsidan](https://dahlinrobert-lgtm.github.io/Skog/project-manager/) i webbläsare, logga in och verifiera att senaste publicerade snapshot läses från `latest.json`.
3. Kontrollera att sidan visar aktuell inventeringskörning/publiceringstid och att SHA-256-verifieringen släpper igenom payloaden.
4. Om livekontrollen misslyckas, felsök Entra-inloggning, Azure Blob Data Reader och CORS utan att falla tillbaka till en hårdkodad äldre snapshot.

Ändringen ger inte skrivbehörighet, kundvisningsrätt eller kommersiellt godkännande för datakällor.

## Polisarkivet – UTF-8 BOM-historikbugg korrigerad och mergad (2026-11-25)

**Rotorsak verifierad:** data/police_events/events.csv skrivs med UTF-8 BOM (utf-8-sig), men scripts/ingest_police_events.py::read_events() läste den som vanlig UTF-8. Det dolda BOM-tecknet i första kolumnnamnet gjorde att befintliga event-ID:n inte hittades. I [Police events archive run #25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45639053543) rapporterades därför archive_events=500 och changed_or_new_versions=500. Råsegmentet verifierades i Azure med 500 rader, 1 992 823 bytes och SHA-256 7b8701a7c51c8be478ab3d622acd305e24e23b56f2152f45a2905deb242ef879.

**Dataeffekt och avgränsning:** PR [#448](https://github.com/dahlinrobert-lgtm/Skog/pull/448) innehåller en annan 500-posters normaliserad vy än dåvarande main. 30 tidigare ID:n saknades i PR-versionen och 30 nya ID:n tillkom. PR #448 har inte mergats; main-historiken är därför inte ersatt. Azure-råsegmentet för run #25 är bevarat och hashverifierat.

**Korrigering mergad:** PR [#630](https://github.com/dahlinrobert-lgtm/Skog/pull/630) mergades 2026-11-25 med commit fc90d567fa993b60faccc1136afd9213c9f99b69. read_events() använder nu utf-8-sig. Ett regressionstest säkerställer att en befintlig BOM-skriven post behålls vid inkrementell hämtning och att endast nya poster läggs till i råsegmentet. Den befintliga Police event history tests-workflowen kör både historikbyggarens tester och ingestion-regressionen.

**Tester verifierade:** på PR-commit b526673 passerade Police event history builder tests [run 45665135758](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665135758), Snapshot storage tests [run 45665135920](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665135920) och Skogskoll customer UI tests [run 45665135841](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665135841). Efter merge passerade polisarkivets testworkflow [run 45665350499](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665350499), snapshot storage tests [run 45665350619](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665350619) och kundgränssnittstester [run 45665350556](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665350556). GitHub Pages deployment [run 45665349746](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45665349746) passerade.

**Dokumentationsbedömning:** docs/police-events-norrbotten.md och denna handover uppdateras (Documented). docs/SKOGSKOLL_SOURCE_STATUS.md och docs/SKOGSKOLL_DATA_OVERVIEW.md bedöms Assessed – no update required: ingen källåtkomst, rättighet eller dataarkitektur har ändrats.

**Nästa konkreta steg:** invänta nästa schemalagda Police events archive-körning och kontrollera att PR #448 uppdateras från main med tidigare event-ID:n bevarade och nya poster tillagda. Kontrollera även att kandidatutdrag och kvalitetsrapport räknas om från den bevarade normaliserade händelselistan. Merge:a inte PR #448 förrän denna historikjämförelse är verifierad. Bevara Azure-råsegment och kandidater; frånvaro i en API-sida får inte tolkas som borttagning.

## 2026-11-25 – Projektledarsidan visar prioriterad PM-backlogg

PR [#633](https://github.com/dahlinrobert-lgtm/Skog/pull/633) är mergad till `main` med squash-commit `65b62308950323e9e83fa262ea1fec22c30e8422`. Den kompletterar den privata projektledarens read-only inventory med en separat vy för strukturerade PM-uppgifter.

- Collector-förändringen är mergad i privata [skogskoll-project-manager-history PR #73](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/73), merge commit `b21a850e691f964f1a0ed50f7a46162877475ce3`.
- Den privata collectorn läser `docs/PROJECT_BACKLOG.md` från Skog `main`, extraherar PM-avsnitt med uttrycklig prioritet/status/nästa steg och lägger med backloggens blob-SHA i inventory-payloaden.
- Projektledarsidan visar nu PM-ID, titel, prioritet, status och nästa steg i sektionen **Prioriterade utvecklingsuppgifter**. Den visar också källa/commit och markerar dubbla ID:n i stället för att slå ihop uppgifter.
- Backloggen i Skog-repot är fortsatt enda sanningskälla. Ingen parallell task-lista, ny datalagring, ny credential eller direkt GitHub-anrop från webbläsaren har införts.
- Om backloggen inte kan hämtas eller tolkas markeras inventory som `partial`; en saknad uppgiftslista visas inte som en tom/komplett lista.

**Verifierade CI-kontroller före merge:**
- Private collector: [Project manager tests #132](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45666872858) – success.
- Private append-only regression: [Synthetic append-only tests #114](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45666872860) – success.
- Skog Pages: [Website JavaScript syntax #307](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45666813070) – success.
- Skog regression suite: [Snapshot storage tests #562](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45666812959) – success.
- Skog project manager tests: [run #26](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45666813045) – success.

**Inte ännu liveverifierat:** en ny schemalagd inventory-run efter merge, att Azure latest-publiceraren publicerar den nya payloaden, samt att den autentiserade webbläsaren visar den nya uppgiftssektionen. PR-merge och CI bevisar inte detta. Nästa steg är att kontrollera nästa lyckade inventory/publisher-kedja och därefter verifiera sidan efter Microsoft-inloggning.

**Dokumentationsbedömning:** `docs/PROJECT_MANAGER_AGENT.md`, `docs/PROJECT_STATUS.md` och denna handover uppdaterade (Documented). `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedömda Assessed – no update required: ingen datakälla, datatäckning, rättighet eller källinsamling ändrades.

## 2026-11-25 – Skogsstyrelsens generella geodatavillkor verifierade

Skogsstyrelsens officiella sida [Villkor för nyttjande av Skogsstyrelsens geodata](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/villkor/) kontrollerades 2026-11-25. Den anger att villkoren gäller geodata producerade av Skogsstyrelsen och att dessa, om inget annat anges, är öppna data under CC0 1.0 Universal. Källan rekommenderar attribution till Skogsstyrelsen; attribution är inte ett krav enligt CC0.

Källregistret och rättighetsdokumentationen uppdateras för berörda geodataprodukter. Huvudregeln innebär fri kommersiell användning, bearbetning, lagring och vidare distribution för produkter/lager som faktiskt omfattas. Produktspecifika undantag, tredje parts material samt tekniska konto-/API-/tjänstevillkor ska fortsatt kontrolleras separat. Skogsstyrelsens statistikdatabas omfattas inte av denna geodataregel utan har en separat rättighetsbedömning.

**Nästa steg:** kör källregistervalidering och rapportgenerering i PR-CI. Behåll produkt-/lagerundantag och SIS-produktbeskrivningens särskilda licenssektion som kontrollpunkter; ändra inte kundvisningsstatus eller teknisk åtkomststatus enbart på grund av den generella licenstexten.


## 2026-11-25 – PM-027 live inventory #16 och Samråd-historikens uppföljning

Projektledarrepots manuella read-only inventory [run #16](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45644895332) avslutades `completed/success`. Artifacten granskades enligt projektledarrepots dokumentation.

- Collector rapporterade 3/3 aktiva repositories och 0 insamlingsfel. 75 Python-tester och `node --check dashboard/app.js` passerade i inventory-jobbet.
- Det separata write-enabled alert-jobbet var `skipped`. Inventoryn var read-only; inga källfeatures laddades ned och inga källrepon skrevs till.
- Samråds senaste försök i artifacten var [run 45643662888](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45643662888), `completed/success`, via `.github/workflows/collect-samrad.yml`.
- Samråds senaste kompletta snapshot i just denna inventory var `manifest_complete_for_configured_scope`, fångad 2026-11-25 15:19:17.791517 UTC. Den omfattade 21 poster inom konfigurerat 10 km-scope: 0 punkter, 9 linjer och 12 polygoner. Alla tre lager hade uttömd paginering och noll saknade/felaktiga geometrier. Vid inventoryn fanns 25 daterade snapshotfiler i Git-trädet.
- `source_total_reconciled=false`: manifestet styrker endast det konfigurerade pilotområdet, inte nationell täckning eller avstämning mot källans totala antal. Manifestets SHA-256 är ett källpåstående och omräknades inte av adaptern.

**Efter inventory #16:** Skog [Collect Samråd pilot snapshots #48](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45656496498) skapade [data-PR #619](https://github.com/dahlinrobert-lgtm/Skog/pull/619), som mergades 2026-11-25 16:44:28 UTC. Aktuellt manifest på Skog `main` anger nu snapshot `data/samrad_snapshots/samrad_20261125T164133Z.json.gz`, fångad 16:41:33.484740 UTC, och snapshotarkivet omfattar 27 daterade filer. Inventory #16 föregår denna merge; en ny projektledarinventory behöver därför verifiera att den uppdaterade manifestversionen har slagit igenom i read model/Azure-publiceringen.

**Samråd event bundle – separat uppföljning:** den nuvarande härledda bundle-versionen innehåller tre Samråd source runs och 21 Samråd-händelser, medan arkivet har 27 daterade snapshotfiler. Två tidigare observerade objekt (`lines:47112` och `lines:47734`) saknas i aktuell bundle. Detta är ännu inte bevisat vara ett implementeringsfel; äldre snapshots kan falla utanför den strikta fullständighetsgrinden. Read-only-utredningen är registrerad i [issue #639](https://github.com/dahlinrobert-lgtm/Skog/issues/639). Råsnapshotarna är fortsatt sanningskälla och får inte ändras eller ersättas.

**PM-027-status:** den befintliga projektledarens read-only adapter är live-verifierad för avverkningsanmälningarnas Gräsmyr 10 km-manifest och Samråds konfigurerade pilotmanifest. PM-027 som helhet är inte färdig: rapportering för alla registrerade källor och separata produkter/lager, kadensbaserad freshness och fullständiga evidenslänkar återstår. Ingen ny collector eller parallell historikmodell ska införas.

**Dokumentationsbedömning:** Documented – live inventory #16, efterföljande Samråd-run #48/PR #619 och den separata historikfrågan är registrerade. Källstatusrapporten behöver inte ändras: ingen teknisk åtkomst, kommersiell användning eller kundvisningsrätt ändras av denna read-only verifiering.


## 2026-11-25 – PM-031: Samråd-arkivet inventerat, äldre format kan inte styrkas kompletta

Read-only-inventeringen i [PR #643](https://github.com/dahlinrobert-lgtm/Skog/pull/643) kördes framgångsrikt i [inventory run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45676077199). Test, Python-kompilering, inventering och artifact-uppladdning passerade. Artifactet klassificerar samtliga 27 daterade gzip-snapshots:

- 3 snapshots är godkända av den oförändrade produktionsfunktionen `samrad_snapshot_is_complete()`: 2026-11-25 15:19:17, 16:03:41 och 16:41:33 UTC.
- 24 äldre snapshots (2026-11-02–2026-11-22) saknar per lager räknarfälten `records_outside_scope`, `records_missing_geometry` och `records_geometry_error`; 0 filer är oläsbara.
- De tre godkända snapshotsens 21 stabila `layer:ObjectId`-identiteter och 21 case/event-identiteter matchar event bundle exakt. Inga extra eller saknade ID:n finns inom den nuvarande fullständighetsgrinden.

**Varför äldre snapshots inte kan godkännas retroaktivt:** collector-koden i commit [3dd2fd0](https://github.com/dahlinrobert-lgtm/Skog/commit/3dd2fd0389e920d85bc7cd28acf6abcfca14be9d), som föregår de äldre arkiven, hoppade tyst över features utan geometri och features där geometriprojektionen gav fel. Den sparade endast antal hämtade poster, antal poster inom scope och sidantal. Den registrerade inte hur många poster som hoppats över på grund av saknad geometri eller geometrifel. De äldre snapshotarnas `status=success` bevisar därför att hämtningen/pagineringen lyckades, inte att alla features i envelope kunde klassificeras. Att de features som faktiskt sparades har stabila ID:n och giltiga geometrier bevisar inte att inga andra features tappades före arkivering.

Arkivet innehåller tre äldre Samråd-ärenden som saknas i dagens bundle, men som **inte** får återföras som verifierade historiska händelser utan fullständighetsbevis:
- `S 9480-2021`: `lines:28009` och `lines:47112`, observerade i 24 äldre snapshots från 2026-11-02 till 2026-11-22.
- `S 9481-2021`: `lines:28726` och `lines:47734`, observerade i samma 24 snapshots.
- `S 8667-2021`: `lines:49488`, observerad i fyra snapshots den 2026-11-02.

**Beslut:** ändra inte `build_harvest_event_bundle.py`, lätta inte på fullständighetsgrinden och skapa ingen kompatibilitetsadapter som antar att saknade räknare är noll. Bevara de 24 originalarkiven oförändrade och håll dessa äldre observationer utanför frånvarobedömning och verifierad eventhistorik. PM-031:s inventering är genomförd; frågan om äldre snapshots kan styrkas via annan bevarad körningsevidens är fortfarande öppen. Om sådan evidens saknas ska de förbli exkluderade.

Detta ändrar inte källtäckning, rättighetsstatus, kommersiell användning, kundvisning eller aviseringar.


## 2026-11-25 – PM-027 read-only inventory #17 verifierade Samråd-manifestet

Projektledarens [read-only inventory #17](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45674653249) slutfördes `completed/success`. Artifactet verifierar att `skogsstyrelsen.samrad` nu har `latest_complete_snapshot.status=manifest_complete_for_configured_scope` och pekar på `data/samrad_snapshots/samrad_20261125T164133Z.json.gz` med manifest `data/samrad_latest_manifest.json`. Lager: points 0/0, lines 18 hämtade i envelope varav 9 inom scope och 9 utanför, areas 14 hämtade varav 12 inom scope och 2 utanför. Pagineringen är uttömd och manifestet anger noll saknade/felaktiga geometrier. Arkivinventeringen rapporterar 27 daterade snapshots, fortfarande endast metadata-inventering.

Detta verifierar PM-027:s konkreta manifest/read-model-uppföljning efter PR #619. Begränsningarna kvarstår: `source_total_reconciled=false`, ingen nationell täckning hävdas och manifestets SHA-256 har inte räknats om av projektledarens adapter. PM-027:s bredare mål – full käll-/produkt-/lagerkoppling, kadens/freshness och full evidenslänkning för alla registrerade källor – är fortsatt öppet.


## 2026-11-25 – PM-031: read-only loggranskning av historiska Samråd-körningar

Efter PR [#643](https://github.com/dahlinrobert-lgtm/Skog/pull/643) och inventory run [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45676077199) granskades bevarade GitHub Actions-jobbloggar för Samråd samt aktuell körningshistorik.

- Inventory-jobbet passerade alla steg, inklusive test av diagnostiken, Python-kompilering, inventering mot oförändrad produktionsgrind och artifact-uppladdning. Artifact: `samrad-snapshot-inventory-45676077199`, SHA-256 `678e8b3a41e11e6e8a928b5b8e0acb0a66ed34f31933d934f5e79fabb55cbf20`, tidsbegränsad till 2026-12-25.
- Actions-loggen för Samråd run [45037391885](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45037391885), 2026-11-22, redovisar endast `records_fetched_in_envelope`, `records_in_scope` och `pages`. Samma begränsning gäller run [45454250815](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45454250815), 2026-11-24. Loggarna styrker lyckad hämtning/paginering i de konfigurerade lagren men redovisar inte poster som hoppats över på grund av saknad eller felaktig geometri.
- Från run [45648958631](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45648958631), 2026-11-25 15:49 UTC, finns explicita `records_outside_scope`, `records_missing_geometry` och `records_geometry_error` för alla tre lager. De tre snapshots som redan godkänts av PM-031-grinden (15:49, 16:03 och 16:41 UTC) förblir de enda verifierade historikobservationerna i inventeringen.
- Run [45664696922](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45664696922), 2026-11-25 17:26 UTC, passerade insamling, bundle-byggande och skapade data-PR [#629](https://github.com/dahlinrobert-lgtm/Skog/pull/629). Den loggade 28 arkiverade Samråd-snapshots, 21 Samråd-observationer samt kompletta per-lagerräknare. Run #48 skapade data-PR [#619](https://github.com/dahlinrobert-lgtm/Skog/pull/619) med snapshoten 16:41 UTC. PM-027 inventory [#17](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45674653249) verifierade manifestet från 16:41 UTC; inventoryn föregår run #49/PR #629 och verifierar alltså inte den senare publiceringen.
- Den åtkomliga run-listan exponerade fyra Samråd-körningar; separata artifacts för de äldre insamlingarna hittades inte. Detta är inte bevis för att inga andra historiska loggar/artifacts någonsin funnits, men ingen oberoende fullständighetsevidens har hittats som täcker geometriutvärderingen för de äldre arkiven.

**Slutsats/beslut:** PM-031:s konservativa beslut står fast. De 24 äldre arkivfilerna ska bevaras oförändrade och förbli exkluderade från verifierad eventhistorik och frånvarobedömning. Äldre `status=success`, sidantal och giltigheten hos sparade geometrier får inte användas som ersättning för de saknade räknarna. De tre äldre ärendegrupperna `S 9480-2021`, `S 9481-2021` och `S 8667-2021` får inte återföras utan oberoende fullständighetsbevis.

**Nästa konkreta steg efter merge:** kör/avvakta en ny PM-027 read-only inventory efter Skog PR #629 och verifiera att projektledarens read model pekar på manifestets snapshot `samrad_20261125T172634Z.json.gz`. Inventory #17 föregick denna publicering och räknas inte som verifiering av den. Håll PM-031:s beslut om de 24 äldre arkiven oförändrat om ingen ny oberoende fullständighetsevidens tillkommer.

**Dokumentationsstatus:** Documented i denna handover. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required: den här åtgärden är en evidens-/logggranskning; den ändrar inte källa, datatäckning, källrättighet, insamlingsflöde eller kundvisningsstatus.


## 2026-11-25 – Samråd snapshot från run #49 publicerad (PR #629)

Samråd data-PR [#629](https://github.com/dahlinrobert-lgtm/Skog/pull/629) är mergad till `main` 2026-11-25 20:22:32 UTC. Merge commit: `29f0d38a649584e308d0a04391a44d0f2f15176d`. GitHub compare bekräftar att denna merge commit är identisk med aktuell `main`.

Manifestet i `main` pekar nu på snapshoten `data/samrad_snapshots/samrad_20261125T172634Z.json.gz`, kontrollerad 2026-11-25 17:26:34.567268 UTC. Snapshotstorlek 400 407 byte; SHA-256 `c65398097cfa2fc9881457790a31432ea41984dbd67537adad627bf3103125ff`. Status `success`, `complete_for_configured_scope`; alla tre lager har uttömd paginering och noll saknade/felaktiga geometrier. Inom Gräsmyr-pilotens oförändrade 10 km-scope: points 0, lines 9 (18 hämtade i envelope, 9 utanför scope), areas 12 (14 hämtade i envelope, 2 utanför scope). `source_total_reconciled=false`; detta är inte nationell fullständighet eller avstämning mot källans total.

Run [45664696922](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45664696922) passerade insamling, bundle-byggande och skapande av PR #629. Workflowet rapporterade 28 arkiverade Samråd-snapshots och 21 Samråd-observationer/händelser i event bundle. Originalarkiv och den befintliga event-bundle-byggaren återanvänds; ingen parallell historikmodell införs.

**Kvar att verifiera:** PM-027 inventory #17 föregick PR #629 och verifierar därför inte den nya manifestversionen. Kör/avvakta nästa read-only inventory och kontrollera att den refererar till snapshoten 17:26:34 UTC. Ingen ändring av PM-031-beslutet om 24 äldre snapshots. Kommersiell användning, kundvisning och vidare distribution förblir separata och inte godkända genom denna tekniska publicering.


## 2026-11-25 – PM-027 read-only inventory #18 verifierade Samråd PR #629 i read model

Projektledarens manuellt startade [read-only inventory #18](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45697167605) avslutades `completed/success` 2026-11-25 20:40:43 UTC. Artifacten `project-manager-inventory-45697167605` granskades direkt. Collector-jobbet och dess teststeg passerade; 3/3 registrerade repositories insamlades utan fel. Det separata skrivaktiverade alert-jobbet var `skipped`, i enlighet med read-only-körningen.

För `skogsstyrelsen.samrad` pekar projektledarens read model nu på samma snapshot som publicerades genom Skog PR [#629](https://github.com/dahlinrobert-lgtm/Skog/pull/629):

- Snapshot: `data/samrad_snapshots/samrad_20261125T172634Z.json.gz`, fångad 2026-11-25 17:26:34.567268 UTC.
- Manifest: `data/samrad_latest_manifest.json`.
- Git blob för snapshot: `e9d70e578617c8b13e6946afb59890995213df6c`; manifestblob: `79e06dfe7b4133173a6b54ac393a78e52b10a28f`.
- Manifestets påstådda SHA-256: `c65398097cfa2fc9881457790a31432ea41984dbd67537adad627bf3103125ff`; adaptern räknade inte om kontrollsumman.
- 28 daterade snapshots inventerade (metadata-only).
- Lagerstatus: points 0 inom scope; lines 9 inom scope (18 hämtade i envelope, 9 utanför); areas 12 inom scope (14 hämtade, 2 utanför). Pagineringen är uttömd och alla lager rapporterar noll saknade/felaktiga geometrier.

Detta sluter den tidigare öppna verifieringspunkten efter PR #629: inventory #17 pekade ännu på snapshoten 16:41 UTC, medan inventory #18 nu verifierar 17:26-snapshoten i projektledarens read model. Samråds scope är fortfarande Gräsmyr-pilotens 10 km; `source_total_reconciled=false`, vilket inte styrker nationell täckning eller avstämning mot källtotal.

**Säkerhets-/rättighetsgräns:** artifacten anger `read_only=true`, `source_feature_data_downloaded=false` och `source_repository_writes=false`. Inventeringen ändrar inte kommersiell användning, kundvisning eller vidare distributionsrätt. PM-031:s beslut om att bevara och fortsatt exkludera 24 äldre snapshots utan fullständighetsevidens står oförändrat.

**Dokumentationsbedömning:** Documented – inventory #18:s liveverifiering registrerad här. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required i sak: ingen källåtkomst, rättighet, insamlingskadens eller datatäckning har ändrats. Nästa PM-027-arbete är fortsatt breddning av käll-/produkt-/lagerkoppling, freshness/kadens och evidenslänkning; PM-027 som helhet är inte färdig.


## 2026-11-25 – PM-027 första evidensbaserade driftprofilen för Samråd

Projektledarrepot har nu en första källspecifik driftprofil för `skogsstyrelsen.samrad`, införd i PM [PR #77](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/77), mergad 2026-11-25 20:55:23 UTC med merge commit `d8fc62ac708cc58dd52eafec021cd65c77e6fcfa`.

Profilen binder källan till exakt workflow `.github/workflows/collect-samrad.yml` och tre lyckade kompletta körningar: [45648958631](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45648958631), [45656496498](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45656496498) och [45664696922](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45664696922). Samtliga delar `scope_hash=9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a` och visar uttömd paginering samt noll saknade/felaktiga geometrier i de tre lagren. Profilens driftklass är `pilot_recurring`, inte produktion. Omfattningen är fortsatt endast Gräsmyr 10 km; `source_total_reconciled=false`.

Verifierad klientkonfiguration är sidstorlek 300, timeout 90 sekunder, sekventiell hämtning, ett jobb åt gången och säkerhetstak 1 000 sidor per lager. Ingen explicit retry/backoff finns i collectorn. Minsta anropsintervall och leverantörens rate limits/maxRecordCount är okända; därför är riskbedömningen partiell och `risk_assessed=false`. Dessa värden ska inte fyllas med antaganden.

PR #77:s första CI-körning föll på att ett befintligt enhetstest använde en syntetisk källregisterpayload samtidigt som den nya globala profilen lästes in. Testet isolerades genom att mocka profilladdaren i just den syntetiska parserkontrollen. Efter korrigeringen passerade [Project manager tests #143](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45699459266) med 79 tester och dashboardens JavaScript-syntaxkontroll samt [Synthetic append-only tests #121](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45699459216). PR #77 mergades därefter.

**Dokumentationsbedömning:** Documented i projektledarrepots profilregister och drift-/PM-dokumentation. Här är ändringen noterad i handover. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required: ingen källa, insamling, källtäckning, rättighet eller kundvisningsstatus har ändrats i Skog.

**Nästa konkreta PM-027-steg:** fortsätt inventera exakta workflowkopplingar och kompletta jämförbara körningar för övriga registrerade source_id och separata produkter/lager. Skapa profiler en källa i taget endast när underlaget räcker; bygg därefter kadensbaserad freshness. Autentiserad dashboard-rendering är fortfarande inte liveverifierad och PM-027 som helhet är inte färdig.


## 2026-11-25 – PM-027 kopplar nationell Älgdata och senaste snapshot

Projektledarrepot har efter Samråd-profilen lagt till en exakt workflowkoppling för `lansstyrelsen.elk_harvest_statistics` i PM [PR #78](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/78), mergad 2026-11-25 21:00:03 UTC (merge commit `f1ecda4ba73cb934bb92defd7f84d308a68c7ae8`). Den pekar på `dahlinrobert-lgtm/alg-grasmyr/.github/workflows/daily-national-afo-avskjutning.yml`.

Profilen har nationellt scope men klassificeras endast som `baseline`: ett komplett Actions-run-ID, [43952789564](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/43952789564), är separat verifierat. Aktuell alg-grasmyr main-dashboard visar däremot `snapshot_date=2026-11-25`, 129/129 aktuella ÄFO och 129/129 med data. Dashboardblobben är `58ec8e1d66170b9bb97400d8d9501490940332de`; bot-commit [62ece755](https://github.com/dahlinrobert-lgtm/alg-grasmyr/commit/62ece75597cb249f6ab618ad12a9a1aec3c46650) uppdaterade snapshoten. Dashboardraderna summerar till `ShotTotal=58 016` och `AssignedTotal=79 727`. Commit-evidens har inte omvandlats till ett påhittat Actions-run-ID.

Riskbedömningen är partiell: insamlingen sker sekventiellt, med upp till tre försök per AFO på en ny Playwright-sida och 90 minuters workflow-timeout. Leverantörens rate limits och minsta anropsintervall är inte verifierade. Profilen uppgraderas inte till återkommande/produktion förrän två kompletta jämförbara run-ID:n är länkade.

**Källregisteruppdatering:** PR:n uppdaterar Älgdata-postens senaste verifieringsdatum och senaste dashboardevidens. Rättighetsstatusen för publicerad statistik ändras inte. JaktAdm-gränsgeometrier är fortsatt en separat produkt med egna villkor.

**Nästa steg:** koppla de exakta Actions-run-ID:na för de senare kompletta Älgdata-snapshotsen och fortsätt PM-027:s käll-/produkt-/lagerkartläggning. PM-027 är inte färdigt.


## 2026-11-25 – korrigering av automatiserad source-status-PR-bas

Vid uppdateringen av Älgdata-källposten skapade workflowet `.github/workflows/validate-source-registry.yml` felbaserade automatiska rapport-PR:er eftersom `create-pull-request` saknade explicit `base: main`. PR [#637](https://github.com/dahlinrobert-lgtm/Skog/pull/637) och [#652](https://github.com/dahlinrobert-lgtm/Skog/pull/652) hade felaktiga basgrenar och stängdes som dubbletter; de mergades inte. Den korrekta rapport-PR:n [#571](https://github.com/dahlinrobert-lgtm/Skog/pull/571) hade `main` som bas och mergades 2026-11-25 21:03:27 UTC (merge commit `035cecb0e2b520a9a9b7dd558a3a47c7f6bb7965`). Den uppdaterade genererade rapporten är nu i `main`, med Älgdata senast verifierad 2026-11-25.

Fixgren `fix/source-status-report-pr-base-main` lägger till explicit `base: main` i actionens `with`-block. Syftet är att framtida push-utlösta rapportuppdateringar alltid skapar/uppdaterar PR mot auktoritativ `main`, inte mot den branch som råkade utlösa workflowet. PR #653 [fix: target source status report PRs at main](https://github.com/dahlinrobert-lgtm/Skog/pull/653) är nu mergad 2026-11-25 21:05:00 UTC med merge commit `b1c5515dad22b04c3ae3c67e13cbe8eb56a21613`. Den mergade main-workflowfilen har verifierat `base: main`. PR-kontrollerna passerade: [Validate source registry #111](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45700918422) (källregistervalidering och rapportbygge) samt [Skogskoll customer UI tests #296](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45700918400).

**Dokumentationsstatus:** Documented. Inga källdata, rättigheter eller kundvisningsinställningar ändrades.

## 2026-11-25 – PM-027 inventory #19 och Älgdata två-run-verifiering

Projektledarrepots read-only inventory [#19](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45702596272) kördes efter merge av PR [#78](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/78), från commit `f1ecda4ba73cb934bb92defd7f84d308a68c7ae8`, och avslutades `completed/success`. Artifact ID `15062948640` (SHA-256 `b18f0a53bf18b6de4d55f3d86e77ed583b5944fd0416faf0cb7c78650692d9b1`) granskades:

- 3/3 registrerade repositories lyckades, 0 insamlingsfel; 52 source_id, varav 15 med operations-block och 37 utan.
- Två kuraterade driftprofiler fanns i read model. Python-tester och dashboardens JavaScript-syntaxkontroll passerade; write-enabled alert-jobbet var `skipped`.
- Artifactens säkerhetsfält: `read_only=true`, `no_repository_writes=true`, `no_secrets_in_output=true`.

Inventory #19 verifierade att Älgdata-profilen från PR #78 var inläst, men den visades då som `baseline` eftersom endast ett komplett Actions-run-ID var länkat. En separat granskning av run-jobb och båda arkiverade artifacten styrker nu två jämförbara kompletta körningar:

- [Run 43952789564](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/43952789564): samtliga snapshotsteg passerade; artifact ID `14271201667`; 129 daterade ÄFO-filer för 2026-11-16, 129 unika ID:n, report 3, säsong 2026/2027, aktuella gränser och 3 237 råa ÄJO-rader.
- [Run 45273303393](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/45273303393): samtliga snapshotsteg passerade; artifact ID `14867345764`; 129 unika ÄFO-filer för 2026-11-23 (artifacten innehåller också den separata tidigare batchen 2026-11-21), samma report/säsong/gränsläge och 3 237 råa ÄJO-rader.
- Jämförelse 2026-11-16 mot 2026-11-23: exakt samma 129 ÄFO-ID:n, 0 saknade och 0 tillkomna. Gemensam jämförbarhetsnyckel: `report=3|season=2026/2027|boundary=current|afo_count=129`.

PM-repo PR [#79](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/79) lägger till run `45273303393` i den befintliga profilen och ändrar `rollout_stage` från `baseline` till `pilot`. Efter merge ska read model klassificera Älgdata som `pilot_recurring` vid nästa inventory. PR:n är ännu inte mergad vid denna dokumentationsuppdatering. Ingen production-status hävdas: leverantörens rate limits och minsta anropsintervall är fortsatt okända och riskbedömningen är partiell.

Den 2026-11-25-dashboard som dokumenteras via bot-commit `62ece75597cb249f6ab618ad12a9a1aec3c46650` är separat commit-/snapshot-evidens; dess exakta Actions-run-ID är inte fastställt och ska inte härledas från committen.

**PM-027-status:** två profiler finns i projektledarrepots main (Samråd och Älgdata), men full daglig käll-/produkt-/lageröversikt, freshness per kadens och full evidenslänkning återstår. Källstatusrapporten visar 52 källor, 15 med operations-block och 37 utan; 13 av de 15 operativa källorna saknar ännu driftprofil.

**Nästa konkreta steg:** efter merge av PM-repo PR #79, kör en ny read-only inventory och verifiera att Älgdata visas som `pilot_recurring`. Därefter kartlägg Trafikverkets två separata produkter – Miljöwebb Landskap och NVDB Viltolyckor – mot befintligt workflow och manifest. Run #33 är en första komplett baseline inom Gräsmyrs ungefärliga 75 × 75 km-envelope, inte nationell täckning eller en historisk jämförelseserie. Skapa separata produktprofiler först när lager-/scope-evidensen är genomgången. Rättigheter för respektive produkt/lager förblir separata och villkorade.

**Dokumentationsstatus:** Documented för inventory #19 och de två verifierade Älgdata-körningarna. PM-027 som helhet är fortfarande öppen.

### Trafikverket – produktionskörning #33 och arkiverad snapshot verifierade (2026-11-25)

Efter merge av [PR #659](https://github.com/dahlinrobert-lgtm/Skog/pull/659) kördes [Trafikverket weekly geodata snapshots #33](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705661340) manuellt från `main` (commit `83934a18b28e118149a9d0788021cf8eaaa0d489`). Samtliga workflowsteg passerade: installation av pyproj, Python-syntaxkontroll, insamling, skärpt fullständighetskontroll, artifact-uppladdning och skapande av data-PR.

Manifestet `data/trafikverket/snapshots/2026-11-25/manifest.json` anger `status=complete`, 34 lager och 7 674 hämtade features inom pilot-envelope: 27 Miljöwebb-lager och 7 NVDB Viltolyckor-lager. NVDB-lager-ID:n 3, 5, 7, 9, 11, 13 och 15 finns med; varje lagers hämtade antal matchar antalet källobjekt-ID:n enligt workflowets kontroll. Miljöwebb 2 396 features + NVDB Viltolyckor 5 278 = 7 674 totalt. Täckningen gäller endast Gräsmyrs ungefärliga 75 × 75 km-envelope, inte nationellt.

Manifestets SHA-256 är `a80b7561de79c376ef1d6598d3f486d686f9d025cf943c34cbda5617fbe14b04`. Artifact `trafikverket-geodata-snapshot-45705661340` (ID `15063734584`) är 11 986 466 byte, SHA-256 `877e917b1bb18109a42966f1a2b37a239e1dbcb174acb47818211e3be9dad345`, med retention till 2027-02-23 21:35 UTC. Den daterade arkiveringen mergades via [data-PR #660](https://github.com/dahlinrobert-lgtm/Skog/pull/660) 2026-11-25 21:44:22 UTC, merge commit `5ed1a0b62373b1e78a2f994f384a5e4c24506ef0`. Snapshoten har verifierats direkt i aktuell `main`: manifestet och katalogerna `miljowebb/` och `viltolyckor/` finns under `data/trafikverket/snapshots/2026-11-25/`. PR:n publicerade manifest och 34 lagerfiler (35 filer totalt).

**Dokumentationsstatus:** run #33 verifierar en fullständig teknisk körning och fungerande data-PR-automation. PR #660 är mergad och snapshoten är verifierad i `main`. Detta är en första arkiverad baslinje, inte ännu en jämförbar historikserie. Nästa tekniska steg är att verifiera nästa kompletta veckokörning och jämföra manifest och stabila objekt-ID:n. Första baslinjen får inte skapa historiska frånvarolarm. Källornas kommersiella användning, kundvisning, historisk lagring och redistribution är oförändrat separat villkorade; teknisk körning/arkivering innebär inget nytt rättighetsbesked. Ingen kundavisering aktiveras.


## 2026-11-25 – PM-027 Trafikverket-profiler mergade

Projektledarrepots [PR #80](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/80) mergades 2026-11-25 22:13:35 UTC med merge commit `7450cd72f66a13544289d01e7afaf38f60aab4f5`. Den lägger till separata profiler för `trafikverket.miljoweb_landskap` och `trafikverket.nvdb.wildlife_collision_frequency`, båda kopplade till befintligt workflow `.github/workflows/trafikverket-weekly-snapshots.yml`. Workflowmetadata uppdaterar den befintliga workflow-posten i stället för att skapa en dubblett; main innehåller åtta workflowposter med åtta unika repository/workflow_path-kombinationer.

Båda Trafikverket-profilerna har en komplett baseline-observation från run [45705661340](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705661340): Miljöwebb 27 lager/2 396 features och NVDB Viltolyckor 7 lager/5 278 features i Gräsmyr-envelope. De är separata produkter trots gemensamt workflow. De är fortfarande baseline; en andra komplett körning med identiskt envelope och lager-ID:n krävs innan återkommande pilotdrift kan hävdas. Området är inte nationellt och source total är inte verifierad. NVDB Viltolyckor är aggregerad frekvens per väglänk, inte individuella olyckor.

Älgdata-profilen i PM-repot har två länkade kompletta run-ID:n (43952789564 och 45273303393) med samma 129 ÄFO-jämförbarhetsnyckel. Dokumentationen i PM-repot beskriver den som `pilot_recurring`, men en ny read-only inventory efter PR #79/#80 behövs fortfarande för att verifiera den faktiska publicerade read model-statusen. Denna inventory har inte verifierats i denna uppdatering; inga nya inventory-run-ID:n antas.

**Nästa konkreta steg:** granska nästa schemalagda read-only Project Manager inventory efter merge av PM PR #79/#80 och Skog PR #667. Workflowet triggas var femte minut och schedule-gaten samlar in var femte minut under vardagar 16:00–01:00 och helger 10:00–01:00 (Europe/Stockholm), samt varje hel timme utanför dessa fönster. Verifiera i artifacten att Älgdata klassas `pilot_recurring`, att båda Trafikverket-profilerna finns som baseline och att source-/workflow-kopplingarna visas korrekt. Därefter invänta nästa veckovisa kompletta Trafikverket-snapshot och jämför varje produkt separat mot sin baseline. PM-027 som helhet är fortfarande öppen.

**Dokumentationsstatus:** Documented. Ingen ny collector, snapshotmodell, rättighetsstatus eller kundvisningsrätt har införts.


## 2026-11-25 – PM-027 read-only inventory #20 verifierad

Projektledarens [inventory #20](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45712438496) kördes manuellt från PM-repots main-commit `7450cd72f66a13544289d01e7afaf38f60aab4f5` och avslutades `completed/success`. Artifact `project-manager-inventory-45712438496`, ID `15068286448`, SHA-256 `09f860249d451b64f581c4ce67983e66a425e2d4cb5b0f3b91a070173fa80212`, granskades. Payloadens observationstid är `2026-11-25T22:21:10.992689Z`: 3/3 aktiva repositories, 0 fel, status `success`. Collector-tester, JS-syntax, tokenkontroll, insamling och artifact-upload passerade; det skrivande central-alert-jobbet var `skipped`. Security assertions: read-only, inga repository writes och inga secrets i output.

Read model bekräftar:
- Samråd: `pilot_recurring`, 3 jämförbara kompletta körningar.
- Länsstyrelsernas Älgdata: `pilot_recurring`, 2 jämförbara kompletta nationella körningar med 129 ÄFO.
- Trafikverket Miljöwebb Landskap: `baseline`, 1 komplett körning, 27 lager/2 396 features.
- Trafikverket NVDB Viltolyckor: `baseline`, 1 komplett körning, 7 lager/5 278 features.

PM-backloggen lästes in (10 uppgifter) men innehåller fortfarande duplicerade PM-ID:n PM-023, PM-024 och PM-027. Inventeringen slår inte ihop dessa automatiskt.

**Adapterlucka:** artifactens `source_snapshot_evidence` för Skog innehåller fortfarande endast avverkningsanmälningar och Samråd. Älgdata samt de två Trafikverket-profilerna saknar därmed ännu adapterfält för senaste försök/snapshotinventering. Profilklassningarna ovan kommer från source registry och driftprofiler, inte från en full snapshotadapter för respektive produkt. Ingen ny collector eller historikmodell ska byggas; nästa tekniska steg är att utöka den befintliga read-only adaptern med exakta workflowkopplingar och manifest-/dashboardmetadata för dessa tre source_id, och testa fail-closed.

**Nästa konkreta steg:** utöka befintlig `scripts/source_snapshot_adapters.py` och dess tester i projektledarrepot. Älgdata ska behålla skillnaden mellan dashboard/blob-evidens och exakt Actions-run-ID. Trafikverkets två tjänster ska valideras separat mot samma manifest men respektive lager-ID och featuretotal. Metadata-only; inga GeoJSON-featurecollections ska hämtas. Därefter kör ny inventory och granska artifacten.

PM-027 är fortsatt P0 och inte färdig.


## 2026-11-26 – Kungjort API transport-retry fix mergad
Kungjort Azure-synkronisering [run #127](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45834845260) misslyckades efter att två ändringssidor hade arkiverats. Azure OIDC-inloggningen lyckades; felet var `http.client.RemoteDisconnected: Remote end closed connection without response` från Kungjort-API:t vid nästa anrop. Den befintliga klienten återförsökte HTTP 429/5xx men inte tillfälliga transportfel.

PR [#675](https://github.com/dahlinrobert-lgtm/Skog/pull/675) mergades 2026-11-26 16:45:57 UTC med merge commit `af012f63bc81993d8c9cdf4f578aa5ea79827610`. Ändringen i `scripts/sync_kungjort_azure.py` återförsöker nu `urllib.error.URLError`, timeout och anslutningsfel (inklusive RemoteDisconnected och connection reset), med högst sju försök och exponential backoff. Vanliga HTTP-klientfel återförsöks inte. Efter uttömda transportförsök avbryts körningen; ingen sida hoppas över.

Regressionstester lades till i `tests/test_kungjort_azure_sync.py` för RemoteDisconnected följt av framgång, connection reset, timeout och sju uttömda försök. PR-kontrollerna passerade:
- [Kungjort Azure Sync #128](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45861545510) – success.
- [Snapshot storage tests #593](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45861545514) – success.

Azure-arkivets schema, rådata, blobnamn och cursor-/checkpointordning ändrades inte. Varje sida arkiveras och integritetsverifieras fortfarande innan dess fortsättningscursor sparas. Om ett anrop misslyckas efter alla försök avbryts körningen utan att flytta cursor för den sidan.

**Verifieringsgräns:** PR-kontrollerna verifierar kod och tester, men ingen schemalagd/live Azure-synkronisering efter merge har ännu verifierats. Run #127 är fortfarande den senaste observerade schemalagda körningen i den kontrollerade workflowhistoriken. Nästa konkreta steg är att granska nästa schemalagda körning: kontrollera om den slutförs, antal arkiverade sidor, cursorförflyttning och att inga befintliga batcher skrivs över. Om den misslyckas ska felorsaken granskas innan någon manuell cursorändring eller återställning övervägs.

**Dokumentationsstatus:** Documented i denna handover och i [Kungjort Azure-sync runbook](data-sources/kungjort-azure-sync.md). `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required: ingen källtäckning, rättighetsbedömning, kommersiell användning eller kundvisningsstatus har ändrats. Teknisk åtkomst/arkivering innebär inte ett nytt rättighetsbesked.


## 2026-11-26 – PM-027 inventory #25: fem adapterposter verifierade

Projektledarens [read-only inventory #25](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45866881837) kördes manuellt 2026-11-26 17:20 UTC från PM-repots main-commit `23c685b9c79ab26c8919966e54af4965d8c494ca` (efter merge av PR #81 och #82) och avslutades `completed/success`. Artifact ID `15141206837`, 23 288 byte, GitHub-artifact digest `sha256:d055bee4f6e4a163e7536ca2b2a9e7434c78eacef365c02e6fe10849cfd1604b`; payloadens observationstid `2026-11-26T17:20:40.449164Z`. 3/3 repositories lyckades, 0 insamlingsfel. Collector-tester, dashboard-JavaScript, tokenkontroll, insamling och artifact-upload passerade. Skrivande central-alert-jobb var `skipped`. Säkerhetsfält: `read_only=true`, `source_feature_data_downloaded=false`, `source_repository_writes=false`, `no_secrets_in_output=true`.

Skogs `source_snapshot_evidence` har fem separata metadata-only-poster:
- Avverkningsanmälningar: senaste kompletta manifest/snapshot är fortsatt Gräsmyr 10 km-pilotens snapshot 2026-11-22 med 165 poster. Senaste attempt som adaptern hittar är run `43881404640` med conclusion `failure`; det ändrar inte statusen för den separat validerade kompletta snapshoten.
- Samråd: senaste attempt [run `45864838781`](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45864838781) är completed/success. Senaste kompletta snapshot är 2026-11-25 inom konfigurerat 10 km-scope; punkt 0, linje 9 och område 12. Inventeringen innehåller 28 daterade snapshots. Källtotal och nationell täckning är inte verifierade.
- Älgdata: senaste attempt [run `45837084941`](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/45837084941) är completed/success. Dashboard 2026-11-26: report 3, säsong 2026/2027, `boundary_mode=current`, 129/129 ÄFO och 129 daterade filer för dashboarddatumet. Adaptern anger `source_run_id=null`; inget run-ID härleds från commit.
- Trafikverket Miljöwebb Landskap: separat post validerar manifestet 2026-11-25 för tjänstnyckel `miljowebb`, 27 lager och 2 396 features.
- Trafikverket NVDB Viltolyckor: separat post validerar samma manifest för tjänstnyckel `viltolyckor`, lager-ID 3, 5, 7, 9, 11, 13 och 15, sju lager och 5 278 features. Värdena avser aggregerad olycksfrekvens per vägsegment, inte enskilda olyckor.

**Kvarstående Trafikverket-avvikelse:** båda produktposternas `latest_complete_snapshot` är `manifest_complete_for_product_pilot_scope`, men `latest_attempt` är `unknown`. Adaptern anger att `.github/workflows/trafikverket-weekly-snapshots.yml` saknas i GitHub Actions workflow inventory trots att YAML-filen finns i Skogs `main`. PR #82 gör felorsaken explicit och testad. Inget Actions-run-ID har konstruerats från manifest- eller commit-evidens. Utred varför workflowet saknas i Actions-registret innan ett latest-attempt-run-ID rapporteras.

Trafikverkets två manifestposter gäller endast Gräsmyrs ungefärliga 75 × 75 km discovery-envelope. De verifierar inte nationell täckning eller global källtotal (`source_object_count=null`). Båda produkterna är fortsatt baseline; en andra komplett jämförbar körning med samma envelope och exakta lager-ID:n krävs före `pilot_recurring`. Kommersiella villkor, historisk lagring, bearbetning, kundvisning och vidare distribution ändras inte.

**PM-027-status:** adapterluckan från inventory #20 är stängd; inventory #25 verifierar alla fem evidensposter. PM-027 förblir P0/öppen eftersom backloggens mål är en full daglig rapport över alla relevanta källor/produkter/lager och endast fem utvalda källor har adapterposter. Artifacten läser 52 source_id och flaggar duplicerade PM-ID:n PM-023, PM-024 och PM-027 utan att slå ihop dem.

**Nästa konkreta steg:** (1) utred och återställ Trafikverkets workflowregistrering/Actions-synlighet utan att röra snapshotdatan; (2) kör ny inventory och verifiera faktiska latest-attempt-run-ID:n för båda Trafikverket-profilerna; (3) fortsätt PM-027:s käll-för-käll-mappning mot befintliga manifest/snapshotindex och prioritera full rapportering. Ingen ny collector eller historikmodell behövs för den nu stängda adapterluckan.

**Dokumentationsstatus:** inventory #25 och kvarstående workflowupptäcktsavvikelse dokumenteras här. Ingen källcollector, snapshotdata, rättighetsstatus eller kundvisningsrätt har ändrats.


## PM-027 – inventory #26 efter PR #83 (2026-11-26)

[Project manager read-only inventory #26](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45869038578) kördes 2026-11-26 17:35:34 UTC från projektledarrepots `main` efter merge av [PR #83](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/83), merge commit `915eed8bc554855b6a76308fc0928f254a6ba131`. Körningen avslutades success 17:35:53 UTC. Artifact ID `15141926416` (`project-manager-inventory-45869038578`, 23 299 byte) laddades ned och granskades.

Verifierat: 3/3 repos, 0 insamlingsfel; source registry 52 source_id (15 med operations-block, 37 utan); Skogs source_snapshot_evidence status success, `tree_truncated=false`, fem separata källposter. Read-only-skydd: inga käll-featuredata hämtades, inga källrepositorier skrevs, inga secrets i output. Central alert-job var skipped.

PR #83:s exact-path run-history fallback fungerar live för båda Trafikverket-profilerna. Både `trafikverket.miljoweb_landskap` och `trafikverket.nvdb.wildlife_collision_frequency` har `latest_attempt.status=completed`, `conclusion=success`, run-ID `45705661340`, path `.github/workflows/trafikverket-weekly-snapshots.yml` och `workflow_discovery=repository_run_history_exact_path_fallback`. Det är Skog Actions [run #33](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705661340), äldre exakt path-match är [run #32](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705067474). Orelaterade workflow-körningar väljs inte.

Snapshotbaslinjen är oförändrad: Miljöwebb 27 lager/2 396 features, NVDB Viltolyckor 7 lager/5 278 features, båda från manifest 2026-11-25 och endast inom Gräsmyrs ungefärliga 75 × 75 km discovery-envelope. Båda produkter är fortfarande baseline, eftersom endast en komplett jämförbar snapshot är verifierad per produkt. Nationell täckning och global källtotal saknas; NVDB-frekvenser är aggregerade per vägsegment, inte individuella olyckor.

PM-027 förblir P0/öppen: inventory #26 visar fem adapterposter, inte full rapportering över samtliga 52 registrerade källor och separata produkter/lager. Nästa konkreta steg är att jämföra nästa kompletta Trafikverket-snapshot separat per produkt mot 2026-11-25-baslinjen och fortsätta mappningen av övriga källor. Kommersiell användning, historisk lagring, bearbetning, kundvisning och vidare distribution är oförändrade.

**Dokumentationsstatus:** Documented – inventory #26 och liveverifierad workflow fallback är dokumenterade; full PM-027-omfattning återstår.


## 2026-11-26 – Skogsdatalabbet geodata timeline: PR-publicering verifierad live

Workflow [Weekly Skogsdatalabbet data timeline, run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278) kördes från `main` efter merge av [PR #682](https://github.com/dahlinrobert-lgtm/Skog/pull/682) och avslutades `completed/success`. Samtliga steg passerade: installation av beroenden, `Test weekly delta logic`, `Capture weekly baseline or changes` och `Create or update geodata timeline snapshot pull request`. PR-actionen skapade automation-branchen `automation/geodata-timeline-snapshots` och [data-PR #683](https://github.com/dahlinrobert-lgtm/Skog/pull/683).

PR #683 mergades 2026-11-26 22:59:43 UTC, merge commit `7b6504f3f80fa8b6fcee39f9b5c078ac39d119f1`. Den publicerade fyra filer:
- `data/geodata_timeline/latest.json`
- `data/geodata_timeline/snapshots/20261126T225821Z.json`
- `data/geodata_timeline/samples/20261126T225821Z_torvkarta.npz`
- `data/geodata_timeline/samples/20261126T225821Z_sis.npz`

Efter merge verifierades `latest.json` direkt på `main`: JSON-parsning lyckas, filen slutar med en riktig newline och anger snapshot `20261126T225821Z`, observationstid `2026-11-26T22:58:21.035242+00:00`. Båda tjänsterna har `status=ok`, `change_status=unchanged` och föregående jämförda snapshot `20261116T125756Z`. Torvkarta jämfördes över två band med 250 000 giltiga pixlar per band; SIS över två band med 6 400 giltiga pixlar per band. Samtliga fyra band rapporterade 0 ändrade pixlar. Detta är endast det konfigurerade 1 km × 1 km Gräsmyr-provet och styrker inte nationell täckning eller fullständig källjämförelse.

**Arkitektur/verifiering:** PR #682:s etablerade PR-baserade publicering fungerar live. Ingen direktpush till skyddad `main` behövs. Snapshot, manifest och provfiler publiceras efter manuell PR-granskning/merge; historiska snapshots skrivs inte om. Den tidigare ogiltiga `latest.json` ersattes genom den nya data-PR:n och är nu giltig på `main`.

**Dokumentationsbedömning:** Documented här i handover. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required: verifieringen ändrar inte källans nationella täckning, källstatus, kommersiella användningsvillkor, historisk lagringsrätt, kundvisning eller vidare distributionsrätt. SIS-villkor måste fortsatt bedömas separat; teknisk åtkomst och snapshotarkivering är inte ett rättighetsbesked.

**Nästa konkreta steg:** kör en ny read-only PM-027-inventering i `skogskoll-project-manager-history` för att verifiera att adaptrarna läser den nu giltiga `latest.json` och snapshotmanifestet för `slu.peat_map.v1`/Torvkarta och `skogsstyrelsen.standortsindex_sis`/SIS. Granska inventory-resultat och eventuella fel innan PM-027-evidens dokumenteras eller källstatus ändras.


## 2026-11-26 – PM-027 inventory #36: Torvkarta och SIS-adaptrar verifierade

[Project manager read-only inventory #36](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45908520069) avslutades `completed/success` 2026-11-26 23:03 UTC. Körningen läste Skogs `main`; artifact `project-manager-inventory-45908520069`, ID `15158946831`, 24 150 byte, digest `sha256:8d8cbe460f7df9ab92b36e5e6a4386aef69548d2516d20d56f6389d84c72a0b6`. Artifactens observationstid är `2026-11-26T23:02:59.644079Z`. 3/3 repositories lyckades, 0 fel. Schemagaten och collector-jobbet passerade; collector-tester, dashboard-JavaScript, read-only-tokenkontroll, insamling och artifact-upload lyckades. Central inventory alert-jobbet var `skipped`.

Artifacten innehåller nu sex separata `source_snapshot_evidence`-poster. De nya posterna är:

- `slu.peat_map.v1` / Torvkarta: senaste attempt är Skog Actions [run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278), `completed/success`, exakt workflow path `.github/workflows/geodata-timeline.yml`. Senaste snapshot är `20261126T225821Z`, `sample_complete_for_service`, `change_status=unchanged`, föregående snapshot `20261116T125756Z`. Manifestet är `data/geodata_timeline/snapshots/20261126T225821Z.json`, blob SHA `a7628c626690480ab0a56868f2d6ae8320ea7e5e`. Provfilen är `data/geodata_timeline/samples/20261126T225821Z_torvkarta.npz`, array `500 × 500 × 2`, dtype `uint8`.
- `skogsstyrelsen.standortsindex_sis` / SIS: samma senaste attempt och exakta workflow path. Senaste snapshot är `20261126T225821Z`, `sample_complete_for_service`, `change_status=unchanged`, föregående snapshot `20261116T125756Z`. Samma manifest/blob SHA som ovan. Provfilen är `data/geodata_timeline/samples/20261126T225821Z_sis.npz`, array `80 × 80 × 2`, dtype `int16`.

Båda adaptrarna inventerar sex snapshotmanifest, rapporterar `pixel_comparison_status=compared` och `comparable_grid=true`. Deras scope är samma Gräsmyr-prov på 1 km × 1 km i EPSG:3006. Adaptern är metadata-only: den verifierar att NPZ-filerna finns i Git-trädet men laddar inte ned filerna eller räknar om pixelhasharna. Detta är inte fullständig rasterhämtning eller bevis på nationell täckning. SIS-produktens exakta produktbeskrivning och återanvändningsvillkor kräver fortsatt separat rättighetsgranskning.

Read-only-fält i artifacten är verifierade: `read_only=true`, `no_repository_writes=true`, `no_secrets_in_output=true`. Skogens adapterposter anger dessutom `source_feature_data_downloaded=false` och `source_repository_writes=false`. Artifactens source registry omfattar 52 source_id; source_snapshot_evidence har sex poster och är `status=success`, `tree_truncated=false`.

**PM-027-status:** den tidigare adapterluckan för Torvkarta och SIS är stängd och JSON-felet från inventory #33 är inte längre reproducerat. PM-027 förblir P0/öppen eftersom sex evidensposter inte är en fullständig käll-/produkt-/lagerinventering av hela registret. Kommersiella rättigheter, historisk lagring, kundvisning och vidare distribution ändras inte.

**Nästa konkreta steg:** fortsätt PM-027:s käll-för-käll-mappning och prioritera resterande relevanta produkter/lager. Följ nästa schemalagda geodata-timeline-körning och verifiera att ny snapshot/PR publiceras utan att skriva om historiken. Granska SIS-villkoren separat innan någon kommersiell användning eller kundvisning övervägs.

**Dokumentationsbedömning:** inventory #36 dokumenteras här. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required; ingen källtäckning, fullständighet, kommersiell rättighet eller kundvisningsstatus har ändrats.

## 2026-11-27 – parallell utvärdering av Polisens officiella händelse-API

Polismyndighetens IT-kansli svarade 2026-11-27 i diarienummer A698.287/2026 att de händelser som publiceras på polisen.se är vad som finns tillgängligt och att det inte finns mer data att tillhandahålla. Detta ska inte tolkas som att ett publikt API saknas: Polisen har en officiell dokumenterad endpoint `https://polisen.se/api/events`.

Polisens dokumentation anger att API:et innehåller 500 aktuella händelsenotiser som utgör ett urval av utryckningar. Uppgifter är preliminära och kan ändras. Publicering sker ofta inom några timmar men varierar. Koordinaterna är mittkoordinater för län/kommun, inte exakta händelsepositioner. API-reglerna kräver korrekt identifierande User-Agent, HTTPS, minst 10 sekunder mellan anrop, max 60 anrop/timme och 1 440/dygn; 404 är permanent och webbskrapning är inte tillåten där API finns.

En separat utvärderingsgren `feat/polisen-official-api-evaluation` har skapats. Den lägger till:
- `scripts/capture_polisen_official_events.py`: ett dagligt API-anrop, validerar JSON-array och unika ID:n, bevarar hela svaret och räknar Norrbottenposter separat.
- `scripts/upload_polisen_official_snapshot.py`: gzippar och lagrar snapshots immutable i befintlig Azure-container `police-events`, separat under `polisen-official/runs/{run_id}/attempt-{attempt}/`, med manifest och read-back SHA-256/byteverifiering.
- `.github/workflows/polisen-official-api-evaluation.yml`: daglig körning 04:55 UTC, 14 minuter efter befintlig Brottsplatskartan-körning 04:41 UTC. Endast read access till GitHub och OIDC till Azure.
- `tests/test_capture_polisen_official_events.py`: schema-, ID- och snapshot-envelope-tester.
- `docs/police-source-evaluation.md`: 30-dagars jämförelseprotokoll med minst 25 lyckade snapshots som mål.
- `data-platform/config/sources.yml`: separat source_id `polisen.events_official_api`, med kommersiell användning, historisk lagring och kundvisning kvar som separata bedömningsfrågor.

Befintlig Brottsplatskartan-insamling och dess Azure-historik är inte ändrad. Ingen automatisk sammanslagning, kundvisning eller kundavisering införs. Den officiella snapshoten bevarar hela aktuella listan (upp till 500 enligt dokumentationen); Norrbottenurvalet härleds ur `location.name`. Tomt/ogiltigt svar ska faila i stället för att skapa falsk borttagning eller baslinje.

**Verifieringsstatus vid dokumentation:** PR [#686](https://github.com/dahlinrobert-lgtm/Skog/pull/686) mergades 2026-11-27 i commit `338feab915c6332ba18c6af0d7d882b4fe209501`. Källregistervalidering och statusrapportgenerator passerade, samtliga 405 Python-tester passerade och kundgränssnittstester passerade. Första schemalagda officiella API-snapshot är ännu inte genomförd; workflowen är schemalagd dagligen 04:55 UTC och första förväntade körning efter merge är 2026-11-28. 30-dagarsperioden börjar först vid första lyckade verifierade snapshot. Källan är inte klassad som komplett register eller godkänd för kommersiell kundvisning.


## 2026-11-27 – Piloternas tipping point mergad i projektledaren

Projektledarrepots [PR #94](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/94) är mergad till main 2026-11-27 19:40:41 UTC. Merge commit: `eeb1306dc7459a0e586e489489eb9d970733e641`.

**Implementation på projektledarens main:**
- Den befintliga read-only källregisterbedömningen kompletteras med en deterministisk pilotbedömning.
- Tipping point för expansionsgranskning kräver minst två unika lyckade, kompletta körningar med samma icke-tomma jämförbarhetsnyckel och exakt workflowkoppling.
- Teknisk uppskalningskandidat kräver minst tre jämförbara kompletta körningar, bedömd request-/återhämtningsrisk och explicit geografiskt scope.
- Nya lyckade workflowförsök som ännu inte finns i den manuellt granskade complete_runs-evidensen flaggas för granskning. De räknas inte automatiskt som kompletta.
- Kommersiell användning och kundvisning förblir separata rättighetsgrindar. Ingen cadence, källscope, insamling eller kundpublicering ändras automatiskt.
- Dashboarden visar pilotrekommendation, tipping point, teknisk uppskalningsstatus, rättighetsgrind och eventuella väntande körningsgranskningar.

**Verifiering:**
- PR-körningarna för Python-tester och syntetiska append-only/Git-integrationstester passerade på slutlig PR-commit `2dabd8a02142d3f67ef918717038bbcba1112f3d`.
- Efter merge passerade projektledarens main-testworkflow [run 46058375432](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46058375432).
- Senaste verifierade read-only inventory är fortfarande [run 46020579522](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46020579522), före merge (2026-11-27 14:57 UTC). Ingen read-only inventory efter merge har ännu verifierats. Den nya dashboardbedömningen är därför mergad och testad, men ännu inte verifierad i en ny publicerad inventory/read model.
- Denna arbetsuppgift ändrar inte källregister, datakälleåtkomst, snapshots eller rättigheter. docs/SKOGSKOLL_SOURCE_STATUS.md och docs/SKOGSKOLL_DATA_OVERVIEW.md har kontrollerats på main och lämnas oförändrade.

**Nästa konkreta steg:** verifiera nästa schemalagda read-only inventory på projektledarens main. Kontrollera artifacten och dashboardens read model för Samråd/Älgdata tipping point, Trafikverkets två baslinjer och eventuella new_successful_attempt_pending_review-flaggor. Om ingen schemalagd körning dyker upp behöver PM-029:s schedule-trigger/gate felsökas innan liveverifiering kan slutföras.

**Dokumentationsstatus:** Documented – PR #94:s implementation, tester, merge och kvarstående liveverifiering är registrerade här. Ingen källdokumentation eller rättighetsstatus ändras.

## 2026-11-27 – Inventory #41 verifierad efter autentiseringsfix och pilotbedömning live

Projektledarrepots [PR #95](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/95) åtgärdade HTTP 403-felet i källregisterhämtningen genom att återanvända den befintliga read-only `PROJECTS_READ_TOKEN` i `collect_source_registry(token)`. PR #95 mergades 2026-11-27 i commit `f0b1f77a7724ba6dba65b1b891dc887e53b242cf`. En regressionstest verifierar nu att token skickas till källregisteranropet.

**Verifierad komplett inventory:** [Project manager read-only inventory #41](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46060358632), workflow_dispatch, completed/success 2026-11-27 19:58:14 UTC. Artifact `project-manager-inventory-46060358632`, ID `15227828739`, SHA-256 `e64252ac8e9a7d27d3fc85b7765d96c0c23a58b09a055270a9847af233a4e529`. Inventory JSON rapporterar status success, 3/3 aktiva repositories, 0 repositoryfel, källregisterstatus success med 53 källor (16 med operationsfält, 37 utan) och fyra driftprofiler. Projektbackloggen kunde också läsas. Inga fel på källregister eller backlogg.

**Pilotbedömning från artifacten (inte en ny källinsamling):**
- `skogsstyrelsen.samrad`: 3 manuellt granskade jämförbara kompletta körningar; tipping point nådd för expansionsgranskning. Rekommendation `review_expansion`; teknisk uppskalning inte godkänd eftersom riskprofilen fortfarande är partiell/ej bedömd. Ny lyckad körning [46036924262](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46036924262) flaggas `new_successful_attempt_pending_review` och räknas inte automatiskt in.
- `lansstyrelsen.elk_harvest_statistics`: 2 manuellt granskade jämförbara kompletta nationella körningar (129 ÄFO); tipping point nådd för expansionsgranskning. Rekommendation `review_expansion`; teknisk uppskalning inte godkänd eftersom rate limits/minimiintervall och fullständig riskprofil är okända. Ny lyckad körning [46013595922](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/46013595922) väntar på manuell granskning och räknas inte in automatiskt.
- `trafikverket.miljoweb_landskap`: en komplett Gräsmyr-baslinje, 27 lager/2 396 features; tipping point ej nådd.
- `trafikverket.nvdb.wildlife_collision_frequency`: en komplett Gräsmyr-baslinje, 7 lager/5 278 features; tipping point ej nådd. Detta är aggregerad olycksfrekvens per vägsegment, inte individuella olyckor.
- Torvkarta/SIS: lyckade metadata/sampleförsök [45908028278](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278) flaggas för manuell evidensgranskning; de är inte automatiskt registrerade som kompletta körningar eller tipping point.
  
**Källspecifik latest-attempt signal:** Samråds senaste försök är success; Älgdata senaste försök är success. Länsstyrelsens diariekörning [46011210069](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46011210069) är failure, medan tidigare kompletta query-interval snapshots kvarstår. Trafikverkets latest-attempt lookup är fortfarande unknown eftersom workflowfilen inte finns i GitHubs workflow inventory/run history, även om kompletta baslinjemanifest finns. Harvest notifications senaste attempt är failure; senaste kompletta snapshot kvarstår. Dessa signaler ändrar inte complete-run-evidensen.

**Publicering:** Efter inventory #41 passerade Azure publisher [run #46060438135](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46060438135), completed/success, och validerade/publicerade en run-scoped snapshot. Detta verifierar publiceringskedjan för inventory #41; det innebär inte att en kunddashboard eller extern publicering aktiverats.

**Säkerhet och avgränsning:** Inventory #41 är read-only mot källrepositorierna. Artifacten bygger på metadata/små manifest och hämtar inte feature collections. Partiell körning #40 [46059822293](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46059822293) förblir en misslyckad historisk körning och behandlas inte som komplett. Inga source data, käll-cadence, geografiska scope eller rättighetsgrindar ändrades.

**Nästa konkreta steg:** granska manifests/fullständighet/jämförbarhetsnycklar för väntande Samråd #46036924262 och Älgdata #46013595922 samt Torvkarta/SIS #45908028278. Uppdatera manuellt kuraterade complete_runs endast där varje enskild snapshot verifieras mot exakt workflow, manifest och oförändrat jämförbarhetsscope. Felsök separat Trafikverkets workflow-discovery och Länsstyrelsens diariefel. Behåll risk- och rättighetsgrindarna oförändrade.

**Dokumentationsstatus:** Documented – aktuell liveverifiering och nya väntande granskningar registreras här. `SKOGSKOLL_SOURCE_STATUS.md` och `SKOGSKOLL_DATA_OVERVIEW.md` ändras inte: inga datakällor, ingestionbeteenden eller rättigheter har ändrats.



## 2026-11-27 – Manuell granskning av väntande pilotkörningar

Efter inventory #41 har de väntande källkörningarna granskats mot respektive workflow, manifest/dataartifact och jämförbarhetsscope.

**Älgdata – komplett tredje nationell observation verifierad**
- [Actions run #17](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/46013595922) completed/success. Artifact [15205477400](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/46013595922/artifacts/15205477400), SHA-256 `23680afbbc0840833e0c73bf998ec2b23e22d0b2bc7bb513b804a639534f6be7`.
- Artifacten innehåller 129 unika ÄFO-filer för 2026-11-27; samtliga har `area_rows_available`, report ID 3, säsong 2026/2027, aktuella gränser och obligatoriska totalvärden. Dashboard på `main` anger 129/129 områden. Dashboardcommit: [48b962a](https://github.com/dahlinrobert-lgtm/alg-grasmyr/commit/48b962a993bf6e27979024f669bcfa860ca9c805).
- Körningen är nu manuellt registrerad som tredje kompletta jämförbara run i projektledarrepots driftprofil via [PR #96](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/96), mergad 2026-11-27 (commit `05ee6714aa895a8e031648a605fe2cb600701c6a`). Profilen har fortsatt `rollout_stage=pilot`; tipping point för expansionsgranskning är nådd, men `risk_assessed=false` eftersom leverantörens rate limits/minimiintervall är okända. `scale_up_eligible=false`. Kommersiell användning, kundvisning och vidare distribution är separata och inte godkända av denna tekniska evidens.
- PR #96:s Python-enhetstester och syntetiska append-only/Git-integrationstester passerade.

**Samråd – komplett nytt snapshot men väntar på data-PR**
- [Actions run #65](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46036924262) completed/success. Samma scope-hash `9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a`, samtliga tre lager paginerade till uttömning, 21 giltiga observationer, 0 avvisade och 0 saknade/felaktiga geometrier.
- Snapshot och manifest ligger i [data-PR #677](https://github.com/dahlinrobert-lgtm/Skog/pull/677), som fortfarande är öppen. Den räknas därför inte som arkiverad på `main` eller tillagd i `complete_runs`. Befintliga tre manuellt registrerade körningar står kvar; ingen tipping-point-status ändras.

**Torvkarta/SIS – verifierad samplejämförelse, ej full källtäckning**
- Data-PR [#683](https://github.com/dahlinrobert-lgtm/Skog/pull/683) är mergad. Snapshot `20261126T225821Z` jämfördes med `20261116T125756Z` på samma 1 km × 1 km-ruta i Gräsmyr.
- Båda tjänsterna svarade HTTP 200, metadata och pixelhashar var oförändrade och båda banden i respektive prov hade 0 ändrade pixlar. Torvkarta-provet är 500 × 500 × 2 och SIS-provet 80 × 80 × 2. Detta verifierar endast dessa provfönster, inte full rasterhämtning eller nationell täckning. Ingen separat driftprofil eller uppskalningsstatus registreras här.

**Dokumentationsbedömning**
- `docs/AI_HANDOVER.md`: uppdateras med den manuellt verifierade evidensen och nästa steg.
- `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md`: `Assessed – no update required`; inga källidentiteter, insamlingsbeteenden, rättigheter eller kommersiella/kundvisningsbeslut ändrades.
- Nästa steg: granska och merge:a Samråds data-PR #677 först efter sedvanlig kontroll av datafiler och diff. Därefter kan körning #65 registreras manuellt i driftprofilen. Fortsätt bevaka riskgrindar och håll Torvkarta/SIS som lokala prover tills bredare täckning och riskprofil har verifierats.


## 2026-11-27 – Slutstatus efter arkivering och driftprofiluppdatering

Uppföljning till föregående manuella pilotgranskning:

- Samråds data-PR [#677](https://github.com/dahlinrobert-lgtm/Skog/pull/677) är mergad i commit [b90f38f](https://github.com/dahlinrobert-lgtm/Skog/commit/b90f38fc7bdd44b6b1583c46b9934525b14e2c9d). Snapshoten för 2026-11-27 ligger på `main`; filens byte length (400 407) och SHA-256 matchar manifestet exakt. Event bundle innehåller 6 source runs och 184 observationer; samtliga 21 Samrådsobservationer bevarar ursprungligt `first_observed_at`.
- Projektledarrepots [PR #97](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/97) är mergad i commit `6b28b85f28cf6db7ca1293324a74c630bfd4a5a4`. Samråd run #65 är nu manuellt registrerad som fjärde kompletta körning med samma 10 km scope-hash. Driftprofilen visar fortfarande `pilot_recurring`, `risk_assessed=false` och ingen teknisk uppskalningsbehörighet.
- Älgdata run #17 är manuellt registrerad via projektledarrepots [PR #96](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/96), mergad i commit `05ee6714aa895a8e031648a605fe2cb600701c6a`. Profilen har tre kompletta jämförbara nationella observationer (129 ÄFO, report 3, säsong 2026/2027, aktuella gränser); riskprofilen är fortsatt partiell och teknisk uppskalning inte godkänd.
- Torvkarta/SIS:s data-PR [#683](https://github.com/dahlinrobert-lgtm/Skog/pull/683) är mergad. 1 km-proven från 2026-11-26 är oförändrade jämfört med 2026-11-16. Detta är sampleevidens, inte full rasterhämtning eller nationell täckning.

**Samlad pilotbedömning:** Samråd och Älgdata har nått tipping point för expansionsgranskning. Det är inte ett beslut om uppskalning. Båda har `risk_assessed=false` eftersom leverantörsgränser/minimiintervall ännu är okända. Scope, cadence, kommersiell användning, kundvisning och vidare distribution har inte ändrats eller godkänts.

**Nästa konkreta steg:** gör en separat, evidensbaserad riskgenomgång av Samråds och Älgdatas anropspolicy (leverantörsdokumentation, minimiintervall, rate limits, retry/backoff och stoppvillkor). För Torvkarta/SIS: hitta exakt workflow-run-ID för den föregående 2026-11-16-snapshoten innan någon driftprofil eller tipping-point-status registreras. Fortsätt därefter med ordinarie inventory och manuell granskning av nya lyckade försök.

**Dokumentationsstatus:** Documented – Skogs AI_HANDOVER uppdateras. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är fortsatt bedömda utan uppdateringsbehov eftersom källidentiteter, ingestion, rättigheter och kundvisning inte ändrats.


## 2026-11-27 – PM-027: paginerad Trafikverket workflow-discovery efter PR #100

Projektledarrepots [PR #100](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/100) är mergad 2026-11-27 i commit `b8ae75dc594aede6bf298823b5b64c37a142cab4`. Den read-only källsnapshotadapterns fallback för workflows som saknas i GitHubs workflow inventory söker nu repository-wide Actions-run history i upp till tio sidor (1 000 körningar), nyast först. Endast exakt `workflow.path` accepteras. Sökningen avslutas när alla saknade konfigurerade sökvägar hittats eller historiken är uttömd. Om 1 000-gränsen nås utan träff kvarstår fail-closed `unknown`, med explicit markering att sökningen trunkerats.

Regressionstestet placerar Trafikverkets exakta workflow-sökväg på sida två efter 100 orelaterade körningar och verifierar att run #33 hittas via den exakta sökvägen. PR-kontrollerna passerade: Python unit tests, dashboard JavaScript syntax och synthetic append-only tests. Ändringen är metadata-only och ändrar inte Skogs insamling, snapshots, källscope, rättigheter eller kundvisning.

**Direkt verifierad run-history-evidens (2026-11-27):** GitHubs repository-wide Actions-historik för Skog innehöll 100 körningar på sida 1 (äldsta i sidan 2026-11-26 22:49:45 UTC) och 100 på sida 2 (äldsta 2026-11-25 21:41:55 UTC). På sida 3 hittades de exakta workflow-path-träffarna:
- [Run #33](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705661340), completed/success, 2026-11-25 21:35:00 UTC.
- [Run #32](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705067474), completed/success, 2026-11-25 21:31:03 UTC.
- [Run #31](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45703502732), completed/failure, 2026-11-25 21:20:54 UTC.
Detta visar konkret varför en ensidig fallback missade #33: 200 nyare orelaterade körningar låg före den. #33 är senaste verifierade exakta path-match. Den nya paginerade adaptern ska hitta den på sida 3, men liveverifiering genom en ny read-only inventory efter merge återstår. Tills en ny komplett jämförbar snapshot finns kvarstår båda Trafikverket-produkterna på baseline 2026-11-25.

**Dokumentationsstatus:** Documented – projektledaradaptern och dess tester är uppdaterade i PM-repot; denna handover anger merge, verifierad CI och kvarstående livekontroll. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är `Assessed – no update required`: ingen källstatus, ingestion, cadence, rättighet eller kundvisning ändrades.

## 2026-11-27 – PM-027 riskgenomgång: Samråd och Älgdata

Projektledarrepots [PR #102](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/102) är mergad i commit `baa68e6c121483c8c960f7f2d1a9d0b636944f7c`. Källprofilerna och `docs/PM027_ADAPTER_SPIKE.md` har uppdaterats med verifierad leverantörsmetadata och tydligare gräns mellan dokumenterade gränser och okända rate limits.

**Samråd**
- [Skogsstyrelsens ArcGIS REST-tjänst](https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSamrad/MapServer) anger `MaxRecordCount=2000`; samtliga tre lager (punkt, linje, polygon) anger samma gräns och `Supports Pagination=true`.
- Collectorn använder `PAGE_SIZE=300`, under publicerad maxgräns. Fyra kompletta jämförbara körningar med samma scope-hash är verifierade; senaste [run 46036924262](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46036924262) passerade och publicerade snapshot/manifest 2026-11-27 16:50 UTC.
- Minsta anropsintervall och rate limits är inte publicerade/verifierade. Collectorn saknar explicit retry/backoff. Riskstatus kvarstår därför som partial; `risk_assessed=false`.

**Älgdata**
- Senaste [run 46013595922](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/46013595922) passerade 2026-11-27 och samlade 129/129 ÄFO för report 3, säsong 2026/2027, aktuella gränser.
- Collectorn använder statistikportalens webbgränssnitt och POST-rutten `/LoadData/GetData`, sekventiellt för 129 ÄFO med upp till tre försök per område. Ingen offentlig API-kontrakt, rate limit eller minsta anropsintervall identifierades i de granskade officiella sidorna.
- Länsstyrelsens öppna data-sida beskriver Älgdata-statistiken som fritt användbar utan särskilda villkor och listar XLSX som format. Detta ändrar inte separat bedömning av historisk lagring, härledd produkt, kundvisning och vidare distribution.
- Riskstatus kvarstår som partial; `risk_assessed=false` och `scale_up_eligible=false`.

**Beslut:** inga ändringar av insamlingsintervall, parallellitet, retry-policy eller kundvisning. Behåll nuvarande sekventiella insamling och fail-closed-beteende. Nästa steg är att inhämta skriftligt besked om minsta intervall/rate limits från respektive leverantör innan uppskalning. 

**Dokumentationsstatus:** Documented – PM-repots profiler och risknotering är uppdaterade. `docs/SKOGSKOLL_SOURCE_STATUS.md` är `Assessed – no update required` eftersom åtkomst-, licens-, kundvisnings- och rolloutstatus inte ändrats.

## 2026-11-27 – Project manager read-only inventory #43: adapterverifiering efter PR #98

[Inventory #43](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46065968120) avslutades completed/success 2026-11-27 20:47:47 UTC från projektledarrepots `main`, commit `4706bb76496538bc62fc73368841345c48f59880` (PR #99). Båda jobben för PM-029 schedule gate och collector passerade; central inventory alert/write-job var skipped. Artifact [15230274599](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46065968120/artifacts/15230274599), 26 933 byte, SHA-256 `d2e77234357a0085063c2084aef37e603500b442abaeeb034c7564e76d227207`, innehåller `dashboard-data.json`.

Read model: success, 3/3 repositories, 0 repositoryfel, source registry success, 53 källor (16 med operations-block, 37 utan) och fyra riskprofiler. Säkerhetsmetadata anger `read_only=true`, `no_repository_writes=true` och `no_secrets_in_output=true`.

**PR #98 – adapterresultatet verifierat efter merge**
- För både `skogsstyrelsen.torvkarta` och `skogsstyrelsen.standortsindex_sis` redovisas senaste sample nu som `sample_complete_for_service`, med `valid_sample=true` och `sample_scope_complete=true`.
- Snapshot-ID `20261126T225821Z`; jämförelsen mot `20261116T125756Z` är `unchanged` för båda tjänsterna. Torvkarta-provet är 500 × 500 × 2 (uint8), SIS-provet 80 × 80 × 2 (int16); båda avser samma 1 km × 1 km Gräsmyr-ruta.
- Adaptern verifierar att NPZ-samplefilen finns i Git-trädet men laddar inte ned filinnehållet och räknar inte om pixelhashen. Detta är giltig tjänsteprovsevidens för metadata-/pixelövervakning, inte full rasterhämtning, nationell täckning eller en fullständig återkommande driftprofil. Ingen tipping point eller uppskalning ska härledas för Torvkarta/SIS.

**Övriga pilotprofiler bekräftade**
- Samråd: fyra kompletta jämförbara körningar med samma 10 km scope-hash; `pilot_recurring`, tipping point nådd och `review_expansion`. `risk_assessed=false`, `scale_up_eligible=false`, kundanvändning inte godkänd och separat rättighetsgrind kvarstår.
- Älgdata: tre kompletta jämförbara nationella körningar, 129/129 ÄFO för report 3 och säsong 2026/2027 med aktuella gränser; `pilot_recurring`, tipping point nådd och `review_expansion`. Riskbedömning är fortsatt partiell, `scale_up_eligible=false` och kundanvändning inte godkänd. Att kommersiell användning i källprofilen anges som villkorad/godkänd tar inte bort den separata kundvisnings- och distributionsgrinden.
- Trafikverkets Miljöwebb Landskap och NVDB Viltolyckor har fortsatt varsin komplett baslinje från 2026-11-25. Senaste workflowförsök är fortsatt unknown eftersom den konfigurerade exakta workflow-sökvägen inte hittas i workflow inventory/recent run history. Ingen run-ID kopplas in på antagande.

**Nästa konkreta steg**
1. Fortsätt ordinarie read-only inventory och kontrollera att samplefält för Torvkarta/SIS kvarstår; ingen ytterligare adapterändring behövs utifrån #43.
2. Verifiera den mergade projektledar-PR #100:s paginerade exact-path fallback i nästa read-only inventory. Bekräfta senaste Trafikverket-försök med exakt workflow-sökväg; behåll manifestet från 2026-11-25 som baseline tills en ny komplett jämförbar snapshot finns.
3. Följ upp återstående okända leverantörsgränser för Samråd och Älgdata med respektive leverantör. PR #102 verifierar Samråds MaxRecordCount=2000 och paginering, men rate limits/minimiintervall är fortsatt okända; Älgdatas portal saknar identifierat publikt API-/rate-limitavtal. Båda riskprofilerna förblir partial och uppskalning spärrad tills detta klargjorts.

**Dokumentationsstatus:** Documented – inventory #43 bekräftar adapterändringen och uppdaterar nästa steg. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är `Assessed – no update required`: inga source identities, källstatusar, insamlingsbeteenden, cadence, rättigheter eller kundvisningsbeslut ändrades.

## 2026-11-27 – Project manager read-only inventory #42 verifierad

[Inventory #42](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46064154483) avslutades completed/success 2026-11-27 20:31:51 UTC. Artifact [15230022338](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46064154483/artifacts/15230022338), SHA-256 `6d7abed530b231923d33374ffb68d4bbff7139c3dca6508f8ae0d07b4311ab31`, innehåller `dashboard-data.json`. Read model rapporterar success, 3/3 repositories, 0 repositoryfel, source registry success, 53 registrerade källor, 16 med operationsfält, 37 utan operationsfält och fyra driftprofiler. Alert-jobbet var skipped (ingen issue-skrivning).

**Live pilotbedömning i artifacten**
- Samråd: fyra kompletta jämförbara körningar, tipping point nådd, `review_expansion`; `risk_assessed=false`, `scale_up_eligible=false`, `rights_gate=separate_review_required`.
- Älgdata: tre kompletta jämförbara nationella körningar med 129 ÄFO, tipping point nådd, `review_expansion`; `risk_assessed=false`, `scale_up_eligible=false`, rättighetsgrinden är separat.
- Trafikverkets Miljöwebb Landskap och NVDB Viltolyckor: fortsatt en komplett baslinjekörning vardera; ingen tipping point.
- Torvkarta/SIS: read model behöll historisk pending-workflow-granskning i #42. Senaste samplemanifestet är dock arkiverat och har jämförbara 1 km-prov med 0 % pixeländring på båda banden. Ingen återkommande driftprofil eller nationell/full rasterkompletthet ska härledas från detta.

**Verifierad korrigering i projektledaradaptern**
[PR #98](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/98) är mergad i commit `ba402f84d29c4bf12049a87076e858dd326aad17`. Den gör geodata-adaptern tydligare med explicit samplekompletthet för enskild tjänst utan att ladda ned NPZ-innehåll eller skapa en fullständig raster-/nationell driftprofil. Regressionstester täcker giltigt sample, oberoende workflowupptäckt och risk-/rättighetsgrindar. Slutliga PR-kontroller: Python unit tests och synthetic append-only tests, båda success. PR:en ändrar inte insamling eller källscope.

**Nästa steg**
1. Kör en ny read-only inventory på main efter PR #98 och verifiera att Torvkarta/SIS sample status exponeras tydligt, utan att de räknas som återkommande komplett drift.
2. Följ upp eventuell ny veckokörning av Trafikverket. Den exakta workflowfilen `.github/workflows/trafikverket-weekly-snapshots.yml` återfinns fortfarande inte i main workflow-run-listan; inga nya körningar får kopplas dit utan exakt path/run-evidens.
3. Utred provider rate limits/minimiintervall för Samråd och Älgdata innan riskprofil kan bedömas som komplett.

**Dokumentation:** `docs/AI_HANDOVER.md` uppdateras. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` har lästs på main och bedömts `Assessed – no update required`: ingen källstatus, source registry, cadence, ingestion, rättighet eller kundvisning ändrades i detta arbete.


## 2026-11-27 – Länsstyrelsens diarier: PR #695 mergad och CI/audit verifierade

[PR #695](https://github.com/dahlinrobert-lgtm/Skog/pull/695) är mergad i `main` med merge commit `621aa168ef975a5030071b5b662434e7453437b7`. Ändringen skiljer portalens råa resultatrader från unika diarienummer efter deduplicering. Källans rapporterade total stäms av mot summan av giltiga diarienummerrader som faktiskt lästs över sidorna; unika län/diarienummer fortsätter vara identiteten för poster som lagras. Okänd total, olästa rader eller ej uttömd paginering får fortsatt inte godkännas. Persistensvalideringen har motsvarande separata kontroller för råa rader och unika poster.

**Verifierade kontroller**
- [Snapshot storage tests #607](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46066108336): hela `python -m unittest discover -s tests -v` passerade.
- [Länsstyrelsen diary history audit #75](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46066108277): regressionstester och historikaudit passerade.
- Audit-artifact [15231096142](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46066108277/artifacts/15231096142): 3 910 state records, 41 565 eventrader, inga duplicerade event-ID:n, inga eventnycklar utan state record, inga okända eventtyper och inga poster som tolkas som borttagna. Audit rapporterar 18 observation_count-mismatchar som uttryckligen klassas som äldre historikluckor; inga retroaktiva händelser ska skapas för att dölja dessa. Auditens `ok=true`.

**Avgränsning och nästa steg**
Den ursprungliga Blekinge-körningen [#46011210069](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46011210069) visade 143 råa rader på tre sidor (50 + 50 + 43), men 135 unika diarienummer efter åtta överlapp. PR #695 korrigerar avstämningslogiken för detta mönster. Efter merge har [run #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46068669201) liveverifierat komplett avstämning av 392 råa rader mot 392 unika poster över åtta sidor. Den återtestade dock inte det specifika 143/135-fallet eftersom inga överlapp förekom. Den ursprungliga ofullständiga körningen får inte omtolkas som komplett och får inte användas för frånvarobedömning; 143/135-regressionen kvarstår som en separat live-verifieringspunkt.

Källstatusen är oförändrad: pilot, delvis verifierad åtkomst/historik, kommersiell användning villkorad per handling/post och kundvisning inväntar dokumentgranskning. Ingen rättighets- eller täckningsslutsats följer av PR #695.

**Dokumentationsstatus:** Documented – kodändringen, CI och historikaudit är dokumenterade här och i `SKOGSKOLL_DATA_OVERVIEW.md`. `SKOGSKOLL_SOURCE_STATUS.md` är `Assessed – no update required`: källans åtkomst-/rättighetsstatus och kundvisning har inte ändrats.


## 2026-11-27 – PM-027 inventory #44 och fail-closed-korrigering av workflow discovery

Projektledarens [read-only inventory #44](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46068427140) avslutades `completed/success` 2026-11-27. Artifact [15230944588](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46068427140/artifacts/15230944588) har granskats lokalt. Observationstid: `2026-11-27T21:09:45.751930Z`.

- 3/3 repositories lyckades, 0 repositoryfel. Collector-tester och dashboardens JavaScript-syntaxkontroll passerade. PM-029 schedule gate passerade. Central alert/write-job var `skipped`.
- Säkerhetsfält: `read_only=true`, `no_repository_writes=true`, `no_secrets_in_output=true`.
- Källregistret lästes från Skog `main`, commit `66a1eb32b9b908cebc79c8dd6090e7d6c2fd31bc`: 53 source_id, 16 med operations-block, 37 utan och fyra kuraterade drift-/riskprofiler. Inventoryens `registry_status=seed`; detta är en lyckad inventeringsinsamling, inte bevis för att den fullständiga dagliga rapporten är etablerad.
- Skogs `source_snapshot_evidence` innehåller åtta separata käll-/produktposter: avverkningsanmälningar, Samråd, Älgdata, Trafikverkets två produkter, Torvkarta, Länsstyrelsens diarier och SIS.
- Samråd: senaste attempt run [46036924262](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46036924262) success; manifest `manifest_complete_for_configured_scope` från 2026-11-27 16:50:48 UTC. Fyra jämförbara kompletta körningar finns i den manuellt kuraterade profilen. Omfattningen är fortsatt Gräsmyr 10 km-pilot, inte nationell.
- Älgdata: run [46013595922](https://github.com/dahlinrobert-lgtm/alg-grasmyr/actions/runs/46013595922) success; dashboard och 129 snapshotfiler finns. Tre jämförbara kompletta nationella observationer för report 3, säsong 2026/2027 och aktuella gränser. Detta är kumulativ statistik, inte individuella fälthändelser.
- Trafikverket: Miljöwebb Landskap och NVDB Viltolyckor pekar separat på run [45705661340](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45705661340), success, med respektive 27 och 7 lager. Båda är fortfarande Gräsmyr-baslinjer, inte återkommande eller nationellt verifierad drift.
- Torvkarta och SIS: senaste gemensamma workflowförsök [45908028278](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278) success. Båda är markerade `new_successful_attempt_pending_review`; körningen ska inte räknas som en ny kuraterad komplett observation innan manifest/jämförbarhet har granskats.
- Länsstyrelsens diarier: senaste attempt [46066600104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46066600104) failure. Read model behåller separat den senaste kompletta snapshoten för ett query-intervall; den är inte en garanti för komplett nationell månad.
- Avverkningsanmälningar: senaste kompletta manifest är fortsatt Gräsmyr 10 km-pilotens 165 poster från 2026-11-22. Inventory #44 hittade run [43881404640](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43881404640) för `.github/workflows/national-monitor.yml`, men sökningen nådde 1 000-körningsgränsen utan att hitta den andra konfigurerade workflow-sökvägen `.github/workflows/skogsstyrelsen-complete-harvest-pilot.yml`. Den hittade körningen kan därför inte ensam fastställa senaste attempt över hela workflowuppsättningen.

**Korrigering:** projektledarrepots [PR #103](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/103) är mergad i commit `f5b6c2b19cfae53d2c0c95dc3a4094c84eb789f4`. När exact-path-fallback når 1 000 körningar innan alla konfigurerade paths hittats returneras nu aggregate `latest_attempt.status=unknown`; den kända körningen bevaras som `candidate_run`, inte som definitiv senaste körning. Regressionstestet och båda CI-jobben passerade: [unit tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46069797977) och [synthetic append-only](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46069797976).

**Leverantörsgränser – uppföljd dokumentation:** Skogsstyrelsens officiella ArcGIS-metadata bekräftar `MaxRecordCount=2000` och paginering för Samråds tre lager. Collectorns sidstorlek 300 ligger under denna gräns. De granskade officiella sidorna anger däremot inget minsta anropsintervall eller numerisk rate limit. För Älgdata anger Länsstyrelsens öppna data-sida fri användning utan särskilda villkor och användarorienterad XLSX-export, men inget publikt API-kontrakt eller anrops-SLA. Portalens POST-rutt, sekventiella 129 ÄFO och tre klientförsök per område är implementationsegenskaper, inte leverantörsgränser. Båda riskprofilerna förblir därför partiella; ingen parallellitet eller kadens har ökats.

**Nästa konkreta steg:** kör en ny manuell read-only inventory från projektledarrepots `main` efter PR #103 och kontrollera att avverkningsanmälningarnas latest attempt nu är `unknown` med den kända runnen under `candidate_run`. Granska därefter pending-run [45908028278](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278) för Torvkarta/SIS och fortsätt PM-027:s käll-för-käll-mappning. Behåll senaste kompletta snapshot oförändrad. Ingen källinsamling, källstatus, rättighet, kundvisning eller alert har ändrats av PR #103.

**Dokumentationsbedömning:** Documented – denna handover registrerar inventory #44, adapterkorrigeringen och verifierade CI-resultat. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är Assessed – no update required eftersom källidentiteter, insamlingskadens, datatäckning, rättigheter och kundvisningsstatus inte ändrades.


## 2026-11-27 – PM-027: Torvkarta/SIS får återkommande pilotprofiler

Den tidigare saknade föregående workflow-runnen för snapshot `20261116T125756Z` har identifierats som [Skog Actions run #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43871258272), `schedule/completed/success`, exakt workflow `.github/workflows/geodata-timeline.yml`. Den andra publicerade kompletta observationen är [run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278), `workflow_dispatch/completed/success`.

**Jämförbarhet verifierad direkt mot Skog main:**
- Båda snapshots använder samma Gräsmyr-ruta på 1 km × 1 km, samma EPSG:3006-bbox och samma exakta workflow.
- Torvkarta: 500 × 500 × 2, uint8. Två band med 250 000 giltiga pixlar vardera och 0 ändrade pixlar.
- SIS: 80 × 80 × 2, int16. Två band med 6 400 giltiga pixlar vardera och 0 ändrade pixlar.
- Metadata- och pixelhashar är identiska mellan 16 och 26 november. Båda snapshotmanifesten och de fyra NPZ-provfilerna (två datum × två tjänster) finns i Skog main-trädet.
- Detta är kompletthet för det konfigurerade samplefönstret, inte full rasterhämtning eller nationell täckning.

**Mellanliggande publiceringsfel:**
- Schemalagda [run #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45200233833) och manuella [run #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45907306447) klarade capture-steget men misslyckades vid commit/push mot skyddad main (`GH013`). De räknas inte som publicerade kompletta snapshotar.
- [PR #682](https://github.com/dahlinrobert-lgtm/Skog/pull/682) införde PR-baserad publicering. [Run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278) skapade data-PR [#683](https://github.com/dahlinrobert-lgtm/Skog/pull/683), som mergades.
- Endast run #5 är en lyckad schemalagd observation; run #8 är manuell. Nästa schemalagda körning efter publiceringsfixen är ännu inte verifierad.

Projektledarrepots [PR #104](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/104) är mergad i commit `6bd807248a14a2e4c5c5a7ddfc5a58929b779834`. Två separata profiler har lagts till:
- `slu.peat_map.v1` / Torvkarta: `pilot_recurring`, två jämförbara kompletta provkörningar.
- `skogsstyrelsen.standortsindex_sis` / SIS: `pilot_recurring`, två jämförbara kompletta provkörningar.

Båda når tipping point för expansionsgranskning men har `risk_assessed=false`, `scale_up_eligible=false` och separat rättighetsgrind. Request policy är sekventiell, max concurrency 1, timeout (20,120), utan retry/backoff. Leverantörens minsta intervall och rate limits är okända. Ingen kadens, geografi eller parallellitet har ändrats.

PR-kontroller passerade: [unit tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46070273959) och [synthetic append-only](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46070273970).

**Nästa konkreta steg:** kör en ny read-only inventory efter PM-PR #104 och verifiera att båda profilerna visas som `pilot_recurring`, med två jämförbara körningar och utan `new_successful_attempt_pending_review`. Verifiera samtidigt PM-PR #103:s fail-closed-resultat för avverkningsanmälningar. Följ sedan den schemalagda geodata timeline-körningen måndag 2026-11-30 04:23 UTC och Trafikverkets separata veckokörning 05:50 UTC. Behåll Gräsmyr-scope och alla rättighetsgrindar oförändrade.

**Dokumentationsbedömning:** Documented – denna handover registrerar återkommande pilotprofiler och verifierad samplejämförelse. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är Assessed – no update required: inga source identities, full källtäckning, insamlingskadens, kommersiella rättigheter eller kundvisningsstatus har ändrats.

### Länsstyrelsens diarier – diagnostikkörning #22 (2026-11-27)

[Discover Länsstyrelsen national diary groups #22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46071304504) avslutades `success`. Körningen var `diagnostics_only_no_persistence` för Blekinge, kategori B, oktober 2026, med den anpassade söktermen `en`. Diagnostikartefakt [15232378740](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46071304504/artifacts/15232378740) visar källtotal 250, 250 extraherade unika diarienummer, `pager_complete=true`, `reconciled=true` och noll processfel.

Detaljgranskning av artefakten visar fem sidor med 50 giltiga diarienummerrader vardera. Inga duplicerade diarienummer eller case-ID:n observerades. Övergångarna var numeriska `Page$2`, `Page$3`, `Page$4` och `Page$5`; sidfönstret flyttades inte och ingen ellipsåtgärd observerades. Körningen ger därför ingen ny live-evidens för framåtriktad `Page$1` eller för överlappsfallet 143 råa/135 unika. Den bekräftar däremot komplett avstämning för en femsidig sökning.

Körningen publicerade inga snapshots och ändrade inte diariedatabas eller historik. Den ursprungliga ofullständiga körningen med åtta överlapp ska fortsatt inte användas för frånvarobedömning. Nästa diagnostiska test behöver ge fler än fem sidor och ett pagerfönster som faktiskt flyttas; överlappsfallet ska verifieras separat om källan åter ger ett sådant resultat. Ingen kod- eller källstatusändring följer av run #22.

## 2026-11-27 – PM-027 inventory #45 verifierar källstatus efter PR #103/#104

Projektledarens read-only inventory [#45](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46071347643) avslutades `completed/success` 2026-11-27 21:37 UTC. Artifact [15232274708](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46071347643/artifacts/15232274708) har laddats ned och granskats. Observationstid `2026-11-27T21:36:11.704663Z`.

**Workflow och säkerhet**
- PM-029 Europe/Stockholm schedule gate passerade.
- Collector job passerade tester, JavaScript-syntaxkontroll, tokenkontroll, 3/3 registrerade repositories och artifactuppladdning.
- Central alert/write-job var `skipped` (manuell inventory).
- 0 repositoryfel; `registry_status=seed`.
- Säkerhetsfält: `read_only=true`, `no_repository_writes=true`, `no_secrets_in_output=true`. Källornas featuredata hämtades inte.

**Verifiering av PM-PR #103 – avverkningsanmälningar**
- `latest_attempt.status=unknown`, med `workflow_discovery=repository_run_history_scan_incomplete`.
- Exakt tio sidor / 1 000 repository runs genomsöktes utan att hitta `.github/workflows/skogsstyrelsen-complete-harvest-pilot.yml`.
- Den identifierade run [43881404640](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43881404640) ligger endast under `candidate_run` (completed/failure, `.github/workflows/national-monitor.yml`).
- Senaste kompletta manifest och snapshot är oförändrade: Gräsmyr 10 km-pilot, 165 poster, fångad 2026-11-22. Ingen frånvaro eller borttagning har härletts från ofullständig workflow-sökning.

**Verifiering av PM-PR #104 – Torvkarta och SIS**
- Projektledarens källregister läste sex manuellt kuraterade riskprofiler från Skog main.
- Både `slu.peat_map.v1` / Torvkarta och `skogsstyrelsen.standortsindex_sis` visar `operations_assessment.state=pilot_recurring`, två jämförbara kompletta körningar, `pilot_readiness.tipping_point_reached=true`, `recommendation=review_expansion`, `risk_assessed=false`, `scale_up_eligible=false` och `new_successful_attempt_pending_review=false`.
- Latest attempt för båda är run [45908028278](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278), `workflow_dispatch/completed/success`, exakt workflow `.github/workflows/geodata-timeline.yml`.
- Latest complete sample för båda är snapshot `20261126T225821Z`, jämförd med `20261116T125756Z`, med `valid_sample=true`, `sample_scope_complete=true`, `comparable_grid=true`, `change_status=unchanged`. Torvkarta: 500 × 500 × 2 uint8; SIS: 80 × 80 × 2 int16.
- Kommersiell och kundvisningsstatus är separata. Torvkarta har kommersiell status `verified_with_attribution` men kundvisning villkorad av attribution och scope; SIS har fortsatt separat rättighetsgranskning. Ingen rättighetsstatus ändrades av inventory.

**Övrig käll-/produktöversikt i inventory #45**
- Källregistret omfattar 53 source_id: 16 med operations-block, 37 utan; sex drift-/riskprofiler.
- Samråd har fyra kompletta jämförbara körningar och senaste manifest för Gräsmyr 10 km-pilot.
- Älgdata har tre kompletta jämförbara nationella observationer för report 3, säsong 2026/2027 och 129 aktuella ÄFO. Det är kumulativ statistik.
- Trafikverkets Miljöwebb Landskap och NVDB Viltolyckor har varsin separat Gräsmyr-baslinje (27 respektive 7 lager); återkommande körning är inte verifierad.
- Länsstyrelsens diarier har fortsatt senaste attempt failure medan senaste kompletta snapshot för ett query-intervall bevaras separat.
- Åtta source/product-evidence poster finns; inventory är fortsatt `seed`, inte full daglig rapport för alla 53 source_id.

**PM-027 nästa steg:** fortsätt käll-för-käll-mappningen för kvarvarande källor/produkter/lager. Prioritera Trafikverkets nästa kompletta veckosnapshot separat per produkt mot 2026-11-25-baslinjen; behåll exakta envelope/lager-ID. Följ Torvkarta/SIS schemalagda körning måndag 2026-11-30 04:23 UTC för att verifiera post-fix schemalagd drift. Behåll fail-closed-reglerna, senaste kompletta snapshot separat från latest attempt, och alla rättighetsgrindar.

**Dokumentationsbedömning:** Documented – inventory #45 och verifiering efter PM-PR #103/#104 är dokumenterade här. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är Assessed – no update required: ingen källa, fullständighet, geografi, insamlingskadens eller rättighetsstatus har ändrats.


## 2026-11-27 – PM-027 Länsstyrelsens diarier får kuraterad driftprofil

Projektledarens privata repo har nu sju manuellt kuraterade drift-/riskprofiler efter [PM-PR #105](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/105), mergad i commit `327a04a1d9fc945f254b71777e5b3055a76fb76a`. CI passerade [Project manager tests #46072821790](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46072821790) och [Synthetic append-only #46072821619](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46072821619). Profilen skiljer mellan månatliga manuella snapshots och daglig diarieförfrågan.

- 36 kompletta manifestintervall och 36 snapshotfiler finns, över 30 unika län/fras/registreringsperiod-grupper, två län och tolv sökfraser. Det är inte nationell eller uttömmande täckning.
- Månadskörning [#16](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43964781619) är en komplett verifierad baslinje för sex Norrbotten/category-B/oktoberintervall.
- Daglig sökning [#143](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46066600104) passerade sökning, validering och audit men misslyckades vid publicering när GH013-regeln avvisade direktpush till skyddad `main`. Ingen ny snapshot publicerades.
- Diagnostik [#22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46071304504) verifierade en femsidig sökning med 250/250 poster men var uttryckligen utan persistence.

Profilen är `pilot`, en enda verifierad månadskörning, `risk_assessed=false`; leverantörsgränser och generell retry/backoff är okända. Bevara senaste kompletta snapshot och tolka inte frånvaro i begränsade sökningar som borttagning. Metadata, handlingar/bilagor, historisk lagring, kommersiell användning och kundvisning förblir separata rättighetsgrindar.

**Nästa konkreta steg:** verifiera profilen i nästa read-only inventory (inventory #45 föregår PM-PR #105). Därefter hantera GH013-publiceringsfelet i dagliga diarieworkflowen separat med PR-baserad publicering. Trafikverkets nästa veckosnapshot per produkt och Torvkarta/SIS schemalagda körning 2026-11-30 ska fortfarande följas enligt tidigare handover.


## 2026-11-27 – Länsstyrelsens diarieworkflows använder PR-publicering

[PR #709](https://github.com/dahlinrobert-lgtm/Skog/pull/709) är mergad i [commit 0fa8491](https://github.com/dahlinrobert-lgtm/Skog/commit/0fa8491ac402635c38e8efaf8c5e7c2df5baf030). Den dagliga diarieworkflowen och den manuella månadssnapshot-workflowen använder nu PR-baserad publicering i stället för direktpush till skyddad `main`.

- Båda delar concurrency group `lansstyrelsen-diary-archive` och branch `automation/lansstyrelsen-diary-history`, så de inte konkurrerar om samma append-only manifest/state/events.
- Daglig workflow rebuildar state/events mot senaste `main`, kör audit och skapar/uppdaterar sedan en data-PR.
- Månadskörningen publicerar immutable snapshotfiler och manifestrader via samma PR-branch.
- PR-validering kör tester men samlar inte in källdata och skriver inga snapshots.
- Tester passerade: [daglig #147](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073226420), [månadssnapshot #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073226402), [diariehistorikaudit #81](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073226313).

[Post-merge daglig körning #148](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073390751) startade automatiskt efter merge och var vid denna dokumentationsuppdatering fortfarande pågående. Verifiera hela flödet inklusive PR-skapande innan publiceringsfixen klassas som liveverifierad. Om data-PR skapas ska den granskas mot audit, omfattning och append-only-historik innan merge.

**Nästa konkreta steg:** följ run #148 till slut, granska eventuell diary data-PR, uppdatera PM-profilen för senaste attempt och verifiera den i nästa read-only inventory. Följ därefter Trafikverkets nästa veckosnapshot per produkt och Torvkarta/SIS schemalagda körning 2026-11-30 04:23 UTC.

### Länsstyrelsens diarier – nationell grupp 01, diagnostikrun #25 (2026-11-27)

[Discover Länsstyrelsen national diary groups #25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073391186) avslutades `success` i `diagnostics_only_no_persistence`. Sökningen `an` för oktober 2026 gav:
- Norrbotten: 848 av 848 unika diarienummer över 17 sidor.
- Västerbotten: 874 av 874 över 18 sidor.
- Jämtland: 820 av 820 över 17 sidor.
Totalt 2 542 källträffar och 2 542 extraherade unika diarienummer. Samtliga tre intervall hade `pager_complete=true`, `reconciled=true`, inga rapporterade processfel och inga duplicerade diarienummer/case-ID:n i respektive insamling.

Artefakt [15233382741](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073391186/artifacts/15233382741) visar liveförflyttning av sidfönstret med framåtriktade ellipser: `Page$6` från logisk sida 5, `Page$11` från sida 10 och `Page$16` från sida 15, i samtliga tre län. Varje övergång hade `response_seen=true` och `page_changed=true`. På senare sidfönster fanns även bakåtriktade ellipser (`Page$5`, `Page$10` eller `Page$12`) intill framåtriktade ellipser; collectorn valde rätt framåtriktad postback. Detta är stark live-evidens för vanlig framåtriktad ellipsnavigering och avvisande av bakåtriktade val.

**Kvarstående skillnad:** ingen av de livevalda framåtriktade ellipserna använde `Page$1`; portalen använde `Page$6`, `Page$11` och `Page$16`. Den speciella framåtriktade `Page$1`-varianten är därför fortfarande endast täckt av syntetiska regressionstester. Run #25 hade inte heller överlapp mellan sidornas diarienummer; 143 råa rader/135 unika efter PR #695 är fortsatt en separat live-verifieringspunkt. Körningen var diagnostisk och publicerade inga snapshots eller ändrade historik.

**Nästa steg:** undersök om det finns ett reproducerbart sökintervall/län där portalens framåtriktade ellips faktiskt använder `Page$1`. Behåll read-only-diagnostik. Överlappsfallet testas separat om källan åter producerar överlapp.

## 2026-11-27 – Länsstyrelsens högvolymspaginering verifierad i diagnostics-only

Projektledarens [PM-PR #106](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/106) är mergad i commit `9aa4e59a9bf01573cb1f91ca292722829a3edd95`. Den kompletterar Länsstyrelsens driftprofil med diagnostics-only runs #24 och #25. CI passerade [Project manager tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46073786626) och [Synthetic append-only tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46073786669).

- Run [#24](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073035588): tre avstämda oktoberintervall för `vattenverksamhet` i Skåne, Halland och Västra Götaland: 14/11/46 poster, en sida per län.
- Run [#25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073391186): bred teknisk testfras `an` i Norrbotten, Västerbotten och Jämtland: 848/874/820 unika diarienummer på 17/18/17 sidor. Pagerfönstret flyttade sig via `Page$6`, `Page$11`, `Page$16`; 16/17/16 sidbyten bekräftades och inga duplicerade diarienummer eller case-ID:n hittades.
- Båda var diagnostics-only utan persistence. Arkivet ligger kvar på 36 kompletta manifestintervall och 36 snapshotfiler; de diagnostiska länen/frågorna räknas inte som arkiverad täckning.

Detta stärker teknisk evidens för paginering över fem sidor, men bevisar inte full länstäckning, leverantörsgränser, SLA eller kommersiella rättigheter. Profilen är fortsatt `pilot`, `risk_assessed=false`.

**Nästa steg:** utred om HTTP 500-felet i Västra Götaland / `vattenverksamhet` kan reproduceras med en avgränsad diagnostics-only-körning; lägg inte till retry/backoff innan providergränser och återhämtningsbeteende bedömts. Verifiera därefter nästa kompletta dagliga körning och att PR-publiceringen skapar en data-PR. Bekräfta den sjunde PM-profilen i nästa read-only inventory (inventory #45 föregår PM-PR #105–#107). Följ därefter Trafikverkets nästa veckosnapshot per produkt och Torvkarta/SIS schemalagda körning 2026-11-30 04:23 UTC.


## 2026-11-27 – Länsstyrelsens post-merge run #148 fail-closed vid HTTP 500

[Daglig run #148](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073390751) efter [PR #709](https://github.com/dahlinrobert-lgtm/Skog/pull/709) avslutades med källfel under sökning. Workflowtester och history audit passerade. Batchen omfattade 21 län och två fraser; artefakten innehåller 38 queryintervall: 37 lyckades och ett misslyckades. Västra Götaland / `vattenverksamhet` fick HTTP 500 / Runtime Error vid WebForms `Page$6` efter 240 extraherade källrader. Inget källtotal kunde stämmas av.

Persistence och PR-skapande hoppades över. Ingen delmängd publicerades; arkivets 36 kompletta manifestintervall och 36 snapshotfiler är oförändrade. Detta verifierar fail-closed-beteendet men inte PR-publiceringens liveväg. [PM-PR #107](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/107) är mergad i commit `e9135321ecd136ef3ad3e2d634de5f40279a0224` och registrerar #148 som senaste försök.

**Nästa konkreta steg:** vid behov gör en avgränsad diagnostics-only-reproduktion av Västra Götaland / `vattenverksamhet`. Lägg inte till retry/backoff innan leverantörens anropsgränser och återhämtningsbeteende bedömts. Bekräfta sedan en komplett daglig körning och data-PR; uppdatera PM-profilen igen först när ny evidens finns.


### Länsstyrelsens diarier – diagnostikrun #28, högvolymspaginering i grupp 04 (2026-11-27)

[Discover Länsstyrelsen national diary groups #28](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46076543847) kördes i `diagnostics_only_no_persistence` med grupp 04, oktober 2026 och anpassad teknisk sökfras `an`. Tre intervall avstämdes:
- Uppsala: 684/684 unika diarienummer över 14 sidor.
- Stockholm: 2 740/2 740 över 55 sidor.
- Södermanland: 661/661 över 14 sidor.
Totalt 4 085 källträffar/unika diarienummer över 83 sidor. Alla tre intervall hade `pager_complete=true` och `reconciled=true`; noll intervallfel och noll processfel. Artefakt [15234882262](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46076543847/artifacts/15234882262) verifierades.

I samtliga tre län följde collectorn numeriska länkar och framåtriktade fönsterellipser (`Page$6`, `Page$11`, `Page$16` och därefter femsidiga steg). På sidor med både bakåt- och framåtriktad ellips valdes framåtriktad postback; varje registrerad postback hade `response_seen=true` och `page_changed=true`. Stockholm gav 54 bekräftade övergångar, Uppsala 13 och Södermanland 13.

**Avgränsning:** ingen framåtriktad `Page$1`-ellips observerades. `Page$1` förekom som vanlig länk till första resultatsidan; den specialvariant som täcks av syntetiskt test är fortsatt inte liveverifierad. Inga sidöverlapp observerades och 143 råa/135 unika är fortsatt separat verifieringspunkt. Körningen skrev inga snapshots eller historikposter. Testfrasen `an` är en teknisk pagination-probe, inte en godkänd produktionssökfras.

**Nästa steg:** behåll pager-`Page$1` som en avgränsad öppen live-verifieringspunkt. Undersök annan portal-/sökvariant endast om det finns konkret evidens för att den ger annat pager-DOM; upprepa inte högvolymssökningar enbart för att samla fler `Page$6/11/16`-exempel. Överlappsfallet testas separat om källan åter producerar överlapp. Källstatus, snapshotarkiv och rättighetsbedömningar ändras inte.


### Diagnostics-only run #30 – två sökfraser i Blekinge (2026-11-27)

[Run #30](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46078595702) kördes från main-commit `616f86f20b4005a2daa3229c9c4db36898732251` efter merge av PR #715. Båda fraserna kördes som separata intervall för Blekinge, oktober 2026. Jobbet och samtliga steg inklusive fokuserade valideringstester avslutades `success`.

Artefakt [15236172620](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46078595702/artifacts/15236172620), SHA-256 `10d9395022af39d07ac7c7fe140993790a0c704b68e9d4f9f0d2c55c83e83487`, innehåller två JSON-intervall och summary:
- `naturvårdsbränning`: 0 källträffar, 0 extraherade ID:n, 0 sidor; `pager_complete=true`, `reconciled=true`.
- `vattenverksamhet`: 18 källträffar, 18 unika diarienummer på en sida; 18 råa matchande diarienummerrader, 0 duplicerade diarienummer och 0 duplicerade case-ID:n. `pager_complete=true`, `reconciled=true`.
- Summary: 2 förväntade och 2 observerade intervall, 2 avstämda, 0 fel och 0 processfel.

Körningen bekräftar att multi-term-workflowen exekverar båda fraserna separat och att båda resultaten avstäms. Den ger däremot **ingen** ny evidens om pagerövergångar, framåtriktad `Page$1` eller sidöverlapp: första frasen gav noll sidor och andra en sida utan pagerkontroller. Det historiska fallet 143 råa rader/135 unika reproducerades inte. Körningen var diagnostics-only; snapshots, manifest och historik påverkades inte. Det går inte att dra slutsatser om bredare källtäckning från dessa två begränsade intervall.

**Nästa steg:** återgå inte till upprepade generella testfraser. Om det finns en dokumenterad äldre sökparameteruppsättning eller en specifik länk/period som producerade 143/135, använd exakt den för en avgränsad diagnostics-only-reproduktion. Håll pager-`Page$1` och överlapp som öppna frågor tills faktisk live-evidens finns.


## Länsstyrelsen – första obegränsade live-reproduktion #1 (2026-11-27)

[Workflow run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46079282744) slutfördes med success. Samtliga steg inklusive fokuserade validerings-/pager-tester, två separata sökningar och uppladdning av diagnostikartefakt lyckades. Körningen använde workflowets standardfraser, utan registreringsdatumfilter, och var diagnostics-only.

För Blekinge:
- `naturvårdsbränning`: 0 träffar, 0 sidor; källan bekräftade nollresultat.
- `vattenverksamhet`: källtal 143, 143 råa resultatrader över tre sidor, men endast 126 unika diarienummer. Dubbletter: 17 diarienummer och 17 case-ID:n.
- Pager: `Page$2` följt av `Page$3`; båda gav ändrad sid-signatur. Ingen ellips eller framåtriktad `Page$1` observerades.

Överlapp i diagnostikens diarienummer:
- sida 1–2: 4 (4921-2024, 504-2025, 5286-2025, 5820-2025)
- sida 1–3: 12
- sida 2–3: 1 (2970-2026)

Detta reproducerar källtalet 143 från den historiska körningen #142, men **inte** dess tidigare observerade 135 unika/8 överlapp. Den nya körningen visar 126 unika/17 dubbletter. Skillnaden kan bero på att källans resultatmängd eller sidindelning förändrats sedan den historiska körningen; den här körningen ensam kan inte avgöra orsaken. Viktigt är att insamlaren nådde tre sidor och stämde av 143 råa rader mot källtalet, men det finns överlapp mellan sidor som måste dedupliceras för lagring. Ingen historik, snapshot, manifest eller event ändrades.

Artefakt: [lansstyrelsen-blekinge-unbounded-two-term-diagnostics](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46079282744/artifacts/15236345745), SHA-256 `e8d373ddc11b1f742ff0cc5d2d6d78abef87148d099bad2f4f31e60c29eb80c4`.

**Nästa steg:** jämför postidentiteterna och tids-/statusförändringar mellan run #142:s artefakt och run #1, om båda artefakterna kan läsas. Därefter avgör om 135/8 var ett tillfälligt källsnapshot eller en tidigare insamlingsskillnad. Håll framåtriktad `Page$1` som obevisad; kör #1 använde vanliga numeriska sidargument och innehöll ingen ellips.



## Länsstyrelsen – unbounded diagnostics run #2, reproducerad sidöverlapp (2026-11-27)

[Run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46080208217) kördes från `main` efter PR #721 och avslutades success. Samtliga steg passerade: frasvalidering, Chromium, fokuserade pager-/diarietester, live-sökning och artifact-upload. Artefakt [15237355728](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46080208217/artifacts/15237355728), SHA-256 `7f3668b74555e19fdb0f3e3366baa1f8efbacf1e3c55373130d4294ca0597a40`.

För Blekinge utan registreringsdatumfilter:
- `naturvårdsbränning`: 0/0, bekräftat nollresultat.
- `vattenverksamhet`: källtal 143, 143 råa rader över tre sidor, 131 unika diarienummer och 12 upprepningar. Av dessa upprepningar ligger 3 på sida 2 och 9 på sida 3; inga dubbletter på sida 1. Samma 12 upprepade diarienummer motsvarar 12 upprepade case-ID:n.
- Alla tre sidor lästes; `total_reconciled=true` och inga query-/batchfel. Sidbytena `Page$2` och `Page$3` ändrade sidornas signatur.

Jämfört med run #1 (126 unika) har run #2 116 diarienummer gemensamma, 10 endast i run #1 och 15 endast i run #2. De 116 gemensamma diarienumren har oförändrade case-ID:n, status, datum och rubriker i artefakterna. Detta är en ny observation av ändrad resultat-/sidfördelning, inte bevis för att de 10/15 ärenden har skapats eller försvunnit. De 12 sidöverlappen bör behandlas som käll-/pagerbeteende och inte som separata händelser.

Run #2:s resultat har noll överlapp mellan de tre **deduplicerade** sidlistorna efter insamlarens unika extraktion, men råa siddiagnostikrader visar 3 upprepningar sida 2 och 9 sida 3. Bevara därför rå siddiagnostik när överlapp analyseras; summera inte enbart resultatlistans unika poster.

Körningen var diagnostics-only: inga snapshots, manifest, state eller events ändrades. Source status och källregister är oförändrade. Rättighetsbedömningar är oförändrade.

**Nästa steg:** ingen kodändring ännu. Den andra reproduktionen visar att instabiliteten kvarstår i sidindelningen (run #1: 126 unika/17 upprepningar; run #2: 131/12) samtidigt som det gemensamma urvalets metadata är stabilt. Undersök först om skillnaderna kan förklaras av källans ändrade sökresultat/sortering eller genom att jämföra de råa sid-ID-listorna från båda artefakterna. Undvik en fjärde körning innan den jämförelsen är gjord. Håll all frånvaro och identitetsdifferens utanför historiska events.


## Länsstyrelsen – rå sidordning jämförd mellan unbounded run #1 och #2 (2026-11-28)

Efter merge av dokumentations-PR #722 har de fullständiga rådiagnostikartefakterna för [run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46079282744) och [run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46080208217) jämförts på sid- och diarienummernivå för Blekinge / `vattenverksamhet`.

**Sidöverlapp per körning:**

| Sidpar | Run #1 | Run #2 |
|---|---:|---:|
| 1–2 | 4 | 3 |
| 1–3 | 12 | 9 |
| 2–3 | 1 | 0 |
| Unika diarienummer i unionen | 126 | 131 |
| Råa rader | 143 | 143 |

De råa listorna innehåller 50/50/43 diarienummer per sida i båda körningarna. Dubbletterna är mellan sidor, inte upprepade rader inom en enskild sidas ID-lista. Run #1 har 17 upprepade identiteter (4+12+1) och run #2 har 12 (3+9+0).

Av 116 gemensamma diarienummer låg 43 kvar på sida 1, 45 kvar på sida 2 och 22 kvar på sida 3. Sex gemensamma ärenden flyttade från sida 3 i run #1 till sida 1 i run #2: `3389-2026`, `3708-2026`, `3717-2026`, `3765-2026`, `3769-2026` och `3913-2026`. 10 diarienummer finns endast i run #1 och 15 endast i run #2. Alla 116 gemensamma poster har identiskt case-ID, status, datum och ärenderubrik i båda artefakterna.

Den relativa ordningen för de 116 gemensamma identiteterna ändrades också: vid jämförelse av deras sammanfogade sidordning finns 1 374 omkastade par av 8 256 möjliga par (16,6 %). Detta är en jämförelse av observerad ordning, inte en förklaring till varför portalen ändrade den.

**Kodgranskning:** `scripts/search_lansstyrelsen_diary_browser.py` läser den ordning som redan renderas i resultatgriden och anger ingen egen sorteringsordning. Collectorn använder portalens `caseID` som primär identitet och diarienummer som fallback; redan sedda identiteter dedupliceras, medan råa diarienummer och siddiagnostik bevaras. De observerade överlappen är därmed synliga i artefakten och förklarar skillnaden mellan 143 råa rader och 126/131 unika poster. Pagineringen nådde tre sidor i båda körningarna med lyckade sidbyten `Page$2` och `Page$3`.

**Bedömning:** evidensen visar instabil ordning och sidplacering i källans renderade resultat mellan två tidpunkter. Den isolerar inte om orsaken är en ändrad ärendemängd, portalens sorteringsordning eller annan server-/databasvariation. Ingen kodändring motiveras nu: dedupliceringen skyddar mot dubbla events och källans 143 råa rader stäms av. Ändringar mellan körningar får inte tolkas som borttagningar eller skapa historiska events. Behåll diagnostics-only som verifieringsmetod; undvik fler identiska körningar tills en konkret hypotes eller ett nytt källbeteende motiverar dem.

**Nästa steg:** fortsätt med ordinarie daglig körning och kontrollera att den fortfarande fail-closed vid ofullständiga resultat och att upprepade case-ID:n inte skapar dubbla historikposter. Ingen ny unbounded probe eller sorteringsändring planeras utan ny evidens.

## Länsstyrelsen – identitetsjämförelse run #142 mot unbounded run #1 (2026-11-27)

Båda artefakterna har hämtats och jämförts på diarienummernivå för Blekinge, sökfras `vattenverksamhet`.

**Historisk run #142** ([artifact 15203258666](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46011210069/artifacts/15203258666)) innehåller en misslyckad sökning men fel-/diagnostiktexten bevarar sidornas diarienummerlistor och pagerövergångar. Dessa listor ger:
- sida 1: 50 råa diarienummer, 50 unika
- sida 2: 50 råa diarienummer, 45 unika
- sida 3: 43 råa diarienummer, 40 unika
- överlapp sida 1–2: 5; sida 1–3: 0; sida 2–3: 3
- union: 135 unika diarienummer; 8 upprepningar totalt.

**Unbounded run #1** ([artifact 15236345745](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46079282744/artifacts/15236345745)) ger:
- sida 1: 50 råa diarienummer, 50 unika
- sida 2: 50 råa diarienummer, 46 unika
- sida 3: 43 råa diarienummer, 30 unika
- överlapp sida 1–2: 4; sida 1–3: 12; sida 2–3: 1
- union: 126 unika diarienummer; 17 upprepningar totalt.

Identitetsjämförelse av sidornas diarienummerlistor:
- 119 diarienummer finns i båda körningarnas unioner.
- 16 finns endast i run #142: `2851-2026`, `2953-2026`, `2956-2026`, `3030-2026`, `3112-2026`, `3118-2026`, `3124-2024`, `3169-2026`, `3299-2026`, `3310-2026`, `3314-2026`, `3450-2026`, `3501-2026`, `3510-2026`, `3567-2026`, `3652-2026`.
- 7 finns endast i run #1: `2620-2026`, `3767-2024`, `3843-2026`, `4509-2026`, `4921-2024`, `5004-2025`, `504-2025`.

Båda körningarna hade samma råa sidstorlekar (50/50/43), samma källtal (143) och samma vanliga numeriska pagerövergångar `Page$2` och `Page$3`. Men sidornas innehåll och överlapp skiljer sig kraftigt, särskilt sida 3. Det visar att skillnaden 135/8 mot 126/17 inte bara är ett räknefel i totalsumman. Det kan bero på att källans resultatmängd eller sorterings-/sidvisning förändrats mellan tidpunkterna; artefakterna kan inte isolera orsaken. Vi ska därför inte behandla skillnaderna som borttagningar eller historiska händelser.

**Nästa steg:** om en ny insamling behövs, gör en enda avgränsad diagnostikkörning och jämför om resultatordning/siduppdelning stabiliserats. Ingen kodändring motiveras av denna jämförelse. Framåtriktad pager-`Page$1` är fortsatt obevisad. Historik, snapshots, manifest och events har inte ändrats.

## Polismyndighetens officiella API – första liveverifiering blockerad av saknad workflow-run (2026-11-28)

Aktuell Skog main vid granskning: `2fca09680e0a44a5877f4ff19ec5007650f521fb`. De tre obligatoriska nulägesdokumenten har lästs från main.

- Den separata workflowen `.github/workflows/polisen-official-api-evaluation.yml` och capture-/uploadskripten finns i main.
- Samtliga 467 tillgängliga schedule-runs i GitHub Actions API granskades (2026-10-24–2026-11-28). Ingen run för den officiella API-workflowen hittades. Brottsplatskartan `.github/workflows/police-events.yml` har däremot schemalagda lyckade körningar, senast 2026-11-27. Orsaken till saknad officiell run är inte fastställd.
- Workflowen saknade `workflow_dispatch`; PR lägger till en manuell trigger utan att ändra dagligt schema, API-request eller arkiveringsbeteende.
- Efter merge: starta en manuell körning från main. Verifiera HTTP-status/antal poster, capture-output, Azure `snapshot.json.gz` och `manifest.json`, metadata, read-back och SHA-256. Räkna inte startdatum för 30-dagarsutvärderingen förrän snapshoten och manifestet har verifierats.
- PM-repots befintliga `project-manager-publisher`-identitet har endast dokumenterad `Storage Blob Data Contributor` på `project-manager`-containern. Den kan inte antas läsa `police-events`.
- Skogs delade `skogskoll-github-actions`-identitet har dokumenterad Storage Account-scope med `Storage Blob Data Contributor`; återanvänd den inte i PM-repot. Föreslagen least-privilege-lösning är separat PM-OIDC-identitet med `Storage Blob Data Reader` på endast `police-events`, men Azure federation/RBAC kräver administrativ konfiguration och är ännu inte verifierad.
- Tills både faktisk snapshot och läsbehörighet finns ska PM-027 visa officiella Polisen-snapshotfält som unknown, inte som noll eller frånvaro.

Ingen snapshot, manifest, rådata, historik, alert eller kundvisning ändrades under granskningen. Kommersiella rättigheter, historisk lagring, bearbetning, kundvisning och vidare distribution förblir separata bedömningsgrindar.

**Nästa konkreta steg:** merge PR med `workflow_dispatch`, kör workflowen manuellt från main och granska första Azure-manifestet. Parallellt behöver en separat PM-OIDC-läsidentitet provisioneras med container-scope till `police-events`.

## Polismyndighetens officiella API – första verifierade snapshot #1 (2026-11-28)

[Workflow run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46134508242) kördes manuellt från main efter merge av PR #725. Run ID `46134508242`, commit `0c0f2f4a9c235a91b69dd252a5e5464428b160b2`, `workflow_dispatch`, `completed/success`.

Capture-steget rapporterade `status=complete`, 500 poster och 43 Norrbottenposter. Hämtningstid: `2026-11-28T10:18:33.505969+00:00`. Azure OIDC-login lyckades. Uploaderloggen rapporterade blob `polisen-official/runs/46134508242/attempt-1/snapshot.json.gz`, 179 666 råbytes och rå SHA-256 `b1dbd8e467d9987115d493034f0d264ab4d9887664c658ebf32a583c4412498a`, följt av `snapshot_verified=true`.

Uploaderkoden laddar ned blobben inom samma körning, gzip-dekomprimerar och verifierar rå storlek och SHA-256 innan manifestet skapas. Hela upload-/verification-steget avslutades success. **Begränsning:** den exakta manifest-JSON:en och Azure-objektets metadata har inte oberoende lästs via en separat Azure-klient; verktygsanslutningen saknar Azure Blob-läsning. Dokumentera därför verifieringen som uploaderns read-back i samma jobb, inte som en separat Azure-inspektion.

30-dagarsutvärderingen startar vid första lyckade, kompletta snapshot 2026-11-28, med mål minst 25 lyckade snapshots. Första snapshot är tyst baslinje: inga historiska events eller kundlarm genereras. Fortsätt bevara officiella API och Brottsplatskartan separat och slå inte ihop råhistorik. 500-poststaket innebär att API:t inte representerar ett komplett historiskt register. Koordinater är inte exakta händelsepositioner. Rättigheter för kommersiell användning, historisk lagring, bearbetning, kundvisning och distribution är oförändrat separata.

**PM-027 nästa steg:** ordna en separat federerad PM-identitet med `Storage Blob Data Reader` på enbart containern `police-events`, begränsad till PM-repot och ett dedikerat Actions environment. Den befintliga PM-publisher-identiteten är endast dokumenterad för containern `project-manager`; Skogs delade Storage Account-scope-identitet ska inte återanvändas. Fram tills Azure-identitet/RBAC och live-läsning testats ska PM-inventeringen visa manifest/snapshot-bevis som unknown, inte som noll.


## Avverkningsbevakning – nationell insamlare och namnstandard (2026-11-28)

- De tre obligatoriska nulägesdokumenten lästes från Skog main inför denna granskning.
- Nationell planerad-avverkning finns redan som separat schemalagt workflow: `.github/workflows/national-monitor.yml`, den 1:a och 16:e varje månad kl. 05:47 UTC samt manuellt. Det kör `scripts/monitor_national.py` och har fulla checkpoints/deltan.
- Den nationella insamlarens tester (`tests/test_monitor_national.py`) täcker delta round-trip, återuppbyggnad av deltaarkiv och gzip-läsbarhet. De täcker ännu inte själva ArcGIS-insamlingens paginering, dublett-ID:n, stabilitet i ID-inventeringen under skanningen eller fel i enskilda batchar.
- Workflowet publicerar för närvarande med direkt `git push` till `main`, till skillnad från de PR-baserade publiceringsflöden som införts på andra ställen efter repository-rule-felet GH013. Detta är en konkret risk att verifiera/förbättra innan den nationella insamlaren betraktas som driftsäker.
- GitHub-integrationen i denna granskning gav inte tillgång till en tillförlitlig lista över körningar för just `national-monitor.yml`; faktisk schemalagd drift och arkivets senaste snapshot är därför inte verifierade här.
- Källkodens nuvarande insamlingskontroll jämför hämtade ID:n med den första ID-inventeringen, men gör ingen andra ID-inventering efter featurehämtningen. En förändring i källans register under skanningen kan därför behöva fångas i en separat stabilitetskontroll.
- Namnstandard för regionala arbetsflöden: namnge workflow, rapport, UI och PR efter **syftet/fasen** (exempelvis fullständighetsvalidering, metodverifiering eller uppskalningsvalidering). Ange geografiskt testområde separat i scope-/manifestmetadata och dokumentation. Behåll befintliga dataarkivvägar och historiska run-ID:n för proveniens; geografiska namn i faktiska fastighetsbeteckningar eller källdata ändras inte.
- PR för namnändring uppdaterar användarsynliga etiketter för regional avverkningsbevakning och fullständighetsvalidering. Den ändrar inte källfrågor, geometrier, lagringsformat, snapshotinnehåll, frekvens eller larmbeteende.

**Nästa konkreta steg:** verifiera nationella workflow-körningar och senaste arkivmanifest; komplettera testerna för nationell paginering/stabilitet och ändra publicering till granskad PR om repository rules kräver det. Därefter verifiera en andra jämförbar komplett regional avverkningsanmälan-snapshot och fortsätt uppskalningsbedömningen.


## Nationell avverkningsinsamling – stabilitetskontroll och PR-publicering (2026-11-28)

- Utvecklingsarbetet utgår från main efter merge av PR #728 (merge commit `602eabd3e72fa416715cb8261feb3ad187c4c949`). De tre obligatoriska nulägesdokumenten hämtades från aktuell main innan ändringar.
- `scripts/monitor_national.py` gör nu två oberoende `returnIdsOnly`-inventeringar: före och efter featurehämtningen. Om ID-mängden skiljer sig avbryts körningen innan latest/archive skrivs.
- Insamlaren avbryter också vid dubbletter i ID-inventeringen, dubbla feature-ID:n eller feature-ID:n utanför den ursprungliga inventeringen. Befintlig kontroll av saknade ID:n och en riktad retry finns kvar.
- `tests/test_monitor_national.py` utökas med tester för fler än en batch, andra ID-inventeringen, förändrad källinventering, dubbletter och oväntade feature-ID:n.
- `.github/workflows/national-monitor.yml` kör tester separat även vid pull request. Själva insamlingen körs inte för PR-event. Schemat (1:a och 16:e kl. 05:47 UTC) och manuell dispatch behålls. Arkivuppdateringar föreslås nu via automatiserad data-PR i stället för direkt push till main.
- Ingen nationell insamling har startats av denna kodändring. Snapshotformat, full/delta-arkiv, filvägar, historik och alert-/kundbeteende är oförändrade. En instabil/partiell skanning avbryts före skrivning; skillnader i källans ID-inventering tolkas inte som borttagningar.
- PR #729 är mergad till `main` med merge commit `36b1abf62dea09106d8bca13c6e0a528df13d121`. PR-körningen för `Nationwide planned harvest archive` avslutades `completed/success`; testjobbet `Test national archive and collection safeguards` passerade. Arkivjobbet var `skipped` eftersom körningen kom från ett pull request-event. De parallella workflow-körningarna `Snapshot storage tests` och `Skogskoll customer UI tests` avslutades också `success`.
- Verifierat efter merge: ändringarna finns i `main`; ingen nationell insamling startades av PR-körningen. Faktisk nationell datainsamling, senaste arkivmanifest och schemalagd drift efter ändringen är fortfarande inte verifierade.

**Nästa steg:** invänta uttryckligt godkännande innan en manuell nationell insamling startas. Vid godkännande: granska fullständighetsdiagnostiken och data-PR:n utan att tolka instabil inventering som borttagningar. Verifiera därefter nästa schemalagda körning separat.


## Nationell avverkningsinsamling – diagnostik för saknat enskilt ID (2026-11-28)

- Första körningen efter merge av PR #729: [workflow run #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46143160009) (`46143160009`) på commit `36b1abf62dea09106d8bca13c6e0a528df13d121`.
- Testjobbet avslutades `success`. Arkivjobbet misslyckades i steget `Fetch all planned notifications nationwide` efter att 133 467 av 133 468 inventerade ID:n hämtats. Ett ID saknades även efter den dåvarande riktade retry. Data-PR-steget kördes inte.
- Loggens fel: `Incomplete nationwide result: 133467/133468 IDs fetched; 1 IDs were still missing after retry. Last known-good data preserved.`
- Det betyder inte att objektet har avregistrerats, avverkats eller att det ska tas bort ur historiken. Insamlaren stoppade före skrivning; senaste kända kompletta data bevarades.
- Ny uppföljningsändring på branch `fix/national-harvest-missing-id-diagnostics`: riktade omförsök per enskilt saknat ID, med begränsade försök, diagnostik per ID och felmeddelande som anger ID samt senaste felorsak. Fortfarande fail-closed: inget snapshot/arkiv skrivs om något ID kvarstår olöst och ingen gammal feature fylls in i aktuell körning.
- Testfall tillagda för att en saknad feature återhämtas vid individuellt återförsök och för att olöst ID rapporteras med identifierare/felorsak.
- PR #731 är mergad till `main` (merge commit `be359c39a36afa9245c49f58bad99914864a0a38`). Första nationella körningen efter merge, Actions #10, hämtade 133 468/133 468 ID:n med stabil dubbelinventering och 0 saknade ID:n. Källorsaken till det tidigare enskilda bortfallet är fortfarande inte fastställd.

**Nästa steg:** följ upp nästa jämförbara nationella körning och prioritera separat Azure-arkivering enligt lagringsgranskningen nedan. Behåll fullständighetsgrindarna och granska varje data-PR före merge.


## Nationell avverkningsinsamling – första kompletta snapshot och lagringsgranskning (2026-11-28)

- PR [#731](https://github.com/dahlinrobert-lgtm/Skog/pull/731) är mergad. Därefter kördes [Nationwide planned harvest archive #10](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46144482820) från merge-commit `be359c39a36afa9245c49f58bad99914864a0a38`; både test- och arkivjobbet avslutades `success`.
- Källdiagnostiken: 133 468/133 468 ID:n hämtade, två identiska ID-inventeringar, 0 saknade, 0 dubbletter och 0 oväntade ID:n. Inga individuella ID-retries behövdes. Körningen rapporterade `inventory_stable=true`.
- Körningen skapade en full snapshot `data/national/snapshots/20261128T124344Z.json.gz` (104 609 996 byte) och uppdaterade `data/national/latest.json.gz` (104 609 986 byte). Arkivdiagnostiken rapporterade 133 468 added, 0 updated och 0 removed. Data-PR [#733](https://github.com/dahlinrobert-lgtm/Skog/pull/733) mergades 2026-11-28 12:57:31 UTC med merge commit `24d1cdf17e7cc523dff3d4241a56a251ceb808b2`.
- Fullständighetskontrollen och workflow-resultatet är verifierade. Gzip-binärernas interna innehåll/hash och en separat restore har inte oberoende verifierats efter merge; diffverktyget kan inte visa binärdiffen.
- **Lagringsrisk:** de två aktuella filerna är cirka 99,76 MiB vardera. GitHub varnar över 50 MiB och blockerar filer över 100 MiB; filerna ligger bara cirka 242 KiB under den hårda gränsen. GitHub API rapporterade repo-storlek 671 115 KB vid granskningen. Nuvarande `data/national/` innehåller fyra stora gzip-filer om totalt cirka 387 MiB (latest plus tre daterade snapshots). Varje uppdatering av `latest.json.gz` lägger ytterligare binärhistorik i Git.
- `docs/STORAGE_INVENTORY.md` anger redan GitHub för kod/dokumentation/små manifest och Azure Blob Storage för stora/historiska snapshots. Den nationella avverkningsinsamlingen använder ännu Git som dataarkiv; ingen Azure-container, avgränsad identitet, upload, readback eller restore är verifierad för denna källa.
- Befintlig Azure-identitet `skogskoll-github-actions` har enligt lagringsinventeringen bred Storage Account-scope och delas av andra workflows. Återanvänd eller ändra inte dess RBAC utan separat konsekvensanalys. Teknisk lagring är dessutom en separat rättighetsfråga; kommersiell användning, historisk lagring och kundvisning är inte godkända genom denna körning.

**Nästa konkreta steg:** utforma separat PR för Azure Blob-arkivering av nationella avverkningsanmälningar. Krav: separat/avgränsad behörighet, immutable daterade snapshots, liten aktuell pekare/manifest i GitHub, SHA-256 och byte count, readback-audit samt restore-test. Bevara befintliga Git-snapshots och historik; skriv inte om Git-historiken. Stoppa inte befintlig Git-publicering förrän Azure-flödet är verifierat end-to-end och en kontrollerad övergång är godkänd.


## Nationellt avverkningsarkiv – delta-/Azure-design (2026-11-28)

PR #734 är mergad. En efterföljande designgranskning finns i [NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md](NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md). Viktig upptäckt: `scripts/monitor_national.py` har redan feature-delta, återspelning och 30-dagars full checkpoint. Rekommendationen är att återanvända detta format och flytta framtida råpayloads till Azure Blob efter read-only benchmark, rättighetsbedömning och separat least-privilege-behörighet. Den stora `latest.json.gz`-kopian bör på sikt ersättas av en liten manifestpekare, men endast efter konsumentinventering och verifierad restore. Inga kod-/workflow-/Azure-/RBAC- eller datalagringsändringar har gjorts i denna design-PR.

**Nästa steg:** Fas 1 read-only: benchmarka faktiska full-/deltafiler, granska rekonstruktionskedjan och verifiera konsumenter av `latest.json.gz`. Behåll Git-publiceringen och alla historiska filer oförändrade.


## Nationellt avverkningsarkiv – read-only-audit och fail-closed återspelning (2026-11-28)

PR [#739](https://github.com/dahlinrobert-lgtm/Skog/pull/739) är mergad och tillför `scripts/audit_national_archive.py`, regressionstester och ett manuellt/PR-baserat read-only-workflow. Den faktiska granskningen [Actions #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46162316748) gav `status=ok`: 3/3 daterade snapshots giltiga, 2 fulla + 1 delta, 133 468 features, 0 fel och senaste rekonstruerade tillstånd matchar `latest.json.gz`. Senaste kanoniska tillståndshash är `af8d363731b38cdc82286cda6a5b2547b0871546ef08583f9938c1dfe199e60a`.

Faktisk delta från 2026-11-01 är 96 754 321 byte (92,27 MiB), jämfört med fullsnapshot 2026-10-24 på 99 824 572 byte (95,20 MiB), cirka 3,1 % mindre. Deltat innehåller 105 234 added, 16 199 updated och 104 738 removed. Detta urval är för litet för att ändra checkpointstrategin.

PR [#740](https://github.com/dahlinrobert-lgtm/Skog/pull/740) är mergad. `read_archive_rows()` failar nu stängt vid korrupt/oläsbar snapshot, saknad eller ogiltig bas, saknad/duplicerad `checked_at`, ogiltig full snapshot eller avvikande feature count. Regressionstesterna och hela snapshot-testsviten passerade. Actions #11 testjob `success`, archive-job `skipped` på PR-event; Actions #618 `success`; read-only audit #5 `success`. Ingen insamling startades av PR-eventet och ingen produktionsdata ändrades.

**Nästa konkreta steg:**
1. Inventera alla konsumenter av `data/national/latest.json.gz` och `data/national/snapshots/` innan formatet/pekaren ändras.
2. Behåll Git-arkivet och 30-dagars checkpoint tills fler jämförbara körningar ger bättre underlag.
3. Utred separat Azure-container och least-privilege-identitet; rör inte den gemensamma Storage Account-scope-identiteten.
4. Kör syntetiskt Azure write/readback/audit/restore-test först. Ladda inte upp riktiga källdata innan permanent historisk lagring har separat rättighetsbedömts.


## 9. Konsumentinventering för nationellt avverkningsarkiv (2026-11-28)

En sökning i repots aktuella main efter data/national, national/latest.json.gz, national/snapshots/, latest.json.gz och monitor_national.py har genomförts inför eventuell ersättning av den stora latest-filen.

**Verifierade direkta referenser i repot:**

| Komponent | Användning | Bedömning |
|---|---|---|
| scripts/monitor_national.py | Skriver data/national/latest.json.gz och daterade filer under data/national/snapshots/; läser latest och spelar upp snapshots före nästa publicering. | Produktionsskrivare och intern återläsare. Kräver samordnad ändring om formatet ändras. |
| .github/workflows/national-monitor.yml | Kör insamlaren och skapar data-PR med båda sökvägarna i add-paths. | Publiceringsflöde, inte en läsande kundkonsument. |
| scripts/audit_national_archive.py | Läser latest och alla daterade snapshots för read-only-integritetsgranskning. | Diagnostik-/auditkonsument. |
| tests/test_monitor_national.py, tests/test_audit_national_archive.py | Skapar temporära arkiv och testar återspelning/audit. | Testfixturer, inte runtime-konsumenter. |

Sökningen fann ingen direkt runtime-referens till data/national/latest.json.gz eller data/national/snapshots/ i webbgränssnitt, kundapp eller andra produktionsskript i detta repo.

**Viktiga närliggande men separata flöden:**
- scripts/monitor.py, scripts/analyze_changes.py, scripts/build_harvest_event_bundle.py, scripts/property_lookup_pilot.py och docs/index.html använder den lokala/pilotbaserade data/latest.json eller data/latest_web.json. De ska inte ändras som del av en migrering av data/national/.
- docs/bevakning.html läser data/national_afo_dashboard.json från det separata repot alg-grasmyr. Det är en AFO-dashboard och inte det nationella avverkningsanmälanarkivet.
- data/skogsstyrelsen/harvest_notifications/grasmyr/ är en separat geografiskt avgränsad pilot och ska inte kopplas om av en ändring i det nationella arkivet.

**Begränsning:** GitHub-kodsökningen täcker det aktuella repot och dess indexerade standardgren. Den bevisar inte frånvaro av externa kloner, manuella nedladdare, tredjepartsintegrationer eller konsumenter i andra repos/utanför GitHub. Sådana användningar måste kontrolleras separat före borttagning eller namn-/formatändring.

**Slutsats:** Det finns ingen identifierad intern kund-/webbkonsument som kräver att latest.json.gz fortsätter vara en full payload. Men insamlaren och auditverktyget är beroende av nuvarande format, och workflowen publicerar båda filtyperna. En eventuell pekarlösning behöver därför utformas som ett separat, versionssatt manifest med explicit läs-/restore-adapter; byt inte direkt sökvägens innehåll till ett nytt schema utan samtidig kod- och teständring.

**Nästa steg:** utred en källspecifik Azure-container och separat least-privilege-identitet, men börja med syntetiska testobjekt. Bevara Git-filerna och fortsätt nuvarande publicering tills Azure write/readback/audit/restore är verifierat och rätt till permanent historisk lagring är dokumenterad.


## Nationellt avverkningsarkiv – Azure-identitetsdesign (2026-11-28)

Efter PR #742 är den interna konsumentinventeringen dokumenterad. Nästa tekniska grind är en syntetisk Azure-pilot med separat writer- och reader-identitet på container-scope. Designförslaget finns i [NATIONAL_HARVEST_AZURE_IDENTITY_DESIGN.md](NATIONAL_HARVEST_AZURE_IDENTITY_DESIGN.md). Den gemensamma identiteten `skogskoll-github-actions` har fortsatt bred Storage Account-scope och ska inte återanvändas eller ändras. Ingen Azure-resurs, identitet, RBAC, GitHub environment eller secret har skapats/ändrats. Ingen riktig källdata får flyttas innan både syntetisk write/readback/audit/restore är verifierad och rätt till permanent historisk lagring är dokumenterad. Nästa steg är att verifiera Resource Group/container i Azure och därefter invänta uttryckligt godkännande innan resurser skapas.


## Nationellt avverkningsarkiv – första main-körning efter fail-closed-merge och Azure-design merge (2026-11-28)

Efter merge av PR [#740](https://github.com/dahlinrobert-lgtm/Skog/pull/740) kördes [Nationwide planned harvest archive #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46164053008) från `main` (commit `fc939ecad5cf6f90e87f87e22ea1efcd517e730d`, event `push`). Körningen avslutades `completed/success`. Både `test` och `archive`-jobben avslutades `success`; stegen `Test national archive and collection safeguards`, `Fetch all planned notifications nationwide` samt `Create or update archive pull request` passerade. Detta verifierar att insamlaren kunde genomföra en nationell hämtning och data-PR-publicering efter fail-closed-ändringen. Runmetadata visar inte i sig antalet hämtade objekt eller om data-PR skapades respektive uppdaterades; dessa värden ska inte antas utan arkivjobbets fullständiga logg/data-PR.

PR [#743](https://github.com/dahlinrobert-lgtm/Skog/pull/743) om separat Azure writer-/reader-identitet är mergad (merge commit `f53b91ccec2b72e073983627e592da279764acd6`). Den är dokumentation/design, inte en Azure-resursleverans. Ingen Azure-container, Resource Group-kartläggning, identitet, federerad credential, RBAC-tilldelning, GitHub environment eller secret har skapats eller live-verifierats. Git-publiceringen fortsätter oförändrad; inga riktiga källdata får laddas upp förrän syntetisk Azure write/readback/audit/restore är verifierad och rätten till permanent historisk lagring är dokumenterad.

**Nästa steg:** Azure-portal/CLI-inventering av Storage Account `stskogkolldata`, Resource Group och eventuell befintlig container med read-only-åtkomst. GitHub-integrationen som används här saknar Azure Resource Manager/Blob-inventering, så denna kontroll måste göras via Azure Portal/CLI av användaren eller via en separat Azure-integration. Därefter krävs uttryckligt godkännande före någon resurs- eller behörighetsändring.


## Nationellt avverkningsarkiv – separat Azure-pilot (2026-11-28)

Azure-piloten använder separat privat container `skogsstyrelsen-national-harvest` i Storage Account `stskogkolldata` (Sweden Central), med GitHub OIDC och separata writer-/reader-identiteter. Resurs-, identitets- och RBAC-detaljer samt säkerhetsgrindar finns i [lagringsdesignen](NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md), avsnitt 11–13.

**Senast verifierat:** [Reader OIDC smoke test run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175296730) lyckades 2026-11-28. Loggen visar OIDC-login med reader, lyckad listning av containern (0 objekt) och uttryckligt nekad upload. Reader-identitetens negativa skrivtest är därmed live-verifierat.

**Historisk notering:** när detta avsnitt först skrevs återstod writer-testet. Det är nu godkänt i [run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175605189); se den senaste pilotstatusen längre ned. Custom writer role tillåter `blobs/write`, vilket även kan ge overwrite; workflowets `--overwrite false` är inte en RBAC-gräns. Utred versions-/immutability-skydd före verklig arkivering.

**Hårda begränsningar:** använd inte riktig Skogsstyrelsen-data i Azure-piloten innan permanent historisk lagringsrätt har bedömts separat. Kommersiell användning och kundvisning kräver också separata bedömningar. Ändra inte nuvarande Git-publicering eller produktionsinsamling i detta steg.


## Nationellt avverkningsarkiv – Azure-pilot, writer-test godkänt (2026-11-28)

Både de dedikerade OIDC-identiteterna är nu live-verifierade med syntetiska data:
- Reader [run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175296730): OIDC-login och containerlistning lyckades; upload nekades; containern var tom vid kontrolltillfället.
- Writer [run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175605189): OIDC-login, syntetisk upload och readback lyckades; SHA-256 matchade (`e5fc972d727a52b6d2119f99d563377b3b381ba7e2725651603f4b2c7e42cf41`); delete nekades av RBAC. Testblob finns kvar: `synthetic/writer-oidc-smoke-46175605189.txt`.

Detta verifierar de separata läsar-/skrivarbehörigheterna och write/readback/deny-delete för writer. Det är **inte** ett fullständigt arkiv-audit eller restore-test. Writer-rollens `blobs/write` möjliggör fortfarande overwrite på behörighetsnivå; klientflaggan `--overwrite false` är inte ett server-side skydd. Nästa steg är att utreda immutability/versionshantering, därefter syntetiskt end-to-end audit/restore. Ingen riktig Skogsstyrelsen-data får laddas upp innan permanent historisk lagringsrätt har bedömts separat. Kommersiell användning och kundvisning hålls också separata. Git-publicering och produktionsinsamling lämnas oförändrade.


## Nationellt avverkningsarkiv – syntetisk Azure-kedja verifierad (2026-11-28)

Efter PR [#756](https://github.com/dahlinrobert-lgtm/Skog/pull/756) passerade [synthetic WORM chain test #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181104835). Lokal audit gav 3/3 giltiga snapshots (1 full, 2 delta); writer-OIDC laddade upp fem enbart syntetiska objekt; samtliga återlästes och manifestet jämfördes byte-för-byte. Återläst fixture rapporterade `status=ok`, 4 verifierade dataobjekt, inga auditfel och latest matchade sista daterade snapshoten. Manifestet anger `synthetic_only=true` och `source_data_used=false`.

Efter uppladdningen passerade [reader read-only inventory #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181295124). Reader-OIDC listade exakt sex objekt: fem under `synthetic/worm-chain-46181104835/` plus `synthetic/writer-oidc-smoke-46175605189.txt` (69 byte). Inga andra objekt redovisades.

**Verifierat:** syntetisk writer upload/readback, manifest byte-jämförelse, fixture-/arkivaudit samt oberoende reader-inventering. **Inte verifierat:** aktivt server-side WORM-overwrite-/delete-skydd. Ingen immutability-policy har skapats eller ändrats, inga riktiga källdata har använts och produktionsinsamling/Git-publicering är oförändrade.

## Nationellt avverkningsarkiv – Azure WORM read-only-förkontroll verifierad (2026-11-28)

Den uppdaterade Azure-förkontrollen genomfördes med användarens Cloud Shell och separata reader-OIDC-inventering. Ingen Azure-resurs, policy, rolltilldelning eller produktionsinställning ändrades.

### Storage Account och container

- Subscription: `e758647f-da18-4063-adfd-f1ce79d5d2af`.
- Storage Account: `stskogkolldata`, Resource Group `rg-skogskoll-data`, region `swedencentral`, SKU `Standard_LRS`.
- Container: `skogsstyrelsen-national-harvest`; container-ID verifierat mot rätt konto.
- `hasImmutabilityPolicy=false`, `immutabilityPolicy=null`, `hasLegalHold=false`, legal-hold tags tomma. Separat immutability-policy-show gav ingen JSON-payload; container-resursens uttryckliga false-värden och legal-hold-showens false/tomma resultat ger live-evidens för att ingen policy/legal hold är aktiv vid kontrollen.
- Container public access `None`, lease `Available/Unlocked`.
- Storage Account: blobversionering enabled; blob soft delete 14 dagar; container soft delete 14 dagar. HTTPS-only, min TLS 1.2, account public blob access disabled. Public network access är Enabled och nätverksreglernas default action är Allow; detta är observerat och inte ändrat.

### RBAC och writer role

Cloud Shells container-scope-rollinventering redovisade:
- Användaren: Owner på subscription-scope.
- Gemensam principal `skogskoll-github-actions`: Storage Blob Data Contributor på hela Storage Account. Den breda rolltilldelningen får inte återanvändas eller ändras i detta arbete.
- Dedikerad reader client `6348d03f-5b10-45b8-8e50-40022b901b49`: Storage Blob Data Reader på exakt container-scope.
- Dedikerad writer client `67c08a68-0d58-4968-bb70-e3ed81b2c036`: custom role `Skog National Harvest Archive Writer` på exakt container-scope.

Writer role definition ID `02e62334-b204-4607-afbb-586a087e4e2c`, assignable scope Resource Group `rg-skogskoll-data`. Definitionen innehåller management action endast för container read samt dataActions `blobs/read` och `blobs/write`; `notDataActions` och `notActions` är tomma och ingen delete-action finns i definitionen. Beskrivningen utesluter även container management, move, add och delegation keys. Väsentlig nyans: `blobs/write` medger fortfarande overwrite i RBAC; olåst WORM behövs för server-side overwrite-skydd under retention. Denna roll saknar delete, men det är RBAC, inte WORM-delete-skydd.

### Reader inventory #5

[Nationell avverkningsarkivets reader read-only inventory #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181738249) avslutades `completed/success` 2026-11-28. Reader-OIDC loggade in och listade exakt sex BlockBlob-objekt, samma sex som i run #4, utan ytterligare objekt:
1. `synthetic/worm-chain-46181104835/latest.json.gz` – 393 byte.
2. `synthetic/worm-chain-46181104835/manifest.json` – 1 320 byte.
3. `synthetic/worm-chain-46181104835/snapshots/20260101T000000Z.json.gz` – 380 byte.
4. `synthetic/worm-chain-46181104835/snapshots/20260102T000000Z.json.gz` – 500 byte.
5. `synthetic/worm-chain-46181104835/snapshots/20260103T000000Z.json.gz` – 503 byte.
6. `synthetic/writer-oidc-smoke-46175605189.txt` – 69 byte.

### Slutsats och kvarvarande beslut

Read-only-förkontrollen är genomförd: rätt Azure-resurs, ingen aktiv policy/legal hold, endast de sex dokumenterade syntetiska objekten, avgränsad reader/writer och granskad writer-roll. Oväntat bred account-level shared principal är dokumenterad och lämnas orörd. Accountens öppna nätverksstandard är också dokumenterad och lämnas oförändrad.

**Inte verifierat:** server-side WORM overwrite-skydd eftersom ingen policy är aktiv; WORM delete-skydd ingår inte i ett olåst test och writer delete denial är RBAC; aktuell praktisk nätverksreachability/brandväggstest ingick inte. Ingen riktig Skogsstyrelsen-data har laddats upp. Git-publicering och produktionsinsamling är oförändrade.

**Nästa steg:** separat beslut krävs innan en kort, olåst container-level time-based WORM-policy skapas. Policyn gäller hela containern inklusive befintliga sex syntetiska objekt. Förslaget ska ange retention, exakt testfönster, server-side overwrite-negativtest, hash-verifiering, restore och hur retentionpolicyn lämnas efter testet. Ingen låsning, ingen delete eller cleanup, inga RBAC-/kontoändringar, ingen riktig källdata. Azure-konfiguration ändras inte utan uttryckligt separat godkännande.

---

**Nästa steg:** invänta separat uttryckligt godkännande efter att retention, testfönster, effekter på alla sex syntetiska blobbar, overwrite-test och restore-plan presenterats. Aktivera ingen policy utan det godkännandet. Ingen låsning.

---

## Nationellt avverkningsarkiv – Container-level WORM-bedömning (2026-11-28)

Den dokumenterade rekommendationen är att först utreda container-level time-based WORM på den befintliga dedikerade containern `skogsstyrelsen-national-harvest` i `stskogkolldata`. Bedömning, jämförelse, kostnadsnoteringar och syntetisk testplan finns i [NATIONAL_HARVEST_AZURE_WORM_ASSESSMENT.md](NATIONAL_HARVEST_AZURE_WORM_ASSESSMENT.md).

**Viktig verifierad Azure-nyans:** en olåst container-level policy skyddar mot overwrite men ger inte delete-skydd enligt Microsofts detaljerade container-WORM-dokumentation. Nuvarande writer nekas delete av RBAC; det negativa delete-testet bevisar därför RBAC, inte WORM. En låst policy skyddar mot både overwrite och delete, men kan inte tas bort eller kortas. Containern måste vara tom innan den kan tas bort. Låsning ingår inte i första testet och kräver separat uttryckligt beslut.

Första testet ska vara kort, olåst och endast använda syntetiska blobbar, manifest och en full-/delta-kedja. Verifiera server-side overwrite-denial, reader/writer-separation, manifest-/SHA-256-audit och byte-for-byte restore. Läs aktuell policy och containerinventering före aktivering; vänta minst 35 sekunder efter policyändring innan negativa tester. Testresultat ska tydligt skilja WORM-effekt från RBAC-effekt.

**Status:** dokumentationsleverans. Ingen Azure-policy har skapats, ändrats eller låsts. Inga riktiga Skogsstyrelsen-data har laddats upp. Git-publicering, nationell produktionsinsamling, befintliga snapshots, Storage Account-inställningar och gemensam OIDC-identitet är oförändrade.

**Nästa konkreta steg efter merge av PR #752 (2026-11-28):** genomför en separat read-only-förkontroll av Azure för exakt Storage Account/container, befintlig immutability-policy, containerinnehåll och rolltilldelningar. Förkontrollen får inte skapa eller ändra resurser. Om den visar förväntat läge ska testplanen presenteras för separat uttryckligt godkännande innan någon olåst policy eller syntetisk testsekvens aktiveras. Ingen låst policy ska aktiveras i den första testsekvensen.

**Dokumentationsstatus:** Documented för Azure WORM-bedömningen. `SKOGSKOLL_SOURCE_STATUS.md` och `SKOGSKOLL_DATA_OVERVIEW.md` är bedömda som Assessed – no update required: inga källrättigheter, källstatusar, produktionsdata eller kundvisningsbeslut har ändrats.


## Nationellt avverkningsarkiv – olåst Azure WORM-policy aktiverad (2026-11-28)

Efter separat uttryckligt godkännande skapades container-level time-based immutability policy i Azure för stskogkolldata/skogsstyrelsen-national-harvest.

- Read-only-förkontrollen omedelbart före ändringen verifierade rätt subscription, Storage Account, Resource Group och container. hasImmutabilityPolicy=false, hasLegalHold=false, container privat och lease Available/Unlocked.
- Azure CLI bekräftade att policyn skapades: immutabilityPeriodSinceCreationInDays=1, state=Unlocked, allowProtectedAppendWrites=null och allowProtectedAppendWritesAll=null.
- En separat read-back med az storage container immutability-policy show bekräftade samma policyegenskaper och ETag 8df4d86f534b96a.
- Policyn gäller hela containern, inklusive tidigare sex syntetiska objekt. Den ger overwrite-skydd under retention men inget delete-skydd i olåst läge. Writer-identitetens delete-begränsning är fortsatt RBAC och ska inte beskrivas som WORM.
- Ingen policy har låsts. Inga blobbar har raderats. Inga riktiga Skogsstyrelsen-data har laddats upp. Inga RBAC-, nätverks-, Storage Account-, Git-publicerings- eller produktionsinsamlingsinställningar har ändrats.

**Verifieringsstatus:** policyns existens, retention och olåsta tillstånd är verifierade. Server-side overwrite-denial är ännu inte testad. GitHub-workflowet kompletteras med ett negativt overwrite-försök som kräver Azure-felkoden BlobImmutableDueToPolicy, följt av byte-for-byte-readback av originalobjektet. Testet använder endast en unik syntetisk kedja och väntar minst 40 sekunder före försöket.

**Nästa steg:** granska och mergea PR med workflowtestet, kör det manuellt och verifiera att Azure nekar overwrite på serversidan. Därefter reader-inventering och manifest-/SHA-256-/restore-audit. Lämna policyn olåst och aktiv tills dess fortsatta hantering beslutats separat. Ingen automatisk policyborttagning eller cleanup.


## Nationellt avverkningsarkiv – Azure WORM server-side overwrite verifierat (2026-11-28)

[National harvest archive Azure synthetic WORM chain test #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46182519266) avslutades `completed/success` på main efter merge av PR #759.

Jobbet `synthetic-chain` (ID `141095053338`) genomförde samtliga steg framgångsrikt:
- Byggde och lokalauditerade en syntetisk full-/deltakedja med en full snapshot och två deltas; lokal rapport `status=ok`.
- Loggade in med dedikerad writer-OIDC och laddade upp fem objekt under prefixet `synthetic/worm-chain-46182519266/` med create-only-klientsemantik.
- Efter 40 sekunder försökte workflowet skriva ändrade bytes till samma `latest.json.gz`-blob med `overwrite=true`.
- Azure avvisade overwrite med exakt felkod `BlobImmutableDueToPolicy`. Workflowet läste därefter tillbaka originalblobben och `cmp` verifierade byte-identiska originalbytes. Loggen innehåller `PASS: Azure rejected overwrite with BlobImmutableDueToPolicy and original bytes remained unchanged.`
- Samtliga objekt lästes tillbaka. Manifestet jämfördes byte-för-byte. Fixture-verifieringen rapporterade `status=ok`, `objects_verified=4`, `full_snapshot_count=1`, `delta_snapshot_count=2` och inga auditfel. Loggen bekräftar `PASS: synthetic full/delta chain restored byte-for-byte and passed archive audit.`

**Slutsats:** server-side overwrite-skyddet från den olåsta container-level WORM-policyn är empiriskt verifierat för testcontainern. Azure svarade med den specifika immutability-felkoden. Syntetisk manifest-/SHA-256-audit och byte-for-byte restore passerade.

**Begränsningar och skyddsräcken:** testet bevisar inte WORM-delete-skydd eftersom policyn är olåst. Writer-rollens delete-denial är RBAC. Ingen blob har raderats, policyn har inte låsts eller tagits bort, ingen riktig Skogsstyrelsen-data har laddats upp och inga RBAC-/konto-/nätverks-/Git-publicerings-/produktionsinställningar har ändrats.

**Nästa steg:** separat read-only reader-inventering efter run #3 för att kontrollera exakt antal och namn på nya syntetiska objekt. Därefter separat beslut om hur den olåsta policyn ska hanteras. Låsning, policyborttagning och cleanup kräver separata uttryckliga beslut.


## Nationellt avverkningsarkiv – post-test reader-inventering verifierad (2026-11-28)

[National harvest archive Azure reader read-only inventory #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46183045642) avslutades `completed/success`. Jobbet `reader-inventory` (ID `141096723438`) använde dedikerad reader-OIDC och genomförde endast läsoperationer.

Inventeringen visade exakt 11 BlockBlob-objekt:
- De sex tidigare dokumenterade objekten: fem under `synthetic/worm-chain-46181104835/` och `synthetic/writer-oidc-smoke-46175605189.txt`.
- De fem nya objekten under `synthetic/worm-chain-46182519266/`: `latest.json.gz` (393 byte), `manifest.json` (1 320 byte) och tre snapshots (380, 500 respektive 503 byte).
- Inga ytterligare objekt redovisades.

Reader-identiteten kunde även läsa containerstatus via ARM read-only:
- `hasImmutabilityPolicy=true`.
- `immutabilityPeriodSinceCreationInDays=1`.
- `state=Unlocked`.
- `hasLegalHold=false`, legal-hold tags tomma.
- Container lease `Available`; `publicAccess=None`.
- Policy ETag fortsatt `8df4d86f534b96a`; ingen policyändring skedde i inventeringen.

**Slutsats:** reader/writer-separationen fungerar för den avsedda läs-/skrivuppdelningen; reader kan inventera alla 11 objekt och verifiera policy-/legal-hold-status utan att få skrivbehörighet. Tillsammans med test #3 är syntetisk upload, server-side overwrite denial, readback, manifest-/SHA-256-audit och restore verifierade.

**Skyddsräcken:** inventory #6 gjorde ingen upload, overwrite, delete eller policy-/roll-/kontoperation. Ingen riktig Skogsstyrelsen-data har laddats upp. Policyn är fortsatt olåst och aktiv. Olåst container-WORM ger inte delete-skydd.

**Nästa beslut:** besluta separat om den olåsta en-dagars policyn ska lämnas aktiv för fortsatt teknisk utvärdering eller tas bort efter granskning av retentioneffekten. Ingen låsning, borttagning, cleanup, källdataflytt eller produktionsmigrering är godkänd genom inventeringen. Permanent historisk lagring, kommersiell användning och kundvisning kräver fortsatt separat rättighetsbedömning.




## 2026-11-28 – GitHub Actions OIDC och villkorad WORM-kontroll verifierade

[National harvest conditional Azure WORM auto-lock #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) kördes manuellt från `main` på commit `de52e2cf17b8d78085398d4f3cb7afc7e814971f` och avslutades `success`.

Jobbet `conditional-lock` verifierade:
- Dedikerad WORM-locker-identitet loggade in i Azure med GitHub Actions OIDC; loggen bekräftar `Azure CLI login succeeds by using OIDC.`
- Azure-prenumerationen sattes korrekt.
- Identiteten läste blobinventeringen och container-/immutability-policy via Azure CLI med login-baserad autentisering.
- Python-guarden kördes mot den faktiska policyavläsningen och blobinventeringen och returnerade `status=WAIT`, `ready=false`, med orsak: `Lock date has not arrived; earliest allowed date is 2026-12-28.`
- Låssteget och post-lock-verifieringen hoppades över enligt villkoren. Loggen bekräftar uttryckligen: `No Azure policy mutation was performed.`

**Slutsats:** GitHub repository-variabeln, Environment/OIDC-federationen, Azure-identiteten och dess tilldelade läs-/låsningsroll fungerar tillräckligt för att workflowet ska autentisera och genomföra read-only-kontroller. Detta verifierar inte att policy-lock fungerar efter datumgrinden; själva låsningen har inte testats eller utförts. Inget ändrades i Azure av körning #23.

**Fortsatt skyddsräcke:** policyn ska ligga kvar olåst fram till tidigast 2026-12-28. Auto-lock får endast ske om samtliga dokumenterade baseline-, policy-, identitets- och datumkontroller passerar. Avvikelse eller fel ska fortsatt blockera låsning. Ingen riktig Skogsstyrelsen-data har flyttats till containern; ingen källrättighet, kundvisning eller produktionspublicering ändras av denna verifiering.

## 2026-11-28 – Villkorad WORM auto-lock för nationella avverkningsarkivet

PR #764 är mergad. Beslutet är att behålla den befintliga container-level WORM-policyn olåst under en månads utvärdering och låsa den automatiskt tidigast 2026-12-28 endast om samtliga förutsättningar är oförändrade. Policyn är fortfarande retention 1 dag, state `Unlocked`, ETag `8df4d86f534b96a`. Ingen automatisk låsning är ännu aktiv.

Utvecklingsbranch `feat/national-harvest-worm-auto-lock` förbereder:
- exakt 11-objektsinventering från reader run #6 som JSON-baslinje,
- fail-closed Python-guard och regressionstester,
- separat container-scope custom role för blob read/list, container/policy read och endast policy lock,
- Azure Cloud Shell bootstrap-script för dedikerad Entra-app/service principal och GitHub OIDC,
- GitHub Actions-workflow med daglig kontroll, datumgrind, dubbla inventerings-/policykontroller, ETag `--if-match` och readback efter låsning.

Azure-anslutning finns inte tillgänglig i denna arbetsmiljö. Därför har ingen Entra-app, service principal, federated credential eller Azure role assignment skapats. Bootstrap-scriptet måste köras manuellt i Azure Cloud Shell. Därefter ska `AZURE_WORM_LOCK_CLIENT_ID` sättas som repository-level Actions variable i GitHub. Workflow-jobbet använder GitHub Environment `national-harvest-worm-lock` för OIDC-subject och skippar säkert om repository-variabeln saknas. Ingen Azure-konfiguration har ändrats i denna utvecklingsgren.

Se [NATIONAL_HARVEST_WORM_AUTO_LOCK_PLAN.md](NATIONAL_HARVEST_WORM_AUTO_LOCK_PLAN.md) för exakta grindar, baseline och instruktioner. Källstatus och dataöversikt har inte ändrats eftersom inga datakällor eller produktionsflöden har ändrats.


## 2026-11-28 – PM-027: källspecifik snapshot-aktualitet mergad

Projektledarrepots [PR #114](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/114) är mergad 2026-11-28 i merge commit `361d061d055252ce4681a041118ad0c3e8f4fa3c`.

- PM read-only collector beräknar nu `freshness` per registrerad källa utifrån senaste kompletta snapshot och källregistrets kadens.
- Varningsgränserna är två kadensintervall: 12 timmar för var sjätte timme, 48 timmar för daglig, 14 dagar för veckovis och 62 dagar för månadsvis.
- Manuella/on-demand- och produktversionsstyrda poster får `not_scheduled`; saknad/ogiltig tidsstämpel, framtida tidsstämpel och ej stödd kadens ger `unknown`.
- Senaste workflow-försök används inte som ersättning för en saknad komplett snapshot. Stale är en driftvarning, inte en slutsats om ofullständighet eller borttagning.
- Dashboarden visar status, ålder och varningsgräns per källa.
- PR-CI: Project manager tests #251 passerade 127 tester och dashboardens JavaScript-syntaxkontroll på den första PR-commiten; Synthetic append-only tests #194 passerade 129 tester på slutlig PR-head.
- PM-repots `docs/PM027_ADAPTER_SPIKE.md` är uppdaterad med policy och evidens.

**Kvarstående verifiering:** kör en ny manuell read-only inventory från PM-repots `main` med `manage_alert_issue=false`. Granska artifacten och kontrollera att freshness-fältet finns för samtliga 53 registrerade källor och att källor med okänd/manuell kadens får rätt status. GitHub-integrationen i denna arbetsyta har ingen workflow-dispatch-åtgärd; körningen behöver startas via [Project manager inventory workflow](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/workflows/project-manager-inventory.yml).

**Dokumentationsbedömning:** `docs/AI_HANDOVER.md` uppdateras eftersom PM-027:s funktionalitet och nästa verifieringssteg har ändrats. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` är Assessed – no update required: inga källor, källdata, datatäckningar, insamlingsflöden eller rättighetsbedömningar ändrades av PM-dashboardens aktualitetsfunktion.


## PM-027 – verifiering av källspecifik freshness i read-only inventory #55 (2026-11-28)

Projektledarens inventory [run #55](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46193168737) kördes från PM-repots `main` (commit `ce89046d1c9d0e1c4c238408cc71d99679c418f1`) och avslutades `completed/success`. Collector-jobbet passerade 129 Python-tester, `node --check dashboard/app.js`, read-only-tokenkontroll, separat Azure OIDC-inloggning för Police-arkivets läsidentitet, insamling av 3/3 registrerade repos och artifact-upload. Den write-enabled centrala alert-jobben var `skipped`.

Inventory-artifact [project-manager-inventory-46193168737](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46193168737/artifacts/15282259339), artifact ID `15282259339`, SHA-256 `87697f877430cdf9fa7bb585589262faa752c11c6f5cffb89e6c5a7aa07eb835`, innehåller `dashboard-data.json`. Den är observerad `2026-11-28T21:45:34.748650Z` och läser källregistret från Skog `main`, commit `2ec0cff4477e70e1ed2cb472ed45cb2b92520c55`.

**Verifierat resultat:**
- Freshness-fält finns för samtliga **53/53** registrerade källor; inga källrader tappades.
- **9/53** källor har adapterevidens och **44/53** saknar källspecifik snapshotadapter. Täckningsstatus är därför korrekt `adapter_coverage_incomplete`, inte komplett.
- Freshnessfördelning: **7 fresh**, **2 stale**, **10 not_scheduled**, **34 unknown**.
- De två driftvarningarna är Skogsstyrelsens avverkningsanmälningar (146,3 h mot 12 h) och Länsstyrelsens publika diarium (287,16 h mot 48 h).
- Källor utan verifierad komplett snapshot får inte färskstatus enbart från senaste workflow-försök. Saknad adapter/tidsstämpel och okänd eller ej stödd kadens förblir `unknown`; manuella/on-demand- och produktversionsstyrda poster blir `not_scheduled`.
- Inventoryn var read-only: `source_feature_data_downloaded=false`, `source_repository_writes=false`; inga källfiler eller kundpublicering ändrades.

**Viktig avgränsning för fortsatt granskning:** `skogsstyrelsen.harvest_notifications` visar som senaste kompletta snapshot en 165-posters Gräsmyr 10 km-pilot från 2026-11-22, medan senaste workflow-försöket pekar på nationella `national-monitor.yml` run #10 (2026-11-28). Freshnessvärdet 146,3 h gäller alltså den adapter som i nuläget läser Gräsmyr-pilotens manifest; det får inte tolkas som en bedömning av det separata nationella avverkningsarkivet. Källans scope-/kadensmodell behöver granskas innan dashboarden används för att jämföra dessa två flöden.

**Nästa steg:** avgränsa och korrigera (om nödvändigt) harvest-adaptern så att nationellt arkiv och Gräsmyr-pilot inte blandas i samma freshness-bedömning. Därefter granska varför diariets senaste kompletta intervall är äldre än senaste lyckade sökförsök. Behåll 44 adapterlösa källor som `unknown` tills faktisk evidens och separata adapters finns. Ingen utökning av adaptertäckning ska ske genom antaganden.

**Dokumentationsstatus:** Documented – post-merge inventory #55 och artifactgranskning verifierar freshness-fält för 53 källor; två scope-/aktualitetsfrågor kvarstår.


## 2026-11-28 – nationellt metadata-manifest för avverkningsarkivet (PR mergad, liveverifiering återstår)

Skog PR [#769](https://github.com/dahlinrobert-lgtm/Skog/pull/769) mergades 2026-11-28 (merge commit `b6d16687fac23a268d20751efcb3e45d796e715a`) och implementerar ett litet `data/national/latest-manifest.json` som publiceras efter att både daterad arkivfil och `latest.json.gz` har skrivits. Manifestet innehåller käll-/produkt-ID, snapshot-ID och UTC-tid, `scope.type=national`, kompletthetsbevis från två stabila ID-inventeringar, antal, arkivtyp (full/delta), filreferenser, byteantal och SHA-256 för daterad snapshot samt senaste kompletta tillstånd. Featuredata bäddas inte in i manifestet.

Manifestbyggaren failar stängt om inventeringen inte är stabil, antalen inte stämmer, saknade/duplicerade/oväntade ID:n inte är noll eller två inventeringskontroller saknas. Manifestet skrivs atomiskt först efter lyckad komplett insamling och båda gzip-filerna. Workflowet är konfigurerat att publicera manifestet tillsammans med arkivuppdateringen. Manifestfilen har ännu inte skapats av en körning efter merge och är därför inte liveverifierad.

**Ändringsomfattning:** endast metadata/pekare; befintliga gzip-snapshots, deltaformat, schema, insamlingskadens och källrättighetsstatus ändras inte. `docs/SKOGSKOLL_SOURCE_STATUS.md` är Assessed – no update required eftersom operativ källstatus och rättighetsbedömning inte ändras. `docs/SKOGSKOLL_DATA_OVERVIEW.md` beskriver manifestets avsedda roll; manifestets faktiska publicering efter merge är ännu inte liveverifierad.

**Efter merge:** kör den ordinarie nationella arkivworkflowen vid nästa schemalagda tillfälle eller en kontrollerad manuell körning; verifiera manifestets SHA-256 mot faktiska gzip-filer och att inventoryn kan läsa manifestet metadata-only. Därefter uppdateras PM-027 harvest-adaptern att prioritera nationellt manifest och behålla Gräsmyr-pilotens evidens separat. Kör ny read-only inventory och kontrollera att nationell freshness endast baseras på verifierad nationell snapshot.


## 2026-11-28 – PM-027 nationellt manifest kopplat till projektledaradaptern

Projektledarrepots PR [#119](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/119) är mergad i commit `4f30b733b4a6088f9da1eb506954a3f9736a4cfa`. Den befintliga read-only-adaptern läser nu Skogs `data/national/latest-manifest.json` och validerar schema/source/product-identitet, `status=complete`, nationellt Sverige-scope, två stabila ID-inventeringar, reconciled ID-/feature-/record-antal, noll saknade/duplicerade/oväntade ID:n, tillåtna snapshotreferenser, matchande Git-trädsstorlekar, SHA-256-format och workflow-run-ID. Endast giltigt manifest kan bli nationell `latest_complete_snapshot`. Gräsmyr-piloten exponeras separat som `pilot_snapshot`.

**Verifierade tester:** PR-kontroller [Project manager tests #202](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46196333106) och [Synthetic append-only #265](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46196333122) passerade på slutlig PR-head. Post-merge [Project manager tests #268](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46196369645) passerade på merge commit.

**Live-status:** Senaste verifierade read-only inventory är #56 (https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46195675431), före PR #119. Ingen inventory efter merge har ännu verifierat adaptern. Kontroll mot Skog `main` 2026-11-28 gav 404 för `data/national/latest-manifest.json`; den nationella manifestpubliceringen är alltså ännu inte liveverifierad. Nästa förväntade möjlighet är den schemalagda nationella körningen 2026-12-01 05:47 UTC; schemat är inte bevis på genomförd körning.

**Begränsning:** PM-adaptern läser endast JSON-manifest och Git-trädets filmetadata. Den laddar inte ned gzip-payloads eller räknar om deras SHA-256. Arkivets separata integritetsaudit är fortsatt auktoritativ för payloadintegritet.

**Nästa konkreta steg:** efter att manifestet faktiskt finns på Skog `main`, verifiera båda refererade gzip-filerna och manifestets byte counts; kör därefter en read-only inventory från projektledarrepots `main` och granska artifacten. Bekräfta nationell `latest_complete_snapshot`/freshness och att Gräsmyr ligger separat. Om manifest saknas eller valideringen fallerar ska nationell freshness förbli `unknown`. Ingen kundfeed, kundwrite, alert, källkadens eller rättighetsstatus ändras.


## 2026-11-28 – PM-023 read-only ArcGIS-diagnostik liveverifierad

PR [#772](https://github.com/dahlinrobert-lgtm/Skog/pull/772) mergades 2026-11-28 i commit `c9dfc871cb77f93804327c198cbf7fe0eff41bd1`. PR-kontrollerna passerade: [diagnostiktester #46197311551](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197311551), [snapshot storage tests #46197311522](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197311522), [source probe #46197311494](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197311494) och [customer UI tests #46197311489](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197311489). Dokumentations-PR [#773](https://github.com/dahlinrobert-lgtm/Skog/pull/773) mergades därefter i commit `73fdcb1018a2b3579dd419533e9ea538b46b41c3`.

[Livekörning #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197560336) kördes 2026-11-28 22:37–22:38 UTC från Skog `main` på commit `c9dfc871cb77f93804327c198cbf7fe0eff41bd1` och avslutades `success`. Diagnostikens fem enhetstester passerade. Artifact [planned-harvest-service-diagnostics-46197560336](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197560336/artifacts/15283289752) innehåller rapporten; ZIP-digest är `sha256:2bf6b8c63352618cf111c3aff0b90bd34548ff8a68a8780ea308df4edb8a0413`.

**Liveutfall:** ArcGIS returnerade count 133 471 både före och efter ID-frågan. `returnIdsOnly=true` gav 133 471 OBJECTID, samtliga unika, 0 dubbletter och 0 saknade/tomma ID:n. Inventeringen är `valid=true`, med sorterad ID-lista SHA-256 `61651379cb3449d6c2414c34c434c7998cf389d87766293e27c99b6b9a114442`. Detta visar att count och hela ID-listan stämde vid denna kontrollsekvens, inte att ID:n är stabila mellan separata körningar.

Lagret är ArcGIS Server 11.1, polygonlager med `OBJECTID`, `maxRecordCount=2000`, `supportsPagination=true` och `supportsOrderBy=true`. `editFieldsInfo`, `editingInfo`, `timeInfo`, `dateFieldsTimeReference` och `globalIdField` saknas/null. Fältet `Inkomdatum` är ett datumfält men är fortsatt endast verifierat som inkomstdatum, inte ändringstid.

**Viktig metodavgränsning:** diagnostikskriptet använder ArcGIS `returnIdsOnly=true` för ID-inventeringen. Det hämtar inte feature-attribut eller geometrier och testar inte paginerad featurehämtning. Att tjänsten annonserar pagination/orderBy är positiv metadata, men inte tillräckligt bevis för att en full feature-snapshot fungerar korrekt.

**Nästa konkreta steg:** bygg ett separat, begränsat read-only test av faktisk feature-paginering med fast sortering på `OBJECTID`, liten sidstorlek och ett begränsat/repeterbart urval. Testet ska kontrollera offset-/sidgränser, överlapp/luckor, dubbletter, fältvärden/geometriflaggor, stabil count före/efter och att två oberoende genomläsningar ger samma ID-sekvens. Först därefter beslutas full nationell featurehämtning. Ingen full arkivering, kundvisning eller avisering aktiveras av diagnostiken. Partial/failed får aldrig ersätta senaste kompletta snapshot eller skapa frånvaroevidens; kommersiell rätt, historisk lagring och kundvisning bedöms separat.


## 2026-11-28 – PM-023 avgränsad feature-batchdiagnostik implementerad

PR [feature-batch-diagnostics](https://github.com/dahlinrobert-lgtm/Skog/pull/775) lägger till ett manuellt, read-only test av den faktiska insamlingsmetoden som redan används i `scripts/monitor_national.py`: `returnIdsOnly` följt av POST-frågor med `objectIds` i batchar. Testet väljer som standard 400 jämnt fördelade OBJECTID över hela nationella ID-inventeringen, hämtar attribut och geometrier två gånger och jämför kanonisk SHA-256 för resultatet. Count och hela ID-inventeringen kontrolleras före och efter.

Detta är avsiktligt **inte** offset-paginering via `resultOffset/resultRecordCount`. Den befintliga nationella insamlaren använder ID-batchning, och en parallell offset-insamlare ska inte införas utan behov. Workflowen `Planned harvest feature batch diagnostics (read-only)` kör enhetstester på PR-event och livefråga endast vid manuell `workflow_dispatch`. Den publicerar en 30-dagars artifact och skriver inga snapshots, manifest, källdata, kundposter eller larm.

**Liveverifiering återstår:** PR-checkarna validerar endast tester. Kör workflowen manuellt efter merge och granska att count/ID-inventering är stabil, två feature-pass har samma hash och samtliga batchar är kompletta. Ett lyckat stickprov är inte en ny nationell snapshot eller rättighets-/kundvisningsgodkännande.


## PM-023 – verifierad nationell feature batch-diagnostik (2026-11-28)

PR [#775](https://github.com/dahlinrobert-lgtm/Skog/pull/775) är mergad till `main` (merge commit `e04b0f5e22a56939fed908828a725a33c8e442c3`). Live workflow [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46198304057) avslutades `success`; både `test` och `live-diagnostic` passerade. Artifact [15284890340](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46198304057/artifacts/15284890340) innehåller rapporten (retention till 2026-12-28).

- Nationellt count och ID-inventering: 133 471 före/efter, identisk ID-inventering SHA-256 `6ee9a4d577da2b88e9ed0daf5cd51b3e6591d8ba1f8e9e5bc153eb90288a036a`.
- 400 jämnt fördelade OBJECTID hämtades i fyra POST-`objectIds`-batchar à 100, två kompletta pass. Båda passen returnerade 400 unika objekt och identisk feature SHA-256 `28f4f671d286bd8892781847cbe92c953c3396926d71dbefc2e7ee366161f2e2`.
- Alla rapportkontroller passerade. Detta verifierar en bounded sample, inte full nationell feature retrieval, full snapshot eller långsiktig stabilitet. Offset-paginering användes inte. Inga snapshots/larm/kundposter skrevs.
- Nästa steg: utforma fullständig nationell hämtning med befintlig ID-batcharkitektur, fullständighetskontroller, retries, fail-closed och manifest; verifiera därefter två kompletta jämförbara observationer. Rättighetsgrinden och spärren för kundvisning/larm kvarstår.


## Senaste arbetssteg – PM-023 nationell avverkningsdiagnostik (2026-11-29)

PR [#778](https://github.com/dahlinrobert-lgtm/Skog/pull/778) är mergad till `main` (merge commit `35522862e35b6a517f2f13c1feb690c69d38e59a`). Read-only-verktyget `scripts/diagnose_missing_harvest_feature_ids.py`, dess manuella workflow och sex tester finns på main. Korrigerad CI-körning [#46204068500](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46204068500) passerade; 458 tester kördes.

Nästa konkreta arbetssteg: starta workflowen **Diagnose missing planned harvest feature IDs (read-only)** manuellt med de 20 ID som finns dokumenterade i `docs/SKOGSKOLL_DATA_OVERVIEW.md`, plus några närliggande kontroll-ID:n. Den misslyckade nationella körningen #18 angav 51 olösta ID, men produktionssamlaren begränsade felmeddelandet till `unresolved[:20]`; de övriga 31 finns inte i den bevarade loggen. Bedöm därför resultatet som diagnostik av de 20 återfunna ID-numren, inte som en fullständig uppföljning av alla 51. Förbättra därefter felrapporteringen så framtida körningar bevarar samtliga olösta ID:n/diagnostik som artifact. Ändra inte fail-closed-reglerna, publicera inte ofullständiga snapshots och använd aldrig föregående snapshot för att fylla luckor.

Workflow-dispatch kan inte startas via tillgänglig GitHub-integration i denna chatt; starta den via GitHub Actions UI. Ingen live-diagnostik har ännu körts.

*Historisk notering:* ovanstående status gällde före den manuella livekörningen som dokumenteras nedan.

## 2026-11-29 – PM-023 olösta OBJECTID: read-only-utfall och fullständig felartifact

PR [#779](https://github.com/dahlinrobert-lgtm/Skog/pull/779) är mergad i commit `f71dcd52e99e4e9e924dcc3a07629a2d68f5900c`. Den manuella read-only-diagnostiken [Actions #46204335329](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46204335329) avslutades `success`; artifact [15287485132](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46204335329/artifacts/15287485132) har SHA-256 `f9b121fdd808eed70f0db62567a86a5ab1b28be11d4a4453b83d892e54a995ac`.

Rapporten testade 20 dokumenterade OBJECTID med GET/POST och GeoJSON/ArcGIS JSON: 80 förfrågningar, HTTP 200 på samtliga och 0 features för samtliga ID. ID-inventeringen var 133 392 både före och efter, med identisk SHA-256 `e22b305c0346e6d2beb6c907521900181d590091815d11ad3ea247b5d4081f73`. Inga kontroll-ID:n angavs (`neighbour_control_count=0`). Resultatet bevisar inte borttagning/avregistrering eller avverkning och omfattar inte de 31 ID som saknas i den äldre produktionsloggen.

PR [#780](https://github.com/dahlinrobert-lgtm/Skog/pull/780) implementerar den kompletterade felrapporteringen: vid olösta feature-ID:n skrivs samtliga ID:n, retry-status, ursprunglig ID-inventering och batchdiagnostik till en separat JSON-rapport som laddas upp som 30-dagars GitHub Actions-artifact även när insamlingsjobbet misslyckas. Rapporten ingår inte i data-PR:n eller arkivet. Fail-closed-beteendet och bevarandet av senaste kompletta data är oförändrat. PR [#780](https://github.com/dahlinrobert-lgtm/Skog/pull/780) mergades till `main` i commit `b83c4f01fb9d3a67d330972c3f400ed880946fbd`. Efterkontroller från merge-committen passerade:

- [Nationwide planned harvest archive #22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46205050488) – `success`.
- [Snapshot storage tests #652](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46205050511) – `success`.
- [Skogskoll customer UI tests #503](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46205050519) – `success`.
- [GitHub Pages build/deployment](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46205049531) – `success`.
- [Regional forest-change monitoring validation](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46205050587) – `success`.

Nästa steg är att granska den fullständiga diagnostikartifacten vid nästa naturliga misslyckade nationella körning; skapa inte ett avsiktligt produktionsfel.
 
## 2026-11-29 – PM-023 nationellt avverkningsmanifest publicerat och arkivkedjan auditerad

Den fullständiga nationella körningen [Nationwide planned harvest archive #22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46205050488) från commit `b83c4f01fb9d3a67d330972c3f400ed880946fbd` skapade snapshot `20261129T001104Z` och manifest `data/national/latest-manifest.json`. Data-PR [#744](https://github.com/dahlinrobert-lgtm/Skog/pull/744) mergades 2026-11-29 i commit [`18f300cbe7bbcb75c8ffa715d7c11e968f914d9c`](https://github.com/dahlinrobert-lgtm/Skog/commit/18f300cbe7bbcb75c8ffa715d7c11e968f914d9c).

**Verifierad insamling och manifest:**
- `status=complete`, nationellt Sverige-scope, `where=1=1`, utan spatialt filter.
- 133 392 objekt/ID, två stabila ID-inventeringar, noll saknade efter retry, noll duplicerade och noll oväntade ID:n.
- 534 batchar om högst 250; samtliga 133 392 begärda ID:n returnerades exakt en gång. Ingen transfer-limit överskreds.
- Delta `data/national/snapshots/20261129T001104Z.json.gz`: 46 183 byte, SHA-256 `866e7a41a0c8102daa5aa2d23321563f9b43666ad204a219a140a0408c599d00`; 18 tillagda, 8 uppdaterade och 94 borttagna enligt en komplett körning.
- Manifestets latest-state pekar på `data/national/latest.json.gz`, 104 600 699 byte, SHA-256 `1d452eb6a4d65f41c83a9f68720186836728b3c70b817ed0e3b623b12068210e`.

**Read-only audit:** [National harvest archive read-only audit #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46206023385) avslutades `success`. Jobbet passerade auditens tre enhetstester och den faktiska återspelningen/auditen. Artifact [15305750674](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46206023385/artifacts/15305750674), digest `sha256:9ca7706e3a97587e5e1b66e0f18c63d0c09da1f63fc75130393ceb7cca2f1a55`, rapporterar `status=ok`, 4/4 giltiga daterade snapshots (2 fulla + 2 delta), 133 392 rekonstruerade features, noll auditfel och `latest_matches_last_dated_snapshot=true`. Rekonstruerad kanonisk state-hash är `0209da1a6baae4a003376ceb86c48edb057abd7dc57bf630d9f315f618da3b89`.

**Avgränsning:** auditverktyget verifierar gzip/JSON-läsbarhet, delta-bas/återspelning, featureantal och att latest motsvarar sista daterade arkivstate. Det rapporterar inte en oberoende omräkning av manifestets SHA-256 för gzip-filerna. Manifestets deklarerade byteantal matchar Git-objektens storlekar i PR-head, men payloadhasharna ska inte beskrivas som separat readback-verifierade av auditrapporten.

Git-historik och tidigare snapshots har bevarats. Ofullständiga körningar ska fortsatt inte ersätta latest eller skapa frånvaroevidens. Manifestet och snapshotpubliceringen ger inte i sig kommersiell rätt, kundvisning eller aviseringstillstånd. Nästa steg är att verifiera PM-027-adaptern genom en read-only inventory på projektledarrepots main, inklusive nationell `latest_complete_snapshot` och att Gräsmyr-piloten ligger separat. Azure-arkivmigrering och WORM-grindar är separata fortsatta arbeten.



## 2026-11-29 – PM-027 manifeststorlek korrigerad och mergad

Projektledarrepots PR [#121](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/121) är mergad till dess `main` 2026-11-29 10:42 UTC i commit `03086c296dd9757259dddecfd2addd5c38916b44`. Ändringen höjer PM-027-adapterns övre gräns för JSON-manifest från 100 000 till 1 000 000 byte; den separata 100 000-byte-gränsen för JSONL-index är oförändrad. Regressionstester täcker manifeststorleken 274 567 byte och avvisning över 1 MB.

Verifierade kontroller:
- PR [Project manager tests #46253518151](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253518151): success, 138 tester.
- PR [Synthetic append-only tests #46253518202](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253518202): success, 138 tester.
- Post-merge [Project manager tests #46253622627](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253622627): success.

**Liveverifiering återstår:** read-only inventory #59 ([run 46253206203](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253206203)) misslyckades före ändringen. En ny manuell körning av workflowen `Project manager read-only inventory` måste startas från projektledarrepots `main`, med `manage_alert_issue=false`. Denna chatt har ingen GitHub Actions workflow-dispatch-åtgärd; starta körningen via [GitHub Actions](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/workflows/project-manager-inventory.yml).

Vid granskning ska följande bekräftas i artifact/read model:
1. inventory avslutas `completed/success` och artifact laddas upp;
2. `skogsstyrelsen.harvest_notifications.latest_complete_snapshot` får nationell status endast om manifestets alla befintliga valideringar passerar;
3. Gräsmyr-piloten redovisas separat och driver inte nationell freshness;
4. ingen gzip-featurepayload har hämtats av PM-adaptern och ingen issue-sidoeffekt har körts.

Fram till dess är PM-027-kodändringen mergad och CI-verifierad, men liveinventeringens nationella freshness-resultat är **inte verifierat**. Ingen kommersiell rätt, kundvisning eller avisering aktiveras av denna ändring.


## 2026-11-29 – PM-027 liveverifiering godkänd (inventory #60)

Den manuella [Project manager read-only inventory #60](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253906945) avslutades completed/success från projektledarrepots main, commit 03086c296dd9757259dddecfd2addd5c38916b44.

Verifierad körning:
- PM-029-kadensgrinden passerade.
- Collector-enhetstester: 138/138 godkända.
- Dashboardens JavaScript-syntaxkontroll passerade.
- Read-only token fanns konfigurerad och Azure OIDC-inloggningen lyckades.
- Collect registered repositories avslutades success med 3/3 repositories.
- Inventory-artifact [project-manager-inventory-46253906945](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253906945/artifacts/15307415664) laddades upp (39 274 byte; SHA-256 för ZIP-artifacten 77c160888c51cb0fa9767d33d9de8530aea26824248b03668af12c44cffdabe1).
- Alert-jobbet Central inventory alert (hourly/write-enabled) var skipped; ingen issue-sidoeffekt kördes.

PM-027:s read model exponerar nu:
- skogsstyrelsen.harvest_notifications.latest_complete_snapshot med scope national, status manifest_complete_national och freshness fresh.
- Snapshot 20261129T001104Z, 133 392 features; manifestets inventory checks omfattar 2 kontroller och rapporterar 0 saknade, 0 dubbletter och 0 oväntade ID:n.
- Snapshotålder 10,59 timmar vid inventoryn, mot freshness-tröskel 12 timmar.
- Gräsmyr redovisas separat som local_pilot, 165 features. Piloten driver inte nationell freshness.

**Avgränsning:** PM-027 läser manifestmetadata och Git-trädets filreferens-/storleksmetadata. Den hämtar inte gzip-featurepayloads och utför inte en oberoende readback/hashkontroll av gzip-innehållet. Inventory-resultatet verifierar därför manifestets metadata-/kompletthetskontrakt och freshness, inte payloadintegritet genom full återläsning.

Källregistret på Skog main anger fortsatt kommersiell status conditional och kundvisning pending_product_layer_check för Skogsstyrelsens avverkningsanmälningar. Inventory #60 ändrar inte rättigheter, kundvisning eller aviseringstillstånd.

**Status:** PM-027:s manifeststorleksfix är kodmässigt mergad, CI-verifierad och liveverifierad genom inventory #60. Nästa separata arbetsområde är fortsatt integritets-/arkiveringsgranskning inför Azure/WORM; denna inventory är inte en WORM- eller payload-restore-audit.


## 2026-11-29 – WORM auto-lock: datumgrindens ordning behöver korrigeras

Efter PM-027 inventory #60 granskades WORM auto-lock-workflowen på Skog main. PR #765 är mergad och workflow [run #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) visar lyckad OIDC-login med separat locker-identitet (client ID 071b823e-18a8-442b-9d53-493d4c150817), vald Azure-prenumeration samt lyckade read-only-anrop för blobinventering och container-/policyegenskaper. Ingen policyändring gjordes; guard status WAIT eftersom tidigaste låsdatum är 2026-12-28.

**Kontrollgap identifierat:** `scripts/national_harvest_worm_lock_guard.py` returnerar WAIT för datum före 2026-12-28 innan den jämför policy och blobinventering med den frysta baslinjen. Därmed upptäcker de dagliga körningarna inte baslinjeavvikelser före datumgrinden, trots att Azure-data läses. PR [#786](https://github.com/dahlinrobert-lgtm/Skog/pull/786) innehåller fixen som flyttar datumkontrollen efter policy- och blobjämförelsen samt regressionstester: intakt baslinje före datumet => WAIT; policy- eller blobdrift före datumet => BLOCKED. PR-kontroller återstår. Låsning ska fortsatt vara omöjlig före 2026-12-28.

Ingen Azure-policy, blob, roll eller identitet ska ändras som del av denna kodfix. Efter merge ska workflowen köras read-only manuellt för att bekräfta WAIT på oförändrad baslinje. Närmare måldatumet krävs ny read-only-inventering och separat verifiering av identitet/rolltilldelning. Ingen låsning eller cleanup är godkänd nu.


## 2026-11-29 – WORM datumgrindsfix mergad

PR [#786](https://github.com/dahlinrobert-lgtm/Skog/pull/786) är mergad i commit `80d3837c62a61b54ea7d74e195dc4d88fc27da41`. Fixen flyttar datumkontrollen efter policy- och blobinventeringsjämförelsen. Oförändrad baslinje före 2026-12-28 ger WAIT; avvikande policy eller blobinventering ger BLOCKED. PR-kontrollerna verifierade 18 WORM-guardtester och 461 tester totalt. Post-merge build, test, customer UI och deploy är success. Main-monitor-workflowen som triggas av scriptändringen kör separat och är inte del av guardens testsvit.

**Nästa steg:** kör [National harvest conditional Azure WORM auto-lock](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/national-harvest-worm-auto-lock.yml) manuellt från main före 2026-12-28. För oförändrad Azure-baslinje ska den nu passera policy-/inventeringsjämförelsen och därefter returnera WAIT. Om den returnerar BLOCKED ska orsaken granskas; lås inte. Ingen Azure-policy, blob, roll eller identitet får ändras i denna verifiering. Själva låsningen får ske tidigast 2026-12-28 och endast om samtliga villkor fortfarande passerar.


## 2026-11-29 – Monitor #636 och completed-harvest scope-grind

[Regional forest-change monitoring validation #636](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46254741755) avslutades success. Alla steg passerade: monitor, web dataset, completed-harvest snapshot, notification history, change analysis, canonical event bundle och uppdatering av snapshot-PR #732.

Verifierade utdata:
- Completed-harvest-frågan returnerade 1 631 features.
- Snapshotarkivet skrev ett delta på 4 620 632 byte (uppskattad besparing 25,7 % mot full komprimerad snapshot).
- Analysen läste 386 planerade snapshots utan oläsbara filer och 1 631 completed geometries.
- Event bundle: 184 canonical events, 163 event chains, 8 candidate relationships; schema validation passed. Satellitindikationer ingår inte.
- PR #732 uppdaterades med nya datafiler och snapshotarkiv.

**QA-avvikelse:** completed-harvest-utdata rapporterade 1 057 nya och 1 057 saknade ID:n, men koden jämförde ID-mängder utan att kontrollera identisk query-scope fingerprint. Värdena är därför inte verifierade tillkomster eller bortfall. Notification history har en separat scope-grind för anmälningar; den skyddar inte completed-harvest-lagret.

Separat fixgren inför jämförbarhetsgrind på query scope, ny baseline vid ändrad/okänd scope, stopp vid korrupt tidigare latest och full checkpoint vid scope-byte. Oförändrad scope behåller vanlig delta-/historikfunktion.


## 2026-11-29 – Post-merge monitor #637: snapshot baseline regression

Post-merge [Regional forest-change monitoring validation #637](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46268995307) stoppade i Snapshot completed-harvest polygons. Rotorsak: NameError: name 'is_baseline' is not defined i scripts/snapshot_completed.py. Jämförelsefunktionen hade redan flyttats till compare_completed_latest(), men snapshotutdata refererade fortfarande till den borttagna lokala variabeln. Snapshotsteget avbröt innan latest/arkiv skrevs; efterföljande notification history, change analysis och event bundle kördes därför inte.

Separat fixgren fix/completed-harvest-snapshot-baseline-result ändrar utdatafältet till comparison[baseline] och lägger ett integrationstest som kör snapshot_completed.main() med mockad source response och arkivskrivare. Det säkerställer att baseline-körningen faktiskt skriver completed_latest.json med status baseline och tomma new/missing-listor utan NameError. Ingen källdata eller tidigare historik ändras.


## 2026-11-29 – WORM livekontroll och completed-harvest snapshotfix

**WORM #27:** [workflow #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46255318264) från main avslutades success. OIDC-login, subscription selection och read-only policy-/blobinventering passerade. Guarden returnerade `WAIT`: baslinjen var oförändrad och låsdatumet är 2026-12-28. Lock och post-lock verifiering hoppades över. Loggen bekräftar att ingen Azure policy mutation utfördes. Lock-actionen är inte live-testad.

**Monitor #636 och scope-fix:** Monitor #636 hämtade 1 631 completed-harvest features och uppdaterade PR #732. Siffrorna 1 057 nya/1 057 saknade ID:n var inte tillräckligt underlag för att dra slutsatser om källförändringar. PR [#788](https://github.com/dahlinrobert-lgtm/Skog/pull/788) är mergad i commit `1a3af4e15ab67278a1c6779fec1d66579e67c4ed` och kräver identisk query-scope fingerprint för latest-jämförelser; scope-byte skapar full checkpoint utan removal-delta.

**Post-merge regression:** Monitor #637 föll med `NameError: is_baseline is not defined` efter att jämförelselogiken flyttats. Körningen avbröts innan completed latest eller arkiv skrevs och efterföljande analyssteg hoppades över. PR [#791](https://github.com/dahlinrobert-lgtm/Skog/pull/791) är nu mergad i commit `ecbb94c5f5e2e7430403075e713d7a5c69c689aa`. Fixen använder `comparison["baseline"]` och ett integrationstest kör `snapshot_completed.main()` med mockad källa. PR-kontroller: 13 completed snapshot-store-tester, 7 evidence transition-tester, 468 tester i bredare svit, audit och customer UI alla success. Post-merge monitor #638 återstår att granska.


## 2026-11-29 – Post-merge monitor #638 verifierad

[Regional forest-change monitoring validation #638](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46270710300) efter merge av PR #791 avslutades `completed/success`. Samtliga steg passerade: monitor, web dataset, completed-harvest snapshot, historical notification register, change analysis, canonical planned-harvest event bundle och create/update snapshot PR.

Completed-harvest snapshot, körd 2026-11-29T14:04:28Z:
- 1 631 features.
- `comparison_status=comparable`, `scope_transition=same`.
- 1 057 nya ID:n, 1 057 saknade ID:n och 1 ändrad geometri.
- Arkiv `data/snapshots/completed_20261129T140428Z.geojson.gz`, deltaformat, 4 620 630 byte mot uppskattat 6 215 404 byte fullkomprimerat (25,7 % besparing).

Samma scope är nu uttryckligen verifierat för just denna körning. ID-talen är fortfarande skillnader mellan två observationer; `missing_ids` är inte i sig bevis för radering eller avverkning. De ska tolkas tillsammans med eventkedjor och övrig evidens, och inga historiska objekt raderas av snapshotprocessen.

Monitor #638:s event bundle- och snapshot-PR-steg avslutades success. Den automatiska snapshot-PR:n #732 har därefter mergats; eftergranskning och kvarvarande kvalitetsrisk dokumenteras i avsnittet nedan.


## 2026-11-29 – Monitor #638 snapshot-PR #732 mergad och eftergranskad

Den automatiskt skapade data-PR:n [#732](https://github.com/dahlinrobert-lgtm/Skog/pull/732) mergades 2026-11-29 kl. 15:03:50 UTC i commit `cd25fcbdeb025fd5c25adcfe9956b69a29ee3850`. Den uppdaterade 11 datafiler, bland annat planned/completed latest, change analysis, notification history, event bundle och två snapshotarkiv. Inventory-kontrollen för PR-head avslutades success; merge-commitens Pages build/deployment avslutades också success. Detta är verifiering av publicering/build, inte en separat semantisk kvalitetskontroll av samtliga historiska ID-skillnader.

Eftergranskning av mergad data:
- `change_analysis.json` läste 386 planned snapshots, med 30 jämförda persistence-par och ett par som uttryckligen markerats inkomparabelt på grund av scope-byte.
- 18 av de 30 jämförda paren visar cirka 159–160 ID:n tillkomna och lika många saknade. Exempelvis hade snapshots 20261026T201132Z och 20261026T202137Z båda 164 features, men delta innehöll 159 tillkomna och 159 borttagna ID:n.
- `notification_history_events.jsonl` innehåller 6 195 härledda händelser: 3 052 `reappeared_or_newly_observed`, 3 053 `not_returned`, 89 `scope_changed` och en `comparison_skipped_scope_changed`. Semantiken anger uttryckligen att frånvaro inte betyder avverkning, avbokning, radering eller utgång.
- Eventbundle innehåller 184 observationer, 184 events, 184 evidence-poster, 8 relationer och 163 kedjor. Samtliga 163 kedjors event- och observationsreferenser kunde matchas; inga dubbletter av event-/observations-ID hittades. Innehållet omfattar 163 avverkningsanmälningar och 21 samrådsärenden.

**Kvalitetsrisk att åtgärda:** `scripts/monitor.py` beräknar `new_cut_features` genom att jämföra aktuell query enbart med ID:n i föregående `data/latest.json`. Den använder inte den separata historikens tidigare observerade ID:n för att skilja en genuint första observation från en återkomst. När källuttaget växlar mellan två ID-grupper kan tidigare kända ärenden därför åter märkas som nya i latest-utdata. `scripts/notification_history.py` bevarar återkomst som en separat händelse, men dess historik används inte i denna beräkning.

Detta är inte bevis för att externa e-post-/pushlarm har skickats; det som är verifierat är att latest-utdata kan återklassificera återkommande ID:n som nya. Nästa konkreta steg är att ändra nyhets-/larmkandidater så att endast första observation inom samma scope räknas som ny, medan återkomst redovisas separat. Lägg till regressionstest med alternerande snapshotmängder A/B/A och kontrollera att samma ID inte blir nytt igen. Behåll full historik och skapa inga borttagningsslutsatser från `not_returned`.


## 2026-11-29 – Persistent classification of planned-harvest notifications (PR #795) and regional snapshot (PR #796)

PR [#795](https://github.com/dahlinrobert-lgtm/Skog/pull/795) is merged into `main` in commit `ea5ff4b17a3ae1ed379394f381b50f8031888444`. The implementation in `scripts/monitor.py` classifies first-observed planned-harvest notification IDs against durable `data/notification_history.json`, rather than only against the immediately preceding `data/latest.json` snapshot. IDs whose durable state is `not_returned` are reported separately as `reappeared_cutting_notification_ids_after_absence`; they are not added to the new-notification candidate list.

The first history baseline remains silent. Previous `latest.json` IDs are retained as a safety net if a run wrote latest output but failed before rebuilding durable history. Missing or unreadable history fails closed to baseline classification. `scope_changed` is not treated as reappearance. `not_returned` does not mean felling, cancellation, deletion or expiry.

Regression tests in `tests/test_monitor_notification_classification.py` cover silent baseline, A/B/A reappearance, genuinely unseen IDs, stale-history protection, scope changes and previous-latest protection. The reported post-merge checks passed: Snapshot storage tests #666, Customer UI tests #537 and Regional forest-change monitoring validation #640. Monitor #640 completed successfully after the merge and ran the monitor, web dataset, completed-harvest snapshot, notification-history, change-analysis, event-bundle and snapshot-PR stages.

The monitor run generated data PR [#796](https://github.com/dahlinrobert-lgtm/Skog/pull/796), which is merged in commit `2a2cbd4fab428fa4fb99c559a16338766086695d`. It updated the current planned/completed data, notification history, event bundle and snapshot archives, including `data/snapshots/20261129T151731Z.json` and `data/snapshots/completed_20261129T151747Z.geojson.gz`. The merge-commit GitHub Pages build/deployment [#2331](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46286063447) completed `success`.

**Verification boundary:** the successful monitor workflow and its stages are verified, as are the code-level A/B/A regression tests. The detailed live classification counts and individual IDs from the latest large JSON outputs have not been independently audited in this handover; do not claim that live A/B/A behavior or specific new/reappeared counts have been confirmed from those files. No customer alerts are enabled by this change.

**Next concrete step:** inspect the next scheduled regional monitor run and its notification-history rebuild. Verify that the output reports the history-based classification mode, genuinely unseen IDs are classified once, known returns are separate, and incomplete/failed collection cannot create disappearance conclusions. Preserve the existing history and snapshot archives.

## 2026-11-29 – Liveverifiering av persistent notification classification (monitor #640)

Efter PR #795 har den senaste regionala monitor-körningen i den kontrollerade Actions-listan varit [#640](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46277502830), körd 2026-11-29 15:16:46–15:47:15 UTC. Den var push-triggad på merge-committen för PR #795 och avslutades `completed/success`. Jobbet `monitor` och samtliga 11 arbetssteg avslutades success, inklusive `scripts/monitor.py`, `scripts/notification_history.py`, change analysis, event bundle och skapande av snapshot-PR.

Liveutdata från monitor #640:
- `checked_at=2026-11-29T15:17:31.733099Z`, `cutting_status=ok`, 163 observerade avverkningsanmälningar.
- `cutting_notification_classification=history_based`.
- 0 nya notiskandidater, 0 nyligen nya kandidater och 0 återkomna ID:n i just denna körning.
- Planerad snapshot: 163 features, delta med 0 added, 0 updated och 0 removed.
- Historiksteget avslutades success och rapporterade 387 lyckade snapshots, 455 kända anmälningar, 163 aktuellt observerade, 89 scope_changed, 203 not_returned och 6 195 härledda händelser.
- Completed-harvest snapshot: 1 631 features, comparable/same scope, 0 nya, 0 saknade och 0 geometriändrade ID:n.
- Event bundle validerades med `schema_validation=passed`, 184 källobservationer/events och 163 eventkedjor.

Monitor #640 skapade data-PR [#796](https://github.com/dahlinrobert-lgtm/Skog/pull/796), som är mergad. Den verifierade livekörningen visar att history-based-läget används och att historikregistret byggdes om. Att antal nya/återkomna var noll är endast ett resultat för denna observation; det bevisar inte A/B/A-återkomst i verkliga källdata. A/B/A är verifierat genom regressionstest. `not_returned` och `scope_changed` får inte tolkas som avverkning, avbokning, radering eller utgång.

**Nästa konkreta steg:** granska nästa schemalagda monitor-körning efter #640 och jämför klassificering samt historikräknare. Vid partial/failed eller inkomparabel scope ska ingen frånvaroslutsats dras. Den Actions-lista som kontrollerades innehöll ingen monitor-körning senare än #640.

## 2026-11-29 – Samråd #639: uppdaterad arkivinventering och avslutande bedömning

Den read-only inventeringen kördes igen i [Skog Actions run #46280354804](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46280354804), som avslutades `completed/success`. Artifact [samrad-snapshot-inventory-46280354804](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46280354804) har digest `sha256:7a999888869b9459a95701ef2531efc190a763e12fae8075890945515b414996`. Körningen gjordes på en PR-head, men samtliga relevanta indata verifierades byte-/objektidentiskt mot aktuell `main`: de 29 arkivfilernas Git blob-SHA, `data/harvest_event_bundle.json`, `data/samrad_latest_manifest.json`, historikbyggaren, inventeringsskriptet och dess tester.

- Arkivet innehåller nu 29 daterade gzip-snapshots: 5 `eligible`, 24 `excluded`, 0 `unreadable`.
- De fem godkända snapshotarna är 2026-11-25 15:19:17, 16:03:41, 16:41:33 och 17:26:34 UTC samt 2026-11-27 16:50:48 UTC. Alla har samma scope-hash `9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a`.
- Aktuell event bundle (`data/harvest_event_bundle.json`, blob SHA `3de5c828b21326724507a0738d820456ee67bded`) innehåller fem Samråd source runs, 21 Samråd-observationer och 21 Samråd-händelser. De 21 stabila `layer:ObjectId`-identiteterna och 21 case/event-identiteterna från godkända arkivsnapshots matchar bundle exakt; inga differenser finns inom fullständighetsgrinden.
- De 24 äldre snapshotarna från 2026-11-02–2026-11-22 saknar per lager `records_outside_scope`, `records_missing_geometry` och `records_geometry_error`. De äldre collector-versionerna kunde hoppa över saknad/felaktig geometri utan att redovisa detta. De 24 originalfilerna bevaras därför oförändrade och exkluderas från verifierad historik och frånvarobedömning.
- De tre äldre ärendegrupperna `S 9480-2021`, `S 9481-2021` och `S 8667-2021` finns kvar som råa positiva observationer i arkivet, men får inte återföras som verifierade event utan oberoende fullständighetsbevis.

**Beslut:** ingen ändring av event-bundle-byggaren, fullständighetsgrinden eller historikmodellen. Ingen kompatibilitetsadapter införs. Samråd #639:s utrednings- och acceptanskriterier är uppfyllda med konservativt utfall; frågan kan stängas. Källrättigheter, kommersiell användning, kundvisning, nationell täckning och kundaviseringar påverkas inte.

**Nästa konkreta steg:** fortsätt med nästa prioriterade projektuppgift; behåll Samråds fem kompletta snapshotar i den befintliga historikmodellen och låt äldre snapshots förbli exkluderade om inte oberoende evidens tillkommer.

**Dokumentationsstatus:** Documented – verifierad inventering och beslut registrerade här. `docs/SKOGSKOLL_SOURCE_STATUS.md` behöver inte ändras eftersom åtkomst-, snapshot-, rättighets- och kundvisningsstatus inte ändras.


## 2026-11-29 – PM-027 read-model och dashboard: inventory #60 granskad

Projektledarrepots [inventory #60](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253906945) verifierades efter merge av PM-adaptern för nationellt avverkningsmanifest. Körningen var manuell `workflow_dispatch`, completed/success, från projektledarrepots `main` på commit `03086c296dd9757259dddecfd2addd5c38916b44`. Artifact [15307415664](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253906945/artifacts/15307415664) har SHA-256 `77c160888c51cb0fa9767d33d9de8530aea26824248b03668af12c44cffdabe1`.

- 3/3 repositories samlades in; 138 tester, dashboardens JavaScript-syntaxkontroll, read-only-tokenkontroll och Azure OIDC-login passerade. Alert-jobbet var skipped.
- Källregistret omfattade 53 source_id; 9 hade adapterevidens och 44 saknade adapter. De 44 visas som unknown med null-antal och förklarande begränsning.
- Freshness: 8 fresh, 10 not_scheduled, 35 unknown. Inga källor klassades stale i denna observation.
- Nationella avverkningsarkivet visas som manifest_complete_national/fresh med 133 392 features och två stabila ID-inventeringar. Gräsmyr 10 km-piloten visas separat med 165 features och påverkar inte nationell freshness.
- Samråd visas som komplett inom Gräsmyr 10 km-scope, med 29 arkivposter och separata lagerantal. Nationell täckning och source-total är inte verifierade.
- Länsstyrelsens diariearkiv behåller unknown på nationell freshness eftersom den senaste kompletta observationen är ett avgränsat county/search-term/registration-period-intervall.
- Read model visar 20 senaste workflow-körningar per repository; detta är ett begränsat triagefönster, inte fullständig historik.

**Driftkadens:** aktuell PM-029-kod använder cron var femte minut och lokal gate: vardagar 16:00–01:00 samt helger 10:00–01:00 med femminuterskadens, timvis utanför dessa fönster. Inventory #60 var manuell och verifierar inte schemalagd drift. Dokumentationen i projektledarrepots README och Operations Center har korrigerats från den tidigare felaktiga uppgiften om daglig körning 07:17.

**Begränsningar:** PM-adaptern läser manifest- och Git-trädsmetadata, inte gzip-featurepayloads; payloadhashar verifierades inte genom readback. Ingen autentiserad live-rendering av dashboarden har verifierats. Inga källfeatures laddades ned, inga källrepon skrevs och ingen alert-issue-sidoeffekt kördes. Källrättigheter, kundvisning och aviseringstillstånd ändras inte.

**Nästa konkreta steg:** verifiera en schedule-triggad inventory med collect-jobb och komplett artifact. Fortsätt därefter källspecifik adaptermappning från 9/53 och verifiera autentiserad dashboardrendering i avsedd miljö.

## 2026-11-29 – PM-029 första schemalagda inventory liveverifierad (run #61)

Projektledarrepots [Project manager read-only inventory #61](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46254612052) är den första verifierade schemalagda körningen efter att PM-029-kadensen dokumenterats. Run hade `event=schedule`, kördes från projektledarrepos `main` på commit `6ee48b79ed784e9268928281795ab68a87b0da9a` och avslutades `completed/success` 2026-11-29 10:56:07 UTC.

- Schedule-gate-jobbet passerade och collect-jobbet kördes.
- 138 Python-tester, dashboardens JS-syntaxkontroll, read-only-tokenkontroll och dedikerad Azure OIDC-login passerade.
- Collectorloggen rapporterade 3/3 repositorier, success. Artifact [15307551361](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46254612052/artifacts/15307551361) laddades upp (39 193 byte; SHA-256 `31a46de2ae872e5275a8aa6b8c20a352cb64d67e0ae1a2b858c8c0044e99486e`). Alert-jobbet var skipped.
- Artifactens källregister har 53 poster, 16 operations-block och 37 utan. PM-027-adaptrarna täcker 9/53; 44 saknar adapter och förblir uttryckligen `unknown`. Source registry-status är success.
- Samtliga tre projektinventeringar har success och 20 senaste workflow-runs vardera. Det är ett begränsat triagefönster, inte full historik.
- Projektbackloggen lästes framgångsrikt: 10 strukturerade uppgifter; duplicerade PM-IDs PM-023, PM-024 och PM-027 flaggades utan att sammanfogas.

**Viktig distinktion:** toppnivåns `registry_status=seed` avser `data/projects.json`/projektregistret och ska inte läsas som källregistrets status. Källregistrets separata status är `success`.

**Verifieringsgräns:** read model är read-only; inga källfeatures laddades ned eller källrepon skrevs. Gzip-payloads lästes inte tillbaka och deras SHA-256 verifierades inte av PM-adaptern. Körningen verifierar inte autentiserad browser-rendering eller Azure-publicering av dashboard-snapshot. Kundrättigheter, kommersiell användning, kundvisning och aviseringar påverkas inte.

**Nästa steg:** fortsätt PM-027-adaptermappning från 9/53 källor med strikt unknown för ej adaptertäckta poster. Verifiera separat autentiserad dashboardrendering och publiceringsväg. Följ ytterligare schedule-runs innan långsiktig kadens betraktas som etablerad.

**Dokumentationsstatus:** Documented – schemalagd drift, artifactinnehåll, begränsningar och nästa steg har registrerats efter liveverifiering.


## 2026-11-29 – PM-027 Life2Taiga-adaptern mergad

Projektledarrepots [PR #126](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/126) är mergad 2026-11-29 18:28:41 UTC i commit `53f523a5e689509563a57ffd44794eb18f5c2438`. Adaptern för `lansstyrelsen.lifetaiga_actions` finns verifierat på projektledarrepots `main`. PR:ens `unit-tests` och `synthetic-append-only` passerade success.

Adaptern läser endast källrapport och Git-trädsmetadata. Den kräver matchande käll-URL/lager, positivt och avstämt expected/returned count, giltiga förändringsräknare samt aktuell gzip-fil i trädet. Count mismatch eller saknad snapshot ger `unknown`. Källan redovisas enbart som Life2Taiga-projektlager, inte nationellt register. En post saknar geometri. Gzip-payloaden läses inte tillbaka och dess kontrollsumma verifieras inte av adaptern. Rättigheter, kundvisning och status som planerad/pågående/genomförd påverkas inte.

**Status:** implementation mergad och CI-verifierad; ännu inte liveverifierad genom ny inventory från projektledarrepots `main`. Föregående rapport på Skog `main` är observerad 2026-11-17 och visar 339/339 objekt, varav ett utan geometri. Detta är historisk källevidens, inte bekräftelse på aktuell freshness.

**Nästa steg:** granska nästa kompletta read-only inventory-artifact efter merge. Bekräfta att adaptern returnerar `collector_report_complete_for_project_layer`, rätt scope, 339 poster enligt den då aktuella rapporten och separat latest-attempt-evidens. Behåll `unknown` vid saknad rapport/snapshot eller avvikande antal. Ändra inte källans rättighetsstatus eller kundvisning.


## 2026-11-29 – Källregisterdashboard uppdaterad med PM-027-adapterstatus

Projektledarrepots [PR #128](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/128) är mergad 2026-11-29 18:36:52 UTC i commit `dbd8a85fffec64b7d0e974dd4944f6bdb0fc8af6`. Dashboardens källregistervy är konsoliderad till en enda ruta; tidigare dubbla HTML-ID:n är borttagna. En separat statusrad skiljer adapterimplementationer från adapterposter i senaste inventory.

Verifierade registeruppgifter från Skog `main`:
- 53 registrerade källor.
- 16 med ett `operations`-block och 37 utan.
- `registry_checked_on=2026-11-18`.
- Källa: `data-platform/config/sources.yml`.

Verifierad adapterimplementation på projektledarrepots `main`: 10 källspecifika adapterkonfigurationer, inklusive `lansstyrelsen.lifetaiga_actions`. Senaste inventory som kunde verifieras är fortfarande schemalagd run #61 (2026-11-29 10:54 UTC, success), alltså före Life2Taiga-merge #126 kl. 18:28 UTC. Inventory #61 har därför 9 adapterposter; 10/53 implementationer får inte beskrivas som 10 liveverifierade adapterresultat.

**Life2Taiga:** implementerad och CI-verifierad, men ännu inte liveverifierad i post-merge inventory. Källans senast granskade collector-rapport var observerad 2026-11-17 med 339/339 objekt, ett utan geometri. Detta är historisk källevidens och inte färskhetsbevis.

**Verifiering av dashboardändringen:** PR #128:s unit tests och synthetic append-only tester passerade; JavaScript syntaxkontroll passerade. HTML-ID:n för källregistersummering, källista och adapterstatus kontrollerades unika. Själva autentiserade browser-renderingen och GitHub Pages-publiceringen är inte separat verifierade i denna arbetsuppgift.

**Nästa steg:** kontrollera nästa kompletta schemalagda read-only inventory efter PR #126/#128. Verifiera Life2Taiga som `collector_report_complete_for_project_layer` endast om rapport, antal och snapshotmetadata matchar. Uppdatera därefter dashboardens inventoryräknare via ny artifact, inte genom antagande. Behåll skillnaden mellan registerstatus, adapterimplementation, live snapshot-evidens och rättighets-/kundvisningsstatus.

## 2026-11-29 – PM-027 Life2Taiga-adaptern liveverifierad i read-only inventory #62

Projektledarrepots [Project manager read-only inventory #62](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46296933846) kördes manuellt (workflow_dispatch) 2026-11-29 18:44:29–18:45:53 UTC från projektledarrepots main på commit 481856289c35be328229b1b67356a8455f4238f0. Run avslutades completed/success. Schedule-gate och collect-jobbet passerade; alert-jobbet var skipped. Collect-jobbets tester, dashboardens JavaScript-syntaxkontroll, read-only-tokenkontroll, dedikerad Police archive read-only OIDC-login, repository collection och artifact-upload passerade.

Artifact [15324656423](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46296933846/artifacts/15324656423) är project-manager-inventory-46296933846, 39 968 byte, SHA-256 0239f24ffea3e085e4dece22adc23695114bbc87fecc14323cd60b507cbfee58. JSON-underlaget observerades 18:44:58 UTC och rapporterar 3/3 lyckade repositorier, 0 fel, 53 registrerade källor och adapterevidens för 10/53 (43 utan adapterevidens). Källregistrets separata status är success; registry_status=seed avser fortfarande projektregistret och är inte källregistrets status.

**Life2Taiga liveverifiering:** adaptern för lansstyrelsen.lifetaiga_actions finns i Skog main och returnerar collector_report_complete_for_project_layer. Latest attempt är schemalagd Skog-run [46280881068](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46280881068), completed/success 2026-11-29 15:53 UTC. Den senaste kompletta collector-rapporten är däremot fortfarande daterad 2026-11-17 16:30:27 UTC och anger 339 förväntade/returnerade poster, varav en utan geometri; 1 ny, 0 uppdaterade och 0 borttagna i den rapportobservationen. Detta är inte en ny hämtning av 339 poster den 29 november.

Artifactens rapporterade metadata har jämförts mot filerna på Skog main: latest-report.json blob-SHA d3497355dd2f7c5c1ab52a860e52a9b1b201d9c8, current.json.gz blob-SHA 722061b63e5605a897a0d9507b4ef45e4b6f4ac8 och history/events.jsonl blob-SHA 2711b54948867de49f0355bf7e41c427ccf1dfe9 matchar artifactens metadata. Snapshotinventeringen är uttryckligen metadata-only. Gzip-payloaden laddades inte ned eller omhashades av adaptern; rapporten är inte kryptografiskt bunden till payloaden. Den här kontrollen verifierar därför adapterfunktion och konsistens i Git-trädsmetadata, inte payloadintegritet eller oberoende omräkning av featureinnehållet.

**Avgränsningar:** Life2Taiga är ett projektspecifikt lager (WP_2_Restoration_measures), inte ett fullständigt nationellt register. Posten utan geometri bevaras som attributpost men får inte behandlas som geografiskt lokaliserad. Källattributen visar inte om åtgärder är planerade, pågående eller fysiskt genomförda. Freshness förblir unknown eftersom kadens/tröskel inte är fastställd. Återanvändningsrättigheter och kundvisning är fortsatt obedömda. Ingen källfeature hämtades, inga källrepon skrevs och ingen alert-issue-sidoeffekt kördes.

**Beslut och nästa steg:** PM-027 Life2Taiga-adaptern kan nu markeras som implementation + live inventory-metadata verifierad. Behåll freshness unknown och rättighets-/kundvisningsstatus oförändrade. Nästa konkreta steg är att separat bedöma produktens återanvändningsvillkor och kundvisning samt avgöra om payload-readback/checksum-verifiering behövs; definiera inte freshness före ett dokumenterat uppdateringsintervall. Dashboardens inventeringsräknare ska bygga på artifacten, medan 10/53 inte får beskrivas som 10 källor med verifierad färsk payload.

**Dokumentationsstatus:** denna verifiering registreras i handover. docs/SKOGSKOLL_SOURCE_STATUS.md och docs/SKOGSKOLL_DATA_OVERVIEW.md ändras inte: källåtkomst, källdata och rättighets-/kundvisningsbeslut ändras inte.

## 2026-11-29 – Life2Taiga: rättighetsutredning inledd

Efter liveverifiering av PM-027-adaptern i inventory #62 har den separata rättighetsutredningen påbörjats. Skog main och källposten `lansstyrelsen.lifetaiga_actions` har granskats tillsammans med den befintliga kommersiella användningspolicyn och rättighetsmatrisen.

Länsstyrelsen Västmanlands officiella projektinformation anger att myndigheten koordinerar Life2Taiga, ett samarbete mellan 17 länsstyrelser, Naturvårdsverket och Metsähallitus under 2022–2028. Officiell kontaktväg är `life2taiga@lansstyrelsen.se`. Detta identifierar rätt första kontakt men fastställer inte dataägarskap eller licens för `WP_2_Restoration_measures`, FeatureServer layer 13.

Ny fördjupad granskning: [docs/source-rights-reviews/2026-11-29-life2taiga.md](source-rights-reviews/2026-11-29-life2taiga.md). Den dokumenterar vad som är verifierat, vad som saknas och tio konkreta frågor om dataägare, licens, kommersiell användning, historisk lagring, derivat, kundvisning, redistribution, attribution, tredje mans rättigheter och tekniska villkor.

**Beslut:** rättighetsstatusen förblir gul; kommersiell användning, historisk lagring, derivat och vidare distribution är fortsatt okända. Ingen ny extern publicering, kundvisning eller vidare distribution godkänns. Den publika projektsidan och åtkomst till ArcGIS-tjänsten betraktas inte som en återanvändningslicens. ArcGIS REST-lagermetadata kunde inte hämtas med tillgänglig webbläsaråtkomst; inga slutsatser dras från metadatafält som inte har kunnat läsas.

**Nästa konkreta steg:** skicka den dokumenterade frågelistan till projektkontakten och begär skriftligt svar från behörig dataägare. Verifiera därefter lagermetadata och eventuella partner-/projektavtal innan separata rättighetsbeslut uppdateras. Ändra inte `data-platform/config/sources.yml` till grön status innan datasetsspecifikt underlag finns.

**Dokumentationsstatus:** denna förundersökning ändrar inte källåtkomst, datainsamling, snapshot, freshness eller kundvisning. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` lämnas oförändrade.


## 2026-11-29 – PM-027: separat freshness för nationellt avverkningsarkiv mergad

I projektledarrepot `dahlinrobert-lgtm/skogskoll-project-manager-history` har [PR #130](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/130) mergats i `main` 2026-11-29 19:20:43 UTC (merge commit `0676816888b31ade9ec63cf2007d74b0173268f0`). Korrigeringen separerar den registrerade källkadensen `every_6_hours` från nationalarkivets faktiska schema 05:47 UTC den 1:a och 16:e varje månad (`twice_monthly`) och Gräsmyrs manuella pilot.

Nationalarkivets freshness beräknas nu separat med 32 dygns varningsgräns. Den sammansatta källradens freshness är `unknown`; Gräsmyr-pilotens freshness är `not_scheduled`. Dashboarden visar dessa bedömningar separat. Ändringen påverkar inte Skogs källregister, insamlingsflöden, snapshots, historik, rättigheter eller kundvisning.

CI före merge passerade: Project manager tests #46300292339 (143 tester) och Synthetic append-only tests #46300292314 (143 tester); dashboardens JavaScript-syntaxkontroll passerade. Push-kontrollen på merge commit #46300365663 avslutades success.

**Viktig verifieringsgräns:** ingen read-only inventory efter merge har ännu observerats. Senaste inventory som kunde verifieras är #62 (run 46296933846), före ändringen. Den nya freshness-modellen är därför implementation- och CI-verifierad, men ännu inte liveverifierad i inventory-artifact.

**Nästa konkreta steg:** kör `Project manager read-only inventory` från projektledarrepots `main` (utan `manage_alert_issue`), granska artifacten och verifiera att nationalarkivets freshness, källnivåns `unknown` och Gräsmyr-pilotens `not_scheduled` visas separat. Kontrollera samtidigt att inventory är komplett för 3/3 repositorier. Payload-readback och oberoende SHA-256-verifiering är fortsatt utanför adaptern.

## 2026-11-29 – PM-027 liveverifiering av separat freshness, inventory #64

Efter merge av projektledarrepots PR #130 har [Project manager read-only inventory #64](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46300873854) körts från `main` (head `2d999a03b63576b056611b95a7126a0bfa3323c2`). Körningen avslutades success 2026-11-29 19:27:42 UTC. Artifact [15325898165](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46300873854/artifacts/15325898165) har laddats ned och `dashboard-data.json` granskats direkt.

**Inventering:** success, 3/3 repositories och 0 failed. Source registry status success; 53 registrerade källor (16 med operations, 37 utan). PM-027-adaptercoverage är 10/53, med 43 källor utan adapterevidens. Detta är adaptertäckning, inte färsk payloadtäckning.

**Liveverifierat för `skogsstyrelsen.harvest_notifications`:** nationalarkivets separata freshness är `fresh` (`twice_monthly`, 19,26 timmar, varningsgräns 768 timmar/32 dygn); den överordnade källradens freshness är `unknown`; Gräsmyr-pilotens freshness är `not_scheduled` (`manual_on_demand`). Nationalmanifestet avser Sverige, snapshot `20261129T001104Z`, 133 392 poster. Två ID-inventeringar matchar (133 392/133 392), 0 saknade efter retry, 0 dubbletter och 0 oväntade ID:n. Piloten är separat med 165 poster i senaste snapshot 2026-11-22 och påverkar inte nationalarkivets freshness.

**Verifieringsgräns:** artifacten är metadata-only. Gzip-payloaden har inte laddats ned av adaptern eller SHA-256-omräknats (`checksum_verified_by_adapter=false`). Manifestets deklarerade checksumma är inte oberoende payloadverifierad.

**Beslut:** PM-027:s separata freshness-modell är nu liveverifierad i inventory #64. Behåll de tre statusarna separata. Ingen ändring av Skogs källregister, insamling, snapshots, historik, rättigheter, kundvisning eller larm gjordes.

**Nästa konkreta steg:** bedöm om payload-readback och oberoende SHA-256-omräkning ska läggas till som en separat integritetskontroll. Först görs en kostnads-, volym- och åtkomstbedömning. Blanda inte ihop payloadintegritet med manifestkompletthet eller freshness.

## 2026-11-29 – PM-027 #64 klar; nästa steg payloadintegritet

Dokumentations-PR [projektledarrepo #132](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/132) och [Skog #807](https://github.com/dahlinrobert-lgtm/Skog/pull/807) är mergade. PM-027 inventory #64 ([run 46300873854](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46300873854)) är direkt artifactgranskad: 3/3 repositories, 0 fel; 10/53 källor med adapterevidens och 43 utan. Avverkningsanmälningar: nationalarkivets freshness `fresh`, källradens freshness `unknown`, Gräsmyr-pilotens `not_scheduled`. 133 392 poster och två matchande ID-inventeringar, utan saknade efter retry, dubbletter eller oväntade ID:n.

**Payloadintegritet:** `latest.json.gz` var 104 600 699 byte (99,755 MiB), endast 256 901 byte under GitHubs hårda 100 MiB-gräns. Senaste deltafil var 46 183 byte. PM-029 inventory kör var femte minut i aktiva fönster och varje timme utanför; att läsa latest-payload i varje inventory skulle innebära cirka 451 GB/månad vid nuvarande storlek. Payloadkontroll ska därför inte läggas i PM-collectorn.

Befintliga `scripts/audit_national_archive.py` gör gzip-/JSON-kontroll, full-/delta-rekonstruktion och jämförelse mot latest, men jämför inte faktisk komprimerad filstorlek/SHA-256 med manifestet. `national-archive-readonly-audit.yml` är manuell/PR-triggad, inte data-push-triggad.

**Rekommenderad nästa implementation:** utöka den befintliga read-only-auditen med manifestbaserad byte- och SHA-256-kontroll av `latest.json.gz` och manifestpekad snapshot, behåll kedje-/gzip-audit och lägg till push-trigger på `data/national/**` först efter manuell verifiering. Rapportera integritet separat från completeness/freshness. Full auditens nuvarande checkout omfattar cirka 387 MiB; mät runtime och faktisk överföring.

**Rättighets-/lagringsgräns:** ingen riktig källdata har flyttats till Azure. Den befintliga Azure WORM-kedjan är syntetisk. Permanent historisk lagring och kopiering kräver separat datasetsspecifikt rättighetsbeslut. Ingen insamling, snapshot, historik, PM-adapter eller kundvisning ändras i denna bedömning.

**Nästa konkreta steg:** implementera och testa manifestbaserad checksumma i befintlig read-only-audit och kör en manuell kontroll mot `main`. Därefter kan push-trigger beslutas.

## 2026-11-29 – Nationellt avverkningsarkiv: automatisk audit efter publicering

Efter PR [#810](https://github.com/dahlinrobert-lgtm/Skog/pull/810) mergades dokumentationen av den lyckade manuella main-auditen #25. Nästa steg implementeras i separat branch `feat/national-archive-push-audit`: workflowet `.github/workflows/national-archive-readonly-audit.yml` får en avgränsad `push`-trigger för `main` med path-filter `data/national/**`. Befintlig PR-trigger och `workflow_dispatch` behålls. Behörigheten förblir `contents: read`; inga skrivsteg eller dataändringar införs.

Syftet är att köra samma fullständiga read-only-integritetskontroll efter att nationella arkivdata publicerats på main. PM-027:s metadata-only inventory och femminuterskadens lämnas orörda. Den befintliga auditens runtime och överföring ska observeras i första push-utlösta körningen innan eventuell optimering.

**Verifiering återstår:** PR-kontroller för workflowändringen och efter merge en push-utlöst körning på main. Ingen produktionsverifiering pågår ännu. Källrättigheter, kundvisning, kundavisering, insamling, snapshots och Azure påverkas inte.

## 2026-11-29 – Nationellt avverkningsarkiv: manifestintegritet verifierad på main

Efter merge av PR [#809](https://github.com/dahlinrobert-lgtm/Skog/pull/809) i commit [a8c00564](https://github.com/dahlinrobert-lgtm/Skog/commit/a8c00564c9098e6b89e4e76a4564d45c1485ec4e) kördes den manuella read-only-auditen på `main`: workflow [National harvest archive read-only audit](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/national-archive-readonly-audit.yml), run #25, avslutades `completed/success` enligt användarens rapport 2026-11-29.

Detta slutför den tidigare kvarstående liveverifieringsgrinden efter merge. PR-head-auditen #46309949303 var tidigare godkänd, och den separata manuella körningen #25 bekräftar nu att den mergade implementationen kan köras framgångsrikt från main. Auditen är fortsatt read-only; den kontrollerar manifestdeklarerade byteantal och SHA-256 för `latest_complete_state` och `archive_snapshot`, säkra sökvägar, gzip/JSON samt full-/deltaåterspelning och latest-state-konsistens.

**Verifieringsgräns:** här har endast workflowets slutstatus för run #25 bekräftats från användarens GitHub-notering. Artifactens detaljerade hashvärden, snapshotantal, featureantal och auditfel har inte granskats i denna uppföljning och ska inte anges som verifierade utifrån #25.

**Nästa konkreta steg:** lägg till en avgränsad read-only `push`-trigger för `data/national/**` i `.github/workflows/national-archive-readonly-audit.yml`, samtidigt som `workflow_dispatch` och PR-trigger behålls. Kontrollera triggerns avgränsning, behåll `contents: read`, undvik skriv-/publiceringssteg och verifiera en push-utlöst audit efter merge. Mät faktisk runtime och överföring; auditens fulla checkout omfattar hela nationalarkivet. PM-027:s femminutersinventering ska fortsatt vara metadata-only och ska inte belastas med payload-readback.

Ingen insamling, snapshot, historik, Azure-resurs, källrättighet, kundvisning eller kundavisering ändras av denna verifiering.

## 2026-11-29 – Nationellt avverkningsarkiv: manifestbaserad payloadintegritet i PR

Efter merge av dokumentations-PR #808 har implementationen påbörjats i separat branch `feat/national-archive-manifest-checksums`. Målet är att utöka befintlig read-only-audit, inte PM-inventoryn.

Ändringen lägger till kontroll av manifestets `latest_complete_state` och `archive_snapshot`: latest-referensen måste vara exakt `data/national/latest.json.gz`, arkivreferensen måste peka på senaste daterade gzip-snapshoten, och båda kontrolleras med säkra repo-relativa sökvägar inom `data/national/`, faktisk komprimerad filstorlek och oberoende SHA-256 av gzip-bytes. Kontrollen är read-only och fail-closed. Produktionsauditen kräver manifestet; det separata syntetiska WORM-fixturet använder uttryckligen sitt eget manifestkontrakt och kör endast kedjeauditen. Befintlig gzip/JSON-, delta-kedje- och latest-state-audit behålls. Workflowet får fortsatt endast PR- och manuell trigger i denna PR; automatisk push-trigger avvaktar manuell liveverifiering efter merge.

Tester utökas för giltigt manifest, byte-/hashavvikelse, saknad referens, path traversal, symlink-escape och manifestpekare som inte motsvarar senaste snapshot. PR-head `8003c518b2abd1b5d7ba14baafaa326a4d5d7394` är verifierad: Snapshot storage tests [#46309949338] passerade samtliga 480 tester, customer UI tests [#46309949305] passerade och read-only-audit [#46309949303] avslutades success.

**Avgränsning:** ingen insamling, snapshot, historik, PM-collector, Azure-resurs, kommersiell rätt eller kundvisning ändras.


**Liveauditens verifierade resultat (PR-head, oförändrat arkiv från main):**
- Manifestintegritet `ok`, 0 fel.
- `latest_complete_state`: 104 600 699 byte; manifestets och den oberoende SHA-256-kontrollens värde matchar: `1d452eb6a4d65f41c83a9f68720186836728b3c70b817ed0e3b623b12068210e`.
- `archive_snapshot`: 46 183 byte; manifestets och den oberoende SHA-256-kontrollens värde matchar: `866e7a41a0c8102daa5aa2d23321563f9b43666ad204a219a140a0408c599d00`.
- 4/4 daterade snapshots giltiga (2 fulla, 2 delta), 133 392 features och `latest_matches_last_dated_snapshot=true`.
- Read-only-audit [Actions #46309949303](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46309949303) avslutades success och artifact [15330020357](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46309949303/artifacts/15330020357) laddades upp.

**Avgränsning och nästa steg:** detta är en PR-triggerad körning på PR-head med samma oförändrade arkivdata som main; en separat manuell `workflow_dispatch` mot main återstår efter merge. Automatisk push-trigger är inte aktiverad. Ingen insamling, snapshot, historik, PM-collector, Azure-resurs, rättighet eller kundvisning ändras.


## 2026-11-29 – SIS: rotorsak för senare publiceringsfel verifierad

Felsökning mot GitHub Actions-loggarna för Skogsdatalabbets befintliga workflow `.github/workflows/geodata-timeline.yml`:

- Schemalagda run #6 ([45200233833](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45200233833), 2026-11-23) och manuella run #7 ([45907306447](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45907306447), 2026-11-26) passerade beroendeinstallation, tester och `Capture weekly baseline or changes`. Loggarna visar `status=ok` för både Torvkarta och SIS, med jämförbara pixeljämförelser. Båda körningarna föll först i steget `Commit timeline snapshots and events`: push till `main` avvisades med GH013 eftersom repository rules kräver pull request.
- PR [#682](https://github.com/dahlinrobert-lgtm/Skog/pull/682) ersatte direktpush med `peter-evans/create-pull-request@v7`, på en separat automation-branch och med manuell merge. PR [#683](https://github.com/dahlinrobert-lgtm/Skog/pull/683) innehöll snapshoten och mergades.
- Manuell run #8 ([45908028278](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278)) passerade samtliga steg och skapade data-PR #683. Publicerad snapshot `20261126T225821Z` visar Torvkarta och SIS `status=ok`, jämförbar grid och 0 ändrade pixlar i samtliga fyra band. SIS-sample är 80 × 80 × 2 int16 inom Gräsmyrs 1 km × 1 km-fönster.

**Viktig avgränsning:** dessa loggar förklarar GH013-publiceringsfelen i run #6 och #7, inte de äldre misslyckade metadataövervakningsförsök som tidigare dokumenterats för 13–14 november. Dessa äldre försök är ännu inte säkert identifierade och förblir öppna i PM-004. Ändra inte källstatus till fullt verifierad och dra inte slutsatser om nationell rastertäckning.

**Nästa verifiering:** den schemalagda körningen måndag 2026-11-30 04:23 UTC ska bekräfta att schedule-eventet fungerar efter PR-publiceringsfixen och skapar en granskningsbar data-PR. Därefter identifieras de äldre 13–14 november-felen separat och SIS-produktbeskrivningens licens-/erkännandesektion granskas. Ingen nationell rasterhämtning, kundvisning eller rättighetsändring görs.

**Dokumentationsbedömning:** Project Backlog PM-004 och SIS-källans nästa åtgärd uppdateras. `SKOGSKOLL_SOURCE_STATUS.md` behåller försiktig snapshotstatus `metadata_monitoring_needs_repair` tills både äldre fel och schemalagd drift har bedömts. Källans kommersiella och kundvisningsstatus ändras inte.


## 2026-11-29 – SIS: äldre laserskanningsmetadatafel identifierade

Återgranskning av Skogsstyrelsens separata nationella metadata-poller, inte SIS ImageServer-rasterflödet:

- Poll-workflow [#10](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43430481162), [#11](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43593381790) och [#12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43715274196) (13–15 november) misslyckades när 500 object IDs skickades som HTTP GET i ArcGIS-frågan. Tjänsten svarade HTTP 404 på batchfrågan.
- Rotorsaken är åtgärdad i main: [247dbe8](https://github.com/dahlinrobert-lgtm/Skog/commit/247dbe81e4ad8a98ea5e552df5018e3cbedcdf8f) använder POST-formdata för stora batchar; [11e1df7](https://github.com/dahlinrobert-lgtm/Skog/commit/11e1df71c6b788329ef22b30d9676cf841b9ba6c) gör shell-pipelinen fail-fast och hanterar tom staging; [5775476](https://github.com/dahlinrobert-lgtm/Skog/commit/57754769c228902dd2ad18a918e12c90de554a0f) ersätter direktpush med PR-publicering.
- Main innehåller initialt metadata-baseline-arkiv från 2026-11-26: 146 637 features, SHA-256 för kanoniskt innehåll `53946c72a00f21ed7e638203e07898c41622478a00dc55e43eea4481146f95b9`, fil `data/skogsstyrelsen/laser_scan_metadata/snapshots/20261126T162720Z_53946c72a00f.json.gz`. Detta är laserskanningsområdesmetadata, inte SIS-rasterdata.
- Ingen post-fix-schemakörning för metadata-pollern har kunnat verifieras i Actions-historiken efter 2026-11-15. Baselinefilens publicering bekräftar att en baseline finns, men ersätter inte verifiering av schemalagd drift och PR-flöde.

**Separat SIS/Torvkarta-grind:** geodata-timeline-workflowets schemalagda körning 2026-11-30 04:23 UTC ska fortfarande verifieras för schedule-event, rasterhämtning, jämförbarhet och PR-publicering. Gräsmyr-provet får inte beskrivas som nationell rastertäckning.

**Rättigheter:** SIS-produktbeskrivningens särskilda licens-/erkännandesektion är ännu inte verifierad i fulltext. Behåll därför kommersiell användning och kundvisning i befintligt villkorat läge. Ingen rättighets-, lagrings- eller publiceringsstatus ändras.


## 2026-11-30 – PM-031: read-only inventering av backup, återställning och kontinuitet

Read-only-kontrollen av aktuell `main`, lagringsregistret, Azure-konfigurationen, GitHub rulesets och NVR-/polisarkivens runbooks visar följande:

- **NVR:** OneDrive är produktions-/originalplats. En daterad USB-backup från 2026-11-13 omfattar 44 filer och 909 928 362 byte; backupmanifestets SHA-256-kontroller passerade och separat återställningskopia verifierades med 0 saknade, extra eller avvikande filer. En tidigare Google Drive-kopia från 2026-11-10 omfattade 22 filer och 712 774 943 byte och verifierades efter nedladdning. Google Drive-uppladdning/nedladdning är operatörssteg, inte automatiserad. Det finns alltså verifierad återställningsevidens, men ingen bekräftad återkommande backupkadens eller aktuell verifiering av en ny Google Drive-kopia efter 2026-11-10. Se privata `bear-data/docs/nvr-production-baseline-and-operations.md` och `docs/nvr-backup-restore-test-2026-11-09.md`.
- **Polisens råarkiv i Azure:** `police-events` har en dokumenterad återställningskedja. Fullständig restore-test passerade 2026-11-11 (workflow run [43050217200](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43050217200)): fyra arkivobjekt, 22 000 parsade poster, 10 000 unika event-ID:n, 0 exakta dubbletter och verifierade rå-/komprimerade SHA-256. Workflowen är read-only mot Azure, kan köras manuellt och är schemalagd kvartalsvis (1 jan/apr/jul/okt). Nästa schemalagda körning är 2027-01-01 05:17 UTC. Testartifact har 30 dagars retention; beständiga rapporthashar och resultat finns i `docs/police-events-raw-storage-plan.md`.
- **Viltdata i Azure:** containern `viltdata-kill-statistics` och syntetisk write/readback är verifierade, men inga Viltdata-original har laddats upp. Upload är spärrad tills separat rättighetsbesked finns. Kod för upload/audit/restore finns, men ingen live-restore av källdata har genomförts. Denna källa är därför inte en lämplig första restore-kandidat.
- **Gemensamt Azure-skydd:** verifierad portalstatus 2026-11-23 är blobversionering aktiverad, soft delete 14 dagar för blobbar och containrar, permanent borttagning avstängd. Azure Backup, point-in-time restore, Change Feed och immutability är avstängda. Detta är skydd mot vissa fel/raderingar, inte en oberoende backup eller bevisad återställningsförmåga.
- **GitHub:** aktiva rulesets för Skog `main` och `skogskoll-project-manager-history/main` blockerar branch-radering och force-push och kräver PR. Skog `main` kräver 0 godkännandegranskningar; historikrepots main kräver också PR men 0 godkännanden. Rulesets skyddar Git-historikens arbetsflöde men är inte en extern backup. Ingen oberoende fullständig backup/restore av Skog-repot eller PM-historikrepot har verifierats. GitHub branch-protection-endpointen för Skog returnerade 403; bedömningen bygger på de läsbara aktiva rulesets, inte på en fullständig branch-protection-inspektion.
- **Nationellt avverkningsarkiv:** stora snapshots ligger fortfarande i GitHub. Lagringsregistret visar cirka 387 MiB i aktuell trädyta och en latest-fil nära GitHubs hårda 100 MiB-gräns. Separat Azure-arkiv är designat men inte etablerat eller live-verifierat. Bevara nuvarande Git-filer och historik; ingen migrering/radering ingår i PM-031-inventeringen.

**Prioriterad första återställningsövning:** återanvänd det befintliga manuella workflowet `.github/workflows/police-events-azure-restore.yml` för en ny read-only restore av polisarkivet. Det är den tydligaste redan implementerade Azure-kedjan med tidigare lyckat end-to-end-test och verifierbar manifest-/SHA-256-kontroll. Workflow-dispatch kan inte startas via den tillgängliga GitHub-integrationen i denna session; den kan startas manuellt i GitHub Actions eller inväntas vid nästa schemalagda körning 2027-01-01. Inga Azure-objekt, lokala filer, behörigheter eller produktionsdata har ändrats i denna inventering.

**Kvarstående PM-031-gap:** (1) oberoende repo-backup/restore för Skog och projektledarhistorik, (2) aktuell separat verifiering av Google Drive-backupen för NVR, (3) tydlig RPO/RTO och ägare per kritisk dataklass, (4) Azure-restore för eventuella riktiga Viltdata-data först efter rättighetsbesked, och (5) separat beslut om skydd/migrering av det stora nationella avverkningsarkivet.

**Nästa konkreta steg:** genomför polisarkivets manuella restore-test och granska restore-report/artifact mot manifesten; dokumentera ny körning, hashvärden och avvikelser. Därefter inventera oberoende backup/restore för GitHub-repon. PM-031 är inte färdig.

**Dokumentationsstatus:** Documented – read-only-inventeringen och nästa testkandidat registreras här och i `docs/STORAGE_INVENTORY.md`. `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md` bedöms Assessed – no update required: inga källor, insamlingsflöden, rättigheter eller kundvisningsstatus har ändrats.


## 15. Produktversioner och releaseplan (2026-11-30)

Produktens versionsmodell finns i [docs/PRODUCT_RELEASE_ROADMAP.md](PRODUCT_RELEASE_ROADMAP.md). Den skiljer mellan Skogs dataplattform och Skogskolls kundprodukt, gemensam produktkärna och stegvisa moduler, produktprioritet A/B/C, källroll, modul, planerad release och teknisk/rättslig beredskap.

v1.0 är planerad med skogsägaren som första lanseringsprofil och en gemensam bevakningskärna. Avverkningsanmälningar är första obligatoriska källan i den föreslagna v1.0-modulen; Samråd är planerat som valfri/kompletterande händelsetyp. Manuell geometri ska kunna användas om Fastighetsindelning Direkt inte är tillgänglig eller rättighetsmässigt klar. v1.1–v1.5 är planeringshypoteser, inte tidsatta åtaganden.

Källregistret har kompletterats med `product_priority`, `product_role`, `product_modules`, `target_release`, `release_criticality` och `release_status`. Dessa fält ersätter inte befintlig `status`, `operations`, `rights`, `provenance` eller complianceinformation. Se `data-platform/README.md` och `data-platform/scripts/validate_source_registry.py`.

Klassificeringen omfattar 54 poster. Ortnamn är nu registrerad som `lantmateriet.ortnamn`; Rovbase och Brottsplatskartan är separata kandidatspår som ännu saknar egna poster. Överlappande ÄFO- och Vindbrukskollen-poster ska utredas innan konsolidering. Releaseplacering är inte ett tekniskt eller juridiskt klartecken.


## 2026-11-30 – Skogssikt v1.0: verifierbar nulägesbild och nästa grind

Den verifierbara kravbilden finns i [SKOGSSIKT_V1_SPECIFICATION.md](SKOGSSIKT_V1_SPECIFICATION.md), med kodbaserad inventering i [SKOGSSIKT_V1_IMPLEMENTATION_AUDIT.md](SKOGSSIKT_V1_IMPLEMENTATION_AUDIT.md).

### Mergad implementation

- PR #828 är mergad i `main` i commit `7f23a8f2ef9e591ac0e950894340e798f28d0131`.
- Customer UI tests #634 och Skogskoll source probe #324 passerade på PR-head `50bdaed4d7e33ce13f5111e0ab80a98f83bfebb0`.
- PR #829, som uppdaterade dokumentationen efter #828, är mergad i commit `7e7619431a8ea90f411a200986a31a77716b1475`.
- Kundklienten har Supabase JS 2.86.0, e-post/lösenords-auth, sessionsåterställning och autentiserad CRUD via `skogskoll/src/watch-area-repository.mjs`.
- Bevakningsområden använder befintlig `watch_areas`, migration 006 och ägar-RLS. `user_id` hämtas från auth-sessionen. Ingen service-role-nyckel finns i klienten.

### Kvarvarande verifieringsgrindar

- Supabase Dashboard: Email-provider/signup, Site URL, redirect allowlist och e-postbekräftelse.
- Live signup/login/logout och faktisk CRUD i `skogskoll-test`.
- Två separata riktiga konton som verifierar att A inte kan läsa, uppdatera eller ta bort B:s områden (och omvänt).
- UI-stöd för paus/återaktivering av bevakningsområde och bättre hantering av session-/nätverksfel.
- Kundkartan är ännu inte implementerad; "Visa i kartan" är en statusplatshållare.
- Dag-för-dag-flöde och historik är fortfarande frånkopplade. Lokal syntetisk preview och lokala aviseringspreferenser är inte kunddata.
- Worker har bounded scan, checkpoints, atomiska sidcommits och snapshot-envelope, men den manuella körvägen är opt-in och inte schemalagd. Ingen verifierad kedja går från komplett nationellt uttag till kundfeed.
- Migration 004:s PostGIS-RPC matchar current-state-observationer och skapar inte kundhändelser. Historisk feed kräver en server-side läsmodell som återanvänder befintlig `source_observation_history` och `snapshot_envelopes`.
- Källstatusrapporten anger 0 källor uttryckligen godkända för kundvisning. Skogsstyrelsens avverkningsanmälningar väntar på lagerkontroll. Ingen verklig avverkningsanmälan får visas eller aviseras före separat dokumenterat rättighetsbeslut.

### E-postbeslut

Google Workspace Business Starter är valt som framtida e-postlösning för `skogssikt.se`, men abonnemanget ska inte aktiveras förrän v1.0 närmar sig lansering. DNS/MX ska lämnas orörda tills dess.

### Nästa konkreta arbetssteg

1. Kontrollera Supabase Dashboard enligt `SKOGSKOLL_SUPABASE_AUTH_SETUP.md`.
2. Genomför live auth och tvåkontostest inklusive CRUD och ägarisolering.
3. Komplettera tester/UI för paus/återaktivering och fel-/sessionstillstånd.
4. Jämför därefter den befintliga nationella manifestkedjan med Skogskolls worker och snapshot-envelope. Välj återanvändning/adapter innan någon ny pipeline eller feedkod byggs.

Ingen källvisning, kundavisering, produktionsingestion eller DNS-ändring aktiveras av dokumentationsarbetet.


## 2026-11-30 – Supabase Auth Dashboard manuellt verifierad

Projektet `skogskoll-test` har kontrollerats visuellt i Supabase Dashboard. Se `docs/SKOGSKOLL_SUPABASE_AUTH_SETUP.md`.

**Verifierade Dashboard-värden:**
- Email-provider enabled.
- Allow new users to sign up enabled.
- Confirm email enabled.
- Secure email change enabled.
- Minimum password length 8.
- Magic links/email OTP enabled.
- Manual linking och anonymous sign-ins disabled.
- Site URL och Redirect URL båda satta till `https://dahlinrobert-lgtm.github.io/Skog/skogskoll/`.

Detta är en manuell visuell kontroll av konfigurationsvärden, inte ett liveprov av mejlleverans, bekräftelselänk, session eller databasåtkomst. Ingen användare har registrerats i denna kontroll och inga bevakningsområden har skapats.

**Nästa konkreta steg:** genomför en kontrollerad registrering med en testadress som användaren har åtkomst till. Bekräfta att mejlet kommer fram, öppna länken och kontrollera att den landar på kundsidan. Logga därefter in och testa att en bevakning kan skapas, listas, uppdateras och tas bort. Efter första kontot skapas ett separat andra testkonto för RLS-isolering. Dela aldrig lösenord eller engångskoder i chatten.


## 2026-11-30 – Auth-formulär: validering före Supabase-anrop

Efter att den nya kundsidan publicerats visade användarens skärmbild feltexten `Anonymous sign-ins are disabled` vid registrering och tomma e-post-/lösenordsfält. Dashboard hade tidigare verifierats med Email-provider och signup aktiverade, Confirm email aktiverat och anonymous sign-ins avstängt.

Kodgranskningen visade att fälten låg utanför ett HTML `form`; `required`-attributen gav därför ingen inbyggd formulärvalidering innan knappens JavaScript-handler kördes. PR #835 är mergad i `main` i commit `d1329318e3cce233349b2ecb16a5780f96a5f0be`. Den publicerade kundsidan validerar nu e-post och lösenord före signup/login. Valideringen kräver en rimligt formaterad e-postadress och minst 8 tecken i lösenordet. Anonym inloggning förblir avstängd.

**Verifierat efter merge:** Customer UI tests #643 passerade, Skogskoll source probe #327 passerade och GitHub Pages deployment passerade på merge commit `d1329318e3cce233349b2ecb16a5780f96a5f0be`.

**Nästa steg:** prova live-registrering på den publicerade kundsidan med en testadress som användaren har åtkomst till och ett lösenord på minst 8 tecken. Bekräfta mejlet, öppna länken och testa inloggning. Testa därefter CRUD för bevakningsområden och tvåkontos-RLS. CI och Pages-deploy verifierar inte live-mejlleverans, session eller RLS. Om Supabase returnerar fel med ifyllda uppgifter, samla exakt feltext; ändra inte anonymous sign-ins som workaround.


## 2026-11-30 – Auth-validering mergad och CI/Pages verifierade

PR #835 (`fix: validate Skogskoll auth inputs before Supabase calls`) är mergad i `main`, merge commit `d1329318e3cce233349b2ecb16a5780f96a5f0be`.

Verifierade körningar på merge commit:
- Customer UI tests #643: success.
- Skogskoll source probe #327: success.
- GitHub Pages deployment: success.

Testet kontrollerar nu den publicerade kundsidan i `docs/skogskoll/index.html`, inklusive Auth-fälten och valideringsflödet. Det kontrollerar även att publicerad kundsida innehåller förväntad Auth-/bevakningsintegration utan att kräva byte-identitet med källfilen.

**Kvar:** live-registrering med en riktig testadress, mottagning och öppning av bekräftelsemejl, login/session, bevakningsområdenas CRUD och tvåkontos-RLS. CI/Pages-resultaten verifierar inte dessa live-egenskaper. Anonymous sign-ins ska fortsatt vara avstängt.


## 2026-11-30 – Första liveprov av Supabase Auth genomfört

Användaren har genomfört registrering med sin egen e-postadress i den publicerade Skogskoll-sidan. Bekräftelsemejl från Supabase Auth (`noreply@mail.app.supabase.io`) kom fram. Användaren kunde därefter skapa konto och logga in; kundsidan visade inloggad session. Detta verifierar ett första end-to-end-prov av signup, e-postleverans, bekräftelse och login i testprojektet.

**Inte ännu verifierat:** bevakningsområdenas live CRUD, session restore efter omladdning/ny webbläsarsession samt tvåkontos-RLS-isolering.

**E-post inför produktion:** nuvarande Supabase-standardavsändare är endast testlösning. Före extern pilot/produktion ska Supabase Auth konfigureras med custom SMTP och en verifierad avsändare på `skogssikt.se`, föreslaget `service@skogssikt.se`. Konfigurera SPF, DKIM och DMARC enligt vald leverantör. Google Workspace Business Starter är fortsatt planerad för mänsklig e-post och ska inte aktiveras förrän v1.0 närmar sig lansering. Välj separat transaktionell e-postleverantör för Auth-utskick; aktivera inte DNS/MX eller SMTP förrän leverantör och lanseringsfönster är beslutade.


## 2026-11-30 – Första liveprov av bevakningsområde: skapa och lista

Efter lyckad Auth-registrering/inloggning har användaren skapat ett cirkulärt bevakningsområde i den publicerade Skogskoll-kundsidan. Skärmbild visar området i listan "Mina bevakningsområden" och kundsidans text anger att områdena hämtas från kontot i testdatabasen. Testobjektets namn i skärmbilden är `dfgfd`, radie 5 km, koordinater cirka 63.74646, 19.66455.

**Verifierat av användarens liveprov:** inloggat konto kan skapa ett bevakningsområde och det visas i kontots bevakningslista från testdatabasen.

**Inte ännu verifierat:** att posten finns kvar efter omladdning/ny session, uppdatering, borttagning samt tvåkontos-RLS-isolering. Nästa steg är att ladda om sidan och kontrollera att området finns kvar. Därefter testas redigering och borttagning innan separat konto B används för ägarisolering.


## 2026-11-30 – Redigering och kartvisning implementerade (PR #840)

Användaren rapporterade att "Redigera" inte fungerade och "Visa i kartan" inte visade någon karta. Kodgranskning bekräftade att kartfunktionen var en placeholder och att redigeringsläget saknade tydlig UI-återkoppling.

**Åtgärd:** PR [#840](https://github.com/dahlinrobert-lgtm/Skog/pull/840) är mergad till main 2026-11-30, merge commit `d1054d5734859079a5cb113a92372b55ab624418`.
- Redigeringsläge visar "Spara ändringar" och "Avbryt redigering".
- Kundkarta implementerad med Leaflet och OpenStreetMap för cirklar och GeoJSON Polygon/MultiPolygon.
- Kartan stannar i Skogskolls kundvy; interna Skog-sidor öppnas inte.
- UI-tester uppdaterade.

**CI verifierad:** Customer UI tests #654 och Skogskoll source probe #331 avslutades med success på PR-head `75debec35a5495a95cf9894c5dcaafe2ce014bb8`.

**Återstår live-verifiering efter Pages-publicering:** testa uppdatering av namn/område och kontrollera persistens efter omladdning, testa att kartan faktiskt laddar och visar rätt cirkel/polygon, samt verifiera borttagning. Tvåkontos-RLS är fortsatt inte testad. Skärmbilden före korrigeringen visade endast webbläsarens borttagningsdialog, inte slutförd borttagning.



## 2026-11-30 – Liveprov: uppdatering och namnvalidering för bevakningsområde

Användaren testade redigering av ett befintligt cirkulärt bevakningsområde efter PR #840:
- Gick in i redigeringsläge; formuläret visade befintligt namn, koordinater och radie samt knapparna "Spara ändringar" och "Avbryt redigering".
- Ändrade namnet till `ändrad område`. Kundsidan visade därefter posten med det nya namnet och statusmeddelandet "Ändringarna har sparats i ditt konto." Detta är ett lyckat liveprov av uppdateringsanropet.
- Testade även att spara utan namn och med endast blanksteg. Kundsidan avvisade båda och visade "Kunde inte spara bevakningen: Ange ett namn på bevakningen." Ingen tom/blank namnpost skapades enligt visad återkoppling.

**Verifierat live hittills:** skapa, lista, återläsning efter sidomladdning, uppdatering av namn samt validering av tomt/blankt namn.

**Kvar:** kontrollera uppdaterat namn efter sidomladdning, testa faktisk kartvisning efter PR #840, slutföra borttagning och verifiera tvåkontos-RLS. Borttagning är fortfarande inte bekräftad; tidigare skärmbild visade endast bekräftelsedialogen.


## 2026-11-30 – Kundkarta: korrigering mergad, liveprov återstår

Användaren testade "Visa i kartan" efter PR #840. Kartan visades inte; kundsidan rapporterade `can't access property "layerPointToLatLng", this._map is undefined`.

Kodgranskning visade att Leaflet laddades som ESM via esm.sh och kartan skapades utan initialt kartläge innan lager lades till. PR [#843](https://github.com/dahlinrobert-lgtm/Skog/pull/843) är nu mergad till main 2026-11-30, merge commit `8a420bf64d934739c1c572c04984e3bff44edff5`.

Korrigeringen:
- laddar Leaflet 1.9.4 via officiellt UMD-script
- återanvänder `window.L` eller laddar scriptet en gång
- initierar kartan med center och zoom innan tile-/geometrilager läggs till
- visar cirklar och GeoJSON Polygon/MultiPolygon och uppdaterar kartans storlek efter visning.

**CI verifierad:** Customer UI tests #660 och Skogskoll source probe #333 = success på PR-head `f3b776b8727e69ad7d66bd854dcff8c75fd849a7`.

**Återstår live-verifiering:** användaren behöver efter GitHub Pages-publicering klicka "Visa i kartan" för det sparade området och bekräfta att kartunderlag och 5 km-cirkel visas på rätt plats. Om kartan fortfarande misslyckas behövs den nya feltexten/skärmbilden. Uppdatering av namn och tom/blank namnvalidering är live-verifierade; kartvisning är ännu inte verifierad. Slutförd borttagning och tvåkontos-RLS återstår.
Användaren testade "Visa i kartan" efter PR #840. Kartan visades inte; kundsidan rapporterade `can't access property "layerPointToLatLng", this._map is undefined`.

Kodgranskning visar att kundsidan laddade Leaflet som ESM via esm.sh och skapade kartinstansen utan ett initialt kartläge (`L.map("customerMap")`) innan cirkel/polygon och kartlager lades till. Felet uppträder i Leaflet vid kart-/lagerinitiering. Orsaken är ännu inte live-verifierad isolerat, men implementationen ändras för att använda Leaflets officiella UMD-script och initiera kartan med `setView(initialCenter, 10)` innan lager läggs till.

PR under arbete: `fix/skogskoll-leaflet-map-initialization`. Den uppdaterar både källsidan och publicerade Pages-sidan samt UI-testet. Vänta på CI och Pages-publicering och upprepa därefter live-testet. Uppdatering av bevakning och namnvalidering är live-verifierade; kartvisning är ännu inte verifierad.

## 2026-11-30 – Liveverifierad kundkarta efter PR #843

Användaren har efter publicering testat "Visa i kartan" för bevakningsområdet `ändrad område`. Skärmbilden visar att OpenStreetMap-underlaget laddas, att Leaflet-kartan visas och att bevakningsområdet återges som en cirkel. Kartans statusrad anger `Visar: ändrad område. Kartunderlag © OpenStreetMap.`

Detta verifierar att kartvisningen fungerar i den publicerade kundmiljön efter PR #843. Tidigare Leaflet-felet `this._map is undefined` är därmed löst i det testade cirkelfallet.

**Liveverifierat hittills:** skapa/lista, redigera och spara namn, avvisa tomt/blankt namn samt visa ett cirkulärt bevakningsområde på kundkartan.

**Kvar före kundpilot:** verifiera att uppdaterat namn finns kvar efter omladdning (om inte redan separat bekräftat), slutförd borttagning samt tvåkontos-RLS: konto B ska inte kunna läsa, ändra eller ta bort konto A:s bevakningsområden. Test av polygon på kundkartan är inte dokumenterat som livegenomfört.


## 2026-11-30 – Kundkarta rensas vid borttagning av bevakningsområde

Användaren live-testade borttagning av bevakningsområdet och observerade att posten försvann ur listan och förblev borta efter sidomladdning, men att den redan renderade Leaflet-cirkeln låg kvar tills omladdning. Kodgranskning av `docs/skogskoll/index.html` bekräftade att borttagningsflödet uppdaterade Supabase och listan men inte det separata `customerMapLayer`.

PR [#846](https://github.com/dahlinrobert-lgtm/Skog/pull/846) är mergad 2026-11-30 i main, merge commit `e45b809a4d772003b3c178245118ce0814c4bf55`. Ändringen håller reda på ID:t för det område som visas på kartan och tar bort enbart det lagret efter bekräftad databasborttagning. Om ett annat område visas påverkas inte kartan. Kartstatusen visar att området tagits bort och kartan uppdaterats. Fel vid databasborttagning behåller kartan; fel vid omläsning av listan skiljs från själva borttagningen.

Regressionstest finns för både källsidan och publicerad kundsida. Main-kontrollerna för build, deploy, customer UI tests, probe och report-build-status rapporterades success. Liveverifiering efter Pages-publicering är fortfarande separat från CI-verifieringen. Ingen databasmodell, RLS-policy eller ingestion ändrades.


## 2026-11-30 – Lantmäteriet Ortnamn och kommunmedveten ortssökning

Användaren vill kunna söka fram en ort i Skogskolls bevakningsformulär, gärna genom att först välja kommun och därefter ortnamn. Samma ortnamn kan förekomma i flera kommuner och flera ortnamnsposter kan finnas inom samma kommun.

**GitHub main kontrollerad:** `docs/AI_HANDOVER.md`, `docs/SKOGSKOLL_SOURCE_STATUS.md`, `docs/SKOGSKOLL_DATA_OVERVIEW.md`. PR #847 är mergad 2026-11-30 kl. 21:55:20 UTC i commit `c2bb2380c845135b5cb2978adf0397f8210f4610`.

**Rättighetsgranskning:** Ortnamn Nedladdning, vektor omfattas av CC BY 4.0 enligt Lantmäteriets användningsvillkor för värdefulla datamängder (DNR LM2025/009266, version 1.0). Kommersiell användning, bearbetning och spridning är tillåten med produktnamn, ©Lantmäteriet, uppgift om bearbetning och CC BY 4.0. Bedömningen gäller endast Ortnamn-produkten.

**Implementation i PR #847:**
- `skogskoll/src/ortnamn-search.mjs`: ren domänmodul för accentokänslig sökning, kommunlista, kommunfiltrering, dubbletthantering och explicita tillstånd `choose_municipality`, `choose_place`, `ready` och `no_results`.
- `skogskoll/tests/ortnamn-search.test.mjs`: 11 syntetiska regressionstester; lokal körning passerade 11/11.
- Modulen accepterar bara WGS84-koordinater. Backend måste transformera EPSG:3006 till EPSG:4326. Den använder inte `lopnummer` eller `source_row_index` som beständig identitet.

**Ny verifiering av källdata 2026-11-30:**
- OneDrive ZIP hämtad read-only: `Skogskoll/lantmateriet/ortnamn/source-2026-11-13/ortnamn_se.zip`, 58 553 634 byte, SHA-256 `dced7cba816d84596dddb1c5721acfa1757967ff6dfab433fb1cfa2efc29718c`.
- Extraherad GeoPackage: 156 000 256 byte, SHA-256 `3a3d26bc3ec95142f47208cc6afaff45a70e5ee04417f770d058777a5465a92d`.
- Read-only-inspektion: 990 073 Point-objekt, EPSG:3006, 290 unika kommunkoder (alla fyrsiffriga, inga null), 13 råa `detaljtyp`-värden, 0 null/tomma/ogiltiga geometrier.
- Fullständigt Luleå-urval (`kommunkod=2580`): 6 239 poster; Notviken förekommer i 10 poster med olika detaljtyper, Södra Sunderbyn i 2. Ett äldre avgränsat namnträffsutdrag visade 6 Notviken-poster; det var inte hela kommunens namnmatchning.
- SCB:s officiella kommunförteckning 2026 är versionerad i `data-platform/reference/municipality_codes_scb_2026.csv` (290 poster, CC0). Kommunkodsmängden matchar exakt de 290 koderna i Ortnamn-filen; inga saknade eller extra koder.
- `scripts/build_ortnamn_search_index.py` bygger gzip-komprimerade per-kommunpartitioner med WGS84-koordinater, SCB-namn och manifest. Syntetiska tester finns i `tests/test_build_ortnamn_search_index.py`.

**Viktiga begränsningar och kvarstående arbete:**
1. Källfilen ligger kvar i OneDrive; varken GeoPackage eller byggt sökindex ska checkas in i GitHub eller publiceras i Pages.
2. Full körning av `scripts/build_ortnamn_search_index.py` är verifierad lokalt: 290 partitioner, 990 073 poster, 14 180 154 byte komprimerad partitiondata och manifest-SHA-256 `b0f7f0d6244f84dddd3237f4df5ef3f773290736aed46ad57984ec74f9dc8a10`. Fem syntetiska tester passerade 5/5. Luleå-partitionen innehåller 6 239 poster; Notviken förekommer i 10 poster och Södra Sunderbyn i 2.
3. Indexet är endast en lokal arbetsartefakt och har inte laddats upp till Azure/OneDrive. Välj privat server-side lagring/API efter arkitektur- och kostnadsbedömning. Ingen endpoint eller hosting har ännu aktiverats.
4. Integrera därefter kommunväljare och ortnamnsautocomplete i både `skogskoll/index.html` och `docs/skogskoll/index.html`. Visa Lantmäteriet-attribution och markera att punkten är kartografisk textplacering; låt användaren justera punkten innan bevakningen sparas.
5. Verifiera att befintlig radie-/Supabase-logik fungerar oförändrad och testa på mobil samt publicerad Pages.

**Status efter merge:** PR #847 är mergad i commit `c2bb2380c845135b5cb2978adf0397f8210f4610`. PR #848 är också mergad 2026-11-30 i commit `2ed6d7128a954bfe1ddbf1e3de8ca2a5578d23bb`; den tillför SCB-crosswalk och indexbyggare. PR #727 är mergad i commit `eef97bb0c232bde68319ec99632ed1341c402d11`. Kund-UI, serverendpoint och publicering är ännu inte implementerade.

**Åtkomstnotering:** OneDrive-fetchen av den extraherade 156 MB GeoPackage-filen överskred connectorns gräns på 100 MiB, men original-ZIP-filen på 58,6 MB kunde hämtas via dess WebDAV-länk. Detta är inte ett kvarstående 403/behörighetsproblem.

## 2026-11-30 – Ortnamn privat Storage: testbucket skapad

Efter PR #850 skapades den privata Storage-bucketen `reference-data` i `skogskoll-test` via migration `create_private_reference_data_bucket` (version `20261130223123`). Liveverifiering: bucket finns, `public=false`, tillåtna MIME-typer är JSON och gzip, ingen filstorleksgräns är satt. `storage.objects` saknar policies; inga direkta klientoperationer har beviljats. Luleå-testartefakten har därefter byggts från den befintliga OneDrive-exporten `ortnamn-lulea-2580.csv` (6 239 rader; exportens kontrollrapport anger samma antal). Den gzip-komprimerade JSON-partitionen är 89 091 byte, SHA-256 `77f9b5c5d0369a9919422fd0ab3fe373ff48d16fd4e866833a88675873a45785`; paketet `ortnamn-lulea-test-upload.zip` är 90 234 byte, SHA-256 `7e9d556175cb5db7ca1afa1a67a09a417adc8529e4a2013c998d5cc971229379`. Gzip-roundtrip, JSON, postantal, koordinatintervall och checksumma är verifierade. Detta är en separat testbuild från CSV-exporten, inte en ny full körning av GeoPackage-buildern. Paketet är ännu inte uppladdat och ingen Edge Function har skapats. Supabase dokumentation bekräftar att privata buckets skyddas av RLS och att serverns service key kringgår RLS; den ska därför endast användas i Edge Function efter separat JWT-verifiering.

**Viktig path-korrigering:** byggskriptet skapar `manifest.json` och `places/<kommunkod>.json.gz`, inte `municipalities/<kommunkod>.json.gz`. Testobjektets avsedda sökväg ska därför vara `ortnamn/<index-version>/places/2580.json.gz`.

## 2026-11-30 – Ortnamn privat Storage/Edge Function: liveinventering och nästa steg

Supabase-integrationen har verifierat det aktiva testprojektet `skogskoll-test` (ref `jdfekakdxmltaccslrkp`, `eu-west-1`, PostgreSQL 17.12). Efter bucketmigreringen finns en privat bucket `reference-data`; 0 Edge Functions finns och inga objekt har laddats upp. Befintliga kund-, observations- och historiktabeller ska inte återanvändas för ortnamnsposter.

Supabase Security Advisor rapporterar kritisk RLS-avvikelse på `public.spatial_ref_sys` samt varningar för publikt exekverbara SECURITY DEFINER-funktioner. Detta är separat säkerhetsarbete och får inte auto-remedieras utan konsekvens-/policybedömning.

**Nästa konkreta steg:** ladda upp `manifest.json` och `places/2580.json.gz` från paketet till `reference-data/ortnamn/20261130-lulea-test/` via Supabase Dashboard (ingen Storage-uploadfunktion finns i den anslutna Supabase-integrationen). Läs tillbaka objekten och verifiera SHA-256. Därefter implementeras och testas Edge Function innan deployment. Verifiera SHA-256, anon-denial, autentiserad läsning, sökresultat/dubbletter och global sökprestanda innan hela indexet eller kund-UI ansluts. Se `SKOGSKOLL_WEB_ARCHITECTURE.md` avsnitt 13 och den separata prototypbeskrivningen när den skapats.

## 2026-12-01 – SLU Artdatabanken / Species Observations inventerad

Ny källpost `slu.species_observations` och dokumentet [docs/slu-artdatabanken-artobservations.md](slu-artdatabanken-artobservations.md) beskriver SOS-API:t, SLU:s datasetlista, datamodell, GDPR-/skyddsklassningsgrindar och snapshotprioritering.

SLU:s skriftliga svar i ärende `#SLU[1003]:32533` (återgivet av användaren 2026-12-01) anger att separat skriftligt godkännande inte krävs utöver ordinarie API-villkor för den beskrivna användningen. SLU anger samtidigt att GDPR-ansvaret tills vidare ligger hos API-användaren. Detta är inte ett generellt tillstånd att distribuera rådata; datasetens egna licenser, villkor, känsliga fynd och personuppgifter ska hanteras separat.

**Snapshotbedömning:** Artportalen är förstahandskandidat för daglig ändringsdelta via `SearchByCursor` sorterad på `modified` och `modifiedDate`-filter. Full daglig nationell nedladdning rekommenderas inte. iNaturalist Sverige och Biologg är kandidater för tätare delta men behöver 30 dagars read-only ändringstaktsmätning. Övriga övervaknings-/vattenmiljödataset bör initialt veckovis/månadsvis; inventerings-/samlingsdataset månadsvis/kvartalsvis eller vid publicerad batch. Faktisk ändringstakt är ännu inte uppmätt.

**Viktigt:** SOS:s dokumenterade `Minimum`-fältset innehåller `recordedBy` och `reportedBy`; därför krävs explicit fältallowlist och filtrering av identifierande fritext/projekt/mediafält före beständig lagring. Pseudonymisering är inte liktydigt med anonymisering. Skyddsklassade fynd och koordinater får inte kringgås.

**Nästa konkreta steg:** spara originalmejlet och ordinarie API-villkor som rättighetsevidens; kontrollera API-prenumeration/nyckel; gör en read-only provhämtning för Artportalen och inspektera fält/licensmetadata. Kör därefter 30 dagars mätning av ändringar för Artportalen, iNaturalist Sverige och Biologg innan kadens och produktionssnapshot fastställs. Ingen kundvisning eller avisering före godkända GDPR-/källrättighetsgrindar.


## 2026-12-01 – Ortnamn Edge Function deployad till Supabase testprojekt

- Efter ny kontroll av de tre styrande dokumenten från GitHub main och liveinventering av Supabase-projektet `skogskoll-test` (`jdfekakdxmltaccslrkp`, region `eu-west-1`, `ACTIVE_HEALTHY`) deployades `search-ortnamn`.
- Supabase före deployment rapporterade inga Edge Functions. Deployment skapade funktionens version 1, status `ACTIVE`, med `verify_jwt=true`.
- Deployad filuppsättning: `index.ts`, `_shared/search-ortnamn-handler.mjs`, `_shared/ortnamn-search.mjs`. Entry point importerar den delade handlern med korrekt relativ sökväg `./_shared/...`.
- Efter deployment hämtades funktionen tillbaka från Supabase. Metadata och samtliga tre deployade filers innehåll verifierades mot GitHub main. Detta bekräftar att rätt kodversion finns i projektet.
- **Inte verifierat ännu:** live-anrop med giltig användarsession, Auth-/Storage-integrationen, faktisk sökträff, CORS från en tillåten webborigin, och felhantering under verklig drift. Webbläsarklient är fortfarande inte ansluten. Ingen kundlansering.
- Supabase dokumentation bekräftar att Edge Functions har standardvariablerna `SUPABASE_URL`, `SUPABASE_ANON_KEY` och `SUPABASE_SERVICE_ROLE_KEY` tillgängliga i legacy-key-konfigurationen. Koden använder dessa. Nyckelvärden har inte lästs ut eller skrivits till dokumentation.
- CORS-allowlist `ORTNAMN_ALLOWED_ORIGINS` är ännu inte konfigurerad/verifierad. Funktionen avvisar alla requests med en Origin-header som inte finns i allowlisten. Sätt inte wildcard; ange endast den faktiska kundappens origin när den är beslutad.
- Supabase Security Issues-kontrollen visar befintliga projektvarningar: RLS avstängt på `public.spatial_ref_sys` (critical), fyra SECURITY DEFINER-funktioner exekverbara för anon/authenticated, läckta lösenords-skydd avstängt, PostGIS i public och tre funktioner med muterbar search_path. Dessa är separata befintliga databasfrågor och ändrades inte i denna uppgift.
- Nästa steg: fastställ tillåten origin, kontrollera att nödvändiga servermiljövariabler finns utan att exponera värden, kör live-smoketester med anonym/ogiltig/giltig JWT samt index-/Storage-fel, mät svarstid och minnesanvändning. Därefter dokumentera resultat och först senare anslut kund-UI.


## 2026-12-01 – SLU Nature data: systematiska artobservationer inventerade

Kompletterande inventering finns i [docs/slu-artdatabanken-artobservations.md](slu-artdatabanken-artobservations.md), avsnitt 2.4. SLU beskriver Nature data – systematic species observations API som ett öppet REST-API för systematiska artobservationer inom Nationella datavärdskapet Naturdata. API:t söker på tre objekttyper: datasetmetadata, inventeringstillfällen (events) och artobservationer (occurrences), enligt DPS Naturdata – Systematiska artobservationer. SLU anger att samma produktprenumeration *Species Observations – multiple data resources* omfattar både SOS och Nature data.

**Analytisk skillnad:** SOS/Artportalen används för breda observationssökningar, medan Nature data ger systematisk inventeringskontext och eventrelationer. Bevara dataset → event → occurrence. Jämför inte eller summera antal mellan program utan metod-, lokal- och insatskontroll. Fågel-/fjärilsdatavärdskapets information anger att data huvudsakligen består av antal individer vid en lokal och ett tillfälle; vissa dataset innehåller även ålder, kön, beteende eller väder.

SLU:s datavärdskapssidor anger CC0 för data publicerade inom datavärdskapet, men datasetets faktiska omfattning, rättighetsmetadata och skyddade uppgifter ska verifieras per API-respons. Skyddsklass 4+ publiceras inte i öppna fågel-/fjärils-API:t enligt datavärdskapets information; vissa lokaler har diffuserade koordinater.

**Snapshotförslag:** metadata-/datasetkatalog månadsvis; innehåll kvartalsvis eller efter publicerad batch, tills faktisk ändringstakt är uppmätt. Inget API-anrop, API-nyckeltest eller snapshot har genomförts. Exakta operation paths, paginering, ID-semantik, aktuella dataset och DPS-fält behöver verifieras i en read-only probe.

**Nästa steg:** bekräfta att API-prenumerationen och nyckeln för *Species Observations – multiple data resources* finns; därefter läs API-definitionen i portalen och genomför en liten read-only probe av datasetkatalogen, följt av ett dataset → events → occurrences-urval. Spara råsvar, metadata, scope och antal utan att aktivera produktionsimport eller kundvisning.



## 2026-12-01 – SLU Nature data: första autentiserade datasetkatalog-proben

Användaren genomförde en manuell, read-only begäran i SLU:s API-portal mot `POST https://api.artdatabanken.se/data-stewardship-api/v1/datasets` med `skip=0`, `take=5`, tomt `exportMode` och JSON-body `{}`. API:t svarade `HTTP 200 OK` med `count=5` och `totalCount=31`. Detta verifierar att den valda prenumerationsnyckeln fungerar för denna endpoint och att datasetkatalogen innehåller 31 poster vid testtillfället.

De fem returnerade exemplen omfattade bland annat Barrskogslandskapets gröna infrastruktur, Buskmus, Fladdermöss, Gaddsteklar i jordbrukslandskapet och GDP Fladdermöss. Fälten i svaret inkluderade bland annat `identifier`, `title`, `project`, `programmeArea`, `assigner`, `creator`, `ownerinstitutionCode`, `publisher`, `dataStewardship`, `purpose`, `methodology`, `startDate`, `endDate`, `spatial`, `accessRights` och `eventIds`. I dessa fem poster var `license` null och `eventIds` tomma; detta får inte generaliseras till övriga 26 dataset.

**Verifierat:** autentiserad läsning av dataset-endpointen, HTTP 200, sidparametrarna och katalogens rapporterade totalantal 31.

**Inte verifierat:** fullständig paginering av alla 31 poster, om katalogens totalantal är stabilt, rättighets-/licensstatus för samtliga poster, event-endpointens sökformat, occurrence-endpointens sökformat, stabil ID-semantik, fullständighet, snapshotdrift eller kommersiell/kundrätt. Ingen data har importerats eller sparats i Skogs arkiv. API-nyckeln ska inte dokumenteras; GitHub Secret `SLU_API_KEY` är ännu inte etablerad eller använd av någon workflow.

**Nästa steg:** genomför en andra manuell read-only kataloghämtning med `skip=5`, `take=5` och body `{}` för att verifiera paginering och att resultatmängden fortsätter utan överlapp. Därefter hämta återstående sidor (utan att lagra dem i produktionsarkiv), sammanställ metadata-/rättighetsfält per dataset och undersök API-definitionens events-operation. Först därefter byggs en minimal GitHub Actions-probe med ett fastställt secret-namn och begränsad artifact; ingen schemaläggning eller kundvisning.

## 2026-12-01 – SLU Nature data: andra katalogsidan verifierad

Användaren genomförde nästa manuella, read-only begäran mot POST /data-stewardship-api/v1/datasets med skip=5, take=5, tomt exportMode och JSON-body {}. API:t svarade HTTP 200 OK, count=5 och totalCount=31. Sidan innehöll fem poster: GDP Kryptogamer i ädellövskog, GDP Skyddsvärda träd, GDP Utter barmarksinventering, Grod- och kräldjur samt Hasselmus. Dessa är andra sidans poster och skiljer sig från de fem exempel som dokumenterades från första sidan.

Samtliga fem poster på denna sida hade accessRights: Publik, license: null och eventIds: [] i de återgivna svaren. Tidsomfattningarna varierade: bland annat start 1919 för Skyddsvärda träd, 2001 för Grod- och kräldjur, 2007 för Kryptogamer i ädellövskog, 2009 för Utter barmarksinventering och 2016–2017 för Hasselmus. Dessa värden gäller enbart de fem returnerade posterna och är inte en fullständig rättighets- eller innehållsbedömning.

**Verifierat:** två på varandra följande sidor (skip=0 och skip=5, båda take=5) gav vardera HTTP 200 och fem poster; API:t rapporterade fortsatt totalCount=31. Pagineringens grundläggande offsetbeteende fungerar för dessa två sidor. Inget bevis finns ännu för alla 31 poster eller för katalogens stabilitet över tid.

**Inte verifierat:** återstående sidor, full kataloginventering, unika/stabila datasetidentifierare, datasetvisa licens-/accessvillkor, events-/occurrences-anrop, GDPR-fält, fullständighet eller rätt till kommersiell användning/kundvisning. accessRights: Publik ska inte tolkas som kommersiell licens; license: null betyder att licens inte framgår i dessa poster. Ingen data har importerats, arkiverats eller publicerats.

**Nästa steg:** hämta tredje sidan med skip=10, take=5, tomt exportMode och body {}. Fortsätt därefter med offset 15, 20, 25 och 30 (sista sidan bör ge en post om totalantalet fortfarande är 31). Sammanställ först alla datasetmetadata och rättighetsfält; därefter undersöks ett representativt dataset med eventrelationer. Ingen schemaläggning, produktionsimport eller kundvisning.
## 2026-12-01 – SLU Nature data: tredje katalogsidan verifierad

Användaren genomförde en manuell, read-only begäran mot POST /data-stewardship-api/v1/datasets med skip=10, take=5, tomt exportMode och JSON-body {}. API:t svarade HTTP 200 OK, count=5 och totalCount=31. De fem posterna var Klarälvens strandarter, Kärlväxter, Landsnäckor, Mossor och lavar Eftersök i lämpliga miljöer samt Mossor och lavar Fynd utanför UE.

De fem posterna hade accessRights: Publik, license: null och eventIds: [] i det återgivna svaret. Fyra poster har purpose BiogeografiskUppföljning och Klarälvens strandarter har purpose RegionalMiljöövervakning. Kärlväxter omfattar flera namngivna uppföljningsprojekt, bland annat blockdraba, brudkulla, grusnarv och ishavshästsvans. Landsnäckor omfattar uppföljning av arter inom släktet Vertigo samt andra namngivna snäckprojekt. De två moss-/lavposterna beskriver eftersök inom biogeografisk uppföljning, varav den ena avser fynd utanför uppföljningsenhet (UE) och har endDate 2021-12-31. Startdatum i posterna sträcker sig från 2012 till 2021.

**Verifierat:** tre på varandra följande sidor (skip=0, 5 och 10; take=5) har returnerat HTTP 200, fem poster per sida och totalCount=31. Offsetpaginering fungerar för dessa tre provsidor. Det finns nu 15 återgivna datasetposter, men ännu ingen fullständig kataloginventering.

**Inte verifierat:** återstående sidor (skip=15, 20, 25, 30), katalogens stabilitet, datasetunika ID:n, fullständighet, rättighets-/licensstatus utanför de 15 posterna, events-/occurrences-anrop, GDPR-fält eller kommersiell användning/kundvisning. accessRights: Publik är inte i sig en kommersiell licens; license: null betyder att licens inte framgår i de fem posterna. Ingen data har importerats, arkiverats eller publicerats.

**Nästa steg:** hämta fjärde sidan med skip=15, take=5, tomt exportMode och body {}. Fortsätt därefter med skip=20, 25 och 30. När samtliga 31 poster är inventerade, välj ett dataset med tillgängliga eventIds eller identifiera ett giltigt sökfilter för att undersöka GetEventsBySearch och därefter occurrences. Ingen schemaläggning, produktionsimport eller kundvisning.


## 2026-12-01 – SLU Nature data: fjärde katalogsidan verifierad

Manuell read-only `POST /datasets` med `skip=15`, `take=5`, body `{}` gav HTTP 200, `count=5`, `totalCount=31`. Poster: Mossor och lavar Uppföljning av kända populationer, Skogliga indikatorarter, Slåtterängar, Spillningslevande bladhorningar och Toppkonsumenter. Fyra hade `accessRights: Publik`, Toppkonsumenter hade `Begränsad`; samtliga fem hade `license=null` och `eventIds=[]`. Totalt är 20 av 31 katalogposter nu manuellt granskade. Ingen import, snapshot eller kundvisning har startats.

**Nästa steg:** hämta `skip=20`, `take=5`, därefter 25 och 30. Efter full kataloginventering: granska events-/occurrences-schemana och välj ett avgränsat dataset/filter för read-only-prov. Bevara GDPR-, licens- och kundpubliceringsgrindarna.


## 2026-12-01 – Skogssikt säkerhets- och RLS-granskning genomförd (read-only)

- Separat säkerhetsgranskning dokumenterad i [SKOGSSIKT_SECURITY_REVIEW.md](SKOGSSIKT_SECURITY_REVIEW.md). Granskningen omfattade GitHub main, grundschema/migrationer 002–006, kundytinventering, entitlement-design, Ortnamn Edge Function och read-only liveinventering av Supabase-testprojektet `skogskoll-test`.
- Positivt verifierat live: kundtabellernas tre ägarbaserade RLS-policyer; authenticated CRUD på `watch_areas`/`push_subscriptions` och SELECT på `alert_events`; inga klientgrants till interna observations-/historik-/scan-/snapshot-tabeller; samtliga åtta `skogskoll_*`-RPC:er EXECUTE endast för service_role.
- **Kritisk öppen avvikelse:** `public.spatial_ref_sys` har RLS avstängt och anon/authenticated har SELECT/INSERT/UPDATE/DELETE. Supabase Security Advisor bekräftar critical. Åtgärda inte med enbart ENABLE RLS utan PostGIS-beroendeanalys; en separat minsta-privilegium-plan och test behövs.
- Övriga fynd: tre publikt exekverbara PostGIS `ST_EstimatedExtent` SECURITY DEFINER-overloads; `rls_auto_enable()` har public EXECUTE men är event-trigger-funktion; tre triggerfunktioner saknar fast search_path; leaked-password protection är avstängt; PostGIS ligger i public. Se säkerhetsrapporten för risknivå och rekommendationer.
- Kund-API-beslutet påverkas av att service_role saknar direkta grants på kundtabellerna. Behåll JWT+RLS för kundens egna CRUD eller bygg en smal, ägarbunden server/RPC-väg; lägg inte till breda service_role-grants. `skogskoll_match_observations` ska fortsatt vara worker-only eftersom den inte gör intern ägarkontroll.
- Testlucka: `api-grants-rls.sql` testar främmande INSERT men inte explicit främmande UPDATE/DELETE. Alert-tabellens separata user_id- och watch_area-FK garanterar inte att området ägs av samma användare.
- Ortnamn Edge Function är live ACTIVE v1 med verify_jwt=true och JWT-kontroll före privat Storage-read. Rate limiting, hårda dekomprimeringsgränser, timeout, CORS-allowlist/live E2E och framtida entitlement/publiceringspolicy återstår före bred kundexponering.
- Inga databas-, policy-, grant-, secret- eller Edge Function-ändringar gjordes. Endast read-only SQL och kodgranskning. Ingen CI kördes för denna dokumentationsgranskning.
- **Nästa konkreta steg:** separat godkännande för att ta fram och testa en minsta-privilegium-åtgärd för `spatial_ref_sys`; därefter separat granskning av PostGIS-/plattformfunktionernas EXECUTE-grants. Ingen kund-API-implementation innan exekveringsmodellen är beslutad.

## 2026-12-02 – SCA census z9: manuell start efter oavsiktliga push-körningar

PR [#878](https://github.com/dahlinrobert-lgtm/Skog/pull/878) åtgärdade checkpointskrivning genom att skapa temporärfilens föräldrakatalog före skrivning. PR-kontrollen för regressionstester passerade. PR-branchens push startade även den nationella SCA census z9 eftersom workflowen hade en paths-begränsad `push`-trigger; den körningen [#7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46774583179) avslutades `success` och skapade artefakten `sca-independent-national-layer-census-z9` (28 040 byte). Efter merge av PR #878 startade ytterligare en census [#8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46775220860) samt regional monitor #648 [körning](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46775220964); båda var ännu inte färdiga vid dokumentationstillfället.

För att undvika att kodändringar oavsiktligt startar en full nationell insamling ändras census-workflowen separat till enbart `workflow_dispatch`. Nationell census startas därmed manuellt och inte av vanliga pushar. Detta ändrar inte själva insamlingslogiken, datalagringen eller rättighetsbedömningen. Kontrollera PR-kontrollerna och utfallet av redan startad körning #8 innan eventuell merge.


## 2026-12-02 – Skogsstyrelsens månadskontroll run #36 och manifestgrind

- Senaste manuella `workflow_dispatch` för `skogsstyrelsen-monthly-source-audit` är fortfarande [run #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45033322810), 2026-11-22 14:31:58 UTC, `success`. Ingen senare workflow_dispatch för workflow-ID 426853244 hittades.
- Nästa faktiska schemakörning är [run #36](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46810195203), event `schedule`, start 2026-12-02 04:29:17 UTC, `completed/success`. Samtliga test-, insamlings-, snapshot-, PR- och artifactsteg passerade. Cron är `17 7 1 * *`; denna körning startade cirka 21 timmar och 12 minuter efter den schemalagda tidpunkten 2026-12-01 07:17 UTC. Ingen orsak till fördröjningen har fastställts.
- Run #36 skapade [data-PR #885](https://github.com/dahlinrobert-lgtm/Skog/pull/885), fortfarande öppen. Den har fyra filer: två uppdaterade latest-JSON och två nya gzip-snapshots. Samrådssnapshoten är `data/samrad_snapshots/samrad_20261202T043014Z.json.gz`; completed-snapshoten är `data/snapshots/completed_20261202T043014Z.geojson.gz`.
- Samråd i samma Gräsmyr 10 km-scope: scope hash `9c597758897297d34eb6ae733e56c5998587de4ff478fd8e82ae1a510dcfa76a`; points 0; lines 18 hämtade i envelope, 9 inom cirkeln; areas 14 hämtade, 12 inom cirkeln. Inga saknade eller felaktiga geometrier i de hämtade linje-/polygonlagren.
- Utförda avverkningar: 1 631 objekt, samma query-scope-hash `35078c26165a03b506f0cd0c7c32ed8dca9beab6ddc10413447d01b47a17bbca`; `comparison_status=comparable`, 0 nya, 0 saknade, 0 geometriändrade. Snapshoten är en tom delta på 479 byte, `completed-feature-delta-v1`, baserad på `completed_20261129T151747Z.geojson.gz`. Detta är oförändrat observerat läge, inte en slutsats om borttagning eller avverkning.
- Planerade avverkningsanmälningar: källans rapporterade total var 133 654; 300 poster hämtades på tre sidor, `capped=true`, `complete_scan=false`, 300/133 654 = 0,2245 % av rapporterat totalantal. Artifactens äldre `bounded_sample_coverage` på 0,07482 % avser bara första sidan (100 poster); [PR #887](https://github.com/dahlinrobert-lgtm/Skog/pull/887) korrigerar beräkningen. Det är fortfarande en begränsad read-only-probe, inte en fullständig scan eller historik.
- Run #36 artifact [15569529869](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46810195203/artifacts/15569529869), 2 097 byte, digest `sha256:22f06def5ee8dab28604bf24b7975387982ad4ee3bc14d79312783d4585cc0e8`; ZIP-filen laddades ned och dess SHA-256 räknades om oberoende med samma resultat.
- Snapshotbevarande verifierat mot PR #885:s bas: Samrådsarkivet gick från 29 till 30 filer och completed-arkivet från 772 till 773 filer. I båda katalogerna tillkom endast den nya daterade snapshotfilen; inga tidigare filer togs bort eller ändrades.
- **Avvikelse:** workflowets `collect_samrad.py` skriver `data/samrad_latest_manifest.json`, men `create-pull-request`-stegets `add-paths` saknar den sökvägen. PR #491 saknade därför manifestet, och PR #885 saknar det också. `main` har fortfarande manifestet från 2026-11-27 (`samrad_20261127T165048Z.json.gz`, 400 407 byte, SHA-256 `a1dbf827259537d4680af1f650ee483d5fea4331d8b82726fa9a444f8f505a2a`), medan PR #885:s nya snapshot är från 2026-12-02. Manifestets snapshotpekare och checksumma är alltså inaktuella för den nya latest-filen.
- Isolerad korrigering finns i [PR #886](https://github.com/dahlinrobert-lgtm/Skog/pull/886): inkludera manifestet i `add-paths` och lägg till regressionstest. PR #885 ska inte mergas förrän ett aktuellt manifest följer med och matchar snapshotens sökväg, byteantal och SHA-256.
- **Rättighetsgrind:** inga kundflöden, kundvisning eller aviseringar aktiveras. Frånvaro i snapshots används inte som bevis för borttagning, avbokning eller utförd avverkning.

## 2026-12-02 – Regional monitor #647–649 och skydd av snapshot-historik

**Körningar verifierade i GitHub Actions:**
- [Regional monitor #647](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46773532244), schedule-event, avslutades `completed/success` 2026-12-02 00:17:15Z. Samtliga elva arbetssteg inklusive event bundle och uppdatering av snapshot-PR passerade.
- [Regional monitor #648](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46775220964), push-event efter merge av PR #878, avslutades `completed/success` 2026-12-02 00:44:04Z. Samtliga arbetssteg passerade och PR #815 uppdaterades.
- [Regional monitor #649](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46859910186), push-event, avslutades `completed/success`. Den uppdaterade senare samma PR #815.

**Aktuell snapshotdata i PR #815 efter #649:**
- Scope är fortsatt pilotområdet Gräsmyr, Nordmalings kommun, radie 10 km. Detta är inte nationell täckning.
- Senaste planerade källa: 2026-12-02 10:19:58Z, 164 features; query status `ok`.
- Senaste completed-källa: 2026-12-02 10:20:16Z, 1 631 features.
- 388 planerade snapshots lästa; 0 oläsbara.
- Completed-evidence: 387 snapshots, 376 jämförbara par och 10 par hoppades över på grund av saknat/ändrat query-scope. 1 631 completed-geometrier laddades.
- Change analysis: 0 `likely_completed`, 25 `likely_partial`, 47 `follow_up_no_detection`, 35 `old_no_detection` och 57 `awaiting_evidence`. Dessa är analysklasser, inte verifierade avverkningsbeslut.
- Event bundle v1: 206 observations, 185 events (164 planned-harvest notifications och 21 forest consultations), 206 evidence records, 8 relationships och 164 chains.
- Senaste notification-history-output innehåller två `reappeared_or_newly_observed` (6571073 och 6571113) och en `not_returned` (6563359). `not_returned` är endast frånvaro i den jämförbara frågan och betyder inte avverkning, avregistrering, borttagning eller utgång. Ansökningsdatum härleds inte från återkomst.

**Snapshot-PR och historikspärr – viktigt:**
- [PR #815](https://github.com/dahlinrobert-lgtm/Skog/pull/815) är fortfarande öppen och mergeable; nuvarande head är `7f816126cca97779b9b3d5e9a587210bac787940`.
- #648 skapade `data/snapshots/20261202T001814Z.json` och `data/snapshots/completed_20261202T001830Z.geojson.gz` i commit `d86554451ed897885704523f1f0e163a85ec1ed5`.
- De två filerna finns inte på `main` eller i PR #815:s nuvarande branch efter #649, men går fortfarande att hämta från commit SHA `d865544...`.
- #648/#649-loggarna visar att den återanvända PR-branchen force-uppdateras från en ny arbetsgren baserad på aktuell `main`. Vid #648 hade den befintliga automationsbranchen 41 commits ahead of main innan reset; efter reset innehöll den bara den nygenererade snapshot-committen. #649 ersatte sedan #648-head `d865544` med `7f816126`.
- Det innebär att snapshotfiler som bara finns i en ännu inte mergad PR kan försvinna vid nästa körning. Det är en risk för förlorade mellanliggande observationer, även om själva workflowen avslutas success.
- [Issue #893](https://github.com/dahlinrobert-lgtm/Skog/issues/893) spårar en säker kumulativ lösning och återställning av mellanliggande snapshots. **Merg:a inte PR #815 och skriv inte över relevanta refs innan historiken har reconcilerats.** Behåll principen att tidigare observationer och snapshot-payloads ska bevaras.

## 2026-12-02 – National planned-harvest archive #25 fail-closed

[Workflow run #25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46859910164) startades av ett push-event. Testjobbet passerade; archive-jobbet misslyckades under `Fetch all planned notifications nationwide`.

- Initial inventory: 133 708 IDs.
- Hämtade: 133 703; olösta: 5 efter tre individuella försök vardera.
- Samtliga fem gav `ArcGIS returned an empty feature list for this ID`: 6550372, 6550670, 6565546, 6571201 och 6572040.
- Diagnostikartefakt: [national-scan-failure-diagnostics](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46859910164/artifacts/15592614576), 25 881 byte.
- `final_inventory_check=not_run_after_unresolved_feature_retries`.
- Säkerhetsflaggor: `archive_changed=false`, `manifest_written=false`, `snapshot_written=false`, `customer_data_written=false`, `alerts_published=false`, `last_known_good_data_preserved=true`.

Detta är en korrekt fail-closed-failure; ingen ofullständig nationell arkivversion publicerades och senaste kända godkända data bevarades. De fem tomma svaren är inte bevis för att posterna är avregistrerade eller borttagna.
[Issue #894](https://github.com/dahlinrobert-lgtm/Skog/issues/894) spårar read-only-jämförelse mot källtjänsten och bedömning av ArcGIS-svaren. Behåll fullständighetsgrinden; ignorera inte ID:n och publicera inte partiella data innan orsaken är utredd.

**Nästa konkreta steg:**
1. Lös issue #893: återställ och bevara #647/#648:s mellanliggande snapshotfiler och bygg ett test för flera på varandra följande körningar medan samma PR är öppen.
2. Lös issue #894: undersök de fem olösta ArcGIS-ID:na med diagnostikartefakten. Ingen okontrollerad omkörning eller relaxation av fullständighetsgrinden.
3. Granska och merge:a inte PR #815 förrän snapshot-historiken är reconcilerad.

## 2026-12-02 – PR #815 och #895 mergade; snapshotgap kvarstår

Efter föregående överlämningsnotering har användaren bekräftat att båda PR:erna mergats:
- [PR #815 – data: update regional forest-change monitoring snapshot](https://github.com/dahlinrobert-lgtm/Skog/pull/815) mergades 2026-12-02 16:51:32Z, merge commit `615c818545f50872c7f29542ad6c0a321303d0a7`.
- [PR #895 – docs: record monitor snapshot and national archive status](https://github.com/dahlinrobert-lgtm/Skog/pull/895) mergades 2026-12-02 16:51:57Z, merge commit `127155484ef74816eadde71e08ea204cbef4261a`. `main` pekar nu på denna commit.

**Viktig korrigering av föregående avsnitt:** formuleringarna att PR #815 fortfarande är öppen och inte ska mergas är historiska och inte längre aktuella. PR #815 är nu stängd/mergad. Däremot är själva historikrisken inte löst genom merge.

Efter merge har följande kontrollerats mot `main`:
- `data/snapshots/20261202T101958Z.json` finns.
- `data/snapshots/20261202T001814Z.json` saknas fortfarande.
- `data/snapshots/completed_20261202T001830Z.geojson.gz` saknas fortfarande.
- Den senare completed-filen från #649 är binär/gzip och kunde inte verifieras via text-endpointen. Dess existens på main är därför ännu inte fastställd; kontrollera Git-träd/blob-metadata innan slutsats dras.
- #648:s två mellanliggande snapshotfiler är fortfarande återfinnbara från commit `d86554451ed897885704523f1f0e163a85ec1ed5`. De ska återställas/reconcileras på ett spårbart sätt, inte rekonstrueras från antaganden.

[Issue #893](https://github.com/dahlinrobert-lgtm/Skog/issues/893) är fortfarande öppen och ska driva kumulativ snapshot-hantering samt återställning av #648-filerna. Merged PR #815 ska inte betraktas som att denna fråga är löst.

[Issue #894](https://github.com/dahlinrobert-lgtm/Skog/issues/894) är fortfarande öppen. Nationell arkivkörning #25:s fem olösta ArcGIS-ID:n behöver fortfarande undersökas med diagnostikartefakten. Fullständighetsgrinden ska ligga kvar.

**Efterföljande GitHub Actions efter merge av #895:**
- [Customer UI tests #754](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46929405093) var queued vid kontrollen.
- [GitHub Pages deployment #2423](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46929340790) var in_progress vid kontrollen.
- Dessa körningar ska följas upp innan den nya main-versionen betraktas som helt verifierad.

**Nästa konkreta arbetssteg:** kontrollera efterföljande UI-test och Pages-deployment; därefter arbeta med issue #893 för att säkra och återställa mellanliggande snapshot-historik. Fortsätt därefter med issue #894.


## 2026-12-02 – Återställning av mellanliggande regionala monitor-snapshots

Issue [#893](https://github.com/dahlinrobert-lgtm/Skog/issues/893) undersöktes efter merge av PR #896. De två mellanliggande snapshotobjekten från monitor-run #648 återställdes i en separat branch genom att återanvända deras verifierade Git blob-identiteter från commit `d86554451ed897885704523f1f0e163a85ec1ed5`:
- `data/snapshots/20261202T001814Z.json` – blob `077f0f2e18325ad9eafa1ffde6e64ff647070a55`, 129 921 byte.
- `data/snapshots/completed_20261202T001830Z.geojson.gz` – blob `52ebf41e7fdca7db0bef54ef6c4df53b0fa7be51`, 478 byte.

Båda filerna saknades i main före återställningen och finns nu som oförändrade Git-objekt i arbetsbranchen `fix/preserve-regional-monitor-snapshot-history`. Återställningen ändrar inte innehåll eller rekonstruerar data. Den har ännu inte mergats; verifiera PR-diffen och filernas blob-SHA efter att PR skapats.

**Kvar i issue #893:** rotorsaken i `.github/workflows/monitor.yml` är fortfarande att den uppdaterade snapshot-PR-branchen byggs om från basgrenen. Den nuvarande workflowen kör monitor- och historikskript från checkout av main utan att först återföra tidigare ommergade snapshot-objekt från automationens öppna PR-branch. En separat kumulativ och konfliktsäker strategi samt regressionstest för A → PR-uppdatering → B behövs innan issue kan stängas. Ingen nationell insamling har startats.


## 2026-12-02 – PR #898: kumulativ beständig historik för regional monitor

- PR [#897](https://github.com/dahlinrobert-lgtm/Skog/pull/897) är mergad i main (merge commit `087122e55adac544e504de660bd296d3de8c2d38`). Den återställde de två oförändrade mellanliggande snapshotobjekten från monitor-run #648: `data/snapshots/20261202T001814Z.json` och `data/snapshots/completed_20261202T001830Z.geojson.gz`. Detta är återställning av verifierade Git-blobbar, inte ny datainsamling.
- Issue [#893](https://github.com/dahlinrobert-lgtm/Skog/issues/893) är fortsatt öppen. PR [#898](https://github.com/dahlinrobert-lgtm/Skog/pull/898) implementerar separat kumulativ historik i branchen `regional-monitor-history`, frikopplad från den omskrivbara snapshot-PR-branchen.
- Nytt `scripts/regional_monitor_history.py`: restore/append kopierar endast saknade filer, verifierar SHA-256, avvisar olika byte på befintligt filnamn och failar om planerade eller utförda delta-kedjor inte kan rekonstrueras.
- `.github/workflows/monitor.yml` återställer historiken före monitor-körningen, bygger om `notification_history.json` från snapshots före klassificering, kör befintliga pipeline-steg och append-persistar snapshots före PR-uppdateringen. Körningarna serialiseras över refs och jobbet tillåts endast på main.
- Regressionstestet `tests/test_regional_monitor_history.py` simulerar A → PR öppen → B → PR-uppdatering och kontrollerar att både planerade snapshots, completed-delta-kedjan och härledd notification history kan rekonstrueras. Det testar även idempotens och konflikt vid försök att skriva över befintlig fil.
- **Säkerhetsgrind före livepersistens:** workflowen kräver ett aktivt ruleset med namnet `Protect-regional-monitor-history` som exakt omfattar `refs/heads/regional-monitor-history`, blockerar deletion och non-fast-forward, har tom bypass-lista och `current_user_can_bypass=never`. Ruleset-API:t kräver separat läsbehörighet `Administration: read`; `GITHUB_TOKEN` saknar denna permission. Workflowen använder därför en separat secret `REGIONAL_HISTORY_RULESET_TOKEN` (fine-grained PAT med endast repository `Administration: read`) för ruleset-read, medan `GITHUB_TOKEN` fortsatt används för contents/pull requests.
- PR #898 mergades 2026-12-02 17:14:45 UTC i `main`, merge commit `d137d429ec73d968de315f8632a14a38e6b73758`. Den mergade implementationen omfattar nio filer, inklusive monitor-workflow, beständig synkroniserare, tester och dokumentation.
- GitHub check suite `126924671445` på merge commit avslutades `completed` med conclusion `success` (senast uppdaterad 17:16:14 UTC; tre check runs rapporterades). Detta verifierar check suite-statusen, men ersätter inte det separata live A/B-testet.
- Första manuella körningen #672 avvisades av workflow-valideringen eftersom `administration: read` inte är giltig i `GITHUB_TOKEN`-permissions. PR #902 tog bort permissionen och lade till `REGIONAL_HISTORY_RULESET_TOKEN`; PR #903 korrigerade båda ruleset-API-anropen till `RULESET_READ_TOKEN`. Secret har därefter lagts till. Rulesetet är verifierat korrekt via GitHub API (ID `28587593`).
- **Live A/B-persistens:** körning A #674 (run ID `46934975387`) avslutades success och skapade historikbranchens första commit `bf99d78a751d02b8164f0568caf9ecf92221a661`. A:s snapshotfiler är `20261202T175537Z.json` och `completed_20261202T175554Z.geojson.gz`.
- Körning B #676 (run ID `46947095949`) avslutades success. Alla 13 steg passerade, inklusive restore, monitor, notification history, persist och PR-uppdatering. Historikbranchens commit efter B är `bab4b03d50a6d5fde44a43dafdd9eecd9247a1e0`; trädet har 392 planerade JSON-snapshots och 391 completed gzip-arkiv. Readback verifierade att A:s filer och B:s två körningsobjekt finns kvar: `20261202T184844Z.json`, `completed_20261202T184900Z.geojson.gz`, `20261202T192614Z.json` och `completed_20261202T192631Z.geojson.gz`.
- Körning #676 rekonstruerade notification history före och efter monitor. Loggen rapporterade `successful_snapshots=392`, `known_notifications=457`, `currently_observed=164`, `scope_changed=89`, `not_returned=204`, `record_changed_events=0`; frånvaro har fortsatt inte tolkats som borttagning/avverkning.
- Körning #676 uppdaterade snapshot-PR till #910 (`automation/regional-forest-change-monitoring-snapshot`), som verifierats öppen. Därmed låg samma PR öppen under hela A/B-körningen #674 → #676; PR #908 hade mergats före B.
- Körning #677 (run ID `46955103062`), utlöst av merge av PM-033 PR #912, är en separat push-utlöst monitor-körning. Vid senaste kontroll var den fortfarande pågående i `Restore cumulative regional snapshot history`; den ska följas upp separat.
- Issue #893 är fortsatt öppen. Merge av implementationen är inte samma sak som verifierad drift: CI, ruleset, skapad historikbranch, readback och A/B-körning återstår.

**Nästa konkreta steg:** låt push-utlöst körning #677 slutföras och verifiera att den inte påverkar historik eller stänger PR #910. Därefter verifiera uttryckligen completed-delta-rekonstruktionen och notification-history-register från historikbranchen. Behåll PR #910 öppen tills alla kontroller är klara. Issue #893 ska förbli öppen tills #677 och dessa readback-kontroller är dokumenterade.


## 2026-12-02 – PM-033: read-only national ObjectID probe merged

- PR [#912](https://github.com/dahlinrobert-lgtm/Skog/pull/912) mergades 2026-12-02 19:42:53 UTC i merge commit `431681591639b6e56be359512e42ee7a375ebb4b`.
- Lägger till `scripts/probe_skogsstyrelsen_national_ids.py`, tester och manuell workflow `.github/workflows/skogsstyrelsen-national-id-probe.yml`.
- Proben inventerar ObjectID separat för utförda avverkningar och Samråd punkt-, linje- och polygonlager via `returnIdsOnly=true`, `returnGeometry=false`. Rapporten innehåller antal, unika/dubbla ID, min/max och hash av sorterade ID; inga råa ID-listor, geometrier eller feature-payloads sparas.
- Fail-closed/partial gäller vid källfel, saknade ID, dubbletter eller transfer-limit. Saknat lagerresultat är okänt/failed, aldrig en tom inventering.
- Ursprunglig PR-testkörning #721 misslyckades på felaktig testfixtur: ArcGIS-felet låg på `samrad_points`, medan testet förväntade `samrad_lines`. Fixturen rättades i commit `d08fd80471da52e660bf787bdba9e8a65dc7a278`.
- Efter rättningen passerade PR-probe-workflow [run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46953091951), inklusive steget `Run unit tests`. Fulla repo-testsviten passerade också i [Snapshot storage tests #722](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46953091956).
- Historisk notering vid merge av PR #912: workflow #2 var en PR-körning där liveinventering och artifact-upload var `skipped`. Den första liveinventeringen genomfördes därefter i run #3; se nedanstående resultat.

**Nästa konkreta steg:** genomför en avgränsad, read-only batchhämtning för utförda avverkningar mot den verifierade ID-inventeringen från run #3. Kontrollera begärt kontra returnerat ID-set per batch, och fail-closed vid saknade/extra ID, transfer-limit, timeout eller ofullständigt svar. Bevara resultatet som diagnostik/pilot tills geometri, attribut, täckning och återupptagning har verifierats. Samrådslager hanteras separat. Ingen schemaläggning eller kundvisning.


## 2026-12-02 – PM-033: första nationella ObjectID-inventeringen genomförd

- Manuell workflow [run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46956578670) kördes på main-commit `96c07a72c46fcf7073f281844cdc722214eb992e` och avslutades `success`. Probe-jobbet passerade; liveinventering och artifact-upload kördes.
- Diagnostikartefakt: `skogsstyrelsen-national-id-probe-46956578670`, artifact ID `15647116659`, 988 byte komprimerat, SHA-256 `a3295e446cf28754417629cec0e7d37e8bb682a854b50e1ba93f1161c7be5678`. JSON `captured_at=2026-12-02T19:51:56.478620Z`, `status=complete`, `failures={}`.
- Utförda avverkningar: 1 385 484 ID, 1 385 484 unika, 0 dubbletter; min 1 294 763, max 6 134 410; sorted-ID SHA-256 `8623c6c1e507a79ceabfd869d411deadccc9c582ccd26501cb7ad4f011581db5`.
- Samråd punkt: 89 ID, 89 unika, 0 dubbletter; min 25, max 523; SHA-256 `737f623f68a4838bd23d435cdf6eb9cb75bfb6798c9a92a18b7636cb66072f0c`.
- Samråd linje: 17 626 ID, 17 626 unika, 0 dubbletter; min 56, max 78 443; SHA-256 `06a11a6d0dc498bbf5a7a57dd6e81d92f81610551c9fe6fa9a6cfd88d32efb5e`.
- Samråd polygon: 5 899 ID, 5 899 unika, 0 dubbletter; min 34, max 28 319; SHA-256 `2592a6940008209c6e7fa75462b7cc5cd1d1e30f8bd5ea8b5a5aa19ac20ed5b8`.
- Totalt 1 409 098 unika ObjectID över de fyra lagerfrågorna. Lager har separata ObjectID-rymder; totalsumman ska därför inte betraktas som unika objekt över tjänsterna.
- Rapporten innehåller endast aggregerad inventeringsdiagnostik och hash, inte råa ID-listor, geometrier eller feature-payloads. Inga snapshots, manifest, historikhändelser eller kundlarm skrevs.

**Tolkning och begränsning:** Detta verifierar att ArcGIS returnerade en komplett ObjectID-inventering enligt probeanropen den 2026-12-02. Det bevisar inte att geometrier eller alla attribut kan hämtas i batch, att resultatet är en historisk serie eller att kommersiella villkor/kundvisning är godkända.

**Nästa konkreta steg:** bygg en separat read-only batchhämtning för utförda avverkningar med ID-uppdelning och explicit reconciliation mot exakt denna inventering. För varje batch ska returnerade ID jämföras mot begärda ID och eventuella saknade/extra ID redovisas; transfer-limit, timeout eller ofullständigt svar ska ge `partial/failed`, aldrig tomt lager eller publicerbar snapshot. Prova först begränsad pilotbatch och kontrollera att faktisk payload/geometry går att hämta innan nationell hämtning övervägs. Samrådslager ska behandlas separat med sina egna ID-listor/rymder och relationer mellan punkt/linje/polygon får inte antas.


## 2026-12-02 – PM-033: lagringsdesign för nationella utförda avverkningar

- Ny design i [COMPLETED_HARVEST_NATIONAL_STORAGE_DESIGN.md](COMPLETED_HARVEST_NATIONAL_STORAGE_DESIGN.md) beskriver run-scoped staging, fingerprint-bundna checkpoints, stabil partitionering, full-/delta-historik, hashad manifestkedja och atomisk latest-publicering.
- Designen återanvänder principer från `completed_snapshot_store.py` och nationella planned-harvest-manifestet, men lämnar Gräsmyr-piloten orörd. Content-addressed blobbar och automatisk garbage collection skjuts upp tills benchmark visar behov.
- GitHub ska behålla kod och små manifest; stora råa nationella payloads ska inte växa i Git-historiken. Azure Blob är mål för stora råarkiv först efter separat verifiering av historisk lagringsrätt, container, least-privilege-identitet/RBAC och restore.
- Verifierad evidens är fortfarande endast 1 000 av 1 385 484 completed-harvest-objekt i två identiska batchprobe-pass. Full nationell payloadstorlek, ändringsgrad och kostnad är inte uppmätta. Ingen nationell import, publicering, schemaläggning eller kundvisning aktiveras.
- **Nästa konkreta steg:** implementera en isolerad read-only benchmark/staging-prototyp med run-ID, fingerprint-bundna checkpoints, stegvis filskrivning, ID-reconciliation och byte/hash-rapport. Ingen koppling till produktionsarkiv eller latest.


## 2026-12-04 – Lantmäteriet: nationell importdesign dokumenterad (PR under arbete)

- Senaste main lästes före arbetet: AI_HANDOVER, SOURCE_STATUS och DATA_OVERVIEW. Main HEAD vid start var `2b2d8d08f19e65cb0fd2a3e38532da7881aaa426`.
- Nationell inventering från användarens lokala körning visar 290/290 kommunpaket, 2 030 lagerrader (sju lager per kommun), enhetligt schema och EPSG:3006 för sex spatiala lager. ZIP CRC-/GeoPackage-läsbarhetskontroll var 290/290 godkänd. Strukturell inventering innebär inte full geometri-/topologikvalitet.
- Ny designfil i branch `docs/lantmateriet-national-import-design`: `docs/LANTMATERIET_FASTIGHETSINDELNING_IMPORT_DESIGN.md`.
- Designen föreslår ändringsstyrd kommunvis uppdatering baserad på STAC-metadata, hel validering av kommunpaket och atomisk publicering. 10-procentsrotation av registerenheter avråds eftersom källans verifierade leveransgranularitet är en GeoPackage per kommun och rotation riskerar att missa ändringar.
- Registerenhetsreferens används som stabil källnyckel när den finns; objektidentitet bevaras som källidentitet. Polygoner, punkter, linjer, samfälligheter och outredda områden hålls semantiskt åtskilda.
- Ingen produktionskod, Azure/Supabase-resurs, schemaläggning, verklig import eller kundpublicering har aktiverats. Permanent rådatahistorik och retention är fortsatt separat rättighets-/GDPR-grind.
- **Nästa steg:** skapa schemafixtures från Luleå (2580) och Boden (2582), implementera read-only validator och syntetiska tester för kommunvis atomisk publicering. Genomför pilot utan Azure-write.

## 2026-12-04 – Lantmäteriet: syntetisk nationell release-modell under utveckling

- Ny separat referensimplementation i PR-branch: `scripts/lantmateriet_national_release.py` med tester i `tests/test_lantmateriet_national_release.py`.
- Modellen bygger en immutable nationell manifestversion från aktiva, kompletta kommunmanifest. Den kräver en explicit förväntad kommunlista och SHA-256 för källinventeringen; 290 är inte hårdkodat.
- Manifestet binder samman kommunversioner, källhashar, schema-/lagerantal, hash av kommunkodslistan och inventeringshash. Saknad kommun, partiell kommunversion eller release-ID-konflikt stoppar.
- Nationell active-pekare byts sist; tidigare nationell release ska bevaras vid fel. Kommunernas aktiva pekare ändras inte.
- Nio syntetiska tester passerar lokalt för komplett release, saknad kommun, dubblett/ogiltig kod, partial, idempotens, konflikt, pekarfel och oberoende kommunpekare.
- Begränsning: lokal filesystem-referensmodell, metadata-only; ingen payload, Azure/Supabase, distribuerad samtidighet eller retention. CI-verifiering på PR återstår.
- Exakt main-validator och kommunvis metadata-torrkörning har verifierats för pilot 2580/2582; se statusnotisen ovanför #955 i denna fil.
- PR #957 innehåller separat nationell logisk datamodell och är fortfarande en egen öppen dokumentations-PR. Den ska granskas/mergas separat från denna implementation.


## 2026-12-04 – Lantmäteriet: exakt pilotvalidering och nationell release-prototyp

- Exakt main-validator och schemafixture har verifierats byte-identiskt och körts read-only mot Luleå 2580 och Boden 2582. Båda gav `complete`, sju lager, SQLite integrity `ok`, 208 930 respektive 113 839 lagerposter och kompletta outrett-relationer (713/713 respektive 501/501).
- Exakt main-version av kommunvis metadata-publiceringsmodell har torrkörts i isolerad tempkatalog. Båda manifesten lästes tillbaka; partial avvisades; syntetiskt fel vid active-pekarskrivning bevarade föregående aktiva version. Ingen payload lagrades.
- Validatorn rapporterar `geometry_validity_checked=false`; denna körning verifierar inte geometri-validitet/topologi.
- PR #958 lägger till en separat metadata-only nationell release-referensmodell. Nio syntetiska tester passerar lokalt mot exakt PR-kod. Modellen kräver förväntad kommunlista och inventeringshash, och byter nationell active-pekare sist.
- PR #957 innehåller den nationella logiska datamodellen. Båda PR:erna är separata och öppna; ingen av dem är mergad i detta statusögonblick.
- Nästa steg: invänta PR-CI/granskning, därefter koppla den förväntade kommunlistan till en verifierad nationell STAC-inventering och utöka pilotanalysen med nationella identitets-/relationskontroller. Ingen import, Azure-write, Supabase-publicering, retention, schemaläggning eller kundvisning.


## 2026-12-04 – Lantmäteriet: 290-kommuners nationella releasegrind provad

- Den uppladdade nationella lagerinventeringen `gpkg_layer_inventory.csv` lästes: 2 030 lagerrader, 290 unika kommunkoder och exakt sju lager per kommun.
- Inventeringsfilens SHA-256 är `6648820c7463d194ace63f9a4d15ad2d836d83f1a2e464f6854d3ff886b9000e`. Kommunkodslistan har 290 unika fyrsiffriga koder.
- Den syntetiska nationella release-modellen provades mot hela denna förväntade 290-kodslista med endast godkända pilotmanifest för 2580 och 2582. Den stoppade fail-closed vid första saknade kommunversion (0114); ingen aktiv nationell release skapades.
- Detta är ett positivt säkerhetstest av spärren, inte en nationell publicering. 288 kommunversioner saknas fortfarande i den isolerade testuppsättningen.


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


## 2026-12-05 – Lantmäteriet: 21-pakets cross-package-identitetsaudit reproducerad från main

- Användarens Windows-körning av `run_lantmateriet_21_crosspackage_main_fixed.ps1` avslutades `complete` i read-only-läge. Metadatarapporten anger repository `main`, commit `284278c4031ff96e6755450ec509d46d7f5b5e68`, Python 3.12.10, Shapely 2.2.0 och NumPy 2.3.5.
- Samtliga fem kontrollerade Git blob-SHA-värden matchade main: `requirements-lantmateriet-qa.txt` 0a58d5231e7c98c968823555ba39f3b98c2247fd; `scripts/audit_lantmateriet_fastighetsindelning_geometry.py` 30bebf37165ebe734118141cb1796cd4ff57dff8; `scripts/validate_lantmateriet_fastighetsindelning_gpkg.py` 673488a1cc2ad0e8804444abf5bb25f28de11492; `scripts/audit_lantmateriet_cross_package.py` ddedb62e8650438af1121799dc7a56092528abc1; `data/lantmateriet/fastighetsindelning_schema_v1.json` 84493dd2fa2054d99127de858975b0c6719b4aea.
- 21/21 ZIP-paket matchade download_manifest avseende storlek och SHA-256. Körningen rapporterar `source_features_modified=false`, `deduplication_performed=false` och `import_or_publication_performed=false`.
- Cross-package-resultat: `granspunkt` 512 delade identiteter och 514 paketparjämförelser, samtliga `equal_geometry_intersects`; `registerenhetsomradesgrans` 2 419 delade identiteter/jämförelser, samtliga exakt lika geometrier; `traktyta` 30 delade identiteter/jämförelser, samtliga `different_geometry_disjoint`. Inga delade identiteter rapporterades i `registerenhetsomradeslinje`, `registerenhetsomradespunkt` eller `registerenhetsomradesyta`.
- En identitet som förekommer i tre paket ger tre parjämförelser; därför är 512 identiteter och 514 jämförelser i `granspunkt` förenliga. Identitetsdelning är endast diagnostik. Alla paketobservationer och all proveniens ska bevaras; identitet ensam får inte användas för deduplicering eller sammanslagning.
- Tidigare lokal körning med Shapely 2.1.2 och icke-byte-identiska hjälpskript är nu ersatt som reproducerbar evidens av denna körning mot exakt main och angivna beroenden. Den tidigare körningen kan fortsatt betraktas som utforskande analys.
- **Nästa steg:** genomför en utökad, read-only identitets-/geometrikontroll på ett separat större och stratifierat paketurval. Behåll källpaket och samtliga observationer. Utred gränssemantiken för delade identiteter och olika geometrier innan någon datamodell eller dedupliceringsregel föreslås. Ingen nationell import, Azure-write, gallring, kundpublicering eller schemaläggning är godkänd av denna audit.


## 2026-12-05 – Lantmäteriet: stratifierat urval om 50 kommunpaket

- Ny urvalsbranch: `data/lantmateriet-50-package-stratified-sample-2026-12-05`.
- Manifest: `data/lantmateriet/lantmateriet_50_package_stratified_sample_v1.csv`; dokumentation: `docs/LANTMATERIET_50_PACKAGE_STRATIFIED_SAMPLE_2026-12-05.md`.
- Urvalet behåller de 21 tidigare granskade paketen och lägger till 29 deterministiskt valda kommuner. Det täcker 21 tvåsiffriga kommunkodsprefix och 24 rotationsgrupper.
- Urvalsregel: en medianstor kommun per kvarvarande kodprefix samt åtta storleksextremer från de åtta prefix med flest kvarvarande kommuner. ZIP-storlek är endast proxy; kodprefix är regional spridningsproxy, inte bevis på grannskap.
- Inget verifierat nationellt grannskapsunderlag användes. De tidigare 21 behåller dokumenterade grannskaps-/identitetsfall; nya kommuner ska inte beskrivas som grannar.
- Manifestet är planeringsunderlag. ZIP SHA/status ska stämmas av mot aktuellt download_manifest innan read-only-audit. Ingen nedladdning, import, Azure-write, gallring, publicering eller schemaläggning.
- Nästa steg: verifiera 50 paket mot aktuellt download_manifest och tillgängliga originalfiler; kör därefter read-only cross-package-audit med exakt main-kod och QA-beroenden.


## 2026-12-05 – Lantmäteriet: read-only attributsemantisk audit under utveckling

- Separat branch `feat/lantmateriet-attribute-semantics-audit` tillför `scripts/audit_lantmateriet_attribute_semantics.py`, syntetiska tester och kördokumentation.
- Skriptet inventerar `registerenhetsreferens`, `objektidentitet`, exakt `etikett` och separata komponentfält i yta-, punkt- och linjelagren. Det använder endast Python-standardbiblioteket, öppnar GeoPackage SQLite read-only och läser inte geometrier.
- Rapporten särredovisar flera features/objekttyper/etiketter/komponentsignaturer per referens och referenser/identiteter som återkommer mellan lager. Den slår inte ihop, normaliserar eller tolkar källvärden som juridiska identiteter.
- **Databegränsning:** OneDrive-listningen identifierade `fastighetsindelning_kn2580.zip` i `Skogskoll/lantmateriet/validation-sample` (28 033 470 byte), men innehållshämtningen returnerade `403 Database Is Read Only`. Ingen ny analys av Luleås GeoPackage har därför körts. Ingen statistik från den tidigare semantiska QA:n har räknats om eller påstås verifierad med detta skript.
- **Nästa steg:** verifiera syntetiska tester/CI för PR:n; när OneDrive-filen går att läsa, kör skriptet mot exakt KN2580 GeoPackage och kontrollera rapporten innan sökregler fastställs. Behåll 2026.12-dokumentationens och rättighetsgrindens begränsningar.


## 2026-12-05 – Lantmäteriet: KN2580 attributsemantik read-only verifierad

- OneDrive-innehållshämtningen fungerade via Microsoft Graph item `/content` trots att den tidigare browser-URL-vägen gav 403. KN2580 ZIP hämtades read-only från `Skogskoll/lantmateriet/validation-sample`.
- ZIP-integritet verifierad mot `download_manifest.csv`: 28 033 470 byte och SHA-256 `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`, exakt match.
- Read-only-attributaudit: 34 599 ytor, 393 punkter, 810 linjer; 26 405 unika registerreferenser över lagren; 267 referenser återkommer i flera lager; 0 objektidentiteter återkommer mellan lager.
- 2 409 ytreferenser har flera polygonfeatures. 101 registerreferenser har flera objekttyper över lagren. Ingen automatisk sammanslagning/deduplicering.
- Kombinationen `kommunkod/trakt/block/enhet` gav 26 405 distinkta nyckelkombinationer för 26 405 referenser i KN2580, utan kollision. Detta är kommunvis observation, inte nationell unikhetsregel.
- `samjelittera` förekommer på 10 ytrader (A=6, B=4). Etikettmönster har undantag; bland annat en `10:18>22`-etikett med `omradesnummer=2`. Ingen parserregel ska därför låsas ännu.
- 713 polygoner utan registerreferens är samtliga outrett-objekttyper; 713/713 har komplett lokal relation i `outrettomradesinformation`.
- Rapport: `docs/LANTMATERIET_KN2580_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md`. Verktyg och syntetiska tester finns i samma branch.
- **Nästa konkreta steg:** kör samma audit mot de 17 tidigare granskade kommunpaketen; testa om basfältens kandidatunikhet och etikett-/sämjelitteramönster håller utanför KN2580. PR #988 ska inte mergas innan CI för verktyg/tester passerat.


## 2026-12-05 – Lantmäteriet: attributsemantik verifierad i 17 kommunpaket

- 17/17 ZIP-paket verifierades mot `download_manifest.csv` (storlek och SHA-256); varje arkiv innehöll exakt ett GeoPackage.
- Read-only-attributaudit omfattade 309 038 features: 304 095 ytor, 1 704 punkter och 3 239 linjer. 246 344 unika registerreferenser identifierades över urvalet.
- 110 registerreferenser förekommer i flera kommunpaket; behåll samtliga paket-/featureprovenienser. 0 objektidentiteter återkommer i samma lager mellan paketen.
- 246 344 distinkta `kommunkod/trakt/block/enhet`-kombinationer motsvarade 246 344 registerreferenser utan kollision. Ingen referens hade flera basfältssignaturer. Detta är empiriskt urvalsresultat, inte nationell garanti.
- 303 637 exakta `kommunkod/trakt/etikett`-nycklar hade 0 kollisioner mellan olika registerreferenser. En registerreferens kan ha många etiketter/områdesrepresentationer.
- `samjelittera` förekom A=23, B=13, C=4, S=1, K=1. Fyra etiketter hade suffix som inte motsvarade `omradesnummer`; suffix får inte generellt tolkas som områdesnummer.
- 5 266 nullrefererade polygoner var outrett-objekttyper; 5 266 informationsrader hade 0 null, 0 dubbletter och 0 orphan i både objektidentitets- och lokal FID-koppling.
- Batchverktyg tillagt: `scripts/audit_lantmateriet_attribute_semantics_batch.py`, manifestverifierar ZIP och kör per-paketrapport. Rapport: `docs/LANTMATERIET_17_PACKAGE_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md`.
- PR #988 är öppen. Senaste head-commitens GitHub Actions: GeoPackage-testworkflow, generell Python-testsvit och customer-ui-tests passerade. PR ska fortfarande granskas innan merge.
- **Nästa konkreta steg:** bygg en read-only resolverpilot för en fastighet i ett paket: exakt komponentmatchning som kandidatgenerering, alla källrepresentationer/provenienser i resultatet och explicit val vid eventuell tvetydighet. Ingen automatisk deduplicering eller grannrelation i detta steg.


## 2026-12-05 – Lantmäteriet: attributsemantik PR #988 mergad

- PR #988 (`feat/lantmateriet: add read-only attribute semantics audit`) är mergad till `main` 2026-12-05 22:30:31 UTC. Merge commit: `95a8ed1a7a549c0dcb981c20810a2f75f6ac51ab`; PR-head: `87b25157627399a0a2f2856ace77f192971afd96`.
- PR omfattade 11 filer: read-only audit för enskilt paket och manifestverifierad batch, syntetiska tester, CI-filter, KN2580-rapport, 17-paketsrapport, query model och dokumentation.
- PR-headens GitHub checks verifierades: samtliga sex check runs är `completed/success` (tre test-jobb och tre customer-ui-tests över de två PR-head-körningarna). Post-merge main-workflows var fortfarande `in_progress` vid senaste kontroll; följ upp dem separat.
- KN2580 ZIP och 17 kommunpaket är manifestverifierade enligt respektive rapport. 17-paketsresultat: 309 038 features, 246 344 registerreferenser, 0 kollisioner för `kommunkod/trakt/block/enhet` i urvalet, 110 referenser i flera paket. Se `docs/LANTMATERIET_17_PACKAGE_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md`.
- Resultaten är empiriska för urvalet, inte nationell garanti. Fullständig officiell beteckningsgrammatik återstår. Bevara samtliga paket-/featureprovenienser; ingen automatisk deduplicering eller sammanslagning.
- **Nästa konkreta steg:** implementera en liten read-only resolverpilot för en fastighet i ett paket. Använd `kommunkod/trakt/block/enhet` endast för kandidatgenerering, returnera samtliga kandidater och alla källrepresentationer/provenienser, visa exakta etiketter och objekttyper, och kräv explicit val vid tvetydighet. Testa mot 17-paketsurvalet. Ingen kundpublicering eller kommersiell aktivering före separat rättighetsgranskning.


## 2026-12-05 – Lantmäteriet: read-only fastighetsresolverpilot

- Ny pilotmodul: scripts/resolve_lantmateriet_property.py. Kandidatgenerering använder exakt kommunkod/trakt/block/enhet; enhet måste vara heltal och ingen textnormalisering görs.
- En träffande registerenhetsreferens expanderas till alla kopplade features i de tre representationslagren. Paket, arkiv-SHA-256, lager, FID, objektidentitet, objekttyp och exakta källattribut bevaras. Ingen sammanslagning eller deduplicering.
- Flera referenser ger ambiguous; explicit --select-reference kan ange valt alternativ utan att övriga kandidater tas bort. Flera komponent-signaturer för samma referens förblir tvetydiga. Nullreferensfeatures redovisas separat.
- Batchen verifierar samtliga begärda ZIP-filer mot manifeststorlek/SHA-256, ZIP CRC och exakt ett GeoPackage innan uppslag. Ofullständig paketmängd ger inget partiellt resultat.
- Faktisk read-only-körning mot de 17 paketen från attributsemantikrapporten: 17/17 storlek/SHA-256, 17/17 ZIP CRC och 17/17 exakt ett GeoPackage. 0114/SKÄLBY/1/430 gav en referens och en representation; 0114/ANTUNA/2/1 gav en referens och två separata representationer.
- Sex syntetiska resolvertester passerade lokalt. CI-verifiering i PR återstår.
- Rapport: docs/LANTMATERIET_PROPERTY_RESOLVER_PILOT_2026-12-05.md.
- **Nästa konkreta steg:** granska PR-CI och resolverns resultatkontrakt. Därefter kan en flerfastighets-API-prototyp övervägas. Ingen geometri, grannrelation, import, Azure-write, kundpublicering eller kommersiell aktivering ingår. Rättighetsgrinden kvarstår.


## 2026-12-05 – Lantmäteriet: read-only fastighetsresolver PR #990 mergad

- PR #990 är mergad till main. Merge commit: 4ed067acad9010a2adb9db690b134f9273c97e54. PR-head: a8ace518561f09db2654bffdaca0da0850758934.
- PR-headens tre GitHub Actions-checks verifierades efter avslutad körning: Lantmäteriet GeoPackage validation tests, Snapshot storage tests och Skogskoll customer UI tests är samtliga completed/success.
- Resolvern finns i scripts/resolve_lantmateriet_property.py med sex syntetiska tester i tests/test_resolve_lantmateriet_property.py. Den matchar kommunkod/trakt/block/enhet exakt för kandidatgenerering, expanderar registerenhetsreferens till källrepresentationer och bevarar paket-/arkivhash-/lager-/FID-proveniens. Tvetydighet kräver explicit val; källfeatures dedupliceras eller slås inte samman.
- Read-only-verifiering mot 17 kommunpaket: samtliga klarade manifeststorlek/SHA-256, ZIP CRC och exakt ett GeoPackage. Exempel: 0114/SKÄLBY/1/430 gav en representation; 0114/ANTUNA/2/1 gav två separata representationer.
- PR #990 ändrade sju filer inklusive resolver, tester, CI och dokumentation. Ingen geometri läses, ingen import/Azure-write, grannrelationsberäkning, gallring, kundpublicering eller kommersiell aktivering har skett.
- **Nästa konkreta steg:** granska resolverns resultatkontrakt mot kommande flerfastighetsbehov och designa en read-only API-prototyp som tar en lista av fastighetsbeteckningar, returnerar alla kandidater/representationer och explicit ambiguity status. Separera fortfarande teknisk åtkomst från kommersiell rätt och kundvisning. Ingen nationell resolvergaranti eller beteckningsparser är etablerad.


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

## 2026-12-06 – Lantmäteriet: Azure SDK-kontrakt verifierat och STAC-discovery under utveckling

- PR #1018 är mergad i main 2026-12-06 13:57:30 UTC, merge commit `2b0c12b0ab735448ce4e70302d7cfa4c30baf95c`. Den korrigerade offline-kontraktstesten verifierar Azure Blob SDK:s `ContentSettings` och att `BlobClient.upload_blob` erbjuder `**kwargs` för upload options.
- PR-headens Lantmäteriet GeoPackage validation #67, Snapshot storage #820 och Customer UI #1022 är verifierade completed/success. Detta är offline SDK/API-verifiering, inte en verklig Azure Storage-skrivning.
- Nästa tekniska steg är en read-only STAC-discoveryadapter som identifierar exakt en collection via explicit titel, följer samtliga pagination-länkar och bevarar item-/assetmetadata. Den ska inte härleda kommunkod, välja ZIP-asset automatiskt, ladda ned data eller skriva till lagring innan faktisk 2026.12-collection och assetsemantik verifierats med behörig åtkomst.
- Ingen Azure-container, roll, RBAC, OIDC, GitHub secret, schemaläggning eller kundvisning ändras. Containern `lantmateriet-fastighetsdata` är fortfarande inte skapad.


## 2026-12-06 – Lantmäteriet: read-only STAC-discovery mergad och CI-verifierad

- PR #1019 är mergad i main 2026-12-06 14:11:07 UTC, merge commit `fd070f5262833afc5022df40dcfdf539cdf6bbd5`.
- Post-merge-workflows: Lantmäteriet GeoPackage validation #75, Snapshot storage #828 och Customer UI #1030 passerade. Lantmäteriets QA körde 78 tester, inklusive de åtta nya STAC-discoverytesten; resultat `Ran 78 tests`, `OK`.
- Discoverymodulen är read-only och tar emot en injicerad JSON-requester. Den är inte ansluten till autentiseringsuppgifter eller produktionskatalogen och har inte körts mot Fastighetsindelning Nedladdning 2026.12.
- Nästa steg är att etablera en explicit, säker HTTP Basic-auth-klient för behörig STAC-åtkomst och köra discovery mot den faktiska 2026.12-collectionen. Historisk pilot visar HTTP Basic för andra Lantmäteriet-produkter, men det måste verifieras att samma autentiseringsmetod och kontobehörighet gäller för just Fastighetsindelning Nedladdning.
- Därefter verifieras collection-ID, item-ID/kommunnyckel, ZIP-asset, storlek och checksumma mot 290-kommunbaslinjen. Ingen kommunmappning eller assetselektion får antas innan detta är verifierat.
- Ingen Azure-container, roll, RBAC/OIDC, GitHub secret, schemaläggning eller kundpublicering ändrades. Containern `lantmateriet-fastighetsdata` är fortfarande inte skapad.


## 2026-12-06 – Lantmäteriet: HTTP Basic-auth smoke test mergat

- PR #1021 är mergad i main 2026-12-06 14:20:55 UTC, merge commit `203cfa08a1cdb02333b48508658121150215fe9f`.
- PR-kontrollerna på slutlig PR-head `c29ccab76ad48ad50dafbb4944558456de47ff66` passerade: Snapshot storage tests och Lantmäteriet GeoPackage validation tests. Den tidigare PR-attempten före korrigering av Basic-auth-headern hade ett misslyckat Snapshot storage-test; den korrigerade slutliga headen är grön.
- Ny klient `scripts/lantmateriet_stac_auth_smoke.py` läser `LANTMATERIET_USERNAME` och `LANTMATERIET_PASSWORD` från miljövariabler, skickar HTTP Basic-auth och skriver inte ut credentials. Den begränsar anrop och redirects till HTTPS på samma origin, med timeout och svarsstorleksgräns.
- Manuellt workflow `.github/workflows/lantmateriet-stac-readonly-smoke.yml` använder endast `workflow_dispatch` och GitHub Secrets. Det läser STAC-katalogroten samt fullständig paginerad collectionmetadata och kräver exakt en collection med titeln `Fastighetsindelning Nedladdning, vektor`.
- Scope är strikt metadata-read-only: inga STAC items/assets hämtas, inga ZIP-filer laddas ned och ingen Azure-anslutning eller skrivning sker.
- **Post-merge CI är ännu pågående vid dokumentationstillfället:** Lantmäteriet GeoPackage validation run 47660305601, Snapshot storage run 47660305688 och Regional forest-change monitoring run 47660305699. PR-head-kontrollerna ovan är däremot gröna.
- **Nästa steg:** starta manuellt workflowet `Lantmäteriet STAC authenticated read-only smoke test` via GitHub Actions och granska utfallet. Bekräfta att autentiserad läsning av catalog + collections fungerar och att exakt en målcollection hittas. Om det misslyckas, diagnostisera statuskod/åtkomst utan att exponera secrets. Därefter körs den befintliga read-only discovery-adaptern mot den faktiska collectionen för att inventera items/assets.
- Ingen item-/assetmetadata från den behöriga collectionen är ännu liveverifierad. Ingen ZIP-nedladdning, Azure-write, containerprovisionering, RBAC/OIDC-ändring eller kundpublicering har skett. Containern `lantmateriet-fastighetsdata` är fortfarande inte skapad.


## 2026-12-06 – Lantmäteriet: utfall av första autentiserade STAC-smoketestet

- PR #1022 (dokumentationsuppdatering efter #1021) är enligt användarens bekräftelse mergad. GitHub main har kontrollerats efter merge.
- Manuellt workflow `Lantmäteriet STAC authenticated read-only smoke test`, run [#47660985842](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47660985842), avslutades failure på main-commit `253c31b8968503824638d85a34cce4fe08b710a9`.
- Jobbloggen visar att secrets injicerades (maskerade), checkout lyckades och Python-klienten genomförde catalog-/collectionläsningen. Inget 401/403- eller nätverksfel rapporterades. Exakt fel var `Expected exactly one collection titled 'Fastighetsindelning Nedladdning, vektor'; found 0`.
- Detta betyder att autentiserad katalog-/collectionläsning lyckades så långt att klienten kunde enumerera collections, men att exakt titelmatchning inte hittade någon träff. Det fastställer inte orsaken: fel titel/ID, annat produktutbud i katalogen, eller produkt-/kontoåtkomst behöver skiljas åt.
- Nästa steg är en read-only diagnostikkörning som visar pagineringsantal och en begränsad lista med collection-ID/title, utan att läsa items/assets eller skriva till någon lagring. Matcha sedan mot Geotorgets beviljade produkt och bekräfta rätt collection/behörighet innan full discovery.
- Ingen ZIP-nedladdning, Azure-write, containerprovisionering, RBAC/OIDC-ändring eller kundpublicering har skett. Containern `lantmateriet-fastighetsdata` är fortfarande inte skapad.


## 2026-12-06 – Lantmäteriet STAC: säker collection-diagnostik mergad

- PR #1024 är mergad 2026-12-06 14:33:24 UTC, merge commit `8649f7564c2d0e9abc1db1cc3426282f82d75078`.
- Smoke-klienten `scripts/lantmateriet_stac_auth_smoke.py` skriver nu, när exakt målcollection saknas, ut collection-sidantal, totalt antal collections och högst 100 rader med enbart `id` och `title`. Varje textfält trunkeras till 200 tecken.
- Länkar, beskrivningar, licensmetadata, item-/assetmetadata och credentials skrivs inte ut. Exakt titelmatchning kvarstår och smoke-testet ska fortsätta fallera om den inte hittar exakt en träff.
- Nya tester täcker fältbegränsning, maxantal rader och textlängd. Lantmäteriets QA-workflow har uppdaterats så att ändringar i smoke-klienten och dess testfil triggar PR- och main-push-testning.
- Post-merge CI är pågående vid dokumentationstillfället: Lantmäteriet GeoPackage validation run 47661549515, Snapshot storage run 47661549500 och Regional forest-change monitoring run 47661549484.
- **Nästa steg:** kör manuellt workflowet `Lantmäteriet STAC authenticated read-only smoke test` på main igen. Granska endast collection-ID/title och sid-/totalantal. Identifiera målcollection mot Geotorgets beviljade Fastighetsindelning Nedladdning 2026.12. Kör inte item discovery innan målcollection och åtkomst är styrkta.
- Workflowet är fortsatt metadata-read-only. Inga items/assets, ZIP-filer eller nedladdningslänkar hämtas; ingen Azure-anslutning eller skrivning sker. Containern `lantmateriet-fastighetsdata` är inte skapad.


## 2026-12-06 – Lantmäteriet: autentiserad read-only item-inventering (PR #1027 pågår)

- Efter lyckat smoke-test #47662148903 på main-commit `f4f364c60d98391ed972f5e53a39831f34d27a9d` är autentiserad katalog-/collectionmetadata verifierad för collection-ID `fastighetsindelning`, titel `Fastighetsindelning`.
- PR #1027 lägger till explicit collection-ID-val i `scripts/lantmateriet_stac_discovery.py`, en autentiserad read-only runner `scripts/lantmateriet_stac_item_inventory.py` och manuellt workflow `.github/workflows/lantmateriet-stac-readonly-item-inventory.yml`.
- Inventeringen följer full item-pagination, failar stängt vid tomt resultat, dubbletter, felaktig collection eller osäkra länkar. Assetmetadata redovisas utan href; ingen asset-URL hämtas.
- PR #1027 är öppen. CI-resultat ska verifieras innan merge. Ingen live item-inventering har ännu körts.
- Efter merge: kör workflowet manuellt och granska item-ID, pagination, assettyp/storlek/checksumma. Fastställ kommunkodsmappning från verkliga metadata och jämför därefter mot 290-kommunbaslinjen. Ofullständig körning eller avvikelse får inte tolkas som borttagning.
- Inga GeoPackage-filer laddas ned; ingen Azure-write, containerprovisionering, kundpublicering eller rättighetsändring ingår.

## 2026-12-06 – Lantmäteriet item inventory: korrigering av module entrypoint

- Första manuella körningen av `lantmateriet-stac-readonly-item-inventory.yml` (run [47672221850](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47672221850)) misslyckades innan något HTTP-anrop gjordes: `ModuleNotFoundError: No module named 'scripts'`.
- Orsaken var att workflowet startade filen som ett direkt script trots import från `scripts.lantmateriet_stac_discovery`. Korrigerings-PR använder modulstart `python -m scripts.lantmateriet_stac_item_inventory`, lägger till entrypointtest och inkluderar testet i GeoPackage QA-workflowets push-paths/testsvit.
- Autentiseringsuppgifterna fanns i Actions-miljön (maskerade); denna körning bevisar varken godkänd eller nekad Lantmäteriet-åtkomst eftersom den stannade före första request.
- Ingen itemmetadata lästes, inga assetnedladdningar och inga Azure-skrivningar utfördes. Efter merge krävs en ny manuell körning innan item-/kommuninventering kan bedömas.


## 2026-12-06 – Lantmäteriet STAC: komplett iteminventering och kommunmängd verifierad

- Manuell workflowkörning #2 [47672729812](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47672729812) på main-commit `58d8a25b500716642a37b764fcf848ee847bfc35` slutfördes med success. Autentiserad read-only pagination gav 1 collection-sida, 29 item-sidor och 290 items i collection `fastighetsindelning`.
- Loggutdraget jämfördes read-only mot `data-platform/reference/municipality_codes_scb_2026.csv` (SCB 2026, 290 koder; fil-SHA `964256dc19025a37d9a1fcbd69218f1039a9e0c1`). Resultat: 290/290 distinkta fyrsiffriga item-ID:n, noll dubbletter, noll ogiltiga ID:n, noll saknade och noll okända kommunkoder. Matchningen avser item-ID, inte asset-titel.
- Samtliga 290 items redovisade exakt en asset med key `data` och role `data`. Alla 290 hade filstorlek. Summerad metadatafilstorlek: 4 077 655 370 byte (cirka 3,80 GiB). Detta är summerad STAC-metadata, inte verifierad nedladdad mängd eller lagringskostnad.
- Runnen laddade inte ned assets och skrev inte till Azure. Den visar teknisk item-/assetmetadataåtkomst och kommunnyckelmatchning; den fastställer inte rätt att ladda ned, lagra, bearbeta vidare eller visa data för kunder.
- PR för återanvändbar SCB-täckningsaudit lägger till strikt fyrsiffrig kodläsning, mängdjämförelse, dubblett-/saknad-/okänd-/ogiltigrapportering samt assetantal och summerad känd filstorlek. Audit ska vara read-only och tom/ofullständig inventering får inte bli bevis på bortfall.
- **Nästa steg:** granska och mergea PR:n; kör därefter det manuella item-inventory-workflowet igen så att kommunmängdsrapporten kommer direkt från samma körning och verifiera CI. Separat rättighetsgrind kvarstår innan någon ZIP-nedladdning eller kundvisning.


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


## 2026-12-06 – Skogskoll: aktuell kommungeografi som standard även för historik

- Beslut: senaste tillgängliga officiella kommunindelning ska vara standardgeografi för operativ bevakning och historisk avverkningsstatistik. Vid nuläget är referensåret 2026.
- Syftet är att visa historik i den kommunindelning som skogsägare, företag och andra användare möter i dag samt att göra tidsserier jämförbara utan att kommunreformer skapar skenbara trendbrott.
- Historisk kommungeografi ska finnas kvar som ett uttryckligt alternativ för analyser där dåtidens administrativa indelning är själva frågan (t.ex. historisk myndighets-/kommunanalys).
- Avverkningspolygoner, källposter och historik får aldrig skrivas om för att passa dagens kommunindelning. Kommunvis statistik härleds genom spatial överlagring mot vald, versionshanterad kommungeometri. Spara geometri-/referensversion och analysens metodmetadata.
- SCB:s originalgeometrier ska bevaras oförändrade. 2026 års geometri är den avsedda operativa referensen, men dess användning är fortfarande villkorad av separat hantering av Leksands topologiska avvikelse och verifiering av rättigheter/produktvillkor för det specifika MapServer-lagret.
- Historiska Kommun_All-attribut har inventerats read-only: 22 216 features, 52 förekommande årtal mellan 1952 och 2026, 1 147 unika kommunkoder och 1 536 unika namn. En identisk dubblettpost för kommunkod 1460/Bengtsfors kommun år 1998 observerades. Detta attributresultat verifierar inte historiska geometrier eller fullständighet för varje kalenderår.

## Nästa steg – Sentinel-inventering mot planerade avverkningsytor

- Utgå från Skogsstyrelsens planerade avverkningsanmälningar som prioriterade analysgeometrier, inte från ett generellt kommunomfattande rasteruttag.
- Först inventera planerade polygoners geometri, identifierare, datum/status, historik och täckning. Välj ett begränsat och versionshanterat urval av polygoner för Sentinel-1 GRD och Sentinel-2 L2A.
- Bygg en separat read-only STAC-inventering som frågar scener per polygon och tidsfönster, bevarar full pagination/proveniens och redovisar faktisk geografisk täckning. Scenmetadata och scen-bbox får inte misstas för pixel-/polygonövertäckning.
- Därefter undersök lämpliga rasterassets och möjligheten att hämta/bearbeta endast relevanta utsnitt (AOI), inklusive pixelmaskning, tidsserier och kostnads-/kvotmätning. Ingen rasterhämtning, Azure-write, produktionslarm eller kundvisning ingår innan separat godkännande.
- Sentinel-1/2-signaler ska klassas som osäkra kandidatobservationer; planerad anmälan är prioriteringssignal, inte bevis på utförd avverkning. Första kompletta baslinjen får inte skapa historiska larm och ofullständiga körningar får inte ge falska frånvarobesked.

## 2026-12-06 – Sentinel: händelsebaserad avverkningspilot

- Ny metodbeskrivning på branch docs/sentinel-event-time-series-baseline: docs/SENTINEL_EVENT_TIME_SERIES_PILOT_2026-12-06.md.
- Sentinel-piloten ska använda en separat baslinje före möjlig avverkningsstart och därefter upprepade observationer. +6/+12/+18/+24/+30/+42 dagar är initiala utvärderingspunkter, inte fasta larmdatum; slutlig kadens ska kalibreras från pilotdata.
- Viktig källbegränsning: avverkningsanmälans verifierade fältlista innehåller Inkomdatum, men inget planerat avverkningsdatum. Inkomdatum + 42 dagar är endast en provisorisk tidigaste möjlig startdag; Skogsstyrelsen anger att sexveckorsregeln utgår från komplett anmälan och datumet i myndighetens bekräftelse. Undantag kan förekomma.
- Utförd-avverkning-lagret har bland annat Avvdatum, KallaDatum, Forebild och Efterbild; datumsemantik och matchning måste valideras innan det används som referensfacit.
- Första pilotförslag: cirka fem polygoner ur de 20 topologiskt giltiga testpolygonerna. Först read-only STAC-inventering; ingen rasterhämtning, Azure-write, produktionslarm eller kundvisning.
- Nästa steg: granska/mergea metod-PR:n; verifiera anmälningsdatumets relation till bekräftelsedatum och utförd-lagrets datumsemantik; därefter skapa ett versionsmärkt fempolygoners STAC-inventory-underlag.

## 2026-12-07 – Sentinel: premiumkoncept för åtgärdsbevakning

Ett produktförslag har dokumenterats i `docs/SENTINEL_PREMIUM_ACTION_MONITORING_CONCEPT_2026-12-07.md`: en framtida abonnemangs- och behörighetsstyrd analystjänst för förändringsbevakning av planerade avverkningar, samrådsåtgärder och naturvårdsåtgärder. Konceptet föreslår gemensamma lager för åtgärder, observationer, versionsmärkta analyser och händelser samt premiumfunktioner som polygonbevakning, tidslinje, förändringskartor, förklarbara resultat och notifieringar.

Viktiga gränser: åtgärdsstatus hålls åtskild från satellitobserverad förändring; teknisk åtkomst hålls åtskild från kommersiell bearbetning och kundvisning; källvillkor ska bedömas per källa. Förslaget är inte implementation eller rättighetsgodkännande. Ingen pixelhämtning, Azure-write, betalvägg, kundvisning eller produktionslarm aktiveras av dokumentet.

**Nästa steg:** verifiera PR #1077:s testkörning, slutför därefter read-only inventeringen av Skogsstyrelsens ImageServer-katalog och välj referensområden för metodjämförelsen. Inventera samråds- och naturvårdskällor separat först efter att bildanalysens grund är verifierad.


## 2026-12-07 – Sentinel: live historisk STAC-probe granskad, artifact-fel identifierat

- Manuell workflow-körning [#47882866183](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47882866183) på main-commit `3874e7785d4374a7831f891be44675726252047c` avslutades med success. Både offline-tests och metadata-probe passerade.
- Fem unika råa bildreferenser skickades mot Copernicus STAC L1C/L2A. Alla fem gav HTTP 200 men noll objekt för kombinationen kandidatdatum + kandidat-MGRS-tile. Resultatstatus är unresolved; detta bevisar inte att scenerna saknas. Parserns datum-/tile-tolkning och sökfilter behöver granskas separat.
- Loggen visar att JSON-rapporten skrevs ut, men artifact-steget hittade ingen fil. Orsaken är felaktigt escape-tecken i workflowens artifact-sökväg; `if-no-files-found: warn` dolde felet och körningen blev ändå grön.
- Säkerhetsräknare i rapporten var noll för asset-länkar, asset-GET, quicklooks, rasteranrop och Azure-skrivningar.
- **Nästa steg:** korrigera artifact-sökvägen, gör utebliven rapport till hårt fel, validera rapportens fem poster och nollvärden före uppladdning. Därefter undersöks STAC-queryables och identifierarnas tids-/tile-semantik innan en bredare metadatafråga utformas. Ingen rasterhämtning eller Azure-write.

## 2026-12-07 – Sentinel: separat STAC-queryables-diagnostik på PR-branch

- Aktuell main kontrollerades före arbetet: AI_HANDOVER blob `2e10c2ef457e0c80a7f3d93734b2ed46d7c06d66`, SOURCE_STATUS `f04932b6d6344dcaf84b239a82174e97cb4aa213`, DATA_OVERVIEW `6fe0e13a1d5126d04b4dac3017edc2e6d279f518`.
- Branch `feat/sentinel-stac-queryables-diagnostic` innehåller ett separat manuellt metadataworkflow och en read-only Python-probe. Den gör exakt fem GET-förfrågningar mot fast allowlist: STAC root, L1C collection + queryables och L2A collection + queryables. Redirects följs inte.
- Proben sparar råa JSON-svar per endpoint och en rapport som visar fältförekomst separat per collection, inklusive `s2:mgrs_tile`, `grid:code`, `datetime`, `platform`, `product:type` och `processing:level`.
- Offline-tester täcker endpoint-allowlist, schemaformer, separata collectionfält, fem GET och redirectskydd. Workflow kräver manuell `confirm_metadata_diagnostic=true`, kör offline-tester först och laddar upp run-unikt artifact.
- Säkerhetsgräns: inga item-sökningar, asset-URL:er, quicklooks, raster, pixelåtkomst eller Azure-skrivningar. Inga secrets behövs.
- **Status:** implementation skapad på PR-branch; CI och livekörning återstår. Ingen queryables-JSON har ännu hämtats. De fem historiska referenserna förblir `unresolved`.
- **Nästa steg:** granska och kör offline-PR-tester. Efter merge startas workflowet manuellt med `confirm_metadata_diagnostic=true`; granska artifactens råscheman. Först därefter utformas en separat, begränsad datum-bred item-metadatafråga utifrån faktiskt queryable-fält.


## 2026-12-07 – Sentinel queryables-diagnostik mergad

- PR [#1090](https://github.com/dahlinrobert-lgtm/Skog/pull/1090) är mergad i main. Merge commit: `cd33792d5fb3d7221e98ba2e2d6c54eb22897985`.
- PR-kontroller på head SHA `5e48fa6469b3a0d929715a450596ea60d18213cd`: `offline-tests`, `test` och `customer-ui-tests` passerade. Jobbet `metadata-diagnostic` var korrekt `skipped` eftersom PR-körningen inte var en manuellt bekräftad dispatch.
- Workflowet `.github/workflows/sentinel-stac-queryables-diagnostic.yml` är aktivt i main. Ingen live queryables-hämtning eller artifact har ännu verifierats.
- **Nästa steg:** starta workflowet manuellt med `confirm_metadata_diagnostic=true` och granska run-unikt artifact med de fem råa metadata-JSON-filerna och rapporten. Om workflow-dispatch inte kan göras via tillgänglig integration ska den startas från GitHub Actions UI. Därefter välj endast fält som faktiskt finns i respektive collection-schema för en separat datum-bred item-metadatafråga.
- De fem historiska bildreferenserna förblir `unresolved`; ingen statusuppgradering utan oberoende Item-ID-, acquisition-time- och geospatial verifiering.

## 2026-12-07 – Sentinel: robust queryables-diagnostik efter HTTP 429 (PR under validering)

- Manuell körning [#47888553408](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47888553408) på main-commit `cd33792d5fb3d7221e98ba2e2d6c54eb22897985` misslyckades i `metadata-diagnostic`. Offline-tester passerade. Loggen visar HTTP 429 på L2A queryables-endpointen. Valideringssteget hoppades över och artifact saknades eftersom proben avbröt innan den skrev filer.
- En separat branch `fix/sentinel-queryables-partial-retry` förbättrar proben utan att bredda endpoint-allowlisten: högst två återförsök efter första HTTP 429, respekt för `Retry-After` med 30 sekunders övre gräns och begränsad exponentiell reservfördröjning. Redirects följs inte.
- Varje lyckat endpoint-svar skrivs omedelbart som rå JSON. En statusrapport skrivs efter varje endpoint även vid 429, timeout eller annat HTTP-fel. Insamlingen fortsätter till resterande fasta endpoints och slutstatus blir `partial`; processen returnerar fortfarande felkod 2 om alla fem endpoints inte lyckas.
- Rapporten skiljer mellan fem logiska endpoints och faktiskt antal HTTP-försök. Felmeddelanden är sanerade kategorier (t.ex. `http_429`, `timeout`), inte råa undantag med potentiellt känsliga detaljer.
- Regressionstester tillagda för 429 med Retry-After, övre fördröjningsgräns, uttömda återförsök, timeout, fortsatt insamling och beständig partiell rapport.
- Säkerhetsgränsen är oförändrad: endast fem fasta GET-metadataendpoints; inga item-sökningar, assets, quicklooks, raster, redirects eller Azure-skrivningar.
- **Status:** kod, tester och dokumentationsändringar ligger på PR-branch; CI har ännu inte verifierats. Ingen ny livekörning har startats. De fem historiska bildreferenserna förblir `unresolved`.
- **Nästa steg:** invänta gröna offline-/repo-kontroller på exakt PR-head. Efter merge körs den manuella diagnostiken igen; granska artifact även om körningen blir partiell. Ingen bredare item-fråga innan kompletta queryables-scheman finns.

## 2026-12-07 – Sentinel queryables: robust partiell diagnostik mergad

- PR [#1092](https://github.com/dahlinrobert-lgtm/Skog/pull/1092) är mergad i main. Merge commit: `306447721427656c0186b5de2252f63f393967af`; PR-head: `3d5af5fb0b488426aa18ce8b70eac3c2d15a383b`.
- Kontroller på exakt PR-head: `offline-tests`, `test` och `customer-ui-tests` passerade. `metadata-diagnostic` var korrekt `skipped` eftersom PR-körningen inte var manuell bekräftad dispatch.
- Proben hanterar nu HTTP 429 med högst två återförsök efter första försöket, begränsad `Retry-After` (max 30 sekunder) och begränsad reservfördröjning. Varje lyckat råsvar och statusrapport skrivs löpande; övriga endpoints behandlas även vid fel. Ofullständig körning markeras `partial` och ger felkod 2.
- Säkerhetsgränsen är oförändrad: fem fasta metadata-GET, inga redirects, item-sökningar, assets, quicklooks, raster eller Azure-skrivningar.
- **Nästa steg:** kör manuellt workflowet [Sentinel – STAC queryables schema diagnostic](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-queryables-diagnostic.yml) med `confirm_metadata_diagnostic=true`. Granska artifact även om körningen blir partiell. Utforma ingen item-sökning innan L1C/L2A queryables-scheman är kompletta och fälten verifierade.
- De fem historiska bildreferenserna förblir `unresolved`; ingen live queryables-artifact eller historisk referensmatchning är ännu verifierad.

---

## 2026-12-07 – Sentinel spatial reference verification: PR #1103 post-merge CI

- PR [#1103](https://github.com/dahlinrobert-lgtm/Skog/pull/1103) är mergad i `main` (merge commit `85f15090bbc74fb7731cfa4316a68df588e3de2c`). Snapshot storage tests [#47897173863](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47897173863) på merge commit avslutades `completed/success`; jobbet `test` passerade. Regional monitor-körning [#47897173896](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47897173896) avbröts (`cancelled`) och räknas inte som verifiering.
- Den avbrutna #728 ersattes som aktuell monitorverifiering av senare körning #729 på main efter PR #1104 (se nedan). #729 verifierar monitorflödet på en senare commit, inte den manuella Sentinel-workflowens spatiala livefrågor.
- PR #1103 tillför en read-only spatial jämförelse av fyra Skogsstyrelsen-originalpolygoner mot fem Sentinel-2 STAC-kandidater (20 jämförelser). Inga historiska referenser uppgraderas automatiskt till `verified`; de fem referenserna förblir `unresolved` tills live-artifact och geospatiala resultat har granskats.
- **Nästa konkreta steg:** efter separat uttryckligt godkännande, kör den manuella spatiala verifieringen. Granska samtliga 20 jämförelser, geometrihashar och särskilt MGRS-kandidaten 33VWK mot Gräsmyrs originalpolygon. Ingen asset-/rasterhämtning eller Azure-write.

## 2026-12-07 – Regional forest-change monitor: post-merge validering efter PR #1104

- Monitor-workflow [#729](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47898471880) kördes automatiskt på `main` efter merge av PR [#1104](https://github.com/dahlinrobert-lgtm/Skog/pull/1104), commit `898c18981e535ac18022286cf94001405dd3d163`. Run avslutades `completed/success` 2026-12-07 19:54 UTC; jobbet `monitor` avslutades `success`.
- Samtliga exekverade steg passerade: checkout, Python setup/installation, återställning av kumulativ regional snapshot-historik, `scripts/monitor.py`, lättviktigt webbdataset, completed-harvest snapshot, historiskt notifikationsregister, analys av planerade/utförda förändringar, kanoniskt event bundle, persistens av kumulativ snapshot-historik och skapande/uppdatering av snapshot-PR.
- Inga artifacts skapades av körningen. Workflow-run och jobbsteg verifierades direkt via GitHub Actions API.
- Tolkning: detta är en lyckad post-merge monitor-validering på en commit som innehåller #1103 och #1104. Den ersätter den avbrutna #728 som aktuell monitorverifiering, men är inte en separat livekörning av Sentinel spatial workflow och bekräftar inte Sentinel-referensernas geospatiala matchning.
- **Nästa konkreta steg:** håll Sentinel-referenserna `unresolved`; invänta separat godkännande för den manuella spatiala liveverifieringen och granska dess artifact innan statusändring.


## 2026-12-07 – Sentinel spatial live verification #2: complete, reference review required

- Manuell workflow-körning [#47916726328](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916726328) på `main` commit `349f11bb59242df5905d464c98ae29a955177066` avslutades `completed/success` 2026-12-07 20:55 UTC. Både `offline-tests` och `spatial-verification` passerade. Körningen utförde en read-only källfråga mot Skogsstyrelsen och en STAC item-fråga mot CDSE.
- Artifact [sentinel-spatial-reference-verification](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47916726328/artifacts/16104170472) är komplett (12 951 bytes; SHA-256 `cc519e5f85b91466258da46de9bb045a6d1542f7f279b2b098a99eddec49a700`), status `complete`, med 4/4 originalpolygoner, 5/5 fördefinierade STAC Item-ID:n och 20/20 geometriska jämförelser i EPSG:6933. Alla geometrier var giltiga. Säkerhetsräknare: 1 källfråga, 1 STAC-fråga; noll asset-länkar följda, asset-GET, quicklook-GET, rasteranrop, redirects, Azure-skrivningar och beständiga källskrivningar.
- Polygonerna (OBJECTID 2624694, 2702676, 3781831, 2839353) ligger vid cirka 19,47–19,74°E och 63,72–63,74°N. Den historiska 2016-kandidaten `S2A_MSIL1C_20160721T102032_N0500_R065_T33VWK_20231027T011245` har grid `MGRS-33VWK` och footprintens bbox cirka 15,12–17,18°E; den har noll skärningsarea med samtliga fyra polygoner. Detta är en tydlig geografisk avvikelse för `Forebild`-referensen på OBJECTID 2624694 (`S2AT33VWKL1C160721102059MS`). Den ska utredas och får inte tyst ersättas med ett 34VDR-objekt.
- De fyra andra kandidaterna (`2017-07-01`, `2018-06-24`, `2019-07-21`, `2020-06-25`, alla `MGRS-34VDR`) täcker samtliga fyra originalpolygoner helt i den returnerade STAC-item-geometrin. Skärningsarean motsvarar polygonens area; andelen av scen-footprinten är mycket liten (ungefär 0,00008–0,00064 %). Detta stöder geografisk rimlighet, men är inte bevis för exakt historisk bildanvändning eller pixeltäckning.
- **Viktig metodbegränsning:** rapportens `scene_coverage_by_polygon` är andel av den stora item-footprinten som täcks av polygonen (inte andel av polygonen som täcks av scenen). `polygon_coverage_by_scene` är andel av polygonen som täcks och är 1,0 för 34VDR-kandidaterna. STAC-footprinten är metadata-geometri, inte raster/pixelvalidering. Spatial överlapp identifierar inte i sig vilket objekt Skogsstyrelsens historiska process använde.
- Alla fem referenser ska därför förbli `unresolved` tills identifierarnas semantik och historiska kopplingar granskats. Ingen status uppgraderas automatiskt. Nästa arbetssteg är att utreda varför 2016-referensen anger 33VWK fast originalpolygonen ligger utanför det returnerade footprintet; kontrollera legacy-ID-parsning, MGRS-tile, STAC item metadata och referensens ursprung. Gör ingen automatisk ommappning och hämta inga assets/raster utan separat motivering.


## 2026-12-07 – Sentinel: avgränsad 2016-probe med originalpolygon (PR #1113)

- PR [#1113](https://github.com/dahlinrobert-lgtm/Skog/pull/1113) är mergad i `main` 2026-12-07 21:03 UTC, merge commit `b0b943abd4204d3967cacb25f7ea5b69377b3992`.
- Ny read-only-probe: `scripts/probe_sentinel_2016_polygon_intersects.py`; tester: `tests/test_sentinel_2016_polygon_intersects.py`; manuellt workflow: `.github/workflows/sentinel-2016-polygon-intersects-probe.yml`.
- Proben hämtar Skogsstyrelsens originalpolygon för OBJECTID `2624694`, verifierar att `Forebild` fortfarande är exakt `S2AT33VWKL1C160721102059MS`, och söker CDSE STAC för UTC-dygnet 2016-07-21 i både L1C och L2A med polygonens `intersects`-geometri. Den använder inte parserns `33VWK`-kandidat som filter.
- Kandidater redovisas med Item-ID, collection, acquisition datetime, grid/tile, footprintgeometri och beräknad intersection/andel av originalpolygonen. Resultat vid 100-objektsgränsen markeras `possibly_truncated`; ofullständigt resultat får inte tolkas som komplett.
- PR-workflowets offline-testjobb avslutades `completed/success`: 5/5 tester passerade. PR-kontrollen körde inte livefrågan. Workflowet är aktivt i main och livejobbet kräver separat manuell dispatch med `confirm_polygon_intersects_probe=true`.
- **Ännu ej utfört:** ingen live polygon-intersects-fråga har körts; ingen rapport/artifact eller ny kandidatlista finns. Alla fem historiska referenser är fortsatt `unresolved`. Ingen automatisk tile-omtolkning eller statusuppgradering får göras.
- Säkerhetsgräns: endast en source feature query och två STAC item-search-anrop; inga assets, asset-GET, quicklooks, raster, Azure-skrivningar, redirects eller beständiga källskrivningar.

**Nästa konkreta steg:** starta manuellt [Sentinel – 2016 source-polygon STAC investigation](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-2016-polygon-intersects-probe.yml) från `main` med `confirm_polygon_intersects_probe=true`. Granska artifactens fullständighet och kandidatmetadata innan någon slutsats om legacy-ID-semantik. Bevara originalreferensen och polygonen.



## 2026-12-07 – Sentinel: live 2016 polygon-intersects-resultat granskat

- Dokumentationsuppföljning efter PR [#1116](https://github.com/dahlinrobert-lgtm/Skog/pull/1116), som är mergad i `main`. Aktuell livekörning [Sentinel – 2016 source-polygon STAC investigation #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47919185957) kördes 2026-12-07 21:07–21:08 UTC på main-commit `b198e73174c3d4e69dc7c1a8433b4f678b13ab9a` och avslutades `completed/success`.
- Båda jobben passerade: `offline-tests` och `polygon-intersects-probe`. Det senare validerade rapporten och säkerhetsräknarna och laddade upp artifact. Artifact [sentinel-2016-polygon-intersects](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47919185957/artifacts/16103999696), ID `16103999696`, 5 855 byte, SHA-256 `bdb2568e85e948c35fa48bacb66145159a84e4f84389e57856d9a15c81752122`, status `complete`.
- Källa: Skogsstyrelsens oförändrade originalpolygon OBJECTID `2624694`, rå `Forebild` `S2AT33VWKL1C160721102059MS`, sökdatum UTC 2016-07-21. Både `sentinel-2-l1c` och `sentinel-2-l2a` gav HTTP 200, exakt en kandidat vardera och `possibly_truncated=false`.
- L1C-kandidat: `S2A_MSIL1C_20160721T102032_N0500_R065_T34VDR_20231027T011245`, `MGRS-34VDR`, acquisition `2016-07-21T10:20:32.026Z`. L2A-kandidat: `S2A_MSIL2A_20160721T102032_N0500_R065_T34VDR_20231027T221807`, samma acquisition-tidpunkt och grid `MGRS-34VDR`. Båda returnerade footprint-geometrierna täcker i princip 100 % av originalpolygonen; beräknad intersection är cirka 35 161,51 m² (polygonens area cirka 35 161,51 m²).
- Detta är stark oberoende metadata-geografisk evidens för att rätt scen/dag kring polygonen ligger i `34VDR` och att den tidigare `33VWK`-filtrerade kandidaten var geografiskt fel för just denna polygon. Resultatet visar dock inte att Skogsstyrelsen faktiskt använde exakt detta L1C- eller L2A-item i sin historiska förändringsanalys, och det validerar inte pixelinnehåll. L1C/L2A-items är två produktnivåer av samma acquisition och ska inte räknas som två oberoende observationstillfällen.
- Säkerhetsräknare: 1 source feature query, 2 STAC item-search-anrop; 0 asset-länkar följda, 0 asset-GET, 0 quicklook, 0 raster, 0 redirects, 0 Azure writes och 0 beständiga källskrivningar.
- **Statusbeslut:** behåll det exakta råa `Forebild`-värdet och dess proveniens. Historisk referensstatus förblir `unresolved`; uppgradera inte till `verified` och skriv inte om originalets tile till `34VDR` på enbart footprint-evidens.
- **Prioritering:** avsluta den breda Sentinel-metadatafelsökningen här tills en direkt koppling till den historiska bildreferensen kan hämtas ur Skogsstyrelsens källdata eller metodbeskrivning. Ingen asset-/rasterhämtning behövs nu. Högre produktnytta ligger i det redan dokumenterade spåret för read-only-matchning av verkliga skogshändelsepolygoner mot fastighetsarealer.

## 2026-12-08 – Neutralt produktbeslut för fastighetsöverlapp och fastighetssökning

- PR #1129 är mergad. Det efterföljande produktbeslutet är att Skogskoll inte ska avgöra eller påstå vilken av flera överlappande fastigheter som är den rätta. Kundvisning ska neutralt redovisa varje fastighetsreferens, geometrisk överlappsarea och andel av händelsepolygonen.
- Största överlapp får inte beskrivas som primär/rätt fastighet eller juridiskt säker. Intern kandidatgruppering får användas tekniskt men är inte ett kundpåstående.
- 1 m² är föreslagen presentationsgräns för separata fastighetsrader. Underliggande träffar under gränsen ska bevaras. Gränsen är inte en myndighetstolerans och ska verifieras mot verkliga pilotutfall innan den låses.
- Källansvar: Lantmäteriet för fastighetsindelning/registerreferenser; Skogsstyrelsen för avverkningsanmälans geometri/attribut; Skogskoll för överlappsberäkningen. Ange inte SCB som källa för fastighetsgränser om inte data faktiskt kommer därifrån. Myndighetsreferens innebär inte att myndigheten har godkänt Skogskolls beräkning.
- Kundtext och beräkningsproveniens ska ange källa, produkt/dataset, version eller hämtningstid, metod och tröskel samt att resultatet är vägledande och inte juridiskt ställningstagande.
- Fastighetssökruta finns som planerad UI-funktion i skogskoll/index.html, men är inte ansluten. skogskoll/docs/PROPERTY_SEARCH_INTEGRATION.md anger Fastighetsindelning Direkt/OAPIF som avsedd integrationsväg. Separat OAPIF-ändamålsprövning, behörighet/systemkonto och API-verifiering saknas. Bifallet LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor och får inte användas som OAPIF-tillstånd.
- Nästa steg: (1) slutför read-only spatialpilot för Luleå/Boden och granska aggregerade överlapp, (2) förbered/skicka separat OAPIF-ansökan som beskriver sökning, hämtning, användarvalt bevakningsområde, backend, molnlagring, retention, kundvisning och export, (3) efter godkännande verifiera systemkonto, collections/queryables, sökfält, pagination och CRS, (4) bygg serveradapter och därefter koppla sökrutan till kandidatlista, kartförhandsvisning och uttrycklig användarbekräftelse.
- UI kan förberedas med en tydligt markerad inaktiv prototyp utan nätverksanrop eller skenbar sökfunktion. Ingen API-nyckel får exponeras i webbläsaren. Manuell GeoJSON-import och befintlig radiebevakning ska finnas kvar som alternativ.
