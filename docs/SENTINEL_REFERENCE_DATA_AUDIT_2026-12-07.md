# Sentinel – preliminär granskning av referenslagret för utförda avverkningar

**Kontrolldatum:** 2026-12-07  
**Underlag:** `data/completed_latest.json` från `main`, snapshotens `checked_at=2026-12-02T19:26:31.876283Z`.  
**Källa:** Skogsstyrelsens `GeodataportalVisaUtfordavverkning/MapServer/1`.  
**Status:** Deskriptiv kontroll av befintligt arkiverat urval. Datumsemantik och koppling till planerade anmälningar är inte verifierade.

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
