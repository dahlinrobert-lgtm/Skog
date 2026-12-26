"""Synthetic archives only; no provider, artifact API, extraction or workflow."""
import hashlib
import importlib.util
import io
from pathlib import Path
import stat
import unittest
import warnings
import zipfile

ROOT = Path(__file__).parent


def module(name, filename, pin=None):
    raw = (ROOT / filename).read_bytes()
    if pin is not None and hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("reviewed custody module changed")
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


A = module("archive_review", "pm035-private-metadata-archive.py")
C = module("custody_review", "pm035-private-metadata-custody.py", A.CUSTODY_PIN)


def roster():
    return {n: ("synthetic:" + n).encode() for n in C.LIMITS}


def pack(rows, compression=zipfile.ZIP_STORED):
    out = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(out, "w", compression=compression) as z:
            for n, data in rows:
                z.writestr(n, data)
    return out.getvalue()


def declaration(raw):
    return {"schema": A.SCHEMA, "kind": "SYNTHETIC_ONLY", "visibility": "PRIVATE_DECLARED",
            "archive_bytes": len(raw), "archive_sha256": hashlib.sha256(raw).hexdigest(),
            "artifact_id": "SYNTHETIC-ARTIFACT-001", "run_id": "SYNTHETIC-RUN-001"}


def packet(contents, status="HOLD"):
    return {"schema": C.SCHEMA, "kind": "SYNTHETIC_ONLY", "visibility": "PRIVATE_DECLARED",
            "transport_decision": status,
            "files": {k: {"bytes": len(v), "sha256": hashlib.sha256(v).hexdigest()}
                      for k, v in contents.items()}}


class ArchiveTests(unittest.TestCase):
    def assert_hold(self, result):
        for k, v in C.hold().items():
            self.assertEqual(result[k], v, k)
        self.assertFalse(result["actual_artifact_readback_verified"])

    def check(self, raw, contents, status="HOLD"):
        return A.review_archive(C, raw, declaration(raw), packet(contents, status))

    def test_exact_stored_and_deflated_full(self):
        for method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            b = roster()
            r = self.check(pack(b.items(), method), b, "CONSISTENT_METADATA_ONLY")
            self.assertEqual(r["present_count"], 8)
            self.assertEqual(r["member_state"], "SYNTHETIC_COMPLETE_SHAPE")
            self.assert_hold(r)
            for name in b:
                self.assertNotIn(name, str(r))

    def test_all_prefixes_and_empty(self):
        for count in range(len(C.PREFIX)+1):
            b = {n:b"partial" for n in C.PREFIX[:count]}
            for include in (False, True):
                if include and not count:
                    continue
                q = {**b, **({C.SUMMARY:b"failed"} if include else {})}
                r = self.check(pack(q.items()), q)
                self.assert_hold(r)
                self.assertEqual(r["present_count"],len(q))
                self.assertEqual(r["member_state"],"SYNTHETIC_PARTIAL_OR_FAILED" if q else "SYNTHETIC_NO_RECEIPT")

    def test_archive_sha_size_and_envelope_mutated(self):
        b=roster(); raw=pack(b.items())
        for change in ({"archive_bytes":len(raw)+1},{"archive_sha256":"0"*64},
                       {"kind":"REAL"},{"visibility":"PUBLIC"},{"run_id":"123"},
                       {"artifact_id":"real"},{"authorizes_execution": True}):
            with self.assertRaises(ValueError):
                A.review_archive(C,raw,{**declaration(raw),**change},packet(b))

    def test_member_byte_mismatch_even_rebound_archive_digest(self):
        b=roster(); q={**b,"index.json":b"mutated"}
        with self.assertRaises(ValueError):
            self.check(pack(q.items()), b)

    def test_wrong_roster_duplicates_and_paths(self):
        b=roster()
        for name in ("index.json","../index.json","/index.json","folder/index.json","INDEX.JSON","x/"):
            with self.assertRaises(ValueError):
                self.check(pack([*b.items(), (name,b"x")]), b)

    def test_symlink_and_special_type(self):
        for mode in (stat.S_IFLNK,stat.S_IFIFO,stat.S_IFDIR):
            info=zipfile.ZipInfo(C.PREFIX[0]); info.create_system=3
            info.external_attr=(mode|0o700)<<16
            b={C.PREFIX[0]:b"x"}
            with self.assertRaises(ValueError):
                self.check(pack([(info,b"x")]),b)

    def test_oversized_expanded_member(self):
        b={C.PREFIX[0]:b"x"*(C.LIMITS[C.PREFIX[0]]+1)}
        with self.assertRaises(ValueError):
            self.check(pack(b.items(),zipfile.ZIP_DEFLATED),b)

    def test_outer_size_bound(self):
        raw=b"x"*(C.MAX_TOTAL+A.MAX_OVERHEAD+1)
        with self.assertRaises(ValueError):
            self.check(raw,{})

    def test_trailing_prefix_truncated_comment(self):
        b=roster(); raw=pack(b.items())
        for bad in (raw+b"extra",b"prefix"+raw,raw[:-1],raw[:-22]):
            with self.assertRaises(ValueError):
                self.check(bad,b)
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:
            z.writestr(C.PREFIX[0],b"x")
            z.comment=b"extra"
        with self.assertRaises(ValueError):
            self.check(out.getvalue(),{C.PREFIX[0]:b"x"})

    def test_crc_corruption_with_rebound_archive_digest(self):
        b={C.PREFIX[0]:b"uniquesyntheticbody"}; raw=pack(b.items())
        bad=raw.replace(b"uniquesyntheticbody",b"uniquesyntheticb0dy",1)
        self.assertNotEqual(bad,raw)
        with self.assertRaises(ValueError):
            self.check(bad,b)

    def test_encrypted_flag_and_unsupported_compression(self):
        b={C.PREFIX[0]:b"x"}; raw=bytearray(pack(b.items()))
        index=raw.index(b"PK\x01\x02")
        raw[index+8] |= 1
        with self.assertRaises(ValueError):
            self.check(bytes(raw),b)
        with self.assertRaises(ValueError):
            self.check(pack(b.items(),zipfile.ZIP_BZIP2),b)

    def test_partial_cannot_claim_success(self):
        b={C.PREFIX[0]:b"x"}
        with self.assertRaises(ValueError):
            self.check(pack(b.items()),b,"CONSISTENT_METADATA_ONLY")

    def test_order_does_not_change_sanitized_result(self):
        b=roster()
        self.assertEqual(self.check(pack(b.items()),b),
                         self.check(pack(reversed(list(b.items()))),b))


if __name__ == "__main__":
    unittest.main(verbosity=2)
