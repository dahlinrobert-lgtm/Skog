"""Small synthetic archives and mocked transport; no service or credentials."""
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import zipfile

from scripts import topografi50_national_mark_acquisition as mark
from scripts import topografi50_geotorget_metadata_probe as probe

ORDER = "synthetic-order"
USER = "synthetic-user"
PASSWORD = "synthetic-password"
PATH = mark.PATH_PREFIX + "Synthetic%2Btoken="
STAMP = "synthetic-timestamp"


def make_archive(name="mark.gpkg", data=b"synthetic-not-a-database"):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr(name, data)
    return stream.getvalue()


def order():
    return {"objektidentitet": ORDER, "produktnamn": probe.PRODUCT,
            "produktTyp": "NEDLADDNING", "status": "AKTIV", "abonnemang": True,
            "produktinformation": {"srs": "3006", "uttagsparametrar": {"unknown": "synthetic"}}}


def delivery(identity="synthetic-delivery"):
    return {"objektidentitet": identity, "status": "LYCKAD", "typ": "BAS",
            "skapad": STAMP, "uppdaterad": STAMP,
            "metadata": {"size": mark.EXPECTED_DELIVERY_BYTES}}


def listing(size, path=PATH, updated=STAMP):
    return [{"path": path, "title": mark.TARGET, "type": "application/octet-stream",
             "length": size, "updated": updated}] + [
        {"path": "https://not-followed.invalid/token", "title": "other_" + str(i),
         "type": "application/octet-stream", "length": 1} for i in range(mark.EXPECTED_ROOT_FILES-1)]


