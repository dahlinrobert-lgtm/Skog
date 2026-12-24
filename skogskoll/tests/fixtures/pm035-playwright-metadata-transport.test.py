"""Offline-only. Fake HTTP and actual spawn of inert synthetic workers."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch, Mock

SPEC = importlib.util.spec_from_file_location("transport", Path(__file__).with_name(
    "pm035-playwright-metadata-transport.py"))
T = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(T)
G = T.gate()


def encode(x):
    return json.dumps(x, separators=(",", ":")).encode()


def inert_success(directory, sender):
    sender.send({"decision": "SYNTHETIC_SUCCESS"})
    sender.close()


def inert_timeout(directory, sender):
    time.sleep(20)


class Response:
    def __init__(self, raw, headers=None, status=200):
        self.raw, self.status = raw, status
        self.headers = headers if headers is not None else [("Content-Type", "application/json"),
                      ("Content-Length", str(len(raw)))]
        self.reads = []

    def getheaders(self):
        return self.headers

    def read(self, n):
        self.reads.append(n)
        return self.raw[:n]


class TransportTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = {"schemaVersion": 2, "mediaType": T.MANIFEST_TYPES[0],
                         "config": {"mediaType": "application/vnd.oci.image.config.v1+json",
                                    "digest": "sha256:" + "1"*64, "size": 1},
                         "layers": [{"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
                                     "digest": "sha256:" + "2"*64, "size": 2}]}
        self.index = {"schemaVersion": 2, "mediaType": T.INDEX_TYPES[0],
                      "manifests": [{"platform": {"os": "linux", "architecture": "amd64"},
                                     "mediaType": T.MANIFEST_TYPES[0]}]}
        self.index["manifests"][0].update(digest=G.digest(encode(self.manifest)), size=len(encode(self.manifest)))
        self.names = [("mcr.microsoft.com", T.TAG, T.INDEX_TYPES),
                      ("mcr.microsoft.com", T.PREFIX+G.digest(encode(self.manifest)), T.MANIFEST_TYPES),
                      ("registry.npmjs.org", "/playwright/"+T.VERSION, T.JSON_TYPES),
                      ("registry.npmjs.org", "/playwright-core/"+T.VERSION, T.JSON_TYPES),
                      ("api.github.com", T.RELEASE, T.JSON_TYPES)]
        self.pkg = lambda name: {"name": name, "version": T.VERSION,
                  "dist": {"tarball": f"https://registry.npmjs.org/{name}/-/{name}-{T.VERSION}.tgz",
                           "integrity": "sha512-"+base64.b64encode(bytes(64)).decode()},
                  "dependencies": {"playwright-core": T.VERSION} if name == "playwright" else {}}
        self.release = {"tag_name": "v"+T.VERSION, "draft": False, "prerelease": False,
                        "html_url": f"https://github.com/microsoft/playwright/releases/tag/v{T.VERSION}"}
        self.calls = []

    def fake(self, host, path, kinds):
        request = (host, path, kinds)
        self.calls.append(request)
        index = len(self.calls)-1
        self.assertEqual(request, self.names[index])
        raw = encode([self.index, self.manifest, self.pkg("playwright"),
                      self.pkg("playwright-core"), self.release][index])
        return raw, G.digest(raw) if index < 2 else None

    def test_exact_five_and_no_authorization(self):
        result = T.collect(self.root, self.fake, G)
        self.assertEqual(self.calls, self.names)
        self.assertEqual(result["decision"], "CONSISTENT_METADATA_ONLY")
        self.assertFalse(result["browser_authorized"])
        self.assertFalse(result["acquisition_authorized"])

    def test_wrong_platform_stops_after_first(self):
        self.index["manifests"][0]["platform"]["architecture"] = "arm64"
        with self.assertRaises(ValueError):
            T.collect(self.root, self.fake, G)
        self.assertEqual(self.calls, self.names[:1])

    def test_manifest_digest_stops_after_second(self):
        self.manifest["layers"][0]["size"] = 3
        with self.assertRaises(ValueError):
            T.collect(self.root, self.fake, G)
        self.assertEqual(self.calls, self.names[:2])

    def test_wrong_package_stops_after_third(self):
        old = self.pkg
        self.pkg = lambda n: dict(old(n), version="0")
        with self.assertRaises(ValueError):
            T.collect(self.root, self.fake, G)
        self.assertEqual(self.calls, self.names[:3])

    def test_route_allowlist(self):
        self.assertTrue(all(T.route(*x) for x in self.names))
        for host, path, kinds in [
            ("mcr.microsoft.com", "/v2/playwright/blobs/sha256:"+"a"*64, T.MANIFEST_TYPES),
            ("registry.npmjs.org", "/playwright/-/playwright-1.66.0.tgz", T.JSON_TYPES),
            ("api.github.com", T.RELEASE+"?other=1", T.JSON_TYPES),
            ("wrong.example", T.TAG, T.INDEX_TYPES)]:
            self.assertFalse(T.route(host, path, kinds))

    def test_redirect_not_read(self):
        r = Response(b"{}", status=302)
        with self.assertRaises(ValueError):
            T.read_response(r, T.JSON_TYPES)
        self.assertEqual(r.reads, [])

    def test_large_declared_not_read(self):
        r = Response(b"{}", [("Content-Type","application/json"),("Content-Length",str(T.MAX_BYTES+1))])
        with self.assertRaises(ValueError):
            T.read_response(r, T.JSON_TYPES)
        self.assertEqual(r.reads, [])

    def test_unframed_limit_no_extra_read(self):
        r = Response(b"x"*T.MAX_BYTES, [("Content-Type","application/json")])
        with self.assertRaises(ValueError):
            T.read_response(r, T.JSON_TYPES)
        self.assertEqual(r.reads, [T.MAX_BYTES])

    def test_framed_exact_size(self):
        r = Response(b"x"*T.MAX_BYTES)
        raw, _ = T.read_response(r, T.JSON_TYPES)
        self.assertEqual(len(raw), T.MAX_BYTES)

    def test_chunked_and_length_rejected(self):
        r = Response(b"{}", [("Content-Type","application/json"),("Content-Length","2"),
                             ("Transfer-Encoding","chunked")])
        with self.assertRaises(ValueError):
            T.read_response(r, T.JSON_TYPES)
        self.assertEqual(r.reads, [])

    def test_duplicate_digest_rejected(self):
        raw = b"{}"
        r = Response(raw, [("Content-Type",T.INDEX_TYPES[0]),("Content-Length","2"),
                           ("Docker-Content-Digest",G.digest(raw)),("Docker-Content-Digest",G.digest(raw))])
        with self.assertRaises(ValueError):
            T.read_response(r, T.INDEX_TYPES, True)

    def test_encoding_rejected(self):
        r = Response(b"{}", [("Content-Type","application/json"),("Content-Encoding","gzip")])
        with self.assertRaises(ValueError):
            T.read_response(r, T.JSON_TYPES)
        self.assertEqual(r.reads, [])

    def test_truncated_rejected(self):
        r = Response(b"{}", [("Content-Type","application/json"),("Content-Length","3")])
        with self.assertRaises(ValueError):
            T.read_response(r, T.JSON_TYPES)

    def test_fixed_direct_get_no_retry_budget(self):
        with patch.object(T.ssl,"create_default_context",return_value=object()),              patch.dict(T.os.environ,{"SSL_CERT_FILE":"","SSL_CERT_DIR":"","SSLKEYLOGFILE":""}),              patch.object(T.http.client,"HTTPSConnection") as connector:
            conn = connector.return_value
            conn.getresponse.return_value = Response(b"{}")
            transport = T.DirectTransport()
            for _ in range(5):
                transport.get("registry.npmjs.org","/playwright/"+T.VERSION,T.JSON_TYPES)
            with self.assertRaises(ValueError):
                transport.get("registry.npmjs.org","/playwright/"+T.VERSION,T.JSON_TYPES)
            self.assertEqual(connector.call_count,5)
            self.assertEqual(conn.close.call_count,5)
            for args in conn.request.call_args_list:
                self.assertEqual(args.args,("GET","/playwright/"+T.VERSION))
                self.assertNotIn("Authorization",args.kwargs["headers"])

    def test_error_no_retry(self):
        with patch.object(T.ssl,"create_default_context",return_value=object()),              patch.dict(T.os.environ,{"SSL_CERT_FILE":"","SSL_CERT_DIR":"","SSLKEYLOGFILE":""}),              patch.object(T.http.client,"HTTPSConnection") as connector:
            connector.return_value.request.side_effect = OSError("fake")
            transport=T.DirectTransport()
            with self.assertRaises(OSError):
                transport.get("registry.npmjs.org","/playwright/"+T.VERSION,T.JSON_TYPES)
            self.assertEqual(connector.call_count,1)
            self.assertEqual(transport.attempts,1)
            connector.return_value.close.assert_called_once()

    def test_preflight_requires_scope_and_new_directory(self):
        output=self.root/"one"
        with self.assertRaises(ValueError):
            T.prepare(output,"invalid")
        self.assertFalse(output.exists())
        T.prepare(output,T.APPROVAL)
        self.assertTrue((output/"attempt-started.json").is_file())
        with self.assertRaises(FileExistsError):
            T.prepare(output,T.APPROVAL)

    def test_tls_override_rejected(self):
        with patch.dict(T.os.environ,{"SSLKEYLOGFILE":"invalid"}):
            with self.assertRaises(ValueError):
                T.DirectTransport()

    def test_actual_spawn_inert_success(self):
        self.assertEqual(T.supervise(self.root,inert_success,5)["decision"],"SYNTHETIC_SUCCESS")

    def test_actual_spawn_inert_timeout(self):
        start=time.monotonic()
        result=T.supervise(self.root,inert_timeout,1)
        self.assertEqual(result["decision"],"HOLD")
        self.assertLess(time.monotonic()-start,5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
