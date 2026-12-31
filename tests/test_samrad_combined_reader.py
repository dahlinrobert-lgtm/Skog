"""Synthetic full-size and failure-path envelope contract; no real blob access."""
import base64
from contextlib import contextmanager
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.samrad_combined_reader import (
    _Reader, exact_roster, stage_reader, MAX_OBJECTS, MAX_RAW_BYTES,
    MAX_HISTORY_BYTES, MAX_ENVELOPE_BYTES, CHUNK,
)
from scripts.samrad_combined_host import synthetic_roster, fake_opener, dependency_status
from scripts.samrad_compatibility_audit import MAX_BLOB

ROOT = Path(__file__).resolve().parents[1] / "docs/snapshot-rehearsals"
FILES = ("samrad-s3d-pins-20261230.json", "samrad-s3d-profile-cohort-20261230.json",
         "samrad-s3d-history-bundle-20261231.json", "samrad-s3d-planned-context-20261231.json")


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = tuple((ROOT / name).read_bytes() for name in FILES)
        cls.real = exact_roster(*cls.raw)
        cls.roster = synthetic_roster(cls.real)

    def test_exact_roster(self):
        self.assertEqual(len(self.real), MAX_OBJECTS)
        self.assertEqual(sum(p.size for p in self.real), MAX_RAW_BYTES)
        self.assertEqual([p.size for p in self.real if p.size > MAX_BLOB], [MAX_HISTORY_BYTES])
        self.assertEqual(self.real[-3].sha256,
                         "930a333529ac846323dca08d94dc0eb8d31e83d315190ffd7ab61a65d6f0b7fd")

    def test_every_digest_rejected_before_opener(self):
        with patch("scripts.samrad_combined_reader._Reader") as construct:
            for i in range(4):
                raw = list(self.raw)
                raw[i] += b" "
                with self.assertRaises(ValueError):
                    stage_reader(*raw, synthetic_opener=lambda _: self.fail("unexpected open"))
            construct.assert_not_called()

    def test_full_size_fake_roster(self):
        r = _Reader(self.roster, fake_opener(self.roster))
        for p in self.roster:
            self.assertEqual(len(r.read(p.entry())), p.size)
        report = r.summary()
        self.assertEqual(report["status"], "PASS_READER_ONLY")
        self.assertEqual(report["verified_raw_bytes"], MAX_RAW_BYTES)
        self.assertLessEqual(report["consumed_envelope_bytes"], MAX_ENVELOPE_BYTES)
        self.assertFalse(report["data_read_authorized"])
        self.assertNotIn("data/", json.dumps(report))
        with self.assertRaises(ValueError):
            r.read(self.roster[-1].entry())
        self.assertEqual(r.summary()["status"], "HOLD")

    def test_wrong_order_changed_pin_duplicate_and_bad_type_poison(self):
        first = self.roster[0].entry()
        for wrong in (self.roster[1].entry(), dict(first, path="foreign"),
                      dict(first, blob="a"*40), dict(first, bytes=True)):
            with self.subTest(wrong=wrong):
                r = _Reader(self.roster, lambda _: self.fail("unexpected open"))
                with self.assertRaises(ValueError):
                    r.read(wrong)
                with self.assertRaises(ValueError):
                    r.read(first)
                self.assertEqual(r.attempted, 0)
        r = _Reader(self.roster, fake_opener(self.roster))
        r.read(first)
        with self.assertRaises(ValueError):
            r.read(first)
        self.assertEqual(r.attempted, 1)

    def failure(self, body=b"", status=200, encoding="identity", stream_factory=io.BytesIO):
        calls = []
        @contextmanager
        def opener(blob):
            calls.append(blob)
            yield status, encoding, stream_factory(body)
        r = _Reader(self.roster, opener)
        with self.assertRaisesRegex(ValueError, "^combined_reader_hold$"):
            r.read(self.roster[0].entry())
        with self.assertRaises(ValueError):
            r.read(self.roster[0].entry())
        self.assertEqual(len(calls), 1)
        self.assertEqual(r.summary()["verified_objects"], 0)
        return r

    def test_http_and_encoding_hold(self):
        for status in (301, 302, 401, 403, 429, 503):
            self.failure(status=status)
        self.failure(encoding="gzip")

    def test_bad_envelope_and_payload_identity_hold(self):
        p = self.roster[0]
        body = {"sha": p.blob, "size": p.size, "encoding": "base64",
                "content": base64.b64encode(b"z" * p.size).decode()}
        for obj in (body, dict(body, sha="a"*40), dict(body, size=True),
                    dict(body, encoding="raw"), dict(body, content="***")):
            self.failure(json.dumps(obj).encode())
        self.failure(b'{"sha":"x","sha":"y"}')
        self.failure(b"not JSON")

    def test_oversize_stops_at_probe_byte(self):
        p = self.roster[0]
        limit = 2*p.size + 8192
        r = self.failure(b"x" * (limit + CHUNK))
        self.assertEqual(r.envelope_bytes, limit + 1)

    def test_stream_overreturn_and_exception_hold(self):
        class Overrun:
            def __init__(self, _): pass
            def read(self, n): return b"x" * (n + 1)
        class Broken:
            def __init__(self, _): pass
            def read(self, n): raise OSError("private response")
        for cls in (Overrun, Broken):
            self.failure(stream_factory=cls)

    def test_runtime_versions_alone_do_not_qualify(self):
        with patch("scripts.samrad_combined_host.version", side_effect=["2.2.0", "3.8.0", "4.26.0"]):
            report = dependency_status()
        self.assertEqual(report["package_versions_matching"], 3)
        self.assertEqual(report["dependency_status"], "HOLD")
        self.assertEqual(report["native_runtime_identity"], "NOT_QUALIFIED")

    def test_old_reader_limit_remains(self):
        from scripts.samrad_compatibility_audit import github_reader
        with self.assertRaises(ValueError):
            github_reader("synthetic-token")(self.real[-1].entry())


if __name__ == "__main__":
    unittest.main()
