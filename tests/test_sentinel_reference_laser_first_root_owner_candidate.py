import datetime as dt
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_first_root_owner_candidate as m
from scripts import sentinel_reference_laser_http_status_contract as status

NOW = dt.datetime(2026, 12, 19, 12, tzinfo=dt.timezone.utc)
SELF = m._digest(Path(m.__file__).read_bytes())


def fixture(**updates):
    record = {"intent": m.PROPOSED_INTENT, "owner_confirmed": True,
              "scope": m.SCOPE, "candidate_sha256": SELF,
              "interpreter_sha256": m.PYTHON_PIN, "dependency_sha256": m.PINS,
              "issued_utc": "2026-12-19T12:00:00Z", "expires_utc": "2026-12-19T12:30:00Z"}
    record.update(updates)
    return json.dumps(record).encode()


class CandidateTests(unittest.TestCase):
    def stage(self, root):
        directory = root / "scripts"
        directory.mkdir()
        for name in (m.NAME, *m.PINS):
            shutil.copyfile(Path(m.__file__).parent / name, directory / name)
        return directory

    def test_exact_bundle(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).absolute()
            self.stage(root)
            self.assertEqual(m._bundle(root, SELF), root / "scripts")

    def test_bundle_extra_root_or_script_entry(self):
        for relative in ("extra", "scripts/__init__.py", "scripts/__pycache__"):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d).absolute()
                self.stage(root)
                (root / relative).touch()
                with self.assertRaisesRegex(m.Stop, "^bundle_shape$"):
                    m._bundle(root, SELF)

    def test_bundle_missing_and_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).absolute()
            directory = self.stage(root)
            path = directory / next(iter(m.PINS))
            original = path.read_bytes()
            path.unlink()
            with self.assertRaisesRegex(m.Stop, "^bundle_shape$"):
                m._bundle(root, SELF)
            path.write_bytes(original + b"\n")
            with self.assertRaisesRegex(m.Stop, "^bundle_digest$"):
                m._bundle(root, SELF)

    def test_self_pin(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).absolute()
            self.stage(root)
            for pin in ("a" * 64, "invalid"):
                with self.assertRaisesRegex(m.Stop, "^bundle_digest$"):
                    m._bundle(root, pin)

    def test_read_budget(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "fixture"
            for raw in (b"", b"12345"):
                path.write_bytes(raw)
                with self.assertRaisesRegex(m.Stop, "^byte_budget$"):
                    m._read(path, 4)

    def test_import_plan_clean_process(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).absolute()
            directory = self.stage(root)
            code = ("import runpy,sys; from pathlib import Path; "
                    "m=runpy.run_path(sys.argv[1]); root=Path(sys.argv[2]); "
                    "m['_import_plan'](root,m['_bundle'](root,sys.argv[3])); "
                    "assert 'scripts' not in sys.modules")
            r = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code,
                                str(directory / m.NAME), str(root), SELF],
                               capture_output=True, timeout=10)
            self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))

    def test_import_preloaded_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).absolute()
            with self.assertRaisesRegex(m.Stop, "^import_already_loaded$"):
                m._import_plan(root, self.stage(root))

    def test_approval_shape_and_old_intents(self):
        raw = fixture()
        m._approval(raw, m._digest(raw), SELF, NOW)
        for changes in ({"intent": "laser-two-root-metadata-20261219-v1"},
                        {"intent": "synthetic-laser-first-root-status-only-v1"},
                        {"owner_confirmed": 1}, {"interpreter_sha256": "a" * 64},
                        {"scope": {**m.SCOPE, "max_attempts": 2}},
                        {"scope": {**m.SCOPE, "index": False}},
                        {"candidate_sha256": "a" * 64}, {"extra": "private"}):
            raw = fixture(**changes)
            with self.assertRaisesRegex(m.Stop, "^approval_record$"):
                m._approval(raw, m._digest(raw), SELF, NOW)

    def test_approval_expiry_and_duplicate(self):
        for changes in ({"expires_utc": "2026-12-19T12:00:00Z"},
                        {"expires_utc": "2026-12-19T12:30:01Z"},
                        {"issued_utc": "2026-12-19T12:00:01Z"}):
            raw = fixture(**changes)
            with self.assertRaisesRegex(m.Stop, "^approval_expiry$"):
                m._approval(raw, m._digest(raw), SELF, NOW)
        raw = fixture()[:-1] + b',"intent":"duplicate"}'
        with self.assertRaisesRegex(m.Stop, "^approval_record$"):
            m._approval(raw, m._digest(raw), SELF, NOW)
        with self.assertRaisesRegex(m.Stop, "^approval_digest$"):
            m._approval(fixture(), "a" * 64, SELF, NOW)

    def test_custody_is_distinct_and_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            parent = Path(d).absolute()
            old = parent / "LaserMetadataOneShot"
            old.mkdir()
            old_marker = old / "laser-two-root-metadata-20261219-v1.consumed"
            old_marker.write_bytes(b"keep")
            new = parent / "LaserMetadataFirstRootStatus"
            new.mkdir()
            # Simulated fixed local chain; actual Windows drive check separate.
            with patch.object(m, "_fixed_windows", m._chain):
                approval, marker = m._custody_plan(parent)
                self.assertEqual(approval.parent, new)
                self.assertFalse(approval.exists())
                self.assertFalse(marker.exists())
                marker.write_bytes(b"")
                with self.assertRaisesRegex(m.Stop, "^approval_already_consumed$"):
                    m._custody_plan(parent)
            self.assertEqual(old_marker.read_bytes(), b"keep")

    def test_fixed_drive_and_runtime_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d).absolute()
            if sys.platform == "win32":
                m._fixed_windows(path)
            else:
                with self.assertRaisesRegex(m.Stop, "^fixed_windows_required$"):
                    m._fixed_windows(path)
        with patch.dict(m.os.environ, {"HTTPS_PROXY": "fixture"}):
            with self.assertRaisesRegex(m.Stop, "^owner_runtime_required$"):
                m._runtime()

    def test_receipt_all_numeric_statuses_remain_blocked(self):
        for numeric in range(100, 600):
            diagnostic = status.classify_status(0, numeric)
            envelope = {"contract": "laser-first-root-owner-receipt-v1", "index": 0,
                        "nonce": "a" * 32, "approval_digest": "b" * 64,
                        "receipt": {"contract": "laser-first-root-status-only-candidate-v1",
                                    "status": "blocked", "reason": diagnostic["reason"],
                                    "request_attempts_upper_bound": 1, "diagnostic": diagnostic,
                                    **dict.fromkeys(m.FLAGS, False)}}
            reason, observed = m._receipt(envelope, "a" * 32, "b" * 64, status)
            self.assertEqual(observed["http_status"], numeric)
            self.assertEqual(reason, "http_200_unvalidated" if numeric == 200 else "http_status")
            self.assertFalse(observed["root_schema_observed"])

    def test_receipt_tampering_and_missing_status(self):
        receipt = {"contract": "laser-first-root-status-only-candidate-v1", "status": "blocked",
                   "reason": "transport_error", "request_attempts_upper_bound": 0,
                   "diagnostic": None, **dict.fromkeys(m.FLAGS, False)}
        envelope = {"contract": "laser-first-root-owner-receipt-v1", "index": 0,
                    "nonce": "a" * 32, "approval_digest": "b" * 64, "receipt": receipt}
        self.assertEqual(m._receipt(envelope, "a" * 32, "b" * 64, status), ("transport_error", None))
        for change in ({"index": 1}, {"index": False}, {"nonce": "c" * 32},
                       {"approval_digest": "c" * 64}, {"extra": "private"},
                       {"receipt": {**receipt, "reason": "private"}},
                       {"receipt": {**receipt, "request_attempts_upper_bound": True}},
                       {"receipt": {**receipt, "root_schema_observed": True}},
                       {"receipt": {**receipt, "diagnostic": status.classify_status(0, None)}}):
            with self.assertRaisesRegex(m.Stop, "^untrusted_receipt$"):
                m._receipt({**envelope, **change}, "a" * 32, "b" * 64, status)

    def test_cli_inert_even_with_old_or_proposed_intent(self):
        for args in ([], [m.PROPOSED_INTENT, "a" * 64],
                     ["--confirm-owner-one-shot-root-metadata-only", "a" * 64]):
            r = subprocess.run([sys.executable, "-I", "-S", "-B", m.__file__, *args],
                               capture_output=True, timeout=10)
            self.assertEqual(r.returncode, 2)
            result = json.loads(r.stdout)
            self.assertEqual(result["network_requests"], 0)
            self.assertEqual(result["request_attempts_upper_bound"], 0)
            self.assertIs(result["approval_consumed"], False)
            for flag in m.FLAGS:
                self.assertIs(result[flag], False)


if __name__ == "__main__":
    unittest.main()
