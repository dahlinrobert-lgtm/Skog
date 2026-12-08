# Sentinel – design för retrospektiv referenskohort

**Status:** Design och read-only kandidat-inventeringsverktyg implementerat och mergat via PR #1156. Det faktiska offline-artifactet från den verkliga arkivkedjan är ännu inte genererat. Ingen pixelanalys, modellträning eller kundsignal ingår.

## Syfte

Bygga ett reproducerbart historiskt underlag för att förstå hur Sentinel-1 och Sentinel-2 ser ut före och efter rapporterade avverkningar. Historiken ska användas för metodutveckling och kalibrering när aktuellt facit ännu saknas mellan Skogsstyrelsens uppdateringar av lagret för utförda avverkningar.

Referenslagret är inte ett perfekt eller helt oberoende facit. Det är en blandning av satellitbaserad detektion, manuell granskning och andra/okända uppgiftskällor. Referensens ursprung måste därför följa med varje observation och styra hur den får användas.

## Verifierat befintligt underlag

- `data/completed_latest.json` innehåller 1 631 objekt inom Gräsmyr-konfigurationen: 10 km radie kring 63.74646, 19.66455.
- Snapshotens `checked_at` är 2026-12-08T16:48:29.936797Z. Den är en avgränsad lokal snapshot, inte ett nationellt urval.
- Den kompakta latest-filen innehåller attribut och `geometry_sha256`, men inte rå geometri. Full geometri finns i det befintliga full-/deltaarkivet `data/snapshots/completed_*.geojson.gz` och måste rekonstrueras via `scripts/completed_snapshot_store.py`.
- En ny read-only audit ska kontrollera att latest-filens antal, scope, snapshot-tid, ID-mängd och geometrihashar stämmer med rekonstruerat arkiv innan några kandidater skapas.
- Källkategorier i snapshoten: Förändringsanalys 1 048; Bildanalys 517; Uppgift saknas 64; SKS annan uppgift 1; Extern uppgift 1.
- 318 objekt har Sentinel-2-liknande värden i både `Forebild` och `Efterbild`, men dessa utgör endast fyra unika bildpar. De 318 objekten är därför inte 318 oberoende bildpar eller oberoende tidsförsök.
- Skogsstyrelsens produktbeskrivning anger att metoden före 2022 var en blandning av automatisk detektion och manuell granskning, medan detektion från 2022 är helt automatisk. Lagret omfattar inte oanmälda avverkningar eller avverkningar under 0,5 ha och kan ha felaktiga detektioner.

## Referensetiketter och tillåten användning

| KallaDatum | Antal i snapshot | Klassning i kohorten | Tillåten användning |
|---|---:|---|---|
| Förändringsanalys | 1 048 | Svag satellitbaserad etikett | Metodutveckling och jämförelse, inte oberoende facit |
| Bildanalys | 517 | Svag satellitbaserad etikett | Metodutveckling och jämförelse, inte oberoende facit |
| Uppgift saknas | 64 | Källursprung okänt | Behåll som separat stratum; anta inte att de är manuellt verifierade |
| SKS annan uppgift | 1 | Potentiellt annan källa, ej verifierad | Kandidat för oberoende kontroll först efter proveniensverifiering |
| Extern uppgift | 1 | Potentiellt extern källa, ej verifierad | Kandidat för oberoende kontroll först efter proveniensverifiering |

Även om produktbeskrivningen säger att `Uppgift saknas` ofta avser datum som personal registrerat ska denna kategori inte automatiskt uppgraderas till oberoende facit. De två posterna med annan/extern uppgift är för få och deras underlag är ännu inte verifierat.

## Datumsemantik

- `Avvdatum` är Skogsstyrelsens rapporterade avverkningsdatum enligt produktbeskrivningen.
- Det är inte nödvändigtvis exakt starttid för avverkningen eller dagen då satellitförändringen först blev synlig.
- Råvärdet i epoch-millisekunder ska bevaras. Härled både UTC-tid och datum i Europe/Stockholm separat.
- `Arendear` är ärendets registreringsår och får inte ersätta `Avvdatum`.
- `Forebild` och `Efterbild` är gamla respektive nya bilder i källans skillnadsanalys. Deras råvärden ska bevaras oförändrade. Parsade datum/tile är endast kandidater tills varje bildreferens har verifierats mot officiell STAC-metadata och geometri.

