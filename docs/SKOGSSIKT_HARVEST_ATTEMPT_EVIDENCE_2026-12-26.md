# PM-025 – Avverkningsanmälningar: försök respektive komplett observation

Work-ID PM-025-HARVEST-ATTEMPT-003. Test-only, intern dokumentär repetition; ingen faktisk leverans-/rättighetsauktoritet.

## Befintlig arkitektur och verifiering

#2369 verifierad merged på `0a5d43b33c23c8f9bf6270bf6541f5979b6384a1`; head UI success; merge UI/build/report-build-status success, deploy cancelled. Senare main `91e0035d857a44cdf827bd00bed0559a7e571ccc` ändrade endast Samråd-repair-workflow/dok; berörda ingångsblobbar oförändrade. [Registerprojektion](SKOGSSIKT_SOURCE_REGISTRY_PROJECTION_2026-12-26.md) behåller metadata och tider separata. [Snapshotinventering](SKOGSKOLL_SNAPSHOT_INVENTORY.md) och [PM025 dagsobservation](PM025_SNAPSHOT_DAY_OBSERVATION_2026-12-25.md) visar skillnaden mellan eventlogg, committed observation och betrodd attempt-ledger.

| Befintlig yta | Användning / begränsning |
| --- | --- |
| `poll_runs`, `scan_sessions`, `scan_seen_ids` och migration 005 | Startmetadata, run/scan-identitet, terminal status, avstämd count/offset/seen-ID-count; service-role-only oföränderligt snapshotregister. Ingen faktisk DB-inspektion eller migration här. |
| `mapWorkerScanToSnapshotEnvelope` (9a3dee2253efc3e5b273f77ece68b72d3ff971b2) | Återanvänd oförändrad. Designerad mappning av source/product/endpoint/layer/query/coverage/schema/identity; descriptive comparability, inte integrity hash. |
| `scan-worker-core.mjs` | Checkpoint och count före varje page/final check; oförändrat antal bevisar inte oförändrade ID:n eller atomär leverantörssnapshot. |
| `snapshot_harvest_notifications_pilot.py` | Separat geografiskt avgränsad filmanifestmodell med stabil ID-inventory före/efter, count, filhash. Failure bevarar tidigare latest. Inte samma scope som worker. |
| `snapshot_store.py`, frozen national replay, national archive adapter | Andra arkiv och bevisdomäner; inte substitut för worker-run/seen-ID eller kundvisningsbeslut. Delta removed inte källbekräftad borttagning. |

Register-ID `skogsstyrelsen.harvest_notifications` respektive worker-ID `skogsstyrelsen:avverkningsanmalan` från observation-core är två olika identitetsdomäner. Registerblob `0d9135d808f518a96d06c910eeae01b91a3beabb` bevaras i provet; dataset-/lager-rättighet och faktisk scopebindning måste kvalificeras separat. Ingen ny ledger, DB-tabell, API, worker eller produktionsimport.

## Avgränsad replay

[Fixture](../skogskoll/tests/fixtures/pm025-harvest-attempt-evidence.mjs) tar bounded canonical JSON bytes och separat SHA-256 pin från isolerad harness; fast syntetisk scope (example.invalid), källnyckel/worker-ID, registerblob och max 32 försök. Binder poll-run/scan-ID, immutable startmetadata i bägge, tid, counts och separat syntetiskt seen-ID-count, samt exakt registered envelope mot återanvänd mapper. Dubblett, scope/rights/identity mismatch, future, tidsordningsfel, saknad registrering för complete och falsk uppgradering av partial stoppas. Delvis pågående scan måste vara sist och sakna terminala tider/registrering. Failed/abandoned med terminal failed run kan bevara tidigare complete. En okänd eller ej registrerad complete påstås inte vara lyckad. Saknad receipt = okänd. Starttid och sluttid för försök skiljs från captured_at. Inga event, removals eller alerts, även vid full/zero first baseline.

Pinned fixturebytes producerades från syntetisk testmodell och fixerades i testet; en separat caller-supplied digest för övriga manipulationer testar strukturen, inte autentiserad oberoende attest. Inget bevis på verklig, färsk eller komplett census av attempts, registrering, faktisk membership/IDs, externa bytes eller full-day coverage; ingen skyddad monoton witness eller transaktionsläsning här. Endast en sekventiell avgränsad testkedja; ej alla möjliga worker-/warning-/retryinterleavings. Ett saknat eller icke kvalificerat kvitto får inte tolkas som ingen förändring. Resultatet visar enbart syntetiskt latest attempt och last complete, alltid false för snapshot_evidence_verified, public_metadata_authorized, customer_display_authorized, whole_day_verified. Source date och freshness null. Ingen faktisk kundintegration eller SLA.

## Tester

Node 24.24.0: 9 nya + 14 befintliga adaptertester = 23/23 PASS, syntax PASS. Exakt aktuella adapter/observation-core/testblobbar lokalt verifierade. Fast syntetiskt kvitto SHA-256 `4185817d4523ae9b37e25e93c11881707a2243c847ac2e9c5b6f57f3234a0285`. Testar baseline->failed->partial (bevarad complete), missing, complete efter failure, zero-count utan removal, scope/rights/identity/registered envelope mismatch, counts, tidsordning, dubblett, future, pin/transportmutation. Ordinarie UI-testglob redan omfattar nya .test.mjs; hosted CI återstår. Inga live-anrop, workflowändringar, data, DDL, behörigheter, produktionsdrift eller extra resurs.

```sh
node --test skogskoll/tests/pm025-harvest-attempt-evidence.test.mjs skogskoll/tests/snapshot-envelope-adapter.test.mjs
```

## Nästa steg

1. Kvalificera faktisk read-only attempt/coverage-receipt-design från befintlig workerstore: avgränsad transaktionell källa, auktoritativ scope- och tidsordning, autentiserad oberoende custody/pin, full attempt-census/monoton witness, bevarad complete och tydlig unknown vid saknad evidens. Design/offline först; separat ägarbeslut före liveåtkomst eller DB-test.
2. Förena godkänd exakt produkt-/lagermetadata och rights med verifierad observation genom explicit separat allowlist. Behåll källdatum, reviewdatum, försök och komplett observation skilda.
3. Först därefter kvalificerad UI-koppling i PM-035 och tillgänglighets-/browseracceptans; export/larm/produktion respektive grindar. PM-025-B/D fortsatt partial.

AI-inkorg: title-search 0 öppna AI-REVIEW issues; main incoming README + ett utkast; separat reviewrepo ej fullt inventerat, ingen intake-mutation.

Reconciliation: preflight HOLD on moved main (Samråd overlap audit only); original candidate preserved. New candidate base `c738d4f4067c40eb0bf4afa8412c202e68a6c3b7`, all relevant input blobs unchanged by compare. Fresh review required.
