"""Pure fixture tests: package evidence is not verified real archives."""
import copy
from dataclasses import asdict
import json
import unittest

from scripts import source_acquisition_snapshot_manifest_g2 as m
from test_source_acquisition_snapshot_manifest_g1 import specimen, bind, digest, wire


def setup(count=1):
    p, i, s, w = specimen()
    roster = p["snapshot"]["object_roster"]
    for k in range(1, count):
        q = copy.deepcopy(p["package_claims"][0])
        q.update(entry_id=f"fixture-entry-{k}", name=f"fixture-package-{k}",
                 archive_object_id=f"fixture-archive-{k}", signature_object_id=f"fixture-archive-sig-{k}",
                 dependency_specs=[])
        p["package_claims"].append(q)
        roster.extend([dict(roster[1], object_id=q["archive_object_id"],
                            exact_name=f"fixture-package-{k}.tar", signature_object_id=q["signature_object_id"]),
                       dict(roster[3], object_id=q["signature_object_id"], exact_name=f"fixture-package-{k}.sig")])
    pairs = []
    for q in p["package_claims"]:
        obj = next(o for o in roster if o["object_id"] == q["archive_object_id"])
        a = dict(schema="fixture-archive-envelope-not-an-archive-v1", fixture_scope="synthetic_only.invalid",
                 identity=copy.deepcopy(i["identity"]), index_object_id="fixture-index",
                 package_identity={k:q[k] for k in ("entry_id","name","epoch","upstream_version","pkgrel",
                                                  "architecture","archive_object_id")},
                 exact_name=obj["exact_name"], payload="fixture-content")
        t = dict(s, identity=copy.deepcopy(s["identity"]), subject_object_id=q["archive_object_id"],
                 signature_object_id=q["signature_object_id"])
        pairs.append((a,t))
    return p,i,s,w,pairs


def pack(p,i,s,w,pairs, coverage=True):
    roster = {o["object_id"]:o for o in p["snapshot"]["object_roster"]}
    raw = []
    observations = []
    for q,(a,t) in zip(p["package_claims"], pairs):
        ab=wire(a)
        ah=digest(ab)
        if coverage:
            t["covered_sha256"]=ah
        sb=wire(t)
        sh=digest(sb)
        q["claimed_sha256"]=ah
        roster[q["archive_object_id"]].update(claimed_sha256=ah,claimed_size_bytes=len(ab))
        roster[q["signature_object_id"]].update(claimed_sha256=sh,claimed_size_bytes=len(sb))
        raw.append((ab,sb))
        observations.append(dict(signature_sha256=sh, archive_observation=dict(
            witness_id=q["entry_id"], fixture_scope="synthetic_only.invalid", role="fixture-package-review",
            subject_object_id=q["archive_object_id"], snapshot_id="fixture-snapshot", bound_sha256=ah,
            signer_full_fingerprint="b"*40, policy_id="fixture-policy",
            observation_kind="fixture-archive-coverage", result="fixture-consistent",
            observed_at_utc_epoch=p["snapshot"]["observed_at_utc_epoch"])))
    i["entries"]=copy.deepcopy(p["package_claims"])
    p["index_claims"][0]["entry_ids"]=[q["entry_id"] for q in p["package_claims"]]
    prev=bind(p,i,s,w)
    witness=dict(schema="fixture-g2-witness-v1", fixture_scope="synthetic_only.invalid",
                 predecessor_sha256=[digest(b) for b in prev], package_review_actor="fixture-package-reviewer",
                 observations=observations)
    return (*prev,tuple(raw),wire(witness))


