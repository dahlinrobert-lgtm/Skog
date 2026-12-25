# PM-025-A – granskning av bevakningsområdens livscykel (2026-12-25)

Work-ID: PM-025-A-WATCH-LIFECYCLE-001. Bas: `af0a513d382d009b83cd58b9e20fe5252e586440` (merge #2267, head 8bf5a5b46ffef3f6b87090e62b9ec52fd4f094b0). Befintlig P1, status partial oförändrad. Vald efter PM038 rådgivande enhetsmatris; mobil/repoarbete utan privat data. Ingen ny uppgift/prioritet.

## Underlag och tidigare verifiering
Main AI_HANDOVER, SOURCE_STATUS, DATA_OVERVIEW, AGENTS, backlogg, regler, roadmap, beslut, web architecture, V1 audit/specification och relevanta moduler/fixtures lästa. #2267 PR/main customer UI job 160096588168 / 160099046743 success; rålogg 263/263 UI och SQLite customer-view parity 31/31 båda. PR snapshot storage success, main snapshot storage ännu in_progress vid observation; inget påstående om senare resultat. Ingen ny dispatch. AI-inkorg read-only: 41 observerade öppna issues utan [AI-REVIEW]-träff, incoming README + AI-REVIEW-20261219-001.UTKAST.md; inventering inte auktoritativt komplett, ingen intake-åtgärd.

## Faktisk kod och reproduktion
V1-specifikationen kräver paus/återaktivering via befintligt enabled-fält. Backend-adaptern mappar enabled till `area.enabled !== false` både radius/polygon. Repository läser tillbaka enabled, men index getCurrentArea lämnar fältet utanför; save-handlaren skickar hela editorobjektet till update. Pausad rad blir därför true via befintlig adapter. renderAreas visar namn/geometri och redigera/karta/ta bort, men ingen uttrycklig status eller paus/återaktivering. createLocalMatchPreview itererar över samtliga områden även enabled:false; matchPref styr geografisk match, inte områdets pausstatus. PM021 syntetiska kundkontraktet filtrerar däremot disabled. Inga slutsatser om live auth, RLS eller verkliga aviseringar.

Ny historisk opt-in diagnostic `skogskoll/tests/fixtures/pm025-watch-area-lifecycle-review.mjs`: fasta SHA256 för source/Pages HTML, repository, preview, geometry och befintlig in-memory client. Exakt source/Pages-paritet för editor/render, save- och history-preview-handler samt preview-modul. Node VM exekverar original getCurrentArea, renderAreas och save-listener med minimal DOM-shim, verkligt repository och befintlig syntetisk in-memory klient; inget SDK/nätverk. Matchmodul körs direkt, ingen faktisk browser eller skärmläsare. Två geometrityper och två matchPref-lägen.

| Scenario | Observerat på gammal kod |
|---|---|
| Pausad cirkel/polygon + aktiv cirkel, matchPref=true | 3 matchande par inklusive de två pausade |
| Samma, matchPref=false | 6 par, 3 geografiska matchningar inklusive de två pausade |
| Redigera pausad cirkel | Namn sparas, enabled false → true |
| Redigera pausad polygon | Namn sparas, enabled false → true |

```sh
node skogskoll/tests/fixtures/pm025-watch-area-lifecycle-review.mjs --characterize
node --test skogskoll/tests/watch-area-preview.test.mjs skogskoll/tests/watch-area-repository.test.mjs
```
4/4 historiska scenarier i Europe/Stockholm, America/Los_Angeles, Pacific/Auckland; 10/10 befintliga tester; node --check PASS; utebliven flagga och ändrad source-pin avvisade, original återställt. Historisk reproduktion av defekter, **inte** acceptans av beteendet. Inte del av default CI-testglob; efter fix ska reproduktion köras mot pinnad historisk version, nya regressionsfall assertar önskat beteende.

## Ägarval – föreslaget nästa steg
A (rekommenderat): begränsad korrigering i befintliga source/Pages-flöden, vanlig redigering får inte implicit ändra enabled (utred smal update-payload utan fält för att inte återaktivera efter samtidiga statusändringar); befintligt explicit false utesluts från alla lokala matchningslägen, med kompatibilitet för legacy synthetic rows utan enabled; sparad lista visar status och history skiljer inga sparade från inga aktiva. Nya tester för båda geometrier, aktiv/pausad, matchPref true/false, legitim tomhet, bortfall och mutationer. Ingen ny pause-write, auth-policy, backend/schema, data/provider eller larmaktivering. B (senare separat): explicit pausa/återaktivera i UI via befintligt enabled, med säkert bekräftat statusbyte och fel-/sessionhantering, syntetisk tvåkontosgrind och separat mandat före live. Behåll PM025 status partial och PM021/PM028/PM035 verklig browseracceptans HOLD/NOT_RUN. Ingen ändring av produktionskod i denna PR.

## PR-scope och begränsning
Preflight 2026-12-25T12:47:06Z: 23 observerade öppna PR, samma main före/efter, REVIEW: nio äldre AI_HANDOVER-only överlapp (#595, #839, #1072, #1157, #1168, #1186, #1223, #1229, #1255), inga observerade aktuella överlapp. Inventeringens fullständighet inte styrkt. Teknisk bedömning: endast unik append till gemensam handover, två nya workstream-specifika filer, ingen aktiv observerad konflikt; race och mergeability måste recheckas. Ingen reservation eller mergeautomatik. Inga privata data, live CRUD, browser, provider, workflow- eller produktionsändringar. Kostnad/usage okänd. Nästa: granska PR; efter merge och uttryckligt val A, färsk preflight och regressionsskyddad kandidat.
