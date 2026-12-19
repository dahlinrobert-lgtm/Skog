import unittest
from scripts import sentinel_reference_laser_console_preflight_contract as c


def fixture(modes=True, vt=False, query=True, count=0):
    return c.classify_fixture(console_modes_available=modes, vt_input=vt,
                              count_query_ok=query, pending_count=count)


def receipt():
    return dict(status="blocked", reason="console_input_not_clean",
                approval_consumed=True, console_worker_attempts_upper_bound=1,
                network_requests=0, same_console_observed=True,
                dummy_phrase_matched=False, **dict.fromkeys(c.FLAGS, False))


class Contract(unittest.TestCase):
    def assert_blocked(self, result, reason, legacy=None):
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["legacy_reason"], legacy)
        self.assertEqual(result["status"], "blocked")
        self.assertIs(result["synthetic_only"], True)
        for key in (*c.FLAGS, "prompt_authorized", "retry_authorized"):
            self.assertIs(result[key], False)
        for key in ("network_requests", "queue_records_read",
                    "queue_records_removed", "console_mode_changes"):
            self.assertEqual(result[key], 0)
        self.assertEqual(set(result), {"status", "reason", "legacy_reason",
            "synthetic_only", "network_requests", "queue_records_read",
            "queue_records_removed", "console_mode_changes", "prompt_authorized",
            "retry_authorized", *c.FLAGS})

    def test_unavailable_modes(self):
        self.assert_blocked(fixture(False, None, None, None),
                            "console_modes_unavailable", "console_unavailable")

    def test_vt_short_circuit(self):
        self.assert_blocked(fixture(True, True, None, None),
                            "vt_input_enabled", "console_input_not_clean")

    def test_count_query_failure(self):
        self.assert_blocked(fixture(True, False, False, None),
                            "queue_count_unavailable", "console_input_not_clean")

    def test_pending_events(self):
        for count in (1, 2, c.MAX_PENDING):
            with self.subTest(count=count):
                self.assert_blocked(fixture(count=count),
                    "queue_has_pending_events", "console_input_not_clean")

    def test_empty_never_authorizes(self):
        self.assert_blocked(fixture(), "synthetic_queue_empty")

    def test_modes_must_be_boolean(self):
        for value in (0, 1, None, "true"):
            self.assert_blocked(fixture(modes=value), "invalid_fixture")

    def test_unavailable_modes_no_other_observations(self):
        self.assert_blocked(fixture(False), "invalid_fixture")

    def test_vt_must_be_boolean(self):
        self.assert_blocked(fixture(vt=1), "invalid_fixture")

    def test_vt_cannot_have_later_observation(self):
        self.assert_blocked(fixture(vt=True), "invalid_fixture")

    def test_count_query_must_be_boolean(self):
        self.assert_blocked(fixture(query=1), "invalid_fixture")

    def test_failed_query_cannot_have_count(self):
        self.assert_blocked(fixture(query=False), "invalid_fixture")

    def test_count_bounds_and_types(self):
        for count in (-1, c.MAX_PENDING + 1, True, 0.0, None, "0"):
            self.assert_blocked(fixture(count=count), "invalid_fixture")

    def test_observed_stop_does_not_infer_cause(self):
        self.assert_blocked(c.classify_consumed_owner_stop(receipt()),
                            "owner_stop_cause_unresolved", "console_input_not_clean")

    def test_receipt_mutations_blocked(self):
        for key, value in (("approval_consumed", False), ("network_requests", False),
                           ("console_worker_attempts_upper_bound", True),
                           ("same_console_observed", False), ("dummy_phrase_matched", True),
                           ("visual_no_echo_verified", True), ("reason", "vt_input_enabled")):
            r = receipt(); r[key] = value
            self.assert_blocked(c.classify_consumed_owner_stop(r), "untrusted_owner_receipt")
        for r in ({}, None, {**receipt(), "count": 1}):
            self.assert_blocked(c.classify_consumed_owner_stop(r), "untrusted_owner_receipt")
