import copy
import hashlib
import json
import unittest
from shapely.geometry import box, mapping
from scripts.harvest_derived_geometry_proof import derive
from scripts.harvest_derived_commitment import commitment
from scripts.harvest_derived_parity import compare

class CommitmentTests(unittest.TestCase):
    def fixture(self):
        raw = json.dumps({"cutting_notifications":{"features":[
            {"id":"private-a","geometry":mapping(box(15,60,15.001,60.001))},
            {"id":"private-b","geometry":mapping(box(1,2,3,4))}]}}).encode()
        return dict(source_bytes=raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
                    snapshot_id="20261202T180727Z")

    def test_digest_matches_repeated_and_order_independent(self):
        envelope = derive(**self.fixture())
        first = commitment(envelope)
        self.assertRegex(first, r"^[0-9a-f]{64}$")
        self.assertEqual(first, commitment(derive(**self.fixture())))
        reordered = copy.deepcopy(envelope)
        reordered["private_dispositions"].reverse()
        reordered["private_geometry_digests"].reverse()
        self.assertEqual(first, commitment(reordered))
        report = compare(**self.fixture())
        self.assertEqual(report["replay_commitment_sha256"], first)
        self.assertNotIn("private-", str(report))
        self.assertNotIn(envelope["private_geometry_digests"][0][1], str(report))

    def test_digest_changes_for_exact_geometry_or_reason_or_runtime(self):
        envelope = derive(**self.fixture())
        original = commitment(envelope)
        changed = copy.deepcopy(envelope)
        ident, digest = changed["private_geometry_digests"][0]
        changed["private_geometry_digests"][0] = (ident, "0"*64 if digest != "0"*64 else "1"*64)
        self.assertNotEqual(original, commitment(changed))
        changed = copy.deepcopy(envelope)
        changed["private_dispositions"] = [
            (ident, status, "projected_invalid_topology" if status == "quarantined" else reason)
            for ident, status, reason in changed["private_dispositions"]]
        changed["partition"]["quarantine_reasons"] = {"projected_invalid_topology":1}
        self.assertNotEqual(original, commitment(changed))
        changed = copy.deepcopy(envelope)
        changed["runtime"]["geos"] = "different"
        self.assertNotEqual(original, commitment(changed))

    def test_mismatch_fails_closed(self):
        envelope = derive(**self.fixture())
        changed = copy.deepcopy(envelope)
        changed["private_geometry_digests"].clear()
        with self.assertRaisesRegex(ValueError, "invalid private replay commitment state"):
            commitment(changed)
        changed = copy.deepcopy(envelope)
        changed["private_dispositions"][0] = ("foreign", "projected", None)
        with self.assertRaises(ValueError):
            commitment(changed)
