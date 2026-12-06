# Sentinel-baserad skogsförändringsbevakning – teknisk förstudie

**Datum:** 2026-12-06  
**Status:** Förstudie och avgränsning – ingen ny produktionshämtning eller bildanalys genomförd  
**Geografisk pilot:** Utvalda kommuner och/eller län i Sverige. Exakt urval ska beslutas och versionshanteras innan pilotkörning.

## Sammanfattning

Copernicus Sentinel-1 GRD och Sentinel-2 L2A är förstahandskandidater för att komplettera Skogsstyrelsens årliga satellitbaserade underlag. Sentinel-data har fri, full och öppen åtkomst enligt Copernicus rättsliga användningsvillkor, även för bearbetning, kombination och kommersiella härledda tjänster, med föreskriven källangivelse när data kommuniceras eller distribueras. Detta gäller Sentinel-data och ska inte generaliseras till allt material, alla tjänster eller all programvara i Copernicus Data Space-portalen.

Skog-repot har redan en fungerande, read-only STAC-katalogfråga för `sentinel-1-grd` och `sentinel-2-l2a` i `scripts/monitor.py`. Den nuvarande regionala monitoreringen använder dock ett Gräsmyr-centrerat 10 km-sökområde och lagrar kompakta scenmetadata. Den laddar inte ned satellitbilder och utför ingen pixelbaserad förändringsanalys. Den befintliga anslutningen ska därför ses som katalog-/metadataåtkomst, inte som en implementerad skogsanalystjänst.

## Verifierat nuläge i repot

- `scripts/monitor.py` anropar CDSE STAC `https://stac.dataspace.copernicus.eu/v1/search` för `sentinel-1-grd` och `sentinel-2-l2a`.
- Katalogsökningen följer STAC `rel=next`-pagination, deduplicerar scen-ID:n och sparar förvärvstid och publiceringstid separat.
- `data/scene_index.json` används för att skilja första baslinjen från senare nytillkomna katalogposter.
- Monitorens geografiska konfiguration hämtas från `config/area.json`; README anger att den aktuella omfattningen är Gräsmyr med 10 km radie.
- Scenernas `eo:cloud_cover` är scenmetadata och kan inte användas som molnandel för den exakta kommunytan eller enskild avverkningspolygon.
- `data-platform/config/sources.yml` registrerar Copernicus Sentinel som befintlig källa med daglig katalogkontroll och villkorad rättighetsstatus för Sentinel-data.

## Kompletterande kontroll: finns kommungeometrier redan i projektet?

Kontrollerat mot `main` den 2026-12-06:

- `data-platform/reference/municipality_codes_scb_2026.csv` finns och innehåller SCB:s versionshanterade 2026-förteckning med 290 kommunkoder, kommunnamn, referensår, källa, URL och CC0-licens. Den innehåller **ingen geometri**, koordinat eller polygon.
- `scripts/build_ortnamn_search_index.py` använder SCB-filen som kod-/namnkorsreferens för Lantmäteriets Ortnamn-GeoPackage. Ortnamn-geometrierna är punkter/etikettpositioner och får inte tolkas som kommungränser.
- `scripts/export_ortnamn_municipality_reference.py` exporterar ortnamnsobjekt per kommun från samma punktbaserade GeoPackage; inte kommunpolygoner.
- `data-platform/config/sources.yml` har en generell SCB-post för öppna data/statistik-API, men ingen verifierad separat post eller lokal fil för SCB:s kommungränspolygoner.
- Befintliga Lantmäteriet Fastighetsindelning-paket är kommunvis fastighets-/registergeometri. De är inte i sig ett verifierat administrativt gränslager och får inte användas som kommunpolygoner utan separat produkt-/lagervalidering.
- En tidigare audit anger uttryckligen att nationell kommungräns-/adjacensdata inte användes. Detta bekräftar att sådan geometri inte redan var tillgänglig i den granskade auditkedjan.

**Slutsats:** SCB:s kodregister finns, men någon verifierad kommun- eller länsgränsgeometri har inte hittats i GitHub `main` vid denna riktade sökning. Detta är inte ett bevis på att ingen kopia finns i OneDrive eller annan extern lagring; den behöver i så fall hittas och kontrolleras separat innan återanvändning.

