"""Offline regression fixtures for authenticated-pin checkout evidence."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from scripts import ci_authenticated_pin_checkout as c

ROOT=Path(__file__).resolve().parents[1]
def line(prefix, data):
    return prefix+" "+json.dumps(data)+"\n"

def test_log(n, suffix=""):
    return "".join(f"test_{i}{suffix} (tests.fixture.Case.test_{i}) ... ok\n" for i in range(n))+"-"*70+f"\nRan {n} test{'s' if n!=1 else ''} in 0.1s\n\nOK\n"

def finite_log(extended=False, deny=False):
    prefix="SHARED_EXTENDED" if extended else "SHARED_COMPARISON"
    lookups=32 if extended else 8
    rows=[]
    for n in c.LEVELS:
        for mode in (("shared",) if extended else ("shared","serialized")):
            readers=[]
            for idx in range(n):
                blocked=int(deny and n==1 and idx==0 and mode=="shared")
                matched=lookups if not blocked else 3
                r=dict(reader=idx,matched=matched,denied=blocked,unattempted=lookups-matched-blocked)
                if extended:
                    r.update(elapsed_ms=10,completion_ms_every_8=[1]*(matched//8))
                readers.append(r)
            counts={k:sum(r[k] for r in readers) for k in ("matched","denied","unattempted")}
            rows.append(dict(rows=200,repeat=1,readers=n,mode=mode,scheduled=n*lookups,
                             verdict="incomplete_denial" if counts["denied"] else "all_reads_matched",
                             per_reader=readers,**counts))
    total={k:sum(r[k] for r in rows) for k in ("matched","denied","unattempted","scheduled")}
    return "".join(line(prefix,r) for r in rows)+line(prefix+"_COMPLETE",dict(
        rows=200,trials=len(rows),verdict="inconclusive_denial" if total["denied"] else "diagnostic_only",**total))

def managed_log(size, levels, serial, *, deny=False, successful=3):
    body=""
    for n in levels:
        ds=[int(deny and i==0) for i in range(n)]
        ss=[successful]*n
        body+=line("MANAGED_WARMUP",dict(outcome="success",begin_immediate_lock_errors=0))*n
        body+=line("MANAGED_STEADY",dict(rows=size,repeat=1,serial_warmup=serial,readers=n,
             post_commit_blocked=5*n,post_commit_live_reader_proof=5*(n-sum(ds)),
             per_reader_denied=ds,per_reader_successful=ss,denied_during_load=sum(ds),
             successful=sum(ss),begin_immediate_lock_errors=0,
             capacity_observation="inconclusive_fail_closed_denial" if deny else "all_reads_matched"))
    return body+line("MANAGED_STEADY_COMPLETE",dict(rows=size,trials=len(levels),
        trials_with_fail_closed_denials=len(levels) if deny else 0,
        capacity_verdict="inconclusive" if deny else "diagnostic_only"))

def logs(**kw):
    return [test_log(1),test_log(2),test_log(219),finite_log(),finite_log(True),
            managed_log(200,c.LEVELS,False,**kw),managed_log(20000,(2,),False),
            managed_log(200,(8,),True),managed_log(200,(1,),True)]

def reports():
    rt=dict(python="3.12.16",system="Linux",machine="x86_64",image_os="ubuntu24",
            image_version="fixture",versions=c.VERSIONS)
    return {(t,m):dict(trial=t,mode=m,revision="fixture",workflow_sha256=c.workflow_digest(ROOT),
                        commands=c.commands(ROOT),lock=c.lock_hashes(ROOT),runtime=rt,
                        negative_control=True,checkout_seconds=10 if m=="full" else 2,
                        checkout=dict(tracked=3,data_tracked=1,materialized=3 if m=="full" else 2,
                                      data_materialized=1 if m=="full" else 0,bytes=100 if m=="full" else 10),
                        logs=logs()) for t in (1,2) for m in ("full","sparse")}

class ComparatorTests(unittest.TestCase):
    def test_exact_pinned_commands(self):
        cmds=c.commands(ROOT)
        self.assertEqual(len(cmds),13)
        self.assertIn("--require-hashes",cmds[1])
        self.assertIn("--no-index",cmds[2])
        self.assertIn("45s",cmds[4])
        self.assertIn("45s",cmds[5])
        self.assertIn("--rows 20000 --smoke",cmds[10])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_text((ROOT/c.WORKFLOW).read_text()+"\n")
            with self.assertRaises(ValueError):
                c.commands(Path(d))

    def test_versioned_full_rollback_preserves_commands(self):
        raw = (ROOT/c.WORKFLOW).read_text()
        self.assertIn(c.workflow_digest(ROOT), (c.PROMOTED_WORKFLOW_SHA256, c.FALLBACK_WORKFLOW_SHA256))
        self.assertRegex(raw, r"inputs.checkout_mode \|\| '(?:full|sparse)'")
        self.assertIn("default: full", raw)
        self.assertIn("!/data/", raw)
        self.assertIn("verify-checkout --mode", raw)
        self.assertEqual(raw.count("persist-credentials: false"), 2)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            for route, expected in (("full", c.FALLBACK_WORKFLOW_SHA256), ("sparse", c.PROMOTED_WORKFLOW_SHA256)):
                import re
                p.write_text(re.sub(r"inputs.checkout_mode \|\| '(?:full|sparse)'", f"inputs.checkout_mode || '{route}'", raw))
                self.assertEqual(c.workflow_digest(Path(d)), expected)
                self.assertEqual(c.commands(Path(d)), c.commands(ROOT))

    def test_finite_exact_and_denial_hold(self):
        self.assertTrue(c.finite(finite_log(),False)["eligible"])
        self.assertTrue(c.finite(finite_log(True),True)["eligible"])
        self.assertFalse(c.finite(finite_log(deny=True),False)["eligible"])
        self.assertFalse(c.finite(finite_log(True,True),True)["eligible"])

    def test_finite_mutations(self):
        valid=finite_log()
        for bad in (valid.replace('"scheduled": 16','"scheduled": 17',1),
                    valid.replace('"reader": 0','"reader": 99',1),
                    valid.replace('"repeat": 1','"repeat": 2',1),
                    "\n".join(valid.splitlines()[:-1]),valid+valid,
                    finite_log(True).replace('"completion_ms_every_8": [1, 1, 1, 1]',
                                            '"completion_ms_every_8": [1, 1, 1]',1)):
            with self.subTest(bad=bad[:100]),self.assertRaises(ValueError):
                c.finite(bad,bad.startswith("SHARED_EXTENDED"))

    def test_managed_denial_live_proof_distinction(self):
        d=c.managed(managed_log(200,(2,),False,deny=True),200,(2,),False)
        self.assertFalse(d["eligible"])
        self.assertEqual(d["trials"][0]["blocked"],10)
        self.assertEqual(d["trials"][0]["live"],5)
        self.assertTrue(c.managed(managed_log(200,(2,),False,successful=99),200,(2,),False)["eligible"])

    def test_managed_mutations(self):
        valid=managed_log(200,(2,),False,deny=True)
        for bad in (valid.replace('"post_commit_live_reader_proof": 5','"post_commit_live_reader_proof": 10'),
                    valid.replace('"post_commit_blocked": 10','"post_commit_blocked": 5'),
                    valid.replace('"outcome": "success"','"outcome": "denied"',1),
                    valid.replace('"trials_with_fail_closed_denials": 1','"trials_with_fail_closed_denials": 0'),
                    valid.replace('"per_reader_denied": [1, 0]','"per_reader_denied": [0, 0]'),
                    valid.replace('"serial_warmup": false','"serial_warmup": true'),
                    valid+line("MANAGED_STEADY_ABORT",{})):
            with self.subTest(bad=bad[:100]),self.assertRaises(ValueError):
                c.managed(bad,200,(2,),False)

    def test_comparator_preserves_dynamic_counts_and_holds_denial(self):
        r=reports()
        r[(2,"sparse")]["logs"]=logs(successful=57)
        out=c.compare(r,ROOT,"fixture")
        self.assertEqual(out["pass_occurrences"],222)
        self.assertEqual(out["diagnostic_qualification"],"eligible")
        r[(2,"sparse")]["logs"]=logs(deny=True)
        out=c.compare(r,ROOT,"fixture")
        self.assertTrue(out["reported_unittest_parity"])
        self.assertEqual(out["diagnostic_qualification"],"HOLD")

    def test_provenance_and_identity_rejections(self):
        for field,value in (("revision","other"),("trial",True),("mode","full"),
                            ("negative_control",False),("commands",[]),("lock",{}),
                            ("checkout_seconds",float("nan")),("runtime",{})):
            r=reports()
            r[(2,"sparse")][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                c.compare(r,ROOT,"fixture")
        r=reports()
        r[(2,"sparse")]["logs"][2]=test_log(219,"x")
        with self.assertRaises(ValueError):
            c.compare(r,ROOT,"fixture")
        r=reports();del r[(1,"full")]
        with self.assertRaises(ValueError):
            c.compare(r,ROOT,"fixture")

    def test_artifact_exact_set(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for key,report in reports().items():
                t,m=key;p=root/f"authenticated-pin-checkout-{m}-{t}"
                p.mkdir()
                (p/"report.json").write_text(json.dumps(report))
            self.assertEqual(len(c.read_reports(root)),4)
            (root/"unexpected").mkdir()
            with self.assertRaises(ValueError):
                c.read_reports(root)

if __name__=="__main__":
    unittest.main()
