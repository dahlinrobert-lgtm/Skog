"""Synthetic-only tests. Never call the transport or any provider."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("custody", ROOT / "pm035-private-metadata-custody.py")
C = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(C)


def packet(contents, status="HOLD"):
    return {"schema": C.SCHEMA, "kind": "SYNTHETIC_ONLY", "visibility": "PRIVATE_DECLARED",
            "transport_decision": status,
            "files": {k: {"bytes": len(v), "sha256": hashlib.sha256(v).hexdigest()}
                      for k, v in contents.items()}}


def complete():
    return {name: ("synthetic:" + name).encode() for name in C.LIMITS}


class CustodyTests(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(result["actual_browser_runs"], 0)
        for k, v in C.hold().items():
            self.assertEqual(result[k], v, k)

    def test_exact_four_pins_and_limits(self):
        sources = {n: (ROOT / n).read_bytes() for n in C.PINS}
        p = C.plan(sources)
        self.assertEqual(C.plan(dict(reversed(list(sources.items())))), p)
        self.assertEqual(sum(v["bytes"] for v in p["source_pins"].values()), 34699)
        self.assertEqual(p["max_gets"], 5)
        self.assertEqual(p["max_parent_seconds"], 120)
        self.assertEqual(p["max_job_seconds"], 300)
        self.assertEqual(p["max_total_bytes"], 10498048)
        self.assertEqual(p["permissions"], {})
        self.assertFalse(p["workflow_exists"])
        self.assertFalse(p["public_raw_artifact"])
        self.assert_hold(p)

    def test_source_drift(self):
        sources = {n: (ROOT / n).read_bytes() for n in C.PINS}
        for name in sources:
            for bad in [{**sources, name: sources[name]+b"x"},
                        {**sources, name: b"x"+sources[name][1:]},
                        {k:v for k,v in sources.items() if k != name}]:
                with self.assertRaises(ValueError):
                    C.plan(bad)
        with self.assertRaises(ValueError):
            C.plan({**sources, "extra.py": b"x"})

    def test_complete_shape_stays_hold_and_sanitized(self):
        b = complete()
        p = packet(b, "CONSISTENT_METADATA_ONLY")
        r = C.review_synthetic(p, b)
        self.assertEqual(r["state"], "SYNTHETIC_COMPLETE_SHAPE")
        self.assertEqual(r["present_count"], 8)
        self.assert_hold(r)
        self.assertNotIn("files", r)
        for v in b.values():
            self.assertNotIn(v.decode(), str(r))

    def test_partial_prefixes_all_hold(self):
        for size in range(len(C.PREFIX)+1):
            b = {n:b"partial" for n in C.PREFIX[:size]}
            for include_summary in (False, True):
                if include_summary and size == 0:
                    continue
                q = {**b, **({C.SUMMARY: b"failure"} if include_summary else {})}
                r = C.review_synthetic(packet(q), q)
                self.assertEqual(r["state"], "SYNTHETIC_PARTIAL_OR_FAILED" if q else "SYNTHETIC_NO_RECEIPT")
                self.assert_hold(r)
                if set(q) != set(C.LIMITS):
                    with self.assertRaises(ValueError):
                        C.review_synthetic(packet(q, "CONSISTENT_METADATA_ONLY"), q)

    def test_complete_failed_remains_failed(self):
        b = complete()
        self.assertEqual(C.review_synthetic(packet(b), b)["state"], "SYNTHETIC_PARTIAL_OR_FAILED")

    def test_missing_interior_file_and_summary_only(self):
        for b in [{"manifest.json":b"orphan"}, {"summary.json":b"orphan"},
                  {n:v for n,v in complete().items() if n!="index.json"}]:
            with self.assertRaises(ValueError):
                C.review_synthetic(packet(b), b)

    def test_extra_or_nonflat_names(self):
        for extra in ("../index.json", "x/index.json", "/index.json", "secret.txt", "INDEX.JSON"):
            b = {**complete(), extra:b"x"}
            with self.assertRaises(ValueError):
                C.review_synthetic(packet(b), b)

    def test_byte_mutation_and_wrong_size(self):
        b = complete()
        p = packet(b)
        for k in b:
            with self.assertRaises(ValueError):
                C.review_synthetic(p, {**b, k:b[k]+b"x"})
        p["files"]["index.json"]["bytes"] = True
        with self.assertRaises(ValueError):
            C.review_synthetic(p, b)

    def test_limits_exact_and_above(self):
        b = {k:b"x"*s for k,s in C.LIMITS.items()}
        self.assertEqual(sum(map(len,b.values())), C.MAX_TOTAL)
        self.assert_hold(C.review_synthetic(packet(b,"CONSISTENT_METADATA_ONLY"), b))
        for k in b:
            q = {**b,k:b[k]+b"x"}
            with self.assertRaises(ValueError):
                C.review_synthetic(packet(q),q)
        q = {**b,"index.json":b""}
        with self.assertRaises(ValueError):
            C.review_synthetic(packet(q),q)

    def test_manifest_extra_missing(self):
        b=complete()
        p=packet(b)
        p["files"].pop("index.json")
        with self.assertRaises(ValueError):
            C.review_synthetic(p,b)
        p=packet(b)
        p["files"]["index.json"]["raw"]=b"x"
        with self.assertRaises(ValueError):
            C.review_synthetic(p,b)

    def test_declared_authority_never_accepted(self):
        b=complete()
        for f,v in [("kind","REAL"),("visibility","PUBLIC"),("schema","other"),
                    ("transport_decision","PASS"),("browser_authorized",True)]:
            p={**packet(b),f:v}
            with self.assertRaises(ValueError):
                C.review_synthetic(p,b)
        for k in packet(b):
            p=packet(b); del p[k]
            with self.assertRaises(ValueError):
                C.review_synthetic(p,b)

    def test_reorder_same_result_and_no_mutation(self):
        b=complete()
        p=packet(b)
        rev=dict(reversed(list(b.items())))
        self.assertEqual(C.review_synthetic(p,b),C.review_synthetic(p,rev))
        self.assertEqual(p,packet(b))


if __name__ == "__main__":
    unittest.main(verbosity=2)
