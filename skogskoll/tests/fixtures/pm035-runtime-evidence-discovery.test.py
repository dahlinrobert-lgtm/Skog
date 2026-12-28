"""Fabricated receipts only, no private records or network."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import runpy
import unittest

R = runpy.run_path(str(Path(__file__).with_name("pm035-runtime-evidence-discovery.py")))
INDEX = R["INDEX"]


def enc(v):
    return json.dumps(v, separators=(",", ":")).encode()


def ledger():
    return {"schema": "pm035-private-descriptor-ledger-v1", "version": "1.66.1",
            "decision": "HOLD", "canonical_original_match": True, "semantic_replay_consistent": True,
            **{k: False for k in ("source_authenticity_verified", "runtime_qualified",
                "acquisition_authorized", "browser_authorized", "hosting_authorized", "publication_authorized")},
            "oci": {"registry_repository": "mcr.microsoft.com/playwright", "platform": "linux/amd64",
                    "index": {"digest": "sha256:" + "1"*64}, "manifest": {"digest": "sha256:" + "2"*64}},
            "npm": [{"name": n, "version": "1.66.1", "tarball": f"https://registry.npmjs.org/{n}/-/{n}-1.66.1.tgz",
                     "sri": "sha512-" + base64.b64encode(b"f"*64).decode(), "archive_bytes": None,
                     "archive_bytes_verified": False, "dependency_closure_verified": False}
                    for n in R["NAMES"]]}


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


def index(entries):
    return enc({"schemaVersion": 2, "mediaType": INDEX, "manifests": entries})


def descriptor():
    return {"digest": "sha256:"+"3"*64, "size": 42, "mediaType": "synthetic/manifest",
            "artifactType": "synthetic/unreviewed"}


def sample(obj=None):
    raw = enc(ledger() if obj is None else obj)
    entries = [descriptor()]
    out = []
    for req in R["plan"](raw, pin(raw)):
        body = index(entries) if req["method"] == "GET" else b""
        headers = [["Content-Type", INDEX if body else "application/gzip"],
                   ["Content-Length", str(len(body) if body else 1234)]]
        out.append({"request": req, "status": 200, "headers": headers, "body": body})
    return raw, out


def replace_body(obs, body):
    obs["body"] = body
    obs["headers"][1][1] = str(len(body))


class Tests(unittest.TestCase):
    def setUp(self):
        self.raw, self.obs = sample()

    def review(self):
        return R["review"](self.raw, pin(self.raw), self.obs)

    def test_control_and_sanitized(self):
        out = self.review()
        self.assertEqual(out["decision"], "HOLD")
        self.assertEqual(out["referrer_counts"], [1, 1])
        self.assertEqual(out["head_length_hints"], [1234, 1234])
        self.assertFalse(out["archive_sizes_verified"])
        self.assertFalse(out["source_authenticity_verified"])
        self.assertFalse(out["acquisition_authorized"])
        safe = enc(R["sanitized"](out))
        for word in (b"1234", b"sha256", b"https", b"referrer_counts", b"head_length_hints\""):
            self.assertNotIn(word, safe)

    def test_exact_ledger_pin(self):
        with self.assertRaises(ValueError):
            R["plan"](self.raw, "0"*64)

    def test_strict_ledger_json(self):
        for raw in (b'{"version":"1.66.1","version":"1.66.1"}', b'{"a":NaN}', b" "*R["MAX_LEDGER"]+b"{}"):
            with self.subTest(raw_len=len(raw)), self.assertRaises(ValueError):
                R["plan"](raw, pin(raw))

    def test_ledger_scope_and_route(self):
        for field in ("version", "decision", "runtime_qualified"):
            value = ledger()
            value[field] = "changed"
            raw = enc(value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                R["plan"](raw, pin(raw))
        for edit in (lambda x: x["oci"].update(registry_repository="elsewhere"),
                     lambda x: x["oci"]["index"].update(digest="sha256:../x"),
                     lambda x: x["oci"]["manifest"].update(digest=x["oci"]["index"]["digest"]),
                     lambda x: x["npm"][0].update(tarball="https://elsewhere.test/a"),
                     lambda x: x["npm"][0].update(archive_bytes=12),
                     lambda x: x["npm"][0].update(sri="sha512-fake")):
            value = ledger()
            edit(value)
            raw = enc(value)
            with self.assertRaises(ValueError):
                R["plan"](raw, pin(raw))

    def test_missing_repeated_reordered(self):
        original = copy.deepcopy(self.obs)
        for self.obs in (original[:-1], [original[0]]*4, list(reversed(original)), original+[original[0]]):
            with self.assertRaises(ValueError):
                self.review()

    def test_request_mismatch(self):
        for field, value in (("method", "GET"), ("url", "https://elsewhere.test/a"), ("id", "npm-other")):
            self.raw, self.obs = sample()
            self.obs[2]["request"][field] = value
            with self.assertRaises(ValueError):
                self.review()

    def test_non_success_status(self):
        for status in (301, 404, 401, 405, 429, 206, True):
            self.obs[0]["status"] = status
            with self.subTest(status=status), self.assertRaises(ValueError):
                self.review()

    def test_header_denials(self):
        for key, value in (("link", "<next>"), ("location", "https://elsewhere.test"),
                           ("Content-Encoding", "gzip"), ("content-range", "bytes 0-5/10"),
                           ("transfer-encoding", "chunked"), ("CONTENT-LENGTH", "1"),
                           ("bad\nheader", "x"), ("x", "a\r\nb")):
            self.raw, self.obs = sample()
            self.obs[0]["headers"].append([key, value])
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.review()

    def test_referrer_empty_is_not_absence_proof(self):
        replace_body(self.obs[0], index([]))
        self.assertEqual(self.review()["referrer_counts"], [0, 1])
        self.assertFalse(self.review()["source_authenticity_verified"])

    def test_referrer_malformed_duplicate_and_inline(self):
        for body in (b"OK", b'{"mediaType":"a","mediaType":"b"}',
                     index([descriptor(), descriptor()]), index([{**descriptor(), "urls": ["x"]}]),
                     index([{**descriptor(), "data": "eA=="}]), index([{**descriptor(), "size": True}]),
                     index([{**descriptor(), "digest": "bad"}]), index([descriptor()]*33)):
            replace_body(self.obs[0], body)
            with self.subTest(size=len(body)), self.assertRaises(ValueError):
                self.review()

    def test_referrer_length_and_type(self):
        self.obs[0]["headers"][1][1] = "1"
        with self.assertRaises(ValueError):
            self.review()
        self.raw, self.obs = sample()
        self.obs[0]["headers"][0][1] = "text/plain"
        with self.assertRaises(ValueError):
            self.review()

    def test_head_invalid_length(self):
        for val in ("0", "012", "-1", "1, 1", "67108865", "1.5", " 12", "9999999999"):
            self.obs[2]["headers"][1][1] = val
            with self.subTest(length=val), self.assertRaises(ValueError):
                self.review()
        self.obs[2]["headers"].pop()
        with self.assertRaises(ValueError):
            self.review()

    def test_head_never_accepts_body_or_html(self):
        self.obs[2]["body"] = b"x"
        with self.assertRaises(ValueError):
            self.review()
        self.raw, self.obs = sample()
        self.obs[2]["headers"][0][1] = "text/html"
        with self.assertRaises(ValueError):
            self.review()


if __name__ == "__main__":
    unittest.main(verbosity=2)
