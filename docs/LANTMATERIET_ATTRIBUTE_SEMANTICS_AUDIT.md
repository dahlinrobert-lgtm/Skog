# Lantmäteriet 2026.12 – read-only attributsemantisk inventering

**Status:** verktyg och syntetiska tester under utveckling. Ingen ny körning mot Luleås GeoPackage är ännu verifierad i denna ändring.  
**Avgränsning:** de tre representationslagren `registerenhetsomradesyta`, `registerenhetsomradespunkt` och `registerenhetsomradeslinje`. Geometrier läses inte.

## Syfte

Skapa en reproducerbar inventering av hur källfälten förekommer tillsammans, utan att förutsätta att en beteckning kan parsas med en enkel regel eller att flera features med samma registerreferens är en och samma källfeature.

Körning:

```powershell
python -m scripts.audit_lantmateriet_attribute_semantics "C:\path\fastighetsindelning_kn2580.gpkg" --output "C:\path\kn2580_attribute_semantics.json"
```

Skriptet använder endast Python-standardbiblioteket och öppnar GeoPackage med SQLite `mode=ro`.

## Fält som inventeras

- `registerenhetsreferens`: antal unika referenser och grupper med flera features, objekttyper, exakta etiketter eller komponentkombinationer.
- `objektidentitet`: unika värden och upprepningar inom respektive lager. Överlapp mellan lager redovisas separat.
- `etikett`: exakta källvärden och frekvenser. Ingen trimning, parser eller normalisering används för att skapa en söknyckel.
- `kommunkod`, `trakt`, `block`, `enhet`, `omradesnummer`: nulltal och distinkta kombinationer per registerreferens. Fälten bevaras separat.

## Tolkning och skyddsräcken

1. Samma `registerenhetsreferens` med flera källfeatures är en grupp att undersöka, inte en instruktion att slå ihop features.
2. Flera objekttyper under samma referens redovisas uttryckligen. Rapporten gör ingen juridisk klassning.
3. `etikett` jämförs exakt mot komponentfälten; skriptet antar inte att parenteser, kolon, prefix eller suffix kan tas bort.
4. `objektidentitet` rapporteras med lagerkontext. Inga rader dedupliceras eller skrivs över.
5. GeoPackage öppnas read-only. Inga geometrier läses, repareras, unioneras eller publiceras.

## Vad analysen inte avgör

- Den fastställer inte den fullständiga officiella grammatiken för fastighetsbeteckningar.
- Den avgör inte om en viss referens ska vara sökbar eller kundvisningsbar.
- Den verifierar inte stabilitet mellan produktversioner eller nationell release.
- Den ersätter inte fullständig 2026.12-produktdokumentation eller juridisk prövning.

## Datatillgång vid första implementationen

OneDrive-listningen visade det befintliga Luleåpaketet `fastighetsindelning_kn2580.zip` i `Skogskoll/lantmateriet/validation-sample` (28 033 470 byte). I utvecklingssessionen returnerade OneDrive-innehållshämtningen dock `403 Database Is Read Only`. ZIP/GPKG kunde därför inte läsas i denna session och ingen ny Luleåstatistik påstås. Körningen ska göras mot den befintliga, integritetsverifierade kopian när den är tillgänglig lokalt.

## Testning

```powershell
python -m unittest tests.test_lantmateriet_attribute_semantics -v
```

Syntetiska tester täcker delad referens över flera objekttyper/lager, exakt etikett kontra strukturerade komponenter, nullreferens och upprepad objektidentitet. De bevisar verktygets rapporteringslogik, inte semantiken i Lantmäteriets verkliga data.
