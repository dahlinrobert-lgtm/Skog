"""Synthetic index binding only; no actual keys or provider artifacts."""
from dataclasses import asdict
import copy
import hashlib
import unittest

from scripts import source_acquisition_snapshot_manifest_g1 as m
from test_source_acquisition_snapshot_manifest_g0 import fixture, wire


def digest(b):
    return hashlib.sha256(b).hexdigest()


def specimen():
    p = fixture()
    s = p["snapshot"]
    ix, arc, sig = s["object_roster"]
    arc["signature_object_id"] = "fixture-archive-sig"
    p["package_claims"][0]["signature_object_id"] = "fixture-archive-sig"
    s["object_roster"].append(dict(sig, object_id="fixture-archive-sig", exact_name="fixture-archive.sig"))
    p["trust_claims"][0]["revocation_status"] = "claimed_current"
    identity = {k: v for k, v in s.items() if k not in ("observed_at_utc_epoch", "object_roster")}
    index = dict(schema="fixture-index-v1", fixture_scope="synthetic_only.invalid",
                 identity=identity, index_object_id="fixture-index",
                 entries=copy.deepcopy(p["package_claims"]))
    sig = dict(schema="fixture-signature-envelope-not-crypto-v1", fixture_scope="synthetic_only.invalid",
               identity=copy.deepcopy(identity), subject_object_id="fixture-index",
               signature_object_id="fixture-sig", covered_sha256="",
               signer_full_fingerprint="b"*40, policy_id="fixture-policy", signed_at_utc_epoch=90)
    w = dict(schema="fixture-g1-witness-v1", fixture_scope="synthetic_only.invalid",
             claims_sha256="", signature_sha256="", index_review_actor="fixture-index-reviewer",
             anchor_review_actor="fixture-independent-anchor-reviewer",
             anchor_review=dict(anchor_reference="fixture-anchor", status="fixture-current",
                                reviewed_at_utc_epoch=100), observations=[])
    return p, index, sig, w


def bind(p, index, sig, w, coverage=True):
    ib = wire(index)
    ih = digest(ib)
    if coverage:
        sig["covered_sha256"] = ih
    sb = wire(sig)
    sh = digest(sb)
    ix, _, si = p["snapshot"]["object_roster"][:3]
    ix.update(claimed_sha256=ih, claimed_size_bytes=len(ib))
    si.update(claimed_sha256=sh, claimed_size_bytes=len(sb))
    p["index_claims"][0]["claimed_sha256"] = ih
    pb = wire(p)
    w.update(claims_sha256=digest(pb), signature_sha256=sh)
    w["observations"] = [
        dict(witness_id=wid, fixture_scope="synthetic_only.invalid", role=role,
             subject_object_id=subject, snapshot_id="fixture-snapshot", bound_sha256=h,
             signer_full_fingerprint="b"*40, policy_id="fixture-policy", observation_kind=kind,
             result="fixture-consistent", observed_at_utc_epoch=p["snapshot"]["observed_at_utc_epoch"])
        for wid, role, subject, h, kind in (
            ("fixture-index-witness", "fixture-index-review", "fixture-index", ih, "fixture-index-coverage"),
            ("fixture-anchor-witness", "fixture-anchor-review", "fixture-sig", sh, "fixture-anchor-status"),
        )
    ]
    return pb, ib, sb, wire(w)


