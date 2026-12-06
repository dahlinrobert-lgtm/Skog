# Sentinel – preliminär granskning av referenslagret för utförda avverkningar

**Kontrolldatum:** 2026-12-07  
**Underlag:** `data/completed_latest.json` från `main`, snapshotens `checked_at=2026-12-02T19:26:31.876283Z`.  
**Källa:** Skogsstyrelsens `GeodataportalVisaUtfordavverkning/MapServer/1`.  
**Status:** Deskriptiv kontroll av befintligt arkiverat urval. Fältsemantiken har verifierats mot Skogsstyrelsens produktbeskrivning; koppling till planerade anmälningar och exakt händelsetid är inte verifierade.

## Omfattning och täckning

- Snapshoten omfattar 1 631 objekt inom den befintliga Gräsmyr-konfigurationen: punkt 63.74646, 19.66455, radie 10 000 meter (WGS84).
- Detta är inte ett nationellt urval och får inte generaliseras till nationell täckning.
- Snapshoten är daterad 2026-12-02. Den är en sparad källobservation, inte en livekontroll den 2026-12-07.

## Observerade fältvärden

| Fält | Observation i snapshoten | Tolkning som är tillåten nu |
|---|---:|---|
| `Avvdatum` | 1 631/1 631 ifyllda; numeriska epoch-millisekunder; UTC-år 2001–2026 | Källans datumfält kan analyseras som tidsvärde, men får inte ännu kallas faktiskt avverkningsdatum utan fältdefinition |
| `KallaDatum` | 5 kategorier: Förändringsanalys 1 048; Bildanalys 517; Uppgift saknas 64; SKS annan uppgift 1; Extern uppgift 1 | Källklassificering som sannolikt beskriver datum-/underlagsmetod; exakt definition behöver bekräftas |
| `Forebild` | 1 621 ifyllda, 208 distinkta värden | Före-bildsreferenser/identifierare; inte i sig verifierade acquisition timestamps |
| `Efterbild` | 1 621 ifyllda, 202 distinkta värden | Efter-bildsreferenser/identifierare; inte i sig verifierade acquisition timestamps |
| `Arendear` | Finns i samma features | Ärendeår; ska hållas åtskilt från `Avvdatum` |

### Viktig avvikelse

Året i `Avvdatum` skiljer sig från `Arendear` för 1 380 av 1 631 objekt (84,61 %). Endast 251 objekt har samma år. Detta visar att fälten inte är utbytbara och att `Arendear` inte får användas som ersättning för `Avvdatum` eller tvärtom. Avvikelsen bevisar inte i sig att något av fälten är fel; fältens definitioner och tidsmässiga relation måste hämtas från källans metadata/dokumentation.

Exempel ur snapshoten visar bland annat ärendeår 2002 med `Avvdatum` 2003-08-10 och ärendeår 2016 med `Avvdatum` 2017-06-30T22:00Z. Källans tidszon-/datumprecision behöver också verifieras innan tidsdifferenser räknas.

## Konsekvens för Sentinel-kalibrering

1. Använd inte `Avvdatum` som ett verifierat faktiskt startdatum ännu.
2. Använd inte `Arendear` som händelsedatum.
3. Bevara `KallaDatum`, `Forebild` och `Efterbild` tillsammans med råvärden och snapshotversion.
4. Verifiera fältdefinitioner och datumprecision mot ArcGIS-lagermetadata och Skogsstyrelsens dokumentation/källägare.
5. Matcha först därefter utförd-avverkning-objekt mot planerad anmälan med både geometri och tidsmässig rimlighet. Närhet ensam räcker inte.
6. Den nuvarande Gräsmyr-snapshoten kan användas för metodtest, men inte som nationell referens eller som bevis för att alla planerade anmälningar senare blir utförda.

## Avgränsning

Ingen extern hämtning, rasterhämtning, pixelanalys, Azure-write, schemaläggning, larm eller kundvisning utfördes i denna kontroll. Ingen källfil eller originalobservation ändrades. Beräkningarna gjordes på den befintliga `main`-snapshoten.


## Officiell fältsemantik och produktens kvalitetsbegränsningar (verifierat 2026-12-07)

