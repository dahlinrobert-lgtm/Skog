import base64
import copy
import hashlib
import json
import unittest

from scripts.inventory_status_handoff import ALIASES
from scripts.inventory_transport_evidence import assess_transport, assess_inline_connector_receipt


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


class InlineReceiptTest(unittest.TestCase):
    def setUp(self):
        self.payload = json.dumps(canary(), separators=(",", ":")).encode()
        self.expected = dict(drive_id="synthetic-drive", item_id="synthetic-item",
                             filename="synthetic.json", version_id="1.0",
                             entity_tag='"synthetic,1"', content_tag='"c:synthetic,1"',
                             size=len(self.payload))
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.receipt = dict(document_id="synthetic-doc", display_title="synthetic.json",
                            revision={k:self.expected[k] for k in
                                      ("version_id", "entity_tag", "content_tag")},
                            b64_string=base64.b64encode(self.payload).decode("ascii"),
                            file_uri=None, content="unused extracted text")

    def evaluate(self, *, doc="synthetic-doc", drive="synthetic-drive",
                 item="synthetic-item", private=True, now=NOW):
        result = assess_inline_connector_receipt(self.expected, self.digest, doc,
                    drive, item, self.receipt, now, private_scope_confirmed=private)
        self.assertEqual(result["decision"], "HOLD")
        for flag in ("transport_verified", "metadata_change_proven",
                     "physical_residency_verified", "file_read_authorized",
                     "pilot_authorized", "publication_authorized"):
            self.assertIs(result[flag], False)
        for private_value in ("synthetic-doc", "synthetic-item", "unused extracted",
                              "private.example", self.digest):
            self.assertNotIn(private_value, json.dumps(result))
        return result

    def reason(self, reason, **kw):
        self.assertEqual(self.evaluate(**kw)["reason"], reason)

    def test_inline_only_candidate(self):
        result = self.evaluate()
        self.assertEqual(result["classification"], "same_transport_candidate")
        self.assertIs(result["byte_identity_verified"], True)

    def test_reference_only_never_fetched(self):
        self.receipt["b64_string"] = None
        self.receipt["file_uri"] = {"download_url": "https://private.example/ref", "file_id":"private"}
        self.reason("artifact_reference_only")

    def test_ambiguous_raw_sources(self):
        self.receipt["file_uri"] = {"download_url": "https://private.example/ref"}
        self.reason("ambiguous_raw_sources")

    def test_extracted_text_never_bytes(self):
        self.receipt["b64_string"] = None
        self.receipt["content"] = self.payload.decode()
        self.reason("inline_bytes_unavailable")

    def test_request_and_document_binding(self):
        self.reason("request_identity_mismatch", drive="different")
        self.reason("request_identity_mismatch", item="different")
        self.reason("independent_document_identity_missing", doc=None)
        self.reason("independent_document_identity_missing", doc="x"*513)
        self.reason("connector_document_identity_mismatch", doc="different")
        self.receipt["document_id"] = None
        self.reason("connector_document_identity_mismatch")

    def test_display_name_and_revision(self):
        self.receipt["title"] = "different.json"
        self.reason("connector_filename_mismatch")
        del self.receipt["title"]
        self.receipt["revision"]["content_tag"] = None
        self.reason("connector_revision_missing")

    def test_version_and_ctag_change(self):
        self.receipt["revision"]["version_id"] = "2.0"
        self.reason("version_mismatch")
        self.receipt["revision"]["version_id"] = "1.0"
        self.receipt["revision"]["content_tag"] = "other"
        self.reason("content_tag_mismatch")

    def test_etag_drift_in_candidate(self):
        self.receipt["revision"]["entity_tag"] = '"synthetic,2"'
        self.reason("etag_drift_with_matching_bytes")
        self.receipt["b64_string"] = None
        self.reason("inline_bytes_unavailable")

    def test_base64_strict_limits(self):
        for value in (True, "", "a===", "Zh==", "Zg==\\n", "!!!!", "A"*10928, "ÅAAA"):
            with self.subTest(value=str(value)[:20]):
                self.receipt["b64_string"] = value
                self.reason("invalid_inline_base64")
        self.receipt["b64_string"] = base64.b64encode(b"x"*8193).decode()
        self.reason("invalid_raw_bytes")

    def test_size_digest_freshness_and_scope(self):
        self.reason("private_scope_unconfirmed", private=False)
        self.reason("freshness_unverified", now=None)
        self.receipt["b64_string"] = base64.b64encode(self.payload+b" ").decode()
        self.reason("metadata_size_mismatch")
        self.receipt["b64_string"] = base64.b64encode(b"x"+self.payload[1:]).decode()
        self.reason("digest_mismatch")

    def test_receipt_type_bound(self):
        self.receipt = []
        self.reason("invalid_connector_receipt")
        self.receipt = {str(i): None for i in range(33)}
        self.reason("invalid_connector_receipt")


if __name__ == "__main__":
    unittest.main()
