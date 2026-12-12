import unittest
from datetime import date
from scripts.sentinel_window_plan import plan_windows

class WindowTests(unittest.TestCase):
    def test_frozen_anchors(self):
        anchors = ["2025-05-05","2024-03-18","2026-10-26","2025-06-04","2026-10-21"]
        rows = [plan_windows(date.fromisoformat(a), date(2026,12,12)) for a in anchors]
        self.assertEqual([sum(r["status"]=="eligible" for r in group) for group in rows], [12,12,3,12,3])
    def test_current_day_not_complete(self):
        rows = plan_windows(date(2026,1,1), date(2026,2,12))
        self.assertTrue(all(r["status"]=="not_mature" for r in rows))
    def test_bounds(self):
        row = plan_windows(date(2025,5,5),date(2026,12,12))[-1]
        self.assertEqual(row["start"],"2025-03-06")
        self.assertEqual(row["end"],"2026-04-30")
