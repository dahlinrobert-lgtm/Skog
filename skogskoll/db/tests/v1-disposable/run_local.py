"""Opt-in disposable PostgreSQL/PostGIS rehearsal. No remote targets or credentials."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DB = HERE.parents[1]
NAME = "skogssikt_v1_fixture"
PORT = "5432"  # private Unix socket only; no TCP listener
FILES = (
    HERE / "bootstrap.sql", DB / "schema.sql",
    DB / "migrations/002_observation_history.sql",
    DB / "migrations/003_atomic_page_commit.sql",
    DB / "migrations/004_watch_area_matching.sql",
    DB / "migrations/005_snapshot_envelope_registry.sql",
    DB / "migrations/006_explicit_api_grants.sql",
    DB / "migrations/007_spatial_ref_sys_read_only.sql",
    DB / "tests/smoke-atomic-ingestion.sql",
    HERE / "membership-release.sql",
)
BINARIES = ("initdb", "postgres", "pg_ctl", "psql", "pg_config")
GUARD = """DO $$ BEGIN
 IF current_database() <> 'skogssikt_v1_fixture' OR inet_server_addr() IS NOT NULL
 OR current_setting('listen_addresses') <> ''
 OR current_setting('skogssikt.local_fixture',true) IS DISTINCT FROM 'yes'
 THEN RAISE EXCEPTION 'not disposable local fixture'; END IF;
END $$;"""


def clean_env(home, bindir):
    # No inherited libpq PGHOST/PGSERVICE/PGPASSWORD, cloud tokens, user config, etc.
    return {"PATH": str(bindir) + os.pathsep + os.defpath, "HOME": str(home),
            "LANG": "C", "LC_ALL": "C"}


def preflight():
    paths = {name: shutil.which(name) for name in BINARIES}
    missing = [name for name, path in paths.items() if not path]
    errors = ["missing:" + name for name in missing]
    if os.geteuid() == 0:
        errors.append("root_not_allowed")
    errors.extend("missing_file:" + path.name for path in FILES if not path.is_file())
    if not missing:
        bins = {name: Path(path).resolve() for name, path in paths.items()}
        bindir = bins["postgres"].parent
        if any(bins[name].parent != bindir for name in ("initdb", "pg_ctl", "psql")):
            errors.append("postgres_binary_directory_mismatch")
        try:
            env = clean_env("/nonexistent", bindir)
            def config(flag):
                return Path(subprocess.check_output([str(bins["pg_config"]), flag],
                            env=env, text=True, timeout=5).strip()).resolve()
            if config("--bindir") != bindir:
                errors.append("pg_config_bindir_mismatch")
            if not (config("--sharedir") / "extension/postgis.control").is_file():
                errors.append("postgis_control_missing")
        except (OSError, subprocess.SubprocessError):
            errors.append("pg_config_unavailable")
    else:
        bins = {}
    return bins, errors


def server_options(socket):
    # tempfile path is generated beneath a fixed local /tmp root, never user input.
    if socket.parent.parent != Path("/tmp") or not socket.parent.name.startswith("skogssikt-v1-db-"):
        raise ValueError("unexpected fixture path")
    return f"-c listen_addresses='' -c unix_socket_directories='{socket}' -c unix_socket_permissions=0700 -p {PORT}"


def psql_args(bins, socket, database):
    if database not in ("postgres", NAME):
        raise ValueError("unexpected database")
    return [str(bins["psql"]), "-X", "-w", "-v", "ON_ERROR_STOP=1",
            "-h", str(socket), "-p", PORT, "-U", "postgres", "-d", database]


def execute(bins):
    root = Path(tempfile.mkdtemp(prefix="skogssikt-v1-db-", dir="/tmp"))
    data, socket = root / "data", root / "socket"
    socket.mkdir(mode=0o700)
    env = clean_env(root, bins["postgres"].parent)
    sql_env = {**env, "PGOPTIONS": "-c skogssikt.local_fixture=yes -c statement_timeout=30000 -c lock_timeout=5000"}
    started = False
    safe_remove = False
    try:
        subprocess.run([str(bins["initdb"]), "-D", str(data), "-U", "postgres", "--no-locale",
                        "--encoding=UTF8", "--auth-local=trust", "--auth-host=reject"], env=env, check=True, timeout=90)
        started = True  # even if pg_ctl fails, cleanup must verify server stopped
        subprocess.run([str(bins["pg_ctl"]), "-D", str(data), "-l", str(root / "server.log"), "-w", "-t", "20",
                        "-o", server_options(socket), "start"], env=env, check=True, timeout=30)
        subprocess.run(psql_args(bins, socket, "postgres") + ["-c", "CREATE DATABASE " + NAME],
                       env=sql_env, check=True, timeout=30)
        for file in FILES:
            subprocess.run(psql_args(bins, socket, NAME) + ["-c", GUARD, "-f", str(file)],
                           env=sql_env, check=True, timeout=60)
        print("SQL scenario completed; cleanup must still succeed")
    finally:
        if started:
            try:
                subprocess.run([str(bins["pg_ctl"]), "-D", str(data), "-w", "-t", "20", "-m", "immediate", "stop"],
                               env=env, check=False, timeout=30)
                stop = subprocess.run([str(bins["pg_ctl"]), "-D", str(data), "status"],
                                      env=env, check=False, timeout=10)
                safe_remove = stop.returncode == 3  # documented 'server not running'
            except (OSError, subprocess.SubprocessError):
                safe_remove = False
        else:
            safe_remove = True
        if safe_remove:
            shutil.rmtree(root)
        else:
            raise RuntimeError(f"cleanup not confirmed; retained private fixture directory {root}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true", help="inventory binaries/files only")
    mode.add_argument("--execute-local-disposable", action="store_true", help="explicit local ephemeral cluster execution")
    args = parser.parse_args(argv)
    bins, errors = preflight()
    print(json.dumps({"mode": "preflight" if args.preflight else "local-disposable",
                      "status": "blocked" if errors else "ready", "errors": errors}))
    if errors:
        return 2
    if args.execute_local_disposable:
        execute(bins)
        print("PASS: disposable SQL scenario and confirmed cleanup")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
