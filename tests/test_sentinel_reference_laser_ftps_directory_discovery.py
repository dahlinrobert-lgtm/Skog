import hashlib
import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_directory_discovery as d
from scripts import sentinel_reference_laser_ftps_transport_rehearsal as t

RAW = b"type=dir; artificial folder\r\ntype=file;size=9; artificial.tif\r\n"


def transcript(raw=RAW):
    values = (220, 234, True, 230, 200, 200, 150, True, [raw], 226, 221)
    return [{"phase": phase, "value": v, "elapsed_ms": n*100}
            for n, ((phase, _), v) in enumerate(zip(t.PHASES, values))]


def review(raw=RAW):
    return {"synthetic_only": True, "listing_sha256": hashlib.sha256(raw).hexdigest(),
            "fixture_directory_name": "artificial folder",
            "fixture_product_reviewed": True, "fixture_terms_reviewed": True}


class Discovery(unittest.TestCase):
    def assert_held(self, result, reason):
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["status"], "blocked")
        for key in ("actual_listing_complete", "actual_directory_verified",
                    "actual_rights_verified", "second_listing_authorized",
                    "live_execution_authorized", "download_authorized",
                    "storage_write_authorized", "retry_authorized"):
            self.assertIs(result[key], False)
        for key in ("network_requests", "source_files_opened", "source_bytes_downloaded", "storage_writes"):
            self.assertEqual(result[key], 0)
        self.assertNotIn("artificial folder", str(result))
        self.assertNotIn("artificial.tif", str(result))

    def test_initial_discovery(self):
        r = d.rehearse_initial_discovery(dict(d.SCOPE), transcript())
        self.assert_held(r, "synthetic_initial_directory_census_complete")
        self.assertEqual(r["synthetic_census"]["directories"], 1)
        self.assertEqual(r["synthetic_listing_sha256"], review()["listing_sha256"])
        self.assertFalse(r["synthetic_directory_review_consistent"])

    def test_review_success(self):
        r = d.rehearse_separate_directory_review(dict(d.SCOPE), transcript(), review())
        self.assert_held(r, "synthetic_separate_review_consistent")
        self.assertTrue(r["synthetic_directory_review_consistent"])

    def test_scope_mutations(self):
        for key, value in d.SCOPE.items():
            bad = dict(d.SCOPE)
            bad[key] = (False if type(value) is bool else value+1 if type(value) is int else "other")
            self.assert_held(d.rehearse_initial_discovery(bad, transcript()), "synthetic_scope_mismatch")

    def test_scope_extra_path(self):
        self.assert_held(d.rehearse_initial_discovery({**d.SCOPE, "path": "/"}, transcript()), "synthetic_scope_mismatch")

    def test_scope_bool_not_int(self):
        self.assert_held(d.rehearse_initial_discovery({**d.SCOPE, "listing_limit": True}, transcript()), "synthetic_scope_mismatch")

    def test_scope_missing(self):
        s = dict(d.SCOPE)
        del s["retr_limit"]
        self.assert_held(d.rehearse_initial_discovery(s, transcript()), "synthetic_scope_mismatch")

    def test_second_listing_rejected(self):
        self.assert_held(d.rehearse_initial_discovery(d.SCOPE, transcript()+transcript()), "synthetic_transcript_shape")

    def test_missing_close(self):
        x = transcript()
        x[-1]["value"] = 421
        r = d.rehearse_initial_discovery(d.SCOPE, x)
        self.assert_held(r, "synthetic_cleanup_unverified")
        self.assertIsNone(r["synthetic_census"])

    def test_malformed_late_row(self):
        r = d.rehearse_initial_discovery(d.SCOPE, transcript(RAW+b"type=file;size=x; late.tif\r\n"))
        self.assert_held(r, "invalid_size")
        self.assertIsNone(r["synthetic_listing_sha256"])

    def test_review_requires_both_evidence_flags(self):
        for key in ("synthetic_only", "fixture_product_reviewed", "fixture_terms_reviewed"):
            r = d.rehearse_separate_directory_review(d.SCOPE, transcript(), {**review(), key: False})
            self.assert_held(r, "synthetic_documentary_review_required")
            self.assertIsNone(r["synthetic_census"])

    def test_review_no_extra_authority(self):
        self.assert_held(d.rehearse_separate_directory_review(d.SCOPE, transcript(), {**review(), "approved": True}), "synthetic_documentary_review_required")

    def test_review_mismatch_digest(self):
        self.assert_held(d.rehearse_separate_directory_review(d.SCOPE, transcript(), {**review(), "listing_sha256": "0"*64}), "synthetic_listing_binding_mismatch")

    def test_changed_listing(self):
        self.assert_held(d.rehearse_separate_directory_review(d.SCOPE, transcript(RAW.replace(b"size=9", b"size=8")), review()), "synthetic_listing_binding_mismatch")

    def test_no_guess_case_variant_or_file(self):
        for name in ("missing", "Artificial folder", "artificial.tif"):
            self.assert_held(d.rehearse_separate_directory_review(d.SCOPE, transcript(), {**review(), "fixture_directory_name": name}), "synthetic_directory_not_listed")

    def test_unsafe_review_name(self):
        for name in ("../other", "a/b", "CON", None):
            self.assert_held(d.rehearse_separate_directory_review(d.SCOPE, transcript(), {**review(), "fixture_directory_name": name}), "synthetic_directory_name_invalid")

    def test_no_automatic_directory_inference(self):
        raw = b"type=dir; treeheight\r\n"
        self.assert_held(d.rehearse_initial_discovery(d.SCOPE, transcript(raw)), "synthetic_initial_directory_census_complete")
        self.assert_held(d.rehearse_separate_directory_review(d.SCOPE, transcript(raw), None), "synthetic_documentary_review_required")

    def test_cli_inert(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", d.__file__, "--live"], capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stderr, "")
        self.assertEqual(json.loads(p.stdout), {"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0})
