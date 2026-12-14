## 2026-12-14 – #1462 verifierad; delad snapshot belastningsbenchmark staged

[#1462](https://github.com/dahlinrobert-lgtm/Skog/pull/1462) mergad 0eb06d536c62d1c0543268b1a1e52fae44659c68. [CI 49378419141](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49378419141), job 151970076109, verifierad logg 53/53 OK (41 unika, 12 upprepade), fyra workflows success. Alla tre nya samtidighetstester passerade. Separat benchmarkbranch mäter 20k/200k syntetiska rader, 1/2/4/8/16/32 trådar, två synkroniserade vågor per nivå, en varm delad snapshot, 252 frågor totalt, två kommuner med träff/icke-träff och exakt paritet mot streamingreferens. Ny process per nivå; yttre återinträdande RLock mäter låsväntan separat från servicetid, alla hashgrindar kvar. Genomströmning inkluderar vågstart/resultatinsamling, peak RSS inkluderar referenskontroller, OS-cache okontrollerad. Inte HTTP, uthållig last eller distribuerad samtidighet. CI återstår. Nästa: verifiera mätlogg, bedöm behov av jämförelse med flera oberoende läsare, därefter autentiserad proveniens och villkorat arkitekturbeslut. Ingen Azure, riktig data eller produktionsändring.

---

## 2026-12-14 – #1461 kall/varm benchmark verifierad; samtidighetsproof staged

[#1461](https://github.com/dahlinrobert-lgtm/Skog/pull/1461) mergad 56d6d0d90083fdf3a468a8ef8515a063f5939378. [CI 49377744584](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49377744584), job 151967671277: 50/50 testkörningar OK, tre workflows success, 108 frågor med kärnparitet. 20k varm median per process JSON 101.196/99.717 ms, SQLite 86.371/86.229, reusable 57.990/57.814. 200k JSON 1196.540/1207.675, SQLite 906.816/901.304, reusable 580.503/578.461 (51.8% lägre än JSON, 35.9% lägre än SQLite). 200k första fråga JSON 1277.550/1274.106, SQLite 907.171/902.822, reusable 1300.632/1297.036 ms; peak VmHWM JSON 548.664/548.980, SQLite 31.121/31.074, reusable 30.961/31.020 MiB. Projection 3876.978 ms, freeze 4021.209 ms, reusable cleanup 6.096/6.088 ms. OS-cache okontrollerad, två processer per metod, builder RSS exkluderad, ingen full API-paritet eller produktionsproveniens. Ny testbranch: blandade frågor över 2580/2582, okänd kommun och denial vid 1/2/4/8 trådar; fyra oberoende privata snapshots; synkroniserad versionsväxling med väntande frågor. Tre nya testmetoder, CI återstår. Nästa: verifiera CI, separat belastningsbenchmark med genomströmning och kölatens, därefter autentiserad proveniens. Ingen Azure eller produktionsändring.

---

## 2026-12-14 – #1460 verifierad; kall/varm benchmark staged

[#1460](https://github.com/dahlinrobert-lgtm/Skog/pull/1460) mergad 3b5925e2345d28d1dcdc013abbb1e78203b71e2c. [CI 49376952517](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49376952517), job 151964830767, verifierad logg 50/50 OK (38 unika, 12 upprepade), alla fyra workflows success. Sex nya versions-/manipulationstester passerade. Separat benchmarkbranch jämför JSON, SQLite per fråga och återanvändbar SQLite vid 20k/200k syntetiska rader, två isolerade processer per metod i speglad ordning, nio frågor per process, exakt kärnresultatparitet. Första fråga inkluderar admission; efterföljande åtta redovisas separat, enskilda tider och RSS, projection/freeze och cleanup separat. OS-cache okontrollerad, inte fysisk kall disk; builder RSS exkluderad. Alla hashgrindar oförändrade. CI och mätresultat återstår. Nästa: verifiera benchmarklogg, därefter samtidighets-/flerkommunproof, autentiserad proveniens och villkorat arkitekturbeslut. Ingen Azure, riktig data eller produktionscache.

---

## 2026-12-14 – reusable snapshot #1459 verifierad; utökade versionsgrindar staged

[#1459](https://github.com/dahlinrobert-lgtm/Skog/pull/1459) mergad e6d4ea7c5ba6c0466d90cd49e044fd40dfff7b6b. [CI 49376354600](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49376354600), job 151962711400, verifierad logg: 44/44 OK (32 unika testmetoder, 12 upprepade importerade regressioner), fyra PR-workflows success. Ny separat testbranch utökar med sex testmetoder: verklig v1→v2-publicering och ny pin, avbruten aktivering, versionsbyte under lookup, katalogändring under lookup, varm denial före IO, manifestmanipulation. Ingen readerkod ändrad; nya CI-resultat återstår. Boolesk fixture är inte verklig revocation, ingen garanti mot ABA eller fientlig samtidig skrivare. Nästa: verifiera nya CI och därefter separat kall/varm benchmark med oförändrade hashgrindar. Ingen Azure, riktig data eller produktionsintegration.

---

## 2026-12-14 – återanvändbar privat SQLite-snapshot staged

PR #1458 verifierat mergad (b2e138f18b565f4f533080087087b3a274efa67e). Separat testbranch inför syntetisk ReusableSnapshot: kopiera och kontrollera SQLite integrity/census/proveniens en gång, behåll fulla källhashar och snapshot-hash före/efter varje sökning, ny read-only connection per fråga, serialiserade samtidiga anrop och permanent stängning vid upptäckt integritetsfel. Åtta nya testmetoder för paritet, återanvändning, denial före IO, pointerändring, avbruten kopiering, manipulation, samtidiga anrop och stängning. CI ännu ej verifierad. Boolesk kapabilitet är endast fixture, inte verklig rättighetsåterkallelse; ingen garanti mot samma skrividentitet, ABA eller distribuerad samtidighet. Ingen produktionskod eller Azure ändrad. Nästa: verifiera CI, komplettera faktisk versionsväxling och förändring under lookup, därefter separat kall/varm prestandamätning. Ingen cache i produktion.

---

## 2026-12-14 – 200k streamingjämförelse verifierad; villkorad arkitekturrekommendation

[PR #1457](https://github.com/dahlinrobert-lgtm/Skog/pull/1457) är mergad (`2bf24bc78067381ae77cb8324b46548e93c11215`). [CI 49348369177](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49348369177) verifierad från jobblogg: 24/24 tester OK, fyra isolerade readerprocesser, nio frågor per process och kärnresultatparitet. Vid totalt **200 000 syntetiska rader** hade JSON peak VmHWM 548.500/548.473 MiB och SQLite 31.074/31.031 MiB (medel cirka **94,3 % lägre**); medianlatens per process JSON 1522.483/1481.261 ms och SQLite 995.482/992.711 ms (medel cirka **33,8 % lägre**). Originalkatalog 101067119 byte; SQLite-derivat 174268416 byte utöver original. Snapshotkopiering och full strömmande kontroll ingick, men builder/freeze exkluderades; OS-cache okontrollerad. Endast två läsare per metod, ingen full API-paritet, riktig data, produktionsautentisering eller kommersiell rättighetsprövning. Inget Azure-/kundbeslut.

**Arkitekturbedömning:** behåll versionsbundet JSON-original och befintlig `SyntheticIndexStore` orörd. SQLite är en lovande *kandidat* för framtida selektivt serving-index, inte godkänd produktionsersättare. Syntetiskt `freeze()`-pin saknar oberoende autentiserad trust root; bytehashar och SQLite integrity_check räcker inte för att bevisa säker rättighets- eller versionshantering. Fullständig API-/scopeparitet, samtidig manipulation, skyddad versionsinvalidering och fleranvändar-/flerkommunlast återstår. Se [samlad bedömning](PRIVATE_PROPERTY_SQLITE_ARCHITECTURE_ASSESSMENT_2026-12-14.md).

**Nästa konkreta arbetssteg:** efter dokumentations-PR/CI, separat syntetiskt offlineproof för återanvändbar verifierad privat snapshot med säker versions- och rättighetsinvalidering, avbruten byggnad, nekad åtkomst före IO och samtidiga läsare. Mät engångskostnad och varm lookup separat. Ingen cache eller produktionsintegration utan nya säkerhetsbevis och uttryckligt beslut.

---

## 2026-12-14 – verifierad 100k jämförelse #1456, 200k staged #1457

[#1456](https://github.com/dahlinrobert-lgtm/Skog/pull/1456) ersatte konflikt-PR #1454 och är mergad. [CI 49347682148](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49347682148) verifierad: 24/24 tester, fyra separata processer, nio frågor per process, fyra kärnresultatfält identiska. JSON peak MiB 291.258/291.164, SQLite 31.121/31.066 (medel -89.3%). Median ms JSON 626.559/643.161, SQLite 382.971/387.258 (medel -39.3%). Första ms JSON 611.523/627.045, SQLite 389.940/393.845. Katalog 50467111 bytes, SQLite 86839296 bytes (derivat utöver original). Snapshotkopiering ingår; byggare exkluderad, OS-cache okontrollerad, endast två processer per metod och nio frågor per process; P95 är max vid detta urval. Ingen full API-paritet eller produktionssäkerhet. [#1457](https://github.com/dahlinrobert-lgtm/Skog/pull/1457) utökar oförändrad metod till 200k, CI ej verifierad. Nästa: verifiera 200k och bedöm arkitektur, särskilt skyddad återanvändning av verifierad snapshot. Ingen Azure eller riktig data.

---

## 2026-12-14 – verifierad 50k jämförelse #1453, 100k staged #1454

[CI 49340810463](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49340810463) verifierad: 24/24 tester, fyra separata processer, nio frågor per process, fyra kärnresultatfält identiska. JSON peak MiB 161.777/161.770, SQLite 31.059/31.027 (medel -80.8%). Median ms JSON 385.400/386.870, SQLite 285.369/286.077 (medel -26.0%). Första ms JSON 385.400/386.565, SQLite 288.443/288.934. Katalog 25167110 bytes, SQLite 43237376 bytes (derivat utöver original). SQLite RAM ungefär konstant jämfört med 20k men latens ökar. Snapshotkopiering ingår; byggare exkluderad, OS-cache okontrollerad, endast två processer per metod och nio frågor per process; P95 är max vid detta urval. Ingen full API-paritet eller produktionssäkerhet. [#1454](https://github.com/dahlinrobert-lgtm/Skog/pull/1454) utökar oförändrad metod till 100k, CI ej verifierad. Nästa: verifiera 100k före 200k och arkitekturbedömning. Ingen Azure eller riktig data.

---

## 2026-12-14 – verifierad 20k jämförelse #1452, 50k staged #1453

[CI 49339474408](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49339474408) verifierad: 24/24 tester, fyra separata processer, nio frågor per process, fyra kärnresultatfält identiska. JSON peak MiB 80.773/80.840, SQLite 31.277/31.281 (medel -61.3%). Median ms JSON 93.882/94.082, SQLite 81.038/81.978 (medel -13.3%). Första ms JSON 101.029/101.654, SQLite 86.343/85.183. Katalog 9987110 bytes, SQLite 17326080 bytes (derivat utöver original). Snapshotkopiering ingår; byggare exkluderad, OS-cache okontrollerad, endast två processer per metod och nio frågor per process; P95 är max vid detta urval. Ingen full API-paritet eller produktionssäkerhet. [#1453](https://github.com/dahlinrobert-lgtm/Skog/pull/1453) utökar samma jämförelse till 50k, CI ej verifierad. Nästa: verifiera 50k före 100k och 200k. Ingen Azure eller riktig data.

---

## 2026-12-14 – verifierad #1451 och isolerad 20k benchmark #1452

#1451 CI [49338800475](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49338800475) verifierad 24/24 inklusive kopieringskorruption och WAL-isolering; tre övriga kontroller success. [#1452](https://github.com/dahlinrobert-lgtm/Skog/pull/1452) staged: 20 000 syntetiska rader, fyra separata readerprocesser JSON/SQLite/SQLite/JSON, nio frågor per process, exakt paritet för fyra kärnresultatfält, VmRSS/VmHWM, första och upprepad latens, katalog- och SQLite-bytes. Snapshotkopiering ingår, byggarminne exkluderas, OS-cache okontrollerad. Ingen full API-paritet eller produktionssäkerhet påstås. CI ej verifierad. Nästa: granska loggens faktiska mätvärden och paritet före 50k/100k/200k. Ingen Azure eller riktig data.

---

## 2026-12-14 – verifierad #1450 och privat snapshot #1451

#1450 CI [49338039807](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49338039807) verifierad 22/22 (10 streaming, 12 importerade); tre övriga kontroller success. [#1451](https://github.com/dahlinrobert-lgtm/Skog/pull/1451) staged: privat temporär SQLite-kopia med 64 KiB kopiering, verifiering av exakta kopierade bytes före read-only immutable öppning, verifiering av faktiskt lästa manifestbytes. Två nya tester för kopieringskorruption och käll-WAL. CI ej verifierad. Förutsätter betrodd reader och privat katalog; ingen garanti mot angripare med samma identitet. Extra disk-I/O måste ingå i benchmark. Nästa: verifiera CI och kör separat 20k syntetisk RSS/latens med samma frågor och full resultatparitet. Ingen Azure eller riktig data.

---

## 2026-12-14 – verifierad #1449 och utökade negativa tester #1450

PR #1449 CI [49336636082](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49336636082) verifierad: 15/15 tester (3 nya, 12 importerade). Övriga tre CI-kontroller success. [PR #1450](https://github.com/dahlinrobert-lgtm/Skog/pull/1450) utökar syntetisk input- och resultatgräns, nekad kapabilitet, borttagen rad med omskriven seal, ändrad payload, kommunöverskridande expansion och förändring under läsning. CI ännu ej verifierad. Full API-paritet och skydd mot aktiv samtidig angripare kvarstår; ingen produktionsautentisering. Nästa: verifiera #1450, avgränsa immutable custody och kör därefter separat 20k RSS/latens. Ingen Azure eller riktig data.

---

## 2026-12-14 – staged streaming SQLite trust boundary #1449

[PR #1449](https://github.com/dahlinrobert-lgtm/Skog/pull/1449) stages a synthetic-only reader with 64 KiB streaming SHA256, an external in-memory fixture pin for pointer/manifest/catalog/database, exact logical projection comparison at build, SQL integrity/census/provenance and denial before IO. Existing search unchanged. CI not yet verified. Pin is not production authentication; concurrent hostile writers and full authorization contract parity are not proven. Next: verify CI, extend negative cases and immutable custody before isolated RSS/latency comparison. No Azure or real property data.

---

## 2026-12-14 – verifierat SQLite-experiment #1447 från GitHub Actions

PR [#1447](https://github.com/dahlinrobert-lgtm/Skog/pull/1447) mergad i main med SHA `0ec47b67dc1528fc7107315b85b3743f15aa9e09`. [SQLite CI-run 49335331151](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49335331151) `completed/success` på PR-head `a50a675a940557833dca08ee11c88067615d8a6d`: 24 registrerade unittest-fall OK, tre separata readerprocesser, tre identiska *frågedefinitioner* per metod och storlek (en träff, en negativ, en okänd kommun), 3/3 parity per storlek och `denial_and_integrity_tests=passed` på samtliga. Den tillagda testsviten täcker också manipulerad katalog/manifest, saknad/modifierad SQLite, rehashad SQLite med saknad rad, partial package/release, obehörig åtkomst före läsning och olösta/tvärkommunala representationer.

| Syntetiska rader | JSON median ms | SQLite median ms | Delad reader VmHWM MiB |
| ---: | ---: | ---: | ---: |
| 200 | 0.713 | 1.948 | 29.355 |
| 2 000 | 6.666 | 17.148 | 34.477 |
| 20 000 | 93.394 | 200.362 | 81.422 |

**Metodgräns:** medianerna omfattar tre olika sökfall, inte upprepade identiska operationer; minnestoppen är gemensam för båda metoderna. SQLite-vägen går fortfarande igenom `SyntheticIndexStore.current()` och läser/avkodar full JSON, plus validerar SQLite-seal/checksum/integrity/census/provenance. Resultatet visar en korrekthetspilot inom syntetiska prov, **ingen** minnesvinst, hastighetsvinst eller produktionssäker SQL-design. SHA256-sidecar saknar separat autentiserad trust root. Ingen riktig fastighetsdata, kundpublicering, cache eller Azure-resurs. Nästa test kräver separat kontrollerad strömmande referensverifiering och metodspecifik RSS innan val av alternativ.

---

## 2026-12-14 – staged SQLite selektiv jämförelse efter main-fasprofil #9

Baseline: 200000 syntetiska rader, peak VmHWM 548.363 MiB, JSON-dekodning 906.877 ms, bound-validering 535.732 ms, enligt verifierade main-run #9. Ny separat experimentbranch bygger en lokal SQLite-projektion från fullständigt verifierad JSON och använder SQL-index på kommun, trakt, block och enhet; utvidgar hittad referens till alla dess representationer. Endast 200/2000/20000 syntetiska rader ingår i denna första kontroll.

Jämförelsen bevarar just nu **alla** originalgrindar genom att läsa/avkoda/validera original-JSON vid *varje* SQLite-fråga, och verifierar dessutom projektionens SHA256, SQLite-integritet, rad-census och proveniens. Detta är ett säkert utgångsläge för funktionell paritet, **inte** en mätning av en minnesoptimerad ersättare. En oautentiserad lokal seal får inte anses vara en ny trusted root. Tider/RSS är enbart diagnostiska, inte jämförbara som en arkitekturförbättring. GitHub Actions-regressioner och skalprover har staged kod; **inga verifierade CI-resultat ännu**. Ingen ändring av befintlig sökväg, cache, Azure eller riktiga data. Nästa: verifiera tester/CI, därefter designa en fristående säkerhetsgranskad strömmande verifieringsväg om resultaten motiverar det.

---

## 2026-12-14 – syntetisk fasprofil replikerad från main (#9)

[Main-run #9](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49332776011) verifierades direkt mot GitHub-run och fullständig jobblogg: workflow_dispatch, main, SHA `989c3773c8eb9e95a28101dbed4041c258502840`, success. [PR #1444 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49331752940) hade också passerat. Sex isolerade storleksklasser, två syntetiska kommuner, nine warm, ingen cache, ingen kundpublicering, denial/integrity passed på samtliga.

| Syntetiska rader | PR peak VmHWM MiB | Main #9 peak VmHWM MiB | Main warm median ms | Main p95 ms |
| ---: | ---: | ---: | ---: | ---: |
| 200 | 28.711 | 28.707 | 1.006 | 1.196 |
| 2000 | 33.910 | 33.938 | 10.009 | 11.361 |
| 20000 | 80.504 | 80.406 | 131.508 | 143.963 |
| 50000 | 161.715 | 161.590 | 362.696 | 389.959 |
| 100000 | 291.012 | 290.945 | 836.016 | 875.001 |
| 200000 | 548.500 | 548.363 | 1779.228 | 1808.098 |

Main #9 vid 200k: start RSS 28.125 MiB; catalog_read 45.871 ms och HWM 124.516 MiB; catalog_sha256 69.475 ms och HWM 124.516; catalog_json_decode 906.877 ms och HWM 544.188 (RSS efter 440.559); bound_validation 535.732 ms (RSS efter 463.438, HWM oförändrad); lookup 163.006 ms (RSS efter 367.051); instrumenterad first totalt 1791.592 ms, RSS efter sökning 55.699 MiB. JSON+bound stod för 1442.609 ms (ca 80.5 % av första sökningen); total peak inklusive warm och integritetsprov 548.363 MiB. HWM är kumulativ, inte en fas-separat minnespeak. Skillnaden 0.137 MiB i 200k-peak mellan PR/main visar repeterbarhet för detta test, inte för verklig last.

**Nästa arbetssteg (plan, ej verifierad implementation):** separat, begränsad syntetisk jämförelse av alternativa avkodnings-/indexupplägg. För varje alternativ krävs samma fullständighets-, SHA256-, census- och provenancekontroller, fail-closed vid byteförändring och nekad åtkomst, samt jämförbara process-RSS/tider. Inga ändringar av serving-implementation eller cache innan evidens och separat beslut. Tvåkommunfixture är inte underlag för Azure-dimensionering, flera samtidiga användare, juridisk rätt eller produktionsrättighet. Ingen Azure-resurs eller riktig fastighetsdata ändrad.

---

## 2026-12-14 – fasmätning PR #1444 verifierad

PR #1444 mergad (`a32aced80b1b6c94e2211c66ba1a790e9c611746`), tre CI success. [Serving CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49331752940) alla sex storlekar, exakt fasordning och denial/integrity passed. Vid 200k: start RSS 28.195 MiB; read 38.735 ms/HWM 124.598 MiB; SHA256 56.167 ms/HWM 124.598; JSON decode 816.628 ms/HWM 544.273 (RSS efter 440.641); bound validation 405.865 ms/HWM 544.273 (RSS efter 463.520); lookup 135.617 ms/HWM 544.273; first total 1541.259 ms; RSS efter första 54.641; hela testets peak 548.500; warm median 1555.694 ms, p95 1607.553. JSON-fasen etablerade första sökningens högsta HWM vid alla sex storlekar; kumulativ HWM visar inte separata senare faspeakar. Första sökning instrumenterad; inte direkt jämförbar med oinstrumenterad latency. Korruptionsprov simulerade bytes utan filskrivning. Nästa: replikera från main, därefter separat syntetisk jämförelse av minnessnål avkodning eller indexformat med oförändrad checksumma, census, provenance och fail-closed semantik. Inget cache-, Azure- eller produktionsbeslut.

## 2026-12-14 – 200k syntetisk serving-baslinje verifierad på main (#7)

[PR #1442](https://github.com/dahlinrobert-lgtm/Skog/pull/1442) mergad (`7d1fecc585ff2d958fdb1f864b8b92af2e4d64aa`), alla tre CI-checks `success`; [PR serving-run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49329838263) och [manuell main-run #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49330540365) båda `success`. Main-run `workflow_dispatch` på `main`, exakt commit `7d1fecc585ff2d958fdb1f864b8b92af2e4d64aa`. Varje storlek kör isolerad Linux-reader, 2 syntetiska kommuner, 9 warm-anrop, ingen cache, ingen kundpublicering. Alla `denial_and_integrity_tests: passed`.

| Totalt antal syntetiska rader | Peak VmHWM PR (MiB) | Peak VmHWM main (MiB) | Warm median main (ms) | Warm p95 main (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 200 | 28.633 | 28.578 | 1.194 | 1.249 |
| 2 000 | 33.688 | 33.816 | 11.414 | 12.184 |
| 20 000 | 80.457 | 80.355 | 143.664 | 155.538 |
| 50 000 | 161.422 | 161.648 | 416.049 | 437.390 |
| 100 000 | 291.016 | 290.738 | 867.477 | 891.400 |
| 200 000 | 553.234 | 553.191 | 1723.214 | 1774.308 |

Vid 200k var `reader_start_rss_mib=28.004`, `reader_after_first_rss_mib=54.418` och `reader_after_first_hwm_mib=544.137`. VmHWM visar en **tillfällig peak** som överstiger 512 MiB även i en ensam syntetisk reader; en värdtjänsts minnesgräns, fler samtidiga användare, autentisering, verklig datadistribution och kommersiell licens/visningsrätt är **inte** testade eller godkända. Att PR/main peak bara skiljer 0.043 MiB stöder repeterbarhet för samma testform, inte generaliserbarhet till produktion.

Kodgranskning av `SyntheticIndexStore.current()` i `scripts/private_property_versioned_index.py` visar att varje `search_current()` läser hela katalogfilen med `read_bytes`, verifierar SHA-256, JSON-dekodar och kontrollerar alla referensers census och provenance före `lookup_catalog`. Detta är verifierad kodmekanik; exakt bidrag från varje del till minnestoppen är **ännu inte uppmätt**. Ingen ändring av säkerhet, originaldata eller cache rekommenderas utan isolerad metodjämförelse och fail-closed regression.

**Nästa föreslagna arbetssteg (inte utfört):** begränsad syntetisk diagnostik av minnesallokeringarnas faser vid t.ex. 20k/100k/200k med samma kontrollväg, samt separat flerkommun- och samtidighetsstudie. Utred endast säkra optimeringsalternativ efter mätning, med explicita checksumme- och omfattningsgrindar. Ingen Azure-resurs, riktig fastighetsdata, produktionsserving eller cache ändrad.

---

## 2026-12-14 – 100k PR #1441 verifierad

[CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49328666818) success. Två syntetiska kommuner, 9 warm-anrop, ingen cache. Peak VmHWM 28.625/33.820/80.465/161.496/290.645 MiB för 200/2000/20000/50000/100000 rader; warm median 0.737/6.495/95.838/295.680/671.809 ms, p95 1.191/11.152/105.791/327.382/709.309 ms. Alla denial/integrity passed. 100k start RSS 28.027 MiB, efter första 42.625 MiB. PR-resultat, inte manuell main-replikation eller Azure-minnesgräns. Nästa staged test 200k, CI ej verifierad.

## 2026-12-14 – 50k PR #1440 verifierad

[CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49328161692) success. Två syntetiska kommuner, 9 warm-anrop, ingen cache. Peak VmHWM 28.648/33.770/80.254/161.695 MiB för 200/2000/20000/50000 rader; warm median 0.624/6.436/91.905/278.543 ms, p95 0.698/7.005/115.333/302.154 ms. Alla denial/integrity passed. 50k start RSS 28.164 MiB, efter första 39.309 MiB. PR-resultat, inte manuell main-replikation eller Azure-minnesgräns. Nästa staged test 100k, CI ej verifierad.

## 2026-12-14 – korrigerad serving RSS: manuell main-körning #3 verifierad

[PR-run #1438](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49326600326) och [manuell main-run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49327236243) completed successfully. Main-run: `workflow_dispatch`, branch `main`, commit `6be53010a472ff9b0068267c4dba9e42570a4737`. Testet använder Linux `/proc/self/status` (VmRSS/VmHWM) i readerprocessen och exkluderar separat föräldraprocess som bygger indexet.

| Testvärde | 200 rader | 2 000 rader | 20 000 rader |
| --- | ---: | ---: | ---: |
| PR reader VmHWM max (MiB) | 28.699 | 33.727 | 80.574 |
| Main reader VmHWM max (MiB) | 28.617 | 33.879 | 80.469 |
| PR warm median (ms) | 0.721 | 7.345 | 93.149 |
| Main warm median (ms) | 1.209 | 11.111 | 144.037 |
| Main warm p95 (ms) | 2.045 | 11.796 | 156.320 |
| Main reader VmRSS före sökning (MiB) | 28.105 | 28.141 | 28.082 |
| Main reader VmRSS efter första sökning (MiB) | 28.594 | 31.617 | 35.055 |

Alla tre main-rapporter anger `denial_and_integrity_tests: passed`, `cache_enabled: false`, `customer_publication: false`. Peak är reproducerbar med ~0.2 MiB mellan PR/main, men tidsvariation är hög. 9 warm-anrop per storlek och endast två fabrikerade kommuner. VmHWM avser processens högsta residens inklusive interpreter/importer, **inte** Azure/container-gräns, autentiserad endpoint, concurrency, 50k–200k rader eller verkliga rättigheter. Dimensionering och runtimeval fortsatt öppna.

**Nästa föreslagna gate (ej genomförd):** offline skalningsstudie med större syntetiska datamängder och tydligt begränsad runner-resursförbrukning, isolerad readerprocess, säkerhetskontroller och längre run-to-run-serie. Planera exakta storlekar utifrån risk för GitHub Actions resurskostnad, verifiera utan att ändra befintlig integritetsmodell. Ingen cache innan separat design- och säkerhetsgranskning.

---

## 2026-12-14 – Serving-only PR #1437

[PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49175657762) success: 200/2000/20000 rows, first 1.687/13.074/138.404 ms, warm median 1.208/11.102/136.830 ms, p95 1.266/11.580/150.616 ms. All denial/integrity checks passed. ru_maxrss 30.324/35.824/92.039 MiB was unchanged before and after each reader workload; potential inherited pre-exec peak, not reliable isolated sizing. Pending correction uses Linux VmRSS (current) and VmHWM (peak) from /proc/self/status. No Azure sizing decision.

# Verifierad syntetisk Python-prestanda, 2026-12-13

**Status:** PR [#1435](https://github.com/dahlinrobert-lgtm/Skog/pull/1435) och [#1436](https://github.com/dahlinrobert-lgtm/Skog/pull/1436) mergade. [PR-prov #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49175098341) och [manuell main-prov #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49175440139) genomfördes framgångsrikt, den senare som `workflow_dispatch` på `main`, commit `e2db0ea7bbaeefd7e3a466e688cbb1c6a8e5e8dc`.

| Källa och mått | 200 rader | 2 000 rader | 20 000 rader |
| --- | ---: | ---: | ---: |
| PR #1 warm median (ms) | 0.758 | 7.593 | 90.553 |
| Main #2 warm median (ms) | 1.190 | 11.015 | 133.224 |
| PR #1 warm p95 (ms) | 0.775 | 7.875 | 103.856 |
| Main #2 warm p95 (ms) | 1.217 | 11.093 | 146.186 |
| PR #1 validerad indexläsning (ms) | 0.692 | 6.275 | 72.560 |
| Main #2 validerad indexläsning (ms) | 1.025 | 9.066 | 99.967 |
| PR #1 peak process RSS (MiB) | 30.902 | 34.992 | 92.004 |
| Main #2 peak process RSS (MiB) | 30.629 | 34.852 | 91.656 |

Båda mätserierna omfattar bara två syntetiska kommuner och 9 warm-anrop per storlek. Samtliga tre rapporter i båda körningarna anger `safety_checks: passed`. Minne avser **bygg- plus servingprocess**, medan varken Azure cold start, faktisk kundautentisering, verklig multi-property endpoint eller nätverkskostnad testats. Processstart/import cirka 64 ms avser ett separat begränsat kommando i GitHub Actions, inte full appstart. Runner-tider varierar kraftigt (cirka 45–57 % längre median i main-prov #2); prestandavärdena ska därför inte läsas som garantier.

**Nästa isolerade test, staged:** separat läsprocess med färdigbyggt syntetiskt index; mät max-RSS och first/warm-sökning i läsprocessen och försäkra att deny-before-read samt korrumperat index fortfarande blockeras. Ingen cache, ingen produktionskod, ingen Azure-resurs. Efter grön CI och eventuell main-körning: bedöm fler kommuner, serving-indexminne, skalskillnad och prestanda utan att välja 512 MB/2 GB/4 GB ännu.

---

# Privat fastighetssökning – första offline Python-prestandaprob

**Status 2026-12-13:** Syntetisk GitHub Actions-prob föreslagen i separat PR. Inga uppmätta CI-värden förrän körning verifierats.

## Kod och säkerhetsgränser
- Mäter befintlig `SyntheticIndexStore` + `private_search`, med befintliga kompletta tvåkommunfixtures för Luleå/Boden-koderna 2580/2582 men **endast fabricerade rader** (2).
- Publikation och integritetskontroll sker med befintliga manifest, checksums och aktiv pekare. Varje sökning återläser hela katalogen: ingen cache finns i denna kodväg.
- Tester: tidsåtgång för fixture och indexpublikation, första sökningen efter konstruktion, 20 upprepade sökningar och 20 lokala negativa sökningar, 20 nekade förfrågningar före indexläsning, 1/5/25/100 *sekventiella* anrop, Python tracemalloc-peak och diskstorlek. Rapporterar endast aggregerade storheter.
- `tracemalloc` är **inte** processens peak RSS eller container-minne. First search är **inte** Azure cold start. Sekventiella anrop är **inte** en äkta multi-property-operation eller concurrency. Normalisering och systemcache kan påverka warm-värden. GitHub-hosted Ubuntu är inte Azure Functions/Container Apps.
- Enbart `contents: read`, `pull_request` och manuell `workflow_dispatch`; ingen Azure/OIDC/secrets, kunddata, kommersiell serving eller nätverksanrop från testkoden. Befintliga `actions/checkout` och `setup-python` hämtas av Actions som vanligt.

## Efter CI
Granska GitHub-run SHA, logg, regressioner, first/warm p50/p95, disk-/minnesindikatorer, batchstorlek och integritetsgrind. **Avgör inte 512 MB / 2 GB / 4 GB utifrån endast två fabricerade källrader.** Nästa separat PR bör skapa kontrollerade större syntetiska fixtures (fler kommuner/registrerade referenser och indexstorlekar) och mäta verklig max RSS samt process-start/importtid. Därefter verifiera fortsatt att större fixtures inte orsakar felaktigt 'no_match' vid saknad kommun/korrupt release, och jämför runtimealternativ utan att provisionera resurser. Runtime och Container Apps miljöavgift/fri kvot/nätverk fortsatt öppna.
