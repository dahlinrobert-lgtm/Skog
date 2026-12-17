from dataclasses import replace
import hashlib
import json
import unittest

from scripts.sentinel_reference_selection_manifest import (
    MAX_BYTES, SyntheticCandidate, SyntheticQuota, freeze_synthetic_selection,
    verify_synthetic_selection,
)
from test_sentinel_reference_cohort_guard import row


def candidate(key, split="test", cls="negative_stable", stratum="forest", **changes):
    return SyntheticCandidate(row(key, split, cls, **changes), stratum)


def fixtures():
    return (
        candidate("dev", "development"), candidate("cal", "calibration"),
        candidate("pos", cls="positive_harvest"), candidate("neg"),
        candidate("duplicate", cls="positive_harvest", unit_id="unit-pos"),
        candidate("uncertain", cls="indeterminate"),
    )


def quotas(test=2):
    return (SyntheticQuota("development", "forest", 1),
            SyntheticQuota("calibration", "forest", 1),
            SyntheticQuota("test", "forest", test))


def sha(data):
    return hashlib.sha256(data).hexdigest()


class SelectionManifest(unittest.TestCase):
    def freeze(self, candidates=None, plan=None, seed=7, version="fixture-v1"):
        return freeze_synthetic_selection(fixtures() if candidates is None else candidates,
               quotas() if plan is None else plan, frame_version=version, seed=seed,
               confirm_synthetic=True)

    def verify(self, manifest, pin, candidates=None, plan=None, seed=7, version="fixture-v1"):
        return verify_synthetic_selection(manifest, expected_sha256=pin,
               candidates=fixtures() if candidates is None else candidates,
               quotas=quotas() if plan is None else plan, frame_version=version,
               seed=seed, confirm_synthetic=True)

    def test_frozen_fixture_pin(self):
        # Independent literal in the test, not a digest taken from the output.
        pin = "ec6d7202f6ae3d51e3b1fe27d0eb5fb64cecaab3830bd837090eabac596bb4ac"
        self.assertTrue(self.verify(self.freeze(), pin)["exact_rebuild_verified"])

    def test_exact_rebuild_and_no_real_authorization(self):
        manifest = self.freeze()
        result = self.verify(manifest, sha(manifest))
        self.assertTrue(result["exact_rebuild_verified"])
        self.assertFalse(result["real_reference_verified"])
        self.assertFalse(result["model_evaluation_authorized"])
        self.assertFalse(result["statistical_independence_verified"])

    def test_order_invariant(self):
        flipped = tuple(replace(c, row=replace(c.row,
                            acquisition_ids=tuple(reversed(c.row.acquisition_ids))))
                        for c in reversed(fixtures()))
        self.assertEqual(self.freeze(), self.freeze(flipped, tuple(reversed(quotas()))))

    def test_partition_and_group_atomicity(self):
        body = json.loads(self.freeze())
        selected, excluded = set(body["selected_row_ids"]), set(body["excluded_row_ids"])
        self.assertFalse(selected & excluded)
        self.assertEqual(selected | excluded, {c.row.row_id for c in fixtures()})
        self.assertEqual("pos" in selected, "duplicate" in selected)
        self.assertEqual(len([g for g in body["group_ledger"] if g["split"] == "test" and g["included"]]), 2)
        self.assertEqual(body["selected_audit"]["row_count"], len(selected))
        self.assertEqual(body["frame_audit"]["row_count"], len(fixtures()))

    def test_ranking_does_not_use_label(self):
        rows = list(fixtures())
        original = rows[3]
        rows[3] = replace(original, row=replace(original.row, reference=replace(
            original.row.reference, reviewer_agreement=False)))
        one, two = json.loads(self.freeze()), json.loads(self.freeze(tuple(rows)))
        self.assertEqual(one["group_ledger"], two["group_ledger"])
        self.assertNotEqual(one["frame_sha256"], two["frame_sha256"])
        self.assertNotEqual(one["frame_audit"], two["frame_audit"])

    def test_indeterminate_is_not_silently_removed(self):
        body = json.loads(self.freeze(plan=quotas(3)))
        self.assertIn("uncertain", body["selected_row_ids"])
        self.assertEqual(body["selected_audit"]["row_reviews"]["uncertain"]["fixture_class"], "indeterminate")
        self.assertEqual(body["selected_audit"]["test_binary_candidate_group_count"], 2)

    def test_seed_and_version_committed(self):
        original = self.freeze()
        for changed in (self.freeze(seed=8), self.freeze(version="fixture-v2")):
            self.assertNotEqual(sha(original), sha(changed))
            with self.assertRaises(ValueError):
                self.verify(changed, sha(original))

    def test_tampering_and_recomputed_untrusted_digest(self):
        manifest = self.freeze()
        body = json.loads(manifest)
        body["selected_audit"]["test_binary_candidate_group_count"] = 999
        modified = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        with self.assertRaises(ValueError):
            self.verify(modified, sha(manifest))
        with self.assertRaises(ValueError):
            self.verify(modified, sha(modified))
        with self.assertRaises(ValueError):
            self.verify(manifest + b"\n", sha(manifest))

    def test_changed_expected_frame_seed_quota_or_version_rejected(self):
        manifest = self.freeze()
        pin = sha(manifest)
        for kwargs in ({"seed": 8}, {"version": "fixture-v2"}, {"plan": quotas(3)},
                       {"candidates": fixtures()[:-1]}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.verify(manifest, pin, **kwargs)

    def test_excluded_bridge_blocks_before_ranking(self):
        bridge = candidate("bridge", cls="indeterminate", spatial_blocks=("block-dev",),
                           acquisition_ids=("before-neg", "unique"))
        with self.assertRaisesRegex(ValueError, "full frame"):
            self.freeze(fixtures() + (bridge,), quotas(0))

    def test_group_crossing_strata_rejected(self):
        extra = candidate("extra", stratum="wet", unit_id="unit-neg")
        with self.assertRaisesRegex(ValueError, "crosses strata"):
            self.freeze(fixtures() + (extra,), quotas() + (SyntheticQuota("test", "wet", 1),))

    def test_missing_or_invalid_quota_and_duplicate_candidate(self):
        for plan in (quotas()[:-1], quotas() + quotas()[:1], quotas(4), quotas(True),
                     (SyntheticQuota("development", "forest", 0),
                      SyntheticQuota("calibration", "forest", 0), SyntheticQuota("test", "forest", 0))):
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                self.freeze(plan=plan)
        with self.assertRaises(ValueError):
            self.freeze(fixtures() + fixtures()[:1])

    def test_blocked_selected_audit_not_promoted(self):
        body = json.loads(self.freeze(plan=quotas(0)))
        self.assertIsNone(body["selected_audit"]["test_binary_candidate_group_count"])
        self.assertIn("missing_development_or_test", body["selected_audit"]["blockers"])
        self.assertFalse(body["model_evaluation_authorized"])

    def test_invalid_confirmation_and_byte_bound(self):
        for seed in (-1, True, 2**64):
            with self.assertRaises(ValueError):
                self.freeze(seed=seed)
        with self.assertRaises(ValueError):
            freeze_synthetic_selection(fixtures(), quotas(), frame_version="v", seed=7,
                                       confirm_synthetic=1)
        for data, pin in ((b"x" * (MAX_BYTES + 1), "0"*64), (b"x", "not-a-pin"),
                          (bytearray(b"x"), "0"*64)):
            with self.assertRaises(ValueError):
                self.verify(data, pin)


if __name__ == "__main__":
    unittest.main()
