from __future__ import annotations

import unittest

from scripts.completed_harvest_partition_plan import (
    build_partition_plan,
    reconcile_partition_ids,
    reconcile_run_with_inventory,
)


class CompletedHarvestPartitionPlanTests(unittest.TestCase):
    def make_plan(self, ids=(8, 1, 5, 2, 9, 3, 4), size=3):
        return build_partition_plan(
            ids, source_layer="completed-harvest-layer-1",
            oid_field="OBJECTID", max_partition_size=size, batch_size=2,
        )

    def test_plan_is_deterministic_for_unsorted_inventory(self):
        first = self.make_plan()
        second = self.make_plan((4, 3, 9, 2, 5, 1, 8))
        self.assertEqual(first, second)
        self.assertEqual([row["expected_count"] for row in first["partitions"]], [3, 3, 1])

    def test_partition_limits_and_batch_counts(self):
        plan = self.make_plan(size=3)
        self.assertTrue(all(row["expected_count"] <= 3 for row in plan["partitions"]))
        self.assertEqual([row["expected_batch_count"] for row in plan["partitions"]], [2, 2, 1])

    def test_duplicate_or_invalid_inventory_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.make_plan((1, 1, 2))
        with self.assertRaisesRegex(ValueError, "integers"):
            self.make_plan((1, True, 2))
        with self.assertRaisesRegex(ValueError, "non-negative"):
            self.make_plan((-1, 2))

    def test_empty_inventory_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            self.make_plan(())

    def test_partition_reconciliation_detects_missing_extra_and_duplicate(self):
        result = reconcile_partition_ids([1, 2, 3], [1, 2, 2, 4])
        self.assertFalse(result["complete"])
        self.assertEqual(result["missing_ids"], [3])
        self.assertEqual(result["unexpected_ids"], [4])
        self.assertEqual(result["duplicate_ids"], [2])

    def test_complete_run_requires_every_partition_and_stable_inventory(self):
        ids = list(range(1, 8))
        plan = self.make_plan(ids, size=3)
        completed = {
            row["partition_id"]: ids[row["start_index"]:row["end_index_exclusive"]]
            for row in plan["partitions"]
        }
        result = reconcile_run_with_inventory(plan, ids, completed, ids)
        self.assertEqual(result["status"], "complete")
        self.assertTrue(result["reconciliation_complete"])
        self.assertFalse(result["publication_performed"])
        self.assertFalse(result["latest_pointer_changed"])

    def test_missing_partition_is_partial(self):
        ids = list(range(1, 8))
        plan = self.make_plan(ids, size=3)
        completed = {
            row["partition_id"]: ids[row["start_index"]:row["end_index_exclusive"]]
            for row in plan["partitions"][:-1]
        }
        result = reconcile_run_with_inventory(plan, ids, completed, ids)
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["reconciliation_complete"])

    def test_corrupt_partition_membership_and_unknown_partition_fail_closed(self):
        ids = list(range(1, 8))
        plan = self.make_plan(ids, size=3)
        completed = {
            row["partition_id"]: ids[row["start_index"]:row["end_index_exclusive"]]
            for row in plan["partitions"]
        }
        first = plan["partitions"][0]["partition_id"]
        completed[first] = [1, 2, 99]
        completed["unexpected-partition"] = [7]
        result = reconcile_run_with_inventory(plan, ids, completed, ids)
        self.assertEqual(result["status"], "inconsistent")
        self.assertEqual(result["unknown_partition_ids"], ["unexpected-partition"])

    def test_inventory_change_prevents_complete_reconciliation(self):
        ids = list(range(1, 8))
        plan = self.make_plan(ids, size=3)
        completed = {
            row["partition_id"]: ids[row["start_index"]:row["end_index_exclusive"]]
            for row in plan["partitions"]
        }
        result = reconcile_run_with_inventory(plan, ids, completed, ids + [8])
        self.assertFalse(result["inventory_stable"])
        self.assertFalse(result["reconciliation_complete"])

    def test_production_scale_partition_math(self):
        ids = range(1, 1_385_485)
        plan = build_partition_plan(
            ids, source_layer="completed-harvest-layer-1", oid_field="OBJECTID",
        )
        self.assertEqual(len(plan["partitions"]), 139)
        self.assertEqual(sum(row["expected_count"] for row in plan["partitions"]), 1_385_484)
        self.assertEqual(sum(row["expected_batch_count"] for row in plan["partitions"]), 13_855)
        self.assertEqual(plan["partitions"][-1]["expected_count"], 5_484)


if __name__ == "__main__":
    unittest.main()
