#!/usr/bin/env bash
# Inside the already guarded disposable local cluster only. No external target.
set -euo pipefail
umask 077
[[ $# == 1 && "$(id -u)" != 0 && "$1" =~ ^/tmp/skogssikt-v1-db-[A-Za-z0-9]+/socket$ && -S "$1/.s.PGSQL.5432" ]] || exit 2
socket="$1"
work=$(mktemp -d /tmp/skogssikt-v1-multi-XXXXXXXX)
a_pid= b_pid=
cleanup() {
  local rc=$?
  trap - EXIT
  for pid in "$a_pid" "$b_pid"; do
    if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  done
  if [[ "$rc" != 0 ]]; then
    for log in "$work/a.log" "$work/b.log"; do [[ ! -f "$log" ]] || cat "$log" >&2; done
  fi
  rm -rf -- "$work"
  exit "$rc"
}
trap cleanup EXIT
# Avoid fragile PGOPTIONS whitespace encoding: server defaults READ COMMITTED,
# every fixture function checks it explicitly.
export PGOPTIONS="-c skogssikt.local_fixture=yes -c statement_timeout=30000 -c lock_timeout=15000"
base=(psql -X -w -qAt -v ON_ERROR_STOP=1 -h "$socket" -p 5432 -U postgres -d skogssikt_v1_fixture)
guard="DO \$\$ BEGIN
 IF current_database() <> 'skogssikt_v1_fixture' OR inet_server_addr() IS NOT NULL
 OR current_setting('listen_addresses') <> '' OR current_setting('skogssikt.local_fixture',true) IS DISTINCT FROM 'yes'
 OR current_setting('transaction_isolation') <> 'read committed'
 THEN RAISE EXCEPTION 'disposable READ COMMITTED fixture required'; END IF;
END \$\$;"
sql() { PGAPPNAME=fixture_multi_observer "${base[@]}" -c "$guard" -c "$1"; }
expect() {
 local actual
 actual=$(sql "$1")
 [[ "$actual" == "$2" ]] || { printf 'Expected %s, got %s\n' "$2" "$actual" >&2; exit 1; }
}
wait_for() {
 local query="$1" value
 for ((i=0;i<100;i++)); do
   value=$(sql "$query")
   [[ "$value" == t ]] && return 0
   sleep 0.05
 done
 echo "Timed out waiting for observed database barrier" >&2
 exit 1
}
start_a() {
 rm -f "$work/a.fifo"; mkfifo "$work/a.fifo"
 exec 9<>"$work/a.fifo"
 PGAPPNAME=fixture_multi_a "${base[@]}" <"$work/a.fifo" 9>&- >"$work/a.log" 2>&1 &
 a_pid=$!
 printf '%s\n' "$guard" 'BEGIN;' "$1" >&9
 wait_for "SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='fixture_multi_a' AND state='idle in transaction')"
 for ((j=0;j<100;j++)); do
   if grep -Fxq "$2" "$work/a.log"; then
     wait_for "SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='fixture_multi_a' AND state='idle in transaction')"
     return 0
   fi
   sleep 0.05
 done
 echo "A did not reach expected result" >&2; exit 1
}
start_b() {
 PGAPPNAME=fixture_multi_b "${base[@]}" -c "$guard" -c "$1" 9>&- >"$work/b.log" 2>&1 &
 b_pid=$!
 # No timing-only assumption: observe the actual lock wait against A.
 wait_for "SELECT EXISTS(SELECT 1 FROM pg_stat_activity b JOIN pg_stat_activity a
 ON a.application_name='fixture_multi_a' AND a.pid=ANY(pg_blocking_pids(b.pid))
 WHERE b.application_name='fixture_multi_b' AND b.wait_event_type='Lock')"
}
finish_a() {
 printf '%s\n' "$1;" '\q' >&9
 exec 9>&-
 wait "$a_pid"; a_pid=
}
finish_b() {
 wait "$b_pid"; b_pid=
 [[ "$(cat "$work/b.log")" == "$1" ]] || { echo "B unexpected result" >&2; exit 1; }
}
state="SELECT revision::text||':'||(SELECT count(*) FROM fixture_multi.events)::text FROM fixture_multi.head WHERE id=1"
alice="SET LOCAL ROLE authenticated; SET LOCAL \"request.jwt.claim.sub\"='00000000-0000-4000-8000-000000000101';"
bob="SET LOCAL ROLE authenticated; SET LOCAL \"request.jwt.claim.sub\"='00000000-0000-4000-8000-000000000102';"
read_alice="SELECT coalesce(fixture_multi.read_latest('00000000-0000-4000-8000-000000000111'),'HIDDEN');"
read_bob="SELECT coalesce(fixture_multi.read_latest('00000000-0000-4000-8000-000000000112'),'HIDDEN');"
"${base[@]}" -c "$guard" -f /fixture-db/tests/v1-disposable/multi-session.sql
expect "$state" 0:0
start_a "SELECT fixture_multi.publish('req-A',0,'A');" APPLIED
expect "$state" 0:0
start_b "SELECT fixture_multi.publish('req-loser',0,'B');"
finish_a COMMIT
finish_b STALE
expect "$state" 1:1
expect "SELECT fixture_multi.publish('req-A',0,'A')" REPLAY
expect "SELECT fixture_multi.publish('req-A',0,'B')" CONFLICT
expect "$state" 1:1
echo "PASS: competing CAS, atomic visibility and exact replay"

start_a "SELECT fixture_multi.publish('req-B',1,'B');" APPLIED
expect "$state" 1:1
start_b "SELECT fixture_multi.publish('req-B',1,'B');"
finish_a ROLLBACK
finish_b APPLIED
expect "$state" 2:2
expect "SELECT fixture_multi.publish('req-B',1,'B')" REPLAY
expect "SELECT fixture_multi.publish('req-invalid',2,'missing')" INVALID
expect "$state" 2:2
echo "PASS: rollback then blocked exact retry, no duplicate event"

# Actual client disconnect while its transaction is open; blocked retry
# must acquire the lock only after PostgreSQL aborts the lost transaction.
start_a "SELECT fixture_multi.publish('req-C',2,'C');" APPLIED
expect "$state" 2:2
start_b "SELECT fixture_multi.publish('req-C',2,'C');"
kill -TERM "$a_pid"
exec 9>&-
wait "$a_pid" || true
a_pid=
finish_b APPLIED
expect "$state" 3:3
expect "SELECT fixture_multi.publish('req-C',2,'C')" REPLAY
echo "PASS: client disconnect rollback, blocked retry and exact replay"

expect "BEGIN; $alice $read_alice COMMIT;" req-C
expect "BEGIN; $bob $read_bob COMMIT;" req-C
expect "BEGIN; $bob $read_alice COMMIT;" HIDDEN
# Rights writer first: reader really waits, then sees committed revoke.
start_a "UPDATE fixture_multi.rights SET approved=false WHERE id=1; SELECT 'REVOKE_PENDING';" REVOKE_PENDING
start_b "BEGIN; $alice $read_alice COMMIT;"
finish_a COMMIT
finish_b HIDDEN
expect "$state" 3:3
expect "BEGIN; $alice $read_alice COMMIT;" HIDDEN
# Reader first: revoker cannot commit until reader ends. Subsequent read hides.
sql "UPDATE fixture_multi.rights SET approved=true WHERE id=1"
start_a "$alice $read_alice" req-C
start_b "UPDATE fixture_multi.rights SET approved=false WHERE id=1; SELECT 'REVOKED';"
finish_a COMMIT
finish_b REVOKED
expect "BEGIN; $alice $read_alice COMMIT;" HIDDEN
expect "$state" 3:3
echo "PASS: observed rights/read lock order, owner scope and retained events"

sql "UPDATE fixture_multi.rights SET approved=true WHERE id=1"
start_a "UPDATE public.watch_areas SET enabled=false WHERE id='00000000-0000-4000-8000-000000000111'; SELECT 'DISABLE_PENDING';" DISABLE_PENDING
start_b "BEGIN; $alice $read_alice COMMIT;"
finish_a COMMIT
finish_b HIDDEN
expect "BEGIN; $bob $read_bob COMMIT;" req-C
expect "$state" 3:3
expect "SELECT NOT has_table_privilege('authenticated','fixture_multi.events','SELECT') AND NOT has_function_privilege('authenticated','fixture_multi.publish(text,integer,text)','EXECUTE')" t
echo "PASS: concurrent area disable, other owner unaffected, raw/worker grants denied"

sql "DROP SCHEMA fixture_multi CASCADE"
expect "SELECT to_regnamespace('fixture_multi') IS NULL" t
echo "PASS: multi-session disposable scenario"
