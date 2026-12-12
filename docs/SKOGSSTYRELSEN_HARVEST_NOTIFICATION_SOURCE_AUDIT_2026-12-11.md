## Tillägg 2026-12-12 – separat ZIP-kandidat för utförda avverkningar och uppdaterad åtkomststatus

Den tidigare utredningen ovan avsåg primärt planerade avverkningsanmälningar. Följande komplettering skiljer på de två produkterna:

- **Planerade avverkningsanmälningar:** kandidat-URL `https://geodpags.skogsstyrelsen.se/geodataport/data/sksAvverkAnm_gpkg.zip`. Lokal Windows-probe 2026-12-11 verifierade HTTP 206 för Range bytes 0–0 och total Content-Range-storlek 72 534 184 byte. Endast en byte lästes; ZIP-integritet, SHA-256, GPKG-innehåll och REST-paritet är inte verifierade.
- **Utförda avverkningar:** officiell feed-visare för `UtfordAvverk.xml` listar rikstäckande GeoPackage-ZIP `sksUtfordAvverk_gpkg.zip`, EPSG:3006, uppdaterad 2026-11-05 22:43. Kandidat-URL `https://geodpags.skogsstyrelsen.se/geodataport/data/sksUtfordAvverk_gpkg.zip` stöds av extern GIS-konfiguration. Själva ZIP-filen har inte hämtats; HTTP-status, storlek, hash, lagerstruktur och aktualitet måste verifieras.
- Officiell feed-visare: https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=UtfordAvverk.xml
- Officiell nedladdningssida: https://www.skogsstyrelsen.se/laddanergeodata

Båda filkandidaterna ligger på samma host som REST. De är separata leveransobjekt men inte oberoende nätverksmässig failover. Den tidigare GitHub-runnerproben misslyckades med TCP 443 för REST, ZIP-range och XML-feed; lokal Windows lyckades med de begränsade kontrollerna. Ingen full ZIP har hämtats och ingen reservkopia skapats.

**Nästa steg:** full nedladdning och read-only validering från lokal Windows till OneDrive. Bevara båda ZIP-originalen, verifiera ZIP CRC och GeoPackage SQLite-integritet, EPSG:3006, lager-/featureantal, extent, byteantal och SHA-256. Nationell täckning ska inte anses bevisad enbart av extent. Först efter lyckad första backup beslutas eventuell 1–3 veckors kadens. Ingen automatisk REST-fallback och ingen produktionsmonitorändring godkänns av detta tillägg.

# Skogsstyrelsen – avverkningsanmälningar: read-only-källutredning

**Kontrolldatum:** 2026-12-11  
**Omfattning:** Skogsstyrelsens planerade avverkningsanmälningar – REST, officiell nedladdningsväg och möjlig GeoPackage-ZIP.  
**Produktionspåverkan:** ingen. Ingen källadapter, monitor, historik, snapshot, databas eller kundvisning har ändrats.

## Sammanfattning

Den befintliga REST-källan är en ArcGIS MapServer-tjänst på `geodpags.skogsstyrelsen.se`, lager 0. Tjänstmetadata har tidigare kunnat hämtas och anger polygonlager, Query/Data-kapabilitet, EPSG:3006 och JSON/GeoJSON/PBF-format. Den regionala monitoreringen kunde däremot inte ansluta till Query-endpointen under två separata försök den 11 december 2026; båda misslyckades med `ConnectTimeoutError` efter 45 sekunder från GitHub-runnern.

Skogsstyrelsen publicerar en officiell nedladdningssida för geodata, där avverkningsanmälda områden listas som vektordata och nedladdning som ZIP anges. Den läsbara sidinformationen exponerade inte den direkta filadressen. En GeoPackage-ZIP-kandidat har identifierats i en extern GIS-konfiguration, men varken direktfilens åtkomst eller dess innehåll är verifierat. Kandidaten ligger dessutom på samma värdnamn som REST, vilket gör den till en möjlig alternativ leveransmetod men inte en verifierad reserv mot ett värd-/DNS-/nätverksavbrott.

**Beslut:** byt inte REST-värd, inför ingen ZIP-fallback och ändra inte timeout/retry i produktion. Genomför först den separata manuella read-only-paritetsdiagnostiken efter att dess PR har mergats.

## REST-tjänsten

- Tjänst: `https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer`
- Lager: `/0`
- Query: `/0/query`
- Produkt: yttre gränser för avverkningsanmälda områden.
- Den publicerade produktbeskrivningen anger distribution via REST, WMS och nedladdning. Produktbeskrivningen beskriver ett aktivt lager med anmälningar inom en begränsad giltighetsperiod; det är inte ett permanent historiskt register.
- Fält i produktbeskrivningen omfattar bland annat `OBJECTID`, `Beteckn`, `Arendear`, `Inkomdatum`, `Anmaldha`, `Arendestatus`, `Avverktyp`, `Skogstyp`, `Avvha` och kommun-/länsattribut. Exakt publicerat schema ska alltid kontrolleras mot aktuell lagermetadata.

Skog/Skogskoll har redan en nationell REST-arkiverare (`scripts/monitor_national.py`) som inventerar ObjectID:n, hämtar poster batchvis och kräver stabil ID-inventering, komplett hämtning och frånvaro av dubbletter/oväntade poster innan arkivet publiceras. Den är inte read-only och ska inte användas som ett källtest; den skriver snapshots och manifest vid lyckad körning.

## Nedladdningsvägen

Officiell nedladdningssida: https://www.skogsstyrelsen.se/laddanergeodata

Den officiella sidan visar att geodata kan laddas ned som ZIP och listar avverkningsanmälda områden bland vektorprodukterna. Den visar däremot inte en direkt nedladdnings-URL i den hämtade sidtexten.

