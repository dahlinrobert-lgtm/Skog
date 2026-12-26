# PM-035 – flödet som startvy med kommun- och kategorifilter (027)

Ägarbeslut 2026-12-26: Start ska direkt vara radvis händelseflöde, med kommun-dropdown och horisontellt Allt/Skog/Naturvård/Djur-val. Utgå från [tidigare alpha-bevakning](bevakning.html), inte ersätt den. Den äldre sidan har radvisa aktivitetskort, separata skog/djur-filter, Nordmaling-specifik källfråga samt stödjande karta. Vi återanvänder interaktionsprincipen, inte dess externa queries eller produktions-/rättighetsantaganden.

## Avgränsad kandidat

På verifierad main 7077329fc55133ba169654143541698952e79160 efter #2468: separat `skogskoll/tests/fixtures/pm035-flow-start-filter-candidate.cjs` och riktat test, byggd på exakt pinnad #2441 selection (SHA-256 d7c67c90c78d37b47a9dd8bd7e7c77eaebddb0c84c0c6cb516135e2adffd2861). Återanvänder parentens logo/CSS, CSP, sju oförändrade skogliga objekt/motiv, journeyModel och integrerad kartmodell/rendering. Två nya fiktiva exempel X08 naturvårdsbränning och X09 älgstatistik, med neutrala egna symboler och uttryckligen schematiska kartpositioner; tilldelad kommun/datum är enbart testmetadata. Ingen ny datakälla, verklig observation, metodklass eller juridisk disposition.

- Start = flöde, sortering fallande fiktivt datum och stabilt ID vid likadatum. Fyra provkommuner och Alla kommuner, inte ett komplett officiellt kommunregister. Fyra kategorier, exakt tillåtna värden, native select och horisontella native knappar med aria-pressed.
- Karta och flöde har samma filter och händelse-ID, stöd för karta-till-flöde, vald detalj och provbevakning. Separat sök/Utforska utöver kartan ingår inte i denna iteration; tre fungerande huvudvyer (Start, Karta, Min bevakning). Första versionen av filtervalen lever enbart i minnet över vynavigering, inte efter omladdning. Permanent inställningslagring och riktig kommunlista senare efter granskning.
- Vid filterbyte rensas dolt valt objekt utan att radera bevakning. Sparade objekt utanför filtret syns med status, öppnas inte genom att tyst återställa filter. Ofullständig läsning visar okänt antal, inga aktuella marker eller detaljer, ingen falsk noll eller ersättningshändelse. Komplett fiktivt tomt filter är endast ett tomt urval i testkatalogen, inte verklig täckning. Ingen kund-/källoperation, persistens, larm, server, nätverksrequest, ny kostnad eller release.
- Befintliga PM-035 original och tidigare offlineportal oförändrade; ny generator får egen revision och kräver separat granskning innan integrering. Source status och dataöversikt bedömda, ej ändrade.

## Lokalt test

```sh
node --test skogskoll/tests/fixtures/pm035-flow-start-filter-candidate.test.cjs skogskoll/tests/fixtures/pm035-journey-selection-candidate.test.cjs skogskoll/tests/fixtures/pm035-v2-change-motifs.test.cjs
node skogskoll/tests/fixtures/pm035-flow-start-filter-candidate.cjs 390 > /tmp/skogssikt-flow-filter.html
```

Node 24.24.0: 31/31 riktade testmetoder PASS (10 nya, 21 tidigare). Alla 20 kombinationer per 320/390, ordning, identitetsparitet, tomt/partial, sparbevarande, ogiltiga värden, faktisk inline-JS i VM mock-DOM, fokusdestinationer, native kontrollmarkup, CSP och determinism. 20 hämtade tidigare input-/testfiler matchade exakt nya main. Mock är inte faktisk browser/layout/AT/visuell acceptans; 0 nya verkliga browserfall, tidigare 0/45 actual portal browser och 0/8 real beta gates oförändrade. Inga nya workflows, ingen faktisk CI-körning av denna revision ännu.

## Nästa

Ägarens återkoppling på offlinekandidat, separat kvalificerad browser-/AT-/mobilgranskning och därefter separat kandidat för full kommunlista, inställningspersistens och auktoriserad käll-/scopeprojektion. Behåll Azure regional access HOLD samt privat betakvalificering oberoende. Ingen ny hosting eller skarp produktionsintegration.

Preflight: #2468 verifierad merged, 23 observerade öppna PR med fillistor, nio äldre handover-only REVIEW, inga observerade aktuella överlapp i målfiler. Census ej oberoende komplett. Unik append på färsk main; ägargranskning, ingen auto-merge.
