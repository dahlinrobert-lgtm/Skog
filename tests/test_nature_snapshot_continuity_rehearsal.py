import hashlib
import json
import unittest
from dataclasses import replace

from scripts.nature_snapshot_continuity_rehearsal import (
    MAX_BYTES, Intent, new_ledger, propose,
)


PROJECT = "synthetic-project-layer"
DIARY = "synthetic-diary-search"


def fixture(ledger, number, records, *, complete=True, expected=None, stamp=None, source=None):
    source = source or ledger.source
    stamp = stamp or f"2026-01-{number:02d}T12:00:00Z"
    run = f"synthetic-run-{number}"
    body = {
        "schema": 1, "source": source, "run_id": run, "observed_at": stamp,
        "complete": complete, "expected_count": len(records) if expected is None else expected,
        "records": [{"id": f"synthetic-{k}", "value": f"synthetic-{v}"} for k, v in records],
    }
    raw = json.dumps(body, sort_keys=True).encode()
    return Intent(source, run, stamp, hashlib.sha256(raw).hexdigest(), ledger.revision), raw


def repin(intent, raw):
    return replace(intent, sha256=hashlib.sha256(raw).hexdigest()), raw


def apply(ledger, number, records, **kwargs):
    return propose(ledger, *fixture(ledger, number, records, **kwargs))


