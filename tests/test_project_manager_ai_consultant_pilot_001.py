"""Public synthetic exercise AI-CONSULT-001, not production snapshot logic.

Candidate code and ReconcileTests are transcribed from the owner-supplied
Mistral-labelled response of 2026-12-18. Model version/usage are unknown.
Independent checks below are authored by the project reviewer.
"""
import unittest
from itertools import product


# Candidate function, reproduced without semantic changes.
def reconcile(previous, current, complete):
    if not complete:
        snapshot = None if previous is None else dict(previous)
        return snapshot, []

    if previous is None:
        return dict(current), []

    events = []
    for key in sorted(set(previous) | set(current)):
        if key not in previous:
            events.append((key, "added"))
        elif key not in current:
            events.append((key, "removed"))
        elif previous[key] != current[key]:
            events.append((key, "changed"))

    return dict(current), events


# Candidate tests, reproduced without semantic changes.
class ReconcileTests(unittest.TestCase):
    def test_incomplete_preserves_none(self):
        current = {"a": 1}
        snapshot, events = reconcile(None, current, False)
        self.assertIsNone(snapshot)
        self.assertEqual(events, [])
        self.assertEqual(current, {"a": 1})

    def test_incomplete_preserves_previous_copy(self):
        previous = {"a": 1}
        current = {"a": 2, "b": 3}
        snapshot, events = reconcile(previous, current, False)
        self.assertEqual(snapshot, {"a": 1})
        self.assertIsNot(snapshot, previous)
        self.assertEqual(events, [])
        self.assertEqual(current, {"a": 2, "b": 3})

    def test_first_complete_baseline_has_no_events(self):
        current = {"b": 2, "a": 1}
        snapshot, events = reconcile(None, current, True)
        self.assertEqual(snapshot, current)
        self.assertIsNot(snapshot, current)
        self.assertEqual(events, [])

    def test_empty_previous_is_established_baseline(self):
        snapshot, events = reconcile({}, {"a": 1}, True)
        self.assertEqual(snapshot, {"a": 1})
        self.assertEqual(events, [("a", "added")])

    def test_events_are_sorted_and_cover_all_types(self):
        previous = {"d": 4, "b": 2, "a": 1}
        current = {"c": 3, "b": 9, "a": 1}
        snapshot, events = reconcile(previous, current, True)
        self.assertEqual(events, [
            ("b", "changed"),
            ("c", "added"),
            ("d", "removed"),
        ])
        self.assertEqual(snapshot, current)
        self.assertIsNot(snapshot, current)
        self.assertEqual(previous, {"d": 4, "b": 2, "a": 1})
        self.assertEqual(current, {"c": 3, "b": 9, "a": 1})

    def test_unchanged_complete_returns_independent_snapshot(self):
        previous = {"a": 1}
        current = {"a": 1}
        snapshot, events = reconcile(previous, current, True)
        self.assertEqual(snapshot, {"a": 1})
        self.assertIsNot(snapshot, current)
        self.assertEqual(events, [])


class IndependentPilotTests(unittest.TestCase):
    def check_case(self, previous, current, complete, expected, events):
        before_previous = None if previous is None else dict(previous)
        before_current = dict(current)
        snapshot, actual = reconcile(previous, current, complete)
        self.assertEqual(snapshot, expected)
        self.assertEqual(actual, events)
        self.assertEqual(previous, before_previous)
        self.assertEqual(current, before_current)
        if snapshot is not None:
            self.assertIsNot(snapshot, previous)
            self.assertIsNot(snapshot, current)
            snapshot["__reviewer_mutation__"] = -1
        self.assertEqual(previous, before_previous)
        self.assertEqual(current, before_current)

    def test_preregistered_and_extra_cases(self):
        cases = [
            (None, {"a": 1}, False, None, []),
            ({"a": 1, "b": 2}, {"a": 3}, False, {"a": 1, "b": 2}, []),
            (None, {"a": 1}, True, {"a": 1}, []),
            ({}, {"a": 1}, True, {"a": 1}, [("a", "added")]),
            ({"a": 1, "b": 2, "d": 4}, {"a": 3, "c": 1, "d": 4}, True,
             {"a": 3, "c": 1, "d": 4},
             [("a", "changed"), ("b", "removed"), ("c", "added")]),
            ({"a": 1}, {"a": 1}, True, {"a": 1}, []),
            ({"a": 1}, {}, True, {}, [("a", "removed")]),
            ({"a": 1}, {}, False, {"a": 1}, []),
            ({}, {}, False, {}, []),
        ]
        for index, case in enumerate(cases):
            with self.subTest(case=index):
                self.check_case(*case)

    def test_exhaustive_small_domain(self):
        # Independent oracle via disjoint key sets; use different insertion
        # order in the two inputs. Three keys independently absent/0/1.
        keys = ("a", "b", "c")
        maps = [dict((k, v) for k, v in zip(keys, values) if v is not None)
                for values in product((None, 0, 1), repeat=len(keys))]
        count = 0
        for previous in [None, *maps]:
            for forward in maps:
                current = dict(reversed(list(forward.items())))
                for complete in (False, True):
                    if not complete:
                        expected, events = previous, []
                    elif previous is None:
                        expected, events = current, []
                    else:
                        old_keys, new_keys = previous.keys(), current.keys()
                        events = sorted(
                            [(k, "added") for k in new_keys - old_keys]
                            + [(k, "removed") for k in old_keys - new_keys]
                            + [(k, "changed") for k in new_keys & old_keys
                               if previous[k] != current[k]]
                        )
                        expected = current
                    with self.subTest(previous=previous, current=current, complete=complete):
                        self.check_case(previous, current, complete, expected, events)
                    count += 1
        self.assertEqual(count, 1512)

    def test_shared_input_object(self):
        shared = {"a": 0}
        for complete in (False, True):
            with self.subTest(complete=complete):
                self.check_case(shared, shared, complete, {"a": 0}, [])
