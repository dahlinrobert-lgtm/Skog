# PM-027 – Beständigt supervisor event-head-vittne (fjärde lokal fixture)

2026-12-18 (svensk tid). **NO-GO** för verklig sourcekontakt, produktionsauktoritet eller Azure-provisionering.

## Verifierat nuläge

Skog [#1682](https://github.com/dahlinrobert-lgtm/Skog/pull/1682) mergad `29bc56aefb3bad95cd9049d99cc60541abaf713a`; [offline CI #28](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50183931739) rålogg 359/359 OK, snapshot #1670/customer UI #2331 success. Fjärde lokal SQLite witness-fixture staged med explicit genesis-only init, separat fil i testet, autentiserad canonical state med eventkedja och sorted used challenges i samma transaktion (domain-separated test-HMAC), exact schema, max 512 KiB/257 events/1024 challenges, fixed policy/custody epoch. BEGIN IMMEDIATE/DELETE journal/FULL synchronous, CAS mot retained event-head, proof först efter commit, no cache/auto-bootstrap/repair. Tidigare in-memory fixture public constructor och tidigare tester bevarade. 375/375 lokala Python 3.12 tester OK (+16), hosted CI återstår.

## Implementerat kontrakt

- Ny `scripts/rewetting_pilot_durable_event_anchor_rehearsal.py` och `tests/test_rewetting_pilot_durable_event_anchor_rehearsal.py`, endast offline workflow. Explicit setup med exakt genesis i de tre föregående domänerna och ny exklusivt skapad fjärde fil. Alla fyra paths distinkta; saknad fil, symlink/alias och fel schema stoppar, ingen auto-enrollment. Public memory witness entry oförändrad; privat common setup används endast av explicitly typed fixture wrappers.
- Authenticated canonical state med eventkedjan och den förbrukade challenge-mängden i en SQLite-rad. State-MAC med en annan domän än proof-MAC, samma fjärde separata testnyckel; verifiera storlek, typ, MAC, exact canonical bytes, eventhistoria, policy/epoch och bounded unique sorted challenges före användning. Ingen extern auktoritet. Varje proof eller CAS läser befintlig state; BEGIN IMMEDIATE, atomisk update av state/MAC och COMMIT före proof-response. Efter commit jämför gate exact proof/current pin och local readback. Challenge consumption persisteras även för current proof. Ingen reuse/omförhandling efter okänd kvittens.
- Local intent måste vara committat och witness successor kvitterat innan worker dispatch; local outcome + witness successor före caller receipt. Tidigare pending/unknown/terminal hold eller mismatch kan inte auto-promotas. Exakt confirmed reopen tillåter endast explicit distinkt ny fixture-request, med dedup av alla tidigare konsumerade godkännanden.

## Lokala tester

Faktiska POSIX process-exits före/efter current-proof, intent- och confirmation-anchor commit; pre-commit current challenge kan prövas igen (ingen proof utgiven), post-commit challenge förblir förbrukad. Intent innan witness commit => mismatch/reopen denial; efter witness commit före dispatch => exact pending hold och 0 journal rows. Confirmation före witness commit => mismatch trots journal commit; efter båda commits men förlorad caller receipt => explicit fresh reopen, duplicate block, inga auto-retries. Två samtidiga processer, samma challenge resp. samma prior CAS, exakt en lyckas. Tamper/wrong key/epoch, missing/alias, explicit non-genesis init, fourth-only event rollback och all-three rollback med retained fourth stoppar.

## Begränsningar och negativa kontroller

Negativa kontroller: samtidig rollback av alla fyra lokala filer kan replaya reservation. En äldre autentiserad witness image med samma event-head men tidigare challenge census kan återanvända challenge, eftersom ingen oberoende monoton pin finns. HMAC är syntetisk, inte verklig custody; ingen verifierad kraftbortfallstålighet, isolerad persistent tjänst eller nätverksgräns. Process-exits testas i fixture med lokala filer, inte oberoende live witness. Ingen verklig recovery/epoch transition implementerad; allt authority/clock/custody/ledger/execution/source/live/publication false.

## Nästa tekniska steg

Nästa: efter merge/grön CI implementera separat offline recovery/epoch transition-kontrakt som binder retained predecessor event-head + challenge-census digest, exakt ny policy/epoch, förbrukade approval/request/nonce-identiteter och sticky pending/unknown/terminal hold. Explicit authenticated synthetic recovery intent och verifierad lineage; ingen auto-unhold/restore/replay eller authority från en äldre MAC-giltig snapshot. Bedöm därefter verklig monoton auktoritet utanför runner/admin-/restore-domän. Ingen provider/roll/lock/kostnad/Azure-provisionering godkänd. Ägarval personlig autentisering + separat teknisk requester oförändrat, Control no-self-approval oförändrad. F03/MFA/effective RBAC/ABAC/Shared Key/SAS/kostnad/retention kvarstår. PM #103 12/56 adapterevidens, 44 utan; återvätning unknown, ingen ny inventory/källrapport. Source status/data overview bedömda, ej ändrade. Inga kund-/rättighets-/schema-/publiceringsändringar.
