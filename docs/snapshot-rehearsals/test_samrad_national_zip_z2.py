import hashlib
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import uuid
import zipfile

import samrad_national_zip_z2 as z


def feed(href=z.ALLOWED_LINK, *, n=None, stamp="2026-12-31T05:00:00Z", extra="", rel="enclosure"):
    size = "" if n is None else f' length="{n}"'
    link = f'<link rel="{rel}" type="application/zip" href="{href}"{size}/>'
    return (f'<feed xmlns="http://www.w3.org/2005/Atom"><updated>{stamp}</updated>'
            f'<entry><updated>{stamp}</updated>{link}{extra}</entry></feed>').encode()


def package():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "fixture.gpkg"
        with sqlite3.connect(path) as conn:
            conn.execute("PRAGMA application_id=1196444487")
            conn.execute("CREATE TABLE gpkg_contents(table_name, data_type, identifier, srs_id, min_x, min_y, max_x, max_y)")
            conn.execute("CREATE TABLE gpkg_geometry_columns(table_name, column_name, geometry_type_name, srs_id)")
            conn.execute("CREATE TABLE gpkg_spatial_ref_sys(srs_id, srs_name, organization, organization_coordsys_id)")
            conn.execute("INSERT INTO gpkg_spatial_ref_sys VALUES(3006,'fixture','EPSG',3006)")
            for i, family in enumerate(("POINT", "LINESTRING", "POLYGON")):
                t = "fixture_" + str(i)
                conn.execute(f"CREATE TABLE {t}(uuid TEXT, geom BLOB)")
                conn.execute(f"INSERT INTO {t} VALUES(?,?)", (str(uuid.UUID(int=i+1)), b"fixture-presence-only"))
                conn.execute("INSERT INTO gpkg_contents VALUES(?,'features',?,3006,0,0,1,1)", (t,t))
                conn.execute("INSERT INTO gpkg_geometry_columns VALUES(?,'geom',?,3006)", (t,family))
        conn.close()
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as out:
            out.write(path, "fixture.gpkg")
        return buffer.getvalue()


class Response(io.BytesIO):
    def __init__(self, data, url, media, status=200, headers=None):
        super().__init__(data)
        self.url = url
        self.status = status
        self.headers = headers if headers is not None else [("Content-Type",media),("Content-Length",str(len(data)))]
        self.reads = []

    def read(self, n=-1):
        self.reads.append(n)
        assert 0 < n <= z.CHUNK
        return super().read(n)


