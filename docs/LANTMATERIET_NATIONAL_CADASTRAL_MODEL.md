## Pilotverifiering efter main-validator och kommunvis torrkörning – 2026-12-04

Exakt main-version av validator och schema har körts mot de faktiska pilotpaketen efter verifiering av Git blob SHA. Luleå 2580 och Boden 2582 gav båda `status=complete`, sju lager, SQLite integrity `ok` och fullständig outrett-relation. Lagerposterna var 208 930 respektive 113 839. Geometrisk giltighet ingår inte i repository-validatorns kontroller.

Den befintliga kommunvisa publiceringsmodellen har därefter körts metadata-only i en temporär katalog med valideringsresultaten. Båda kommunerna fick separata aktiva manifest. Idempotent retry passerade och partial validation avvisades utan att föregående aktiv version ändrades. Modellen lagrade ingen ZIP-/GeoPackage-payload.

Detta bevisar endast den lokala kommunvisa referensmodellen. Det bevisar inte nationell release, Azure/Supabase-atomik, distribuerad samtidighet eller produktionslagring.

---

# Lantmäteriet – nationell datamodell för fastighetslagret

**Status:** Arkitekturförslag för granskning; inte produktionsimplementation  
**Datum:** 2026-12-04  
**Källa:** Fastighetsindelning Nedladdning, vektor  
**Rättighetsreferens:** LM2026/171968

## 1. Målbild

Skogsspan ska ha **ett nationellt, sammanhängande fastighetslager för Sverige**. Användaren ska kunna söka och analysera nationellt utan att behöva känna till vilken kommunfil ett objekt kommer från.

Kommunpaketen är källans leverans- och uppdateringsenheter, inte separata slutprodukter. Arkitekturen ska därför skilja mellan:

1. kommunvis inhämtning och validering,
2. ett nationellt logiskt register över registerenheter,
3. bevarade källobjekt och deras geometrier,
4. en nationell publiceringsversion som anger exakt vilka godkända kommunversioner som ingår.

Det nationella lagret är en logisk helhet. Det innebär inte att alla geometrier ska pressas in i en enda fysisk tabell eller att alla objekttyper ska omtolkas till fastighetspolygoner.

## 2. Källfakta och begränsningar

Den verifierade nationella inventeringen omfattar 290 kommunpaket och sju källager per paket. Sex lager har geometri i EPSG:3006; `outrettomradesinformation` är ett attribut-/relationslager. Inventeringens 29 275 170 poster är lagerobjekt, inte antal unika fastigheter.

Källagren ska bevaras separat:

| Källager | Typ | Nationell behandling |
|---|---|---|
| `granspunkt` | Point | Bevara gränspunktsobjekt |
| `registerenhetsomradesgrans` | LineString | Bevara gräns-/linjeobjekt |
| `traktyta` | MultiPolygon | Separat trakt-/områdesobjekt, inte registerenhet per automatik |
| `registerenhetsomradespunkt` | Point | Bevara punktrepresentation |
| `registerenhetsomradeslinje` | LineString | Bevara linjerepresentation |
| `registerenhetsomradesyta` | Polygon | Bevara arealrepresentation |
| `outrettomradesinformation` | Attribut | Bevara och koppla enligt källans explicita relation |

Tomma lager är giltiga. En kommunleverans får innehålla kommunkoder som avviker från leveranskommunen. Leveranskommun får därför aldrig användas som ett automatiskt filter för källobjekt eller geometrier.

## 3. Logisk nationell modell

### 3.1 `cadastral_unit` – nationell registerenhetsidentitet

En rad representerar en logisk registerenhet när källan ger en användbar `registerenhetsreferens`.

Föreslagna fält:

- `cadastral_unit_id`: intern stabil identifierare, härledd deterministiskt från en dokumenterad namespace + normaliserad källreferens; inte från geometri eller kommunfilens FID.
- `registerenhetsreferens`: källans referens, bevarad exakt och indexerad.
- `identity_status`: exempelvis `identified`, `missing_reference`, `ambiguous`, `review_required`.
- `first_observed_at`, `last_observed_at`: teknisk observationstid, inte juridisk giltighetstid.
- `source_product`, `source_schema_version`.

**Identitetsregel:** `registerenhetsreferens` används som primär källnyckel när den finns. Innan en global unikhetsgaranti är verifierad ska nyckeln vara namespacad med källprodukt/identitetskontext. `objektidentitet` är proveniens och får inte ensam användas som stabil registerenhetsnyckel.

Null eller saknad registerenhetsreferens får aldrig fyllas med en gissad identitet. Sådana objekt bevaras som källobjekt och kan finnas i nationella kartlager utan att tilldelas en `cadastral_unit`.

### 3.2 `cadastral_source_feature` – bevarat källobjekt

Varje feature i varje källager bevaras som en egen post, även när flera features hör till samma registerenhet.

Föreslagna fält:

