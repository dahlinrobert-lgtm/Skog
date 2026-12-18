# PM-027 – Offline återställnings- och epoch-lineagegranskning

2026-12-18 (svensk tid). **NO-GO** för verklig sourcekontakt, produktionsauktoritet eller Azure-provisionering.

## Nuläge och testresultat

Skog [#1684](https://github.com/dahlinrobert-lgtm/Skog/pull/1684) mergad `b2a689167c81ad7454904ecd9ae004c2978de41a`; [offline CI #29](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252387934) rålogg 375/375 OK, snapshot #1672/customer UI #2334 success. Separat offline epoch-lineage review staged: atomiskt läst fyrfils-fixture census under lås, exact retained event chain + witness canonical state/challenge census digest + journal/checkpoint row-prefix, separat i förväg retained Pin över hela census. Explicit exact +1 custody/policy epoch, ny policy digest, old pin, challenge/exclusive expiry och review-only action; två separata test-HMAC roller (requester/owner), tredje witness-state key, distinct keys. Inert receipt med retained consumption och alltid successor_held=true, epoch_transition_applied=false; inga writes, migration, dispatch eller unhold. 389/389 lokala Python 3.12 tester OK (+14), hosted CI återstår.

## Kontrakt

- `scripts/rewetting_pilot_epoch_review.py` och `tests/test_rewetting_pilot_epoch_review.py` i befintlig offline CI. Observerar under third→fourth→journal→checkpoint BEGIN IMMEDIATE; inga writes. Exakt history/MAC, retained event equality, confirmed prefix och event-binding. Full canonical census digest inkluderar event head, full witness-state digest (även challenge census), consumption digest, journalhead och hold/nonce-completeness. Pin måste behållas separat innan review, aldrig härledas som auktoritet från en eventuellt återställd snapshot. Inga produktionsdata.
- Två domain-separated recovery test-HMAC på exact canonical review-intent, fasta scope/repo/fixture/action, old pin, +1 ny custody & policy epoch och ny policy-hash, fresh challenge/exclusive expiry enligt synthetic ticket; explicit distinct requester/owner/witness keys. Full observation jämförs mot separat retained pin efter MAC-test. In-memory one-use per reviewer-instans, ej beständig recovery-consumption. Ingen faktisk personlig auth eller godkännanderätt.
- Granskningsreceipt innehåller predecessor pin, successor policy/epoch, intent hash, recovery challenge och exact retained consumption (syntetiska identiteter), predecessor hold/completeness och successor_held=true. Ingen möjlighet att återansluta worker, ändra generation, mutera filer eller bevilja execution. Vid pending/unknown utan row redovisas noncecensus ofullständig; request/approval redan blockerade i deny-set, aldrig inferera okänd nonce. Vid mismatch deny. Alltid review-only.

## Tester och bevis

Known confirmed journal rows binder request/plan/run/nonce/approval/head-challenge; all intent request/approval-ID deny-set bevaras även utan journalrad, witness used-challenge census bevaras. Exact unresolved row får räknas endast när den matchar intent/unknown event digest + successor; vid saknad rad nonce_census_complete=false, pending/unknown/confirmed_hold bevaras; divergent pair/event/witness nekas. Tests: normal/denial/multirow/held/unknown/pending, exact successor/policy change & MAC roles, expiry/replay, stale retained pin, coherent all-four rollback och same-event-head witness challenge rollback med förankrad full census, oförändrade filbytes, one-use in-memory review. 14 nya tester.

## Begränsningar

Negativa kontroller: om den separat retained Pin återskapas från gamla filer kan en gammal census recenseras; återskapad reviewer kan upprepa den inaktiva review-receipten (one-use ej persistent). Ingen riktig epoch-växling, ny ledger, restoration, durable authority eller signerad faktisk recovery; receipt är endast granskningsbevis och kan inte användas för dispatch. Ingen verifierad person-/workload-auth, verklig clock, independent custody eller source/execution/live/publication.

## Nästa steg

Nästa: efter merge/grön CI, utvärdera separat beständig monoton lineage-reference utanför de fyra lokala filernas restore-domän; explicit recovery-request/receipt consumption och predecessor→successor CAS/restart-grind, utan att skapa verklig provider eller låsa policy. Dokumentera exakt färdigställandekriterier och feasibility för skyddad auktoritet kontra kvarvarande F03/identity/effective RBAC/ABAC/Shared Key/SAS/retention/kostnad innan ytterligare pilotaktivering. Owner personlig autentisering + separat teknisk requester oförändrat, Control no-self-approval oförändrad; ingen Azure-provisionering, provider/roll/lock/kostnad eller liveapproval godkänd. PM #103 12/56 adapterevidens, 44 utan; återvätning unknown, ingen ny inventory/källrapport. Source status/data overview bedömda, ej ändrade. Inga kund-/rättighets-/schema-/publiceringsändringar.
