# Lantmäteriet 2026.12 – feature-nivågranskning av 12 icke-enkla linjer

**Datum:** 2026-12-05  
**Omfattning:** De 12 FID som den kompletta geometriska QA:n för 50 paket rapporterade som icke-enkla. Read-only kontroll av original-GeoPackage.  
**Källmapp:** `OneDrive/Skogskoll/lantmateriet/validation-sample`  
**QA-rapport:** `geometry-qa-shapely-2.2.0-20261205-211226`

## Metod och reproducerbarhetsbegränsning

- De 11 berörda ZIP-paketen hämtades read-only via exakta Microsoft Graph drive-item-adresser. Inga OneDrive-original ändrades.
- FID och geometrier lästes direkt ur GeoPackage i read-only SQLite-läge. GeoPackage-headern avkodades till WKB och segmentjämförelser gjordes utan att skriva tillbaka geometri.
- Denna kompletterande feature-inspektion kördes i Python 3.13.5, NumPy 2.3.5 och Shapely 2.1.2. Den är **inte** en ny körning av hela main-CLI:n och använder inte samma Shapely 2.2.0-miljö som 50-paketsrapporten. Resultaten ska därför betraktas som en fördjupande diagnostik som behöver reproduceras i den pin:ade 2.2.0-miljön före slutligt QA-godkännande.
- Alla 12 kontrollerade geometrier rapporterades `is_valid=True` i denna inspektion, samtidigt som `is_simple=False`. En icke-enkel linje är alltså inte automatiskt en ogiltig geometri.

## Resultat per feature

| Paket | Lager | FID | Objekttyp | Koordinater | Unika självkontakter/-skärningar | Sluten linje |
|---|---|---:|---|---:|---:|---|
| KN0480 | `registerenhetsomradeslinje` | 36000182 | samfällighetsområde | 66 | 2 | Nej |
| KN0680 | `registerenhetsomradesgrans` | 62170758 | fiskeområdesgräns | 193 | 1 | Ja |
| KN0840 | `registerenhetsomradeslinje` | 79000008 | samfällighetsområde | 250 | 1 | Nej |
| KN1280 | `registerenhetsomradesgrans` | 116023822 | gräns för utrymme | 15 | 1 | Ja |
| KN1480 | `registerenhetsomradesgrans` | 164183504 | fiskeområdesgräns | 399 | 1 | Nej |
| KN1480 | `registerenhetsomradesgrans` | 164186294 | gräns för utrymme | 10 | 1 | Ja |
| KN1780 | `registerenhetsomradeslinje` | 193001436 | samfällighetsområde | 95 | 1 | Nej |
| KN2080 | `registerenhetsomradeslinje` | 230000240 | samfällighetsområde | 18 | 1 | Nej |
| KN2082 | `registerenhetsomradeslinje` | 232000381 | samfällighetsområde | 27 | 1 | Nej |
| KN2309 | `registerenhetsomradesgrans` | 255011882 | fiskeområdesgräns | 47 | 1 | Nej |
| KN2580 | `registerenhetsomradeslinje` | 285000148 | samfällighetsområde | 23 | 1 | Nej |
| KN2582 | `registerenhetsomradeslinje` | 287000104 | samfällighetsområde | 27 | 1 | Nej |

Sammanlagt hittades 13 unika kontakt-/skärningspunkter över de 12 features: KN0480 har två punkter och övriga elva features en punkt vardera. Några segmentpar möts i samma punkt och ska därför inte räknas som separata avvikelser.

### Geometrisk karaktär

- KN0480 har två separata segmentkorsningar.
- KN0680 är en sluten linje som återkommer till sin startpunkt även innan sista koordinaten.
- KN0840 innehåller en upprepad koordinat i linjeförloppet.
- KN1280 är en kort sluten linje med en intern självkontakt.
- KN1480/FID 164183504 har en intern självkontakt i den långa linjen; FID 164186294 är en kort sluten linje med en intern självkontakt.
- KN1780 återkommer till en punkt som också är linjens slutpunkt.
- KN2080 har en upprepad intern koordinat och en självkontakt.
- KN2082 återkommer till linjens startpunkt innan linjen fortsätter.
- KN2309 och KN2580 har var sin segmentkorsning utan identiskt upprepad koordinat i koordinatsekvensen.
- KN2582 återkommer till en punkt som också är linjens slutpunkt.

Detta beskriver geometriska observationer, inte orsaken i Lantmäteriets produktionsprocess. Ingen avvikelse har klassats som juridiskt eller semantiskt fel.

## Identitetsattribut

