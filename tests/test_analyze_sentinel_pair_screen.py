import unittest
from unittest.mock import patch
from scripts.analyze_sentinel_pair_screen import screen

class PairScreenTests(unittest.TestCase):
    def test_strict_dates_grid_and_quality(self):
        def item(day, ident, **kw):
            return dict(item_id=ident, acquired_at=day+"T12:00:00Z",
                        spatial_coverage_status="measured", event_polygon_coverage_percent=100,
                        cloud_cover_percent=20, grid_code="MGRS-34WET") | kw
        items = [item("2025-05-01","a"), item("2025-05-09","b"),
                 item("2025-05-05","anchor"), item("2025-05-09","other",grid_code="MGRS-34WEU"),
                 item("2025-05-01","cloud",cloud_cover_percent=21),
                 item("2025-05-01","partial",event_polygon_coverage_percent=99),
                 item("2025-05-01","missing",grid_code=None)]
        event = dict(provisional_anchor="2025-05-05",search_window={"start":"2025-04-21","end":"2025-06-16"},
                     sentinel={"sentinel-2-l2a":{"items":items}})
        report = dict(source_snapshot_id="20261202T180727Z",events=[event]*5)
        with patch("scripts.analyze_sentinel_pair_screen.analyze_report"):
            result = screen(report)
            self.assertEqual(result["pair_count"],5)
            self.assertEqual(result["events"][0]["before"],1)
            self.assertEqual(result["events"][0]["after"],2)
            with self.assertRaises(ValueError):
                screen(dict(report,source_snapshot_id="wrong"))

if __name__ == "__main__":
    unittest.main()
