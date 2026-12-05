# Lantmäteriet 2026.12 – attributsemantisk read-only-audit, KN2580

**Kontrolldatum:** 2026-12-05  
**Källpaket:** `Skogskoll/lantmateriet/validation-sample/fastighetsindelning_kn2580.zip`  
**Status:** genomförd read-only-inventering; resultaten gäller endast KN2580.

## 1. Källintegritet och metod

- ZIP-storlek: **28 033 470 byte**.
- SHA-256: `F3C7FF06256A5F810737253EE921476DE3B045F8966FDF4B5A46FEDCE075E1F9`.
- Storlek och SHA-256 matchar KN2580-raden i `download_manifest.csv` exakt.
- ZIP innehåller ett GeoPackage: `fastighetsindelning_kn2580.gpkg`, 74 293 248 byte.
- SQLite öppnades med `mode=ro`. Endast attributkolumner lästes; geometri lästes inte.
- Körmiljö: Python 3.13.5 och standardbiblioteket. Ingen Shapely-/GDAL-operation ingick.
- ZIP/GPKG och källdata ändrades inte.

## 2. Lageröversikt

| Lager | Features | Unika objektidentiteter | Unika registerreferenser | Referensgrupper med flera features | Flera objekttyper inom samma referens |
|---|---:|---:|---:|---:|---:|
| `registerenhetsomradesyta` | 34 599 | 34 599 | 26 038 | 2 409 | 22 |
| `registerenhetsomradespunkt` | 393 | 393 | 328 | 44 | 6 |
| `registerenhetsomradeslinje` | 810 | 810 | 327 | 93 | 0 |
| **Totalt** | **35 802** | **35 802** | – | – | – |

Ingen upprepad `objektidentitet` hittades inom lagren eller mellan lagren.

## 3. Registerenhetsreferens och representationer

- **26 405** unika, icke-null `registerenhetsreferens` förekommer sammantaget i de tre lagren.
- **267 referenser** förekommer i mer än ett lager.
- **101 referenser** har mer än en objekttyp över lagren; 85 av dessa förekommer också i flera lager.
- I ytskiktet har 2 409 referenser flera polygonfeatures. En registerreferens motsvarar alltså inte exakt en polygonrad.
- I punktlagret har 44 referenser flera punktfeatures; i linjelagret har 93 referenser flera linjefeatures.

Fördelning av referenser med flera objekttyper över alla lager:
- 78: `andelsfastighet` + `fastighetsområde`
- 12: `fastighetsområde` + `sämjedelad fastighet`
- 7: `fastighetsområde` + `fastighetsutrymme`
- 4: `andelsfastighet` + `fastighetsområde` + `sämjedelad fastighet`

Detta är observerade kombinationer, inte en juridisk klassning. `objekttyp` måste följa med i modellen.

## 4. Beteckningskomponenter och etikett

### 4.1 Basfält

Bland de 26 405 referenserna fanns 26 405 distinkta kombinationer av:

`kommunkod + trakt + block + enhet`

Ingen sådan kombination kopplade till mer än en `registerenhetsreferens` i KN2580, när yta, punkt och linje räknades tillsammans. Det är empiriskt stöd för komponenterna som kandidat-/sökfält i denna kommun, men **inte** en verifierad nationell unikhetsregel.

I ytskiktet hade samtliga 2 409 referensgrupper med flera features samma basfält `kommunkod/trakt/block/enhet`; variationen låg i andra attribut, särskilt `omradesnummer` och `etikett`. Ett exempel är en referens i Mörön med 44 polygonfeatures, samma basfält `2580 / MÖRÖN / 1 / 6`, men olika områdesnummer och etiketter som `1:6>1`, `1:6>2` etc.

### 4.2 Etikett är inte en enkel universell parsernyckel

- Ytskiktet har 366 null/tomma etiketter.
- Punktlagret har 280 av 393 etiketter med parentesform; motsvarande form förekommer inte i yta/linje i detta paket.
- För `fastighetsområde` matchade 28 902 av 32 336 icke-tomma etiketter ett enkelt diagnostiskt mönster av typen `block:enhet` med valfritt suffix. 3 434 matchade inte, bland annat numeriska etiketter och A/B-varianter.
- För `samfällighetsområde` matchade 1 517 av 1 517 etiketter ett enkelt diagnostiskt `s:enhet`-mönster; 828 hade suffix och 689 saknade suffix.
- De sex `fiskesamfällighet`-raderna använde `fs:enhet>nummer`-form.
- En `fastighetsområde`-rad hade etiketten `10:18>22` men `omradesnummer=2`. Suffixet kan alltså inte utan undantag tolkas som samma sak som `omradesnummer`.

Detta är mönsterobservationer, inte en implementerad parser eller normativ beteckningsgrammatik. Ingen normalisering har gjorts.

### 4.3 Sämjelittera

`samjelittera` har värde på 10 ytrader: **A på 6 rader och B på 4**. Observerade etiketter innehåller samma A/B-komponent, exempelvis `20:7 A>1` och `20:7 B>5`. Fältet ska bevaras separat.

## 5. Nullreferenser och outrett-relation

Ytskiktet har 713 polygoner utan `registerenhetsreferens`:
- 489 `outrett samfällighetsområde`
- 224 `outrett fastighetsområde`

Kontroll av `outrettomradesinformation` gav:
- 713 rader; 0 null och 0 dubbletter i `omradesreferens`.
- 0 referenser utan matchande `registerenhetsomradesyta.objektidentitet`.
- 0 rader där `registerenhetsomradesytaid` saknar lokal FID-match.
- 0 outrett-polygoner utan motsvarande informationsrad.

Detta verifierar intern relationstäckning i KN2580. Outrett-objekten ska lösas via sin särskilda relationsmodell, inte genom en påhittad registerreferens.

## 6. Slutsatser för sökmodellen

1. Använd `registerenhetsreferens` som registerenhetsrelation där den finns, men tillåt flera källfeatures per referens.
2. `kommunkod`, `trakt`, `block` och `enhet` är en lovande kombination för att hitta kandidater i KN2580. Detta måste testas i andra kommuner innan en generell regel införs.
3. Bevara `omradesnummer` och `samjelittera` separat.
4. Visa `etikett` exakt med lager- och objekttypkontext; använd den inte ensam som långsiktig nyckel.
5. Bevara `objektidentitet`, lager, FID, paket/snapshot och samtliga källattribut.
6. Om flera kandidater uppstår i andra kommuner ska resolver returnera flera kandidater; den får inte gissa eller slå ihop objekt.
7. Hantera outrett via `omradesreferens` → `objektidentitet` och `registerenhetsomradesytaid` inom samma leverans.

## 7. Begränsningar och nästa steg

- Resultaten gäller enbart KN2580 och är ingen nationell unikhetsgaranti.
- Diagnostiska etikettmönster ersätter inte fullständig 2026.12-attributdokumentation.
- Analysen säger inget om geometri, topologi, grannskap eller juridisk gränsriktighet.
- Ingen reparation, union, förenkling, deduplicering, import, Azure-write, gallring eller kundpublicering har skett.

**Nästa steg:** kör samma attributaudit mot de 17 redan granskade kommunpaketen och jämför basfältens kandidatunikhet, suffix-/områdesmönster, sämjelittera och referensdelning innan en kundresolver utformas.
