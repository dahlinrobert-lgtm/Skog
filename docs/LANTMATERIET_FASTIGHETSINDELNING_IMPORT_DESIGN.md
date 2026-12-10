## Nationell logisk modell

Den mer detaljerade målmodellen finns i [LANTMATERIET_NATIONAL_CADASTRAL_MODEL.md](LANTMATERIET_NATIONAL_CADASTRAL_MODEL.md). Importdesignen här beskriver kommunpaket och kommunvis validering; det kompletterande dokumentet beskriver hur godkända kommunversioner kan ingå i ett gemensamt nationellt fastighetslager och en separat nationell release. Det är fortsatt en design, inte en produktionsimplementation.

---

## 13. Syntetisk kommunvis publiceringsmodell – referens, ej produktionsadapter

En separat referensimplementation finns i `scripts/lantmateriet_municipal_publication.py`, med regressionstester i `tests/test_lantmateriet_municipal_publication.py`.

- Publiceringsenheten är en kommun. Varje kommun har en egen aktiv pekare.
- En publicering kräver valideringsstatus `complete`, giltig källhash, schema-version och säkra identiteter.
- Ett immutable versionsmanifest byggs i en temporär katalog och flyttas till sin slutliga versionssökväg innan aktiv pekare uppdateras.
- Aktiv pekare skrivs temporärt, flush/fsync:as och ersätts med atomisk `os.replace`. Detta är modellens commit-gräns.
- Fel före pekarväxling lämnar föregående aktiva version orörd. En ny men oaktiverad version kan bli kvar för separat diagnostik.
- Samma versions-ID får bara återanvändas med identiskt manifest. Uppdatering av en kommun ändrar inte andra kommuners pekare.

**Viktiga begränsningar:** modellen lagrar endast syntetiska metadata, inte ZIP/GPKG eller fastighetsdata. Den använder lokalt filsystem och förutsätter en skrivare per kommun. Den bevisar inte Azure Blob-/Supabase-atomik, distribuerad samtidighet, transaktion över flera kommuner eller produktionsretention. Ingen import, schemaläggning, Azure-write eller kundvisning följer av modellen.

# Lantmäteriet Fastighetsindelning Nedladdning, vektor – nationell importdesign

**Status:** Designförslag, inte produktionsimplementation  
**Datum:** 2026-12-04  
**Källa:** Lantmäteriets STAC-vektor och kommunvisa GeoPackage-leveranser  
**Rättighetsreferens:** Geotorget LM2026/171968, beslut 2026-12-04

## 1. Syfte och avgränsning

Definiera en säker, nationell och kommunvis importmodell för Fastighetsindelning Nedladdning, vektor. Designen ska kunna användas för Skogsspans fastighetskoppling och analys utan att göra rådata till en fristående kundprodukt.

Detta dokument är en teknisk design. Det aktiverar inte en connector, schemaläggning, databas, Azure-lagring, kundvisning eller import. Beslutet LM2026/171968 gäller den specifika nedladdningsprodukten och den beviljade ansökan; det ger inte automatiskt rätt till obegränsad rådatahistorik eller till Fastighetsindelning Direkt (OAPIF).

## 2. Verifierat underlag

Följande har verifierats i det nationella uttaget den 2026-12-04:

- STAC-inventeringen innehöll 290 kommunposter med unika kommunkoder.
- Samtliga 290 poster hade ZIP-länk, filstorlek och EPSG:3006.
- Samtliga 290 ZIP-arkiv laddades ned enligt användarens manifest. Förväntad och faktisk storlek matchade STAC per kommun; totalen var 4 077 550 214 byte.
- Separat CRC-/GeoPackage-kontroll rapporterade 290/290 godkända arkiv, noll fel och 2 030 lagerrader.
- Den nationella lagerinventeringen visade sju lager per kommun och samma lagernamn, geometri-/lagerstruktur och fält/datatyper i alla kommuner.
- De sex spatiala lagren har EPSG:3006. `outrettomradesinformation` är attributdata utan geometri.
- Inventeringen är strukturell. Den bevisar inte full geometrisk giltighet, topologisk korrekthet, juridisk innebörd eller fullständig matchningskvalitet.

Sammanlagd feature count från lagerinventeringen var 29 275 170. Detta är antal lagerobjekt, inte antal unika fastigheter eller registerenheter.

