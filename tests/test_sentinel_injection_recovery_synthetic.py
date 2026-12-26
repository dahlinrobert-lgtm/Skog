import json
from pathlib import Path
import tempfile
import unittest

from scripts import sentinel_injection_recovery_synthetic as f
from scripts import sentinel_temporal_signal_synthetic as e


class InjectionRecoveryTests(unittest.TestCase):
    def test_paired_injection_preserves_missing_controls_and_pre_onset(self):
        onset, rows = e.fixture(1801, "missing", 0., 0)
        changed = f.inject(rows, onset, .1)
        for old, new in zip(rows, changed):
            self.assertEqual(old.controls, new.controls)
            self.assertEqual(old.controls_approved, new.controls_approved)
            if old.day < onset or old.target is None:
                self.assertEqual(old, new)
            else:
                self.assertAlmostEqual(old.target-new.target, .1)

    def test_t1e_parity_at_original_threshold(self):
        for scenario in e.SCENARIOS:
            onset, rows = e.fixture(1801, scenario, .05, 2)
            for method, count, window in (("raw",1,1), ("control",1,1), ("stack",3,6)):
                old = e.first_candidate(e.replay(rows, method))
                new = f.first(f.evidence(rows, method, count, window), e.THRESHOLD)
                self.assertEqual(None if old is None else old[0], new)

    def test_prefix_invariance(self):
        _, rows = e.fixture(1801, "missing", .1, 0)
        full = f.evidence(rows, "stack", 5, 10)
        for n in range(len(rows)+1):
            self.assertEqual(f.evidence(rows[:n], "stack", 5, 10),
                             tuple(r for r in full if r[0] < n))

    def test_no_candidate_without_current_value(self):
        rows = tuple(e.Epoch(d, .65 if d<8 else None, (.6,)*5)
                     for d in range(32))
        for method, count, window in (("raw",1,1),("control",1,1),("stack",5,10)):
            scores = f.evidence(rows, method, count, window)
            self.assertEqual(len(scores),24)
            self.assertTrue(all(v is None for _,v in scores))
            self.assertIsNone(f.first(scores,.01))

    def test_attribution_accounting(self):
        data = [("fixture",10,{0: ((10,.2),), .1: ((11,.2),)}),
                ("fixture",10,{0: ((10,0.),), .1: ((11,.2),)}),
                ("fixture",10,{0: ((10,0.),), .1: ((9,.2),)}),
                ("fixture",10,{0: ((10,0.),), .1: ((10,None),)})]
        m=f.summary(f.account(data,.1))
        self.assertEqual((m["null_false"],m["null_quiet"],m["ambiguous"],
                          m["conservative"],m["early"],m["miss"]), (1,3,1,1,1,1))
        self.assertEqual(m["abstain"],1)
        self.assertEqual(m["mean_delay"],1)

    def test_null_budget_integer_boundary(self):
        self.assertTrue(f.within_budget({"null_n":512,"null_false":25}))
        self.assertFalse(f.within_budget({"null_n":512,"null_false":26}))
        self.assertFalse(f.within_budget({"null_n":0,"null_false":0}))

    def test_protocol_and_seeds(self):
        self.assertFalse(set(f.PROTOCOL["dev_seeds"]) & set(f.PROTOCOL["eval_seeds"]))
        receipt=Path("tests/fixtures/sentinel_injection_recovery_t1f_protocol.json")
        self.assertEqual(json.loads(receipt.read_text()), f.protocol_receipt())
        self.assertEqual(f.digest(f.protocol_receipt()),
                         "1ba110f685b362cbecbeb6368e342fe4bdee06af827a440d26d56763a283a67c")

    def test_create_only_and_mutation_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"receipt.json"
            value={"a":1}
            f.write_once(p,value)
            self.assertEqual(f.checked_receipt(p,f.digest(value)),value)
            with self.assertRaises(FileExistsError):
                f.write_once(p,{"a":2})
            p.write_text('{"a":2}')
            with self.assertRaises(ValueError):
                f.checked_receipt(p,f.digest(value))

    def test_no_baseline_alert_even_with_large_initial_change(self):
        rows=tuple(e.Epoch(d,.1 if d==2 else .65,(.6,)*5) for d in range(8))
        self.assertEqual(f.evidence(rows,"raw",1,1),())

    def test_declared_unsafe_control_evidence_reset(self):
        rows=tuple(e.Epoch(d,.65 if d<8 else .5,(.6,)*5,d!=10)
                   for d in range(16))
        scores=dict(f.evidence(rows,"stack",3,6))
        self.assertIsNone(scores[10])
        self.assertIsNone(scores[11])
        self.assertIsNone(scores[12])
        self.assertIsNotNone(scores[13])


if __name__ == "__main__":
    unittest.main()
