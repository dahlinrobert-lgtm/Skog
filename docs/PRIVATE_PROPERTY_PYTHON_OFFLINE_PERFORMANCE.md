# Privat fastighetssökning – första offline Python-prestandaprob

**Status 2026-12-13:** Syntetisk GitHub Actions-prob föreslagen i separat PR. Inga uppmätta CI-värden förrän körning verifierats.

## Kod och säkerhetsgränser
- Mäter befintlig `SyntheticIndexStore` + `private_search`, med befintliga kompletta tvåkommunfixtures för Luleå/Boden-koderna 2580/2582 men **endast fabricerade rader** (2).
- Publikation och integritetskontroll sker med befintliga manifest, checksums och aktiv pekare. Varje sökning återläser hela katalogen: ingen cache finns i denna kodväg.
- Tester: tidsåtgång för fixture och indexpublikation, första sökningen efter konstruktion, 20 upprepade sökningar och 20 lokala negativa sökningar, 20 nekade förfrågningar före indexläsning, 1/5/25/100 *sekventiella* anrop, Python tracemalloc-peak och diskstorlek. Rapporterar endast aggregerade storheter.
- `tracemalloc` är **inte** processens peak RSS eller container-minne. First search är **inte** Azure cold start. Sekventiella anrop är **inte** en äkta multi-property-operation eller concurrency. Normalisering och systemcache kan påverka warm-värden. GitHub-hosted Ubuntu är inte Azure Functions/Container Apps.
- Enbart `contents: read`, `pull_request` och manuell `workflow_dispatch`; ingen Azure/OIDC/secrets, kunddata, kommersiell serving eller nätverksanrop från testkoden. Befintliga `actions/checkout` och `setup-python` hämtas av Actions som vanligt.

## Efter CI
Granska GitHub-run SHA, logg, regressioner, first/warm p50/p95, disk-/minnesindikatorer, batchstorlek och integritetsgrind. **Avgör inte 512 MB / 2 GB / 4 GB utifrån endast två fabricerade källrader.** Nästa separat PR bör skapa kontrollerade större syntetiska fixtures (fler kommuner/registrerade referenser och indexstorlekar) och mäta verklig max RSS samt process-start/importtid. Därefter verifiera fortsatt att större fixtures inte orsakar felaktigt 'no_match' vid saknad kommun/korrupt release, och jämför runtimealternativ utan att provisionera resurser. Runtime och Container Apps miljöavgift/fri kvot/nätverk fortsatt öppna.