class G1Tests(unittest.TestCase):
    def assert_hold(self, args, reason=None, positive=False):
        result = m.inspect_index(*args)
        self.assertEqual(result.classification, "SYNTHETIC_G1_PASS" if positive else "REJECTED")
        self.assertEqual(result.decision, "HOLD")
        if reason:
            self.assertEqual(result.reason, reason)
        for k, v in asdict(result).items():
            if k not in ("classification", "decision", "reason"):
                self.assertIs(v, False, k)

    def test_positive_never_actual(self):
        self.assert_hold(bind(*specimen()), "FIXTURE_INDEX_TRUST_CONSISTENCY_ONLY", True)

    def test_g0_predecessor_required(self):
        p, i, s, w = specimen()
        p["fixture_scope"] = "actual.example"
        self.assert_hold(bind(p, i, s, w), "HOLD_SCOPE")

    def test_original_claim_bytes_bound(self):
        p, i, s, w = bind(*specimen())
        self.assert_hold((p+b" ", i, s, w), "HOLD_EVIDENCE")

    def test_index_exact_bytes_bound(self):
        p, i, s, w = bind(*specimen())
        self.assert_hold((p, i+b" ", s, w), "HOLD_INDEX")

    def test_signature_exact_bytes_bound(self):
        p, i, s, w = bind(*specimen())
        self.assert_hold((p, i, s+b" ", w), "HOLD_INDEX")

    def test_mixed_identity_rebound(self):
        for k in ("snapshot_id", "channel", "repository", "architecture", "immutable_identity_value"):
            p, i, s, w = specimen()
            i["identity"][k] = "fixture-other"
            with self.subTest(k=k):
                self.assert_hold(bind(p, i, s, w), "HOLD_INDEX")

    def test_wrong_signature_subject_even_rebound(self):
        p, i, s, w = specimen()
        s["subject_object_id"] = "fixture-archive"
        self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_wrong_signature_digest_even_rebound(self):
        p, i, s, w = specimen()
        s["covered_sha256"] = "f"*64
        self.assert_hold(bind(p, i, s, w, coverage=False), "HOLD_TRUST")

    def test_wrong_signature_snapshot_even_rebound(self):
        p, i, s, w = specimen()
        s["identity"]["immutable_identity_value"] = "fixture-other"
        self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_unknown_signer(self):
        p, i, s, w = specimen()
        p["trust_claims"][0]["signer_full_fingerprint"] = "c"*40
        p["index_claims"][0]["signer_full_fingerprint"] = "c"*40
        s["signer_full_fingerprint"] = "c"*40
        self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_revocation_unknown_or_revoked(self):
        for state in ("unknown", "claimed_revoked"):
            p, i, s, w = specimen()
            p["trust_claims"][0]["revocation_status"] = state
            self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_fake_anchor(self):
        p, i, s, w = specimen()
        p["trust_claims"][0]["anchor_reference"] = "fixture-injected"
        w["anchor_review"]["anchor_reference"] = "fixture-injected"
        self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_stale_anchor_status(self):
        p, i, s, w = specimen()
        w["anchor_review"]["reviewed_at_utc_epoch"] = 99
        self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_invalid_signature_time(self):
        for at in (0, 101, 201):
            p, i, s, w = specimen()
            s["signed_at_utc_epoch"] = at
            self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_expired_at_observation(self):
        p, i, s, w = specimen()
        p["snapshot"]["observed_at_utc_epoch"] = 201
        w["anchor_review"]["reviewed_at_utc_epoch"] = 201
        self.assert_hold(bind(p, i, s, w), "HOLD_TRUST")

    def test_same_reviewer(self):
        p, i, s, w = specimen()
        w["anchor_review_actor"] = w["index_review_actor"]
        self.assert_hold(bind(p, i, s, w), "HOLD_INDEPENDENCE")

    def test_missing_extra_or_mutated_members(self):
        for mode in ("missing", "extra", "modified", "bool_epoch"):
            p, i, s, w = specimen()
            if mode == "missing":
                i["entries"] = []
            elif mode == "extra":
                i["entries"].append(copy.deepcopy(i["entries"][0]))
            elif mode == "modified":
                i["entries"][0]["upstream_version"] = "2.0"
            else:
                i["entries"][0]["epoch"] = False
            with self.subTest(mode=mode):
                self.assert_hold(bind(p, i, s, w), "HOLD_INDEX")

    def test_index_id_list_not_enough(self):
        p, i, s, w = specimen()
        p["index_claims"][0]["entry_ids"] = ["fixture-missing"]
        self.assert_hold(bind(p, i, s, w), "HOLD_INDEX")

    def test_shared_index_signature_denied(self):
        p, i, s, w = specimen()
        p["snapshot"]["object_roster"][1]["signature_object_id"] = "fixture-sig"
        self.assert_hold(bind(p, i, s, w), "HOLD_INDEX")

    def test_unverified_witness_bound_to_wrong_digest(self):
        import json
        p, i, s, w = bind(*specimen())
        raw = json.loads(w)
        raw["observations"][0]["bound_sha256"] = "0"*64
        self.assert_hold((p,i,s,wire(raw)), "HOLD_TRUST")

    def test_missing_witness(self):
        import json
        p, i, s, w = bind(*specimen())
        raw = json.loads(w)
        raw["observations"].pop()
        self.assert_hold((p,i,s,wire(raw)), "HOLD_EVIDENCE")

    def test_authority_injection(self):
        p, i, s, w = specimen()
        w["actual_index_verified"] = True
        self.assert_hold(bind(p,i,s,w), "HOLD_EVIDENCE")

    def test_total_size_limit(self):
        p,i,s,w = bind(*specimen())
        self.assert_hold((p,i,s,w+b" "*65536), "HOLD_LIMIT")

    def test_duplicate_keys_and_invalid_types(self):
        p,i,s,w = bind(*specimen())
        for data in (b'{"x":1,"x":2}', b'NaN', b'\xff', None, bytearray(w)):
            with self.subTest(data=data):
                self.assert_hold((p,i,s,data), "HOLD_SCHEMA")

    def test_depth_and_string_limits(self):
        p,i,s,w = bind(*specimen())
        for data in (b'['*13+b'0'+b']'*13, wire({"x":"x"*513})):
            self.assert_hold((p,i,s,data), "HOLD_LIMIT")

    def test_no_graph_or_archive_verification(self):
        p,i,s,w = specimen()
        p["roots"] = ["fixture-not-present"]
        # G1 can pass with a dangling root: G2/G3 must reject it.
        self.assert_hold(bind(p,i,s,w), positive=True)
