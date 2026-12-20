"""Runner safety checks: DB processes mocked; owner admission uses inert Bash."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import subprocess
import textwrap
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



class OwnerGateTests(unittest.TestCase):
    workflow_name = "skogskoll-v1-disposable-db-one-shot.yml"
    branch = "refs/heads/rehearsal/v1-postgis-owner-20261220"
    confirmation = "RUN_SYNTHETIC_V1_DB_ONCE"

    def setUp(self):
        workflow = (r.DB.parents[1] / ".github/workflows" / self.workflow_name).read_text()
        self.gate = textwrap.dedent(workflow.split("      - name: Verify explicit owner scope", 1)[1]
            .split("        run: |\n", 1)[1].split("      - name:", 1)[0])
        self.ancestry = textwrap.dedent(workflow.split("      - name: Confirm reviewed commit is in main history", 1)[1]
            .split("        run: |\n", 1)[1].split("      - uses:", 1)[0])
        self.sha = "a" * 40
        self.env = {
            "PATH": os.defpath, "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": self.branch,
            "ACTOR": "dahlinrobert-lgtm", "TRIGGERING_ACTOR": "dahlinrobert-lgtm",
            "OWNER": "dahlinrobert-lgtm", "GITHUB_RUN_ATTEMPT": "1",
            "EXPECTED_SHA": self.sha, "GITHUB_SHA": self.sha,
            "CONFIRMATION": self.confirmation,
        }

    def invoke(self, overrides=None):
        return subprocess.run(["bash", "-c", self.gate], env=self.env | (overrides or {}),
                              capture_output=True, text=True, timeout=5)

    def test_owner_fixed_branch_accepts_exact_sha(self):
        self.assertEqual(self.invoke().returncode, 0)

    def test_main_and_other_branch_denied(self):
        for ref in ("refs/heads/main", "refs/heads/other", "refs/tags/other"):
            with self.subTest(ref=ref):
                result = self.invoke({"GITHUB_REF": ref})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("dedicated rehearsal branch", result.stderr)

    def test_wrong_owner_and_trigger_denied(self):
        for key in ("ACTOR", "TRIGGERING_ACTOR", "OWNER"):
            with self.subTest(key=key):
                result = self.invoke({key: "another"})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("owner identity mismatch", result.stderr)

    def test_wrong_sha_attempt_confirmation_event_denied(self):
        for key, value, message in (
            ("EXPECTED_SHA", "b"*40, "reviewed SHA mismatch"),
            ("EXPECTED_SHA", "invalid", "invalid SHA format"),
            ("GITHUB_RUN_ATTEMPT", "2", "re-run prohibited"),
            ("CONFIRMATION", "no", "confirmation mismatch"),
            ("GITHUB_EVENT_NAME", "push", "manual dispatch required"),
        ):
            with self.subTest(key=key):
                result = self.invoke({key: value})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_main_ancestry_checked_fail_closed(self):
        # No network: fake gh prints the chosen merge-base SHA or fails.
        with tempfile.TemporaryDirectory() as root:
            gh = Path(root) / "gh"
            gh.write_text('#!/bin/sh\n[ "$MOCK_FAIL" = 0 ] || exit 1\nprintf "%s\\n" "$MOCK_BASE"\n')
            gh.chmod(0o700)
            for value, fail, expected in ((self.sha, "0", 0), ("b"*40, "0", 1), ("", "1", 1)):
                with self.subTest(value=value, fail=fail):
                    env = self.env | {"PATH": root + os.pathsep + os.defpath,
                        "GITHUB_REPOSITORY": "dahlinrobert-lgtm/Skog",
                        "MOCK_BASE": value, "MOCK_FAIL": fail}
                    result = subprocess.run(["bash", "-c", self.ancestry], env=env,
                                            capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, expected)


class MultiOwnerGateTests(OwnerGateTests):
    workflow_name = "skogskoll-v1-postgis-multi-one-shot.yml"
    branch = "refs/heads/rehearsal/v1-postgis-multi-20261220"
    confirmation = "RUN_SYNTHETIC_V1_DB_MULTI_ONCE"

    def test_old_confirmation_and_branch_denied(self):
        self.assertNotEqual(self.invoke({"CONFIRMATION": OwnerGateTests.confirmation}).returncode, 0)
        self.assertNotEqual(self.invoke({"GITHUB_REF": OwnerGateTests.branch}).returncode, 0)

    def test_test_only_runner_explicit_mode_and_lock_barriers(self):
        source = (r.HERE / "run_ci_container.sh").read_text()
        worker = (r.HERE / "multi-session.sh").read_text()
        self.assertIn('if [[ "$multi" == 1 ]]', source)
        self.assertIn('multi-session.sh" "$socket"', source)
        self.assertIn("pg_blocking_pids(b.pid)", worker)
        self.assertIn("state='idle in transaction'", worker)
        self.assertIn("to_regnamespace('fixture_multi') IS NULL", worker)


if __name__ == "__main__":
    unittest.main()
