"""Synthetic archives only; no extraction, network or live permission."""
import io
import json
import socket
import stat
import unittest
import warnings
import zipfile
from dataclasses import replace
from unittest.mock import patch

from scripts import rewetting_pilot_artifact_review as reviewer
from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_plan_only as gen

REV = "a"*40
RUN = "123"
ATTEMPT = "1"
ARTIFACT = "456"


def baseline():
    plan = gate.canonical_plan(REV)
    evidence = gen.canonical_json({
        "schema":"rewetting-pilot-plan-only-evidence-v1","status":"plan_only",
        "repository":gen.REPOSITORY,"ref":gen.REF,"checkout_revision":REV,
        "workflow_revision":REV,"workflow_ref":f"{gen.REPOSITORY}/{gen.WORKFLOW}@{gen.REF}",
        "run_id":RUN,"run_attempt":ATTEMPT,"runner_environment":"github-hosted",
        "runner_os":"Linux","runner_arch":"X64","python_version":"3.12.16",
        "checkout_clean_tracked_and_nonignored":True,
        "environment_override_present":{key:False for key in gen.OVERRIDES},
        "plan_sha256":gen.sha256(plan),"plan_bytes":len(plan),
        "owner_approval_verified":False,"runner_egress_verified":False,
        "source_dns_checked":False,"source_tls_checked":False,"live_enabled":False,
        "source_contact_performed":False,"publication_performed":False,
        "source_completeness":"unknown","source_freshness":"unknown",
    })
    return {"plan.json":plan,"evidence.json":evidence}


def pack(files, extra=()):
    members = dict(files)
    members.setdefault("SHA256SUMS","".join(f"{gen.sha256(files[n])}  {n}\n"
                               for n in ("evidence.json","plan.json")).encode("ascii"))
    out = io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,value in list(members.items())+list(extra):
            z.writestr(name,value)
    return out.getvalue()


def expected(raw, plan=None):
    return reviewer.Expected(REV,RUN,ATTEMPT,ARTIFACT,len(raw),gen.sha256(raw),
                             gen.sha256(baseline()["plan.json"] if plan is None else plan))


class ArtifactReviewTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard = patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def verify(self, files=None, extra=(), **changes):
        raw = pack(baseline() if files is None else files, extra)
        return reviewer.review(raw,replace(expected(raw),**changes))

    def test_exact_receipt_never_authorizes(self):
        result = self.verify()
        self.assertEqual(result["status"],"plan_artifact_verified")
        self.assertEqual(result["artifact_id"],ARTIFACT)
        for flag in ("execution_allowed","live_enabled","publication_allowed",
                     "runner_egress_verified","trusted_owner_approval_verified"):
            self.assertIs(result[flag],False)
        self.assertEqual(len(result["required_before_execution"]),3)

    def test_archive_byte_and_digest_mismatch(self):
        raw=pack(baseline())
        for e in (replace(expected(raw),archive_bytes=len(raw)+1),
                  replace(expected(raw),archive_sha256="b"*64)):
            with self.assertRaises(reviewer.ReviewRejected):
                reviewer.review(raw,e)

    def test_expected_identity_mismatch(self):
        for fields in ({"run_id":"999"},{"run_attempt":"2"},{"revision":"b"*40},
                       {"plan_sha256":"b"*64}):
            with self.subTest(fields=fields),self.assertRaises(reviewer.ReviewRejected):
                self.verify(**fields)

    def test_invalid_expected_context(self):
        raw=pack(baseline())
        for fields in ({"artifact_id":"0"},{"archive_bytes":True},{"archive_bytes":65537},
                       {"revision":"main"},{"archive_sha256":"bad"}):
            with self.subTest(fields=fields),self.assertRaises(reviewer.ReviewRejected):
                replace(expected(raw),**fields)

    def test_extra_traversal_and_duplicate_members(self):
        for name in ("other.txt","../plan.json","/plan.json","dir/","plan.json"):
            with self.subTest(name=name),warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with self.assertRaises(reviewer.ReviewRejected):
                    self.verify(extra=((name,b"x"),))

    def test_symlink_entry_rejected(self):
        f=baseline()
        link=zipfile.ZipInfo("evidence.json")
        link.create_system=3
        link.external_attr=(stat.S_IFLNK|0o777)<<16
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as archive:
            archive.writestr(link,f["evidence.json"])
            archive.writestr("plan.json",f["plan.json"])
            archive.writestr("SHA256SUMS",b"fixture")
        raw=out.getvalue()
        with self.assertRaisesRegex(reviewer.ReviewRejected,"invalid_archive_member"):
            reviewer.review(raw,expected(raw))

    def test_oversized_member_rejected_even_with_small_zip(self):
        f=baseline()
        f["evidence.json"]=b"x"*4097
        with self.assertRaisesRegex(reviewer.ReviewRejected,"invalid_archive_member"):
            self.verify(f)

    def test_manifest_mismatch(self):
        f=baseline()
        f["SHA256SUMS"]=b"0"*156
        with self.assertRaisesRegex(reviewer.ReviewRejected,"manifest_mismatch"):
            self.verify(f)

    def test_plan_rehash_manipulation_rejected(self):
        f=baseline()
        obj=json.loads(f["plan.json"])
        obj["max_ids"]=501
        f["plan.json"]=gen.canonical_json(obj)
        ev=json.loads(f["evidence.json"])
        ev.update(plan_sha256=gen.sha256(f["plan.json"]),plan_bytes=len(f["plan.json"]))
        f["evidence.json"]=gen.canonical_json(ev)
        raw=pack(f)
        with self.assertRaisesRegex(reviewer.ReviewRejected,"canonical_plan_mismatch"):
            reviewer.review(raw,expected(raw,f["plan.json"]))

    def test_evidence_flags_identity_and_extra_fields_rejected(self):
        for changes in ({"live_enabled":True},{"owner_approval_verified":True},
                        {"runner_egress_verified":True},{"source_dns_checked":True},
                        {"publication_performed":True},{"source_contact_performed":0},
                        {"run_attempt":"2"},{"workflow_revision":"b"*40},
                        {"repository":"other/Skog"},{"source_freshness":"fresh"},
                        {"unexpected":"secret"},{"python_version":"3.11.0"}):
            with self.subTest(changes=changes):
                f=baseline()
                ev=json.loads(f["evidence.json"])
                f["evidence.json"]=gen.canonical_json({**ev,**changes})
                with self.assertRaises(reviewer.ReviewRejected):
                    self.verify(f)

    def test_override_presence_adds_review_requirement_no_authority(self):
        f=baseline()
        ev=json.loads(f["evidence.json"])
        ev["environment_override_present"]["HTTPS_PROXY"]=True
        f["evidence.json"]=gen.canonical_json(ev)
        result=self.verify(f)
        self.assertTrue(result["environment_overrides_present"])
        self.assertIn("resolve_reported_environment_overrides",result["required_before_execution"])
        self.assertFalse(result["execution_allowed"])

    def test_duplicate_evidence_key_rejected(self):
        f=baseline()
        f["evidence.json"]=b'{"status":"plan_only",'+f["evidence.json"][1:]
        with self.assertRaisesRegex(reviewer.ReviewRejected,"evidence_scope_mismatch"):
            self.verify(f)

    def test_invalid_zip(self):
        raw=b"not a zip"
        with self.assertRaisesRegex(reviewer.ReviewRejected,"invalid_zip"):
            reviewer.review(raw,expected(raw))


if __name__=="__main__":
    unittest.main()
