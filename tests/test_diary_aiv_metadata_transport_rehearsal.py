import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts.diary_aiv_metadata_rehearsal import PLAN, PER_RESPONSE, TOTAL_BYTES
from scripts.diary_aiv_metadata_transport_rehearsal import (
    HEADER_CAP, run,
)

OK = ("ok",) * 4


@unittest.skipUnless(os.name == "posix", "local POSIX pipe rehearsal only")
class AivLocalTransport(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.counter = 0

    def execute(self, scenarios=OK, **kwargs):
        self.counter += 1
        return run(self.root, f"g{self.counter}", scenarios, **kwargs)

    def hold(self, scenarios, reason, **kwargs):
        got = self.execute(scenarios, **kwargs)
        self.assertEqual((got.decision, got.reason, got.receipts), ("HOLD", reason, ()))
        self.assertEqual(got.attempts, got.reaped_workers)
        self.assertFalse(any((got.live_acquisition_allowed, got.source_schema_verified,
                              got.custody_verified, got.publication_allowed)))
        return got

    def test_four_actual_child_pipes_and_fixture_receipts(self):
        got = self.execute(("fragment", "ok", "fragment", "ok"), session_seconds=10)
        self.assertEqual((got.decision, got.attempts, got.reaped_workers),
                         ("SYNTHETIC_PIPE_PASS", 4, 4))
        self.assertEqual(tuple(r.request_url for r in got.receipts), tuple(p.url for p in PLAN))
        self.assertEqual(tuple(r.scope for r in got.receipts), ("root", "0", "1", "2"))
        self.assertEqual(got.body_bytes, sum(r.size for r in got.receipts))
        self.assertEqual(tuple((r.size, r.sha256) for r in got.receipts), (
            (273, "07374d1bbfaa39f8de39e86f04421e4eb758d90df49c7d4fcf1bd2b3303e2bc2"),
            (307, "ae8605982f15c29ca53db009cb12ba31cad27a8ba9d89b152b90c5caba0703a5"),
            (310, "f516bbda32594179577fffd225eb506ebe928454f579475e18d52bd11a8e3fd6"),
            (311, "2477c6640afa01f6052a269e6445e159327bc1bee71349a7da6b7ea570c64468"),
        ))
        self.assertEqual(got.receipts[1].schema[-1][0], ("FictionalOID", "esriFieldTypeOID"))
        self.assertFalse(any((got.live_acquisition_allowed, got.source_schema_verified,
                              got.custody_verified, got.publication_allowed)))
        # Only synthetic marker and lock persist; no bodies or receipt files.
        self.assertEqual(sorted(p.name for p in self.root.iterdir()),
                         ["aiv2-session.lock", "aiv2-used-g1"])

    def test_exact_byte_caps_and_fragment_independent_digest(self):
        got = self.execute(("max",) * 4, session_seconds=10)
        self.assertEqual(got.decision, "SYNTHETIC_PIPE_PASS")
        self.assertEqual(got.body_bytes, TOTAL_BYTES)
        self.assertTrue(all(r.size == PER_RESPONSE for r in got.receipts))
        plain = self.execute(session_seconds=10)
        fragment = self.execute(("fragment",) * 4, session_seconds=10)
        self.assertEqual(plain.receipts, fragment.receipts)

    def test_declared_cap_before_body_read(self):
        got = self.hold(("declared_oversize", *OK[1:]), "declared_body_cap")
        self.assertEqual((got.body_bytes, got.attempts), (0, 1))

    def test_header_cap_one_sentinel_no_body(self):
        got = self.hold(("oversize_header", *OK[1:]), "header_cap")
        self.assertEqual((got.header_bytes, got.body_bytes, got.attempts), (HEADER_CAP+1, 0, 1))

    def test_body_cap_one_sentinel_quarantines_previous(self):
        got = self.hold(("max", "max", "max", "oversize_body"), "body_cap")
        self.assertEqual((got.body_bytes, got.attempts), (TOTAL_BYTES+1, 4))

    def test_actual_deadline_header_body_and_exit(self):
        for scenario in ("stall_header", "stall_body", "stall_exit"):
            with self.subTest(scenario=scenario):
                began = time.monotonic()
                got = self.hold((scenario, *OK[1:]), "deadline", session_seconds=0.8)
                self.assertEqual(got.attempts, 1)
                self.assertLess(time.monotonic() - began, 3.0)

    def test_session_deadline_not_reset_at_later_worker(self):
        got = self.hold(("paced",) * 4, "deadline", session_seconds=1.5)
        # Each worker alone could finish before 1.5 s; four cannot under one timer.
        self.assertLess(got.attempts, 4)
        self.assertLess(got.elapsed_ms, 3500)

    def test_wrong_url_redirect_auth_compression_status(self):
        for scenario, reason in (("wrong_url", "response_url"), ("redirect", "http_status"),
                                 ("auth_header", "response_headers"),
                                 ("compressed", "content_encoding"), ("status", "http_status")):
            got = self.hold((scenario, *OK[1:]), reason)
            self.assertEqual((got.attempts, got.body_bytes), (1, 0))

    def test_malformed_frame_duplicate_and_short_body(self):
        for scenario, reason in (("duplicate_header", "duplicate_json_key"),
                                 ("malformed", "invalid_frame"),
                                 ("short", "content_length_mismatch")):
            self.hold((scenario, *OK[1:]), reason)

    def test_exit_and_schema_holds_no_raw_or_partial(self):
        for scenario, reason in (("nonzero", "worker_exit"),
                                 ("wrong_schema", "schema_unknown_or_missing")):
            got = self.hold(("ok", "ok", scenario, "ok"), reason)
            self.assertEqual(got.attempts, 3)
            self.assertNotIn("NOT_FOR_OUTPUT", repr(got))

    def test_consumed_grant_after_failure_and_success(self):
        a = run(self.root, "a", ("wrong_url", "ok", "ok", "ok"))
        self.assertEqual(a.decision, "HOLD")
        b = run(self.root, "a", OK)
        self.assertEqual((b.reason, b.attempts), ("grant_consumed", 0))
        c = run(self.root, "c", OK)
        self.assertEqual(c.decision, "SYNTHETIC_PIPE_PASS")
        d = run(self.root, "c", OK)
        self.assertEqual((d.reason, d.attempts), ("grant_consumed", 0))

    def test_lock_contention_and_unsafe_marker_symlink(self):
        import fcntl
        with (self.root / "aiv2-session.lock").open("wb") as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            got = run(self.root, "busy", OK)
            self.assertEqual((got.reason, got.attempts), ("session_busy", 0))
        target = self.root / "target"
        target.write_bytes(b"untouched")
        (self.root / "aiv2-used-link").symlink_to(target)
        got = run(self.root, "link", OK)
        self.assertEqual((got.decision, got.attempts), ("HOLD", 0))
        self.assertEqual(target.read_bytes(), b"untouched")

    def test_invalid_envelope_before_spawn_and_no_arbitrary_code(self):
        for scenarios in (OK[:-1], OK + ("ok",), ("arbitrary", *OK[1:])):
            got = self.execute(scenarios)
            self.assertEqual((got.reason, got.attempts), ("invalid_envelope", 0))
        for seconds in (0, -1, 60.01, True, float("nan")):
            got = self.execute(session_seconds=seconds)
            self.assertEqual((got.reason, got.attempts), ("invalid_envelope", 0))

    def test_spawn_failure_consumes_grant_no_retry(self):
        with patch("scripts.diary_aiv_metadata_transport_rehearsal.subprocess.Popen",
                   side_effect=OSError("private-error")):
            got = run(self.root, "spawn-fail", OK)
        self.assertEqual((got.reason, got.attempts, got.reaped_workers), ("local_or_malformed", 1, 0))
        self.assertNotIn("private-error", repr(got))
        self.assertEqual(run(self.root, "spawn-fail", OK).reason, "grant_consumed")


if __name__ == "__main__":
    unittest.main()
