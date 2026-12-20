# V1 disposable PostgreSQL/PostGIS rehearsal (candidate, HOLD)

Next gate after Skog #1910. Test-only SQL, not a production migration or an API.
The existing schema and migrations 002–007 remain unchanged. No real source data,
remote database, Supabase project, Azure resource or customer publication.

## Execution boundary

Linux, non-root, Python 3, locally available compatible PostgreSQL (14+ recommended)
and PostGIS server extension. The server binaries must resolve to one installation;
put its bin directory on PATH. No installation or download by this runner.
Use a trusted private execution environment and a reviewed checkout; never an
existing cluster or a customer database.

From repository root, non-mutating inventory:

```sh
python3 -B skogskoll/db/tests/v1-disposable/run_local.py --preflight
python3 -B -m unittest discover -s skogskoll/db/tests/v1-disposable -p test_run_local.py -v
```

**Only after separate owner approval of this local execution environment**, run:

```sh
python3 -B skogskoll/db/tests/v1-disposable/run_local.py --execute-local-disposable
```

The runner creates a private random /tmp directory, new cluster and fixed fixture DB,
with Unix socket permissions 0700, no TCP listener, no inherited PG/cloud settings,
and no external host/database/login options. It applies the exact repository SQL in
order, runs the existing atomic-ingestion smoke and the new transactional scenario,
then stops the server. Individual subprocess and SQL timeouts apply. On uncertain
shutdown the private directory is retained and the run fails; do not remove a
potentially running cluster. Local socket trust is solely for this private fixture.
See [PostgreSQL connection settings](https://www.postgresql.org/docs/current/runtime-config-connection.html)
and [pg_ctl](https://www.postgresql.org/docs/current/app-pg-ctl.html).

## Intended SQL assertions (not passed yet)

| Gate | Scenario |
|---|---|
| Worker and history | Actual existing start/page/finish/fail/register RPCs; expected page rollback on membership failure, first baseline silent, partial scan cannot seal, later unchanged row binds earlier exact history |
| Membership | Snapshot/scan/seen-ID coverage, content hash and historical geometry, missing member blocks seal, changed-existing candidate only |
| Customer scope | Two test users, radius and polygon; existing owner RLS and denied foreign update; fixture-only narrow release function, same pinned historical geometry after current row changes |
| Denial | Direct raw read and worker execution grants denied, anonymous and missing principal denied, disabled area or revoked current rights unavailable without deleting event history |

The fixture creates a minimal auth.uid() stub from a local trusted harness GUC;
this is **not JWT verification**. Actual PostgreSQL role and RLS assertions are
not yet executed. The changed-only event is explicitly inserted by the fixture:
no full classifier, production CAS, replay/concurrency, paging or migration proof.
One transaction means transaction-stable now() throughout; no chronological
ordering or across-release comparability proof. Further work must cover multi-session
transactions, durable atomic release, actual auth gateway and customer browser
parity before any production design or publication decision.

## Evidence at preparation

10/10 Python orchestration/safety unit tests pass with subprocess calls mocked.
Local preflight exit 2: initdb, postgres, pg_ctl, psql and pg_config unavailable.
No PostgreSQL cluster or SQL execution; actual PostGIS, RLS and cleanup on a real
server remain unknown. CI runs only the mocked Python checks, not the SQL scenario.

## Owner-dispatched hosted alternative (2026-12-20)

The owner approved one bounded synthetic GitHub-hosted run, no production access.
The ordinary database CI already uses `postgis/postgis:16-3.4`, including
migration 007. Both fixture runners now apply schema and 002–007 in the same order.

Use only the separate [owner one-shot workflow](../../../../.github/workflows/skogskoll-v1-disposable-db-one-shot.yml)
after review and merge. Create the dedicated branch `rehearsal/v1-postgis-owner-20261220` from the exact reviewed merged main commit (do not advance it). Select that branch, provide its exact reviewed SHA and
type `RUN_SYNTHETIC_V1_DB_ONCE`. The workflow verifies owner/branch/SHA/attempt
before checkout, verifies the commit is an ancestor of main through a read-only GitHub compare using the built-in contents-read token, disables credential persistence, uses the existing image tag
(resolved to and logs its image ID; tag is not immutable), and launches a new
non-root container with network none, no ports, read-only DB source mount,
bounded memory/CPU/pids/tmpfs, private socket and fresh cluster. The host pulls
the standard image; no network from the SQL container. Maximum job time 10 min.
The container runner uses the same fixed SQL file order as the local runner,
checks rollback and confirmed PostgreSQL stop, and host cleanup removes the
container. Existing CI is not modified to run the new scenario automatically.

No re-run attempt is permitted; a second independent manual dispatch is not
durably prevented and requires a new owner decision. No customer data/secrets,
no external DB, live/Azure/Supabase, migrations on production or publication.
A green result is only evidence for the synthetic scenario, not JWT, concurrent
CAS, actual source rights, full customer journey or a production readiness decision.
At preparation the actual new SQL is still unexecuted; workflow review and owner
dispatch remain. Retain the run ID, exact commit and job result before advancement.

## Dispatch race and recovery (2026-12-20)

[Attempt 1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50554525923) and
[attempt 2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555622736) both
failed before checkout: the entered main SHA differed from the dispatch SHA due to
parallel merges. Neither started the SQL container. Do not retry those runs.
After merging the branch-scope fix, create the dedicated branch once at a reviewed
main commit, verify its exact SHA, and request a new owner authorization for one
dispatch under the unchanged resource/isolation scope. Main may then advance without
moving the reviewed branch. Do not update the branch between review and dispatch;
SHA mismatch, non-main ancestry, other branch, actor, confirmation or repeat attempt
fails closed. There is no durable cross-dispatch ledger. The new SQL remains unexecuted.

## Verified hosted evidence: run #5 (2026-12-20)

Ägarstyrd [workflow #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557517679), [job 156000208181](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557517679/job/156000208181), attempt 1, actor dahlinrobert-lgtm, exakt granskad merge av #1928 `e5689b7f5ef8504f1677d37329f5fa6da4581b09`, branch `rehearsal/v1-postgis-owner-20261220`. Job/owner scope/main ancestry/checkout/SQL/cleanup success. Tidigare #1–4 stoppade före checkout, #3–4 valde main istället för körgrenen, #4 fel confirmation dessutom. Ingen ny dispatch. Postgres 16.4, PostGIS 3.4.3, PROJ 7.2.1 NETWORK_ENABLED=OFF. Faktisk image ID/digest `sha256:44126d872ac91993766c341e369c539e8196614321765d36a6f1bab0419a5fa5`. Tio granskade SQL-filer (bootstrap/schema/002–007/atomic smoke/membership-release) kördes med ON_ERROR_STOP; smoke explicit PASS, två ROLLBACK, post-rollback fixture_v1-schema saknas (kontroll DO success), exakt loggmarker `PASS: disposable SQL scenario and confirmed server stop`. Hostens container cleanup och exitkontroll success. Inga kunddata, ingen live-/Azure-/Supabase-produktionsåtgärd.

Verifierat i exakt fixture: faktisk worker-RPC page rollback vid membership-fel; tyst baseline; partial scan får ej seal; komplett unchanged refererar exakt historikversion från partial-run, missing membership stoppar seal; changed-existing kandidat exakt en; två syntetiska auth.uid GUC-principaler, befintlig owner RLS och nekat cross-owner update, radius/polygon match på pinnad historisk geometri trots ändrad current row, raw/worker/anon/missing principal/disabled/revoked nekas; eventhistorik finns kvar efter revoke. Källkod jämförd mot main `121b079bed7fb44cec4967fd47634e7dbb94c610`: inga ändringar i DB-scenario, migrationsfiler eller one-shot-workflow sedan bevisets commit.

Avgränsning: en övergripande transaktion med samma now(), test-only membership/seal/read_events, ändringskandidat explicit fixture, syntetisk GUC auth inte JWT. Ingen verklig multi-session concurrency, full durable CAS/classification/replay/chronology, atomic visibility under revocation race, faktisk PostgREST/backend auth eller browser, verklig nationell CRS/topologi/rättighet/lansering verifierad. Nästa arbetsområde: designa separat syntetiskt multi-session PostgreSQL-test för CAS, atomisk commit/rollback, concurrent revoke/read och retry/idempotens med konfliktutfall fail-closed; separat ägarbeslut före eventuell ny disponibel körning. Customer release HOLD kvarstår.

## Separate multi-session candidate (2026-12-20, not yet executed)

Run #5 remains evidence for the original single-transaction scenario. The new
candidate uses the same guarded fresh local cluster, after that scenario rolls
back. Only the separate owner-dispatched
[workflow](../../../../.github/workflows/skogskoll-v1-postgis-multi-one-shot.yml)
passes `--multi-session`. After merge and **new explicit owner authorization**,
create the fixed branch `rehearsal/v1-postgis-multi-20261220` at a reviewed merged
main SHA, select that branch in Run workflow, use its exact SHA and confirmation
`RUN_SYNTHETIC_V1_DB_MULTI_ONCE`. Do not re-run a previous run. Same isolated
non-root network-none container, no ports, same limits (max 10 minutes), no new
credentials, no production actions. The original owner workflow remains unchanged.

`multi-session.sql` creates a committed, disposable schema `fixture_multi` with
actual worker-created complete synthetic snapshots and changed-existing history,
plus a **candidate** head/event CAS and read-time policy lock; not a migration or
the full production membership/classifier. All fixture functions restrict the
scenario to READ COMMITTED; the harness observes actual lock wait via
`pg_stat_activity` / `pg_blocking_pids` before releasing the competing session.
No timing-only assertion. See [PostgreSQL 16 isolation](https://www.postgresql.org/docs/16/transaction-iso.html)
and [lock monitoring](https://www.postgresql.org/docs/16/monitoring-stats.html).

Intended assertions, pending actual execution:

- Competing CAS: one winner, stale loser, no uncommitted head/event visible,
  exact replay vs altered request conflict; no baseline event.
- Explicit rollback and actual client disconnect with open transaction; blocked
  exact retry must apply only once, retained head/event counts match.
- Two synthetic GUC users match historical event radius/polygon; foreign read
  denied, raw/worker grants denied. Rights revoke first and reader first both
  observe actual row locks; later reads fail closed without event deletion.
  Concurrent area disable hides Alice's result without affecting Bob.
- Drop test-only schema; existing outer runner confirms server stop and host
  cleanup. All synthetic rows are discarded with the fresh cluster. No shared or
  production DB, actual JWT, distributed response/revocation barrier, full
  classifier/membership CAS, source chronology, real rights, or customer launch.

23/23 local Python mock/owner-gate tests; YAML and Bash syntax OK. SQL and actual
parallel sessions cannot run here because local PostgreSQL/Docker are absent.
Hosted ordinary CI is not evidence that the new multi-session SQL has run.

## 2026-12-20 – V1 PostGIS multi-session #2 PASS och syntetisk HTTP/auth-grind (HOLD)

[Workflow #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651798489), [job 156294811560](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651798489/job/156294811560), completed/success, attempt 1, actor/trigger dahlinrobert-lgtm, workflow_dispatch från `rehearsal/v1-postgis-multi-20261220`, exakt `d1e495672922fe88d1c2f6c2f9ce3ee39200b61b`, korrekt confirmation. Owner scope, main ancestry, checkout och containersteget success. Fixture image SHA256 `44126d872ac91993766c341e369c539e8196614321765d36a6f1bab0419a5fa5`, PostgreSQL 16.4/PostGIS 3.4.3/PROJ 7.2.1 NETWORK_ENABLED=OFF. Faktiska loggmarkörer: PASS competing CAS/atomic visibility/exact replay; rollback + blocked exact retry utan duplicate; client disconnect rollback + blocked retry/replay; rights/read lock order, owner scope och retained events; concurrent area disable, annan owner opåverkad och raw/worker grants denied. PASS multi-session disposable scenario och confirmed server stop. Hostens container-cleanup/exitkontroll ingick i framgångsrikt containersteg. Tidigare #1 fel gren stoppade före SQL. Ingen ytterligare dispatch eller ändring av fast körgren. Bevis gäller exakt syntetisk fixture och READ COMMITTED; inte full durable membership/classifier, faktisk JWT/backend, generell distribuerad revoke/svar-barriär, produktion eller kundrättigheter.

Nästa offline-implementation: `skogskoll/tests/fixtures/customer-feed-http-fixture.mjs` återanvänder befintlig SQLite-baserad view/page/detail och owner-/rights-grind. Endast lokala Request/Response-objekt, fast `.invalid` origin, syntetisk Ed25519-signaturverifiering med strikt fixture-JWT-format, issuer/audience/parent supplied public key/sid/sub/tidsgräns, två artificiella principaler, sessionkontroll före/efter read och revisionrecheck även detail. GET list/detail; avvisa extra/dubbla parametrar, spoofad identitet, cookie, andra origins/raw routes, write; 200/400/401/404/409/503 och private no-store, inga råa backendfel. Återbrukar redan signerad cursor och gemensam kart-/historik-/feed-projektion; rättighetsrevoke och logout/expiry stoppar senare läsning. 7 nya testmetoder i befintlig `worker-membership-and-page-fixture.test.mjs` (befintligt CI-steg oförändrat), 62/62 lokala SQLite-suite-tester (55 tidigare + 7 nya) på Node 24.24.0, ingen ny dependency. Hosted Node 22 CI återstår. Signaturerna är verkliga men fixture-issuer, testnycklar, trusted callbacks och SQLite-view är inte produktion, faktisk Supabase Auth/PostgREST, RLS via JWT eller nätverks-/TLS-/cachebeteende. Ingen listener, sourcekontakt, migration, live Azure/Supabase eller extern kunddata.

Nästa konkreta grind: efter CI/merge förbered avgränsad separat testmiljödesign för faktisk Auth + två syntetiska testkonton och kundbegränsat läs-API över exakt pinnad release (inte worker service role i kundväg); verify session restore/logout/revocation, tokengräns och negativa anon/foreign/raw, pagination/version, map/history/feed. Utvärdera om befintlig testresurs är lämplig endast inom separat ägargodkänd read-only inventering; separat beslut om resurs, realm/testidentiteter, kostnad, secrets, nätverk/isolering och exakt engångskörning innan provisionering eller faktisk integration. Ingen riktig browseracceptans (0/8), nationell rättighets-/CRS-/klassificering eller lansering verifierad. Customer release HOLD. SOURCE_STATUS/DATA_OVERVIEW bedömda oförändrade.

