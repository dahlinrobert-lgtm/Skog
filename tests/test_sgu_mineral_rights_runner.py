import hashlib
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

from scripts import sgu_mineral_rights_runner as r
from scripts import sgu_mineral_rights_metadata as m

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows/sgu-mineral-rights-metadata.yml"
ENV = dict(r.FIXED, MRR_SHA="a"*40, MRR_APPROVED_SHA="a"*40)


def good(index):
    row = dict(result="PASS", http_status=200, content_type="application/json", body_bytes=42)
    if index == 0:
        row["landing_links_present"] = True
    elif index == 1:
        row.update(collection_count=13, required_collections_present=True)
    elif index == 2:
        row.update(core_declared=True, conformance_count=5)
    else:
        row.update(permitid_string=True, date_fields_verified=list(r.DATES[index - 3]))
    return row


class RunnerTest(unittest.TestCase):
    def test_exact_pin_and_actual_module_bytes(self):
        path = ROOT / "scripts/sgu_mineral_rights_metadata.py"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), r.SOURCE_SHA256)
        self.assertEqual(r.read_pinned_source(path).PATHS, m.PATHS)

    def test_wrong_bytes_rejected_before_exec(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "source.py"
            path.write_text("raise AssertionError('should not execute')")
            with self.assertRaisesRegex(ValueError, "source_pin"):
                r.read_pinned_source(path)

    def test_every_gate_mismatch_never_loads(self):
        for key in ENV:
            with self.subTest(key=key):
                load, emit = Mock(), Mock()
                self.assertEqual(r.execute(dict(ENV, **{key: "wrong"}), load, emit), 2)
                load.assert_not_called()
                self.assertEqual(emit.call_args.args[0]["reason"], "approval_gate")

    def test_seven_records_and_summary(self):
        source = Mock(PATHS=m.PATHS, probe=m.probe)
        source.fetch.side_effect = lambda index, _: good(index)
        rows = []
        self.assertEqual(r.execute(ENV, lambda: source, rows.append), 0)
        self.assertEqual(source.fetch.call_count, 7)
        self.assertEqual(len(rows), 8)
        self.assertEqual(rows[-1], dict(result="PASS", attempted_indices=7,
                                       passed=7, source_activation=False))

    def test_partial_evidence_then_stop(self):
        source = Mock(PATHS=m.PATHS, probe=m.probe)
        source.fetch.side_effect = [good(0), good(1), {"result":"HOLD", "reason":"http_status", "http_status":429}]
        rows = []
        self.assertEqual(r.execute(ENV, lambda: source, rows.append), 2)
        self.assertEqual(source.fetch.call_count, 3)
        self.assertEqual(rows[2]["http_status"], 429)
        self.assertEqual(rows[-1]["passed"], 2)

    def test_leakage_and_unknown_values_fail_closed(self):
        for raw in (dict(good(0), body="SECRET"), dict(good(0), content_type="SECRET"),
                    dict(good(0), landing_links_present=1), dict(good(0), body_bytes=524288),
                    {"result":"HOLD","reason":"SECRET"}, {"result":"HOLD","reason":"http_status","http_status":True}):
            source = Mock(PATHS=m.PATHS, probe=m.probe)
            source.fetch.return_value = raw
            rows = []
            self.assertEqual(r.execute(ENV, lambda: source, rows.append), 2)
            self.assertEqual(source.fetch.call_count, 1)
            self.assertNotIn("SECRET", str(rows))
            self.assertEqual(rows[-1]["reason"], "runner_or_report_gate")

    def test_exception_sanitized(self):
        source = Mock(PATHS=m.PATHS, probe=m.probe)
        source.fetch.side_effect = RuntimeError("PRIVATE")
        rows = []
        self.assertEqual(r.execute(ENV, lambda: source, rows.append), 2)
        self.assertNotIn("PRIVATE", str(rows))
        self.assertEqual(rows[-1]["attempted_indices"], 1)

    def test_bad_sequence_and_false_success(self):
        for probe in (lambda fetcher: {"result":"PASS"}, lambda fetcher: fetcher(1, 240)):
            source = Mock(PATHS=m.PATHS, probe=probe)
            rows = []
            self.assertEqual(r.execute(ENV, lambda: source, rows.append), 2)
            source.fetch.assert_not_called()

    def test_workflow_binds_hashes_and_manual_only(self):
        text = WF.read_text()
        self.assertIn("if: github.event_name == 'pull_request'", text)
        self.assertIn("if: github.event_name == 'workflow_dispatch'", text)
        self.assertNotIn("schedule:", text)
        self.assertNotIn("pull_request_target:", text)
        self.assertIn("timeout --signal=TERM --kill-after=5s 235s env -i", text)
        self.assertIn("timeout-minutes: 5", text)
        self.assertIn("persist-credentials: false", text)
        self.assertNotIn("secrets.", text)
        self.assertIn(r.SOURCE_SHA256, text)
        self.assertIn(hashlib.sha256((ROOT / "scripts/sgu_mineral_rights_runner.py").read_bytes()).hexdigest(), text)
        self.assertEqual(text.count("/usr/bin/python3 -I -B scripts/sgu_mineral_rights_runner.py"), 1)

    def test_actual_bash_precheckout_gate(self):
        text = WF.read_text()
        gate = text.split("        run: |\n", 1)[1].split("      - uses:", 1)[0]
        # First run is the offline test's scalar run, not a block.
        shell = "\n".join(line[10:] for line in gate.splitlines())
        self.assertIn("Owner gate matched", shell)
        for key in (None, *ENV):
            env = dict(ENV)
            if key:
                env[key] = "wrong"
            result = subprocess.run(["/bin/bash", "-c", shell], env=env, capture_output=True, timeout=2)
            self.assertEqual(result.returncode, 2 if key else 0)
            self.assertNotIn(b"wrong", result.stdout)

    def test_actual_process_timeout_rehearsal_offline(self):
        result = subprocess.run(["timeout", "--signal=TERM", "--kill-after=1s", "0.1s",
                                 "/bin/sleep", "5"], timeout=3, capture_output=True)
        self.assertEqual(result.returncode, 124)


if __name__ == "__main__":
    unittest.main()
