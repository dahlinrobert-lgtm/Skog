"""Runner safety checks only; every process launch is mocked."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import run_local as r


class RunnerSafetyTests(unittest.TestCase):
    def test_explicit_mode_required(self):
        for args in ([], ["--host", "remote"], ["--preflight", "--execute-local-disposable"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                r.main(args)
            self.assertEqual(exc.exception.code, 2)

    def test_missing_binaries_block(self):
        with patch.object(r.shutil, "which", return_value=None):
            bins, errors = r.preflight()
        self.assertEqual(bins, {})
        for name in r.BINARIES:
            self.assertIn("missing:" + name, errors)

    def test_preflight_never_executes(self):
        with patch.object(r, "preflight", return_value=({}, [])), patch.object(r, "execute") as run:
            self.assertEqual(r.main(["--preflight"]), 0)
            run.assert_not_called()

    def test_blocked_execute_never_executes(self):
        with patch.object(r, "preflight", return_value=({}, ["missing:psql"])), patch.object(r, "execute") as run:
            self.assertEqual(r.main(["--execute-local-disposable"]), 2)
            run.assert_not_called()

    def test_environment_allowlist(self):
        with patch.dict(os.environ, {"PGHOST": "remote", "PGPASSWORD": "secret", "AZURE_TOKEN": "secret"}):
            env = r.clean_env("/tmp/private", "/bin")
        self.assertEqual(set(env), {"PATH", "HOME", "LANG", "LC_ALL"})
        self.assertEqual(env["HOME"], "/tmp/private")

    def test_socket_and_fixed_database(self):
        socket = Path("/tmp/skogssikt-v1-db-test/socket")
        opts = r.server_options(socket)
        self.assertIn("listen_addresses=''", opts)
        self.assertIn("unix_socket_permissions=0700", opts)
        args = r.psql_args({"psql": Path("/bin/psql")}, socket, r.NAME)
        self.assertEqual(args[args.index("-h")+1], str(socket))
        self.assertIn("-X", args)
        self.assertIn("-w", args)
        self.assertIn("ON_ERROR_STOP=1", args)
        with self.assertRaises(ValueError):
            r.psql_args({"psql": Path("/bin/psql")}, socket, "production")
        with self.assertRaises(ValueError):
            r.server_options(Path("/var/run/postgresql"))

    def test_ci_container_manifest_matches_local(self):
        source = (r.HERE / "run_ci_container.sh").read_text()
        lines = source.split("files=(\n", 1)[1].split("\n)", 1)[0].splitlines()
        self.assertEqual([line.strip() for line in lines], [str(p.relative_to(r.DB)) for p in r.FILES])

    def test_exact_order(self):
        self.assertEqual([p.name for p in r.FILES], [
            "bootstrap.sql", "schema.sql", "002_observation_history.sql",
            "003_atomic_page_commit.sql", "004_watch_area_matching.sql",
            "005_snapshot_envelope_registry.sql", "006_explicit_api_grants.sql",
            "007_spatial_ref_sys_read_only.sql",
            "smoke-atomic-ingestion.sql", "membership-release.sql"])
        self.assertIn("inet_server_addr() IS NOT NULL", r.GUARD)
        self.assertIn("skogssikt.local_fixture", r.GUARD)

    def mocked_execution(self, status, fail=False):
        root = Path(tempfile.mkdtemp(prefix="skogssikt-v1-db-", dir="/tmp"))
        self.addCleanup(r.shutil.rmtree, root, ignore_errors=True)
        bins = {name: Path("/mock/bin") / name for name in r.BINARIES}
        def launch(args, **kw):
            if fail and "-f" in args:
                raise r.subprocess.CalledProcessError(1, args)
            return Mock(returncode=status if args[-1] == "status" else 0)
        with contextlib.redirect_stdout(io.StringIO()), patch.object(r.tempfile, "mkdtemp", return_value=str(root)), patch.object(
                r.subprocess, "run", side_effect=launch) as run:
            if status != 3:
                with self.assertRaisesRegex(RuntimeError, "cleanup not confirmed"):
                    r.execute(bins)
            elif fail:
                with self.assertRaises(r.subprocess.CalledProcessError):
                    r.execute(bins)
            else:
                r.execute(bins)
            calls = run.call_args_list
        self.assertEqual(root.exists(), status != 3)
        self.assertEqual(calls[-1].args[0][-1], "status")
        self.assertEqual(calls[-2].args[0][-1], "stop")
        sql = [c for c in calls if "-f" in c.args[0]]
        self.assertEqual(len(sql), 1 if fail else len(r.FILES))
        for c in sql:
            self.assertIn(r.GUARD, c.args[0])
            self.assertIn("skogssikt.local_fixture=yes", c.kwargs["env"]["PGOPTIONS"])
            self.assertNotIn("PGHOST", c.kwargs["env"])

    def test_success_cleanup(self):
        self.mocked_execution(3)

    def test_sql_failure_cleanup(self):
        self.mocked_execution(3, fail=True)

    def test_unknown_stop_retains_private_directory(self):
        self.mocked_execution(4)


if __name__ == "__main__":
    unittest.main()
