"""Offline D1.1 delta storage fixture tests."""
import copy
import json
import unittest

from scripts.diary_delta_storage_rehearsal import (
    COUNTIES, QUERIES, canonical, classify, digest, fixture, fold, pack, restore,
)


class DiaryDelta(unittest.TestCase):
    def setUp(self):
        self.runs = fixture(24)
        self.pins = [digest(r) for r in self.runs]

    def test_exact_observation_and_materialization_parity(self):
        recovered = restore(json.loads(canonical(pack(self.runs))), self.pins)
        self.assertEqual([canonical(r) for r in recovered],
                         [canonical(r) for r in self.runs])
        self.assertEqual(fold(recovered), fold(self.runs))

    def test_twenty_attempts_and_missing_date(self):
        state, events, receipts, revision = fold(self.runs)
        self.assertEqual(len(receipts), 20)
        self.assertEqual(revision, 18)
        self.assertNotIn("2026-01-08", [r[1][:10] for r in receipts])
        self.assertEqual([r[0] for r in receipts if r[2] == "QUARANTINE"],
                         ["synthetic-run-06", "synthetic-run-12"])
        self.assertEqual(len(state), 25)

    def test_baseline_and_later_new_not_conflated(self):
        _, events, _, _ = fold(self.runs)
        self.assertEqual(sum(e[2] == "first_seen" and e[3] for e in events), 24)
        self.assertEqual(sum(e[2] == "first_seen" and not e[3] for e in events), 1)
        self.assertFalse(any(e[2] == "changed" and e[3] for e in events))

    def test_duplicate_query_membership_and_count(self):
        state, _, _, _ = fold(self.runs[:1])
        self.assertEqual(state[COUNTIES[0], "SYN-0000"]["queries"], list(QUERIES))
        self.assertEqual(state[COUNTIES[0], "SYN-0000"]["count"], 1)
        self.assertIn((COUNTIES[1], "SYN-0000"), state)

    def test_absence_and_reappearance(self):
        key = COUNTIES[0], "SYN-0002"
        before = fold(self.runs[:4])[0][key]
        absent = fold(self.runs[:7])[0][key]
        after = fold(self.runs[:8])[0][key]
        self.assertEqual(before, absent)
        self.assertEqual(after["count"], before["count"] + 1)
        self.assertEqual(after["first_seen"], before["first_seen"])

    def test_quarantine_does_not_change_materialization(self):
        for index in (6, 12):
            with self.subTest(index=index):
                before, after = fold(self.runs[:index]), fold(self.runs[:index+1])
                self.assertEqual(before[:2], after[:2])
                self.assertEqual(before[3], after[3])
                self.assertEqual(len(before[2])+1, len(after[2]))
                self.assertEqual(after[2][-1][2], "QUARANTINE")

    def test_non_title_change(self):
        state, events, _, _ = fold(self.runs[:6])
        key = COUNTIES[1], "SYN-0000"
        self.assertEqual(state[key]["value"]["municipality"], "synthetic-corrected")
        self.assertTrue(any(e[:3] == ("synthetic-run-05", key, "changed")
                            for e in events))

    def test_reverted_value_reuses_version_but_is_change(self):
        archive = pack(self.runs)
        def pin(index):
            return next(ref[0] for ref in archive["attempts"][index]["refs"]
                        if archive["versions"][ref[0]][:2] == [COUNTIES[0], "SYN-0000"])
        self.assertEqual(pin(3), pin(15))
        self.assertNotEqual(pin(10), pin(15))
        self.assertTrue(any(e[:3] == ("synthetic-run-15", (COUNTIES[0], "SYN-0000"), "changed")
                            for e in fold(self.runs)[1]))

    def test_exact_retry_and_conflict(self):
        self.assertEqual(pack(self.runs + [self.runs[6]]), pack(self.runs))
        modified = copy.deepcopy(self.runs[6])
        modified["receipt"]["request_ok"] = False
        with self.assertRaises(ValueError):
            pack(self.runs + [modified])

    def test_new_stale_attempt_rejected(self):
        stale = copy.deepcopy(self.runs[0])
        stale["receipt"]["run_id"] = "synthetic-late-arriving"
        with self.assertRaises(ValueError):
            pack(self.runs + [stale])

    def test_conflicting_projection_and_duplicate_slot_quarantine(self):
        a = copy.deepcopy(self.runs[0])
        row = next(r for r in a["rows"] if r["county"] == COUNTIES[0]
                   and r["case"] == "SYN-0000" and r["query"] == QUERIES[1])
        row["projection"]["title"] = "synthetic conflict"
        self.assertEqual(classify(a), "QUARANTINE")
        b = copy.deepcopy(self.runs[0])
        b["rows"].append(b["rows"][0])
        self.assertEqual(classify(b), "QUARANTINE")

    def test_restore_refuses_tampering(self):
        archive = pack(self.runs)
        mutations = (
            lambda a: a["versions"].pop(next(iter(a["versions"]))),
            lambda a: next(iter(a["versions"].values()))[2].update(title="synthetic altered"),
            lambda a: a["attempts"][0]["refs"].pop(),
            lambda a: a["attempts"][0]["receipt"].update(stamp="2026-01-02T00:00:00Z"),
            lambda a: a["attempts"][6].update(disposition="COMPLETE"),
            lambda a: a["attempts"].pop(),
            lambda a: a["versions"].update({"0"*64: ["a", "b", {}]}),
        )
        labels = ("missing_version", "altered_title", "missing_ref", "receipt_stamp",
                  "false_complete", "missing_attempt", "extra_version")
        for label, mutation in zip(labels, mutations, strict=True):
            altered = copy.deepcopy(archive)
            mutation(altered)
            with self.subTest(case=label), self.assertRaises(ValueError):
                restore(altered, self.pins)

    def test_anchor_rejects_repacked_altered_observation(self):
        altered = copy.deepcopy(self.runs)
        altered[0]["rows"][0]["projection"]["title"] = "synthetic forged"
        with self.assertRaises(ValueError):
            restore(pack(altered), self.pins)

    def test_dedup_without_erasing_membership(self):
        archive = pack(self.runs)
        self.assertLess(len(archive["versions"]), sum(len(r["rows"]) for r in self.runs))
        self.assertEqual(sum(len(a["refs"]) for a in archive["attempts"]),
                         sum(len(r["rows"]) for r in self.runs))


if __name__ == "__main__":
    unittest.main()
