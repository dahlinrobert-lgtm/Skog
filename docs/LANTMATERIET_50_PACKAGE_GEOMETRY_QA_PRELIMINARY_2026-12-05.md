# Lantmäteriet 2026.12 – preliminär geometrisk QA för 50 kommunpaket

**Datum:** 2026-12-05  
**Omfattning:** read-only geometrisk och semantisk QA av urvalet i OneDrive `Skogskoll/lantmateriet/validation-sample`.  
**Källrevision:** GitHub `main` vid commit `021fa93a6a645df3ef405f98e58fa36ba72284c0`.

## Sammanfattning

- Den faktiska strukturvalidatorn från `main` kördes mot samtliga 50 ZIP-paket. Resultat: **50/50 `complete`**, manifestets storlek och SHA-256 matchade **50/50**, totalt **5 930 912 lagerrader**.
- Källfilerna för QA återställdes i en isolerad arbetskatalog och verifierades med Git blob-SHA mot `main`: geometri-modul `30bebf37165ebe734118141cb1796cd4ff57dff8`, strukturvalidator `5548400e365241a0d5dcd9303c436c44520418c0`, schema v1 `84493dd2fa2054d99127de858975b0c6719b4aea`.
- Geometrisk validitets-/typkontroll kördes för alla 50 paket: **0 ogiltiga geometrier**, **0 geometritypsavvikelser** och **12 icke-enkla linjegeometrier**.
- Full överlappskontroll slutfördes för **46/50** paket. Fyra paket har endast geometrisk validitets-/typkontroll; överlappsdelen slutfördes inte inom exekveringsfönstret.

## Körmiljö och reproducerbarhetsbegränsning

Körmiljö: Python 3.13.5, NumPy 2.3.5 och Shapely 2.1.2. Projektets krav i `requirements-lantmateriet-qa.txt` är Shapely 2.2.0. Källfilerna matchar exakt Git blob-SHA från main, men beroendemiljön gör att detta **inte är den slutliga reproducerbara QA-körningen**. Resultaten ska betraktas som preliminära och verifieras på nytt med Shapely 2.2.0.

En vanlig `git clone` kunde inte genomföras eftersom exekveringsmiljön saknade DNS-/nätverksåtkomst till GitHub. Källfilerna hämtades via GitHub-integrationen och verifierades byte-identiskt med Git blob-SHA. Strukturvalidatorn kördes som den faktiska main-modulen.

## Geometrisk validitet och linjegeometri

| Lager | Antal geometrier | Ogiltiga | Typavvikelser | Icke-enkla linjer |
|---|---:|---:|---:|---:|
| `granspunkt` | 1 868 764 | 0 | 0 | 0 |
| `registerenhetsomradesgrans` | 3 101 917 | 0 | 0 | 5 |
| `registerenhetsomradeslinje` | 10 165 | 0 | 0 | 7 |
| `registerenhetsomradespunkt` | 7 624 | 0 | 0 | 0 |
| `registerenhetsomradesyta` | 887 117 | 0 | 0 | 0 |
| `traktyta` | 36 931 | 0 | 0 | 0 |

De 12 icke-enkla linjerna ska bevaras och utredas, inte repareras automatiskt:

- `registerenhetsomradesgrans`: 1280/FID 116023822; 2309/FID 255011882; 0680/FID 62170758; 1480/FID 164183504 och 164186294.
- `registerenhetsomradeslinje`: 0840/FID 79000008; 2082/FID 232000381; 2080/FID 230000240; 2580/FID 285000148; 2582/FID 287000104; 0480/FID 36000182; 1780/FID 193001436.

## Överlapp – endast 46 paket

Överlappskontrollen använder skärningsarea **över 0,01 m²**. Gränsen är en analysparameter, inte en officiell tolerans.

| Lager | Kandidatpar | Par över 0,01 m² | Lika geometri |
|---|---:|---:|---:|
| `registerenhetsomradesyta` | 1 830 257 | 13 283 | 1 095 |
| `traktyta` | 69 586 | 18 | 0 |

De 13 283 ytskiktsparen grupperades enligt modulens diagnostiska prioritet:

- 7 384 fiskerättsinvolverade
- 1 397 outrett-involverade
- 4 419 3D-involverade
- 83 konventionella 2D-par

Grupperna är diagnostik, inte rättsliga eller datakvalitetsmässiga felklassningar. Fiskerättsobjekt och 3D-representationer kan ha sakliga skäl till planimetrisk överlapp. 2D-skärning fastställer inte en 3D-konflikt. De 83 konventionella 2D-paren bör prioriteras för separat källgranskning, men får inte automatiskt repareras eller slås samman. De 18 `traktyta`-paren ska också granskas separat.

## Paket med ofullständig överlappskontroll

Följande fyra paket fick geometrisk validitets-/typkontroll, men ingen fullständig överlappssammanställning i denna körning: **0980, 1480, 2182 och 2514**. För 0980, 2182 och 2514 överskreds exekveringsfönstret vid försök till full körning. För 1480 avgränsades körningen till geometri-validitetsdelen; full överlappskontroll försöktes inte i denna omgång. Alla fyra hade 0 ogiltiga geometrier och 0 typavvikelser; 1480 hade två av de 12 icke-enkla gränslinjerna.

Överlappstotalerna ovan avser därför 46 paket och får inte beskrivas som nationella/50-pakets-totaler.

## Integritet och åtgärdsgränser

- Samtliga 50 original-ZIP verifierades mot manifestets storlek och SHA-256 och klarade strukturvalidatorn från main.
- Geometrikontrollerna öppnade GeoPackage read-only. Inga källgeometrier ändrades.
- Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering utfördes.
- Den lokala JSON-rapporten innehåller per-paketdetaljer och exempelpar och är ett arbetsresultat; den är inte en ersättning för den slutliga pin:ade körningen.

## Nästa steg

1. Etablera reproducerbar miljö med Python-version enligt projektets CI, NumPy 2.3.5 och Shapely 2.2.0.
2. Kör om samtliga 50 paket med exakt main-kod och kontrollera att resultaten överensstämmer.
3. Undersök prestandan för överlappsdelen i 0980, 1480, 2182 och 2514. Om den fortsatt överskrider exekveringsfönstret ska en separat, testad prestandaförbättring tas fram utan att ändra analysens semantik.
4. Granska de 83 konventionella 2D-paren och 18 traktyta-paren som diagnostiska fynd. Bevara FID, identitet och paketproveniens; ingen automatisk reparation eller deduplicering.

