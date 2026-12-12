import unittest
from datetime import date
from unittest.mock import patch
from scripts.sentinel_v2_pagination import collect, STAC_SEARCH, check_scope
from scripts.probe_sentinel_extended_windows import query, _get_url

DAY = date(2024,1,1)
GEOM = {"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}
BASE = _get_url(query(GEOM, DAY, DAY))
def page(identifier, links=None, timestamp="2024-01-01T00:00:00Z"):
    return {"type":"FeatureCollection","features":[{"id":identifier,"collection":"sentinel-2-l2a",
            "geometry":GEOM,"properties":{"datetime":timestamp}}],"links":links or []}

class TestPagination(unittest.TestCase):
    def collect(self, pages, method="POST"):
        with patch("scripts.sentinel_v2_pagination.fetch_page",side_effect=pages) as fetch:
            result=collect(None,method,GEOM,DAY,{"count":0})
            return result,fetch.call_count
    def test_two_pages(self):
        pages=[page("a",[{"rel":"next","href":BASE+"&page=2"}]),page("b")]
        for method in ("GET","POST"):
            self.assertEqual(self.collect(pages,method),(pages,2))
    def test_cycle(self):
        link={"rel":"next","href":BASE+"&page=2"}
        with self.assertRaises(ValueError):
            self.collect([page("a",[link]),page("b",[link])])
    def test_off_endpoint(self):
        with self.assertRaises(ValueError):
            self.collect([page("a",[{"rel":"next","href":"https://example.com/search"}])])
    def test_missing_post_body(self):
        with self.assertRaises(ValueError):
            self.collect([page("a",[{"rel":"next","href":STAC_SEARCH,"method":"POST"}])])
    def test_outside_day(self):
        with self.assertRaises(ValueError):
            self.collect([page("a",timestamp="2024-01-02T00:00:00Z")])
    def test_cap(self):
        pages=[page(str(i),[{"rel":"next","href":BASE+"&page="+str(i+2)}]) for i in range(10)]
        with self.assertRaises(ValueError):
            self.collect(pages)
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.collect([page("a",[{"rel":"next","href":BASE+"&page=2"}]),page("a")])

    def test_scope_changed(self):
        body=query(GEOM,DAY,DAY)
        for url in (STAC_SEARCH+"?page=2", BASE+"&collections=other", BASE+"&filter=anything"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    check_scope("GET",url,None,body)
        changed=dict(body,datetime="2025-01-01")
        with self.assertRaises(ValueError):
            check_scope("POST",STAC_SEARCH,changed,body)
    def test_post_scope_preserved(self):
        body=query(GEOM,DAY,DAY)
        check_scope("POST",STAC_SEARCH,dict(body,page=2),body)