**Nästa steg:** inventera eventuell befintlig SCB-/Lantmäteriet-administrativ geometri i OneDrive/lagringsinventeringen. Om ingen lämplig versionerad geometri finns, hämta SCB:s officiella kommun- och länsindelning som en separat read-only referens med originalfil, hämtningstid, CRS, lager, feature counts, kommunkodsmatchning, geometri-QA och kontrollsumma. Bevara SCB-kodregistret oförändrat och länka geometrierna via fyrsiffrig kommunkod.

## API- och tjänsteval

Föreslagen ordning:

1. **CDSE STAC API** för sökning/inventering av scener och metadata över avgränsade kommun-/länsytor och tidsintervall.
2. **Direkt dataåtkomst (t.ex. COG/S3/OData där tillämpligt)** för kontrollerad hämtning av de assetar som faktiskt behövs.
3. **openEO eller Sentinel Hub Processing API** för att utvärdera serverbaserad bearbetning, statistik och mosaiker utan att först ladda ned hela produktarkiv till vår egen miljö.
4. **Azure** först när datavolymer, lagringsmodell och nödvändiga rättigheter är kända. Ingen ny Azure-container eller skrivning ingår i denna förstudie.

CDSE dokumenterar STAC, OData, Sentinel Hub och openEO som separata API-/bearbetningsvägar. Gratisnivån har resurskvoter och begränsningar; datans öppna licens innebär inte obegränsad API-kapacitet eller kostnadsfri obegränsad bearbetning. Kvoter ska mätas mot den faktiska användningen och aktuella villkor innan skalning.

## Föreslagen analysstrategi

### Sentinel-1 GRD – primär förändringssignal

- Undersök konsekventa tidsserier av VV/VH-backscatter och relevanta geometriska/observationsvillkor.
- Jämför observationer med säsongs- och väderrelaterad variation; fukt, snö, tjäle, vind och geometri kan påverka signalen.
- Bedöm förändringssignaler inom planerade avverkningspolygoner och i en separat yta för möjliga oanmälda förändringar.
- Sentinel-1 är inte i sig ett bevis på avverkning. En signal ska bli en kandidatobservation med osäkerhet, inte ett definitivt kundlarm.

### Sentinel-2 L2A – kompletterande optisk signal

- Använd moln- och skuggmaskning på pixelnivå, inte enbart scenens sammanfattande molnprocent.
- Testa vegetation-/bränsleindex och spektrala differenser mellan jämförbara observationer.
- Redovisa när användbara observationer saknas på grund av moln, snö, mörker/säsong eller andra kvalitetsproblem.
- Sentinel-2 ska komplettera radar och får inte skapa falsk frånvaro när en observation är oanvändbar.

### Sammanvägning

1. Planerad avverkning används som känd geometri och prioriteringssignal, inte som bevis för utförd avverkning.
2. Sentinel-1 ger en återkommande radarbaserad förändringssignal.
3. Sentinel-2 ger optisk verifiering när observationerna är användbara.
4. Skogsstyrelsens utförda avverkningar och andra oberoende källor används för validering där lämpligt.
5. Resultatet klassas som exempelvis `no_signal`, `candidate_change`, `corroborated_change` eller `insufficient_observation`. Frånvaro av användbar observation får aldrig tolkas som oförändrad skog.

## Geografisk pilot – korrekt avgränsning

Piloten avser skogsavverkning och skogsförändring, inte jaktområden eller älgförvaltning.

- Primär geografisk indelning: kommuner (SCB:s versionshanterade kommunkoder och gränsgeometrier).
- Överordnad gruppering/urvalsram: län.
- Analysobjekt: avverkningsanmälningar, skogsbestånd och förändringspolygoner.
- Exakt kommunurval, länsfördelning, pilotperiod och kontrollurval ska fastställas innan datahämtning.
- Befintliga omnämnanden av 30 jaktområden ska inte återanvändas som pilotgeografi. De tillhör ett annat projektspår.

