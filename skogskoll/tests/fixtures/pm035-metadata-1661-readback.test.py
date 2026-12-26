"""Synthetic fixture-only readback, no provider, artifact or browser operations."""
import base64
import hashlib
import io
import json
from pathlib import Path
import runpy
import stat
import unittest
import warnings
import zipfile

ROOT = Path(__file__).parent
M = runpy.run_path(str(ROOT / "pm035-metadata-patch-review.py"))
R = runpy.run_path(str(ROOT / "pm035-metadata-1661-readback.py"))


def encode(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def valid():
    manifest = encode({"schemaVersion": 2, "mediaType": "application/vnd.oci.image.manifest.v1+json",
                       "config": {"mediaType": "application/vnd.oci.image.config.v1+json",
                                  "digest": "sha256:" + "1"*64, "size": 1},
                       "layers": [{"mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
                                   "digest": "sha256:" + "2"*64, "size": 2}]})
    index = encode({"schemaVersion": 2, "mediaType": "application/vnd.oci.image.index.v1+json",
                    "manifests": [{"platform": {"os": "linux", "architecture": "amd64"},
                                   "mediaType": "application/vnd.oci.image.manifest.v1+json",
                                   "digest": digest(manifest), "size": len(manifest)}]})
    def package(name):
        return encode({"name": name, "version": R["VERSION"],
                       "dist": {"tarball": f"https://registry.npmjs.org/{name}/-/{name}-{R['VERSION']}.tgz",
                                "integrity": "sha512-" + base64.b64encode(bytes(64)).decode()},
                       "dependencies": {"playwright-core": R["VERSION"]} if name == "playwright" else {}})
    return {"attempt-started.json": encode(R["MARKER"]), "index.json": index,
            "tag-receipt.json": encode({"tag": "mcr.microsoft.com/playwright:v1.66.1-noble",
                                        "observed_content_digest": digest(index)}),
            "manifest.json": manifest, "playwright.json": package("playwright"),
            "playwright-core.json": package("playwright-core"),
            "release.json": encode({"tag_name": "v1.66.1", "draft": False, "prerelease": False,
                                    "html_url": "https://github.com/microsoft/playwright/releases/tag/v1.66.1"}),
            "summary.json": encode({"decision": "CONSISTENT_METADATA_ONLY", "attempts": 5,
                                    "index_digest": digest(index), "manifest_digest": digest(manifest),
                                    "release_tag": "v1.66.1",
                                    **{k: False for k in ("source_authenticity_verified", "signature_verified",
                                                         "support_status_verified", "package_bytes_verified",
                                                         "acquisition_authorized", "browser_authorized")}})}


def envelope(raw):
    return {"schema": R["ENVELOPE"], "kind": "SYNTHETIC_ONLY",
            "visibility": "PRIVATE_DECLARED", "version": R["VERSION"],
            "workflow_path": R["WORKFLOW"], "artifact_name": R["ARCHIVE"],
            "run_id": "SYNTHETIC-RUN-1661-01", "artifact_id": "SYNTHETIC-ARTIFACT-1661-01",
            "archive_bytes": len(raw), "archive_sha256": digest(raw)}


def unpack(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return [(n, archive.read(n)) for n in archive.namelist()]


def repack(rows, *, compress=zipfile.ZIP_STORED, mode=stat.S_IFREG | 0o600):
    out = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(out, "w", allowZip64=False) as archive:
            for n, body in rows:
                info = zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = mode << 16
                info.compress_type = compress
                archive.writestr(info, body)
    return out.getvalue()


class Readback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = M["temporary_candidate"]()
        cls.new = ctx.__enter__()
        cls.addClassCleanup(ctx.__exit__, None, None, None)
        cls.runner = runpy.run_path(str(cls.new / M["ADAPTER"]))
        cls.old_runner = runpy.run_path(str(ROOT / M["ADAPTER"]))
        cls.runner_bytes = (cls.new / M["ADAPTER"]).read_bytes()
        cls.gate_bytes = (cls.new / M["GATE"]).read_bytes()

    def review(self, raw, statement=None, gate=None, runner=None):
        out = R["review_fixture"](raw, envelope(raw) if statement is None else statement,
                                  self.gate_bytes if gate is None else gate,
                                  self.runner_bytes if runner is None else runner)
        self.assertEqual(out["decision"], "HOLD")
        for key in out:
            if key.endswith("_authorized") or key in ("actual_artifact_readback_verified",
                                                       "source_authenticity_verified", "support_status_verified"):
                self.assertIs(out[key], False)
        return out

    def rejected(self, raw, **kw):
        self.assertEqual(self.review(raw, **kw), R["result"]())

    def test_complete_metadata_replayed(self):
        raw, state = self.runner["pack"](valid(), 0)
        self.assertEqual(state, "CONSISTENT_METADATA_ONLY")
        r = self.review(raw)
        self.assertEqual(r["state"], "SYNTHETIC_COMPLETE_CONSISTENT")
        self.assertEqual(r["original_member_count"], 8)
        self.assertTrue(r["synthetic_format_and_byte_match"])
        self.assertTrue(r["synthetic_metadata_replay_consistent"])
        self.assertTrue(r["scope_marker_matches"])

    def test_all_prefixes_preserved_not_promoted(self):
        data = valid()
        for n in range(1, len(R["PREFIX"]) + 1):
            for with_summary in (False, True):
                names = list(R["PREFIX"][:n]) + ([R["SUMMARY"]] if with_summary else [])
                raw, _ = self.runner["pack"]({k: data[k] for k in names}, 2)
                with self.subTest(n=n, summary=with_summary):
                    r = self.review(raw)
                    self.assertEqual(r["state"], "SYNTHETIC_PARTIAL_OR_FAILED")
                    self.assertTrue(r["synthetic_format_and_byte_match"])
                    self.assertFalse(r["synthetic_metadata_replay_consistent"])
                    self.assertEqual(r["original_member_count"], len(names))

    def test_full_hold_cannot_promote(self):
        raw, _ = self.runner["pack"](valid(), 2)
        r = self.review(raw)
        self.assertEqual(r["state"], "SYNTHETIC_PARTIAL_OR_FAILED")
        self.assertFalse(r["synthetic_metadata_replay_consistent"])

    def test_false_complete_detected_by_independent_gate(self):
        data = valid()
        for name, body in (("playwright.json", b'{"name":"wrong"}'),
                           ("tag-receipt.json", b'{"tag":"wrong"}'),
                           ("release.json", b'{"tag_name":"v1.66.0"}')):
            raw, state = self.runner["pack"]({**data, name: body}, 0)
            self.assertEqual(state, "CONSISTENT_METADATA_ONLY")
            self.rejected(raw)
        opaque = runpy.run_path(str(self.new / M["ADAPTER_TEST"]))["full"]()
        raw, state = self.runner["pack"](opaque, 0)
        self.assertEqual(state, "CONSISTENT_METADATA_ONLY")
        self.rejected(raw)

    def test_wrong_version_and_source_mix(self):
        old, _ = self.old_runner["pack"]({"attempt-started.json": b"old"}, 2)
        self.rejected(old)
        new, _ = self.runner["pack"](valid(), 0)
        self.rejected(new, gate=(ROOT / M["GATE"]).read_bytes())
        self.rejected(new, runner=(ROOT / M["ADAPTER"]).read_bytes())
        self.rejected(new, gate=self.gate_bytes+b" ")
        self.rejected(new, runner=self.runner_bytes+b" ")

    def test_invalid_marker_partial_stays_hold(self):
        raw, _ = self.runner["pack"]({"attempt-started.json": b'{"scope":"wrong"}'}, 2)
        r = self.review(raw)
        self.assertEqual(r["state"], "SYNTHETIC_PARTIAL_OR_FAILED")
        self.assertFalse(r["scope_marker_matches"])
        self.assertFalse(r["synthetic_metadata_replay_consistent"])

    def test_outer_envelope_mutations(self):
        raw, _ = self.runner["pack"](valid(), 0)
        for k, v in (("kind", "ACTUAL"), ("visibility", "PUBLIC"), ("version", "1.66.0"),
                     ("run_id", "real"), ("artifact_id", "other"), ("workflow_path", "other"),
                     ("artifact_name", "wrong.zip"), ("archive_bytes", len(raw)+1),
                     ("archive_bytes", float(len(raw))), ("archive_sha256", "sha256:"+"0"*64)):
            with self.subTest(k=k):
                self.rejected(raw, statement={**envelope(raw), k: v})
        self.rejected(raw, statement={**envelope(raw), "extra": True})

    def test_manifest_mutations(self):
        raw, _ = self.runner["pack"](valid(), 0)
        rows = unpack(raw)
        manifest = json.loads(rows[-1][1])
        for k, value in (("decision", "READY"), ("browser_authorized", True),
                         ("schema", "pm035-private-metadata-custody-01"),
                         ("custody_readback_verified", True), ("transport_result", "HOLD")):
            new = {**manifest, k: value}
            if k == "transport_result":
                # A canonical HOLD manifest is a valid failed/partial receipt,
                # not evidence that the actual transport failed. It stays HOLD.
                r = self.review(repack(rows[:-1] + [(R["MANIFEST"], encode(new))]))
                self.assertEqual(r["state"], "SYNTHETIC_PARTIAL_OR_FAILED")
            else:
                self.rejected(repack(rows[:-1] + [(R["MANIFEST"], encode(new))]))
        new = {**manifest, "files": {**manifest["files"], "index.json": {"bytes": 1, "sha256": "0"*64}}}
        self.rejected(repack(rows[:-1]+[(R["MANIFEST"], encode(new))]))
        self.rejected(repack(rows[:-1]+[(R["MANIFEST"], rows[-1][1][:-1]+b',"decision":"HOLD"}')]))

    def test_roster_and_member_shape_mutations(self):
        raw, _ = self.runner["pack"](valid(), 0)
        rows = unpack(raw)
        for mutated in (rows[1:], rows[:-1], [rows[1], rows[0], *rows[2:]],
                        [rows[0], rows[0], *rows[1:]], [*rows[:-1], ("../escape", b"x"), rows[-1]],
                        [*rows[:-1], ("extra", b"x"), rows[-1]],
                        [*rows[:-1], ("a/b", b"x"), rows[-1]],
                        [*rows[:-1], ("summary.json\x00extra", b"x"), rows[-1]]):
            self.rejected(repack(mutated))
        self.rejected(repack(rows, compress=zipfile.ZIP_DEFLATED))
        self.rejected(repack(rows, mode=stat.S_IFLNK | 0o600))

    def test_byte_framing_mutations(self):
        raw, _ = self.runner["pack"](valid(), 0)
        for changed in (raw[:-1], b"x"+raw, raw+b"x", raw[:12]+b"\x00\x00"+raw[14:],
                        raw[:-22]+raw[-22:-18]+b"\x01"+raw[-17:]):
            if changed != raw:
                self.rejected(changed)
        rows = unpack(raw)
        self.rejected(repack([(rows[0][0], rows[0][1]+b" "), *rows[1:]]))

    def test_boundary_and_oversize(self):
        data = valid()
        data["index.json"] = b"x"*R["MAX_RAW"]
        # Arbitrary bytes at the limit can be retained only as HOLD.
        raw, _ = self.runner["pack"](data, 2)
        self.assertTrue(self.review(raw)["synthetic_format_and_byte_match"])
        rows = unpack(raw)
        oversized = [(n, b"x"*(R["MAX_RAW"]+1) if n == "index.json" else v) for n,v in rows]
        self.rejected(repack(oversized))
        self.rejected(b"x"*(R["MAX_ZIP"]+1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
