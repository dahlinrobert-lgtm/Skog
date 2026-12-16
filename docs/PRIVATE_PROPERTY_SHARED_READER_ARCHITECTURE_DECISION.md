# Privat fastighetssökning – villkorad arkitekturrekommendation

Datum: 2026-12-16. Evidensbas: `main` `dfb5d0f1a661f3ce0adf61ee6cc4ee9c0e3e62a0` (merge #1546). Status: **rekommenderad syntetisk arkitekturkandidat, inte en godkänd produktionsarkitektur**. Beslut om molndrift, kundvisning, verklig fastighetsdata och ändring av säkerhetspolicy ingår inte.

## 1. Beslutsfråga och rekommendation

Välj fyra oberoende `SharedLedgerReader`-instanser i den fortsatta avgränsade syntetiska utvärderingen av lokal Python/SQLite-serving, en privat verifierad SQLite-kopia per läsare. Det är ett utvärderingstak för kandidatkonfigurationen, inte ett infört driftstak, en kundgräns, fyra processer eller en rekommendation att öppna en tjänst. Behåll den serialiserade `GenerationReader` som oförändrad referens för korrekthet och jämförelser. Undersök inte åtta som standardkonfiguration nu; behåll 1, 2 och 8 som diagnostiska jämförelsenivåer. Ingen automatisk fallback, skalförändring eller migrering tillämpas.

Alternativen, kodläget och evidensen har kontrollerats på exakt main:

- [SharedLedgerReader](../scripts/private_property_shared_ledger_reader.py): syntetiskt experiment, gemensam betrodd lokal ledger med DELETE-journal och skyddad läsning. Oberoende läsare i samma Pythonprocess i de jämförda trådmatriserna. Ordinarie SQLite-timeout oförändrad (5 s, inte en HTTP- eller end-to-end-gräns).
- [GenerationReader](../scripts/private_property_ed25519_reader.py): serialiserad jämförelsereferens med samma ordinarie timeout och signerad generationskontroll. Robust fail-closed vid nekad åtkomst eller integritetsfel; ofullständig lässerie under last är inte en korrekt no-match.
- [ReusableSnapshot](../scripts/private_property_reusable_snapshot_probe.py): privat kopia med admission-census och fullständiga bytegrindar per anrop; ingen ny cache eller lättare hashkontroll. Bibehåll originaldata, manifest, aktiv pekare och tidigare arkitekturbeslut.
- [Jämförelsescript](../scripts/private_property_shared_reader_comparison.py) och [ordinarie writer-diagnostik](../scripts/private_property_shared_reader_writer_scale.py) använder en komplett fabricerad tvåkommunfixture och referenssvar. De utgör inte en nätverkstjänst, geografisk/nationell census, faktisk autentisering av kunder eller produktionskapacitet.

## 2. Kontrollerad mätning – sammanvägd tabell

Nedan omräknat från de exakta jobbloggarna [20k kort #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49648449838), [200k kort #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49650099602) och [200k utökad #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49651998908). Genomströmning = summan matchade anrop / total uppmätt tid för respektive läsarantal över respektive två upprepningar. P95 är intervallet av två enskilda försökspercentiler, inte poolad P95 eller en befolkningsskattning.

| Oberoende shared-läsare | 20k kort (matchade/s) | 200k kort (matchade/s) | 200k utökad (matchade/s) | 200k utökad P95 (ms) | 200k ordinarie skrivtid (ms, två försök) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 19.23 | 1.73 | 1.52 | 657.1–659.1 | 631.766 / 631.838 |
| 2 | 37.55 | 3.25 | 2.98 | 674.6–674.9 | 680.019 / 631.440 |
| 4 | 57.99 | 4.53 | 5.40 | 750.7–753.6 | 933.422 / 933.216 |
| 8 | 52.30 | 3.85 | 4.39 | 1878.3–1905.1 | 2140.911 / 2040.106 |

Global sammanräkning av läsjämförelserna, med skilda observationsserier:
- 20k kort: båda metoder tillsammans 480/480 matchade, 0 nekade, 0 ej påbörjade.
- 200k kort: shared 240/240 matchade, 0 nekade/ej påbörjade; serialiserad 112/240 matchade, 16 nekade, 112 ej påbörjade, alla nekade vid 4/8. Sammanlagd verdict `inconclusive_denial` trots grön workflow. Beräkna inga speedup-kvoter för dessa ofullständiga serialiserade 4/8-försök och tillskriv inte en specifik felorsak utan mätning.
- 200k utökad: shared 960/960 matchade, 0 nekade/ej påbörjade, samtliga 30 läsarinstanser färdiga och 120 milstolpar. Fyra gav 256/256 matchade och åtta 512/512. Fyra högst genomströmning i alla tre jämförelser; i utökad 200k ca 23 % högre matchad genomströmning än åtta, med lägre observerad försöks-P95 och mindre individuell spridning. En/två gav lägre latens men också lägre genomströmning i de större försöken.

Samtidig normal administration: [20k writer #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49838429097) och [200k writer #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49840731830). Varje storlek: 8/8 ordinarie rotationer, 120/120 föregående matchningar, 30/30 uttryckliga gamla post-commit-nekanden och 32/32 matchningar med godkänd ersättningsgeneration. Varje rotationsvåg: 30 matchade + 30 nekade + 180 ej påbörjade = 240 schemalagda; 60 överlappande externa anropsfönster. Läsaren stoppas vid första nekande. Ingen sådan förfrågan klassificerades som påbörjad efter observerad skrivarretur; de separata efterkontrollerna är beviset för gamla läsarens nekande efter slutförd rotation. Måtten är inte exakt intern låsordning eller kontinuerlig last. Ingen krasch, SLA, kundlast eller produktionslatens sluts härifrån. Äldre lokala 200k-resultat redovisas separat i [experimentloggen](PRIVATE_PROPERTY_SHARED_LEDGER_EXPERIMENT.md); olika maskiner får inte blandas till en mätserie.

## 3. Resursdimensionering – vad vi vet och inte vet

Tidigare [#1466 CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49389887478) (job 152010903528) mätte oberoende privata snapshots i en tidigare, icke-autentiserad, syntetisk läsarprob med två korta vågor per nivå. Vid 200k var processens peak RSS ungefär 31.5 / 31.8 / 32.4 / 33.3 MiB och den sekventiella initieringen 1.64 / 3.27 / 6.56 / 13.14 s vid 1/2/4/8. Det är ett processmått, inte per-läsarminne, containerbudget, page-cache eller nuvarande signerade läsarvägens resursmätning. Byggar-/referensminne kan ingå olika; se [offline-prestandaprotokoll](PRIVATE_PROPERTY_PYTHON_OFFLINE_PERFORMANCE.md). Därför väljer vi inte 512 MiB/2 GiB/4 GiB, vCPU-tal, repliker, kvot, HTTP-deadline eller Azure-plan från detta.

För den föreslagna single-process-kandidaten utgår den **logiska diskmodellen** från en gällande källprojektion på P bytes och N privata verifierade kopior. Projektionen och kopiorna ensamma upptar logiskt (1+N) × P; vid N=4 blir det 5P, inte hela indexets diskbehov. Därtill kommer kataloger, manifest, ledger, eventuell journal, temporära filer och separat uppmätta bygg-/växlingsgenerationer; diskblock, cache och eventuell temporär katalog på olika filsystem måste mätas där de faktiskt finns. Räkna inte okänd ytterligare generation som noll; mät peak i livscykel innan någon kapacitet tilldelas. Ingen samlagd minnes-/diskbudget eller kostnadsprognos är verifierad i detta skede.

**Avgränsning för nästa syntetiska resursprov (föreslagen, ännu ej implementerad):**
- Behåll 200-raders snabb CI-profil och separat bekräftad 200 000-raders huvudprofil. Begär 1/2/4/8 nivåer för jämförelsen, två omgångar vid 200k med samma ordning och balanserade fyra referensfrågor (åtta oberoende frågor per läsare). För kandidatens nästa test begränsa normalt samtidigt läsarantal till fyra; åtta enbart diagnostisk matris. Inget riktigt index, hemlig key, nätverksanrop eller Azure. Återanvänd exakta signerade lokala fixture- och referensgrindar, inga runtimepolicyändringar.
- Kör byggfas och färdigbyggd läsfas i separata normala processer; ny läsprocess per nivå/upprepning så att high-water inte ärvs. Mät byggtid och peak separat, warmup/admission och läsarbete, peak/current process RSS, CPU (user/system), väggtid, logiska filbytes och faktiskt allokerade block för källa/privata kopior/temp/journal, ledigt utrymme och städning. Dokumentera mätmiljön: Linux, CPU/affinitet, minnesgräns om tillgänglig, filesystem samt cgroup-minnesmätning där den faktiskt kan tillskrivas provet; annars okänd. Ingen tolkning av process-RSS som hela containerbehovet. Separat normal read/write resursfas först när läsprofilens redovisning stämmer.
- Rapportera per fas och per nivå med exakta antal, resultatparitet, all normal deny/unattempted och cleanup. Låt mismatch, ofullständiga mätfält (utom uttryckligen otillgängliga OS-mått), oavslutad läsare, oväntad ledgerändring/artefakt eller resursfel blockera kapacitetsutvärdering. För rapporterad timeout/nekande markera ofullständigt, aldrig throughput från uteblivet arbete. Använd redan verifierad frozen dependency gate, read-only repo och separat explicit main-only synthetic workflow; föreslagen yttre jobbudget 30 min, inte en applikationsdeadline eller ändring av SQLite-timeout. Ingen provning med avsiktliga processavbrott eller låsmanipulation i denna uppföljning.
- Efter verifierad mätserie: beräkna observerad minnes-/diskbudget för en fyraläsarinstans inklusive uppstart/cleanup, ange tydligt säkerhetsmarginal som **förslag** och pröva den separat med normal ändlig last. Riktiga nationella datasetstorlekar, samtidiga kundmönster, HTTP-kölängd, per-tenant quota, faktisk transport/backpressure, nätverk/IO och molnpris kräver separat verifiering. Extrapolera inte linjärt från 200k till 290 kommuner eller från antal läsinstanser till antal kunder.

## 4. Produktionsgrindar och nästa utvecklingsordning

| Grind | Status | Nästa konkreta verifiering |
| --- | --- | --- |
| Syntetisk lokal referensparitet och ändlig normal shared-läs-/skrivmatris | Verifierad inom respektive fixture | Behåll regressioner och separata utfallsräknare. |
| Val av kandidatkonfiguration | Rekommendation, inte driftbeslut | Fyra oberoende läsare för fortsatt syntetisk utvärdering. |
| Fasvis RSS/CPU/disk/initialisering/cleanup i signerad väg | Återstår | Implementera resursprovet i §3 i separat test-PR, CI, sedan 200k main-run. |
| Ändlig normal read/write under resursgräns; långvarig writer-fairness; återställning | Delvis verifierat normalförlopp, övrigt öppet | Mät normal ändlig last med bevarade gränser och utvärdera tillgänglighet/återställningskrav separat. Verkligt abrupt administrativt avbrott under aktiv läsning är inte verifierat; tidigare sekventiella avbrottsfall och kontrollerad rollback ersätter inte detta. Inget nytt sådant prov beställs här. |
| Extern tillitsrot, signerad nyckellivscykel och ledger/snapshot-custody | Offline-fixtures; externa kontroller återstår | Bedöm faktisk betrodd lagring, identiteter, rollback/återställning och driftansvar separat, utan att försvaga kontroller. |
| Faktisk kundidentitet, produktbehörighet, transport och resursbegränsning | Syntetiska kontrakt; produktion ej verifierad | Följ [HTTP-grindar](PRIVATE_PROPERTY_HTTP_SECURITY_REVIEW.md) samt [auth/runtime-grindar](PRIVATE_PROPERTY_AUTH_RUNTIME_DECISION_GATES.md); ingen runtime eller endpoint vald. |
| Riktig data, rättigheter, Azure-identitet/nätverk och nationell release | Separat godkännande krävs | Bekräfta källa/rättigheter/gallring, dedikerad least-privilege läsidentitet, nätverks-/runtimeval och faktisk kostnad före provisionering eller kundpublicering. |

Detta är en dokumenterad rekommendation till projektägaren för nästa testnivå. Första konkreta arbetssteget efter merge: implementera den isolerade resursproben enligt §3; sedan verifiera loggar och besluta om nästa normala resurs-/lifecycle-test. Inga ändringar av kod, arbetsflöden, åtkomst, produktionsdata eller säkerhetspolicy har gjorts i denna dokumentations-PR. De tidigare datakällestatus- och dataöversiktsfilerna lästes, men ändras inte eftersom inga datakällor, dataflöden, datarättigheter eller produktionsfunktioner förändras.
