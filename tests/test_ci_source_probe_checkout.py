"""Offline regression for Source probe benchmark."""
import copy
import json
import os
from pathlib import Path
import tempfile
import subprocess
import unittest
from scripts import ci_source_probe_checkout as c

ROOT = Path(__file__).resolve().parents[1]
def tap(names):
    n = len(names)
    return "\n".join([*(f"ok {i} - {name}" for i, name in enumerate(names, 1)),
                       f"# tests {n}", f"# pass {n}", "# fail 0", "# cancelled 0",
                       "# skipped 0", "# todo 0"])

def benchmark():
    return {"benchmark":"map-radius-filter", "dataset":"deterministic synthetic point features; not a live ArcGIS response",
            "featureCount":5000,"results":[{"radiusMeters":r, "inputFeatures":5000,
                "outputFeatures":i, "filteredOutside":5000-i, "durationMs":1}
                for r,i in [(2000,277),(10000,4302),(50000,5000)]]}

def events(command):
    if command.startswith("node --test "):
        return c.parse_outcomes(command, tap(["repeat","repeat","other"]))
    if command == "node scripts/benchmark-map-radius-filter.mjs":
        return c.parse_outcomes(command,json.dumps(benchmark()))
    if "Migration structure guardrails present:" in command:
        return c.parse_outcomes(command,"Migration structure guardrails present: 7 and 5 closed function bodies")
    return c.parse_outcomes(command,"")

