# Sentinel – preliminär granskning av referenslagret för utförda avverkningar

**Kontrolldatum:** 2026-12-07  
**Underlag:** `data/completed_latest.json` från `main`, snapshotens `checked_at=2026-12-02T19:26:31.876283Z`.  
**Källa:** Skogsstyrelsens `GeodataportalVisaUtfordavverkning/MapServer/1`.  
**Status:** Deskriptiv kontroll av befintligt arkiverat urval. Fältsemantiken har verifierats mot Skogsstyrelsens produktbeskrivning; exakt händelsetid och matchning till planerade anmälningar återstår.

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


## Verifierad fältsemantik och explorativ bilddatumprofil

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