Kommun- och länsgränser ska användas som sök-/urvalsgeometrier, inte som analysens minsta objekt. För analysen ska satellitraster klippas eller summeras mot relevanta avverkningspolygoner och skogliga maskeringsytor.

## Pilotens mätetal

- Katalogtäckning: antal scener per sensor, kommun och tidsperiod.
- Faktisk observationsfrekvens: antal användbara observationer per kommun/analysyta, separat från satelliternas nominella återkomst.
- Sentinel-2 användbarhet: pixelbaserad andel giltiga pixlar per analysyta.
- Datavolym: antal och storlek för metadata, rasterutdrag, intermediära resultat och arkiverade produkter.
- Bearbetningskostnad: API-kvoter/processing units, exekveringstid och eventuell molnkostnad.
- Förändringskvalitet: precision, recall, falska positiva, fördröjning och minsta detekterbara förändringsyta, uppdelat på säsong och skogstyp där underlag finns.
- Historik: reproducerbarhet med käll-ID, acquisition time, processing baseline, algoritmversion, geometri-/maskversion och checksummor.

## Historik, baslinje och larmregler

- Första kompletta pilotkörningen etablerar baslinje och får inte skapa historiska larm.
- Ofullständiga katalogsökningar eller bearbetningsjobb får aldrig tolkas som att scener eller förändringar har försvunnit.
- Bevara källans scen-ID, collection, acquisition time, publicerings-/ingesttid, processing baseline, relevanta assetreferenser och checksummor.
- Bevara varje analyskörning och dess status. Skilj `not_observed`, `not_processed`, `invalid_observation` och `no_detected_change`.
- Ändrad algoritm, mask eller geometri ska versionshanteras och får inte skriva om tidigare observationer.
- En förändringspolygon är en härledd analysprodukt och ska kunna spåras tillbaka till indata och algoritmversion.

## Licens och drift

Copernicus Sentinel-data har fri, full och öppen användning enligt EU:s Sentinel-villkor, inklusive reproduktion, distribution, offentlig kommunikation, anpassning och kombination, med föreskriven källangivelse. Vid modifierat material ska källangivelsen ange att modifierade Copernicus Sentinel-data ingår och årtal. Villkoren ger inte garanti för datakvalitet eller lämplighet.

Skilj mellan:
- rätt att använda Sentinel-data och härledda resultat,
- teknisk API-kvot och tillgänglighet,
- kostnad för egen lagring och bearbetning,
- licensvillkor för eventuella tredjepartsbibliotek, modeller, kartbakgrunder eller andra kompletterande dataset.

## Beslut och nästa steg

**Rekommenderad teknisk ordning:**

1. Fastställ kommun-/länsurval och versionerade gränsgeometrier.
2. Bygg en separat read-only inventering som frågar STAC för Sentinel-1 GRD och Sentinel-2 L2A över dessa geometrier och en definierad historisk period.
3. Redovisa komplett pagination, scen-ID:n, acquisition/publication time, relativa täckningar, datakvalitet och fel per kommun.
4. Välj ett begränsat antal kända planerade och utförda avverkningar för en offline-/serverbaserad rasteranalys.
5. Jämför Sentinel-1, Sentinel-2 och kombinationen mot oberoende referensutfall.
6. Gör kostnads- och rättighetsbeslut innan återkommande rasterhämtning, Azure-lagring eller kundvisning.

**Utanför denna fas:** Maxar-inköp, kommersiella satellitavtal, nationell produktionsdrift, ändring av befintlig regional monitor, automatiska kundlarm och Azure-write.

## Officiella referenser

- [Copernicus Sentinel data legal notice](https://cds.climate.copernicus.eu/licences/ec-sentinel)
- [CDSE STAC API documentation](https://documentation.dataspace.copernicus.eu/APIs/STAC.html)
- [CDSE API overview](https://dataspace.copernicus.eu/analyse/apis)
- [CDSE quotas and limitations](https://documentation.dataspace.copernicus.eu/Quotas.html)
- [Sentinel Hub in CDSE](https://dataspace.copernicus.eu/ecosystem/services/sentinel-hub)
