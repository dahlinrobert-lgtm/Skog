import unittest

from scripts.monitor import classify_cutting_notifications, notification_history_is_established


def feature(notification_id):
    return {"id": notification_id, "properties": {"OBJECTID": notification_id}}


class HarvestNotificationClassificationTests(unittest.TestCase):
    def test_empty_derived_register_without_snapshots_is_not_an_established_baseline(self):
        self.assertFalse(notification_history_is_established({"cases": {}, "snapshot_count_compared": 0}))
        self.assertTrue(notification_history_is_established({"cases": {}, "snapshot_count_compared": 1}))

    def test_first_history_baseline_is_silent(self):
        new, reappeared, status = classify_cutting_notifications(
            [feature("A"), feature("B")],
            {},
            history_available=False,
        )
        self.assertEqual(new, [])
        self.assertEqual(reappeared, [])
        self.assertEqual(status, "initial_baseline")

    def test_a_b_a_does_not_classify_known_ids_as_new(self):
        # A was observed, B omitted it (recorded as not_returned), then A returns.
        history = {
            "schema_version": 3,
            "cases": {
                "A": {"notification_id": "A", "observation_status": "not_returned"},
                "B": {"notification_id": "B", "observation_status": "observed"},
            },
        }
        new, reappeared, status = classify_cutting_notifications(
            [feature("A")],
            history,
            previous_features=[feature("B")],
        )
        self.assertEqual(new, [])
        self.assertEqual([item["id"] for item in reappeared], ["A"])
        self.assertEqual(status, "history_based")

    def test_truly_unseen_id_is_new_once(self):
        history = {"schema_version": 3, "cases": {"A": {"observation_status": "observed"}}}
        new, reappeared, _ = classify_cutting_notifications(
            [feature("A"), feature("C")],
            history,
            previous_features=[feature("A")],
        )
        self.assertEqual([item["id"] for item in new], ["C"])
        self.assertEqual(reappeared, [])

    def test_previously_known_id_is_not_new_even_if_history_is_behind_latest(self):
        history = {"schema_version": 3, "cases": {}}
        new, reappeared, _ = classify_cutting_notifications(
            [feature("A")],
            history,
            previous_features=[feature("A")],
        )
        self.assertEqual(new, [])
        self.assertEqual(reappeared, [])

    def test_scope_changed_is_not_misreported_as_reappearance(self):
        history = {
            "schema_version": 3,
            "cases": {"A": {"observation_status": "scope_changed"}},
        }
        new, reappeared, _ = classify_cutting_notifications(
            [feature("A")],
            history,
            previous_features=[],
        )
        self.assertEqual(new, [])
        self.assertEqual(reappeared, [])

    def test_not_returned_id_still_in_previous_latest_is_not_a_return(self):
        history = {
            "schema_version": 3,
            "cases": {"A": {"observation_status": "not_returned"}},
        }
        new, reappeared, _ = classify_cutting_notifications(
            [feature("A")],
            history,
            previous_features=[feature("A")],
        )
        self.assertEqual(new, [])
        self.assertEqual(reappeared, [])


if __name__ == "__main__":
    unittest.main()
