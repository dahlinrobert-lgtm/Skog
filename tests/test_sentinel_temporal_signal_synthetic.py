import unittest
from scripts.sentinel_temporal_signal_synthetic import (
    Epoch, replay, first_candidate, fixture, sweep, metrics, METHODS
)


def epoch(day, drop=0., common=0., missing=False, approved=True):
    return Epoch(day, None if missing else .65 + common - drop,
                 (.6 + common,) * 5, approved)


def baseline():
    return tuple(epoch(d) for d in range(8))


class TemporalSignalTests(unittest.TestCase):
    def test_baseline_never_alarms(self):
        for method in METHODS:
            self.assertTrue(all(d.state == "baseline" for d in replay(
                tuple(epoch(d, drop=.5 if d > 3 else 0) for d in range(8)), method)))

    def test_common_mode_cancels(self):
        rows = baseline() + tuple(epoch(d, common=-.15) for d in range(8, 12))
        self.assertIsNotNone(first_candidate(replay(rows, "raw")))
        for method in ("control", "stack"):
            self.assertIsNone(first_candidate(replay(rows, method)))

    def test_permanent_signal_and_evidence_dates(self):
        rows = baseline() + (epoch(8), epoch(9), epoch(10),
                             epoch(11, .09), epoch(12, .09), epoch(13, .09))
        self.assertEqual(first_candidate(replay(rows, "control")), (11, 11, 10))
        self.assertEqual(first_candidate(replay(rows, "stack")), (12, 11, 10))

    def test_single_transient_not_confirmed(self):
        rows = baseline() + (epoch(8), epoch(9), epoch(10, .2), epoch(11), epoch(12))
        self.assertIsNotNone(first_candidate(replay(rows, "control")))
        self.assertIsNone(first_candidate(replay(rows, "stack")))

    def test_mask_is_not_zero(self):
        rows = baseline() + (epoch(8, missing=True), epoch(9, missing=True))
        for method in METHODS:
            self.assertEqual([d.state for d in replay(rows, method)[-2:]], ["abstain"]*2)
            self.assertIsNone(first_candidate(replay(rows, method)))

    def test_insufficient_baseline_never_backfilled(self):
        rows = tuple(epoch(d, missing=d >= 4) for d in range(8))
        rows += tuple(epoch(d, .3) for d in range(8, 18))
        for method in METHODS:
            self.assertTrue(all(d.state == "abstain" for d in replay(rows, method)[8:]))

    def test_missing_controls_abstain(self):
        rows = baseline() + (Epoch(8, .2, (.6, None, None, .6, None)),)
        for method in ("control", "stack"):
            self.assertEqual(replay(rows, method)[-1].state, "abstain")
        self.assertEqual(replay(rows, "raw")[-1].state, "candidate")

    def test_declared_bad_controls_reset_stack(self):
        rows = baseline() + (epoch(8,.1), epoch(9,.1), epoch(10,.1,approved=False),
                             epoch(11,.1), epoch(12,.1), epoch(13,.1))
        self.assertEqual([d.state for d in replay(rows, "stack")[-6:]],
                         ["abstain"]*5 + ["candidate"])

    def test_expired_evidence_not_reused(self):
        rows = baseline() + (epoch(8,.1), epoch(9,.1), epoch(16,.1))
        self.assertEqual(replay(rows, "stack")[-1].state, "abstain")

    def test_prefix_invariance(self):
        for method in METHODS:
            _, rows = fixture(1701, "missing", .1, 3)
            full = replay(rows, method)
            for n in range(1, len(rows)+1):
                self.assertEqual(replay(rows[:n], method), full[:n])

    def test_no_physical_interval_claim(self):
        rows = baseline() + (epoch(8,.1), epoch(9,.1), epoch(10,.1))
        self.assertEqual(first_candidate(replay(rows, "stack")), (10,8,None))

    def test_chronological_order(self):
        for rows in [(epoch(1),epoch(1)), (epoch(2),epoch(1)), (epoch(-1),)]:
            with self.assertRaises(ValueError):
                replay(rows, "raw")

    def test_nonfinite_values_abstain(self):
        rows = baseline() + (Epoch(8, float("nan"), (.6,)*5),)
        for method in METHODS:
            self.assertEqual(replay(rows, method)[-1].state, "abstain")

    def test_hidden_control_contamination_can_hide_signal(self):
        # Controls decrease as much as the target, but independent target-only
        # injection is observationally confounded by their unknown change.
        rows = baseline() + tuple(Epoch(d,.55,(.5,)*5) for d in range(8,12))
        self.assertIsNotNone(first_candidate(replay(rows,"raw")))
        self.assertIsNone(first_candidate(replay(rows,"stack")))

    def test_accounting_and_determinism(self):
        a = sweep(1701, repeats=2)
        self.assertEqual(a, sweep(1701, repeats=2))
        self.assertEqual(len(a), 8*4*2*3)
        for method in METHODS:
            m = metrics([r for r in a if r["method"] == method])
            self.assertEqual(m["null_n"] + m["pos_n"], m["n"])
            self.assertLessEqual(m["early_false"] + m["recovered"], m["pos_n"])
            self.assertEqual(m["decision_slots"], m["n"]*24)


if __name__ == "__main__":
    unittest.main()
