import base64
import copy
import hashlib
import json
import unittest

from scripts.inventory_status_handoff import ALIASES
from scripts.inventory_transport_evidence import (assess_transport, assess_inline_connector_receipt,
                                                  assess_owner_attachment_status)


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



class OwnerAttachmentStatusTest(unittest.TestCase):
    def setUp(self):
        doc = ready()
        doc["datasets"][0].update(status="unknown", reason="residency_evidence_missing")
        doc["datasets"][1].update(candidate_count=0, status="unknown", reason="candidate_not_observed")
        doc["datasets"][2].update(candidate_count=None, scope_covered=False,
                                  status="unknown", reason="scope_not_covered")
        self.raw = json.dumps(doc, separators=(",", ":")).encode()
        self.pin = (len(self.raw), hashlib.sha256(self.raw).hexdigest())

    def check(self, raw="default", *, pin=None, private=True, now=NOW):
        if type(raw) is str and raw == "default":
            raw = self.raw
        size, digest = self.pin if pin is None else pin
        result = assess_owner_attachment_status(size, digest, raw, now,
                                                private_scope_confirmed=private)
        self.assertEqual(result["decision"], "HOLD")
        for flag in ("transport_verified", "metadata_change_proven",
                     "physical_residency_verified", "file_read_authorized",
                     "pilot_authorized", "publication_authorized"):
            self.assertIs(result[flag], False)
        triage = result["phase_triage"]
        for flag in ("physical_residency_verified", "file_read_authorized", "pilot_authorized"):
            self.assertIs(triage[flag], False)
        self.assertNotIn(digest if type(digest) is str and len(digest) == 64 else "private-marker",
                         json.dumps(result))
        for phase in triage["phases"]:
            self.assertEqual(phase["decision"], "HOLD")
        return result

    def denied(self, reason, *args, matched=False, **kwargs):
        result = self.check(*args, **kwargs)
        self.assertEqual(result["reason"], reason)
        self.assertIs(result["byte_identity_verified"], matched)
        self.assertEqual(result["classification"], "unverified")
        triage = result["phase_triage"]
        self.assertEqual(triage["source_report_state"], "unknown")
        self.assertIsNone(triage["source_observed_at_utc"])
        for phase in triage["phases"]:
            self.assertEqual(phase["unassessed"], phase["required_datasets"])
            for key in ("scope_not_covered", "candidate_not_observed", "observed_candidates"):
                self.assertEqual(phase[key], [])

    def test_exact_owner_pin_advisory_phase_replay(self):
        result = self.check()
        self.assertEqual(result["reason"], "independent_owner_pin_matches")
        self.assertEqual(result["classification"], "owner_attachment_only")
        self.assertIs(result["byte_identity_verified"], True)
        triage = result["phase_triage"]
        self.assertEqual(triage["source_observed_at_utc"], "2026-12-20T08:00:00.0000000Z")
        p0a, p0b = triage["phases"]
        self.assertEqual(p0a["candidate_not_observed"], ["planned_harvest"])
        self.assertEqual(p0b["scope_not_covered"], ["completed_harvest"])
        for phase in (p0a, p0b):
            self.assertEqual(phase["observed_candidates"],
                             [dict(dataset_alias="boden_property", status="unknown",
                                   reason="residency_evidence_missing")])

    def test_missing_private_scope_pin_or_bytes_is_unknown(self):
        for value in (False, None, 1, "true"):
            self.denied("private_scope_unconfirmed", private=value)
        for size in (None, True, 0, 8193, "100"):
            self.denied("invalid_expected_size", pin=(size, self.pin[1]))
        for digest in (None, "", "A"*64, "0"*63):
            self.denied("invalid_expected_digest", pin=(self.pin[0], digest))
        self.denied("raw_bytes_unavailable", None)
        for payload in (b"", bytearray(self.raw), b"x"*8193, self.raw.decode()):
            self.denied("invalid_raw_bytes", payload)

    def test_changed_bytes_and_wrong_independent_pin(self):
        self.denied("byte_size_mismatch", self.raw+b" ")
        # Valid status grammar, same length, only a different observation date.
        other = self.raw.replace(b"2026-12-20T08", b"2026-12-20T09")
        self.assertNotEqual(other, self.raw)
        self.assertEqual(len(other), len(self.raw))
        self.denied("digest_mismatch", other)
        self.denied("digest_mismatch", pin=(self.pin[0], "0"*64))

    def test_exact_time_boundary_no_renewal(self):
        self.assertEqual(self.check(now="2026-12-21T20:00:00Z")["reason"],
                         "independent_owner_pin_matches")
        for now in ("2026-12-21T20:00:00.0000001Z", "2026-12-20T07:59:59.9999999Z",
                    None, "bad", "x"*10000):
            self.denied("freshness_unverified", now=now, matched=True)

    def test_matching_pin_does_not_make_nonowner_payload_usable(self):
        def bound(doc):
            raw = json.dumps(doc, separators=(",", ":")).encode()
            self.denied("status_unusable", raw, pin=(len(raw), hashlib.sha256(raw).hexdigest()),
                        matched=True)
        bound(canary())
        bound(ready())  # promoted residency hint outside current owner contract
        bound({"decision": "HOLD", "reason": "reader_windows_fixture_complete"})
        d = json.loads(self.raw)
        d["pilot_authorized"] = True
        bound(d)
        d = json.loads(self.raw)
        d["private_path"] = "private-marker"
        bound(d)
        bad = b'{"schema_version":"status-candidate-1",' + self.raw[1:]
        self.denied("status_unusable", bad, pin=(len(bad), hashlib.sha256(bad).hexdigest()),
                    matched=True)