def replies(size):
    return [order(), delivery(), listing(size), delivery(), delivery(), listing(size), delivery()]


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.body = make_archive()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.size = patch.object(mark, "EXPECTED_BYTES", len(self.body))
        self.size.start()
        self.addCleanup(self.size.stop)

    def simulate(self, answers, *, fail_asset=False, free=True):
        def download(oid, path, auth, output):
            self.assertEqual((oid, path), (ORDER, PATH))
            output.write_bytes(self.body)
            if fail_asset:
                raise mark.Error("asset_truncated")
            return hashlib.sha256(self.body).hexdigest()
        with patch.object(probe, "_get_json", side_effect=answers) as get, \
                patch.object(mark, "_stream_asset", side_effect=download) as stream, \
                patch.object(mark, "_free", return_value=8*1024**3,
                             side_effect=None if free else mark.Error("insufficient_temporary_disk")):
            try:
                result = mark.acquire(ORDER, USER, PASSWORD, self.root,
                                      confirmed=True, budget_confirmed=True)
            finally:
                self.assertEqual(list(self.root.iterdir()), [])
                self.get_calls = get.call_args_list
                self.asset_calls = stream.call_count
            return result

    def test_exact_single_asset_and_seven_metadata_calls_cleanup(self):
        out = self.simulate(replies(len(self.body)))
        self.assertEqual(self.asset_calls, 1)
        self.assertEqual([x.args[1] for x in self.get_calls],
                         [probe.SUFFIXES[i] for i in (0, 1, 2, 1, 1, 2, 1)])
        self.assertEqual(out["metadata_get_count"], 7)
        self.assertEqual(out["sha256"], hashlib.sha256(self.body).hexdigest())
        self.assertEqual(out["gpkg_filename_candidates"], 1)
        self.assertEqual(out["preflight_free_bytes"], 8*1024**3)
        self.assertEqual(out["post_download_free_bytes"], 8*1024**3)
        self.assertTrue(out["temporary_cleanup_complete"])
        for flag in ("same_delivery_pinned", "zip_crc_verified", "extracted",
                     "geopackage_contents_verified", "county_pilot_verified"):
            self.assertFalse(out[flag])
        for private in (ORDER, USER, PASSWORD, STAMP, PATH, "mark.gpkg"):
            self.assertNotIn(private, json.dumps(out))

    def test_confirmation_and_disk_before_any_network(self):
        with patch.object(probe, "_get_json") as get, patch.object(mark, "_stream_asset") as asset:
            for c, b in ((False, True), (True, False), (1, True)):
                with self.assertRaisesRegex(mark.Error, "^confirmation_required$"):
                    mark.acquire(ORDER, USER, PASSWORD, self.root, confirmed=c, budget_confirmed=b)
            get.assert_not_called()
            asset.assert_not_called()
        with self.assertRaisesRegex(mark.Error, "^insufficient_temporary_disk$"):
            self.simulate([], free=False)
        self.assertEqual(self.get_calls, [])
        self.assertEqual(self.asset_calls, 0)
        with patch.object(mark.shutil, "disk_usage", return_value=MagicMock(free=0)):
            with self.assertRaisesRegex(mark.Error, "^insufficient_temporary_disk$"):
                mark._free(self.root, 1)

    def test_scope_and_path_changes_stop_before_asset(self):
        cases = []
        a = replies(len(self.body)); a[0]["status"] = "AVSLUTAD"; cases.append(a)
        a = replies(len(self.body)); a[1]["metadata"]["size"] += 1; cases.append(a)
        a = replies(len(self.body)); a[2][0]["length"] += 1; cases.append(a)
        a = replies(len(self.body)); a[2][0]["path"] = "https://evil.invalid"; cases.append(a)
        a = replies(len(self.body)); a[3] = delivery("changed"); cases.append(a)
        for a in cases:
            with self.subTest(a=a[0]["status"]), self.assertRaises(mark.Error):
                self.simulate(a)
            self.assertEqual(self.asset_calls, 0)

    def test_post_asset_changed_delivery_or_listing_denied_cleanup(self):
        for index in (4, 5, 6):
            a = replies(len(self.body))
            a[index] = listing(len(self.body), updated="changed") if index == 5 else delivery("changed")
            with self.subTest(index=index), self.assertRaises(mark.Error):
                self.simulate(a)
            self.assertEqual(self.asset_calls, 1)

    def test_partial_download_cleanup(self):
        with self.assertRaisesRegex(mark.Error, "^asset_truncated$"):
            self.simulate(replies(len(self.body)), fail_asset=True)
        self.assertEqual(self.asset_calls, 1)
        self.assertEqual(len(self.get_calls), 4)

    def test_local_digest_mismatch_and_size(self):
        path = self.root / "sample"
        path.write_bytes(self.body)
        with self.assertRaisesRegex(mark.Error, "^local_digest_mismatch$"):
            mark._verify_file(path, "0"*64)
        path.write_bytes(b"short")
        with self.assertRaisesRegex(mark.Error, "^local_size_mismatch$"):
            mark._verify_file(path, "0"*64)

    def test_opaque_path_allowlist(self):
        self.assertEqual(mark._asset_path(PATH), PATH)
        for path in (PATH + "&more=x", PATH + "#fragment", PATH + "\r\n",
                     PATH + "%zz", PATH + " ", mark.PATH_PREFIX, PATH.replace(mark.TARGET, "other.zip"),
                     "//example.invalid" + PATH, PATH.replace("/root/", "/root/../")):
            with self.subTest(path=path), self.assertRaisesRegex(mark.Error, "^asset_path_denied$"):
                mark._asset_path(path)


