import contextlib
import hashlib
import io
import json
import time
import unittest
import zipfile
from dataclasses import replace
from unittest.mock import patch

from scripts import pm035_local_harvest_projection as q


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fixture():
    # Entirely invented data, including deliberately identifying strings to prove stripping.
    features = [{"type": "Feature", "id": "secret-" + str(i),
                 "properties": {"Kommunnr": 2582 if i % 2 else "2582",
                                "Beteckn": "PRIVATE-ID", "Inkomdatum": "PRIVATE-DATE",
                                "AnmaldHa": 987.654, "name": "PRIVATE-NAME"},
                 "geometry": {"type": "Polygon", "coordinates": [[[999, 999]]]}}
                for i in range(25)]
    features.append({"properties": {"Kommunnr": "2580"}, "geometry": {"type": "Polygon"}})
    state = {"cutting_notifications": {"features": features}, "name": "PRIVATE-TOP"}
    raw = json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"
    canonical = sha(json.dumps(state, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode())
    pin = replace(q.PIN, json_bytes=len(raw), json_sha256=sha(raw), canonical_sha256=canonical,
                  records=len(features), target_polygons=25, snapshot="fixture-only")
    common = dict(record_count=pin.records, canonical_sha256=canonical, source_snapshot_id=pin.snapshot,
                  source_captured_at_utc=pin.captured, source_archive_path=pin.archive_path,
                  archive_snapshot_count=pin.chain_count, full_snapshot_count=pin.full_count,
                  delta_snapshot_count=pin.delta_count, read_only=True, source_archive_modified=False)
    m = dict(common, format_version=1, export_file="national-harvest.json",
             export_bytes=len(raw), export_sha256=sha(raw))
    r = dict(common, status="complete", azure_writes=0, network_requests=0, customer_publication=False)
    return state, raw, m, r, pin


def make_zip(raw, manifest, report, pin, extras=(), data_name="national-harvest.json"):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(data_name, raw)
        z.writestr("export-manifest.json", json.dumps(manifest))
        z.writestr("restore-report.json", json.dumps(report))
        for name, value in extras:
            z.writestr(name, value)
    data = out.getvalue()
    return data, replace(pin, zip_bytes=len(data), zip_sha256=sha(data))


def run(data, pin):
    return q.review_archive(io.BytesIO(data), pin, time.monotonic() + 5)


class ProjectionTests(unittest.TestCase):
    def good(self):
        _, raw, m, r, p = fixture()
        return make_zip(raw, m, r, p)

    def test_exact_pins_and_sanitized_20(self):
        data, pin = self.good()
        out = run(data, pin)
        self.assertEqual(out["projected_rows"], 20)
        self.assertEqual(out["municipal_polygon_count"], 25)
        self.assertEqual(out["source_records_verified"], 26)
        self.assertEqual([x["row"] for x in out["rows"]], list(range(1, 21)))
        self.assertEqual(out, run(data, pin))
        self.assertFalse(out["customer_publication"])
        self.assertFalse(out["transfer_authorized"])
        self.assertFalse(out["alerts"])
        for x in out["rows"]:
            self.assertEqual(set(x), {"row", "municipality_code", "municipality", "type",
                                     "observed_date", "notification_date", "reported_area_ha",
                                     "source", "freshness", "execution"})
            self.assertIsNone(x["notification_date"])
            self.assertIsNone(x["reported_area_ha"])
            self.assertEqual(x["municipality_code"], "2582")
        self.assertNotRegex(json.dumps(out), "PRIVATE|secret-|987.654|999|coordinates|Beteckn|OBJECTID")

    def test_wrong_zip_size_and_hash_stop_before_zip_open(self):
        data, pin = self.good()
        for bad in [replace(pin, zip_bytes=pin.zip_bytes - 1), replace(pin, zip_sha256="0" * 64)]:
            with patch.object(q.zipfile, "ZipFile", side_effect=AssertionError):
                with self.assertRaises(q.Hold):
                    run(data, bad)

    def test_extra_or_traversal_member_rejected(self):
        _, raw, m, r, p = fixture()
        for extra in [("extra.txt", "x"), ("../outside", "x")]:
            data, pin = make_zip(raw, m, r, p, extras=[extra])
            with self.assertRaisesRegex(q.Hold, "zip_members"):
                run(data, pin)
        data, pin = make_zip(raw, m, r, p, data_name="../national-harvest.json")
        with self.assertRaisesRegex(q.Hold, "zip_members"):
            run(data, pin)

    def test_duplicate_member_rejected(self):
        import warnings
        _, raw, m, r, p = fixture()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            data, pin = make_zip(raw, m, r, p, extras=[("restore-report.json", "{}")])
        with self.assertRaisesRegex(q.Hold, "zip_members"):
            run(data, pin)

    def test_metadata_size_limit(self):
        _, raw, m, r, p = fixture()
        data, pin = make_zip(raw, dict(m, extra="x" * 65536), r, p)
        with self.assertRaisesRegex(q.Hold, "metadata_size"):
            run(data, pin)

    def test_mismatched_metadata_rejected(self):
        _, raw, m, r, p = fixture()
        for bad in [dict(m, record_count=1), dict(m, source_archive_modified=True),
                    dict(m, source_snapshot_id="different"), dict(m, format_version=True)]:
            data, pin = make_zip(raw, bad, r, p)
            with self.assertRaisesRegex(q.Hold, "export_manifest"):
                run(data, pin)
        for bad in [dict(r, status="partial"), dict(r, customer_publication=True), dict(r, azure_writes=False)]:
            data, pin = make_zip(raw, m, bad, p)
            with self.assertRaisesRegex(q.Hold, "restore_report"):
                run(data, pin)

    def test_json_hash_mismatch(self):
        _, raw, m, r, p = fixture()
        data, pin = make_zip(raw.replace(b"PRIVATE-ID", b"CHANGED-ID"), m, r, p)
        with self.assertRaisesRegex(q.Hold, "json_identity"):
            run(data, pin)

    def test_canonical_mismatch_even_when_zip_and_json_pins_match(self):
        _, raw, m, r, p = fixture()
        bad = "a" * 64
        p = replace(p, canonical_sha256=bad)
        data, pin = make_zip(raw, dict(m, canonical_sha256=bad), dict(r, canonical_sha256=bad), p)
        with self.assertRaisesRegex(q.Hold, "canonical_identity"):
            run(data, pin)

    def test_exact_count_and_scope(self):
        state, _, _, _, pin = fixture()
        for bad in [replace(pin, records=1), replace(pin, target_polygons=26)]:
            with self.assertRaises(q.Hold):
                q.project(state, bad, time.monotonic() + 5)
        for value in [2582.0, "02582", True]:
            state["cutting_notifications"]["features"][0]["properties"]["Kommunnr"] = value
            with self.assertRaisesRegex(q.Hold, "municipal_count"):
                q.project(state, pin, time.monotonic() + 5)

    def test_strict_json(self):
        for value, code in [(b'{"x":1,"x":2}', "duplicate_json_key"), (b'{"x":NaN}', "nonfinite_json")]:
            with self.assertRaisesRegex(q.Hold, code):
                q.parse(value)

    def test_deadline(self):
        data, pin = self.good()
        with self.assertRaisesRegex(q.Hold, "time_budget"):
            q.review_archive(io.BytesIO(data), pin, time.monotonic() - 1)

    def test_cli_default_holds_before_any_path_preflight(self):
        out = io.StringIO()
        with patch.object(q, "windows_local_preflight", side_effect=AssertionError), contextlib.redirect_stdout(out):
            self.assertEqual(q.main(["--archive", "synthetic-never-open.zip"]), 2)
        self.assertEqual(json.loads(out.getvalue())["projected_rows"], 0)

    def test_invalid_cli_does_not_echo_private_path(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(q.main(["--unknown=PRIVATE-PATH"]), 2)
        self.assertNotIn("PRIVATE-PATH", out.getvalue())
        self.assertEqual(json.loads(out.getvalue())["reason"], "invalid_cli")

    def test_confirm_on_non_windows_holds_before_file_open(self):
        out = io.StringIO()
        with patch.object(q.sys, "platform", "linux"), patch.object(q.Path, "open", side_effect=AssertionError), contextlib.redirect_stdout(out):
            self.assertEqual(q.main(["--archive", "synthetic-never-open.zip", "--confirm-local-reviewed-run"]), 2)
        self.assertEqual(json.loads(out.getvalue())["reason"], "windows_python312_required")

    def test_supervisor_timeout_no_partial_or_stderr(self):
        out = io.StringIO()
        err = q.subprocess.TimeoutExpired("private", 600, output=b"PRIVATE")
        with patch.object(q.subprocess, "run", side_effect=err) as call, contextlib.redirect_stdout(out):
            self.assertEqual(q.supervise(q.Path("fixture.zip")), 2)
        self.assertEqual(call.call_args.kwargs["timeout"], 600)
        self.assertNotIn("PRIVATE", out.getvalue())
        self.assertEqual(json.loads(out.getvalue())["reason"], "worker_timeout")

    def test_supervisor_rejects_unexpected_result(self):
        out = io.StringIO()
        with patch.object(q.subprocess, "run", return_value=q.subprocess.CompletedProcess([], 0, b'{"raw":"PRIVATE"}', b"")), contextlib.redirect_stdout(out):
            self.assertEqual(q.supervise(q.Path("fixture.zip")), 2)
        self.assertNotIn("PRIVATE", out.getvalue())

    def test_supervisor_accepts_only_exact_fixed_rows(self):
        packet = {"status": "local_review_only", "snapshot": q.PIN.snapshot,
                  "source_records_verified": q.PIN.records, "municipal_polygon_count": q.PIN.target_polygons,
                  "projected_rows": 20, "rows": [q.safe_row(i, q.PIN) for i in range(20)],
                  "customer_publication": False, "transfer_authorized": False, "alerts": False}
        for valid in (True, False):
            if not valid:
                packet["rows"][0]["raw"] = "PRIVATE"
            out = io.StringIO()
            proc = q.subprocess.CompletedProcess([], 0, json.dumps(packet).encode(), b"")
            with patch.object(q.subprocess, "run", return_value=proc), contextlib.redirect_stdout(out):
                self.assertEqual(q.supervise(q.Path("fixture.zip")), 0 if valid else 2)
            self.assertNotIn("PRIVATE", out.getvalue())

    def test_cooperative_canonical_parity(self):
        value = {"z": [True, None, 1.0, -0.0, 1e-12, "Ö"], "a": {"b": 4, "a": "🐻"}}
        expected = sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode())
        self.assertEqual(q.canonical_digest(value, time.monotonic() + 5), expected)


if __name__ == "__main__":
    unittest.main()
