import unittest
from dataclasses import replace
from itertools import permutations

from scripts.lantmateriet_azure_anchor_capability_fixture import (
    Fixture, Rejected, State, MAX_EVENTS,
)


class AzureCapabilityFixtureTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def intent(self, request="r1", head="new"):
        return self.f.propose("CAS", "writer-a", request, head=head)

    def complete(self, intent):
        self.f.reserve(intent)
        receipt = self.f.dispatch(intent)
        self.f.record(intent, receipt)
        return receipt.pin

    def test_exact_version_survives_pointer_change(self):
        old = self.f.current
        new = self.complete(self.intent())
        self.assertNotEqual(old.version, new.version)
        self.assertEqual(self.f.read_version(old.version), old)
        self.assertEqual(self.f.observed(), "MATCHED_FIXTURE_ONLY")

    def test_missing_version_no_latest_fallback(self):
        with self.assertRaises(Rejected):
            self.f.read_version("missing")

    def test_witness_ahead_crash_hold(self):
        self.f.reserve(self.intent())
        self.assertEqual(self.f.observed(), "HOLD")
        with self.assertRaises(Rejected):
            self.intent("other")

    def test_lost_response_hold_even_exact_target(self):
        i = self.intent()
        self.f.reserve(i)
        self.f.dispatch(i)
        self.assertEqual(self.f.current.state, i.after)
        self.assertEqual(self.f.observed(), "HOLD")
        with self.assertRaises(Rejected):
            self.f.dispatch(i)

    def test_late_delivery_after_local_timeout(self):
        i = self.intent()
        self.f.reserve(i)
        self.assertEqual(self.f.observed(), "HOLD")
        self.f.dispatch(i)
        self.assertEqual(self.f.observed(), "HOLD")
        self.assertEqual(self.f.current.state, i.after)

    def test_stale_etag(self):
        i = self.intent()
        self.complete(i)
        with self.assertRaisesRegex(Rejected, "412"):
            self.f.raw_provider_put(i.before.etag, i.after, identity="broker")

    def test_conflicting_witness_reservation_both_orders(self):
        for order in permutations(("x", "y")):
            f = Fixture()
            a, b = [f.propose("CAS", "writer-a", x, head=x) for x in order]
            f.reserve(a)
            with self.assertRaises(Rejected):
                f.reserve(b)
            with self.assertRaises(Rejected):
                f.dispatch(b)
            receipt = f.dispatch(a)
            f.record(a, receipt)
            self.assertEqual(f.current.state.head, order[0])

    def test_rotation_vs_cas_same_predecessor_both_orders(self):
        for rotation_first in (True, False):
            f = Fixture()
            a = f.propose("CAS", "writer-a", "cas", head="next")
            b = f.propose("ROTATE", "rotation-authority", "rotation", next_writer="writer-b")
            first, second = (b, a) if rotation_first else (a, b)
            f.reserve(first)
            with self.assertRaises(Rejected):
                f.reserve(second)
            receipt = f.dispatch(first)
            f.record(first, receipt)
            with self.assertRaises(Rejected):
                f.dispatch(second)
            self.assertEqual(f.current.state.generation, int(rotation_first))

    def test_rotation_same_head_old_writer_denied_fresh_request(self):
        self.complete(self.f.propose("ROTATE", "rotation-authority", "r", next_writer="writer-b"))
        self.assertEqual(self.f.current.state.head, "initial")
        with self.assertRaises(Rejected):
            self.intent("old")
        self.complete(self.f.propose("CAS", "writer-b", "new", head="new"))
        self.assertEqual(self.f.current.state.writer, "writer-b")

    def test_rotation_wrong_role(self):
        with self.assertRaises(Rejected):
            self.f.propose("ROTATE", "writer-a", "r", next_writer="writer-b")

    def test_retired_identity_no_reuse(self):
        self.complete(self.f.propose("ROTATE", "rotation-authority", "r", next_writer="writer-b"))
        with self.assertRaises(Rejected):
            self.f.propose("ROTATE", "rotation-authority", "r2", next_writer="writer-a")

    def test_direct_data_plane_denied_for_writer_and_reader(self):
        for role in ("writer-a", "reader", "witness", "rotation-authority"):
            with self.assertRaises(Rejected):
                self.f.raw_provider_put(self.f.current.etag, self.intent().after, identity=role)

    def test_broker_bypass_negative_control(self):
        self.complete(self.f.propose("ROTATE", "rotation-authority", "r", next_writer="writer-b"))
        # ETag has no knowledge of the generation or application signer.
        self.f.raw_provider_put(self.f.current.etag, State(2, 0, "writer-a", "bad"), identity="broker")
        self.assertEqual(self.f.observed(), "HOLD")

    def test_provider_restore_retained_witness_detects(self):
        self.complete(self.intent())
        self.f.current = self.f.genesis
        self.assertEqual(self.f.observed(), "HOLD")

    def test_same_bytes_new_etag_version_detected(self):
        self.complete(self.intent())
        self.f.raw_provider_put(self.f.current.etag, self.f.current.state, identity="broker")
        self.assertEqual(self.f.observed(), "HOLD")

    def test_witness_truncation_detected(self):
        self.complete(self.intent())
        self.f.intents.clear()
        self.assertEqual(self.f.observed(), "HOLD")

    def test_all_store_rollback_negative_control(self):
        self.complete(self.intent())
        # Fresh equivalent genesis illustrates no external high-water.
        self.f = Fixture()
        self.assertEqual(self.f.observed(), "MATCHED_FIXTURE_ONLY")

    def test_missing_retained_version_detected(self):
        p = self.complete(self.intent())
        del self.f.versions[p.version]
        self.assertEqual(self.f.observed(), "HOLD")

    def test_wrong_outcome_refused(self):
        i = self.intent()
        self.f.reserve(i)
        p = self.f.dispatch(i)
        with self.assertRaises(Rejected):
            self.f.record(i, replace(p, pin=replace(p.pin, version="fake")))
        self.assertEqual(self.f.observed(), "HOLD")

    def test_get_is_not_causal_receipt(self):
        i = self.intent()
        self.f.reserve(i)
        self.f.dispatch(i)
        with self.assertRaises(Rejected):
            self.f.record(i, self.f.read_version(self.f.current.version))
        self.assertEqual(self.f.observed(), "HOLD")

    def test_duplicate_outcome_refused(self):
        i = self.intent()
        self.f.reserve(i)
        p = self.f.dispatch(i)
        self.f.record(i, p)
        with self.assertRaises(Rejected):
            self.f.record(i, p)

    def test_forged_transition_refused(self):
        i = self.intent()
        with self.assertRaises(Rejected):
            self.f.reserve(replace(i, after=replace(i.after, generation=99)))

    def test_duplicate_request_refused(self):
        self.complete(self.intent())
        with self.assertRaises(Rejected):
            self.intent(head="next")

    def test_bounded_history(self):
        for k in range(MAX_EVENTS):
            self.complete(self.intent(str(k), str(k)))
        with self.assertRaises(Rejected):
            self.intent("overflow", "next")
        self.assertEqual(self.f.observed(), "MATCHED_FIXTURE_ONLY")


if __name__ == "__main__":
    unittest.main()