class RawReadPreflightTest(unittest.TestCase):
    def setUp(self):
        from scripts.inventory_transport_evidence import RAW_PREFLIGHT_CONTROLS
        self.expected = dict(drive_id="fictional-drive", item_id="fictional-item",
                             filename="synthetic.json", version_id="1.0",
                             entity_tag='"synthetic,2"', content_tag='"c:synthetic,1"',
                             size=792)
        self.digest = "a" * 64  # fictional pin, no bytes or actual item involved
        self.envelope = dict(max_payload_bytes=1024, max_total_ms=120000,
                             max_content_reads=1)
        self.controls = dict.fromkeys(RAW_PREFLIGHT_CONTROLS, True)

    def evaluate(self):
        from scripts.inventory_transport_evidence import assess_raw_read_preflight
        snapshot = copy.deepcopy((self.expected, self.digest, self.envelope, self.controls))
        result = assess_raw_read_preflight(self.expected, self.digest, self.envelope, self.controls)
        self.assertEqual(snapshot, (self.expected, self.digest, self.envelope, self.controls))
        self.assertEqual(result["decision"], "HOLD")
        for flag in ("control_enforcement_verified", "transport_verified",
                     "file_read_authorized", "pilot_authorized", "publication_authorized"):
            self.assertIs(result[flag], False)
        for value in ("fictional-item", "fictional-drive", self.digest):
            if isinstance(value, str) and value:
                self.assertNotIn(value, json.dumps(result))
        return result

    def test_complete_declaration_is_not_permission(self):
        result = self.evaluate()
        self.assertEqual(result["classification"], "complete_declaration_for_review")
        self.assertEqual(result["reason"], "independent_verification_and_consent_required")
        self.assertEqual(result["unmet_controls"], ())

    def test_current_contract_gaps_remain_hold(self):
        gaps = ("atomic_current_version_binding", "hard_payload_cap",
                "hard_total_deadline_including_cleanup", "inline_bytes_only",
                "independent_enforcement_review")
        for key in gaps:
            self.controls[key] = None
        result = self.evaluate()
        self.assertEqual(result["reason"], "unmet_controls")
        self.assertEqual(result["unmet_controls"], gaps)

    def test_each_control_missing_or_unknown_or_false(self):
        for key in tuple(self.controls):
            for value in (False, None):
                with self.subTest(key=key, value=value):
                    self.controls[key] = value
                    self.assertEqual(self.evaluate()["unmet_controls"], (key,))
                    self.controls[key] = True
            with self.subTest(key=key, value="missing"):
                del self.controls[key]
                self.assertEqual(self.evaluate()["reason"], "invalid_control_declaration")
                self.controls[key] = True

    def test_invalid_claims_and_extra_fields(self):
        for value in (0, 1, "true", [], {}):
            with self.subTest(value=value):
                self.controls["hard_payload_cap"] = value
                self.assertEqual(self.evaluate()["reason"], "invalid_control_declaration")
        self.controls["hard_payload_cap"] = True
        self.controls["authorization"] = True
        self.assertEqual(self.evaluate()["reason"], "invalid_control_declaration")

    def test_envelope_limits_and_types(self):
        for key, bad in (("max_payload_bytes", 791), ("max_payload_bytes", 1025),
                         ("max_total_ms", 0), ("max_total_ms", 120001),
                         ("max_total_ms", 120000.0), ("max_content_reads", 0),
                         ("max_content_reads", 2), ("max_content_reads", True)):
            with self.subTest(key=key, bad=bad):
                old = self.envelope[key]
                self.envelope[key] = bad
                self.assertEqual(self.evaluate()["reason"], "invalid_envelope")
                self.envelope[key] = old
        self.envelope["max_payload_bytes"] = 792
        self.envelope["max_total_ms"] = 1
        self.assertEqual(self.evaluate()["classification"], "complete_declaration_for_review")
        self.envelope["retry"] = False
        self.assertEqual(self.evaluate()["reason"], "invalid_envelope")

    def test_metadata_and_digest_pin_strict(self):
        for size in (791, 793, True, 792.0):
            self.expected["size"] = size
            self.assertEqual(self.evaluate()["reason"], "invalid_expected_pin")
        self.expected["size"] = 792
        self.expected["entity_tag"] = ""
        self.assertEqual(self.evaluate()["reason"], "invalid_expected_pin")
        self.expected["entity_tag"] = '"synthetic,2"'
        self.digest = "A" * 64
        self.assertEqual(self.evaluate()["reason"], "invalid_expected_pin")

if __name__ == "__main__":
    unittest.main()