## 3. Käll- och uppdateringsmodell

### 3.1 Källans granularitet

Den verifierade STAC-källan exponerar en GeoPackage-ZIP per kommun. Det är inte verifierat att enskilda registerenheter kan hämtas direkt som fristående nedladdningsobjekt.

Därför ska en 10-procentig rotation av fastigheter per månad **inte** användas som källans uppdateringsmekanism. En sådan rotation skulle kunna lämna ändringar i de övriga 90 procenten oupptäckta och skulle inte motsvara källans kommunvisa versionsmodell.

### 3.2 Rekommenderad uppdateringsstrategi

Den operativa månadsplaneringen är definierad i [LANTMATERIET_27_GROUP_ROTATION_MANIFEST.md](LANTMATERIET_27_GROUP_ROTATION_MANIFEST.md) och [CSV-manifestet](../data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv): 290 kommunpaket delas deterministiskt i 27 grupper, storleksbalanserade efter ZIP-byte. Grupp N är planerad till kalenderdag N. Grupperna innehåller 10 eller 11 kommuner. Dag 28–31 är reservfönster för omkörning och återhämtning. Detta är en månadsvis kommunrotation, inte en rotation av 10 procent av enskilda fastigheter.

För varje kommun i dagens grupp:

1. Hämta aktuell STAC-metadata och jämför källans item-/asset-identitet, updated-värde, filstorlek och tillgänglig källidentifierare mot senast godkända kommunversion.
2. På kommunens planerade gruppdag hämtas en färsk hel ZIP för varje kommun i gruppen. Detta är den avsedda månadsvisa refreshen även om STAC-metadata inte tydligt signalerar ändring; metadata används för att identifiera källversion och jämföra utfallet, inte som enda villkor för att hoppa över gruppens uppdatering. En kommun är uppdaterings- och valideringsenhet; enskilda registerenheter hämtas inte separat.
3. Bevara nedladdade originalbytes, beräkna SHA-256 och validera hela ZIP-arkivet och GeoPackage-filen innan publicering.
4. Publicera en ny kommunversion create-only under ett nytt versions-/delivery-ID i Azure. Skriv manifest sist efter paketens readback och checksummeverifiering.
5. Växla kommunens aktiva versionspekare först när hela kommunpaketet är complete och godkänt. Detta är en versionsväxling, inte overwrite av tidigare ZIP-blob.
6. Om hämtning, avkodning eller validering misslyckas behålls senast godkända aktiva kommunversion oförändrad. Felet registreras för omkörning i reservfönstret. Föregående original-/arbetsversion får inte automatiskt raderas; retention och gallring kräver separat godkänt beslut.
7. Uppdatera nationell releasekandidat enligt separat regel. Den aktiva nationella releasen ska fortsatt innehålla en godkänd version för samtliga 290 förväntade kommuner; en dagsgrupp ersätter inte nationell fullständighet.

Gruppmanifestets balans är verifierad mot komprimerad ZIP-storlek, inte mot extraherad GeoPackage-storlek, feature count, indexbyggnad eller faktisk körtid. Dessa belastningsmått måste mätas under en kontrollerad pilot innan parallellism och driftfönster fastställs.

Detta ger en planerad maximal månadsvis genomgång när schemat fungerar; det är inte ett garanterat exakt 30-dagars SLA. Kalenderdagarna 1–27 är planerade kördagar och 28–31 återhämtningsfönster. En missad/partiell grupp får inte räknas som uppdaterad.

### 3.3 Klocka och uppdateringsfrekvens

STAC updated är källmetadata, inte juridiskt giltighetsdatum för varje registerenhet. 27-gruppsplanen styr vilken kommunmängd som behandlas respektive kalenderdag; STAC-metadata och nedladdad filhash styr om en ny kommunversion behöver publiceras. Den dagliga schedule som driver gruppmanifestet är ännu inte aktiverad. Maximal tillåten datålder, extra kontrollfrekvens och avvikelsehantering ska fastställas i driftkontraktet.

## 4. Logisk datamodell

Håll källobjekt, registerenhetsidentitet och geometriåtergivning åtskilda.

### 4.1 Import-/körningsmetadata

Varje körning ska minst registrera:

