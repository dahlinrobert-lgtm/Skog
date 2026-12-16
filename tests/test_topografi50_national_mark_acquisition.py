"""Small synthetic archives and mocked transport; no service or credentials."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import zipfile

from scripts import topografi50_national_mark_acquisition as mark
from scripts import topografi50_geotorget_metadata_probe as probe

ORDER = "synthetic-order"
USER = "synthetic-user"
PASSWORD = "synthetic-password"
PATH = mark.PATH_PREFIX + "Synthetic%2Btoken="
STAMP = "synthetic-timestamp"


def make_archive(name="mark.gpkg", data=b"synthetic-not-a-database"):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr(name, data)
    return stream.getvalue()


def order():
    return {"objektidentitet": ORDER, "produktnamn": probe.PRODUCT,
            "produktTyp": "NEDLADDNING", "status": "AKTIV", "abonnemang": True,
            "produktinformation": {"srs": "3006", "uttagsparametrar": {"unknown": "synthetic"}}}


def delivery(identity="synthetic-delivery"):
    return {"objektidentitet": identity, "status": "LYCKAD", "typ": "BAS",
            "skapad": STAMP, "uppdaterad": STAMP,
            "metadata": {"size": mark.EXPECTED_DELIVERY_BYTES}}


def listing(size, path=PATH, updated=STAMP):
    return [{"path": path, "title": mark.TARGET, "type": "application/octet-stream",
             "length": size, "updated": updated}] + [
        {"path": "https://not-followed.invalid/token", "title": "other_" + str(i),
         "type": "application/octet-stream", "length": 1} for i in range(mark.EXPECTED_ROOT_FILES-1)]


def replies(size):
    return [order(), delivery(), listing(size), delivery(), delivery(), listing(size), delivery()]


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.body = make_archive()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.size = patch.object(mark, "EXPECTED_BYTES", len(self.body))
        self.size.start()
        self.addCleanup(self.size.stop)

    def simulate(self, answers, *, fail_asset=False, free=True, extended=False, slow=False,
                 recovery=False):
        def download(oid, path, auth, output, *, asset_seconds):
            self.assertEqual(asset_seconds, mark.SLOW_TRANSFER_ASSET_SECONDS if slow else
                             mark.EXTENDED_ASSET_SECONDS if extended else mark.ASSET_SECONDS)
            self.assertEqual((oid, path), (ORDER, PATH))
            output.write_bytes(self.body)
            if fail_asset:
                raise mark.Error("asset_truncated")
            return hashlib.sha256(self.body).hexdigest()
        def sleep_while_owned(seconds):
            candidates = list(self.root.glob("topo50-mark-*/" + mark.TARGET))
            self.assertEqual(len(candidates), 1)
            self.assertEqual(candidates[0].read_bytes(), self.body)
        with patch.object(probe, "_get_json", side_effect=answers) as get, \
                patch.object(mark.time, "sleep", side_effect=sleep_while_owned) as sleep, \
                redirect_stdout(io.StringIO()) as output, \
                patch.object(mark, "_stream_asset", side_effect=download) as stream, \
                patch.object(mark, "_free", return_value=8*1024**3,
                             side_effect=None if free else mark.Error("insufficient_temporary_disk")):
            try:
                result = mark.acquire(ORDER, USER, PASSWORD, self.root,
                                      confirmed=True, budget_confirmed=True, extended_budget_confirmed=extended,
                                      slow_transfer_budget_confirmed=slow,
                                      post_metadata_recovery_confirmed=recovery)
            finally:
                self.assertEqual(list(self.root.iterdir()), [])
                self.get_calls = get.call_args_list
                self.asset_calls = stream.call_count
                self.sleep_calls = [c.args[0] for c in sleep.call_args_list]
                self.progress_output = output.getvalue()
            return result

    def test_exact_single_asset_and_seven_metadata_calls_cleanup(self):
        out = self.simulate(replies(len(self.body)))
        self.assertEqual(self.asset_calls, 1)
        self.assertEqual([x.args[1] for x in self.get_calls],
                         [probe.SUFFIXES[i] for i in (0, 1, 2, 1, 1, 2, 1)])
        self.assertEqual(out["metadata_get_count"], 7)
        self.assertFalse(out["post_metadata_recovery_authorized"])
        self.assertEqual(out["post_metadata_rounds"], 1)
        self.assertEqual(out["asset_budget_seconds"], 600)
        self.assertEqual(out["sha256"], hashlib.sha256(self.body).hexdigest())
        self.assertEqual(out["gpkg_filename_candidates"], 1)
        self.assertEqual(out["preflight_free_bytes"], 8*1024**3)
        self.assertEqual(out["post_download_free_bytes"], 8*1024**3)
        self.assertTrue(out["temporary_cleanup_complete"])
        for flag in ("same_delivery_pinned", "zip_crc_verified", "extracted",
                     "geopackage_contents_verified", "county_pilot_verified"):
            self.assertFalse(out[flag])
        for private in (ORDER, USER, PASSWORD, STAMP, PATH, "mark.gpkg"):
            self.assertNotIn(private, json.dumps(out))

    def test_confirmation_and_disk_before_any_network(self):
        with patch.object(probe, "_get_json") as get, patch.object(mark, "_stream_asset") as asset:
            for c, b in ((False, True), (True, False), (1, True)):
                with self.assertRaisesRegex(mark.Error, "^confirmation_required$"):
                    mark.acquire(ORDER, USER, PASSWORD, self.root, confirmed=c, budget_confirmed=b)
            get.assert_not_called()
            asset.assert_not_called()
        with self.assertRaisesRegex(mark.Error, "^insufficient_temporary_disk$"):
            self.simulate([], free=False)
        self.assertEqual(self.get_calls, [])
        self.assertEqual(self.asset_calls, 0)
        with patch.object(mark.shutil, "disk_usage", return_value=MagicMock(free=0)):
            with self.assertRaisesRegex(mark.Error, "^insufficient_temporary_disk$"):
                mark._free(self.root, 1)

    def test_extended_budget_is_explicit_and_does_not_expand_scope(self):
        out = self.simulate(replies(len(self.body)), extended=True)
        self.assertEqual(out["asset_budget_seconds"], 1800)
        self.assertEqual(len(self.get_calls), 7)
        self.assertEqual(self.asset_calls, 1)
        with patch.object(probe, "_get_json") as get:
            for invalid in (1, "true", None):
                with self.assertRaisesRegex(mark.Error, "^confirmation_required$"):
                    mark.acquire(ORDER, USER, PASSWORD, self.root, confirmed=True,
                                 budget_confirmed=True, extended_budget_confirmed=invalid)
            get.assert_not_called()

    def test_slow_budget_is_explicit_and_preserves_scope(self):
        out = self.simulate(replies(len(self.body)), slow=True)
        self.assertEqual(out["asset_budget_seconds"], 10800)
        self.assertEqual(out["archive_bytes"], len(self.body))
        self.assertEqual(len(self.get_calls), 7)
        self.assertEqual(self.asset_calls, 1)
        self.assertTrue(out["temporary_cleanup_complete"])
        for flag in ("same_delivery_pinned", "zip_crc_verified", "extracted",
                     "geopackage_contents_verified", "county_pilot_verified"):
            self.assertFalse(out[flag])

    def test_slow_budget_denies_conflicting_or_missing_approvals_before_network(self):
        with patch.object(probe, "_get_json") as get, patch.object(mark, "_stream_asset") as asset:
            for c, b, extended, slow in (
                    (False, True, False, True), (True, False, False, True),
                    (True, True, True, True), (True, True, False, 1),
                    (True, True, False, "true"), (True, True, False, None)):
                with self.subTest(c=c, b=b, extended=extended, slow=slow):
                    with self.assertRaisesRegex(mark.Error, "^confirmation_required$"):
                        mark.acquire(ORDER, USER, PASSWORD, self.root,
                                     confirmed=c, budget_confirmed=b,
                                     extended_budget_confirmed=extended,
                                     slow_transfer_budget_confirmed=slow)
            get.assert_not_called()
            asset.assert_not_called()

    def test_post_recovery_requires_slow_and_original_exact_booleans(self):
        with patch.object(probe, "_get_json") as get, patch.object(mark, "_stream_asset") as asset:
            for c, b, extended, slow, recovery in (
                    (False, True, False, True, True), (True, False, False, True, True),
                    (True, True, True, False, True), (True, True, False, False, True),
                    (True, True, False, True, 1), (True, True, False, True, "true")):
                with self.assertRaisesRegex(mark.Error, "^confirmation_required$"):
                    mark.acquire(ORDER, USER, PASSWORD, self.root,
                                 confirmed=c, budget_confirmed=b,
                                 extended_budget_confirmed=extended,
                                 slow_transfer_budget_confirmed=slow,
                                 post_metadata_recovery_confirmed=recovery)
            get.assert_not_called()
            asset.assert_not_called()

    def test_post_recovery_restarts_whole_sandwich_keeps_one_asset(self):
        initial = replies(len(self.body))
        for offset in range(3):
            with self.subTest(offset=offset):
                failure = probe.RetryableTransportError("socket_timeout")
                answers = initial[:4+offset] + [failure] + initial[4:]
                out = self.simulate(answers, slow=True, recovery=True)
                self.assertEqual(out["metadata_get_count"], 8+offset)
                self.assertEqual(out["post_metadata_rounds"], 2)
                self.assertTrue(out["post_metadata_recovery_authorized"])
                self.assertEqual(self.asset_calls, 1)
                self.assertEqual(self.sleep_calls, [15])
                self.assertEqual([x.args[1] for x in self.get_calls[-3:]],
                                 [probe.SUFFIXES[i] for i in (1, 2, 1)])
                self.assertEqual(out["sha256"], hashlib.sha256(self.body).hexdigest())
                self.assertTrue(out["temporary_cleanup_complete"])
                for private in (ORDER, USER, PASSWORD, STAMP, PATH):
                    self.assertNotIn(private, self.progress_output)
                retry = next(row for row in map(json.loads, self.progress_output.splitlines())
                             if row["status"] == "post_metadata_retry")
                self.assertEqual(retry["metadata_phase"],
                                 ("post_delivery_first", "post_listing", "post_delivery_second")[offset])

    def test_recovery_max_thirteen_gets_and_exhaustion(self):
        original = replies(len(self.body))
        bad_round = original[4:6] + [probe.RetryableTransportError("connection_failure")]
        for final in (original[4:], bad_round):
            answers = original[:4] + bad_round + bad_round + final
            if final is bad_round:
                with self.assertRaisesRegex(mark.MetadataFailure, "^transport_failed$") as caught:
                    self.simulate(answers, slow=True, recovery=True)
                self.assertEqual(caught.exception.diagnostics["metadata_get_count"], 13)
                self.assertEqual(caught.exception.diagnostics["metadata_phase"], "post_delivery_second")
            else:
                out = self.simulate(answers, slow=True, recovery=True)
                self.assertEqual(out["metadata_get_count"], 13)
                self.assertEqual(out["post_metadata_rounds"], 3)
            self.assertEqual(self.asset_calls, 1)
            self.assertEqual(len(self.get_calls), 13)
            self.assertEqual(self.sleep_calls, [15, 45])

    def test_no_retry_pre_asset_asset_or_unclassified_and_policy_errors(self):
        original = replies(len(self.body))
        transient = probe.RetryableTransportError("connection_failure")
        with self.assertRaises(mark.MetadataFailure):
            self.simulate([transient], slow=True, recovery=True)
        self.assertEqual(self.asset_calls, 0)
        self.assertEqual(self.sleep_calls, [])
        with self.assertRaisesRegex(mark.Error, "^asset_truncated$"):
            self.simulate(original, slow=True, recovery=True, fail_asset=True)
        self.assertEqual(self.asset_calls, 1)
        self.assertEqual(self.sleep_calls, [])
        for failure, recovery in [(transient, False)] + [
                (probe.ProbeError(reason), True) for reason in
                ("transport_failed", "http_403", "http_429", "redirect_denied",
                 "invalid_json", "metadata_length_mismatch")]:
            with self.assertRaises(mark.MetadataFailure):
                self.simulate(original[:4] + [failure], slow=True, recovery=recovery)
            self.assertEqual(self.asset_calls, 1)
            self.assertEqual(len(self.get_calls), 5)
            self.assertEqual(self.sleep_calls, [])

    def test_recovery_does_not_override_delivery_mismatch(self):
        original = replies(len(self.body))
        transient = probe.ProbeError("metadata_timeout")
        for changed in (delivery("changed"),):
            with self.assertRaisesRegex(mark.Error, "^delivery_changed_after_asset$"):
                self.simulate(original[:4] + [transient, changed], slow=True, recovery=True)
            self.assertEqual(self.sleep_calls, [15])
            self.assertEqual(self.asset_calls, 1)
            self.assertEqual(len(self.get_calls), 6)
        with self.assertRaisesRegex(mark.Error, "^delivery_or_listing_changed_after_asset$"):
            self.simulate(original[:5] + [listing(len(self.body), updated="changed")],
                          slow=True, recovery=True)
        self.assertEqual(self.sleep_calls, [])
        # Cooperative metadata deadline has a bounded recovery path too.
        out = self.simulate(original[:4] + [transient] + original[4:], slow=True, recovery=True)
        self.assertEqual(out["metadata_get_count"], 8)

    def test_cli_exact_confirmations_and_safe_failure_output(self):
        standard = ["--confirm-national-mark-download", "--confirm-ephemeral-budget"]
        extra = "--confirm-extended-asset-budget"
        slow = "--confirm-slow-transfer-budget"
        recover = "--confirm-post-download-metadata-recovery"
        for args in ([], [extra], standard[:1] + [extra], standard + [extra, extra],
                     [slow], standard[:1] + [slow], standard + [slow, slow],
                     standard + [extra, slow], standard + [slow, extra],
                     standard + [recover], standard + [extra, recover],
                     standard + [slow, recover, recover]):
            with patch.object(mark.sys, "argv", ["script"] + args), \
                    patch.object(mark, "acquire") as acquire, redirect_stdout(io.StringIO()):
                self.assertEqual(mark.main(), 2)
                acquire.assert_not_called()
        for args, extended, long, recovery in ((standard, False, False, False),
                                     (standard + [extra], True, False, False),
                                     (standard + [slow], False, True, False),
                                     (standard + [slow, recover], False, True, True)):
            with patch.object(mark.sys, "argv", ["script"] + args), \
                    patch.object(mark, "acquire", return_value={"status": "synthetic"}) as acquire, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(mark.main(), 0)
                self.assertIs(acquire.call_args.kwargs["extended_budget_confirmed"], extended)
                self.assertIs(acquire.call_args.kwargs["slow_transfer_budget_confirmed"], long)
                self.assertIs(acquire.call_args.kwargs["post_metadata_recovery_confirmed"], recovery)
        diagnostic = {"asset_phase": "body", "received_bytes": 17,
                      "written_bytes": 16, "asset_elapsed_seconds": 600.1,
                      "expected_bytes": 20, "asset_budget_seconds": 600}
        with patch.object(mark.sys, "argv", ["script"] + standard), \
                patch.object(mark, "acquire", side_effect=mark.AssetFailure("asset_timeout", diagnostic)), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(mark.main(), 2)
        self.assertEqual(json.loads(output.getvalue()),
                         {"status": "failed_closed", "reason": "asset_timeout", **diagnostic})

    def test_scope_and_path_changes_stop_before_asset(self):
        cases = []
        a = replies(len(self.body)); a[0]["status"] = "AVSLUTAD"; cases.append(a)
        a = replies(len(self.body)); a[1]["metadata"]["size"] += 1; cases.append(a)
        a = replies(len(self.body)); a[2][0]["length"] += 1; cases.append(a)
        a = replies(len(self.body)); a[2][0]["path"] = "https://evil.invalid"; cases.append(a)
        a = replies(len(self.body)); a[3] = delivery("changed"); cases.append(a)
        for a in cases:
            with self.subTest(a=a[0]["status"]), self.assertRaises(mark.Error):
                self.simulate(a)
            self.assertEqual(self.asset_calls, 0)

    def test_post_asset_changed_delivery_or_listing_denied_cleanup(self):
        for index in (4, 5, 6):
            a = replies(len(self.body))
            a[index] = listing(len(self.body), updated="changed") if index == 5 else delivery("changed")
            with self.subTest(index=index), self.assertRaises(mark.Error):
                self.simulate(a)
            self.assertEqual(self.asset_calls, 1)

    def test_partial_download_cleanup(self):
        with self.assertRaisesRegex(mark.Error, "^asset_truncated$"):
            self.simulate(replies(len(self.body)), fail_asset=True)
        self.assertEqual(self.asset_calls, 1)
        self.assertEqual(len(self.get_calls), 4)

    def test_local_digest_mismatch_and_size(self):
        path = self.root / "sample"
        path.write_bytes(self.body)
        with self.assertRaisesRegex(mark.Error, "^local_digest_mismatch$"):
            mark._verify_file(path, "0"*64)
        path.write_bytes(b"short")
        with self.assertRaisesRegex(mark.Error, "^local_size_mismatch$"):
            mark._verify_file(path, "0"*64)

    def test_opaque_path_allowlist(self):
        self.assertEqual(mark._asset_path(PATH), PATH)
        for path in (PATH + "&more=x", PATH + "#fragment", PATH + "\r\n",
                     PATH + "%zz", PATH + " ", mark.PATH_PREFIX, PATH.replace(mark.TARGET, "other.zip"),
                     "//example.invalid" + PATH, PATH.replace("/root/", "/root/../")):
            with self.subTest(path=path), self.assertRaisesRegex(mark.Error, "^asset_path_denied$"):
                mark._asset_path(path)


class TransportTests(unittest.TestCase):
    def call(self, body=b"1234", *, status=200, headers=None, expected=4,
             read=None, getresponse=None, asset_seconds=mark.ASSET_SECONDS):
        response = MagicMock(status=status)
        h = {"Content-Type": "application/octet-stream", "Content-Length": str(expected), **(headers or {})}
        response.getheader.side_effect = lambda name, default=None: h.get(name, default)
        response.read1.side_effect = read if read is not None else io.BytesIO(body).read
        connection = MagicMock()
        connection.getresponse.return_value = response
        if getresponse is not None:
            connection.getresponse.side_effect = lambda: (getresponse(), response)[1]
        self.response = response
        self.connection = connection
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(mark, "EXPECTED_BYTES", expected), \
                patch.object(mark, "_free"), \
                patch.object(mark.http.client, "HTTPSConnection", return_value=connection) as create:
            path = Path(temp) / "fixture"
            with redirect_stdout(io.StringIO()) as output:
                self.output = output
                digest = mark._stream_asset(ORDER, PATH, "Basic synthetic", path,
                                            asset_seconds=asset_seconds)
            create.assert_called_once()
            self.assertEqual(create.call_args.args, (probe.HOST, 443))
            self.assertEqual(path.read_bytes(), body)
            return digest

    def test_stream_and_hash_fixed_endpoint(self):
        self.assertEqual(self.call(), hashlib.sha256(b"1234").hexdigest())
        self.assertEqual(self.connection.request.call_args.args, ("GET", probe.BASE + ORDER + PATH))
        self.assertEqual(self.connection.request.call_args.kwargs["headers"]["Authorization"], "Basic synthetic")
        self.connection.close.assert_called_once()

    def test_deny_redirect_error_framing_binary_mismatch_before_body(self):
        for kwargs in ({"status": 302}, {"status": 403}, {"status": 206},
                       {"headers": {"Content-Length": "5"}}, {"headers": {"Content-Length": None}},
                       {"headers": {"Content-Encoding": "gzip"}}, {"headers": {"Transfer-Encoding": "chunked"}},
                       {"headers": {"Content-Range": "bytes 0-3/4"}}, {"headers": {"Content-Type": "text/html"}}):
            with self.subTest(kwargs=kwargs), self.assertRaises(mark.Error):
                self.call(**kwargs)
            self.response.read1.assert_not_called()
            self.connection.close.assert_called_once()

    def test_truncated_and_oversized_body(self):
        for body, reason in ((b"123", "asset_truncated"), (b"12345", "asset_size_exceeded")):
            with self.subTest(body=body), self.assertRaisesRegex(mark.Error, "^"+reason+"$"):
                self.call(body=body)
            self.connection.close.assert_called_once()

    def test_deadline_before_body(self):
        clock = [0]
        def expire():
            clock[0] = mark.ASSET_SECONDS + 1
        with patch.object(mark.time, "monotonic", side_effect=lambda: clock[0]):
            with self.assertRaisesRegex(mark.AssetFailure, "^asset_timeout$") as caught:
                self.call(getresponse=expire)
        self.response.read1.assert_not_called()
        self.assertEqual(caught.exception.diagnostics["asset_phase"], "headers")
        self.assertEqual(caught.exception.diagnostics["received_bytes"], 0)

    def test_partial_body_deadline_counts_returned_not_written_bytes(self):
        for budget in (mark.ASSET_SECONDS, mark.EXTENDED_ASSET_SECONDS, mark.SLOW_TRANSFER_ASSET_SECONDS):
            clock = [0]
            chunks = iter((b"12", b"34"))
            def read(n):
                block = next(chunks)
                clock[0] += budget / 2 + 1
                return block
            with patch.object(mark.time, "monotonic", side_effect=lambda: clock[0]):
                with self.assertRaisesRegex(mark.AssetFailure, "^asset_timeout$") as caught:
                    self.call(read=read, asset_seconds=budget)
            self.assertEqual(caught.exception.diagnostics["received_bytes"], 4)
            self.assertEqual(caught.exception.diagnostics["written_bytes"], 2)
            self.assertEqual(caught.exception.diagnostics["asset_budget_seconds"], budget)
            self.assertEqual(self.response.read1.call_count, 2)
            self.connection.close.assert_called_once()

    def test_slow_budget_near_complete_success_and_exact_deadline_denial(self):
        # 99.99% received before 180 minutes; last byte may finish with
        # margin, but even this fraction cannot bypass the absolute cap.
        budget = mark.SLOW_TRANSFER_ASSET_SECONDS
        body = b"x" * 9999 + b"y"
        for final_at in (budget - 120, budget):
            clock = [0]
            chunks = iter(((budget - 180, body[:-1]), (final_at, body[-1:]), (final_at, b"")))
            def read(n):
                clock[0], block = next(chunks)
                self.assertLessEqual(len(block), n)
                return block
            with self.subTest(final_at=final_at), \
                    patch.object(mark.time, "monotonic", side_effect=lambda: clock[0]):
                if final_at < budget:
                    self.assertEqual(self.call(body=body, expected=len(body), read=read,
                                               asset_seconds=budget),
                                     hashlib.sha256(body).hexdigest())
                    self.assertEqual(self.response.read1.call_count, 3)
                else:
                    with self.assertRaisesRegex(mark.AssetFailure, "^asset_timeout$") as caught:
                        self.call(body=body, expected=len(body), read=read, asset_seconds=budget)
                    self.assertEqual(caught.exception.diagnostics["received_bytes"], 10000)
                    self.assertEqual(caught.exception.diagnostics["written_bytes"], 9999)
                    self.assertEqual(self.response.read1.call_count, 2)
                self.connection.close.assert_called_once()

    def test_progress_safe_and_periodic(self):
        clock = [0]
        chunks = iter((b"12", b"34", b""))
        def read(n):
            clock[0] += 61
            return next(chunks)
        with patch.object(mark.time, "monotonic", side_effect=lambda: clock[0]):
            self.assertEqual(self.call(read=read), hashlib.sha256(b"1234").hexdigest())
        rows = [json.loads(line) for line in self.output.getvalue().splitlines()]
        self.assertEqual(rows[0]["asset_phase"], "request")
        self.assertEqual(rows[-1]["asset_phase"], "stream_complete")
        self.assertEqual(rows[-1]["received_bytes"], 4)
        self.assertEqual(rows[-1]["written_bytes"], 4)
        self.assertTrue(any(row["asset_phase"] == "body" and row["received_bytes"] == 2 for row in rows))
        for private in (ORDER, USER, PASSWORD, PATH, "Basic synthetic"):
            self.assertNotIn(private, self.output.getvalue())

    def test_socket_error_sanitized_and_unapproved_budget_denied(self):
        def read(n):
            raise TimeoutError("do not log " + PATH)
        with self.assertRaisesRegex(mark.AssetFailure, "^asset_socket_timeout$") as caught:
            self.call(read=read)
        self.assertNotIn(PATH, str(caught.exception))
        self.assertEqual(caught.exception.diagnostics["asset_phase"], "body")
        self.connection.close.assert_called_once()
        with patch.object(mark.http.client, "HTTPSConnection") as create:
            with self.assertRaisesRegex(mark.Error, "^asset_budget_denied$"):
                mark._stream_asset(ORDER, PATH, "Basic synthetic", Path("unused"), asset_seconds=3600)
            create.assert_not_called()


class ZipTests(unittest.TestCase):
    def inventory(self, body):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.zip"
            path.write_bytes(body)
            return mark._zip_inventory(path)

    def test_central_directory_only(self):
        report = self.inventory(make_archive())
        self.assertEqual(report["zip_central_members"], 1)
        self.assertEqual(report["gpkg_filename_candidates"], 1)
        self.assertFalse(report["zip_crc_verified"])

    def test_zip64_trailer(self):
        body = make_archive()
        end = len(body)-22
        _, _, _, _, n, size, offset, _ = struct.unpack_from("<4s4H2IH", body, end)
        record = struct.pack("<4sQ2H2I4Q", b"PK\x06\x06", 44, 45, 45, 0, 0, n, n, size, offset)
        locator = struct.pack("<4sIQI", b"PK\x06\x07", 0, end, 1)
        eocd = struct.pack("<4s4H2IH", b"PK\x05\x06", 0, 0, 0xffff, 0xffff, 0xffffffff, 0xffffffff, 0)
        self.assertEqual(self.inventory(body[:end] + record + locator + eocd)["zip_central_members"], 1)

    def test_bad_trailer_and_member_names_and_no_candidate(self):
        for body in (b"not-zip", make_archive()[:-1], make_archive("../mark.gpkg"),
                     make_archive("/mark.gpkg"), make_archive("mark.txt")):
            with self.subTest(body=body[:10]), self.assertRaises(mark.Error):
                self.inventory(body)

    def test_central_and_expansion_budgets(self):
        for constant, limit in (("MAX_CENTRAL_BYTES", 1), ("MAX_MEMBERS", 0), ("MAX_DECLARED_EXPANSION", 1)):
            with patch.object(mark, constant, limit), self.assertRaises(mark.Error):
                self.inventory(make_archive())

    def test_no_decompression_or_extraction(self):
        body = make_archive()
        with patch.object(zipfile.ZipFile, "open") as op, patch.object(zipfile.ZipFile, "extractall") as extract:
            self.inventory(body)
            op.assert_not_called()
            extract.assert_not_called()


if __name__ == "__main__":
    unittest.main()