Sju av de tolv granskade features hade en ifylld `registerenhetsreferens`; fem saknade den. De sju med referens var linjeobjekt av typen `samfällighetsområde`. De fem utan referens var gränsobjekt, bland annat fiskeområdesgräns och gräns för utrymme.

Detta bekräftar att en kundsökning inte kan förutsätta att varje källfeature är en självständig registerenhet eller har en registerenhetsreferens. Källobjekt utan referens ska bevaras och kunna visas som relaterad kartinformation, men får inte få en påhittad fastighetsidentitet.

## Representativa polygonöverlapp – feature-attribut

Read-only attribut- och geometriuttag gjordes för representativa par i KN0123, KN1480, KN2029 och KN2080:

- **KN0123:** överlapp mellan `ägarlägenhet` och `fastighetsområde`, samt mellan `ägarlägenhet` och `fastighetsutrymme`. Ett exempelpar av två olika ägarlägenhetsobjekt hade exakt lika 2D-geometri trots olika `objektidentitet` och olika `registerenhetsreferens`. Detta visar varför lika geometri inte är en säker dedupliceringsregel, särskilt för 3D-relaterade objekt.
- **KN1480:** exempel omfattade `fastighetsutrymme` mot `fastighetsområde` samt två olika `fastighetsutrymme`-objekt. De är 3D-involverade planimetriska överlapp och kan inte ensamma tolkas som vanlig parcel-topologi.
- **KN2029:** exempelpar mellan `fastighetsområde` och `fiskesamfällighet`. Ett och samma `registerenhetsreferens`-värde förekom på fastighetsområdet och flera fiskesamfällighetsobjekt, medan objekttyper, trakt/block/enhet och `objektidentitet` skilde sig. Detta ska behandlas som olika källrepresentationer/semantiska objekt, inte automatiskt som grannfastigheter eller dubbletter.
- **KN2080:** motsvarande exempel mellan `fastighetsområde` och `fiskesamfällighet`; samma referensvärde förekom på objekten men de hade olika objekttyper och beteckningsattribut.

Överlappsklassningen är diagnostik. För kundfrågor måste vanliga fastighetsarealer, 3D-objekt, fiskerättsobjekt och outredda områden kunna skiljas åt. Ett positivt 2D-överlapp betyder inte automatiskt att två fastigheter är grannar.

## Slutsats och nästa steg

1. De 12 linjerna är identifierade på feature-nivå; samtliga var giltiga men icke-enkla i den kompletterande Shapely 2.1.2-inspektionen.
2. Repetera feature-inspektionen i den pin:ade Shapely 2.2.0-miljön och verifiera att samma FID och kontaktpunkter rapporteras.
3. Vid behov granska originalgeometrierna visuellt i GIS för de 12 FID:en, utan redigering.
4. Bygg kundens grannfastighetslogik på uttryckligt definierade fastighetsarealer och en separat, versionsbunden grannrelation – inte på alla överlapp i blandlagret.
5. Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering har utförts.



## Efterkontroll mot den pin:ade 50-paketsbatchen (2026-12-05)

De 11 original-ZIP-paketen som innehåller de 12 featuresen hämtades på nytt från OneDrive. Storlek och SHA-256 matchade `download_manifest.csv` för 11/11.

Därefter kontrollerades de 11 paketvisa JSON-rapporterna i `geometry-qa-shapely-2.2.0-20261205-211226`. Den dokumenterade batchen använde Python 3.12, NumPy 2.3.5 och Shapely 2.2.0 samt QA-modulen från `main` med blob SHA `30bebf37165ebe734118141cb1796cd4ff57dff8`.

- Samtliga 11 rapporter har `geometry_qa.status=complete`.
- Samtliga 12 FID i tabellen ovan återfinns i rätt lagers `non_simple_line_fids`.
- Samtliga berörda paket rapporterar 0 ogiltiga geometrier.
- Detta är en verifiering mot den redan genomförda pin:ade 50-paketsbatchen, inte en ny körning av kontaktpunktsanalysen.

**Kvarstående reproducerbarhetslucka:** huvudmodulen rapporterar icke-enkla FID och validitet men beräknar inte antalet unika självkontakt-/skärningspunkter. De 13 punkterna ovan kommer från den kompletterande Shapely 2.1.2-inspektionen. De har inte reproducerats med Shapely 2.2.0. Den aktuella exekveringsmiljön hade Shapely 2.1.2 och kunde inte installera 2.2.0 eftersom paketindexet inte kunde nås via DNS.

Ingen geometri eller källdata ändrades. Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering utfördes.