class ContinuityTests(unittest.TestCase):
    def assert_hold(self, code, ledger, intent, raw):
        result = propose(ledger, intent, raw)
        self.assertEqual(result.code, code)
        self.assertIs(result.ledger, ledger)
        self.assertEqual(result.new_transitions, ())

    def baseline(self, source=PROJECT):
        d = apply(new_ledger(source), 1, [("a", "old"), ("b", "same")])
        self.assertEqual(d.code, "BASELINE")
        self.assertEqual(d.new_transitions, ())
        return d.ledger

    def test_baseline_no_alerts(self):
        l = self.baseline()
        self.assertTrue(l.baseline_exists)
        self.assertEqual(l.revision, 1)
        self.assertEqual(l.transitions, ())
        self.assertEqual(len(l.state), 2)

    def test_repeated_baseline_relative_delta_is_one_transition_set(self):
        l = self.baseline()
        d = apply(l, 2, [("a", "new"), ("c", "extra")])
        self.assertEqual([(t.key, t.kind) for t in d.new_transitions], [
            ("synthetic-a", "updated"), ("synthetic-c", "added"),
            ("synthetic-b", "removed_from_source"),
        ])
        for day in (3, 4, 6):
            d = apply(d.ledger, day, [("c", "extra"), ("a", "new")])
            self.assertEqual(d.new_transitions, ())
        self.assertEqual(len(d.ledger.observations), 5)
        self.assertEqual(len(d.ledger.transitions), 3)
        self.assertEqual([o.intent.observed_at[8:10] for o in d.ledger.observations],
                         ["01", "02", "03", "04", "06"])

    def test_real_followup_change_is_not_suppressed(self):
        l = self.baseline()
        l = apply(l, 2, [("a", "new"), ("b", "same")]).ledger
        d = apply(l, 3, [("a", "old"), ("b", "same")])
        self.assertEqual(len(d.new_transitions), 1)
        self.assertEqual(d.new_transitions[0].before, "synthetic-new")
        self.assertEqual(d.new_transitions[0].after, "synthetic-old")

    def test_twenty_five_observations_do_not_multiply_seventeen_deltas(self):
        baseline = [(f"item-{i}", "old") for i in range(20)]
        changed = [(f"item-{i}", "new" if i < 11 else "old") for i in range(17)]
        changed.extend((f"item-{i}", "added") for i in range(20, 23))
        ledger = apply(new_ledger(PROJECT), 1, baseline).ledger
        for day in range(2, 27):
            decision = apply(ledger, day, changed)
            self.assertEqual(len(decision.new_transitions), 17 if day == 2 else 0)
            ledger = decision.ledger
        self.assertEqual(len(ledger.observations), 26)
        self.assertEqual(len(ledger.transitions), 17)
        self.assertEqual(
            {kind: sum(t.kind == kind for t in ledger.transitions)
             for kind in ("added", "updated", "removed_from_source")},
            {"added": 3, "updated": 11, "removed_from_source": 3},
        )
        self.assertEqual(len({o.intent.sha256 for o in ledger.observations}), 26)

    def test_partial_run_does_not_change_baseline_or_alert(self):
        l = self.baseline()
        d = apply(l, 2, [("a", "unexpected")], complete=False, expected=2)
        self.assertEqual(d.code, "QUARANTINED_INCOMPLETE")
        self.assertEqual(d.ledger.state, l.state)
        self.assertEqual(d.ledger.transitions, l.transitions)
        self.assertEqual(d.ledger.revision, l.revision + 1)
        self.assertEqual(d.ledger.observations[-1].disposition, d.code)
        follow = apply(d.ledger, 3, [("a", "old"), ("b", "same")])
        self.assertEqual(follow.new_transitions, ())

    def test_partial_before_first_complete_has_no_baseline(self):
        d = apply(new_ledger(PROJECT), 1, [("a", "old")], complete=False)
        self.assertFalse(d.ledger.baseline_exists)
        finish = apply(d.ledger, 2, [("a", "new")])
        self.assertEqual(finish.code, "BASELINE")
        self.assertEqual(finish.new_transitions, ())

    def test_count_mismatch_and_empty_project_never_remove(self):
        l = self.baseline()
        for records, expected in [([("a", "old")], 2), ([], 0)]:
            d = apply(l, 2, records, expected=expected)
            self.assertEqual(d.code, "QUARANTINED_INCOMPLETE")
            self.assertEqual(d.ledger.state, l.state)
            self.assertFalse(d.new_transitions)

    def test_diary_search_absence_never_removes(self):
        l = self.baseline(DIARY)
        d = apply(l, 2, [])
        self.assertEqual(d.code, "OBSERVED")
        self.assertEqual(d.ledger.state, l.state)
        self.assertFalse(d.new_transitions)
        d = apply(d.ledger, 3, [("a", "new")])
        self.assertEqual([t.kind for t in d.new_transitions], ["updated"])
        self.assertIn(("synthetic-b", "synthetic-same"), d.ledger.state)

    def test_exact_replay_after_commit_preserves_bytes_and_revision(self):
        l = self.baseline()
        intent, raw = fixture(l, 2, [("a", "new")])
        d = propose(l, intent, raw)
        self.assertEqual(d.ledger.observations[-1].raw, raw)
        self.assert_hold("REPLAY", d.ledger, intent, raw)

    def test_replay_of_older_receipt_after_later_commit(self):
        l = self.baseline()
        intent, raw = fixture(l, 2, [("a", "new")])
        d = propose(l, intent, raw)
        later = apply(d.ledger, 3, [("a", "new")]).ledger
        self.assert_hold("REPLAY", later, intent, raw)

    def test_same_run_different_content_is_conflict(self):
        l = self.baseline()
        intent, raw = fixture(l, 2, [("a", "new")])
        d = propose(l, intent, raw)
        other, changed = fixture(d.ledger, 2, [("a", "other")])
        self.assert_hold("HOLD_RUN_CONFLICT", d.ledger, other, changed)

    def test_same_run_different_revision_is_conflict(self):
        l = self.baseline()
        intent, raw = fixture(l, 2, [("a", "new")])
        d = propose(l, intent, raw)
        self.assert_hold("HOLD_RUN_CONFLICT", d.ledger,
                         replace(intent, expected_revision=d.ledger.revision), raw)

    def test_two_proposals_same_base_only_one_admissible_on_latest(self):
        l = self.baseline()
        i1, r1 = fixture(l, 2, [("a", "new")])
        i2, r2 = fixture(l, 3, [("a", "third")])
        a = propose(l, i1, r1)
        b = propose(l, i2, r2)
        self.assertEqual(a.ledger.revision, b.ledger.revision)
        self.assert_hold("HOLD_STALE_REVISION", a.ledger, i2, r2)
        # A new reviewed proposal at the latest revision is admissible.
        self.assertEqual(propose(a.ledger, replace(i2, expected_revision=a.ledger.revision), r2).code,
                         "OBSERVED")

    def test_committing_nothing_models_crash_before_commit(self):
        l = self.baseline()
        i, raw = fixture(l, 2, [("a", "new")])
        first = propose(l, i, raw)
        self.assertEqual(l.revision, 1)
        self.assertEqual(propose(l, i, raw), first)

    def test_late_and_equal_time_new_run_hold(self):
        l = self.baseline()
        for stamp in ("2025-12-31T12:00:00Z", "2026-01-01T12:00:00Z"):
            i, raw = fixture(l, 2, [("a", "new")], stamp=stamp)
            self.assert_hold("HOLD_LATE_OBSERVATION", l, i, raw)

    def test_valid_archive_digest_does_not_prove_report_identity(self):
        l = self.baseline()
        i, raw = fixture(l, 2, [("a", "new")])
        # Even with matching byte digest, an observation-time mismatch is rejected.
        self.assert_hold("HOLD_INVALID", l, replace(i, observed_at="2026-01-03T12:00:00Z"), raw)
        self.assert_hold("HOLD_INVALID", l, replace(i, run_id="synthetic-wrong"), raw)

    def test_digest_mismatch_and_source_boundary(self):
        l = self.baseline()
        i, raw = fixture(l, 2, [("a", "new")])
        self.assert_hold("HOLD_INVALID", l, i, raw + b" ")
        self.assert_hold("HOLD_SOURCE", l, replace(i, source=DIARY), raw)
        with self.assertRaises(ValueError):
            new_ledger("actual-provider")

    def test_invalid_shapes_duplicate_keys_and_ids_hold(self):
        l = self.baseline()
        i, raw = fixture(l, 2, [("a", "new")])
        original = json.loads(raw)
        variants = [
            b'{"schema":1,"schema":1}', b'\xff', b'null', b'[' * 5000,
            json.dumps({**original, "schema": True}).encode(),
            json.dumps({**original, "complete": 1}).encode(),
            json.dumps({**original, "expected_count": True}).encode(),
            json.dumps({**original, "expected_count": -1}).encode(),
            json.dumps({**original, "expected_count": 257}).encode(),
            json.dumps({**original, "expected_count": float("nan")}).encode(),
            json.dumps({**original, "records": original["records"] * 2}).encode(),
            json.dumps({**original, "records": [{"id": "actual-id", "value": "synthetic-new"}]}).encode(),
            json.dumps({**original, "records": [{"id": "synthetic-a", "value": "actual-value"}]}).encode(),
            json.dumps({**original, "extra": "synthetic-field"}).encode(),
        ]
        for bad in variants:
            with self.subTest(length=len(bad)):
                self.assert_hold("HOLD_INVALID", l, *repin(i, bad))

    def test_size_bound_and_strict_utc(self):
        l = self.baseline()
        i, raw = fixture(l, 2, [("a", "new")])
        self.assert_hold("HOLD_INVALID", l, *repin(i, b" " * (MAX_BYTES + 1)))
        for stamp in ("2026-01-02T12:00:00+00:00", "2026-02-30T12:00:00Z"):
            i, raw = fixture(l, 2, [("a", "new")], stamp=stamp)
            self.assert_hold("HOLD_INVALID", l, i, raw)
        self.assert_hold("HOLD_INVALID", l, replace(i, expected_revision=True), raw)


if __name__ == "__main__":
    unittest.main()