En extern GIS-konfiguration refererar till denna kandidat:

`https://geodpags.skogsstyrelsen.se/geodataport/data/sksAvverkAnm_gpkg.zip`

Den externa konfigurationen anger filen `sksAvverkAnm.gpkg`, lagret `AvverkningsAnmalanYta`, EPSG:3006 och ett antal fält som överlappar REST-produktens attribut. Detta är en upptäcktshypotes, inte officiellt bekräftad filmetadata. Direktfilens HTTP-status, storlek, hash, innehåll, schema och aktualitet kunde inte verifieras från den tillgängliga körmiljön.

Eftersom ZIP-kandidaten använder `geodpags.skogsstyrelsen.se` är den inte en bevisad värdmässigt oberoende failover. Om den fungerar kan den ändå vara användbar som separat leveransmetod, exempelvis för en kontrollerad full inventering, men då måste uppdateringsfrekvens och paritet verifieras.

## Alternativa REST-värdar

En teknisk REST-specifikation har avvikande stavning (`geodpages`) i en av URL-hänvisningarna, medan den nuvarande publicerade tjänsten och övriga dokumentationshänvisningar använder `geodpags`. Den alternativa stavningen gav inget verifierbart tjänstesvar i denna utredning. Den behandlas därför som en möjlig dokumentationsavvikelse, inte som en tillgänglig alternativ värd. Ingen endpointändring föreslås.

## Livscykel och historikskydd

Avverkningsanmälningarnas aktiva lager är en produkt med avgränsad giltighet och kontinuerlig förändring. Att ett objekt inte längre återfinns i ett senare anrop bevisar därför inte att ärendet har raderats, avbokats eller utförts. Källans aktuella lager, vår historik och eventuella kompletterande satellitindikationer måste hållas åtskilda.

Följande regler kvarstår:

- Ofullständig, misslyckad eller inkonsekvent insamling får aldrig ersätta senaste kompletta snapshot.
- En saknad post får inte omvandlas till borttagning eller avbokning utan en komplett och jämförbar kontroll av samma scope och källversion.
- ObjectID används som teknisk identitet i aktuell inventering; den får inte antas vara stabil över obegränsad tid utan verifiering.
- `Inkomdatum` är anmälnings-/inkomstdatum, inte ett planerat avverkningsdatum.
- Utförda avverkningar är en separat satellitbaserad produkt och inte en ersättning för avverkningsanmälningar.
- Teknisk åtkomst, historisk lagring, kommersiell användning och kundvisning är separata bedömningar.

## Planerad read-only-paritetsdiagnostik

PR: [#1263](https://github.com/dahlinrobert-lgtm/Skog/pull/1263)  
Workflow: `.github/workflows/skogsstyrelsen-planned-zip-rest-parity.yml`  
Script: `scripts/probe_skogsstyrelsen_planned_zip_rest_parity.py`

Den avsedda manuella diagnostiken ska:

1. Läsa REST service-/layer-metadata och göra count-before / returnIdsOnly / count-after.
2. Hämta den identifierade ZIP-kandidaten till en temporär katalog med begränsad storlek och endast HTTPS-redirects till Skogsstyrelsens domän.
3. Verifiera ZIP-integritet och inspektera GeoPackage read-only via SQLite.
4. Jämföra antal, sorterat ObjectID-hash, CRS, geometri-/lagerinformation och fältnamn.
5. Skriva endast en sanerad rapportartifact; inga råa ID-listor, attribut, geometrier eller ZIP-bytes får sparas.

Paritetsrapporten får klassificeras som `match` endast om båda inventeringarna är internt kompletta och ObjectID-antal/hash samt förväntade fält matchar. `partial`, fel eller mismatch är inkonklusivt för produktion och får inte behandlas som frånvaro eller borttagning.

Workflowet ska startas manuellt efter merge med `confirm_read_only=true`. PR-CI kör enbart offline-testerna. Det finns ingen schedule, ingen produktionskoppling och ingen skrivning till GitHub-data, Azure, Supabase eller kundytor.

## Regional monitor – 11 december 2026

Regional monitor workflow run [#781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48826808173) misslyckades i första försöket och vid återkörning av endast det misslyckade `monitor`-jobbet (attempt 2). Båda försöken fick `ConnectTimeoutError` efter 45 sekunder mot samma Skogsstyrelsen Query-endpoint. Historikåterställningen lyckades, men monitorsteget föll innan nya data byggdes; snapshot, register, analys, historikpersistens och snapshot-PR hoppades över.

Det visar ett reproducerbart anslutningsproblem från GitHub-runnern under dessa två försök. Grundorsaken är inte fastställd: tjänst, DNS, routing, egress eller mellanliggande nätverksväg återstår att skilja åt. Ingen timeout-/retry-ändring har gjorts. Kör inte fler fulla monitoromkörningar innan en särskild read-only tillgänglighetsdiagnostik kan köras utan snapshots eller historikskrivningar.

## Källor

- Skogsstyrelsens nedladdningssida: https://www.skogsstyrelsen.se/laddanergeodata
- Produktbeskrivning: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/yttre-granser-for-avverkningsanmalda-omraden---produktbeskrivning.pdf
- Teknisk REST-specifikation: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/rest-anrop-vektordata---teknisk-specifikation.pdf
- Aktuell service metadata: https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer?f=pjson
- Extern GIS-konfiguration som upptäckte ZIP-kandidaten: https://git.guilhem.org/

**Status:** REST/ZIP-paritet ej verifierad. Ingen produktionsändring. Nästa steg är offline-test av diagnostik-PR och därefter manuell read-only-körning.
