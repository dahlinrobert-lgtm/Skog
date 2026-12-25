# PM-025-B – separat snapshot-observation för vald historikdag (2026-12-25)

Work-ID PM-025-B-DAY-OBSERVATION-001. Bas `42126dad9cacf3e6dbd930480de4fb110dbd7c36`, verifierad merge #2270. Befintlig P1/partial. Detta är ett test-only steg, inte kund- eller releaseauktoritet.

## Ingång och faktiskt glapp
Main AI_HANDOVER, SOURCE_STATUS, DATA_OVERVIEW, AGENTS, backlogg/regler/roadmap/beslut, change-feed contract, V1 persistence/API mapping, web architecture, V1 audit och relevanta faktiska moduler lästa. #2270 PR/main job 160141251205 / 160142313854 success, rålogg UI 299/299, customer-view SQLite 31/31; source-probe 51800152986 / 51800487361 success. AI-inkorg: 41 observerade öppna issues utan [AI-REVIEW], incoming README + AI-REVIEW-20261219-001; census ej komplett styrkt, ingen intake-mutation.
Befintlig durable baseline-fixture validerar och bevarar komplett snapshot-kedja, tyst first baseline, CAS, rollback, gap/reappearance-suppression. Befintlig customer-view-parity-fixture filtrerar auktoriserade *event* på UTC detected_at-dag; med baseline-only på dag 1 ger dag 1 och osnapshottad dag 2 båda status ok + tom feed/history/map. Det är en legitim tom **eventlogg**, men inget bevis att dag 2 observerats. Nuvarande disconnected production feed säger okänt; ingen faktisk produktionsdefekt eller livebeteende fastställs.

## Kandidat (syntetisk, ej inkopplad)
- Utöka befintlig test-only durable-baseline-fixture med readBaselineObservationFixture: inom samma lästransaktion och verifierade immutable kedja produceras max 64 intern-observationer (capture, source/product/layer, fixture-rights evidence, baselineflagga härledd från faktisk jämförelse). Ingen ny ledger, schema-/DDL-/headalgoritm-/eventklassificering eller ändring av befintligt readBaselineFixture-resultat. Ej autentiserad oberoende attest eller observation av faktisk källcadence.
- Separat pm025-observed-day-view-fixture återanvänder actual createCustomerViewFixture för principal-/owner-/rights-/geometry-/event-/detailgrind. Samma fångade synkrona principal/clock/policy-frame; verifierad baseline-head stämmer även vid observation. Vald dag = UTC snapshot captured_at/detected_at (fixture, inte slutligt kundtidszonsbeslut). Ingen klientstyrd observation, scope, tid eller rights. Efter ok befintligt resultat krävs minst en committed capture och samtliga den dagens captures ska ha exakt source/product/layer + aktuellt matchande rights evidence, tillåten tid och skapad bevakning. Konservativ testregel, inte ny verklig rights-auktoritet. Den som bara ser ett misslyckat/ej persisterat försök kan inte skilja partial från ingen körning utan separat betrodd attempt-ledger.
- Kvalificerat svar återanvänder exakt befintliga event-ID/geometry/feed/history/map/detail, lägger endast till observation.status (baseline_only eller comparable_snapshot_observed) och whole_day_verified:false. Ingen intern capture-lista, hash, rårecord, snapshot/run-ID eller rights evidence i detta svar. Hela dygnets täckning är alltid **okänd**; en komplett jämförbar capture är inte bevis på 24h, geografisk fullständighet utanför avgränsad scope, leverantörens faktiska förändringstid eller kundens verkliga rättighet. Ingen ny larmhändelse eller backfill.
- Saknad godkänd observation, okänd/partiell, felande/inaktuell kedja eller rights -> unavailable i denna kvalificerade adapter (inga falska tomma projektioner); befintliga not_found/unauthenticated/invalid_request bevaras. Befintlig event-view/API/pagination/PM021-preview/selection och produktion anropar inte denna adapter. Ingen distribuerad atomisk policyrevocation; synkron testmodell.

| Syntetiskt fall | Kvalificerad status |
|---|---|
| Dag 1, första komplett baslinje | baseline_only, inga event |
| Dag 2, avbruten körning, inget commit | unavailable (inte verifierad noll) |
| Dag 3, komplett jämförbar capture | comparable_snapshot_observed, endast A changed och C first_seen i testet |
| Dag 4, tidigare B återkommer efter gap | comparable_snapshot_observed, inget nytt event för B |
| Dag med komplett oförändrad capture | comparable_snapshot_observed, tom eventlogg |
| Dag utan capture, felaktig rättighet eller framtida capture | unavailable |

## Testning
```sh
node --test skogskoll/tests/sqlite/*.test.mjs skogskoll/tests/snapshot-envelope-adapter.test.mjs skogskoll/tests/change-feed-contract.test.mjs
```
Node 24.24.0: 12 nya + 113 befintliga = 125/125 i vardera Europe/Stockholm, America/Los_Angeles, Pacific/Auckland. Samtliga fyra befintliga SQLite-suitefiler 12/14/43/31 (43 = tidigare 31 + 12 nya), 25 befintliga adapter/contract-testmetoder. Full PM021 preview deterministic bytes/CSP/paritet, faktisk SQLite chain/rollback/restart och gamla event fortsatt gröna. Nya bland annat complete-partial-complete + reappearance, missing vs baseline vs observed unchanged, exakta day/event/detail/geometri, rights expiry/revoke/mismatch, owner/disabled/anon, före area/efter now, två captures samma dag, stale head/konkurrerande faktisk commit, corrupted chain/fresh read, samma dependency-frame och invalid scope. Fem mutationer avvisade/restaurerade (no missing guard, no rights/time guard, no day filter, false full-day claim, derive baseline from empty events), därefter 125/125; syntax PASS. Full hosted Node22 CI återstår. Ingen verklig browser, live source, DB/API, kunddata, rättighets-, workflow-, kostnads- eller priority-ändring.

## Preflight och nästa steg
2026-12-25T14:41:14Z: 23 observerade öppna PR, REVIEW; nio äldre handover-only overlap #595, #839, #1072, #1157, #1168, #1186, #1223, #1229, #1255. Inga aktuella observerade överlapp men census ej auktoritativt komplett. Teknisk bedömning: endast testfixturer/-test, ny avgränsad doc, unik append; ingen reservation. Färsk recheck innan PR och före merge. Efter verifierad merge/CI: beslut om avgränsad separat PM021/PM028 offline preview-adapter som visar observation utan att föra in nya fält i befintliga signerade former/selection-kontrakt; alternativt fortsätt med explicit betrodd attempt/coverage-receipt design. Verklig full-day coverage, faktisk historik/rights/notification/API verifiering, browser host och ägaracceptans HOLD; PM025-B partial. Ingen auto-merge.