- `run_id`, `source_id`, `kommun_kod`
- STAC item-id och STAC `updated` som observerats
- start-/sluttid och status: `discovered`, `downloaded`, `validated`, `published`, `failed`
- förväntad och faktisk byte-storlek
- ZIP SHA-256, GeoPackage SHA-256
- schemafingerprint och lager-/feature-counts
- valideringsresultat och felkoder
- aktiv kommunversions-ID före och efter publicering

En körning får aldrig markeras komplett om ett obligatoriskt lager saknas, GeoPackage inte kan läsas eller arkivet inte passerar integritetskontroll.

### 4.2 Registerenhet

Föreslagen logisk entitet `cadastral_unit`:

- intern stabil `cadastral_unit_id`
- `registerenhetsreferens` (nullable enligt källdata)
- `kommun_kod` som käll-/leveransområde, inte nödvändigtvis juridisk hemvist
- senast observerade beteckningsattribut från källan
- status för identitets- och klassificeringskvalitet

`registerenhetsreferens` används som primär källnyckel när den finns. Den är enligt produktinformationen stabilare över datamigreringar än `objektidentitet`. `objektidentitet` ska ändå bevaras som källans objektidentitet/proveniens och får inte ensamt användas som stabil nyckel över tid.

Null `registerenhetsreferens` får inte ersättas med en gissad fastighetsidentitet. Sådana objekt bevaras som oklassificerade källobjekt tills semantiken är utredd.

### 4.3 Källobjekt och geometrier

Föreslagen `cadastral_source_feature` bevarar varje källfeature separat:

- källager
- GeoPackage FID om tillgängligt
- `objektidentitet`
- `registerenhetsreferens` om tillgänglig
- ursprungliga attribut
- geometri och CRS
- innehållshash och kommunversions-ID

Flera polygonfeatures kan tillhöra samma `registerenhetsreferens`. De får inte slås ihop destruktivt. En härledd registerenhetsgeometri kan skapas genom union, men den ska vara en separat, versionsbunden derivatprodukt med spårning till samtliga ingående källfeatures.

Punkt- och linjelager ska hållas som egna representations-/källobjekt. De får inte automatiskt konverteras till polygoner eller betraktas som fullständiga fastighetsgränser.

## 5. Lagerhantering

Förväntade lager från den verifierade nationella inventeringen:

| Lager | Geometri | Importregel |
|---|---|---|
| `granspunkt` | Point | Bevara som gränspunktsobjekt |
| `registerenhetsomradesgrans` | LineString | Bevara som gräns-/linjeobjekt |
| `traktyta` | MultiPolygon | Bevara som separat trakt-/områdeslager |
| `registerenhetsomradespunkt` | Point | Bevara som punktrepresentation |
| `registerenhetsomradeslinje` | LineString | Bevara som linjerepresentation |
| `registerenhetsomradesyta` | Polygon | Bevara som arealrepresentation |
| `outrettomradesinformation` | Ingen | Bevara som attribut-/relationsunderlag |

Tomma lager är giltiga. Den nationella inventeringen visade nollobjekt i vissa kommun-/lagerkombinationer. Noll objekt i ett lager får inte tolkas som att andra lager eller kommuner ska raderas.

Lagerlistan och fält-/datatypsfingeravtrycket ska jämföras mot godkänd schemafixture vid varje import. Oväntat lager, saknat lager, fältförändring eller CRS-avvikelse ska stoppa publicering och kräva granskning.

## 6. Specialfall och semantiska skydd

- **Samfälligheter:** en samfällighets registerenhet är inte liktydig med en enskild delägares fastighet. En överlappande avverkningsgeometri får inte automatiskt tillskrivas varje delägande fastighet.
- **Andelsfastigheter:** kan sakna egen kartlagd areal och representeras av punkt-/referensuppgifter. Punkt får inte omtolkas till fastighetsgräns eller areal.
- **Outredda/oregelbundna områden:** null referens eller särskild identitet ska bevaras. Tilldela inte en vanlig fastighetsidentitet utan stöd.
- **Punkt-/linjeobjekt utan areal:** ska finnas kvar i datamodellen även om ingen polygon kan kopplas.
- **Kommunöverskridande geometrier:** kommunfilens leveransområde ska inte användas som bevis för juridisk kommun- eller fastighetstillhörighet. Bevara källans kommunkod och dokumentera separat geografiska avvikelser.
- **Gränsgeometri:** kartgeometri ska inte presenteras som juridiskt bindande gränsbevis.

