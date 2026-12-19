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