class G2Tests(unittest.TestCase):
    def check(self, args, reason=None, ok=False):
        result=m.inspect_packages(*args)
        self.assertEqual(result.classification,"SYNTHETIC_G2_PASS" if ok else "REJECTED")
        self.assertEqual(result.decision,"HOLD")
        if reason:
            self.assertEqual(result.reason,reason)
        for k,v in asdict(result).items():
            if k not in ("classification","decision","reason"):
                self.assertIs(v,False,k)

    def test_one_and_two_exact_entries(self):
        for count in (1,2):
            self.check(pack(*setup(count)), "FIXTURE_PACKAGE_BINDING_ONLY", True)

    def test_dangling_root_is_still_not_closure(self):
        p,i,s,w,pairs=setup()
        p["roots"]=["fixture-missing"]
        self.check(pack(p,i,s,w,pairs),ok=True)

    def test_source_claim_not_provenance(self):
        p,i,s,w,pairs=setup()
        p["package_claims"][0]["source_identity"]="fixture-other-source"
        self.check(pack(p,i,s,w,pairs),ok=True)

    def test_g1_predecessor_fail(self):
        a=list(pack(*setup()))
        a[1]+=b" "
        self.check(a,"HOLD_INDEX")

    def test_archive_byte_change(self):
        a=list(pack(*setup()))
        ab,sb=a[4][0]
        a[4]=((ab+b" ",sb),)
        self.check(a,"HOLD_PACKAGE")

    def test_signature_byte_change(self):
        a=list(pack(*setup()))
        ab,sb=a[4][0]
        a[4]=((ab,sb+b" "),)
        self.check(a,"HOLD_PACKAGE")

    def test_missing_extra_reordered_pair(self):
        a=list(pack(*setup(2)))
        pairs=a[4]
        for x in (pairs[:1],pairs+(pairs[0],),pairs[::-1]):
            a[4]=x
            self.check(a,"HOLD_PACKAGE")

    def test_wrong_package_identity_even_rebound(self):
        for key,value in (("name","fixture-other"),("upstream_version","2.0"),("pkgrel","2"),
                          ("entry_id","fixture-other"),("epoch",1),("architecture","fixture-other"),
                          ("archive_object_id","fixture-other")):
            p,i,s,w,pairs=setup()
            pairs[0][0]["package_identity"][key]=value
            with self.subTest(key=key):
                self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")

    def test_bool_epoch_denied(self):
        p,i,s,w,pairs=setup()
        pairs[0][0]["package_identity"]["epoch"]=False
        self.check(pack(p,i,s,w,pairs),"HOLD_SCHEMA")

    def test_archive_snapshot_index_name_payload(self):
        for key,value in (("identity",{"snapshot_id":"fixture-other"}),
                          ("index_object_id","fixture-other"),("exact_name","fixture-other"),
                          ("payload","real-data"),("fixture_scope","actual.example")):
            p,i,s,w,pairs=setup()
            pairs[0][0][key]=value
            self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")

    def test_digest_coverage_mismatch_rebound(self):
        p,i,s,w,pairs=setup()
        pairs[0][1]["covered_sha256"]="f"*64
        self.check(pack(p,i,s,w,pairs,coverage=False),"HOLD_TRUST")

    def test_signer_subject_policy_snapshot_rebound(self):
        for key,value in (("signer_full_fingerprint","c"*40),("subject_object_id","fixture-index"),
                          ("signature_object_id","fixture-other"),("policy_id","fixture-other"),
                          ("identity",{"snapshot_id":"fixture-other"})):
            p,i,s,w,pairs=setup()
            pairs[0][1][key]=value
            self.check(pack(p,i,s,w,pairs),"HOLD_TRUST")

    def test_signature_time_and_bool(self):
        for at,why in ((0,"HOLD_TRUST"),(101,"HOLD_TRUST"),(False,"HOLD_SCHEMA")):
            p,i,s,w,pairs=setup()
            pairs[0][1]["signed_at_utc_epoch"]=at
            self.check(pack(p,i,s,w,pairs),why)

    def test_archive_roster_wrong_role_or_relation(self):
        p,i,s,w,pairs=setup()
        p["snapshot"]["object_roster"][1]["object_role"]="signature"
        self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")
        p,i,s,w,pairs=setup()
        p["snapshot"]["object_roster"][1]["signature_object_id"]=None
        self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")

    def test_unused_roster_object(self):
        p,i,s,w,pairs=setup()
        p["snapshot"]["object_roster"].append(dict(p["snapshot"]["object_roster"][3],
            object_id="fixture-extra-sig",exact_name="fixture-extra.sig"))
        self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")

    def test_shared_archive_signature(self):
        p,i,s,w,pairs=setup(2)
        q=p["package_claims"][1]
        q["signature_object_id"]=p["package_claims"][0]["signature_object_id"]
        p["snapshot"]["object_roster"][-2]["signature_object_id"]=q["signature_object_id"]
        # Reused signature roster cannot bind both distinct signature bytes.
        self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")

    def test_witness_predecessor_and_signature_digest(self):
        for key in ("predecessor_sha256","signature_sha256"):
            a=list(pack(*setup()))
            w=json.loads(a[5])
            if key=="predecessor_sha256":
                w[key][3]="0"*64
            else:
                w["observations"][0][key]="0"*64
            a[5]=wire(w)
            self.check(a,"HOLD_EVIDENCE")

    def test_witness_wrong_archive_and_missing(self):
        for mode in ("wrong","missing"):
            a=list(pack(*setup()))
            w=json.loads(a[5])
            if mode=="wrong":
                w["observations"][0]["archive_observation"]["subject_object_id"]="fixture-other"
            else:
                w["observations"]=[]
            a[5]=wire(w)
            self.check(a,"HOLD_EVIDENCE")

    def test_witness_actor_not_index_actor(self):
        a=list(pack(*setup()))
        w=json.loads(a[5])
        w["package_review_actor"]="fixture-index-reviewer"
        a[5]=wire(w)
        self.check(a,"HOLD_INDEPENDENCE")

    def test_authority_injection_and_source_attestation(self):
        a=list(pack(*setup()))
        w=json.loads(a[5])
        w["actual_package_verified"]=True
        a[5]=wire(w)
        self.check(a,"HOLD_EVIDENCE")
        p,i,s,w,pairs=setup()
        pairs[0][0]["source_identity"]="fixture-source"
        self.check(pack(p,i,s,w,pairs),"HOLD_PACKAGE")

    def test_duplicate_keys_and_invalid_bytes(self):
        a=list(pack(*setup()))
        for w in (b'{"x":1,"x":2}',b'NaN',b'\xff',None,bytearray(a[5])):
            a[5]=w
            self.check(a,"HOLD_SCHEMA")

    def test_limits(self):
        a=list(pack(*setup()))
        for w in (b" "*65537,b"["*13+b"0"+b"]"*13,wire({"x":"x"*513})):
            a[5]=w
            self.check(a,"HOLD_LIMIT")

    def test_pair_shape_and_count(self):
        a=list(pack(*setup()))
        p=a[4]
        for v,reason in ((list(p),"HOLD_SCHEMA"),(p*33,"HOLD_LIMIT"),((),"HOLD_LIMIT"),
                         ((p[0][0],),"HOLD_SCHEMA"),((list(p[0]),),"HOLD_SCHEMA")):
            a[4]=v
            self.check(a,reason)


if __name__ == "__main__":
    unittest.main()
