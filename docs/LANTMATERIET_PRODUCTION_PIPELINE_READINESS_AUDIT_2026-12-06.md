# Lantmäteriet – read-only granskning av produktionskedjans publiceringsgrindar

**Granskningsdatum:** 2026-12-06  
**Bas:** GitHub `main`, commit `208eb5e7db40dc782dac0be9ca8174a37feaea84` (före dokumentations-PR #1044 merge)  
**Omfattning:** kod- och testgranskning av kommunvis publiceringsmodell, nationell release-modell, Azure-importadapter, STAC-inventering och dokumenterade datakvalitetsresultat. Ingen källdata eller Azure-resurs ändrades.

## Sammanfattande bedömning

Azure-proben [run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47703995155) verifierar verklig create-only-uppladdning, readback och identisk retry för en syntetisk ZIP plus manifest. Den verifierar inte hela produktionskedjan från Lantmäteriets STAC-katalog till en komplett nationell release.

De granskade modulerna `scripts/lantmateriet_municipal_publication.py` och `scripts/lantmateriet_national_release.py` beskriver uttryckligen en lokal referensmodell. De lagrar manifest/metadata, inte källpaket, och är inte Azure-/Supabase-adaptrar. De ska därför inte betraktas som implementerad produktionspublicering.

## Verifierade styrkor i koden

- Kommunmodellen kräver `validation_status == "complete"` och vägrar aktivera en version vid annat statusvärde.
- Befintlig aktiv pekare kontrolleras innan publicering; manifestchecksumma och identitet kontrolleras vid läsning.
- Versionsmanifest skrivs i staging och flyttas till versionskatalogen innan `active.json` ersätts atomiskt.
- Misslyckad pekaruppdatering lämnar föregående aktiv version intakt; testet accepterar att en ny komplett men opekad version kan ligga kvar för audit.
- Nationell release kräver att varje förväntad kommun har en aktiv kommunversion med `validation_status=complete`, giltig SHA-256 och unik fyrsiffrig kod. Den sorterade kommunlistan hashbinds till releasemanifestet.
- Nationell aktiv pekare uppdateras sist och ett korrupt aktivt manifest stoppar ny publicering.
- Azure-adaptern kräver komplett lokalt manifest, exakt filinventering, storlek och SHA-256 före upload; skriver paket create-only, verifierar readback och skriver manifest sist.

## Identifierade luckor och risker

### 1. Ingen sammanhängande produktionsadapter (blockerande)

Kommun- och nationell publiceringsmodell är lokal metadatareferensmodell. Den kommunala manifestposten sätter `payload_stored=false`; den skriver inte GeoPackage-payload. Nationell modell tar ett `municipal_store`-objekt och en lista koder från anroparen. Ingen granskad kod binder ännu samman autentiserad STAC-inventering, verifierad ZIP-download, faktisk GeoPackage-QA, Azure-arkivering och nationell release på ett produktionssäkert sätt.

**Konsekvens:** godkänd syntetisk Azure-probe får inte tolkas som att 290 paket kan importeras eller publiceras.

### 2. Nationell kodlista är caller-supplied (hög)

`NationalReleaseStore.publish()` tar `expected_municipality_codes` och `source_inventory_sha256` från anroparen. Modulen validerar format, dubbletter och checksummeformat, men kan inte själv bevisa att digesten faktiskt representerar samma auktoritativa inventory som listan. Det kräver en separat, verifierad inventory-envelope där digest beräknas från det exakta innehållet och där källa/version/tidpunkt binds till release.

**Konsekvens:** en tekniskt komplett release kan annars byggas mot en felaktig eller föråldrad förväntad lista om anroparen matar in fel underlag.

### 3. Typvalidering accepterar bool som heltal (medel)

I kommunmodellen kontrolleras `schema_version`, `layer_count` och `total_layer_rows` med `isinstance(value, int)` utan att utesluta `bool`. I Python är bool en underklass till int. Därför kan `True` passera vissa numeriska fältkontroller. Motsvarande strikt typkontroll bör användas för release-/inventoryfält.

**Konsekvens:** manifestmetadata kan bli semantiskt felaktiga trots att typgrinden passerar. Det ändrar inte befintliga källdata, men bör korrigeras och regressionstestas före produktionskoppling.

### 4. Innehålls-QA är inte samma sak som publiceringsgodkännande (hög)

Dokumenterad 50-paketbatch visar 50/50 strukturellt och geometriskt kompletta paket, noll ogiltiga geometrier och noll geometritypsavvikelser. Samma rapport redovisar 12 icke-enkla linjer i 11 paket samt många diagnostiska polygonöverlapp. Dessa resultat är inte automatiskt fel och ska inte repareras/dedupliceras utan semantisk bedömning. Batchen är lokal data-QA, inte GitHub Actions-körning av alla 290 paket.

**Konsekvens:** `complete` måste definieras som godkända obligatoriska kontroller med explicita varnings-/undantagsregler, inte bara lyckad process eller teknisk filintegritet.

### 5. Rättighets- och GDPR-grinden är separat (blockerande för kundpublicering)

Källspecifik granskning för LM2026/171968 anger godkännande för den beskrivna tjänsten och kundvisning för registrerade användare, CC BY 4.0-attribution och nödvändighetsbegränsad personuppgiftsbehandling. Skogss egen GDPR-rättsliga grund, retention/gallring, faktisk Azure-region/konfiguration, bolagsövergång och spärr mot fristående rådataexport behöver hanteras separat. Beslutet omfattar inte OAPIF.

**Konsekvens:** teknisk importbehörighet eller lyckad Azure-write ger inte i sig kundpubliceringsklartecken.

## Datatäckning och QA – vad underlaget faktiskt visar

- STAC metadata-audit har verifierat 290/290 kommun-ID:n och 290 data-assets i 29 sidor. Den är en metadata-/katalogkontroll; den visar inte att alla ZIP-filer har laddats ned och innehållsvaliderats.
- Dokumenterad 50-paketbatch är komplett för just de 50 urvalspaketen. Den får inte extrapoleras till samtliga 290.
- Dokumenterad 21-paketgranskning är ett separat urval. Den ersätter inte full 290-pakets QA.
- Källmanifest och lokala OneDrive-underlag har inte lästs eller hashverifierats på nytt i denna GitHub-baserade granskning. Ingen åtkomst till dessa lokala filer ingick.

## Rekommenderad ordning före produktionspilot

1. Definiera ett versionsbundet, auktoritativt inventory-manifest från komplett STAC-resultat: collection-ID, inventory-run, kommunnyckel, asset-key, filstorlek och eventuella källchecksummor. Hasha det kanoniska innehållet och bind digesten till releasen.
2. Bygg en separat read-only/torrkörningsadapter som hämtar en begränsad, uttryckligen vald paketmängd och bevarar originalbytes. Ingen Azure-write i detta steg.
3. Kör exakt main-validatorn mot varje paket och spara per-paketrapport med ZIP-integritet, schema, CRS, lager, antal, attribut-/personuppgiftskontroller och SHA-256. Saknade eller ofullständiga paket ska ge avvikelse, aldrig frånvaro-/delete-signal.
4. Definiera maskinläsbara QA-grindar och hantering av diagnostiska varningar, särskilt icke-enkla linjer och överlapp. Bevara originalgeometri; ingen automatisk reparation eller deduplicering.
5. Lägg till strikt heltalstypning (exkludera bool) och tester för kommun- och release-manifestens numeriska fält.
6. Kör syntetiska feltester för partiell download, avbruten batch, saknad kommun, felaktig inventory-digest, korrupt befintlig version, mismatch i Azure och identisk retry. Verifiera att aktiv nationell pekare aldrig flyttas vid ofullständigt underlag.
7. Slutför separat GDPR-/retention-/attributions-/bolags- och kundvisningsgrind innan produktionspilot eller extern publicering.

## Slutsats och nästa arbetssteg

**Ingen kod- eller Azure-ändring gjordes i denna granskning.** Nästa konkreta implementation bör vara en strikt, testad inventory-envelope och en read-only/torrkörningsadapter för paketinhämtning/validering. Därefter kan en liten begränsad pilotmängd väljas ut; 290-paketsimport ska inte startas automatiskt.