- `source_feature_id`: intern stabil ID inom den nationella modellen.
- `source_product`, `source_layer`.
- `source_municipality_code`: kommunpaketet som levererade objektet.
- `source_package_version_id`: exakt kommunversion.
- `source_gpkg_fid`: FID i den aktuella GeoPackage-versionen; aldrig globalt unik.
- `objektidentitet`: exakt källvärde, nullable.
- `registerenhetsreferens`: exakt källvärde, nullable.
- `source_attributes`: ursprungliga attribut utan semantisk övertolkning.
- `geometry`, `geometry_type`, `srid` för spatiala lager.
- `content_hash`: hash av kanoniserade attribut/geometri enligt separat specificerad metod.
- `observed_at` och `import_run_id`.

Källfeature-nyckeln måste åtminstone vara namespacad med produkt, kommunversion, lager och käll-FID. Om en framtida stabil källnyckel kan bevisas ska den införas separat, inte genom att återanvända FID över versioner.

### 3.3 `cadastral_unit_feature` – koppling mellan identitet och representation

En explicit relation kopplar registerenheter till källfeatures. Den tillåter:

- flera polygoner för samma registerenhet,
- punkt- och linjerepresentationer,
- flera källfeatures från olika kommunpaket,
- att vissa källfeatures saknar registerenhetskoppling.

Relationen får inte skapa äganderätts- eller juridiska slutsatser. Den återger endast källans identifierande uppgifter.

### 3.4 Övriga objekttyper

- `traktyta` hålls separat och kopplas inte till registerenhet utan uttryckligt stöd.
- `granspunkt` och `registerenhetsomradesgrans` hålls som egna representations-/gränsobjekt.
- `outrettomradesinformation` kopplas till polygon genom den lokala relationen `registerenhetsomradesytaid -> registerenhetsomradesyta.fid` inom samma GeoPackage-version. FID får aldrig användas som nationell nyckel efter import.
- Samfälligheter, andelsfastigheter, nullreferenser och outredda områden behålls med sina källattribut och klassificeras inte om automatiskt.

## 4. Nationell sammanställning och publicering

Kommunvis validering och nationell publicering är två skilda nivåer.

### 4.1 Kommunversion

Varje godkänd kommunversion har:
- kommunens fyrsiffriga leveranskod,
- STAC item/versionmetadata,
- ZIP- och GeoPackage-SHA-256,
- schemafingerprint,
- lagerantal och valideringsresultat,
- immutable version-ID.

En ofullständig eller felaktig kommunkörning får inte ersätta den senaste godkända kommunversionen. Detta följer den befintliga kommunvisa publiceringsmodellen.

### 4.2 Nationell release

För att undvika att nationella läsare ser en oavsiktlig blandning under en uppdatering ska en nationell release vara ett immutable manifest som listar exakt en aktiv godkänd kommunversion för varje förväntad leveranskommun.

Manifestet innehåller minst:
- `national_release_id`,
- skapandetid och schema-/modellversion,
- förväntat antal kommuner,
- lista med kommun-kod, kommunversion-ID och källhash,
- fullständighetsstatus och kontrollsumma för manifestet.

En release får bara bli aktiv när samtliga förväntade kommuner finns med och är godkända. En misslyckad eller ofullständig ny release lämnar föregående nationella release aktiv. Uppdatering av en kommun skapar alltså först en ny kommunversion och därefter en ny nationell releasekandidat; det ändrar inte den aktiva nationella läsvyn stegvis.

Detta är en föreslagen publiceringsprincip. Den nuvarande lokala `MunicipalPublicationStore` bevisar endast atomisk pekarväxling per kommun. Den implementerar inte eller bevisar nationell release, distribuerad samtidighet eller Azure/Supabase-transaktioner.

### 4.3 Frånvaro och borttagning

Ett objekt som saknas i en kommunleverans får bara betraktas som frånvarande i den nya kommunversionen om hela paketet är komplett och validerat. En misslyckad, partiell eller ofullständig körning får aldrig generera borttagningar.

En källfeature som inte längre förekommer i den nya kompletta kommunbilden ska hanteras som en versionsskillnad, inte raderas ur proveniens-/auditspår utan separat beslutad retention. Ingen obegränsad historisk rådataretention förutsätts.

## 5. Nationell sökning och härledda geometrier

Den nationella läsvyn ska kunna:
- söka på `registerenhetsreferens`,
- hitta registerenheter via geografisk punkt/område,
- hämta samtliga källrepresentationer för en registerenhet,
- visa källkommun, källager och aktuell nationell release,
- särskilja identifierade registerenheter från oklassificerade källobjekt.

En sammanslagen polygon för en registerenhet kan senare erbjudas som en **härledd geometri**, men den ska vara separat och versionsbunden. Den ska bära metodversion och spårning till samtliga ingående källfeatures. Union får inte skriva över eller ersätta originalpolygonerna. Punkt och linje får inte automatiskt omvandlas till areal.

