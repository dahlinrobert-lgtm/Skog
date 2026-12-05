# Skogsspan – kundfrågor om fastigheter och grannfastigheter

**Status:** Produkt- och datamodellsförslag för fortsatt utveckling. Inte produktionsimplementation.  
**Källa:** Lantmäteriet Fastighetsindelning Nedladdning, vektor 2026.12, samt befintlig nationell kadastral modell.  
**Rättighetsreferens:** LM2026/171968. Kommersiell kundvisning och vidareförädling måste fortsatt prövas mot beslut och tillämpliga användningsvillkor.

## 1. Kundmålet

En kund ska kunna ange en fastighetsbeteckning, välja en fastighet på karta eller ange flera fastigheter samtidigt. Skogsspan ska då kunna sammanställa relevanta data för:

1. den eller de valda fastigheterna,
2. fastigheter som enligt en tydligt definierad geografisk relation är grannar,
3. andra relevanta källobjekt i eller nära området, tydligt separerade från fastighetsenheter.

Exempel på frågor:

- Vilka skogliga data, avverkningshändelser, vägar, naturvärden och andra registrerade förhållanden berör fastigheten?
- Finns det planerade eller utförda åtgärder på fastigheten?
- Vad finns på fastigheterna som gränsar till den?
- Vilka av mina valda fastigheter berörs av samma händelse eller objekt?
- Visa både fastigheten och dess grannar på karta och redovisa vilka datakällor som ligger bakom varje uppgift.

Fastighetslagret ska fungera som en nationell sök- och relationsgrund. Det ska inte i sig framställas som ett juridiskt bindande gränsbevis eller som ett ägarregister.

## 2. Vad 2026.12-underlaget faktiskt innehåller

Den nationella inventeringen och de granskade GeoPackage-paketen visar sju lager:

- `registerenhetsomradesyta`: polygonrepresentationer, med bland annat `objekttyp`, `objektidentitet`, `registerenhetsreferens`, `kommunkod`, `trakt`, `block`, `enhet`, `omradesnummer` och `etikett`.
- `registerenhetsomradesgrans` och `registerenhetsomradeslinje`: separata linjeobjekt.
- `registerenhetsomradespunkt` och `granspunkt`: separata punktobjekt.
- `traktyta`: separat trakt-/områdespolygon.
- `outrettomradesinformation`: attribut-/relationsunderlag.

De fält som syns i de faktiska paketen kan stödja sökning och presentation, men den detaljerade 2026.12-attributsemantiken och normaliseringsreglerna måste verifieras mot den behörigt åtkomliga produktdokumentationen innan en kanonisk kundinmatningsregel fastställs.

`registerenhetsreferens` är den primära källreferensen i den befintliga nationella modellen när den finns. `objektidentitet` är källobjektets identitet/proveniens och får inte ensamt användas som registerenhetsnyckel. GeoPackage-FID är endast lokal för en viss paketversion och ett visst lager.

### Observationer från 50-pakets QA

- 12 icke-enkla linjer i 11 paket är nu identifierade på feature-nivå. I den kompletterande inspektionen var alla 12 geometriskt giltiga men icke-enkla. Den inspektionen använde Shapely 2.1.2 och behöver reproduceras med projektets pin Shapely 2.2.0.
- Representativa överlapp i KN0123 och KN1480 involverar 3D-relaterade objekttyper.
- Representativa överlapp i KN2029 och KN2080 involverar fastighetsområden och fiskesamfälligheter.
- Samma `registerenhetsreferens` kan förekomma på flera olika källobjekt/objekttyper, exempelvis fastighetsområde och fiskesamfällighet. Detta är inte i sig en dubblett eller ett bevis på grannskap.
- Olika objekt kan ha exakt lika 2D-geometri, särskilt i 3D-relaterade exempel. Lika geometri får inte användas som automatisk dedupliceringsregel.

Se [feature-nivårapporten](LANTMATERIET_50_PACKAGE_FEATURE_REVIEW_2026-12-05.md) för FID, metod och representativa attributexempel.

## 3. Föreslagen kundfrågeprocess

### Steg A – lös upp kundens inmatning

Acceptera:
- en fastighetsbeteckning,
- flera fastighetsbeteckningar,
- en vald polygon på karta,
- en lista med redan kända interna registerenhets-ID:n.

Sökningen ska returnera en eller flera kandidater med kommun, trakt, block, enhet, eventuell områdesnummer, objekttyp och visningsetikett. Om samma text ger flera kandidater ska kunden få välja rätt objekt. Normalisering får inte kasta bort originaltext eller källattribut.

