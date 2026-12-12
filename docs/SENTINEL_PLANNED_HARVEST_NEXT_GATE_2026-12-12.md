# Sentinel och planerade avverkningspolygoner – återstart efter arkivpilot (2026-12-12)

## Frågan

Kan Skogsspan ge en källspårbar bedömning av **observerad skogsförändring inom en planerad avverkningspolygon**, baserat på Sentinel-1/2 före- och efterobservationer? Det är **ännu inte verifierat**. En anmälan är inte en utförd avverkning och Sentinel-metadataträffar är inte pixelbaserad förändringsdetektion.

## Verifierat nuläge (main)

- Diskbaserad arkivpilot: nationell fristående read-only återställningskontroll lyckades för 134 807 planerade och 1 385 498 utförda referensrader, båda referenshashar matchade, 200,16 s. Efter PR #1313 passerade användarens Windows-test 7/7 och Snapshot storage/Customer UI-kontroller rapporterades gröna. Steg 1–8 av 9 verifierade; nästa daterade avverkningsleverans saknas fortfarande för steg 9.
- Metadata-only femhändelsepilot: 488 Sentinel-1/2 STAC-items grupperades i 451 förvärvsgrupper, och footprint-unionen täckte de fem valda polygonerna enligt granskad artifact [körning #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095). Det bevisar tillgänglighet i katalogen, inte användbara pixlar, förändring eller avverkning.
- Senare CDSE/OpenSearch-diagnostik: känd-item geografisk positiv kontroll har vid en senare körning lyckats, men originalpolygonfråga gav GET-transportfel och POST HTTP 200 HTML. Grova 100/500/2 000 m-förenklingar ändrade polygonens area kraftigt och får inte ersätta originalet. PR #1274 lade till DP 2 m och precision grid 1 m med 15-anropsbudget; dess **liveutfall är inte verifierat i överlämningen**. Se [metod](SENTINEL_STAC_GEOGRAPHIC_SIZE_SERIES.md), [tidigare diagnostik](SENTINEL_PLANNED_HARVEST_STAC_PILOT.md).
- Ingen Sentinel-raster-/pixeljämförelse, kvalitetsmaskad NDVI/NBR/SAR-tidsserie, oberoende referensbaserad klassificering eller kundsignal är verifierad. Skogsstyrelsens utförda-avverkning-lager är till stor del satellitbaserat och får inte användas som oberoende facit.

## Rekommenderad arbetsordning och grindar

1. **Verifiera återstående STAC-transport och geometri utan pixelåtkomst.** Kör befintliga manuella [Sentinel STAC geographic size series](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-geographic-size-series.yml) på main med `confirm_metadata_only=true`. Ingen automatisk dispatch från denna utvecklingsinsats. Läs artifactens 15 försök, känd-item-kontroll, GET/POST-status, 2 m/1 m-kandidater och geometrisk areal-/symmetrisk-differens. Fullständigt svar och bevarad geometri är grind; HTML, timeout, trunkerad katalog och 0 träffar vid ofullständig sökning är **inkonklusiva**.
2. **Återanvänd de fem verifierade anmälningspolygonerna som pilotkohort**, inte en ny nationell monitor. Kontrollera aktuell snapshot-/källdigest, polygonernas giltighet, `Inkomdatum` och status, samt giltig tidsankare. `Inkomdatum + 42 dagar` är bara provisorisk tidigaste möjlig start, aldrig faktiskt avverkningsdatum.
3. **Välj ett före-/efterpar per polygon och sensor** från kompletta STAC-items med acquisition-tid och geometriöverlappar. Redovisa par och tidsluckor; Scene-level cloud cover räcker inte för optisk pixelkvalitet. Sentinel-1 SAR och Sentinel-2 L2A ska behandlas separat innan fusion.
4. **Separat beslut före någon asset-/rasterhämtning:** granska Copernicus-produktens faktiska tekniska åtkomst, kvoter, beräknad bytes-/kostnadsbudget, tekniskt lagrings- och raderingskontrakt, och kommersiella rättigheter/kundvisning var för sig. Första rasterpiloten bör vara ett fåtal daterade scener, i minne eller kontrollerad temporär yta utan kundpublicering.
5. **Vid framtida godkänd pixelpilot:** maska moln, skugga, snö, nodata och för liten giltig pixelandel. Beräkna versionsmärkta före-/eftermått (exempelvis NBR/NDVI för Sentinel-2, backscatterförändring för Sentinel-1) i och utanför polygon samt tidsstabilitet, med kontrollområden. Redovisa `baseline_unavailable`, `insufficient_observation`, `candidate_change` och först vid oberoende stöd `corroborated_change`. `no_detected_change` kräver två jämförbara och kvalitetsgodkända observationer.
6. **Oberoende kontroll:** jämför mot tidsatta flygbilder/ortofoton eller verifierad fältevidens och explicita stabila kontrollområden; använd det satellitbaserade lagret för utförda avverkningar endast som svag stödjande kandidat. Mät falsklarm, missar, detektionsfördröjning och observerbarhet separat.

## Säkerhetsprinciper

Ingen ny baslinje genererar historiska larm. Ofullständig källtäckning innebär varken borttagning, `no_change` eller negativt facit. Bevara originalgeometri, källhistorik och alla analysversioner; härledda förändringsresultat är separata observationer. Den regionala produktionsmonitorn förblir stoppad på grund av Skogsstyrelsens nätverksproblem. Denna uppföljning utför **ingen** asset-/pixelhämtning, Azure-/Supabase-write, kundpublicering eller återstart.

## Nästa konkreta arbetssteg

Starta och granska **ett** befintligt metadata-only-workflow enligt steg 1. Om proveniensen, geometrierna eller svaren inte är kompletta, fortsätt transportdiagnostiken i separat PR och gå inte vidare till pixlar. När STAC-grinden är verifierad, förbered en avgränsad fempolygon-före/efter-matris och ett separat pixelpilotbeslut.