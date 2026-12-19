import hashlib
import json
import unittest
from os_diagnostic_lifecycle import ORDER, FIELDS, BOOL_FIELDS, review
from test_os_signature_diagnostic_policy import fixture


def scenario():
    raw = json.dumps(fixture()).encode()
    trace = []
    for i, stage in enumerate(ORDER):
        row = dict(event=stage, elapsed_ms=i*100)
        row.update(dict.fromkeys(FIELDS[stage] & BOOL_FIELDS, True))
        trace.append(row)
    trace[0]["boundary_pin"] = trace[-2]["boundary_pin"] = "a"*64
    trace[5]["call_count"] = 1
    trace[7]["active_processes"] = 0
    trace[8].update(stdout_bytes=len(raw), stderr_bytes=0,
                    report_sha256=hashlib.sha256(raw).hexdigest())
    return trace, raw


class LifecycleTests(unittest.TestCase):
    def check(self, trace, raw, complete=False, reason=None):
        out = review(trace, raw)
        self.assertIs(out["mock_trace_complete"], complete)
        self.assertEqual(out["decision"], "HOLD")
        for key in ("signature_verified", "provenance_verified", "live_execution_allowed",
                    "restoration_allowed", "acquisition_allowed", "installation_allowed",
                    "google_requests_allowed", "browser_execution_allowed"):
            self.assertIs(out[key], False)
        if reason:
            self.assertEqual(out["reason"], reason)

    def test_complete_rehearsal_never_authorizes(self):
        self.check(*scenario(), complete=True, reason="mock_only_no_authority")

    def test_no_resume_before_assignment(self):
        t,r = scenario()
        t[3],t[4] = t[4],t[3]
        self.check(t,r)

    def test_missing_stage(self):
        t,r = scenario()
        self.check(t[:-1],r,reason="event_count")

    def test_extra_call_stage(self):
        t,r = scenario()
        t.insert(6,t[5])
        self.check(t,r,reason="event_count")

    def test_every_boolean_gate_fail_closed(self):
        for i,event in enumerate(ORDER):
            for flag in FIELDS[event] & BOOL_FIELDS:
                with self.subTest(event=event, flag=flag):
                    t,r = scenario()
                    t[i][flag] = False
                    self.check(t,r,reason="mock_guard")

    def test_same_boundary_required(self):
        t,r = scenario()
        t[-2]["boundary_pin"] = "b"*64
        self.check(t,r,reason="boundary_changed")

    def test_process_exit_not_job_empty(self):
        t,r = scenario()
        t[7]["active_processes"] = 1
        self.check(t,r,reason="job_not_empty")

    def test_repeat_call_count(self):
        t,r = scenario()
        t[5]["call_count"] = 2
        self.check(t,r,reason="call_count")

    def test_deadline(self):
        t,r = scenario()
        t[-1]["elapsed_ms"] = 60001
        self.check(t,r,reason="deadline_order")

    def test_clock_regression(self):
        t,r = scenario()
        t[6]["elapsed_ms"] = 0
        self.check(t,r,reason="deadline_order")

    def test_nonempty_stderr(self):
        t,r = scenario()
        t[8]["stderr_bytes"] = 1
        self.check(t,r,reason="pipe_bounds")

    def test_truncated_output(self):
        t,r = scenario()
        t[8]["stdout_bytes"] -= 1
        self.check(t,r,reason="pipe_bounds")

    def test_report_digest_mismatch(self):
        t,r = scenario()
        t[8]["report_sha256"] = "0"*64
        self.check(t,r,reason="report_binding")

    def test_report_not_complete(self):
        t,r = scenario()
        self.check(t,b'{}',reason="report_shape")

    def test_unexpected_raw_field(self):
        t,r = scenario()
        t[0]["ip_address"] = "not-allowed"
        self.check(t,r,reason="event_fields")

    def test_bool_not_count(self):
        t,r = scenario()
        t[7]["active_processes"] = False
        self.check(t,r,reason="job_not_empty")


if __name__ == "__main__":
    unittest.main()
