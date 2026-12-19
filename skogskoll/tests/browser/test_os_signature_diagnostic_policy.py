import json
import unittest
from os_signature_diagnostic_policy import (assess, SCOPE, SAMPLE, SIZE, SHA256,
                                            GATES, DENIED)


def fixture():
    return dict(scope=SCOPE, decision="HOLD", mock_complete=True, sample=SAMPLE,
                sample_bytes=SIZE, sample_sha256=SHA256, mock_calls=1,
                mock_gates=dict.fromkeys(GATES, True), mock_status="Valid",
                mock_signature_type="Catalog", mock_elapsed_ms=100,
                mock_signer_present=True, mock_timestamp_present=False,
                **dict.fromkeys(DENIED, False))


class DiagnosticTests(unittest.TestCase):
    def check(self, v, valid=True):
        result = assess(json.dumps(v).encode())
        self.assertEqual(result["shape_valid"], valid)
        self.assertEqual(result["decision"], "HOLD")
        for key in ("provenance_verified", "signature_verified", "live_execution_allowed",
                    "acquisition_allowed", "installation_allowed", "google_requests_allowed",
                    "browser_execution_allowed"):
            self.assertIs(result[key], False)
        return result

    def test_catalog_valid_is_still_hold(self):
        self.assertTrue(self.check(fixture())["mock_complete"])

    def test_embedded_valid_is_still_hold(self):
        self.check(dict(fixture(), mock_signature_type="Authenticode"))

    def test_not_signed(self):
        self.check(dict(fixture(), mock_status="NotSigned", mock_signature_type="None",
                        mock_signer_present=False))

    def test_wrong_sample(self):
        self.check(dict(fixture(), sample="system32/other.dll"), False)

    def test_wrong_hash(self):
        self.check(dict(fixture(), sample_sha256="a"*64), False)

    def test_wrong_size(self):
        self.check(dict(fixture(), sample_bytes=SIZE+1), False)

    def test_authority(self):
        for key in DENIED:
            with self.subTest(key=key):
                self.check(dict(fixture(), **{key: True}), False)

    def test_live_scope(self):
        self.check(dict(fixture(), scope="live"), False)

    def test_each_gate_required(self):
        for key in GATES:
            with self.subTest(key=key):
                v = fixture()
                v["mock_gates"][key] = False
                self.check(v, False)

    def test_repeated_call(self):
        self.check(dict(fixture(), mock_calls=2), False)

    def test_bool_call_count(self):
        self.check(dict(fixture(), mock_calls=True), False)

    def test_timeout(self):
        self.check(dict(fixture(), mock_elapsed_ms=60001), False)

    def test_unknown_status(self):
        self.check(dict(fixture(), mock_status="OK"), False)

    def test_inconsistent_valid(self):
        self.check(dict(fixture(), mock_signature_type="None"), False)
        self.check(dict(fixture(), mock_signer_present=False), False)

    def test_raw_certificate_denied(self):
        self.check(dict(fixture(), certificate="raw"), False)

    def test_stopped_before_call(self):
        v = fixture()
        for key in ("mock_gates", "mock_status", "mock_signature_type", "mock_elapsed_ms",
                    "mock_signer_present", "mock_timestamp_present"):
            del v[key]
        v.update(mock_complete=False, stopped_at="isolation", mock_calls=0)
        self.assertFalse(self.check(v)["mock_complete"])
        self.check(dict(v, mock_calls=1), False)

    def test_duplicate_key(self):
        self.assertFalse(assess(b'{"scope":"a","scope":"b"}')["shape_valid"])

    def test_oversize(self):
        self.assertFalse(assess(b" "*4097)["shape_valid"])


if __name__ == "__main__":
    unittest.main()