## Analysenheter och urvalsregler

1. **Bildpar är en klusternivå.** Poster som delar exakt `Forebild` + `Efterbild` får inte slumpmässigt delas mellan träning och test. Annars riskerar samma bildpar och närliggande geografiska kontext att läcka mellan mängderna.
2. **Polygon är en underordnad observation.** Flera avverkningspolygoner kan dela samma bildpar och tile. Redovisa både antal polygoner och antal unika bildpar/acquisitions.
3. **Tidssplit ska respekteras.** Separera helst testperioder eller hela bildpar som inte förekommer i träningsmängden.
4. **Geografisk spridning ska kontrolleras.** Urval av 1–2 polygoner per bildpar ska göras först efter att geometrierna rekonstruerats och granskats. Arealstratifiering och geografisk spridning ska dokumenteras.
5. **Negativa kontroller saknas.** Frånvaro i Skogsstyrelsens utförda lager är inte ett säkert negativt utfall, eftersom lagret har minsta areal, anmälningsurval, säsongsuppehåll och kända fel. Kontrollpolygoner behöver väljas och etiketteras med separat evidens.

## Faser

### Fas A – read-only kandidat-inventering

- Rekonstruera senaste kompletta utförda-avverkningstillståndet från full-/deltakedjan.
- Verifiera scope, snapshot-tid, feature-ID:n och geometrihashar mot `completed_latest.json`.
- Kontrollera geometrier och datumvärden.
- Skapa ett kandidatmanifest med källkategori, metodregim, rapporterat datum, bildreferenser och geometrihash. Rå geometri kopieras inte till manifestet.
- Redovisa unika bildpar och klusterstorlekar.
- Ingen nätverksfråga, rasterhämtning, Azure-write eller publicering.

### Fas B – verifiera referensbildernas metadata

Det finns redan `scripts/probe_sentinel_historical_stac_metadata.py` och ett manuellt workflow som söker fem unika före-/efter-referenser mot Sentinel-2 L1C/L2A. Nuvarande status `candidate` är inte en verifierad matchning. En godkänd matchning kräver fullständigt Item-ID, collection, acquisition datetime, MGRS-tile och geografisk förenlighet med källans polygoner. Noll träffar får inte tolkas som att observation saknas; flera träffar är tvetydiga. Endast STAC JSON-metadata får hämtas i denna fas.

### Fas C – pixelbaserad metodpilot

Först efter separat beslut om asset-/rasteråtkomst, lagringsplats, API-kvoter och kommersiella villkor:
- analysera före-/efterobservationer med pixelbaserad kvalitetsmaskning,
- testa Sentinel-1 och Sentinel-2 separat och kombinerat,
- redovisa otillräckliga observationer separat från ingen förändring,
- utvärdera precision, recall, falsklarm, minsta detekterbara yta och detektionsfördröjning.

### Fas D – framtida bevakning och återkoppling

När ett nytt sannolikt avverkningsfall upptäcks ska det ligga kvar som obekräftat. När ett senare officiellt lager publiceras kan händelsen få en ny evidens-/bekräftelsestatus. Historiska larm eller tidigare modellresultat skrivs inte om; nya källobservationer och omklassificeringar blir separata historiska händelser.

## Säkerhets- och historikprinciper

- Ingen första baslinje får skapa historiska larm.
- Ofullständiga arkivkedjor eller saknade delta-baslinjer stoppar kandidatbygget.
- Frånvaro i ett senare källuttag är inte bevis på borttagning eller att avverkning inte skett.
- Originalsnapshotar och råa attribut/geometrier bevaras oförändrade.
- Kandidatmanifestet är en härledd analysprodukt och innehåller källreferenser, hash och versionsuppgifter.
- Ingen pixelanalys, modellträning, Azure-write eller kundpublicering sker i fas A eller B.

## Nästa steg

1. PR #1156 är mergad och dess offline-audit- samt snapshot storage-testkontroller före merge är godkända.
2. Kör det manuella offline-workflowet från main och granska artifact mot 1 631-posterna och full-/deltakedjan.
3. Därefter krävs separat uttryckligt klartecken för befintlig metadata-only STAC-probe för de fem unika bildreferenserna.
4. Efter metadata- och geometri-matchning väljer vi ett litet, geografiskt spritt urval för eventuell pixelpilot.