class TransportTests(unittest.TestCase):
    def call(self, body=b"1234", *, status=200, headers=None, expected=4):
        response = MagicMock(status=status)
        h = {"Content-Type": "application/octet-stream", "Content-Length": str(expected), **(headers or {})}
        response.getheader.side_effect = lambda name, default=None: h.get(name, default)
        response.read1.side_effect = io.BytesIO(body).read
        connection = MagicMock()
        connection.getresponse.return_value = response
        self.response = response
        self.connection = connection
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(mark, "EXPECTED_BYTES", expected), \
                patch.object(mark, "_free"), \
                patch.object(mark.http.client, "HTTPSConnection", return_value=connection) as create:
            path = Path(temp) / "fixture"
            digest = mark._stream_asset(ORDER, PATH, "Basic synthetic", path)
            create.assert_called_once()
            self.assertEqual(create.call_args.args, (probe.HOST, 443))
            self.assertEqual(path.read_bytes(), body)
            return digest

    def test_stream_and_hash_fixed_endpoint(self):
        self.assertEqual(self.call(), hashlib.sha256(b"1234").hexdigest())
        self.assertEqual(self.connection.request.call_args.args, ("GET", probe.BASE + ORDER + PATH))
        self.assertEqual(self.connection.request.call_args.kwargs["headers"]["Authorization"], "Basic synthetic")
        self.connection.close.assert_called_once()

    def test_deny_redirect_error_framing_binary_mismatch_before_body(self):
        for kwargs in ({"status": 302}, {"status": 403}, {"status": 206},
                       {"headers": {"Content-Length": "5"}}, {"headers": {"Content-Length": None}},
                       {"headers": {"Content-Encoding": "gzip"}}, {"headers": {"Transfer-Encoding": "chunked"}},
                       {"headers": {"Content-Range": "bytes 0-3/4"}}, {"headers": {"Content-Type": "text/html"}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(mark.Error):
                self.call(**kwargs)
            self.response.read1.assert_not_called()
            self.connection.close.assert_called_once()

    def test_truncated_and_oversized_body(self):
        for body, reason in ((b"123", "asset_truncated"), (b"12345", "asset_size_exceeded")):
            with self.subTest(body=body), self.assertRaisesRegex(mark.Error, "^"+reason+"$"):
                self.call(body=body)
            self.connection.close.assert_called_once()

    def test_deadline_before_body(self):
        with patch.object(mark.time, "monotonic", side_effect=[0, mark.ASSET_SECONDS+1]):
            with self.assertRaisesRegex(mark.Error, "^asset_timeout$"):
                self.call()
        self.response.read1.assert_not_called()


class ZipTests(unittest.TestCase):
    def inventory(self, body):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.zip"
            path.write_bytes(body)
            return mark._zip_inventory(path)

    def test_central_directory_only(self):
        report = self.inventory(make_archive())
        self.assertEqual(report["zip_central_members"], 1)
        self.assertEqual(report["gpkg_filename_candidates"], 1)
        self.assertFalse(report["zip_crc_verified"])

    def test_zip64_trailer(self):
        body = make_archive()
        end = len(body)-22
        _, _, _, _, n, size, offset, _ = struct.unpack_from("<4s4H2IH", body, end)
        record = struct.pack("<4sQ2H2I4Q", b"PK\x06\x06", 44, 45, 45, 0, 0, n, n, size, offset)
        locator = struct.pack("<4sIQI", b"PK\x06\x07", 0, end, 1)
        eocd = struct.pack("<4s4H2IH", b"PK\x05\x06", 0, 0, 0xffff, 0xffff, 0xffffffff, 0xffffffff, 0)
        self.assertEqual(self.inventory(body[:end] + record + locator + eocd)["zip_central_members"], 1)

    def test_bad_trailer_and_member_names_and_no_candidate(self):
        for body in (b"not-zip", make_archive()[:-1], make_archive("../mark.gpkg"),
                     make_archive("/mark.gpkg"), make_archive("mark.txt")):
            with self.subTest(body=body[:10]), self.assertRaises(mark.Error):
                self.inventory(body)

    def test_central_and_expansion_budgets(self):
        for constant, limit in (("MAX_CENTRAL_BYTES", 1), ("MAX_MEMBERS", 0), ("MAX_DECLARED_EXPANSION", 1)):
            with patch.object(mark, constant, limit), self.assertRaises(mark.Error):
                self.inventory(make_archive())

    def test_no_decompression_or_extraction(self):
        body = make_archive()
        with patch.object(zipfile.ZipFile, "open") as op, patch.object(zipfile.ZipFile, "extractall") as extract:
            self.inventory(body)
            op.assert_not_called()
            extract.assert_not_called()


if __name__ == "__main__":
    unittest.main()