Kartgeometri ska beskrivas som register-/kartinformation och inte som juridiskt bindande gränsbevis. Geometrisk överlappning ensam bevisar inte äganderätt eller rättslig tillhörighet.

## 6. Rekommenderad fysisk uppdelning

Den logiska modellen bör kunna realiseras i separata men relaterade tabeller/lager:

1. `cadastral_unit` – nationella registerenhetsidentiteter.
2. `cadastral_source_feature` – bevarade källobjekt med typad geometri.
3. `cadastral_unit_feature` – relation mellan identitet och representation.
4. `cadastral_non_unit_feature` – trakt-, gräns- och andra objekt utan registerenhetsidentitet, eller motsvarande typad del av källfeature-tabellen.
5. `cadastral_source_version` – kommunvisa källversioner och körningsmetadata.
6. `cadastral_national_release` och `cadastral_national_release_member` – nationell release och dess kommunmedlemmar.

Detta är logiska entiteter, inte ett beslut om PostgreSQL/PostGIS, Azure Blob, Supabase eller annan fysisk lagring. Val av lagring, partitionering, index, åtkomstmodell och gallring kräver separat kapacitets-, säkerhets- och rättighetsgranskning.

## 7. Nationella kvalitets- och acceptanskriterier

Före en nationell release ska följande vara verifierat:

- exakt förväntad kommunmängd och en komplett, godkänd kommunversion per kommun,
- alla sju källager hanteras; tomma lager tillåts,
- schemafingerprint och CRS matchar godkänt kontrakt,
- käll-FID behandlas som versionslokalt,
- källfeatures kan spåras till kommun, lager, paketversion och körning,
- registerenhetsreferenser normaliseras utan att originalvärdet förloras,
- eventuell global unikhet och referenskonflikter redovisas, inte gissas bort,
- flera polygoner per registerenhet bevaras,
- nullreferenser, samfälligheter, outredda objekt samt punkt-/linjeobjekt bevaras,
- kommunöverskridande objekt inte filtreras bort,
- partiella körningar skapar aldrig falska borttagningar,
- en ofullständig nationell release ersätter aldrig föregående aktiv release,
- första baslinjen skapar inga historiska larm.

Nationell release kräver dessutom en uttrycklig kontroll av dubbletter och överlapp mellan kommunpaket. Dubbletter får inte slås samman enbart på grund av geometriöverlapp; de måste klassificeras med hjälp av källidentitet och dokumenterad regel.

## 8. Föreslagen genomförandeordning

1. Kör exakt main-validator mot Luleå 2580 och Boden 2582 i en gemensam, verifierad miljö.
2. Utöka pilotens read-only analys med nationella identitets- och relationsrapporter: unika referenser, nullreferenser, flera polygoner per referens, käll-ID-kollisioner och kommunöverskridande objekt.
3. Genomför metadata-only torrkörning med befintlig kommunvisa publiceringsmodell.
4. Utforma och testa syntetisk nationell release-manifestmodell, inklusive ofullständig kommunmängd, felaktig kommunversion, idempotens och bevarande av föregående release.
5. Utöka till stratifierat kommunurval och därefter nationell torrkörning.
6. Välj fysisk lagring och bygg importer först efter verifierad pilot samt separat godkända rättighets-, GDPR-, säkerhets- och gallringsgrindar.

## 9. Rättighets- och driftsgräns

Detta dokument är en logisk datamodell, inte ett utökat användningstillstånd. Beslut LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor enligt beviljad ansökan. Det innebär inte automatiskt rätt till obegränsad rådatahistorik, OAPIF eller framtida bolagsövertagande.

Dokumentet aktiverar ingen import, Azure-write, Supabase-publicering, retention, schemaläggning, kundexport eller kundvisning. Attribution, dataminimering, GDPR-roller/rättslig grund och gallring ska vara beslutade innan verklig automatiserad behandling.

## 10. Öppna frågor före fysisk implementation

- Är `registerenhetsreferens` globalt unik i hela den levererade nationella produkten och stabil över produkt-/schemarevisioner?
- Vilka exakta källattribut definierar registerenhetstyp, samfällighet och andelsfastighet utan att härleda juridik från geometri?
- Vilken metod ska användas för innehållshash av geometrier så att byteordning/representation inte ger falska ändringar?
- Ska nationell release kräva alla 290 leveranskommuner eller den vid varje källtillfälle verifierade fullständiga kommunmängden?
- Vilken fysisk databas/lagring och vilken nationell läs-/indexstrategi klarar kapacitetskraven?
- Vilka retentionstider och gallringsmekanismer är tillåtna för råpaket, bearbetade features, manifest, loggar och säkerhetskopior?

Dessa frågor ska utredas innan modellen översätts till produktionsschema. Ingen fråga får lösas genom tyst antagande.
