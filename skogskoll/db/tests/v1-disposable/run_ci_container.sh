#!/usr/bin/env bash
# Called only by the owner-dispatched, network-none disposable PostGIS container.
# No host/database/credential arguments. No production migration.
set -euo pipefail
umask 077
[[ "$(id -u)" != 0 ]] || { echo "non-root required" >&2; exit 2; }
multi=0
if [[ $# == 1 && "$1" == --multi-session ]]; then multi=1; elif [[ $# != 0 ]]; then exit 2; fi
# The read-only mount is fixed by the reviewed workflow.
db=/fixture-db
name=skogssikt_v1_fixture
files=(
  tests/v1-disposable/bootstrap.sql
  schema.sql
  migrations/002_observation_history.sql
  migrations/003_atomic_page_commit.sql
  migrations/004_watch_area_matching.sql
  migrations/005_snapshot_envelope_registry.sql
  migrations/006_explicit_api_grants.sql
  migrations/007_spatial_ref_sys_read_only.sql
  tests/smoke-atomic-ingestion.sql
  tests/v1-disposable/membership-release.sql
)
for file in "${files[@]}"; do [[ -f "$db/$file" ]] || exit 2; done
for bin in initdb pg_ctl psql postgres; do command -v "$bin" >/dev/null || exit 2; done
root=$(mktemp -d /tmp/skogssikt-v1-db-XXXXXXXX)
export HOME="$root"
socket="$root/socket"
data="$root/data"
mkdir -m 700 "$socket"
started=0
cleanup() {
  local rc=$? status=0
  trap - EXIT
  if [[ "$started" == 1 ]]; then
    pg_ctl -D "$data" -w -t 20 -m immediate stop >/dev/null 2>&1 || true
    pg_ctl -D "$data" status >/dev/null 2>&1 || status=$?
    if [[ "$status" != 3 ]]; then
      echo "FAIL: private server stop not confirmed; container disposal required" >&2
      exit 1
    fi
  fi
  rm -rf -- "$root" || exit 1
  if [[ "$rc" == 0 ]]; then
    echo "PASS: disposable SQL scenario and confirmed server stop"
  fi
  exit "$rc"
}
trap cleanup EXIT
initdb -D "$data" -U postgres --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject >/dev/null
started=1
pg_ctl -D "$data" -l "$root/server.log" -w -t 20 -o "-c listen_addresses='' -c unix_socket_directories='$socket' -c unix_socket_permissions=0700 -p 5432" start
export PGOPTIONS="-c skogssikt.local_fixture=yes -c statement_timeout=30000 -c lock_timeout=5000"
psql_base=(psql -X -w -v ON_ERROR_STOP=1 -h "$socket" -p 5432 -U postgres)
"${psql_base[@]}" -d postgres -c "CREATE DATABASE $name"
guard="DO \$\$ BEGIN
 IF current_database() <> 'skogssikt_v1_fixture' OR inet_server_addr() IS NOT NULL
 OR current_setting('listen_addresses') <> ''
 OR current_setting('skogssikt.local_fixture',true) IS DISTINCT FROM 'yes'
 THEN RAISE EXCEPTION 'not disposable local fixture'; END IF;
END \$\$;"
for file in "${files[@]}"; do
  printf 'Apply audited test file: %s\n' "$file"
  "${psql_base[@]}" -d "$name" -c "$guard" -f "$db/$file"
done
"${psql_base[@]}" -d "$name" -c "$guard" -c "SELECT current_setting('server_version') AS postgres_version, postgis_full_version() AS postgis_version;" \
  -c "DO \$\$ BEGIN IF to_regnamespace('fixture_v1') IS NOT NULL THEN RAISE EXCEPTION 'scenario rollback missing'; END IF; END \$\$;"
if [[ "$multi" == 1 ]]; then
  /bin/bash "$db/tests/v1-disposable/multi-session.sh" "$socket"
fi
