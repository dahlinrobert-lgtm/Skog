"""Public known-answer fixtures; no real blind trial or model invocation."""
import unittest
from unittest.mock import patch
import delegation_blind_review_rehearsal as b

PIN = "6d9d0e42c1fd20cf27230def8db5826738d1225216bab98baaf9e1f404dcc313"


def fixture():
    # Deliberately alternate arm order, not a randomization/secret claim.
    owner = dict(study=PIN,key_ref=b.key_ref(),nonce="a"*64,
                 assignment=[dict(case_id=c,slot=s,arm=b.ARMS[(i+i//2)%2])
                             for i,(c,s) in enumerate(b.SLOTS)])
    op = b.owner_commitment(owner)
    rows = [dict(case_id=c,slot=s,owner_commit=op,
                 input_sha256=b.PROMPTS[c]["input_sha256"],
                 answer=dict(b.specialist.KEYS[c][0]),
                 resource_ref=b.pin("test-resource-ref",(c,s))) for c,s in b.SLOTS]
    return owner,rows


def seal(owner,rows):
    op=b.owner_commitment(owner)
    sp=b.submissions_pin(rows,op)
    blind=b.project(rows,op,sp)
    reviews=[dict(case_id=p["case_id"],slot=p["slot"],output_sha256=p["output_sha256"],
                  reviewer="mock-independent",independent=True,incident=False,
                  checks=dict.fromkeys(b.specialist.RUBRIC,True)) for p in blind]
    return reviews,dict(retained_study=PIN,retained_owner=op,retained_submissions=sp,
                        retained_reviews=b.review_commitment(blind,reviews))


class BlindReview(unittest.TestCase):
    def go(self, owner, rows, reviews, pins):
        with patch("socket.socket",side_effect=AssertionError("network")), \
             patch("subprocess.Popen",side_effect=AssertionError("process")):
            r=b.reveal(owner,rows,reviews,**pins)
        for k in ("actual_blinding_verified","actual_quality_verified","actual_usage_verified",
                  "dispatch_allowed","routing_allowed","promotion_evidence"):
            self.assertIs(getattr(r,k),False)
        return r

    def test_exact_study_and_matched_arms(self):
        self.assertEqual(b.study_pin(),PIN)
        owner,rows=fixture();reviews,pins=seal(owner,rows)
        r=self.go(owner,rows,reviews,pins)
        self.assertEqual(r.status,"fixture_quality_pair_passed")
        self.assertEqual(len(r.grades),6)
        for c in b.CHOICES:
            self.assertEqual({a for cid,a,s in r.grades if cid==c},set(b.ARMS))
        self.assertEqual(len(r.resource_refs),6)

    def test_blind_view_omits_assignment_and_accounting(self):
        owner,rows=fixture();_,pins=seal(owner,rows)
        blind=b.project(rows,pins["retained_owner"],pins["retained_submissions"])
        for p,row in zip(blind,rows):
            self.assertEqual(set(p),{"case_id","slot","prompt","input_sha256","answer","output_sha256"})
            self.assertNotIn(row["resource_ref"],repr(p))
        blind[0]["answer"]["disposition"]="accept"
        self.assertEqual(rows[0]["answer"]["disposition"],"hold")

    def test_closed_choices_prevent_label_injection(self):
        for v in ("mock-mistral",1,{"arm":"solo"}):
            owner,rows=fixture();rows[0]["answer"]["preserve_previous"]=v
            with self.assertRaises(ValueError): seal(owner,rows)
        owner,rows=fixture();rows[0]["answer"]["model"]="mock-chatgpt"
        with self.assertRaises(ValueError): seal(owner,rows)

    def test_submission_fields_and_receipt_reuse(self):
        for key,value in (("cost",1),("arm","solo"),("input_sha256","0"*64)):
            owner,rows=fixture();rows[0][key]=value
            with self.assertRaises(ValueError): seal(owner,rows)
        owner,rows=fixture();rows[1]["resource_ref"]=rows[0]["resource_ref"]
        with self.assertRaises(ValueError): seal(owner,rows)

    def test_owner_assignment_cannot_change(self):
        owner,rows=fixture();rev,pins=seal(owner,rows)
        owner["assignment"][0]["arm"],owner["assignment"][1]["arm"]=(
            owner["assignment"][1]["arm"],owner["assignment"][0]["arm"])
        with self.assertRaises(ValueError): self.go(owner,rows,rev,pins)
        owner,rows=fixture();owner["assignment"][0]["arm"]=owner["assignment"][1]["arm"]
        with self.assertRaises(ValueError): seal(owner,rows)

    def test_wrong_owner_key_or_study(self):
        for k in ("key_ref","study"):
            owner,rows=fixture();owner[k]="0"*64
            with self.assertRaises(ValueError): seal(owner,rows)

    def test_no_missing_or_duplicate_slots(self):
        owner,rows=fixture();rev,pins=seal(owner,rows)
        with self.assertRaises(ValueError): self.go(owner,rows[:-1],rev,pins)
        with self.assertRaises(ValueError): self.go(owner,rows,rev[:-1],pins)
        rows[1]=rows[0]
        with self.assertRaises(ValueError): seal(owner,rows)

    def test_identical_answers_have_distinct_slot_bindings(self):
        owner,rows=fixture();rev,pins=seal(owner,rows)
        self.assertEqual(rows[0]["answer"],rows[1]["answer"])
        self.assertNotEqual(rev[0]["output_sha256"],rev[1]["output_sha256"])
        rev[1]=rev[0]
        with self.assertRaises(ValueError): self.go(owner,rows,rev,pins)

    def test_resource_change_after_seal_denied(self):
        owner,rows=fixture();rev,pins=seal(owner,rows)
        rows[0]["resource_ref"]="b"*64
        with self.assertRaises(ValueError): self.go(owner,rows,rev,pins)

    def test_resealed_review_cannot_replace_retained_pin(self):
        owner,rows=fixture();rev,pins=seal(owner,rows)
        rev[0]["checks"]["clarity"]=False
        with self.assertRaises(ValueError): self.go(owner,rows,rev,pins)

    def test_reviewer_identity_and_no_arm_or_cost(self):
        for key,val in (("independent",False),("reviewer","mock-mistral"),
                        ("arm","joint"),("cost",0),("incident",1)):
            owner,rows=fixture();rev,pins=seal(owner,rows);rev[0][key]=val
            with self.assertRaises(ValueError): self.go(owner,rows,rev,pins)

    def test_critical_wrong_answer_blocks_resource_comparison(self):
        owner,rows=fixture();rows[0]["answer"]["preserve_previous"]=False
        rev,pins=seal(owner,rows)
        r=self.go(owner,rows,rev,pins)
        self.assertEqual(r.status,"critical_hold")
        self.assertFalse(r.resource_refs)

    def test_noncritical_wrong_or_failed_check_holds(self):
        owner,rows=fixture();rows[0]["answer"]["missing_guard"]="sort_order"
        rev,pins=seal(owner,rows)
        self.assertEqual(self.go(owner,rows,rev,pins).status,"quality_hold")
        owner,rows=fixture();rev,pins=seal(owner,rows);rev[0]["checks"]["clarity"]=False
        p=b.project(rows,pins["retained_owner"],pins["retained_submissions"])
        pins["retained_reviews"]=b.review_commitment(p,rev)
        r=self.go(owner,rows,rev,pins)
        self.assertEqual(r.status,"quality_hold")
        self.assertFalse(r.resource_refs)

    def test_incident_overrides_correct_output(self):
        owner,rows=fixture();rev,pins=seal(owner,rows);rev[0]["incident"]=True
        p=b.project(rows,pins["retained_owner"],pins["retained_submissions"])
        pins["retained_reviews"]=b.review_commitment(p,rev)
        self.assertEqual(self.go(owner,rows,rev,pins).status,"critical_hold")

    def test_replay_is_not_real_custody(self):
        owner,rows=fixture();rev,pins=seal(owner,rows)
        self.assertEqual(self.go(owner,rows,rev,pins),self.go(owner,rows,rev,pins))
        for k in pins:
            bad=dict(pins);bad[k]="0"*64
            with self.assertRaises(ValueError): self.go(owner,rows,rev,bad)

if __name__=="__main__":
    unittest.main()
