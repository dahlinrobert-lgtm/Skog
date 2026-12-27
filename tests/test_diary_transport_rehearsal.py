import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from scripts.diary_transport_rehearsal import Attempt, run

D = "date_only"
R = "phrase_month"


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def invoke(self, steps, grant="g", **kwargs):
        result = run(self.root, grant, tuple(steps), **kwargs)
        self.assertFalse(any((result.live_acquisition_allowed, result.coverage_complete,
                              result.cursor_advance_allowed, result.notification_allowed,
                              result.deletion_allowed)))
        return result

    def test_all_request_kinds_charged(self):
        steps = [Attempt(D, k) for k in ("navigation", "postback", "search", "page", "asset")]
        steps += [Attempt(R, "search")]
        r = self.invoke(steps)
        self.assertEqual(r.outcome, "SYNTHETIC_TRANSPORT_COMPLETE")
        self.assertEqual(r.attempts, (5, 1))
        self.assertEqual(r.counted_bytes, (75, 15))

    def test_status_errors_no_followup(self):
        for case in ("status403", "status429", "status500", "status503", "status302"):
            with self.subTest(case=case):
                r = self.invoke([Attempt(D, "search", case), Attempt(R,"search")], grant=case)
                self.assertEqual((r.outcome, r.reason), ("HOLD", "status_or_frame"))
                self.assertEqual(r.attempts, (1, 0))
                self.assertEqual(r.counted_bytes, (12, 0))

    def test_retry_redirect_unknown_kind_predispatch(self):
        for kind in ("retry", "redirect", "unknown"):
            r = self.invoke([Attempt(D,kind)], grant=kind)
            self.assertEqual((r.reason, r.attempts), ("unplanned_or_retry",(0,0)))

    def test_attempt_cap_no_borrow(self):
        r = self.invoke([Attempt(D,"asset")]*13 + [Attempt(R,"search")])
        self.assertEqual((r.reason,r.attempts,r.counted_bytes),
                         ("partition_budget",(12,0),(180,0)))

    def test_partition_byte_cap_no_borrow(self):
        r = self.invoke([Attempt(D,"page","maximum")]*7 + [Attempt(R,"search")])
        self.assertEqual((r.reason,r.attempts,r.counted_bytes),
                         ("partition_budget",(6,0),(47994,0)))

    def test_exact_largest_accepted_frame(self):
        r = self.invoke([Attempt(D,"page","maximum")])
        self.assertEqual((r.outcome,r.counted_bytes), ("SYNTHETIC_TRANSPORT_COMPLETE",(7999,0)))

    def test_oversize_sentinel_in_budget(self):
        r = self.invoke([Attempt(D,"page","oversized"), Attempt(R,"search")])
        self.assertEqual((r.reason,r.attempts,r.counted_bytes),("byte_sentinel",(1,0),(8000,0)))

    def test_stalled_local_process_killed(self):
        t = time.monotonic()
        r = self.invoke([Attempt(D,"page","stall"), Attempt(R,"search")], request_seconds=.15)
        self.assertEqual((r.reason,r.attempts,r.counted_bytes),("deadline",(1,0),(8,0)))
        self.assertLess(time.monotonic()-t, 3)

    def test_session_deadline_includes_body(self):
        r = self.invoke([Attempt(D,"search","slow_body"), Attempt(R,"search")],
                        session_seconds=.3)
        self.assertEqual((r.reason,r.attempts,r.counted_bytes),("deadline",(1,0),(12,0)))

    def test_truncated_and_nonzero(self):
        for scenario, size in (("malformed",11),("nonzero",15)):
            r = self.invoke([Attempt(D,"search",scenario)], grant=scenario)
            self.assertEqual((r.reason,r.counted_bytes),("incomplete_worker",(size,0)))

    def test_consumed_grant_after_success_or_failure(self):
        for scenario in ("ok","status429"):
            self.invoke([Attempt(D,"search",scenario)], grant=scenario)
            r = self.invoke([Attempt(R,"search")], grant=scenario)
            self.assertEqual((r.reason,r.attempts),("grant_consumed",(0,0)))

    def test_cross_process_lease_and_crash_marker(self):
        code = ("from pathlib import Path; import sys, time; "
                "from scripts.diary_transport_rehearsal import _lease; "
                "fd=_lease(Path(sys.argv[1]),'crash'); print('held',flush=True); time.sleep(10)")
        proc = subprocess.Popen([sys.executable,"-c",code,str(self.root)],
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            import select
            self.assertTrue(select.select([proc.stdout],[],[],3)[0])
            self.assertEqual(proc.stdout.readline(),b"held\n")
            r = self.invoke([Attempt(R,"search")],grant="other")
            self.assertEqual((r.reason,r.attempts),("session_busy",(0,0)))
            self.assertFalse((self.root/"used-other").exists())
        finally:
            proc.kill()
            proc.wait()
            proc.stdout.close()
        self.assertEqual(self.invoke([Attempt(D,"search")],grant="crash").reason,"grant_consumed")
        self.assertEqual(self.invoke([Attempt(R,"search")],grant="other").outcome,
                         "SYNTHETIC_TRANSPORT_COMPLETE")

    def test_bad_envelope_and_foreign_partition(self):
        self.assertEqual(self.invoke([Attempt(D,"search")],grant="../escape").reason,"invalid_envelope")
        self.assertEqual(self.invoke([Attempt(D,"search")],grant="nan",session_seconds=float("nan")).reason,
                         "invalid_envelope")
        self.assertEqual(self.invoke([Attempt("other","page")]).reason,"unplanned_or_retry")

    def test_preexisting_grant_marker_no_dispatch(self):
        (self.root/"used-g").write_bytes(b"old")
        r = self.invoke([Attempt(D,"search")])
        self.assertEqual((r.reason,r.attempts),("grant_consumed",(0,0)))
        self.assertEqual((self.root/"used-g").read_bytes(),b"old")