class Tests(unittest.TestCase):
    def test_exact_pinned_commands_no_live_calls(self):
        cmds=c.commands(ROOT)
        self.assertEqual(len(cmds),7)
        self.assertEqual(cmds[0],"node --test skogskoll/tests/*.test.mjs")
        self.assertEqual(cmds[2],"node --test tests/map-radius-filter.test.mjs")
        self.assertEqual(cmds[3],"node scripts/benchmark-map-radius-filter.mjs")
        self.assertTrue(all("node skogskoll/scripts/probe-" not in x for x in cmds))
        self.assertEqual(len(events(cmds[5])),11)

    def test_workflow_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT/c.WORKFLOW).read_bytes()+b"\n")
            with self.assertRaises(ValueError): c.commands(Path(tmp))

    def test_node_tap(self):
        good=tap(["repeat","repeat","other"])
        self.assertEqual(c.parse_node(good),[["repeat","pass"],["repeat","pass"],["other","pass"]])
        for bad in (good.replace("ok 2","not ok 2"),good.replace("# skipped 0","# skipped 1"),
                    good.replace("ok 2 - repeat\n",""),good+"\n# pass 3",good.replace(" - other"," - other # TODO"),""):
            with self.subTest(bad=bad), self.assertRaises(ValueError): c.parse_node(bad)

    def test_benchmark_time_not_identity(self):
        cmd=c.commands(ROOT)[3]
        a=benchmark(); b=copy.deepcopy(a); b["results"][0]["durationMs"]=24
        self.assertEqual(c.parse_outcomes(cmd,json.dumps(a)),c.parse_outcomes(cmd,json.dumps(b)))
        b["results"][0]["outputFeatures"]+=1
        with self.assertRaises(ValueError): c.parse_outcomes(cmd,json.dumps(b))
        for k,v in (("radiusMeters",3000),("durationMs",float("nan")),("outputFeatures",True)):
            b=benchmark(); b["results"][0][k]=v
            with self.assertRaises(ValueError): c.parse_outcomes(cmd,json.dumps(b))

    def test_guardrails_and_syntax(self):
        cmds=c.commands(ROOT)
        for out in ("","Migration structure guardrails present: 7 and 4 closed function bodies"):
            with self.assertRaises(ValueError): c.parse_outcomes(cmds[1],out)
        with self.assertRaises(ValueError): c.parse_outcomes(cmds[4],"unexpected")
        self.assertEqual(len(events(cmds[6])),1)

    def reports(self):
        cmds=c.commands(ROOT)
        return {(trial,mode): {"mode":mode,"trial":trial,"revision":"rev","workflow_sha256":c.WORKFLOW_SHA256,
                              "negative_control":True,"runtime":{"node":"v20.19.0"},
                              "checkout":{"tracked":3,"materialized":3 if mode=="full" else 2,
                                          "data_tracked":1,"data_materialized":int(mode=="full"),
                                          "bytes":100 if mode=="full" else 10},
                              "checkout_seconds":30 if mode=="full" else 4,
                              "steps":[{"command":cmd,"results":events(cmd),"seconds":1} for cmd in cmds]}
                for trial in (1,2) for mode in ("full","sparse")}

    def test_four_cohort_comparison(self):
        reports=self.reports(); cmds=c.commands(ROOT)
        s=c.compare_trials(reports,cmds,"rev")
        self.assertTrue(s["reported_parity_all_four"])
        self.assertEqual(s["trials"][0]["reported_test_passes"],6)
        for mutation in ("missing","runtime","identity","sql","syntax","benchmark","checkout","negative","revision","timing"):
            bad=self.reports()
            q=bad[(2,"sparse")]
            if mutation=="missing": del bad[(2,"sparse")]
            elif mutation=="runtime": q["runtime"]["node"]="v24.0.0"
            elif mutation=="identity": q["steps"][0]["results"][0][0]="changed"
            elif mutation=="sql": q["steps"][1]["results"]=[]
            elif mutation=="syntax": q["steps"][4]["results"].pop()
            elif mutation=="benchmark": q["steps"][3]["results"][0][0]="radius=2000;input=5000;output=0;outside=0"
            elif mutation=="checkout": q["checkout"]["data_materialized"]=1
            elif mutation=="negative": q["negative_control"]=False
            elif mutation=="revision": q["revision"]="different"
            elif mutation=="timing": q["checkout_seconds"]=float("nan")
            with self.subTest(mutation=mutation),self.assertRaises(ValueError): c.compare_trials(bad,cmds,"rev")

    def test_equal_but_incomplete_syntax_rejected(self):
        reports=self.reports()
        for q in reports.values(): q["steps"][4]["results"].pop()
        with self.assertRaises(ValueError): c.compare_trials(reports,c.commands(ROOT),"rev")

    def test_real_sparse_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                subprocess.run(["git",*args],cwd=root,check=True,capture_output=True)
            git("init","-q")
            for name in ("data/bulk.txt","docs/fixture.txt","skogskoll/file.txt","supabase/root.txt"):
                path=root/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(name)
            git("add","."); git("-c","user.name=CI","-c","user.email=ci@example.invalid","commit","-qm","fixture")
            self.assertEqual(c.census(root,"full")["data_materialized"],1)
            git("sparse-checkout","set","--no-cone","/*","!/data/")
            self.assertEqual(c.census(root,"sparse")["materialized"],3)
            (root/"docs/fixture.txt").unlink()
            with self.assertRaises(ValueError): c.census(root,"sparse")

    def test_checkout_route_event_matrix(self):
        raw=(ROOT/c.WORKFLOW).read_text()
        block=raw.split("        id: checkout-route\n        run: |\n",1)[1].split("      - name:",1)[0]
        script="\n".join(line[10:] for line in block.splitlines())
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"output"
            for event in ("pull_request","push","schedule","workflow_dispatch","unexpected"):
                for configured in ("full","sparse","invalid"):
                    out.write_text("")
                    p=subprocess.run(["bash","-e","-c",script],env={**os.environ,"GITHUB_EVENT_NAME":event,
                        "SOURCE_PROBE_OFFLINE_CHECKOUT":configured,"GITHUB_OUTPUT":str(out)},
                        capture_output=True,text=True)
                    if configured=="invalid" or event=="unexpected":
                        self.assertNotEqual(p.returncode,0)
                        self.assertEqual(out.read_text(),"")
                    else:
                        expected="full" if event in ("schedule","workflow_dispatch") else configured
                        self.assertEqual(p.returncode,0)
                        self.assertEqual(out.read_text(),f"mode={expected}\n")

    def test_fallback_is_pinned_and_same_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/c.WORKFLOW; p.parent.mkdir(parents=True)
            p.write_text((ROOT/c.WORKFLOW).read_text().replace(
                "SOURCE_PROBE_OFFLINE_CHECKOUT: sparse","SOURCE_PROBE_OFFLINE_CHECKOUT: full"))
            self.assertEqual(c.workflow_digest(Path(tmp)),c.PINNED_FALLBACK_WORKFLOW_SHA256)
            self.assertEqual(c.commands(Path(tmp)),c.commands(ROOT))

    def test_verify_checkout_requires_exact_revision_and_clean_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                return subprocess.check_output(["git",*args],cwd=root,text=True,stderr=subprocess.STDOUT).strip()
            git("init","-q")
            wf=root/c.WORKFLOW; wf.parent.mkdir(parents=True); wf.write_bytes((ROOT/c.WORKFLOW).read_bytes())
            (root/"data").mkdir(); (root/"data/blob").write_text("data")
            (root/"fixture").write_text("original")
            git("add","."); git("-c","user.name=CI","-c","user.email=ci@example.invalid","commit","-qm","fixture")
            rev=git("rev-parse","HEAD")
            self.assertEqual(c.verify_checkout(root,"full",rev)["materialized"],3)
            with self.assertRaises(ValueError): c.verify_checkout(root,"full","0"*40)
            with self.assertRaises(ValueError): c.verify_checkout(root,"invalid",rev)
            git("sparse-checkout","set","--no-cone","/*","!/data/")
            self.assertEqual(c.verify_checkout(root,"sparse",rev)["data_materialized"],0)
            with self.assertRaises(ValueError): c.verify_checkout(root,"full",rev)
            (root/"fixture").write_text("modified")
            with self.assertRaises(subprocess.CalledProcessError): c.verify_checkout(root,"sparse",rev)

    def test_pinned_and_historical_full_sparse_pairs_preserve_offline_commands(self):
        raw = (ROOT / c.WORKFLOW).read_bytes()
        sparse = raw.replace(b"SOURCE_PROBE_OFFLINE_CHECKOUT: full", b"SOURCE_PROBE_OFFLINE_CHECKOUT: sparse")
        full = sparse.replace(b"SOURCE_PROBE_OFFLINE_CHECKOUT: sparse", b"SOURCE_PROBE_OFFLINE_CHECKOUT: full")
        pins = (
            (b"actions/checkout@11d5960a326750d5838078e36cf38b85af677262", b"actions/checkout@v4", 2),
            (b"actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020", b"actions/setup-node@v4", 1),
            (b"actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02", b"actions/upload-artifact@v4", 1),
        )
        legacy_sparse = sparse
        for pinned, original, count in pins:
            self.assertEqual(sparse.count(b"uses: " + pinned), count)
            legacy_sparse = legacy_sparse.replace(b"uses: " + pinned, b"uses: " + original)
        legacy_full = legacy_sparse.replace(
            b"SOURCE_PROBE_OFFLINE_CHECKOUT: sparse", b"SOURCE_PROBE_OFFLINE_CHECKOUT: full"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            for variant, digest in (
                (sparse, c.PINNED_WORKFLOW_SHA256),
                (full, c.PINNED_FALLBACK_WORKFLOW_SHA256),
                (legacy_sparse, c.PROMOTED_WORKFLOW_SHA256),
                (legacy_full, c.FALLBACK_WORKFLOW_SHA256),
            ):
                with self.subTest(digest=digest):
                    p.write_bytes(variant)
                    self.assertEqual(c.workflow_digest(Path(tmp)), digest)
                    commands = c.commands(Path(tmp))
                    self.assertEqual(commands, c.commands(ROOT))
                    self.assertEqual(len(commands), 7)
                    self.assertTrue(all("node skogskoll/scripts/probe-" not in cmd for cmd in commands))

    def test_pinned_workflow_rejects_out_of_contract_drift(self):
        raw = (ROOT / c.WORKFLOW).read_bytes().replace(
            b"SOURCE_PROBE_OFFLINE_CHECKOUT: full", b"SOURCE_PROBE_OFFLINE_CHECKOUT: sparse"
        )
        mutants = (
            raw + b"\n# unrelated drift\n",
            raw.replace(b"uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
                        b"uses: actions/checkout@v4", 1),
            raw.replace(b"persist-credentials: false", b"persist-credentials: true", 1),
            raw.replace(b'node-version: "20"', b'node-version: "22"', 1),
            raw.replace(b"contents: read", b"contents: write", 1),
            raw.replace(b"SOURCE_PROBE_OFFLINE_CHECKOUT: sparse", b"SOURCE_PROBE_OFFLINE_CHECKOUT: invalid", 1),
            raw.replace(b"17 */6 * * *", b"18 */6 * * *", 1),
            raw.replace(b"github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'",
                        b"github.event_name == 'push'", 1),
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            for i, mutant in enumerate(mutants):
                with self.subTest(mutation=i):
                    self.assertNotEqual(mutant, raw)
                    p.write_bytes(mutant)
                    with self.assertRaises(ValueError):
                        c.commands(Path(tmp))

    def test_pinned_report_binding_rejects_other_workflow_digests(self):
        reports = self.reports()
        commands = c.commands(ROOT)
        for digest in (c.PROMOTED_WORKFLOW_SHA256, c.PINNED_WORKFLOW_SHA256):
            for report in reports.values():
                report["workflow_sha256"] = digest
            if digest == c.PINNED_WORKFLOW_SHA256:
                self.assertTrue(c.compare_trials(
                    reports, commands, "rev", digest
                )["reported_parity_all_four"])
                with self.assertRaises(ValueError):
                    c.compare_trials(reports, commands, "rev", c.PROMOTED_WORKFLOW_SHA256)
            else:
                with self.assertRaises(ValueError):
                    c.compare_trials(reports, commands, "rev", c.PINNED_WORKFLOW_SHA256)

    def test_artifact_exact_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); reports=self.reports()
            for (trial,mode),r in reports.items():
                target=root/f"source-probe-checkout-{mode}-{trial}"; target.mkdir()
                (target/"report.json").write_text(json.dumps(r))
            self.assertEqual(c.read_trial_reports(root),reports)
            (root/"source-probe-checkout-full-1"/"extra").touch()
            with self.assertRaises(ValueError): c.read_trial_reports(root)

if __name__=="__main__": unittest.main()
