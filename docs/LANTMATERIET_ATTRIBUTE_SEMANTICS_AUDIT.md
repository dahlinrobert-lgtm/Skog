# Lantmäteriet 2026.12 – read-only attributsemantisk inventering

**Status:** read-only-analys genomförd för KN2580 och 17 kommunpaket. Se [KN2580-rapporten](LANTMATERIET_KN2580_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md) och [17-paketsrapporten](LANTMATERIET_17_PACKAGE_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md). Geometrier läses inte.

## Körning

```powershell
python -m scripts.audit_lantmateriet_attribute_semantics "C:\path\fastighetsindelning_kn2580.gpkg" --output "C:\path\kn2580_attribute_semantics.json"
```

Skriptet använder Python-standardbiblioteket och öppnar GeoPackage med SQLite `mode=ro`.

## Fält som inventeras

- `registerenhetsreferens`: unika referenser och grupper med flera features, objekttyper, exakta etiketter och komponentkombinationer.
- `objektidentitet`: unika värden och upprepningar inom respektive lager; överlapp mellan lager redovisas separat.
- `etikett`: exakta källvärden och frekvenser. Ingen parser eller normalisering skapar en söknyckel.
- `kommunkod`, `trakt`, `block`, `enhet`, `omradesnummer`: separata källkomponenter.
- `samjelittera`: separat ytattribut som inventeras där fältet finns.

## Skyddsräcken

1. Samma `registerenhetsreferens` med flera källfeatures är en grupp, inte en instruktion att slå ihop features.
2. Flera objekttyper under samma referens redovisas uttryckligen.
3. `etikett` jämförs exakt mot komponentfälten; parenteser, kolon, prefix och suffix tas inte bort.
4. `objektidentitet` rapporteras med lagerkontext. Inga rader dedupliceras eller skrivs över.
5. Ingen geometri läses, repareras, unioneras eller publiceras.

## Vad analysen inte avgör

- Fullständig officiell grammatik för fastighetsbeteckningar.
- Om en viss referens ska vara sökbar eller kundvisningsbar.
- Stabilitet mellan produktversioner eller nationell release.
- Kommersiella rättigheter för lagring, vidareförädling eller kundvisning.

Nästa steg är jämförelse mot de 17 redan granskade kommunpaketen innan en kundresolver utformas.


## Resultat för 17 kommunpaket

17/17 ZIP-paket matchade storlek och SHA-256 i download_manifest. Attributauditen omfattade 309 038 features och 246 344 unika registerreferenser. Ingen kollision hittades mellan `kommunkod/trakt/block/enhet` och olika registerreferenser; 110 referenser förekom i flera paket. Se [17-paketsrapporten](LANTMATERIET_17_PACKAGE_ATTRIBUTE_SEMANTICS_AUDIT_2026-12-05.md) för metod, etikettundantag och outrett-relationer.
