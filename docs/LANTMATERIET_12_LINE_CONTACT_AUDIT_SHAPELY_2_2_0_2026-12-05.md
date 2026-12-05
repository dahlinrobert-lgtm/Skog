# Lantmäteriet – reproduktion av kontaktpunkter med Shapely 2.2.0

**Datum:** 2026-12-05  
**Källa:** OneDrive `Skogskoll/lantmateriet/feature-contact-audit-shapely-2.2.0/non_simple_line_contacts.json`  
**Omfattning:** 11 kommunpaket, 12 tidigare identifierade icke-enkla linjefeatures.

## Körningsintegritet

| Kontroll | Resultat |
|---|---|
| Status | `complete` |
| Read-only | Ja |
| Python | 3.12.10 |
| NumPy | 2.3.5 |
| Shapely | 2.2.0 |
| Paket | 11/11 |
| Features | 12/12 |
| Fel | 0 |
| Originalgeometri ändrad | Nej |
| Reparation/union/förenkling/deduplicering | Nej |

## Resultat per feature

| Kommun | Lager | FID | Objekttyp | Kontaktpunkter | Icke-angränsande segmentpar | Koordinater (SWEREF99 TM) |
|---|---|---:|---|---:|---:|---|
| KN0480 | `registerenhetsomradeslinje` | 36000182 | samfällighetsområde | 2 | 2 | (612097.14509965, 6508613.65503646); (612098.80260515, 6508637.80128664) |
| KN0680 | `registerenhetsomradesgrans` | 62170758 | fiskeområdesgräns | 1 | 4 | (448028.334, 6387619.341) |
| KN0840 | `registerenhetsomradeslinje` | 79000008 | samfällighetsområde | 1 | 3 | (595564.924, 6255247.203) |
| KN1280 | `registerenhetsomradesgrans` | 116023822 | gräns för utrymme | 1 | 4 | (376098.135, 6163860.52) |
| KN1480 | `registerenhetsomradesgrans` | 164183504 | fiskeområdesgräns | 1 | 4 | (328135.969, 6415763.444) |
| KN1480 | `registerenhetsomradesgrans` | 164186294 | gräns för utrymme | 1 | 4 | (319496.94, 6399378.492) |
| KN1780 | `registerenhetsomradeslinje` | 193001436 | samfällighetsområde | 1 | 2 | (427932.174, 6598377.92) |
| KN2080 | `registerenhetsomradeslinje` | 230000240 | samfällighetsområde | 1 | 3 | (539502.406, 6710747.393) |
| KN2082 | `registerenhetsomradeslinje` | 232000381 | samfällighetsområde | 1 | 2 | (521350.515, 6684034.327) |
| KN2309 | `registerenhetsomradesgrans` | 255011882 | fiskeområdesgräns | 1 | 1 | (430899.05021826, 7084069.60413508) |
| KN2580 | `registerenhetsomradeslinje` | 285000148 | samfällighetsområde | 1 | 1 | (807588.26790058, 7283127.47911653) |
| KN2582 | `registerenhetsomradeslinje` | 287000104 | samfällighetsområde | 1 | 2 | (802120.027, 7309419.015) |
| **Summa** | | **12** | | **13** | **32** | |

## Jämförelse med tidigare Shapely 2.1.2-inspektion

Den tidigare rapporten `LANTMATERIET_50_PACKAGE_FEATURE_REVIEW_2026-12-05.md` anger samma 12 FID och samma antal unika kontaktpunkter per feature: KN0480 har två och övriga elva har en vardera. Därmed reproduceras 13 kontaktpunkter på feature- och antalnivå i Shapely 2.2.0.

Den äldre rapporten publicerar inte koordinaterna. En exakt jämförelse av koordinatvärden mellan Shapely 2.1.2 och 2.2.0 kan därför inte göras utifrån dokumenterat underlag. Koordinaterna ovan är verifierade värden från den nya 2.2.0-körningen.

## Tolkning och avgränsningar

- Alla 12 features har `is_valid=true` och `is_simple=false`. Icke-enkelhet innebär inte i sig ogiltig geometri.
- Segmentparsantalet (32) är inte samma sak som antalet unika kontaktpunkter (13); flera segmentpar kan mötas i samma punkt.
- Resultatet är en read-only diagnostik. Ingen feature har reparerats, unionerats, förenklats eller deduplicerats.
- Ingen import, Azure-write, retention/gallring eller kundpublicering har utförts.
- Resultatet fastställer inte varför Lantmäteriets källgeometrier har dessa kontakter och är inte ett juridiskt/semantiskt felbeslut.
- Kommersiella rättigheter och kundvisning är fortsatt en separat rättighetsgrind.

## Nästa steg

1. Gör GIS-visuell kontroll av samtliga 12 originalfeatures, utan att redigera geometrierna.
2. Dokumentera om kontaktpunkterna är synliga och om de motsvarar förväntade geometriutformningar eller behöver ställas som frågor till Lantmäteriet.
3. Fortsätt därefter med verifiering av 2026.12-attributsemantik. Grannrelationsberäkning ska fortsatt baseras på semantiskt godkända fastighetsarealer och en separat versionsbunden relation, inte dessa linjer.
