# PM-035 – versionerade lokala filterinställningar (029)

#2471 verifierad mergad på afee92c674df35861c7c52aa8885e8ed5c7398d6. Main ordinarie [kund-UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52012112856) och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52012112858) rapporterade success, ej direkt fixture- eller browserbevis. Ägaren önskar fortsatt nästa steg samt en och samma privata förhandsvisningslänk för löpande granskning.

## Kandidat
Separat `skogskoll/tests/fixtures/pm035-filter-preferences-candidate.cjs` och riktat test, bygger på exakt #2471-generator (SHA-256 0217e84935ebae1ca6b9c7df45fcfe062068cde7a35daa599337dda2ebaa2f70). Tidigare data (nio fiktiva poster), SCB 2026-register, CSP, karta, logo och filtermodell kvar. Synlig version 029 och separat lokal status/rensningsknapp.

- Endast de två valen kommun-ID (fyrsiffrig kod eller ALL) och kategori, version=1 och referenceYear=2026, i exakt avgränsad syntetisk localStorage-nyckel. Ingen söktext, bevakning, event, autentisering, uppgift om användaren, logg eller backend. Ingen skrivning vid init/läsning, karta/vynavigering, sökning, bevakning eller partial. Skrivning endast efter uttryckligt val av kommun/kategori. Återställning tar endast bort den egna nyckeln; inga globala clear-operationer.
- Max 256 tecken vid läsning, strikt nyckelmängd, version/år, typ, kod och kategori kontrolleras. Ogiltig/okänd version eller kod ger standardvärden utan automatisk omskrivning. Storage kan vara nekad, t.ex. file://; då fungerar filter i minnet och synlig status förklarar begränsningen. Vid misslyckad skrivning/rensning påstås inte beständighet, tidigare sparade val kan återkomma.
- Privata offlineförhandsvisningsfilen kan versioneras på samma ägarvalda Library-länk efter kontroll av ID/version, ej hosting eller automatiserad publicering. Ingen privat filidentitet i repot. Föregående revisioner behålls enligt bibliotekets versionshantering. Faktisk filöppning/lagring i ägarens browser ej verifierad; samma fil-/browser-/originförutsättningar kan krävas vid omladdning.
- Ingen konto-, käll-, personuppgifts-, kunddata-, produktions-, rättighets-, workflow-, privat repo-, Azure- eller kostnadsåtgärd. Separat Sök/Utforska kvar. SOURCE_STATUS/DATA_OVERVIEW bedömda, ej ändrade.

## Lokalt test
```sh
node --test skogskoll/tests/fixtures/pm035-filter-preferences-candidate.test.cjs skogskoll/tests/fixtures/pm035-municipality-register-candidate.test.cjs skogskoll/tests/fixtures/pm035-flow-start-filter-candidate.test.cjs skogskoll/tests/fixtures/pm035-journey-selection-candidate.test.cjs skogskoll/tests/fixtures/pm035-v2-change-motifs.test.cjs
node skogskoll/tests/fixtures/pm035-filter-preferences-candidate.cjs 390 > /tmp/skogssikt-preferences-390.html
```
Node 24.24.0: 50/50 riktade testmetoder PASS (10 nya, 40 tidigare). Alla 291 kommunval × 4 kategorier i fake-storage roundtrip, versions-/kod-/storleksfel, nekad storage, exakt nyckelgräns, ingen implicit skrivning, actual inline-JS i VM mock-DOM vid 320/390 med simulerad omladdning, reset, felstatus; tidigare modellparitet bevarad. 25 tidigare input-/testblobbar matchade aktuell main. Mock är inte verklig browser/storage-/layout/AT-acceptans. 0 nya faktiska browserfall; tidigare 0/45 historisk portal, 0/8 real beta gates oförändrade. Ordinarie UI CI kör top-level .test.mjs, ej direkt denna .test.cjs; inga workflowändringar.

## Nästa
Ägarens granskning av uppdaterad privata offlinefil; prova kommun/kategori, ladda om samma lokala fil, kontrollera status och återställning. Vid blockerat file:// rapportera detta, ingen ny host eller policyändring. Därefter avgränsad händelseradskandidat med datum, areal, källa, aktualitet och tydlig evidens/unknown, endast fiktiva värden tills separat godkänd käll-/scopeprojektion. Faktisk browser/AT och privat beta/hosting fortsatt egna grindar. Preflight 23 observerade öppna PR med fillistor, nio äldre handover-only REVIEW, inga observerade aktuella överlapp; census ej oberoende komplett. Ingen auto-merge.

Ny preflight: main df9cf1aee9d5872513576d80f7e950051ad4db37 tillförde endast den separata Sentinel/ortofoto-studien; 25/25 tidigare input-/testblobbar matchade även denna pin och 50/50 riktade testmetoder passerade igen.

Publiceringspreflight: ny PR #2473 ändrar docs/AI_HANDOVER.md och PM-035 privat beta; HOLD enligt ägarens konfliktregel. Ingen branch/PR skapad för 029. Privat HTML-granskningsfil versionerad separat, ej main eller beta.

HOLD löst: #2473 verifierad merged, bas 0e0dbd5b0eda1032cef171e677d842e31206f88b. Compare från df9cf1a visar separat metadataarbete (inklusive central handover) och Sentinel-syntetisk fusion, inga ändrade kandidatberoenden. 25/25 tidigare input-/testblobbar matchade denna pin; 50/50 testmetoder PASS igen och HTML SHA-256 30076781a93a96736752b3c783600cfb9bc2d2b5eb1f6152bcd13c907ceabe21. 23 observerade öppna PR med fillistor, nio äldre handover-only REVIEW, inget nytt överlapp. Publicering sker separat för 029, utan ändring av privat beta.

Slutlig preflight: ytterligare öppen #2475 kontrollerad, endast tre disjunkta Sentinel-filer; 24 observerade öppna PR.
