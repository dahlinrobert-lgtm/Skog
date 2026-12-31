"""Fixed HTTP contract and full-size synthetic combined replay; no live I/O."""
import base64
import io
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from scripts.samrad_archive_receipt import canonical, sha
from scripts.samrad_compatibility_audit import git_blob_id, MAX_ARCHIVE_BYTES, MAX_PAYLOAD_BYTES
from scripts.samrad_combined_reader import Pin, _Reader, exact_roster, MAX_RAW_BYTES
from scripts.samrad_combined_transport import StagedTransport, HOST, PORT, SYNTHETIC_TOKEN
from scripts.samrad_combined_candidate import stage_exact
from test_samrad_combined_replay import make_fixture, fixture_builder, builder_identity_fixture, run_fixture

ROOT = Path(__file__).resolve().parents[1] / "docs/snapshot-rehearsals"
FILES = ("samrad-s3d-pins-20261230.json", "samrad-s3d-profile-cohort-20261230.json",
         "samrad-s3d-history-bundle-20261231.json", "samrad-s3d-planned-context-20261231.json")


class Response:
    def __init__(self, body=b"", status=200, headers=None):
        self.body = io.BytesIO(body)
        self.status = status
        self.headers = headers if headers is not None else [("Content-Length", str(len(body)))]
    def getheaders(self): return self.headers
    def read1(self, n): return self.body.read(n)


def envelope(pin, raw):
    return json.dumps({"sha": pin.blob, "size": pin.size, "encoding": "base64",
                       "content": base64.encodebytes(raw).decode()}).encode()


def size_shaped_fixture(build):
    # The retained mirror must equal the rendered tip, so shape the tip itself.
    raw, _, contents, native, retained = make_fixture(build, tip_padding_bytes=3_200_000)
    pins, cohort, bundle, context = map(json.loads, raw)
    def replace(e, target, pad):
        body = contents[e["path"]]
        assert len(body) <= target, (len(body), target)
        body += pad * (target-len(body))
        contents[e["path"]] = body
        e.update(bytes=len(body), blob=git_blob_id(body))
    # Gzip permits trailing zero padding; expanded JSON remains identical.
    # Do not change the tip bytes because its digest is explicitly mirrored.
    extra = MAX_ARCHIVE_BYTES - sum(e["bytes"] for e in pins["archives"])
    for e in pins["archives"][:-1]:
        n = min(extra, 400_000)
        replace(e, e["bytes"]+n, b"\0")
        extra -= n
    # Allocate any remaining padding to a single non-tip archive within 4 MiB.
    if extra:
        e = pins["archives"][0]
        replace(e, e["bytes"]+extra, b"\0")
    manifest = pins["legacy"][1]
    replace(manifest, MAX_PAYLOAD_BYTES-MAX_ARCHIVE_BYTES-pins["legacy"][0]["bytes"], b" ")
    pr = canonical(pins)
    cohort["pins_sha256"] = sha(pr)
    for row, e in zip(cohort["entries"], pins["archives"], strict=True):
        row["entry"] = e
    cr = canonical(cohort)
    bundle.update(pins_sha256=sha(pr), cohort_sha256=sha(cr))
    replace(bundle["bundle"], 661668, b" ")
    br = canonical(bundle)
    context.update(prior_digests=[sha(pr), sha(cr), sha(br)],
                   retained_sha256=sha(contents[bundle["bundle"]["path"]]))
    replace(context["planned"][0], 899056, b" ")
    replace(context["planned"][1], 4410986, b" ")
    xr = canonical(context)
    metadata = (pr, cr, br, xr)
    entries = pins["archives"] + pins["legacy"] + [bundle["bundle"]] + context["planned"]
    roster = tuple(Pin(e["path"], e["blob"], e["bytes"],
                       context["retained_sha256"] if e["path"]==bundle["bundle"]["path"] else None)
                   for e in entries)
    assert sum(p.size for p in roster) == MAX_RAW_BYTES
    return (metadata, tuple(sha(x) for x in metadata), contents, native, retained), roster


class CombinedTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = tuple((ROOT / x).read_bytes() for x in FILES)
        cls.roster = exact_roster(*cls.raw)

    def fake(self, response):
        conn = Mock()
        conn.getresponse.return_value = response
        return Mock(return_value=conn), conn

    def test_exact_pins_denial_and_no_downstream(self):
        for status in (301, 302, 401, 403, 429, 503):
            factory, conn = self.fake(Response(status=status))
            builder = Mock()
            r = stage_exact(*self.raw, synthetic_connection_factory=factory, builder=builder,
                            schema_check=Mock(), canonical_hash=Mock(), usable_case_number=Mock())
            self.assertEqual((r["status"], r["attempted_reads"], r["transport_attempted"]), ("HOLD",1,1))
            self.assertFalse(r["data_read_authorized"])
            builder.assert_not_called()
            self.assertEqual(factory.call_args.args, (HOST, PORT))
            self.assertEqual(factory.call_args.kwargs["timeout"], 8)
            self.assertTrue(factory.call_args.kwargs["context"].check_hostname)
            self.assertEqual(conn.request.call_args.args, ("GET", "/repos/dahlinrobert-lgtm/Skog/git/blobs/"+self.roster[0].blob))
            self.assertEqual(conn.request.call_args.kwargs["headers"]["Authorization"], "Bearer "+SYNTHETIC_TOKEN)
            conn.close.assert_called_once()

    def test_real_metadata_digest_mutations_zero_connections(self):
        for i in range(4):
            raw = list(self.raw); raw[i] += b" "
            factory = Mock()
            r = stage_exact(*raw, synthetic_connection_factory=factory,
                            builder=Mock(), schema_check=Mock(), canonical_hash=Mock(), usable_case_number=Mock())
            self.assertEqual(r["attempted_reads"], 0)
            factory.assert_not_called()

    def test_headers_order_and_terminal_failure(self):
        pin = self.roster[0]
        for headers in ([("Content-Encoding","gzip")], [("Content-Length","1"),("Content-Length","1")],
                        [("Content-Length",str(2*pin.size+8193))],
                        [("Content-Length","1"),("Transfer-Encoding","chunked")],
                        [("Transfer-Encoding","gzip")]):
            factory, conn = self.fake(Response(headers=headers))
            t = StagedTransport(self.roster, synthetic_connection_factory=factory)
            reader = _Reader(self.roster, t.open)
            with self.assertRaises(ValueError): reader.read(pin.entry())
            with self.assertRaises(ValueError): reader.read(pin.entry())
            self.assertEqual(factory.call_count, 1)
            conn.close.assert_called_once()
        factory = Mock()
        t = StagedTransport(self.roster, synthetic_connection_factory=factory)
        with self.assertRaises(ValueError):
            with t.open(self.roster[1].blob): pass
        factory.assert_not_called()

    def test_deadlines_checked_before_request_and_after_response(self):
        factory, conn = self.fake(Response())
        t = StagedTransport(self.roster, synthetic_connection_factory=factory,
                            clock=Mock(side_effect=[0,361,361]))
        with self.assertRaises(ValueError):
            with t.open(self.roster[0].blob): pass
        factory.assert_not_called()
        factory, conn = self.fake(Response())
        t = StagedTransport(self.roster, synthetic_connection_factory=factory,
                            clock=Mock(side_effect=[0,0,0,0,0,16]))
        with self.assertRaises(ValueError):
            with t.open(self.roster[0].blob): pass
        conn.close.assert_called_once()

    def test_full_size_synthetic_composition_through_fake_http(self):
        report = full_size_transport(fixture_builder(), lambda _:True, builder_identity_fixture())
        self.assertEqual(report["status"], "PASS_SYNTHETIC_COMPOSITION_ONLY", report)
        self.assertEqual((report["attempted_reads"],report["native_replayed"],report["legacy_witnesses"]), (50,21,24))
        self.assertTrue(report["ordered_calls_match"])
        self.assertEqual(report["reader"]["status"], "PASS_READER_ONLY")
        self.assertEqual(report["reader"]["verified_raw_bytes"], MAX_RAW_BYTES)
        self.assertFalse(report["transport_failed"])
        self.assertFalse(report["data_read_authorized"])


def full_size_transport(build, schema_check, helpers):
    data, roster = size_shaped_fixture(build)
    by_blob = {p.blob:p for p in roster}
    calls = []
    def factory(host, port, **kwargs):
        conn = Mock()
        def request(method, path, headers):
            p = by_blob[path.rsplit("/",1)[1]]
            calls.append(p.path)
            conn.getresponse.return_value = Response(envelope(p, data[2][p.path]))
        conn.request.side_effect = request
        return conn
    t = StagedTransport(roster, synthetic_connection_factory=factory)
    reader = _Reader(roster, t.open)
    report = run_fixture(data, build, schema_check, helpers, reader.read)
    report.update(reader=reader.summary(), ordered_calls_match=calls==[p.path for p in roster],
                  transport_failed=t.failed, transport_attempted=t.attempted)
    return report


if __name__ == "__main__":
    unittest.main()