class Rehearsal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zip = package()

    def setUp(self):
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            p = patch(target, side_effect=AssertionError("network forbidden"))
            p.start()
            self.addCleanup(p.stop)

    def simulate(self, meta=None, archive=None):
        meta = meta if meta is not None else Response(feed(n=len(self.zip)),z.FEED,"application/atom+xml")
        archive = archive if archive is not None else Response(self.zip,z.ALLOWED_LINK,"application/zip")
        calls = []
        def fetch(url):
            calls.append(url)
            return [meta,archive][len(calls)-1]
        r = z.rehearse(fetch)
        self.assertFalse(r["production_authorized"])
        self.assertFalse(r["snapshot_written"])
        self.assertFalse(r["national_completeness_proven"])
        self.assertEqual(len(calls),r["attempted_fixture_gets"])
        return r,calls

    def test_exact_feed_to_real_local_inspector(self):
        r,calls = self.simulate()
        self.assertEqual(r["status"],"PASS_SYNTHETIC_ACQUISITION_ONLY",r)
        self.assertEqual(calls,[z.FEED,z.ALLOWED_LINK])
        self.assertEqual(r["zip_sha256"],hashlib.sha256(self.zip).hexdigest())
        self.assertEqual(r["byte_count"],len(self.zip))
        self.assertEqual(r["inventory_status"],"PASS_LOCAL_INVENTORY_ONLY")

    def test_bad_xml_or_ambiguous_stops_before_zip(self):
        for raw in (b"<oops/>", b"<!DOCTYPE feed><feed/>", b"\x00", feed(extra='<link type="application/zip" href="'+z.ALLOWED_LINK+'"/>'),
                    feed(stamp="2026-02-30T00:00:00Z"), feed(stamp="2026-12-31T05:00:00"), feed().replace(b"<entry>",b'<entry xml:base="https://elsewhere.invalid/">'),
                    b"x"*(z.FEED_LIMIT+1)):
            with self.subTest(raw=raw[:90]):
                r,c=self.simulate(meta=Response(raw,z.FEED,"application/atom+xml"))
                self.assertEqual((r["status"],c),("HOLD",[z.FEED]))

    def test_reject_unreviewed_urls(self):
        for href in (z.ALLOWED_LINK.replace("https:","http:"), z.ALLOWED_LINK+"?x=1",z.ALLOWED_LINK+"#x",
                     z.ALLOWED_LINK.replace("geodpags.","evil."), z.ALLOWED_LINK.replace("/data/","/other/"),
                     "/geodataport/data/"+z.NAME,z.ALLOWED_LINK.replace(".se/",".se:443/"),
                     z.ALLOWED_LINK.replace(".se/",".se@evil.invalid/")):
            with self.subTest(href=href):
                r,c=self.simulate(meta=Response(feed(href),z.FEED,"application/xml"))
                self.assertEqual((r["status"],c),("HOLD",[z.FEED]))

    def test_feed_fail_closed(self):
        for status in (301,302,401,403,429,500,304):
            with self.subTest(status=status):
                r,c=self.simulate(meta=Response(feed(),z.FEED,"application/xml",status))
                self.assertEqual((r["status"],c),("HOLD",[z.FEED]))

    def test_zip_fail_closed_before_read(self):
        for status in (302,403,429,206,304):
            with self.subTest(status=status):
                a=Response(self.zip,z.ALLOWED_LINK,"application/zip",status)
                r,c=self.simulate(archive=a)
                self.assertEqual((r["status"],len(c),a.reads),("HOLD",2,[]))

    def test_zip_response_origin_and_length_headers(self):
        for headers,url in (
            ([("Content-Type","application/zip")],z.ALLOWED_LINK),
            ([("Content-Type","application/zip"),("Content-Length","0")],z.ALLOWED_LINK),
            ([("Content-Type","application/zip"),("Content-Length",str(z.ZIP_LIMIT+1))],z.ALLOWED_LINK),
            ([("Content-Type","application/zip"),("Content-Length",str(len(self.zip))),("content-length",str(len(self.zip)))],z.ALLOWED_LINK),
            ([("Content-Type","text/html"),("Content-Length",str(len(self.zip)))],z.ALLOWED_LINK),
            ([("Content-Type","application/zip"),("Content-Length",str(len(self.zip))),("Transfer-Encoding","chunked")],z.ALLOWED_LINK),
            ([("Content-Type","application/zip"),("Content-Length",str(len(self.zip)))],z.FEED)):
            with self.subTest(headers=headers,url=url):
                a=Response(self.zip,url,"application/zip",headers=headers)
                r,c=self.simulate(archive=a)
                self.assertEqual((r["status"],len(c),a.reads),("HOLD",2,[]))

    def test_truncation_overrun_and_mismatched_metadata(self):
        for n in (len(self.zip)-1,len(self.zip)+1):
            with self.subTest(n=n):
                a=Response(self.zip,z.ALLOWED_LINK,"application/zip",headers=[("Content-Type","application/zip"),("Content-Length",str(n))])
                r,c=self.simulate(meta=Response(feed(n=n),z.FEED,"application/xml"),archive=a)
                self.assertEqual((r["status"],len(c)),("HOLD",2))
                self.assertTrue(a.reads)
        r,c=self.simulate(meta=Response(feed(n=len(self.zip)+1),z.FEED,"application/xml"))
        self.assertEqual((r["status"],r["reason"],len(c)),("HOLD","feed_length_mismatch",2))

    def test_corrupt_zip_rejected(self):
        body=b"not a zip"
        r,c=self.simulate(meta=Response(feed(n=len(body)),z.FEED,"application/xml"),
                          archive=Response(body,z.ALLOWED_LINK,"application/zip"))
        self.assertEqual((r["status"],len(c)),("HOLD",2))

    def test_transport_failure_is_sanitized_and_never_retried(self):
        calls=[]
        def fetch(url):
            calls.append(url)
            raise OSError("private secret")
        r=z.rehearse(fetch)
        self.assertEqual((r["status"],r["reason"],calls),("HOLD","transport_or_inventory_hold",[z.FEED]))
        self.assertNotIn("private secret",str(r))

    def test_untrusted_hold_message_is_sanitized(self):
        def fetch(_):
            raise z.Hold("private secret")
        r = z.rehearse(fetch)
        self.assertEqual(r["reason"], "transport_or_inventory_hold")
        self.assertNotIn("private secret", str(r))

    def test_same_timestamp_still_inspects(self):
        a,c=self.simulate()
        b,d=self.simulate()
        self.assertEqual(a["entry_updated"],b["entry_updated"])
        self.assertEqual((len(c),len(d)),(2,2))
        self.assertEqual(a["status"],b["status"])


if __name__ == "__main__":
    unittest.main()