**Viktigt:** `etikett` och kombinationen kommun/trakt/block/enhet/områdesnummer är observerade källfält, men får inte antas vara en komplett eller officiell parser för alla beteckningar innan 2026.12-dokumentationen och förändringsförteckningen verifierats. Ett tidigare repo-test av Min kartas interna `registerenhetermedbuffer`-endpoint är endast en manuell teknisk probe; endpointen är inte dokumenterad som publik API och ska inte bli produktionsberoende.

### Steg B – lös upp registerenheten

När kunden valt en kandidat:
- slå upp den nationella logiska `cadastral_unit`-identiteten,
- hämta samtliga källrepresentationer som uttryckligen är kopplade till den,
- behåll separata polygon-, linje- och punktrepresentationer,
- behåll källkommun, paketversion, lager, FID, källidentitet och källattribut.

Om referens saknas eller är tvetydig ska objektet få status `missing_reference` eller `ambiguous`; systemet får inte gissa en registerenhet.

### Steg C – hitta grannfastigheter

Grannfastigheter ska beräknas som en separat, versionsbunden relation mellan lämpliga fastighetsarealer. Rekommenderad grundregel för en första pilot:

- två identifierade och semantiskt godkända fastighetsarealer är kandidater till grannar när deras gränser delar en verifierad linjesträckning,
- enbart punktkontakt i ett hörn ska redovisas separat från delad gräns,
- positiv arealöverlapp ska inte i sig skapa en grannrelation,
- ett avståndsbaserat urval, om det behövs, ska vara en separat fråga som heter exempelvis ”nära fastigheten” och ha en uttrycklig radie,
- fiskerättsobjekt, 3D-objekt, outredda områden, samfällighetsobjekt och oklassificerade objekt ska inte automatiskt märkas som vanliga grannfastigheter. De kan redovisas i egna kategorier när relationen är relevant.

Den slutliga objekttyp-allowlisten och definitionen av delad gräns kräver verifierad 2026.12-semantik och tester mot representativa kommuner. En enkel `intersects`-fråga mot hela `registerenhetsomradesyta` är inte tillräcklig.

Grannrelationen bör lagras eller materialiseras som en härledd relation med:
- källversion/nationell release,
- de två registerenhets-ID:na,
- relationstyp (`shared_boundary`, `corner_touch`, `nearby`, `overlap_review`),
- eventuell delad gränslängd eller avstånd,
- metod- och regelversion,
- proveniens till de ingående källfeatures.

Detta är en analytisk relation, inte ett juridiskt påstående om fastighetsgräns.

### Steg D – hämta data för vald fastighet och grannar

Varje datakälla ska analyseras separat mot:
1. vald fastighets representationer,
2. varje grannfastighets representationer,
3. eventuella övriga objekt i en separat närhetszon.

Varje träff ska märkas med relationen:
- `on_selected_property`,
- `on_neighbor_property`,
- `near_selected_property`,
- `near_neighbor_property`,
- `crosses_multiple_properties`,
- `unassigned_or_unresolved`.

Det förhindrar att en händelse som bara ligger nära en fastighet presenteras som om den ligger på fastigheten. För händelser som skär flera fastigheter ska samtliga berörda fastighets-ID:n och den geografiska evidensen behållas.

### Steg E – svara med spårbar evidens

Ett kundsvar ska kunna visa:
- vilken fastighet kunden valde och hur den löstes upp,
- vilka grannar som inkluderades och enligt vilken regel,
- vilka källor som gav varje datapunkt,
- källans observationstid/uppdateringsdatum och nationell release,
- eventuell geometrisk osäkerhet eller oklassificerad relation,
- att kartgränserna är register-/kartinformation och inte juridiskt bindande gränsbevis.

För flera valda fastigheter ska resultat kunna grupperas per fastighet och samtidigt identifiera händelser/objekt som berör flera av kundens val.

## 4. Datamodell som stödjer kundfrågan

Den befintliga nationella modellen är fortsatt grund:

- `cadastral_unit`: logisk registerenhetsidentitet.
- `cadastral_source_feature`: varje källfeature, oförändrad och spårbar.
- `cadastral_unit_feature`: explicit koppling mellan registerenhet och källrepresentation.
- `cadastral_source_version` och nationellt release-manifest: källversioner och komplett nationell läsvy.

Komplettera med en härledd relation, inte en destruktiv ändring av källobjekten:

- `cadastral_adjacency`: grannrelationer mellan godkända registerenheter, versions- och regelbundna.
- `property_query_result` eller motsvarande API-svar: kundfråga, lösta fastighets-ID:n, inkluderade grannar och källträffar. Personuppgifter om kunden ska hållas utanför den geografiska källmodellen.

