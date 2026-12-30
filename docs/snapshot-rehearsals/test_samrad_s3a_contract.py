"""Offline S3a rehearsal; deliberately outside live workflow paths."""
import copy
import unittest

from samrad_s3a_contract import COUNTS, LAYERS, assess, history_eligible, manifest_status


def empty():
    return {
        "source_id": "skogsstyrelsen.samrad", "status": "success",
        "checked_at": "2026-12-30T00:00:00Z", "scope_hash": "synthetic",
        "layers": {name: {"status": "success", "features": []} for name in LAYERS},
        "counts": {name: dict.fromkeys(COUNTS, 0) for name in LAYERS},
    }


class Contract(unittest.TestCase):
    def assert_decision(self, snapshot, valid, reason=None):
        before = copy.deepcopy(snapshot)
        self.assertEqual(history_eligible(snapshot), valid)
        self.assertEqual(manifest_status(snapshot), (
            "complete_for_configured_scope" if valid else "partial_or_unknown"))
        if reason:
            self.assertIn(reason, assess(snapshot))
        self.assertEqual(snapshot, before)

    def test_valid_empty_layers(self):
        self.assert_decision(empty(), True)

    def test_valid_nonempty_and_outside_only(self):
        row = empty()
        row["layers"]["lines"]["features"] = [{"synthetic": True}]
        row["counts"]["lines"].update(pages=1, records_fetched_in_envelope=2,
                                      records_in_scope=1, records_outside_scope=1)
        row["counts"]["areas"].update(pages=1, records_fetched_in_envelope=3,
                                      records_outside_scope=3)
        self.assert_decision(row, True)

    def test_partial_layer(self):
        row = empty()
        row["layers"]["lines"]["status"] = "partial"
        self.assert_decision(row, False, "lines:status")

    def test_geometry_error(self):
        row = empty()
        row["counts"]["lines"]["records_geometry_error"] = 1
        self.assert_decision(row, False, "lines:geometry")

    def test_count_mismatch(self):
        row = empty()
        row["counts"]["lines"].update(pages=1, records_fetched_in_envelope=1)
        self.assert_decision(row, False, "lines:reconciliation")

    def test_negative_reconciled_counters(self):
        row = empty()
        row["counts"]["lines"].update(pages=1, records_fetched_in_envelope=-1,
                                      records_outside_scope=-1)
        self.assert_decision(row, False, "lines:counter:records_outside_scope")

    def test_every_counter_rejects_non_integer_or_negative(self):
        for layer in LAYERS:
            for key in COUNTS:
                for value in (True, False, -1, 0.0, "0", None):
                    with self.subTest(layer=layer, key=key, value=value):
                        row = empty()
                        row["counts"][layer][key] = value
                        self.assert_decision(row, False, f"{layer}:counter:{key}")

    def test_top_level_partial(self):
        row = empty()
        row["status"] = "partial"
        self.assert_decision(row, False, "status")

    def test_failed(self):
        row = empty()
        row["status"] = "failed"
        self.assert_decision(row, False, "status")

    def test_bad_scope_and_time(self):
        for key, values in (
            ("scope_hash", ("", None, 12)),
            ("checked_at", ("", "2026-12-30", "not-a-date", 123)),
        ):
            for value in values:
                with self.subTest(key=key, value=value):
                    row = empty()
                    row[key] = value
                    self.assert_decision(row, False, key)

    def test_missing_extra_or_wrong_layer(self):
        for key in ("layers", "counts"):
            for mutation in ("missing", "extra", "type"):
                with self.subTest(key=key, mutation=mutation):
                    row = empty()
                    if mutation == "missing":
                        del row[key]["points"]
                    elif mutation == "extra":
                        row[key]["unknown"] = {}
                    else:
                        row[key] = []
                    self.assert_decision(row, False, key)

    def test_missing_counter(self):
        row = empty()
        del row["counts"]["areas"]["pages"]
        self.assert_decision(row, False, "areas:counter:pages")

    def test_feature_count_and_zero_pages(self):
        row = empty()
        row["counts"]["lines"].update(records_fetched_in_envelope=1, records_in_scope=1)
        self.assert_decision(row, False, "lines:feature_count")
        self.assertIn("lines:zero_pages", assess(row))

    def test_invalid_feature_type(self):
        row = empty()
        row["layers"]["lines"]["features"] = [None]
        row["counts"]["lines"].update(pages=1, records_fetched_in_envelope=1,
                                      records_in_scope=1)
        self.assert_decision(row, False, "lines:feature_type")

    def test_non_object_and_wrong_source(self):
        self.assert_decision(None, False, "snapshot_type")
        row = empty()
        row["source_id"] = "other"
        self.assert_decision(row, False, "source")

    def test_invalid_attempt_does_not_replace_baseline_in_model(self):
        previous = empty()
        previous["checked_at"] = "2026-12-29T00:00:00Z"
        original = copy.deepcopy(previous)
        attempt = empty()
        attempt["status"] = "partial"
        chosen = attempt if history_eligible(attempt) else previous
        self.assertEqual(chosen, original)
        self.assertIs(chosen, previous)
        self.assertEqual(previous, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
