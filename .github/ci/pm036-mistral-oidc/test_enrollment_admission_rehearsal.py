"""Offline regression for synthetic admission only."""
import unittest
from unittest.mock import patch

from enrollment_admission_rehearsal import PINS, FLAGS, TIMES, rehearse


def packet():
    return dict(PINS, **dict.fromkeys(FLAGS, True),
                approval_start=1000, approval_end=1120,
                proof_start=1020, proof_end=1080)


class AdmissionTests(unittest.TestCase):
    def check(self, data=None, *, now=1050, custody="unused", stop=False,
              reason, state="unused"):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            result = rehearse(packet() if data is None else data,
                              now=now, custody=custody, stop=stop)
        self.assertEqual((result.reason, result.synthetic_next_state),
                         (reason, state))
        self.assertEqual(result.disposition, "HOLD")
        for field in ("provider_verified", "durable_custody_verified",
                      "enrollment_allowed", "token_request_allowed",
                      "api_allowed", "spend_allowed"):
            self.assertIs(getattr(result, field), False)
        return result

    def test_synthetic_consumption(self):
        self.check(reason="synthetic_consumption_only", state="spent")

    def test_all_binding_fields(self):
        for key in PINS:
            with self.subTest(key=key):
                self.check(dict(packet(), **{key: "alternate"}),
                           reason="binding_mismatch")

    def test_all_fields_required(self):
        for key in packet():
            with self.subTest(key=key):
                data = packet()
                del data[key]
                self.check(data, reason="invalid_schema")

    def test_extra_field(self):
        self.check(dict(packet(), extra="mock"), reason="invalid_schema")

    def test_unqualified_conditions(self):
        for key in FLAGS:
            for value in (False, None, 1, "true"):
                with self.subTest(key=key, value=value):
                    self.check(dict(packet(), **{key: value}),
                               reason="condition_unverified")

    def test_strict_clock_types(self):
        for key in TIMES:
            for value in (True, "1050", 1050.0, None):
                with self.subTest(key=key, value=value):
                    self.check(dict(packet(), **{key: value}),
                               reason="invalid_clock")
        self.check(now=True, reason="invalid_clock")

    def test_approval_windows(self):
        for data, now in [(dict(packet(), approval_start=1060), 1050),
                          (packet(), 1120),
                          (dict(packet(), approval_end=1121), 1050),
                          (dict(packet(), approval_start=999), 1050)]:
            with self.subTest(data=data, now=now):
                self.check(data, now=now, reason="approval_window")

    def test_proof_windows(self):
        for data, now in [(packet(), 1080), (packet(), 1019),
                          (dict(packet(), proof_end=1081), 1050),
                          (dict(packet(), proof_end=1121), 1050),
                          (dict(packet(), proof_start=999), 1050)]:
            with self.subTest(data=data, now=now):
                self.check(data, now=now, reason="proof_window")

    def test_boundaries(self):
        for now in (1020, 1079):
            self.check(now=now, reason="synthetic_consumption_only", state="spent")

    def test_stop(self):
        for value in (True, None, 0, "false"):
            self.check(stop=value, reason="stop")

    def test_consumed_replay(self):
        result = self.check(reason="synthetic_consumption_only", state="spent")
        self.check(custody=result.synthetic_next_state,
                   reason="custody_not_unused", state="spent")

    def test_unknown_custody(self):
        self.check(custody="unknown", reason="custody_not_unused", state="unknown")
        self.check(custody=None, reason="invalid_custody", state="unknown")

    def test_copied_state_exposes_durability_gap(self):
        # Both replayed inputs simulate consumption; no real replay protection.
        for _ in range(2):
            self.check(custody="unused", reason="synthetic_consumption_only",
                       state="spent")

    def test_wrong_schema_type(self):
        self.check([], reason="invalid_schema")


if __name__ == "__main__":
    unittest.main()