Skogsstyrelsens produktbeskrivning (2026-01-13) definierar `Arendear` som år då anmälan/ansökan registrerades, `Avvdatum` som datum för avverkning och `KallaDatum` som ursprung för avverkningsdatumet. Vid `Uppgift saknas` är det vanligen Skogsstyrelsens personal som registrerat datumet. `Forebild` och `Efterbild` är namnen på gammal respektive ny bild i skillnadsanalysen. Därmed är den tidigare observerade skillnaden mellan `Arendear` och `Avvdatum` för 1 380 objekt förväntad i den meningen att fälten avser olika händelser; den ska inte beskrivas som en avvikelse eller felprocent.

Produkten består av områden avverkade enligt skillnadsanalys i satellitbilder. Skogsstyrelsen beskriver att analys har använts sedan 2003; före 2022 detekterades drygt hälften automatiskt och resterande granskades manuellt, medan det från 2022 sker helt automatiskt med potentiellt snabbare resultat men större osäkerhet. Vintertid hämtas inga nya satellitbilder och lagret uppdateras därför inte. Oanmälda avverkningar och avverkningar under 0,5 ha visas inte. Produkten anges vara vägledande och olämplig att direkt använda för utvärderingar/statistik; felaktiga detektioner kan förekomma, särskilt i lövdominerad skog. Kopplingen mellan utförd avverkning och anmälan/ansökan gjordes manuellt före 2022 och automatiskt från 2022.

**Metodbeslut:** behandla `Avvdatum` som källans rapporterade avverkningsdatum med `KallaDatum` som proveniens, men inte som exakt ground-truth för startögonblicket eller första synliga förändring. Kalibreringen ska redovisa metodregim, källkategori, minsta areal, anmälningsurval, vinteruppehåll och detektionsosäkerhet. Datum-/scen-ID-konventionen i `Forebild`/`Efterbild` och dess relation till `Avvdatum` återstår att verifiera.

Källa: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf (2026-01-13, s. 2–3).


## 2026-12-07 – Explorativ jämförelse mellan Avvdatum och bildnamn

En strikt, begränsad datumextraktion har gjorts på befintlig Gräsmyr-snapshot. Endast tydliga datumformat i bildnamnen har tolkats (`YYYY-MM-DD` i Sentinel-liknande namn samt `YYYYMMDDT...` i Sentinel-produktnamn); övriga äldre/okända namn lämnades oparsade. Epoch-värdet i `Avvdatum` jämfördes med kalenderdatum i Europe/Stockholm. Detta är en explorativ kontroll av namnmönster, inte en verifiering av bildernas faktiska acquisition metadata.

- `Bildanalys`: 517/517 objekt har ett datum som kunde läsas ur `Efterbild`; i 516/517 fall matchar `Avvdatum` det datumet i Europe/Stockholm.
- `Förändringsanalys`: 151 objekt har ett datum som kunde läsas ur `Efterbild`; i 149/151 fall matchar `Avvdatum` det datumet i Europe/Stockholm.
- `Förändringsanalys`: i 67 objekt där både `Forebild` och `Efterbild` hade tydligt extraherbara datum ligger `Avvdatum` i Europe/Stockholm inom det inklusiva datumintervallet mellan dessa två bildnamn.
- Ett fåtal undantag finns. Namnformaten är blandade och äldre ID:n kan inte tolkas med dessa enkla regler.

**Arbetshypotes, inte fastslagen regel:** `Avvdatum` verkar ofta sammanfalla med datumet i `Efterbild`, särskilt för `Bildanalys`. För vissa förändringsanalysobjekt ligger det i stället vid eller inom före-/efterbildsintervallet. Vi får därför inte automatiskt anta att `Avvdatum` alltid är efterbildens förvärvsdatum eller exakt avverkningstid.

**Nästa verifiering:** slå upp ett representativt urval av `Forebild`/`Efterbild` mot officiell Sentinel-2-produktmetadata (acquisition time, tile/product ID), och kontrollera om före-/efterbilderna verkligen representerar oförändrat respektive förändrat tillstånd för polygonen. Först därefter kan bildparet användas som ett observerat tidsintervall i historisk kalibrering.

