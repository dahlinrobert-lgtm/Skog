import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_inventory_contract as m


def row(name="tile.zip", **facts):
    return {"name": name, "facts": facts or {"type": "file", "size": "12"}}


def run(entries, complete=True):
    return m.review_synthetic(json.dumps({"fixture_complete": complete, "entries": entries}).encode())


class InventoryTests(unittest.TestCase):
    def assert_blocked(self, result, reason):
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["network_requests"], 0)
        self.assertEqual(result["source_bytes_downloaded"], 0)
        self.assertTrue(all(result[k] is False for k in m.FLAGS))
        self.assertIsNone(result["synthetic_census"])

    def test_inert_cli(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", m.__file__, "--anything"], capture_output=True)
        self.assertEqual(p.returncode, 2)
        self.assert_blocked(json.loads(p.stdout), "ftps_activation_not_implemented")

    def test_valid_summary_no_names(self):
        r = run([row("private-tile.ZIP",type="file",size="1024",modify="20261219120000"),
                 row("other.TIFF",type="file",size="2048"),
                 row("dir",type="dir")])
        self.assertEqual(r["reason"], "synthetic_inventory_complete")
        self.assertEqual(r["synthetic_census"], {"entries":3,"files":2,"directories":1,
                         "declared_file_bytes":3072,"largest_declared_file_bytes":2048,
                         "entries_with_modify":1,"suffix_counts":{"archive":1,"raster_extension":1,"other":0}})
        self.assertNotIn("private-tile", json.dumps(r))
        self.assertFalse(r["modify_is_acquisition_date"])
        self.assertFalse(r["listing_is_historical_coverage_evidence"])
        self.assertTrue(all(r[k] is False for k in m.FLAGS))

    def test_empty_is_not_coverage(self):
        r=run([])
        self.assertEqual(r["synthetic_census"]["entries"],0)
        self.assertFalse(r["actual_source_presence_verified"])

    def test_incomplete_no_partial(self):
        for v in (False, None, 1, "true"):
            self.assert_blocked(run([row()],v),"fixture_incomplete")

    def test_row_budget(self):
        self.assert_blocked(run([row(str(i)) for i in range(m.MAX_ROWS+1)]),"row_budget")

    def test_fixture_budget(self):
        for v in (b"", b" "* (m.MAX_FIXTURE_BYTES+1), "not bytes"):
            self.assert_blocked(m.review_synthetic(v),"fixture_byte_budget")

    def test_unsafe_names(self):
        for name in ("../tile","a/b","a\\b","C:tile","CON.zip","CON .zip","a.","a ","a\x00b","é",""):
            with self.subTest(name=name):
                self.assert_blocked(run([row(name)]),"unsafe_name")

    def test_duplicate_names(self):
        self.assert_blocked(run([row("Tile.zip"),row("tile.ZIP")]),"duplicate_name")

    def test_unsupported_type_and_facts(self):
        for kind in ("cdir","pdir","OS.unix=slink",False):
            self.assert_blocked(run([row(type=kind)]),"unsupported_type")
        self.assert_blocked(run([row(type="file",size="1",unique="private")]),"unexpected_fact")

    def test_size_validation(self):
        for size in (None,1,True,"-1","+1","01","1e3","١"):
            self.assert_blocked(run([row(type="file",size=size)]),"invalid_size")
        self.assert_blocked(run([row(type="dir",size="1")]),"invalid_size")
        self.assert_blocked(run([row(type="file",size=str(m.MAX_FILE_BYTES+1))]),"byte_budget")
        self.assert_blocked(run([row(str(i),type="file",size=str(m.MAX_FILE_BYTES)) for i in range(17)]),"byte_budget")

    def test_modify_rejects_bad_timestamp(self):
        for value in ("20260230000000","20261219120000Z", "20261219120000.0",1):
            self.assert_blocked(run([row(type="file",size="1",modify=value)]),"invalid_modify")

    def test_bad_json_duplicate_keys_and_last_row(self):
        for raw in (b'{"fixture_complete":true,"fixture_complete":true,"entries":[]}',b'\xff',b'{'):
            self.assert_blocked(m.review_synthetic(raw),"fixture_invalid")
        self.assert_blocked(run([row(),row("../bad")]),"unsafe_name")