Matchning till avverkningshändelser ska vara en separat, evidensbaserad relation. Geometrisk överlappning ensam är inte bevis på äganderätt eller rättslig tillhörighet.

## 7. Validering före publicering

### Paketnivå
- ZIP CRC-test utan fel.
- Exakt en förväntad GeoPackage-medlem.
- Filnamn och kommunidentitet överensstämmer.
- Förväntad och faktisk filstorlek stämmer mot STAC när metadata anger storlek.
- SHA-256 beräknas för faktiskt nedladdade bytes.

### GeoPackage-/schemanivå
- GeoPackage öppnas och alla lager kan inventeras.
- Obligatoriska lager finns; tomma lager tillåts.
- Fält och datatyper matchar godkänt schemafingeravtryck.
- CRS är EPSG:3006 för de sex spatiala lagren.
- Attributlagret saknar geometri enligt förväntan.
- Feature counts och null-/ID-statistik rapporteras.

### Geometrinivå
- Geometry type stämmer med lagrets förväntan.
- Tomma och ogiltiga geometrier räknas och rapporteras.
- Reparation får inte ske tyst eller skriva över källgeometrin.
- Topologi och kommunöverskridande relationer hanteras som separata kvalitetskontroller, inte som antaganden från metadata.

### Publiceringsnivå
- Ny kommunversion publiceras atomiskt.
- Senaste godkända versionen är fortsatt läsbar vid fel.
- Ofullständig körning kan aldrig ge bortfall/deaktivering.
- Idempotent omkörning av samma innehåll ger inte dubbla aktiva objekt.

## 8. Pilot och acceptanskriterier

### Pilotordning
1. Luleå (2580) och Boden (2582) används som två första pilotkommuner eftersom båda har lokalt verifierade GeoPackage-exempel och tidigare jämförande analys.
2. Kör samma parser och normalisering på båda.
3. Jämför schemafingerprint, lagerantal, identitetsfördelning, nullreferenser, geometriresultat och härledd registerenhetsgeometri.
4. Utöka därefter till ett stratifierat urval av kommuner med varierande feature counts och specialfall.
5. Först efter godkänd pilot kan en kontrollerad nationell torrkörning planeras.

### Acceptanskriterier
- Luleå och Boden ger samma förväntade schemakontrakt.
- Källfeatures kan spåras tillbaka till kommun, lager, käll-ID och körning.
- Flera polygoner med samma registerenhetsreferens hanteras utan informationsförlust.
- Nullreferenser, punkt-/linje-only och samfälligheter förblir uttryckliga specialfall.
- Tomma lager accepteras.
- Felaktig/partiell kommunkörning lämnar föregående aktiv version intakt.
- Inga kundlarm eller kundpubliceringar skapas av baslinjeimport.
- Ingen rådataexportfunktion exponeras för kunder.

## 9. 10-procentsrotation – bedömning

En fast 10-procentsrotation per 30 dagar rekommenderas **inte** som uppdateringsmodell för registerenheter. Den kan lämna upp till cirka tio månaders åldersskillnad mellan delar av registret och missa ändringar i de objekt som inte valts.

Rekommenderad modell är att kontrollera STAC dagligen och behandla hela kommunpaketet när källversionen ändrats. Bearbetningskostnad kan optimeras senare genom att jämföra registerenhetsreferenser och innehållshashar efter nedladdning, men publiceringsenheten förblir en validerad kommunversion.

Om en senare optimering väljer endast ändrade registerenheter måste den först bevisa att den nya kommunfilen är en fullständig aktuell bild, att borttagningar kan skiljas från saknade/ogiltiga poster och att varje aktiv enhet kan uppdateras utan att skapa falska borttagningar.

## 10. Rättighets-, GDPR- och retentiongrindar

Följande är uttryckligen utanför tekniskt godkännande i detta dokument:

- permanent eller obegränsad lagring av rådata,
- historiskt rådataarkiv,
- retention för gamla kommunversioner,
- överföring av behörighet till ett framtida aktiebolag,
- kundexport eller fristående distribution av rådata,
- behandling av personuppgifter utöver vad som är nödvändigt för det beviljade ändamålet,
- tillämpning av beslutet på OAPIF eller andra Lantmäterietprodukter.

