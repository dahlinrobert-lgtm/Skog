"""Pure synthetic evidence and fail-closed profile binding tests."""
import copy
import hashlib
import pathlib
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_documentary_gate as gate


class DocumentaryGateTests(unittest.TestCase):
    def setUp(self):
        self.evidence = (
            b"Artificial fixture: host ftps.example.invalid; explicit TLS; port 23456; "
            b"fixture newer tree height only; one initial-directory MLSD, no CWD, RETR "
            b"or retry; fixture terms reviewed. Not provider evidence."
        )
        self.review = {
            "synthetic_only": True,
            "evidence_sha256": hashlib.sha256(self.evidence).hexdigest(),
            "provenance": dict.fromkeys(gate.EVIDENCE_FIELDS, "direct_fixture_statement"),
            "host": gate.FIXTURE_HOST,
            "mode": "explicit_tls", "port": 23456,
            "account_scope": "fixture_newer_tree_height_only",
            "scope": dict(gate.SCOPE), "terms_reviewed": True,
        }
        self.candidate = {"synthetic_only": True, "host": gate.FIXTURE_HOST,
                          "mode": "explicit_tls", "port": 23456}

    def check(self, reason, review=None, evidence=None, candidate=None, consistent=False):
        result = gate.rehearse_documentary_binding(
            self.review if review is None else review,
            self.evidence if evidence is None else evidence,
            self.candidate if candidate is None else candidate)
        self.assertEqual(result["reason"], reason)
        self.assertIs(result["synthetic_documentary_binding_consistent"], consistent)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["network_requests"], 0)
        for key in ("actual_provider_mode_verified", "actual_provider_port_verified",
                    "actual_account_scope_verified", "actual_package_rights_verified",
                    "credentials_accessed", "listing_authorized", "download_authorized"):
            self.assertIs(result[key], False)

    def test_documentary_status_keeps_unknowns(self):
        result = gate.documentary_status()
        self.assertEqual(result["documented_host"], "ftpsks.skogsstyrelsen.se")
        self.assertIs(result["newer_tree_height_documented_as_open"], True)
        self.assertIs(result["legacy_nh_separate_access"], True)
        for key in ("documented_mode", "documented_port", "exact_initial_directory_scope", "exact_package_terms"):
            self.assertIsNone(result[key])
        self.assertFalse(result["listing_authorized"])

    def test_success_is_still_blocked(self):
        self.check("synthetic_documentary_binding_complete", consistent=True)

    def test_no_default_or_inferred_provenance(self):
        for key in gate.EVIDENCE_FIELDS:
            for label in ("default", "inferred", "guessed", "observed_live", None):
                with self.subTest(key=key, label=label):
                    r = copy.deepcopy(self.review)
                    r["provenance"][key] = label
                    self.check("direct_documentary_evidence_required", review=r)

    def test_missing_provenance(self):
        del self.review["provenance"]["port"]
        self.check("direct_documentary_evidence_required")

    def test_changed_evidence(self):
        self.check("evidence_binding_mismatch", evidence=self.evidence + b"changed")

    def test_invalid_evidence(self):
        for value in (b"", b"x" * (gate.MAX_EVIDENCE_BYTES + 1), "text", bytearray(b"x")):
            self.check("evidence_invalid", evidence=value)

    def test_provider_host_rejected(self):
        self.review["host"] = gate.DOCUMENTED_HOST
        self.check("scope_or_terms_mismatch")

    def test_legacy_or_broad_account_rejected(self):
        for scope in ("legacy_nh", "all_products", None):
            self.review["account_scope"] = scope
            self.check("scope_or_terms_mismatch")

    def test_terms_are_separate(self):
        for value in (False, None, 1, "true"):
            self.review["terms_reviewed"] = value
            self.check("scope_or_terms_mismatch")

    def test_scope_is_exact_and_strictly_typed(self):
        for key, value in (("directory", "product_directory"), ("mlsd_limit", 2),
                           ("mlsd_limit", True), ("cwd_limit", 1), ("retr_limit", 1),
                           ("retry_limit", 1)):
            with self.subTest(key=key, value=value):
                r = copy.deepcopy(self.review)
                r["scope"][key] = value
                self.check("scope_or_terms_mismatch", review=r)

    def test_mode_missing_or_unknown(self):
        for mode in (None, "ftps", "auto", "plain_ftp"):
            self.review["mode"] = mode
            self.check("mode_unresolved")

    def test_implicit_documented_but_not_rehearsed(self):
        self.review["mode"] = "implicit_tls"
        self.candidate["mode"] = "implicit_tls"
        self.check("transport_mode_not_rehearsed")

    def test_port_missing_or_invalid(self):
        for port in (None, "21", True, 0, 65536, 21.0):
            self.review["port"] = port
            self.check("port_unresolved")

    def test_no_default_port_substitution(self):
        for p in (21, 990):
            self.candidate["port"] = p
            self.check("candidate_profile_mismatch")

    def test_candidate_exact_binding(self):
        for key, value in (("host", gate.DOCUMENTED_HOST), ("mode", "implicit_tls"),
                           ("synthetic_only", 1), ("port", 23456.0)):
            c = dict(self.candidate, **{key: value})
            self.check("candidate_profile_mismatch", candidate=c)
        self.check("candidate_profile_mismatch", candidate=dict(self.candidate, retry=True))

    def test_extra_authorization_or_credentials_rejected(self):
        for key in ("owner_approved", "password"):
            self.check("synthetic_review_required", review=dict(self.review, **{key: "fixture"}))

    def test_cli_inert_even_with_arguments(self):
        script = pathlib.Path(gate.__file__)
        for args in ([], ["--confirm-owner-one-shot"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout.strip(), b'{"status":"blocked","reason":"documentary_review_only","network_requests":0}')
            self.assertFalse(result.stderr)
