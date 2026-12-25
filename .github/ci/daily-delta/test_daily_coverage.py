import copy
import datetime as dt
import unittest
from daily_coverage import audit, parse_tree

R, S = "1"*40, "2"*40

def tree(ref, paths):
    return {"sha": ref, "truncated": False, "tree": [
        {"path": path, "type": "blob", "mode": "100644", "sha": "a"*40, "size": 1}
        for path in paths]}

class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.r = tree(R, ["data/snapshots/20261024T220000Z.json",
                          "data/snapshots/20261025T220000Z.json",
                          "data/snapshots/20261027T220000Z.json",
                          "data/snapshots/completed_20261024T220000Z.geojson.gz",
                          "data/snapshots/completed_20261027T220000Z.geojson.gz"])
        self.s = tree(S, ["data/samrad_snapshots/samrad_20261024T220000Z.json.gz",
                          "data/samrad_snapshots/samrad_20261027T220000Z.json.gz",
                          "data/samrad_snapshots/samrad_20261028T230000Z.json.gz"])

    def test_timezone_dst_cutoff_and_joint_coverage(self):
        a = audit(self.r, self.s, R, S, dt.date(2026,10,28))
        p, c, s = (a["sources"][k] for k in ("planned", "completed", "samrad"))
        self.assertEqual(p["first_local_day"], "2026-10-25")
        self.assertEqual(p["observed_local_days"], 2)  # two stamps on Oct 25
        self.assertEqual(p["internal_unobserved_days"], ["2026-10-26"])
        self.assertEqual(p["trailing_unobserved_days"], ["2026-10-28"])
        self.assertEqual(c["observed_local_days"], 2)
        self.assertEqual(s["excluded_later_paths"], 1)
        self.assertEqual(a["common_window"]["all_three_observed_days"], 2)
        self.assertTrue(p["date_evidence_only"])

    def test_wrong_ref_and_truncated(self):
        for changed in (dict(self.r, sha=S), dict(self.r, truncated=True)):
            with self.assertRaises(ValueError):
                parse_tree(changed, "regional", R)

    def test_unknown_path_duplicate_symlink_and_invalid_size(self):
        for update in ({"path": "data/snapshots/unexpected.json"},
                       {"path": self.r["tree"][1]["path"]},
                       {"mode": "120000"}, {"size": True}, {"sha":"z"*40}):
            x = copy.deepcopy(self.r)
            x["tree"][0].update(update)
            with self.subTest(update=update), self.assertRaises(ValueError):
                parse_tree(x, "regional", R)

    def test_invalid_calendar_timestamp(self):
        x = copy.deepcopy(self.r)
        x["tree"][0]["path"] = "data/snapshots/20260230T220000Z.json"
        with self.assertRaises(ValueError):
            parse_tree(x, "regional", R)

    def test_empty_missing_kind_and_pre_history_cutoff(self):
        with self.assertRaises(ValueError):
            parse_tree(tree(R, ["data/snapshots/20261024T220000Z.json"]), "regional", R)
        with self.assertRaises(ValueError):
            audit(self.r, self.s, R, S, dt.date(2026,10,24))

if __name__ == "__main__":
    unittest.main()