Före verklig automatiserad import ska lagringsperiod, gallring, personuppgiftsminimering, åtkomstkontroll, attribution och spärr mot rådataexport vara dokumenterade och godkända för det konkreta flödet. Den beviljade användningen ska hållas inom ansökan och villkoren.

## 11. Nästa tekniska steg

1. Slutför och kör den read-only validator som introduceras i separat branch mot båda pilotpaketen.
2. Verifiera syntetiska regressionstester för schemaavvikelse, felaktig outrett-relation, saknade lager, extra GeoPackage-medlem och tomma lager.
3. Komplettera med kommunvis atomisk publiceringsmodell och tester som bevarar senaste godkända version vid fel.
4. Genomför därefter en kontrollerad lokal torrkörning med båda pilotkommunerna.
5. Utöka till ett stratifierat kommunurval innan nationell torrkörning planeras.

**Ingen Azure-write, Supabase-tabell, kundvy eller schemalagd import aktiveras av pilotvalideringen.**


## 12. Genomförd pilot – Luleå och Boden (2026-12-04)

Båda pilotpaketen har genomgått read-only kontroll. Resultaten finns i [pilotrapporten](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md).

- ZIP CRC och GeoPackage SQLite integrity godkändes för båda paketen.
- Samtliga sju lager, fältordningar och deklarerade datatyper matchar mellan kommunerna och den nationella lagerinventeringen.
- Sex spatiala lager använder EPSG:3006; attributlagret saknar geometri.
- Samtliga lästa geometrier i de sex spatiala lagren var giltiga, icke-tomma och icke-null i båda paketen.
- Outrett-relationen via `registerenhetsomradesytaid` till `registerenhetsomradesyta.fid` var komplett: 713/713 i Luleå och 501/501 i Boden.
- Flera polygoner per registerenhetsreferens förekommer i båda kommunerna.
- Kommunöverskridande kommunkoder förekommer och måste bevaras; leveranskommun är inte ett filter för attributens kommunkod.

En schemafixture v1 och en read-only ZIP/GeoPackage-validator med syntetiska tester har lagts till i separat PR-branch. Validatorn kontrollerar inte geometrisk giltighet; den kontrollen genomfördes separat med GeoPandas/Pyogrio på de två faktiska pilotpaketen.

**Gräns:** ingen import, Azure-skrivning, Supabase-tabell, kundpublicering eller schemaläggning har genomförts.

## 14. Avgränsad read-only ZIP-adapter – implementation under CI-verifiering

En separat implementation finns på branch `feat/lantmateriet-bounded-readonly-download` i `scripts/lantmateriet_bounded_readonly_download.py`. Den återanvänder STAC discovery-resultat och befintlig `validate_archive()`; den duplicerar inte GeoPackage-validatorn.

- Default är plan-only med noll nätverksanrop.
- Exakt 290/290 inventory coverage krävs, därefter kan högst två explicita kommuner väljas per körning.
- Exakt en ZIP-dataasset per item krävs, med explicit HTTPS-host allowlist och känd filstorlek.
- Standardgräns är 64 MiB per paket och 128 MiB totalt. Byteantal och stödd SHA-256-checksumma verifieras.
- Faktisk GET kräver `--download` och `--confirm-authorized-download`. Redirects utanför samma origin avvisas. Paket lagras endast i temporär katalog, valideras och raderas vid processens slut.
- Ingen Azure-write, permanent rådataretention, aktiv versionsväxling eller kundpublicering sker.

Syntetiska tester och GeoPackage CI-koppling är tillagda; CI-verifiering återstår. Detta tekniska bekräftelseflöde ersätter inte separat rättighets-/GDPR-/retentiongodkännande enligt LM2026/171968. Asset-host ska verifieras från faktisk STAC-metadata och får inte antas.


## 14. Read-only matchning av skogshändelser mot arealobjekt (pilotkomponent)

Arbetsgrenen `feat/read-only-forest-event-cadastral-matcher` innehåller en första fristående komponent: `scripts/match_forest_events_to_cadastral_areas.py`.

