"""Offline inert artifact review; independent expected metadata and file bytes."""
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import socket
import unittest
from unittest.mock import patch
import zipfile

from scripts import rewetting_pilot_activation_candidate as candidate
from scripts import rewetting_pilot_activation_review as review
from scripts import rewetting_pilot_artifact_review as archive
from scripts import rewetting_pilot_plan_only as base

ROOT = Path(__file__).resolve().parents[1]


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()


class ReviewTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo", "socket", "create_connection"):
            guard = patch.object(socket, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.workflow = (ROOT/candidate.WORKFLOW).read_bytes()
        self.entrypoint = (ROOT/candidate.ENTRYPOINT).read_bytes()
        self.obj = {
            "schema":"rewetting-inert-activation-candidate-v1", "status":"inert_identity_observation_only",
            "repository":base.REPOSITORY,"ref":base.REF,"revision":"a"*40,
            "workflow":{"path":candidate.WORKFLOW,"git_blob_sha":blob(self.workflow),
                        "sha256":base.sha256(self.workflow),"bytes":len(self.workflow)},
            "entrypoint":{"path":candidate.ENTRYPOINT,"git_blob_sha":blob(self.entrypoint),
                          "sha256":base.sha256(self.entrypoint),"bytes":len(self.entrypoint)},
            "workflow_ref":f"{base.REPOSITORY}/{candidate.WORKFLOW}@{base.REF}",
            "run_id":"123","run_attempt":"1","runner_environment":"github-hosted",
            "runner_os":"Linux","runner_arch":"X64","python_version":"3.12.16",
            "environment_override_present":dict.fromkeys(base.OVERRIDES,False),
            "checkout_clean_tracked_and_nonignored":True,
            **dict.fromkeys(review.FALSE_FLAGS,False),
        }

    def pack(self, raw=None, manifest=None, extra=None):
        raw = base.canonical_json(self.obj) if raw is None else raw
        digest = base.sha256(raw)
        manifest = f"{digest}  candidate.json\n".encode() if manifest is None else manifest
        output = io.BytesIO()
        with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("candidate.json",raw)
            z.writestr("SHA256SUMS",manifest)
            if extra:
                z.writestr(*extra)
        zbytes=output.getvalue()
        exp=review.Expected("a"*40,"123","1","456",len(zbytes),base.sha256(zbytes),digest,
                            blob(self.workflow),blob(self.entrypoint))
        return zbytes,exp

    def check(self, raw=None, manifest=None, extra=None, **changes):
        z, e = self.pack(raw,manifest,extra)
        return review.review(z,replace(e,**changes),self.workflow,self.entrypoint)

    def test_exact_receipt_never_authorizes(self):
        result=self.check()
        self.assertEqual(result["status"],"inert_artifact_byte_reviewed")
        self.assertEqual(result["artifact_id"],"456")
        self.assertEqual(result["workflow"]["sha256"],base.sha256(self.workflow))
        for flag in review.FALSE_FLAGS+("inert_run_reusable_for_activation",):
            self.assertIs(result[flag],False)

    def test_independent_archive_and_candidate_digests(self):
        for changes in ({"archive_sha256":"b"*64},{"candidate_sha256":"c"*64},
                        {"archive_bytes":1}):
            with self.subTest(changes=changes),self.assertRaises(archive.ReviewRejected):
                self.check(**changes)

    def test_revision_and_run(self):
        for changes in ({"revision":"b"*40},{"run_id":"999"},{"run_attempt":"2"}):
            with self.subTest(changes=changes),self.assertRaises(archive.ReviewRejected):
                self.check(**changes)

    def test_independent_file_bytes(self):
        z,e=self.pack()
        for w,p in ((self.workflow+b"\n",self.entrypoint),(self.workflow,self.entrypoint+b"\n")):
            with self.assertRaises(archive.ReviewRejected):
                review.review(z,e,w,p)

    def test_rehashed_report_file_identity_rejected(self):
        for field in ("workflow","entrypoint"):
            old=self.obj[field].copy()
            for key,value in (("sha256","b"*64),("git_blob_sha","b"*40),("bytes",1),("path","other")):
                self.obj[field]={**old,key:value}
                with self.subTest(field=field,key=key),self.assertRaises(archive.ReviewRejected):
                    self.check()
            self.obj[field]=old

    def test_all_authority_escalations_rejected_even_rehashed(self):
        for flag in review.FALSE_FLAGS:
            self.obj[flag]=True
            with self.subTest(flag=flag),self.assertRaises(archive.ReviewRejected):
                self.check()
            self.obj[flag]=False

    def test_extra_missing_duplicate_and_noncanonical(self):
        raw=base.canonical_json(self.obj)
        for value in (raw+b"\n",b'{"status":"inert_identity_observation_only",'+raw[1:],
                      base.canonical_json({**self.obj,"extra":False}),
                      base.canonical_json({k:v for k,v in self.obj.items() if k!="actual_activation_run"})):
            with self.assertRaises(archive.ReviewRejected):
                self.check(raw=value)

    def test_override_presence_and_bad_types(self):
        self.obj["environment_override_present"]["HTTP_PROXY"]=True
        result=self.check()
        self.assertTrue(result["environment_overrides_present"])
        self.assertIn("resolve_reported_environment_overrides",result["required_before_execution"])
        self.obj["environment_override_present"]["HTTP_PROXY"]=1
        with self.assertRaises(archive.ReviewRejected):
            self.check()

    def test_manifest_and_extra_members(self):
        for kw in ({"manifest":b"invalid"},{"extra":("../escape",b"x")},
                   {"extra":("other.json",b"x")}):
            with self.assertRaises(archive.ReviewRejected):
                self.check(**kw)

    def test_symlink_member_rejected(self):
        entry=zipfile.ZipInfo("candidate.json")
        entry.create_system=3
        entry.external_attr=0o120777 << 16
        raw=base.canonical_json(self.obj)
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:
            z.writestr(entry,raw)
            z.writestr("SHA256SUMS",f"{base.sha256(raw)}  candidate.json\n")
        _,e=self.pack()
        data=out.getvalue()
        with self.assertRaises(archive.ReviewRejected):
            review.review(data,replace(e,archive_bytes=len(data),archive_sha256=base.sha256(data)),
                          self.workflow,self.entrypoint)

    def test_wrong_runner_or_python(self):
        for field,value in (("runner_os","Windows"),("runner_environment","self-hosted"),
                            ("python_version","3.13.1"),("checkout_clean_tracked_and_nonignored",1)):
            old=self.obj[field]
            self.obj[field]=value
            with self.assertRaises(archive.ReviewRejected):
                self.check()
            self.obj[field]=old

    def test_oversized_and_malformed_evidence(self):
        for value in (b"x"*(archive.MAX_MEMBER+1),b"null",b"not-json"):
            with self.assertRaises(archive.ReviewRejected):
                self.check(raw=value)


if __name__ == "__main__":
    unittest.main()
