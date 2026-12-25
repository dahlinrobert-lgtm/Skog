# PM-025-A – bevara pausstatus i befintlig kärnbevakning (2026-12-25)

Work-ID: PM-025-A-WATCH-LIFECYCLE-002. Robert godkände alternativ A efter merge #2268 (bas `a004470f1ff1a67fee7a82a07e5664a39c1c6048`, PR head `bb4a6c1cabc91d58a2992e139d16fcfda85933e5`). Befintlig P1/partial; ingen planeringsstatus eller prioritetsändring. [Historisk reproduktion](PM025_WATCH_AREA_LIFECYCLE_REVIEW_2026-12-25.md) bevarad.

## Verifierat ingångsläge
Main AI_HANDOVER, SOURCE_STATUS, DATA_OVERVIEW, AGENTS, backlogg, regler, roadmap, beslut, V1-specifikation, web architecture och relevanta kod/testfiler lästa. #2268 PR/main job 160101433107 / 160102765460, UI 263/263 och customer-view SQLite 31/31 i råloggar, source-probe 51787655441/51788074374 success. AI-inkorg: 41 observerade öppna issues utan [AI-REVIEW], incoming README + AI-REVIEW-20261219-001; census ej komplett styrkt, ingen intake-mutation. Historisk diagnostik 4/4 körd mot oförändrad bas innan kandidatändring.

## Implementerad kandidat A
- Source och Pages repository: vanligt update utan uttryckligt booleskt enabled tar bort fältet från uppdateringspayload. Detta är inte read-copy-write från en potentiellt gammal editor; lagrad status lämnas orörd även om den ändrats efter att editorn öppnades. Befintligt explicit booleskt update-kontrakt och create-default true, autentiserad user_id, ID-filter och befintlig geometrivalidering oförändrade. Ingen ny status-write-väg eller kontroll i UI.
- Source och Pages match-preview: enabled:false utesluts före geometrihantering i båda matchPref-lägen, även för lokala listor. Legacy testområden utan enabled deltar som tidigare. Ingen ändring av verklig matchning, larm, kundkontrakt, providers eller lagring.
- Source och Pages index: lista visar Aktiv/Pausad för booleska värden, Status okänd annars. Ingen sparad bevakning och en lista där alla är pausade har olika återkoppling; gamla testkort rensas, ingen run för all-paused. Aktiv utan testresultat ger fortfarande legitim tomhet. Verifierade larm förblir okända i frånkopplat läge. Redigera, kartvisning och ta bort kvar.
- Befintlig in-memory browser-fixture modellerar nu partial update genom att merge:a fält med existerande rad; ingen browserstart, SDK eller verklig DB. Historisk diagnostik är kvar på sina gamla exakta pins (ska inte tolkas som ny acceptans).

## Lokal testning (Node 24.24.0, syntetiskt)
```sh
node --test skogskoll/tests/pm025-watch-area-lifecycle.test.mjs skogskoll/tests/watch-area-preview.test.mjs skogskoll/tests/watch-area-repository.test.mjs skogskoll/tests/browser-fixture.test.mjs skogskoll/tests/pm021-history-ui.test.mjs skogskoll/tests/customer-ui.test.mjs
python -B skogskoll/tests/browser/offline_browser.py --boundary-only
```
15 nya + 49 befintliga = 64/64 i vardera Europe/Stockholm, America/Los_Angeles, Pacific/Auckland. Exakt source/Pages handler- och modulparitet, actual save/history/render i Node VM med in-memory repository, stale editor med ändrad pausstatus i båda riktningar/radius/polygon, explicit bool-kontrakt, utelämnat enabled i vanlig payload, båda matchPref-lägen, legacy, inga sparade/aktiva, tomt aktivt, återhämtning och write-failure. Polygonjämförelse normaliseras över VM-realm (JSON). Syntax för båda inline modules och nya testet PASS. 4 mutationer (ta bort payload-skydd, paused-filter, all-paused guard, statusetikett) avvisade och exakt återställda, därefter 64/64. 3/3 mocked request-boundary tests PASS utan browserstart. Full CI och faktisk browser/ägartest återstår. Ingen live CRUD, auth/RLS, schema, kostnad, datakälla, workflow eller releaseändring.

## Preflight och nästa steg
2026-12-25T12:58:10Z: 23 observerade öppna PR, REVIEW; nio äldre handover-only overlap #595, #839, #1072, #1157, #1168, #1186, #1223, #1229, #1255. Inga aktuella observerade överlapp med kodfiler; inventory completeness ej styrkt. Teknisk bedömning: workstream-specifik minimal kodändring och unik append till gemensam handover; ingen reservation. Färsk recheck innan PR och före merge. Efter verifierad PR/main CI och merge: bedöm alternativ B (explicit pausa/återaktivera med fel/status och syntetisk isoleringsgrind), kräver separat ägarval. PM025 partial; PM021/PM028/PM035 verklig browseracceptans HOLD/NOT_RUN kvar. Ingen auto-merge.