En fastighet kan ha flera polygoner och andra representationer. En härledd sammanslagen geometri får skapas separat och versionsbindas till samtliga ingående källfeatures. Originalgeometrierna får aldrig skrivas över.

## 5. Föreslagen API-yta (design, inte implementerad)

- `POST /properties/resolve`: lös upp en eller flera kundinmatningar till kandidater/registerenheter.
- `GET /properties/{id}/representations`: hämta källrepresentationer och proveniens.
- `GET /properties/{id}/neighbors`: hämta grannar enligt explicit regelversion.
- `POST /property-analysis`: analysera en eller flera valda fastigheter och valda grannnivåer mot tillgängliga datakällor.

API:t ska inte returnera råa källfeatures okontrollerat. Behörighet, kommersiella rättigheter, dataminimering och kundens abonnemang ska styra vilka datakategorier som kan visas.

## 6. Säkerhets- och rättighetsgrindar

- Teknisk åtkomst till STAC/GeoPackage innebär inte automatiskt rätt att visa eller vidareförädla innehållet kommersiellt.
- LM2026/171968 och produktens användningsvillkor ska granskas mot den faktiska kundfunktionaliteten, inklusive sökning, härledda grannrelationer, lagring, kartvisning och API-svar.
- Fastighetsindelning Direkt/OAPIF är en separat åtkomst-/rättighetsfråga och får inte antas ingå.
- Fastighetsindelningen innehåller inte i sig ett verifierat ägarregister. Kundsvar ska inte ange ägare eller rättighetshavare om en separat behörig källa inte uttryckligen tillför den uppgiften.
- Geometrisk relation får inte beskrivas som äganderätt eller juridisk tillhörighet.
- Ingen kundvisning aktiveras av detta designförslag.

## 7. Rekommenderad utvecklingsordning

1. Reproducera de 12 linjegranskningarna med Shapely 2.2.0 och komplettera med GIS-visuell kontroll.
2. Empiriskt verifiera 2026.12-attributsemantik och beteckningsfält. Read-only-kontroll är nu genomförd för KN2580 och 17 kommunpaket; fullständig officiell beteckningsgrammatik och nationell garanti återstår.
3. Bygg en liten read-only pilot för uppslag av en fastighet i ett paket, där kunden kan välja kandidat och se alla källrepresentationer.
4. Utöka piloten till flera fastigheter och verifiera identitetsupplösning/ambiguitet.
5. Bygg grannrelationsprototyp med strikt objekttypfilter, delad gräns kontra hörnkontakt och explicit avståndsbaserad närhet.
6. Kör tester mot 50-paketsurvalet, inklusive 3D-, fiske-, samfällighets- och outrett-fall.
7. Först därefter besluta om nationell materialisering och produktions-API, efter rättighetsgrind.



## 8. Empirisk attributsemantik – KN2580 och 17 kommunpaket (2026-12-05)

En manifestverifierad read-only-audit omfattade 17 kommunpaket och 309 038 features i yta-, punkt- och linjelagren. Samtliga 17 ZIP-filer matchade storlek och SHA-256 i download_manifest.

- 246 344 unika registerreferenser identifierades i urvalet. 110 referenser förekommer i flera kommunpaket; samtliga paket-/featureprovenienser ska bevaras.
- 0 objektidentiteter återkom i samma lager mellan dessa paket.
- 246 344 distinkta kombinationer av `kommunkod/trakt/block/enhet` motsvarade 246 344 registerreferenser utan kollision. Ingen referens hade flera basfältssignaturer i urvalet.
- 303 637 exakta `kommunkod/trakt/etikett`-kombinationer gav 0 kollisioner mellan olika registerreferenser. En registerreferens kan ändå ha många etiketter/områdesrepresentationer.
- `samjelittera` förekom med värdena A, B, C, S och K; fältet ska bevaras separat.
- Fyra observerade etiketter hade suffix som inte motsvarade `omradesnummer`. Suffixet får därför inte generellt tolkas som områdesnummer.
- 5 266 polygoner utan registerreferens var outrett-objekttyper och hade komplett lokal relation till `outrettomradesinformation` i urvalet.

Resultaten stärker `kommunkod/trakt/block/enhet` som kandidatfält för en resolver, men är inte en nationell unikhetsgaranti eller en officiellt verifierad parser. `etikett` ska bevaras exakt. Nästa tekniska steg är en read-only resolverpilot som returnerar kandidater och samtliga representationer utan automatisk sammanslagning. Se [17-paketsrapporten](LANTMATERIET_17_PACKAGE_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md).
