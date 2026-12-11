## Read-only DNS/TLS/HTTP-diagnostik

PR/branch under arbete: `diag/skogsstyrelsen-network-reachability-20261211`.

Script: `scripts/probe_skogsstyrelsen_network_reachability.py`  
Workflow: `.github/workflows/skogsstyrelsen-network-reachability.yml`  
Test: `tests/test_probe_skogsstyrelsen_network_reachability.py`

### Vad testet gör

1. Systemets DNS-uppslagning för `geodpags.skogsstyrelsen.se` (A/AAAA via operativsystemets resolver).
2. A-uppslagning via Cloudflare och Google DNS-over-HTTPS som resolverjämförelse.
3. TCP/TLS-handshake på port 443 mot upp till tre resolverade adresser, med SNI och normal certifikatverifiering aktiverad.
4. HTTP GET av REST MapServer-metadata (`?f=pjson`), utan att spara svarskroppen.
5. HTTP Range `bytes=0-0` mot ZIP-kandidaten. Om servern ignorerar Range läses högst 4 KiB till minnet; ingen full ZIP laddas ned.

Rapporten innehåller status/felkategori, IP-adresser som DNS-resolverna returnerar, TLS-version/cipher/certifikatets SHA-256-fingeravtryck samt HTTP-status och relevanta headers. Inga HTTP-svarskroppar, ZIP-bytes, featuredata, ObjectID:n eller geometrier skrivs till rapporten.

### Oberoende jämförelse

Kör först GitHub Actions-workflowet manuellt från `main` med `confirm_read_only=true`. Kör sedan samma script från en dator/nätverksmiljö utanför GitHub Actions, helst användarens Windows-dator. Använd olika etiketter men samma scriptversion och ungefär samma tidsfönster.

PowerShell (från en checkout av repot):

```powershell
py -3.12 -m pip install "requests>=2.31,<3"
py -3.12 scripts\probe_skogsstyrelsen_network_reachability.py --environment-label local-windows --output skogsstyrelsen-network-reachability-local.json
```

Skicka den lokala JSON-rapporten tillsammans med GitHub-artifacten för jämförelse. Rapporten är avsedd att delas; den innehåller inga källdata eller hemligheter.

### Tolkning

- System-DNS misslyckas men DoH lyckas: undersök lokal resolver/DNS-konfiguration.
- DNS lyckas men TCP/TLS misslyckas: undersök routing, egress, brandvägg eller TLS-handshake.
- TLS lyckas men HTTP misslyckas: undersök HTTP-/applikationsväg, proxy eller serverrespons.
- GitHub Actions misslyckas medan lokal miljö lyckas: indikation på runner-/nätverksvägsskillnad; inte ensam grund för endpoint- eller retryändring.
- Båda miljöerna misslyckas på samma lager: indikation på gemensamt problem, men inte bevis för generell tjänstenedtid.
- En lyckad ZIP Range-respons verifierar inte ZIP-filens integritet, GeoPackage-schema eller REST/ZIP-paritet.

### Säkerhetsgränser

- Read-only; ingen autentisering eller hemlighet krävs.
- TLS-certifikatverifiering får inte stängas av.
- Inga fullständiga ZIP-nedladdningar, källposter eller response bodies.
- Ingen snapshot-, arkiv-, databas-, Azure- eller kundskrivning; inga aviseringar.
- Ingen automatisk produktionsändring vid lyckad eller misslyckad probe.

**Status:** implementerad i separat PR efter att offline-tester passerat; live-körning och oberoende lokal jämförelse återstår.

---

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
