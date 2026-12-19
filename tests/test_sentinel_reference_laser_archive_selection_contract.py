import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_archive_selection_contract as b
from test_sentinel_reference_laser_ftps_mlsd_rehearsal import transcript
from test_sentinel_reference_laser_private_archive_contract import sample, observations

RAW = (b"type=file;size=9;modify=20261119120000; sample.zip\r\n"
       b"type=file;size=9; other.zip\r\ntype=dir; folder\r\n")


def chosen(raw=RAW, names=None, generation="fixture-v2"):
    return b.select_synthetic(transcript([raw]), generation,
                              ["sample.zip"] if names is None else names)


def verify(raw=RAW, receipt=None, fixture=None, copies=None):
    return b.verify_synthetic_binding(transcript([raw]),
        chosen()["synthetic_selection_sha256"] if receipt is None else receipt,
        sample() if fixture is None else fixture,
        observations() if copies is None else copies)


class Selection(unittest.TestCase):
    def held(self, result, reason):
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["status"], "blocked")
        for key in ("synthetic_selection_sha256", "synthetic_manifest_sha256",
                    "synthetic_capacity_plan", "synthetic_binding_sha256"):
            self.assertIsNone(result[key])
        self.assertFalse(result["download_authorized"])
        self.assertFalse(result["storage_write_authorized"])
        self.assertEqual(result["network_requests"], 0)
        self.assertNotIn("sample.zip", str(result))

    def test_selection_only(self):
        r = chosen()
        self.assertEqual(r["reason"], "synthetic_selection_complete")
        self.assertEqual(len(r["synthetic_selection_sha256"]), 64)
        self.assertIsNone(r["synthetic_binding_sha256"])
        self.assertFalse(r["receipt_is_authorization"])

    def test_complete_binding(self):
        r = verify()
        self.assertEqual(r["reason"], "synthetic_archive_binding_complete")
        for key in ("synthetic_selection_sha256", "synthetic_manifest_sha256",
                    "synthetic_binding_sha256"):
            self.assertEqual(len(r[key]), 64)
        for key in ("actual_listing_complete", "actual_source_presence_verified",
                    "actual_selection_verified", "actual_archive_verified",
                    "receipt_is_authorization", "download_authorized",
                    "storage_write_authorized", "model_evaluation_authorized"):
            self.assertIs(r[key], False)
        self.assertNotIn("sample.zip", str(r))

    def test_chunk_invariance(self):
        r = b.select_synthetic(transcript([RAW[:10], RAW[10:]]),
                               "fixture-v2", ["sample.zip"])
        self.assertEqual(r, chosen())

    def test_selection_order_invariance(self):
        self.assertEqual(chosen(names=["sample.zip", "other.zip"]),
                         chosen(names=["other.zip", "sample.zip"]))

    def test_wrong_name(self):
        self.held(chosen(names=["missing.zip"]), "selection_missing")

    def test_exact_case(self):
        self.held(chosen(names=["SAMPLE.ZIP"]), "selection_missing")

    def test_directory(self):
        self.held(chosen(names=["folder"]), "selection_not_nonempty_file")

    def test_empty_file(self):
        self.held(chosen(RAW.replace(b"size=9", b"size=0")),
                  "selection_not_nonempty_file")

    def test_duplicate_selection(self):
        self.held(chosen(names=["sample.zip", "SAMPLE.ZIP"]), "selection_duplicate")

    def test_invalid_selection(self):
        for names in ([], ["sample.zip"] * 33, "sample.zip"):
            self.held(chosen(names=names), "selection_budget")

    def test_unsafe_selection(self):
        self.held(chosen(names=["../sample.zip"]), "unsafe_name")

    def test_invalid_unselected_row(self):
        self.held(chosen(RAW + b"type=file;size=INVALID; hidden.zip\r\n"), "invalid_size")

    def test_incomplete_transport(self):
        t = transcript([RAW]); t[-2]["value"] = 426
        self.held(b.select_synthetic(t, "fixture-v2", ["sample.zip"]),
                  "synthetic_inventory_incomplete")

    def test_cleanup_failure(self):
        t = transcript([RAW]); t[-1]["value"] = 500
        self.held(b.select_synthetic(t, "fixture-v2", ["sample.zip"]),
                  "synthetic_cleanup_unverified")

    def test_different_listing(self):
        self.held(verify(RAW.replace(b"other.zip", b"third.zip")),
                  "selection_receipt_mismatch")

    def test_different_generation(self):
        f = sample(); f["generation"] = "fixture-v3"
        self.held(verify(fixture=f), "selection_receipt_mismatch")

    def test_replaced_selected_file(self):
        f = sample(); f["entries"][0].update(name="other.zip", remote_modified_utc=None)
        self.held(verify(fixture=f), "selection_receipt_mismatch")

    def test_tampered_receipt(self):
        self.held(verify(receipt="0"*64), "selection_receipt_mismatch")

    def test_malformed_receipt(self):
        self.held(verify(receipt="BAD"), "digest_invalid")

    def test_size_mismatch(self):
        f = sample(); f["entries"][0]["declared_bytes"] = 8
        self.held(verify(fixture=f), "selection_size_mismatch")

    def test_modify_mismatch(self):
        for date in (None, "2026-11-20T12:00:00Z"):
            f = sample(); f["entries"][0]["remote_modified_utc"] = date
            self.held(verify(fixture=f), "selection_modify_mismatch")

    def test_listing_missing_modify(self):
        raw = RAW.replace(b"modify=20261119120000;", b"")
        f = sample(); f["entries"][0]["remote_modified_utc"] = None
        r = verify(raw, chosen(raw)["synthetic_selection_sha256"], f)
        self.assertEqual(r["reason"], "synthetic_archive_binding_complete")

    def test_copy_failure_suppresses_every_digest(self):
        o = observations(); o[0]["archive"] = b"corrupted"
        self.held(verify(copies=o), "copy_digest_mismatch")

    def test_capacity_failure(self):
        f = sample(); f["capacity"]["local_free_bytes"] = 0
        self.held(verify(fixture=f), "local_capacity")

    def test_no_scan_date_inference(self):
        f = sample(); f["entries"][0]["scan_date"] = "2026-11-19"
        self.held(verify(fixture=f), "scan_date_unverified")

    def test_multiple_files_exact_set(self):
        f = sample(); f["entries"].append(dict(f["entries"][0], name="other.zip", remote_modified_utc=None))
        o = observations(); o.append(dict(o[0], name="other.zip"))
        receipt = chosen(names=["sample.zip", "other.zip"])["synthetic_selection_sha256"]
        result = verify(receipt=receipt, fixture=f, copies=o)
        self.assertEqual(result["reason"], "synthetic_archive_binding_complete")
        f["entries"].reverse(); o.reverse()
        self.assertEqual(verify(receipt=receipt, fixture=f, copies=o), result)

    def test_omitted_selected_file(self):
        receipt = chosen(names=["sample.zip", "other.zip"])["synthetic_selection_sha256"]
        self.held(verify(receipt=receipt), "selection_receipt_mismatch")

    def test_capacity_plan_bound(self):
        f = sample(); f["capacity"]["local_reserve_bytes"] += 1
        original, changed = verify(), verify(fixture=f)
        self.assertEqual(original["synthetic_manifest_sha256"], changed["synthetic_manifest_sha256"])
        self.assertNotEqual(original["synthetic_binding_sha256"], changed["synthetic_binding_sha256"])

    def test_manifest_date_bound(self):
        f = sample(); f["entries"][0]["retrieved_utc"] = "2026-12-20T12:00:00Z"
        original, changed = verify(), verify(fixture=f)
        self.assertEqual(original["synthetic_selection_sha256"], changed["synthetic_selection_sha256"])
        self.assertNotEqual(original["synthetic_binding_sha256"], changed["synthetic_binding_sha256"])

    def test_cli_inert(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", b.__file__, "--live"],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stderr, "")
        self.assertEqual(json.loads(p.stdout), {"status":"blocked",
            "reason":"archive_selection_activation_not_implemented","network_requests":0})
