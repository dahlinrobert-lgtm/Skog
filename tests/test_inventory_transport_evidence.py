import copy
import hashlib
import json
import unittest

from scripts.inventory_status_handoff import ALIASES
from scripts.inventory_transport_evidence import assess_transport


NOW = "2026-12-21T08:00:00Z"


def canary():
    return dict(schema_version="status-candidate-1", report_state="unknown",
                reason="adapter_disabled", observed_at_utc=None, max_age_hours=36,
                datasets=[dict(dataset_alias=a, candidate_count=None,
                               scope_covered=False, status="unknown", reason="adapter_disabled",
                               physical_residency_verified=False, file_read_authorized=False)
                          for a in ALIASES],
                physical_residency_verified=False, file_read_authorized=False)


def ready():
    d = canary()
    d.update(report_state="metadata_ready", reason="fresh_complete_declared_scope",
             observed_at_utc="2026-12-20T08:00:00.0000000Z")
    for row in d["datasets"]:
        row.update(candidate_count=1, scope_covered=True, status="local_candidate_hint",
                   reason="ordinary_fixed_volume_metadata")
    return d


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.payload = json.dumps(canary(), separators=(",", ":")).encode("utf-8")
        self.expected = dict(drive_id="synthetic-drive", item_id="synthetic-item",
                             filename="synthetic.json", version_id="1.0",
                             entity_tag='"synthetic,1"', content_tag='"c:synthetic,1"',
                             size=len(self.payload))
        self.observed = self.expected.copy()
        self.digest = hashlib.sha256(self.payload).hexdigest()

    def evaluate(self, *, payload="default", source="same_transport", private=True,
                 now=NOW, digest=None):
        data = self.payload if type(payload) is str and payload == "default" else payload
        result = assess_transport(self.expected, self.observed,
                                  self.digest if digest is None else digest, data, now,
                                  source_kind=source, private_scope_confirmed=private)
        self.assertEqual(result["decision"], "HOLD")
        for flag in ("transport_verified", "metadata_change_proven",
                     "physical_residency_verified", "file_read_authorized",
                     "pilot_authorized", "publication_authorized"):
            self.assertIs(result[flag], False)
        self.assertNotIn("synthetic-item", json.dumps(result))
        return result

    def reason(self, reason, **kwargs):
        self.assertEqual(self.evaluate(**kwargs)["reason"], reason)

    def bind(self, doc):
        self.payload = json.dumps(doc, separators=(",", ":")).encode()
        self.expected["size"] = self.observed["size"] = len(self.payload)
        self.digest = hashlib.sha256(self.payload).hexdigest()

    def test_exact_candidate_stays_hold(self):
        before = copy.deepcopy((self.expected, self.observed))
        result = self.evaluate()
        self.assertEqual(result["classification"], "same_transport_candidate")
        self.assertIs(result["byte_identity_verified"], True)
        self.assertIs(result["entity_tag_match"], True)
        self.assertEqual((self.expected, self.observed), before)

    def test_etag_drift_requires_review_even_with_bytes(self):
        self.observed["entity_tag"] = '"synthetic,2"'
        self.reason("raw_bytes_unavailable", payload=None)
        result = self.evaluate()
        self.assertEqual(result["classification"], "requires_metadata_review")
        self.assertIs(result["byte_identity_verified"], True)
        self.assertIs(result["entity_tag_match"], False)

    def test_attachment_not_transport_even_exact(self):
        for drift in (False, True):
            with self.subTest(drift=drift):
                self.observed["entity_tag"] = '"synthetic,2"' if drift else self.expected["entity_tag"]
                result = self.evaluate(source="owner_attachment")
                self.assertEqual(result["classification"], "owner_attachment_only")
                self.assertIs(result["byte_identity_verified"], True)

    def test_identity_version_ctag_mismatches(self):
        for key, why in (("drive_id", "identity_mismatch"), ("item_id", "identity_mismatch"),
                         ("filename", "identity_mismatch"), ("version_id", "version_mismatch"),
                         ("content_tag", "content_tag_mismatch")):
            with self.subTest(key=key):
                self.observed = self.expected.copy()
                self.observed[key] += "-different"
                self.reason(why)

    def test_tags_are_opaque(self):
        self.observed["content_tag"] = self.expected["content_tag"].strip('"')
        self.reason("content_tag_mismatch")
        self.observed = self.expected.copy()
        self.observed["entity_tag"] = self.expected["entity_tag"].strip('"')
        self.reason("etag_drift_with_matching_bytes")

    def test_invalid_metadata(self):
        for key in self.expected:
            with self.subTest(missing=key):
                self.observed = self.expected.copy()
                del self.observed[key]
                self.reason("invalid_or_missing_metadata")
        for value in (None, "", " ", " x", "x\n", "x"*513, 1, True):
            with self.subTest(value=value):
                self.observed = self.expected.copy()
                self.observed["entity_tag"] = value
                self.reason("invalid_or_missing_metadata")
        self.observed = self.expected.copy()
        self.observed["extra"] = "private"
        self.reason("invalid_or_missing_metadata")

    def test_size_checks(self):
        for value in (True, 0, 8193, "792"):
            with self.subTest(value=value):
                self.observed["size"] = value
                self.reason("invalid_or_missing_metadata")
        self.observed["size"] = self.expected["size"] + 1
        self.reason("metadata_size_mismatch")
        self.observed["size"] = self.expected["size"]
        self.reason("byte_size_mismatch", payload=self.payload+b" ")

    def test_missing_and_invalid_bytes(self):
        self.reason("raw_bytes_unavailable", payload=None)
        for value in ("not bytes", bytearray(self.payload), b"", b"x"*8193):
            self.reason("invalid_raw_bytes", payload=value)

    def test_digest_checks(self):
        self.reason("digest_mismatch", payload=b"x"+self.payload[1:])
        for value in ("", "A"*64, "0"*63, True):
            self.reason("invalid_expected_digest", digest=value)

    def test_private_and_source_are_strict(self):
        for v in (False, None, 1, "true"):
            self.reason("private_scope_unconfirmed", private=v)
        for src in ("automatic", "", None, True, []):
            self.reason("invalid_source_kind", source=src)

    def test_invalid_status_even_matching_digest(self):
        d = canary()
        d["file_read_authorized"] = True
        self.bind(d)
        self.reason("status_unusable")
        d = canary()
        d.update(reason="report_unavailable")
        for row in d["datasets"]:
            row["reason"] = "report_unavailable"
        self.bind(d)
        self.reason("status_unusable")
        d = canary()
        d["observed_at_utc"] = "2026-12-21T07:00:00Z"
        self.bind(d)
        self.reason("status_unusable")

    def test_freshness_boundary_and_invalid_reference(self):
        self.bind(ready())
        self.reason("exact_revision_and_bytes_match", now="2026-12-21T20:00:00Z")
        self.reason("freshness_unverified", now="2026-12-21T20:00:00.0000001Z")
        self.reason("freshness_unverified", now="2026-12-20T07:59:59.9999999Z")
        self.reason("freshness_unverified", now="not a clock")
        self.bind(canary())
        self.reason("freshness_unverified", now=None)
        self.reason("freshness_unverified", now="x"*10000)


if __name__ == "__main__":
    unittest.main()
