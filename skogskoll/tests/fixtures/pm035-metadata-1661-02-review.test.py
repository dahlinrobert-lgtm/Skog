"""Offline derivation and fake transport tests; never dispatch this candidate."""
import ast
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).parent
M = runpy.run_path(str(ROOT / "pm035-metadata-1661-02-review.py"))
REV = "a" * 40


def adapter_module(raw):
    namespace = {"__name__": "pm035_inert_test"}
    exec(compile(raw, "sealed-adapter-offline", "exec"), namespace)
    return namespace


class Review02(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = (ROOT / M["BASELINE"]).read_bytes()
        cls.new = M["derive"](cls.baseline)
        cls.old_adapter, cls.old_payload = M["bootstrap"](cls.baseline)
        cls.new_adapter, cls.new_payload = M["bootstrap"](cls.new)
        cls.old = adapter_module(cls.old_adapter)
        cls.current = adapter_module(cls.new_adapter)

    def context(self, model=None):
        a = model or self.current
        return {**a["SCOPE_ENV"], "PM_HEAD": REV,
                "PM_WORKFLOW_SHA": REV, "PM_CONFIRM": "RUN-METADATA-ONLY:" + REV,
                "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
                "RUNNER_ENVIRONMENT": "github-hosted"}

    def test_exact_published_candidate(self):
        self.assertEqual(M["derive"](self.baseline), self.new)
        self.assertEqual(self.new, (ROOT / M["CANDIDATE"]).read_bytes())
        self.assertEqual((ROOT / M["BASELINE"]).read_bytes(), self.baseline)

    def test_baseline_drift_rejected(self):
        for raw in (self.baseline + b"\n", self.new, b"", bytearray(self.baseline)):
            with self.subTest(length=len(raw)), self.assertRaises(ValueError):
                M["derive"](raw)

    def test_exact_three_adapter_identity_changes(self):
        restored = self.new_adapter
        for a,b in (("PATH_02","PATH_01"),("ARCHIVE_02","ARCHIVE_01"),
                    ("SCHEMA_02","SCHEMA_01")):
            restored = M["replace_once"](restored, M[a].encode(), M[b].encode())
        self.assertEqual(restored, self.old_adapter)
        self.assertNotEqual(self.old["WORKFLOW"], self.current["WORKFLOW"])
        self.assertNotEqual(self.old["ARCHIVE"], self.current["ARCHIVE"])

    def test_transport_sources_byte_identical(self):
        self.assertEqual(self.new_payload, self.old_payload)
        self.assertEqual(self.current["decode_sources"](self.new_payload),
                         self.old["decode_sources"](self.old_payload))
        self.assertEqual(self.current["PINS"], self.old["PINS"])

    def test_owner_confirm_default_and_malformed_rejected(self):
        for value in ("DO-NOT-RUN", "", "RUN-METADATA-ONLY:", "RUN-METADATA-ONLY:"+"b"*40,
                      "RUN-METADATA-ONLY:"+REV+" "):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.current["validate_context"]({**self.context(), "PM_CONFIRM": value})
        self.assertEqual(self.current["validate_context"](self.context()), REV)

    def test_invocation_scope_and_retry_rejected(self):
        for name in self.current["SCOPE_ENV"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.current["validate_context"]({**self.context(), name: "wrong"})
        for name in ("PM_RUN", "PM_ATTEMPT"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.current["validate_context"]({**self.context(), name: "2"})
        for old, new in ((self.old, self.current), (self.current, self.old)):
            with self.assertRaises(ValueError):
                new["validate_context"](self.context(old))

    def test_rejected_context_never_reaches_host_or_transport(self):
        def forbidden(*args):
            self.fail("unexpected host or transport call")
        for changed in ({"PM_CONFIRM":"DO-NOT-RUN"},{"PM_RUN":"2"},{"PM_ATTEMPT":"2"},
                        {"PM_WORKFLOW_REF":self.old["SCOPE_ENV"]["PM_WORKFLOW_REF"]}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.current["stage"]({}, {**self.context(),**changed}, forbidden, forbidden)

    def test_scope_and_budget_preserved(self):
        for key in ("TARGET","OWNER","REF","SCOPE","UPLOAD_PIN","TRANSPORT_TIMEOUT",
                    "MAX_TOTAL","MAX_MANIFEST","MAX_ZIP","PREFIX","LIMITS","BLOCK_ENV","PINS"):
            self.assertEqual(self.current[key], self.old[key],key)
        text = self.new.decode("ascii")
        for token in ("default: DO-NOT-RUN","required: true","type: string",
                      "permissions: {}","runs-on: ubuntu-24.04","timeout-minutes: 5",
                      "archive: false","retention-days: 3","overwrite: false",
                      "if-no-files-found: error"):
            self.assertIn(token,text)
        self.assertEqual(text.count("uses:"),1)
        self.assertNotIn("actions/checkout",text)
        for trigger in ("push:", "pull_request:", "schedule:","workflow_run:"):
            self.assertNotIn(trigger,text)

    def test_new_archive_schema_no_authority(self):
        data = {self.current["PREFIX"][0]: b"SYNTHETIC"}
        for model, expected in ((self.old,M["SCHEMA_01"]),(self.current,M["SCHEMA_02"])):
            raw, result = model["pack"](data,2)
            self.assertEqual(result,"HOLD")
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                self.assertEqual(z.read(model["PREFIX"][0]),b"SYNTHETIC")
                manifest=json.loads(z.read(model["MANIFEST"]))
            self.assertEqual(manifest["schema"],expected)
            self.assertEqual(manifest["decision"],"HOLD")
            for key in ("acquisition_authorized","browser_authorized",
                        "source_authenticity_verified","custody_readback_verified"):
                self.assertIs(manifest[key],False)

    def test_synthetic_stage_partial_unique_archive(self):
        a = self.current
        sources = a["decode_sources"](self.new_payload)
        oldmask=os.umask(0o077)
        try:
            with tempfile.TemporaryDirectory() as td:
                root=Path(td).resolve()
                output=root/"output.txt"
                output.touch()
                def host(env):
                    self.assertEqual(env["PM_RUN"],"1")
                def fake_transport(source_dir,destination):
                    self.assertEqual({p.name:p.read_bytes() for p in source_dir.iterdir()},sources)
                    destination.mkdir(mode=0o700)
                    (destination/a["PREFIX"][0]).write_bytes(b"SYNTHETIC")
                    return 2
                env={**self.context(),"RUNNER_TEMP":str(root),"GITHUB_OUTPUT":str(output)}
                self.assertEqual(a["stage"](sources,env,host,fake_transport),"HOLD")
                self.assertEqual(len(list(root.rglob(M["ARCHIVE_02"]))),1)
                self.assertEqual(len(list(root.rglob(M["ARCHIVE_01"]))),0)
                self.assertIn("packaged=true",output.read_text())
                self.assertIn("transport=HOLD",output.read_text())
        finally:
            os.umask(oldmask)

    def test_bootstrap_static_syntax_and_description(self):
        text = self.new.decode("ascii")
        self.assertIn(M["DESCRIPTION_02"], text)
        self.assertIn(M["NAME_02"], text)
        code = text.split("<<'PM035_SEALED_PY'\n",1)[1].split("          PM035_SEALED_PY\n",1)[0]
        ast.parse("\n".join(line[10:] for line in code.splitlines()))
        run = text.split("        run: |\n",1)[1].split("      - name: Upload",1)[0]
        shell="\n".join(line[10:] for line in run.splitlines())
        subprocess.run(["bash","-n"],input=shell,text=True,check=True)
        ast.parse(self.new_adapter.decode("ascii"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
