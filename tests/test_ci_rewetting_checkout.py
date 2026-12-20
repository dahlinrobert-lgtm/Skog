"""Offline regression fixtures for the pinned rewetting benchmark comparator."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import ci_rewetting_checkout as c

ROOT = Path(__file__).resolve().parents[1]
IDS = ["test_first (test_rewetting_fixture.Case.test_first)", c.ARGPARSE_ID]
DIGEST = c.identity_digest(IDS)
LOG = (IDS[0]+" ... ok\n"+IDS[1]+" ... "+ "\n".join(c.ARGPARSE) +
       "\nok\n\n"+"-"*70+"\nRan 2 tests in 0.1s\n\nOK\n")


def reports():
    runtime = dict(python="3.12.16",system="Linux",machine="x86_64",image_os="fixture",
                   image_version="fixture",git="git version fixture",openssl="OpenSSL fixture")
    return {(t,m):dict(trial=t,mode=m,revision="fixture",workflow_sha256=c.workflow_digest(ROOT),
                        command=c.COMMAND,negative_control=True,log=LOG,runtime=runtime.copy(),
                        checkout_seconds=10 if m=="full" else 2,
                        checkout=dict(tracked=3,data_tracked=1,materialized=3 if m=="full" else 2,
                                      data_materialized=1 if m=="full" else 0,bytes=100 if m=="full" else 10))
            for t in (1,2) for m in ("full","sparse")}


class EvidenceTests(unittest.TestCase):
    def test_strict_argparse_and_plain_pass(self):
        self.assertEqual(c.parse(LOG,2,DIGEST),IDS)
        self.assertEqual(c.parse(LOG.replace("\n".join(c.ARGPARSE)+"\nok","ok"),2,DIGEST),IDS)

    def test_deny_wrong_output_and_diagnostics(self):
        for bad in (LOG.replace(" ... ok"," ... FAIL",1), LOG.replace(" ... ok"," ... skipped",1),
                    LOG.replace("primary: error:", "unknown:"),LOG.replace("[--as-of AS_OF]","anything"),
                    LOG.replace("\nok\n","\nFAIL\n"),LOG.replace("Ran 2","Ran 3"),
                    LOG.replace("\nOK\n","\nOK (skipped=1)\n"),LOG+"extra\n",
                    LOG.replace(IDS[0],IDS[1]),LOG.replace("test_first","test_other")):
            with self.subTest(bad=bad[:100]), self.assertRaises(ValueError):
                c.parse(bad,2,DIGEST)

    def test_reject_incomplete_or_extra(self):
        for bad in (LOG[:40],LOG.replace("-"*70,""),LOG.replace("Ran 2 tests in 0.1s\n",""),LOG+LOG):
            with self.assertRaises(ValueError):
                c.parse(bad,2,DIGEST)

    def test_workflow_pinned(self):
        c.verify_workflow(ROOT)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT/c.WORKFLOW).read_bytes()+b"\n")
            with self.assertRaises(ValueError):
                c.verify_workflow(Path(d))

    def test_versioned_full_rollback(self):
        import re
        raw = (ROOT/c.WORKFLOW).read_text()
        self.assertIn(c.workflow_digest(ROOT), (c.PROMOTED_WORKFLOW_SHA256, c.FALLBACK_WORKFLOW_SHA256))
        self.assertIn("default: full", raw)
        self.assertIn("!/data/", raw)
        self.assertIn("verify-checkout --mode", raw)
        self.assertEqual(raw.count("persist-credentials: false"), 2)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            for route, expected in (("full", c.FALLBACK_WORKFLOW_SHA256), ("sparse", c.PROMOTED_WORKFLOW_SHA256)):
                p.write_text(re.sub(r"inputs.checkout_mode \|\| '(?:full|sparse)'", f"inputs.checkout_mode || '{route}'", raw))
                self.assertEqual(c.workflow_digest(Path(d)), expected)
                c.verify_workflow(Path(d))

    def test_comparator_and_provenance(self):
        parse = c.parse
        with patch.object(c,"parse",side_effect=lambda log:parse(log,2,DIGEST)):
            out=c.compare(reports(),ROOT,"fixture")
            self.assertTrue(out["ordered_parity"])
            self.assertTrue(out["sparse_faster_in_both"])
            for field,value in (("revision","other"),("trial",True),("mode","full"),
                                ("negative_control",False),("command","other"),
                                ("checkout_seconds",float("nan")),("runtime",{}),
                                ("log",LOG.replace("test_first","test_other"))):
                r=reports();r[(2,"sparse")][field]=value
                with self.subTest(field=field),self.assertRaises(ValueError):
                    c.compare(r,ROOT,"fixture")
            r=reports();r[(2,"sparse")]["checkout"]["data_materialized"]=1
            with self.assertRaises(ValueError):c.compare(r,ROOT,"fixture")
            r=reports();del r[(1,"full")]
            with self.assertRaises(ValueError):c.compare(r,ROOT,"fixture")

    def test_artifact_exact_set(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for (t,m),r in reports().items():
                q=p/f"rewetting-checkout-{m}-{t}";q.mkdir()
                (q/"report.json").write_text(json.dumps(r))
            self.assertEqual(len(c.read_reports(p)),4)
            (p/"extra").mkdir()
            with self.assertRaises(ValueError):c.read_reports(p)


if __name__ == "__main__":
    unittest.main()