- Indata är ett strukturellt validerat kommunpaket och GeoJSON med skogshändelser. GeoJSON tolkas enligt RFC 7946 som EPSG:4326 som standard och transformeras till EPSG:3006.
- Endast `registerenhetsomradesyta` används som arealrepresentation. Punkt-, linje- och traktlager används inte för att tillskriva händelser till fastigheter.
- Automatisk matchning begränsas till `objekttyp=fastighetsområde` med icke-tom `registerenhetsreferens`. Samfälligheter, 3D, fiskeri, outrett, saknad referens och oklassificerad semantik exkluderas och redovisas separat.
- En enda unik referens ger status `matched`; flera referenser ger `multiple_matches_review` och samtliga kandidater bevaras; gränskontakt utan positiv areal ger `boundary_touch_only`; övrigt ger `unmatched`.
- Skärningsareal och andelar beräknas per källfeature. Källpolygoner unioneras eller dedupliceras inte. Ogiltiga geometrier stoppar körningen; automatisk reparation är förbjuden.
- Standardtröskeln 0,01 m² är en teknisk analysparameter, inte en officiell tolerans. Matchning är endast rumslig evidens och fastställer inte äganderätt eller avverkning.

**Status och grindar:** komponenten är read-only och saknar lagring/publicering. Syntetisk CI ska passera innan verkliga paket testas. Nästa test ska använda temporära Luleå-/Bodenpaket och ett avgränsat urval händelser; resultatet ska granskas innan eventuell integration i kundflödet. Rättighets-, retention- och kundvisningsbeslut är separata och påverkas inte av denna komponent.


## 14. Read-only matchning av skogshändelser mot arealobjekt – mergad implementation

PR [#1108](https://github.com/dahlinrobert-lgtm/Skog/pull/1108) är mergad i main (merge commit `349f11bb59242df5905d464c98ae29a955177066`). Komponenten `scripts/match_forest_events_to_cadastral_areas.py` är nu del av repot.

- Indata är ett strukturellt validerat kommunpaket och GeoJSON med skogshändelser. GeoJSON tolkas som EPSG:4326 som standard och transformeras till EPSG:3006.
- Endast `registerenhetsomradesyta` används som arealrepresentation. Automatisk kandidatmatchning begränsas till `objekttyp=fastighetsområde` med icke-tom `registerenhetsreferens`.
- Samfälligheter, 3D, fiskeri, outrett, saknad referens och oklassificerad semantik exkluderas och redovisas separat.
- En enda unik referens ger `matched`; flera referenser ger `multiple_matches_review` och samtliga kandidater bevaras; `boundary_touch_only`, `subthreshold_overlap_only` och `unmatched` skiljs åt.
- Skärningsareal och andelar beräknas per källfeature. Källpolygoner unioneras eller dedupliceras inte. Ogiltiga geometrier stoppar körningen; automatisk reparation är förbjuden.
- Standardtröskeln 0,01 m² är en teknisk analysparameter, inte en officiell tolerans. Matchning är endast rumslig evidens och fastställer inte äganderätt eller avverkning.

PR-kontrollerna passerade (GeoPackage validation, customer UI och snapshot storage). Verklig matchning med aktuella Luleå-/Bodenpaket och händelsepolygoner återstår. Ingen beständig lagring eller kundvisning ingår; sådana beslut kräver separat rättighets- och retentionsbedömning.


## 14. Azure kommunvis aktiv pekare – första adaptersteg

En separat adapter `scripts/lantmateriet_azure_municipal_pointer.py` implementerar den avgränsade commit-gränsen efter att en fullständig leverans redan har publicerats med `publish_delivery`. Den verifierar Azure-manifestets identitet/status och den aktuella kommunens ZIP mot manifestets SHA-256 och byteantal. Därefter skapas eller växlas `municipalities/<kommunkod>/active.json`.

Den första pekaren skapas create-only. Vid befintlig pekare används ETag-baserad villkorad ersättning (`IfNotModified`) och readback. En 409/412-konflikt avbryter utan automatisk retry. Inga list-, delete- eller package-overwrite-operationer används. Den lokala filsystemsmodellen är fortsatt referens, medan denna adapter är en första Azure-komponent som måste verifieras i CI och därefter separat med en uttryckligen godkänd syntetisk Azure-körning.

Detta steg skapar inte en nationell releasepekare och aktiverar inte schema eller import. Full ZIP-hämtning, källmetadata-/kommunidentitetskontroll, GPKG-strukturell validering och rättighets-/retentionsgrindar måste ligga före pekarväxlingen.
