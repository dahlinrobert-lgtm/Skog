import unittest
import io
import json
from contextlib import redirect_stdout
from urllib.error import HTTPError
from unittest.mock import Mock, patch
from scripts.lantmateriet_rike_ephemeral_audit import audit, NoRedirect, EXPECTED_BYTES, EXPECTED_SOURCE_SHA256, AuditHTTPFailure, main, _asset_basic_header

class AuditTests(unittest.TestCase):
    def test_denied_before_metadata(self):
        request = Mock()
        with self.assertRaises(ValueError):
            audit(request)
        request.assert_not_called()

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_changed_size_no_asset(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES+1})
        opener = Mock()
        with self.assertRaises(ValueError):
            audit(Mock(), authorized=True, opener=opener)
        opener.open.assert_not_called()

    def test_redirect_denied(self):
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None,None,302,None,None,"https://dl1.lantmateriet.se/other")

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_short_response(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES})
        opener = Mock()
        response = Mock(status=200, headers={})
        response.geturl.return_value = plan.return_value[0]
        response.read.return_value = b""
        from contextlib import nullcontext
        opener.open.return_value = nullcontext(response)
        validator = Mock()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            audit(Mock(), authorized=True, opener=opener, validator=validator)
        validator.assert_not_called()

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_metadata_http_error_reports_only_stage_and_status(self, plan):
        secret_url = "https://api.lantmateriet.se/private?credential=DO_NOT_LOG"
        plan.side_effect = HTTPError(secret_url, 401, "PRIVATE TEXT", {}, None)
        with self.assertRaises(AuditHTTPFailure) as caught:
            audit(Mock(), authorized=True)
        self.assertEqual((caught.exception.stage, caught.exception.status_code), ("stac_metadata", 401))
        self.assertNotIn("DO_NOT_LOG", str(caught.exception))
        self.assertNotIn(secret_url, str(caught.exception))

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_asset_http_error_reports_only_stage_and_status(self, plan):
        secret_url = "https://dl1.lantmateriet.se/private.zip?token=DO_NOT_LOG"
        plan.return_value = (secret_url, {"declared_bytes": EXPECTED_BYTES})
        opener = Mock()
        opener.open.side_effect = HTTPError(secret_url, 403, "PRIVATE TEXT", {}, None)
        with self.assertRaises(AuditHTTPFailure) as caught:
            audit(Mock(), authorized=True, opener=opener)
        self.assertEqual((caught.exception.stage, caught.exception.status_code), ("asset_get", 403))
        self.assertNotIn("DO_NOT_LOG", str(caught.exception))

    @patch("scripts.lantmateriet_rike_ephemeral_audit.audit")
    @patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester")
    def test_main_sanitizes_http_error_as_machine_readable_json(self, requester, audit_mock):
        audit_mock.side_effect = AuditHTTPFailure("asset_get", 403)
        with patch("sys.argv", ["audit", "--confirm-authorized-download"]):
            result = io.StringIO()
            with redirect_stdout(result):
                rc = main()
        self.assertEqual(rc, 2)
        payload = json.loads(result.getvalue())
        self.assertEqual(payload["stage"], "asset_get")
        self.assertEqual(payload["http_status"], 403)
        self.assertFalse(payload["source_sha256_verified"])
        self.assertNotIn("https://", result.getvalue())

    def test_http_status_is_bounded_and_stage_is_allowlisted(self):
        self.assertIsNone(AuditHTTPFailure("asset_get", 999).status_code)
        with self.assertRaises(ValueError):
            AuditHTTPFailure("unknown_phase", 403)

    def test_asset_basic_requires_separate_approval(self):
        with self.assertRaisesRegex(ValueError, "not approved"):
            _asset_basic_header("test-user", "secret", confirmed=False,
                                href="https://dl1.lantmateriet.se/candidate.zip")

    def test_asset_basic_never_sent_outside_exact_host(self):
        for href in (
            "https://example.test/a.zip",
            "http://dl1.lantmateriet.se/a.zip",
            "https://dl1.lantmateriet.se.evil.test/a.zip",
            "https://dl1.lantmateriet.se:8443/a.zip",
            "https://dl1.lantmateriet.se/a.zip?token=example",
        ):
            with self.subTest(href=href), self.assertRaises(ValueError):
                _asset_basic_header("test-user", "secret", confirmed=True, href=href)

    def test_asset_basic_missing_dedicated_credentials_denied(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            _asset_basic_header("", "", confirmed=True,
                                href="https://dl1.lantmateriet.se/candidate.zip")

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_explicit_asset_basic_header_only_for_approved_url(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/candidate.zip",
                             {"declared_bytes": EXPECTED_BYTES})
        opener = Mock()
        from contextlib import nullcontext
        response = Mock(status=200, headers={})
        response.geturl.return_value = plan.return_value[0]
        response.read.return_value = b""
        opener.open.return_value = nullcontext(response)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            audit(Mock(), authorized=True, asset_basic_confirmed=True,
                  asset_username="test-user", asset_password="secret",
                  opener=opener)
        outgoing = opener.open.call_args.args[0]
        self.assertTrue(outgoing.get_header("Authorization").startswith("Basic "))
        self.assertNotIn("secret", str(outgoing.header_items()))

    @patch("scripts.lantmateriet_rike_ephemeral_audit.audit")
    @patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester")
    def test_main_reuses_existing_account_only(self, requester, audit_mock):
        audit_mock.return_value = {"status": "synthetic"}
        with patch.dict("os.environ", {"LANTMATERIET_USERNAME": "fixture-user", "LANTMATERIET_PASSWORD": "fixture-password"}, clear=True), patch("sys.argv", ["audit", "--confirm-authorized-download", "--confirm-asset-basic"]), redirect_stdout(io.StringIO()):
            self.assertEqual(main(), 0)
        self.assertEqual(audit_mock.call_args.kwargs["asset_username"], "fixture-user")
        self.assertEqual(audit_mock.call_args.kwargs["asset_password"], "fixture-password")
        self.assertTrue(audit_mock.call_args.kwargs["asset_basic_confirmed"])

    def test_pinned_observed_source_hash_has_expected_shape(self):
        self.assertEqual(len(EXPECTED_SOURCE_SHA256), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in EXPECTED_SOURCE_SHA256))

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_changed_source_hash_denied_after_complete_structural_zip(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES})
        opener = Mock()
        from contextlib import nullcontext
        response = Mock(status=200, headers={})
        response.geturl.return_value = plan.return_value[0]
        response.read.side_effect = [b"x" * EXPECTED_BYTES, b""]
        opener.open.return_value = nullcontext(response)
        validator = Mock(return_value={
            "status": "complete_offline_schema_inventory",
            "source_zip_sha256": "0" * 64,
        })
        with self.assertRaisesRegex(ValueError, "SHA256 differs"):
            audit(Mock(), authorized=True, opener=opener, validator=validator)
        validator.assert_called_once()

    def test_topology_requires_prior_census_approval_before_metadata(self):
        request = Mock()
        with self.assertRaisesRegex(ValueError, "separate structural census approval"):
            audit(request, authorized=True, topology_qa_confirmed=True)
        request.assert_not_called()

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_topology_anomaly_denied_without_publication(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES})
        from contextlib import nullcontext
        response = Mock(status=200, headers={})
        response.geturl.return_value = plan.return_value[0]
        response.read.side_effect = [b"x" * EXPECTED_BYTES, b""]
        opener = Mock()
        opener.open.return_value = nullcontext(response)
        validator = Mock(return_value={
            "status": "complete_offline_schema_inventory",
            "source_zip_sha256": EXPECTED_SOURCE_SHA256,
            "geometry_census": {"status": "complete_header_census"},
            "topology_qa": {"status": "requires_review"},
        })
        with self.assertRaisesRegex(ValueError, "Topological review is incomplete"):
            audit(Mock(), authorized=True, geometry_census_confirmed=True,
                  topology_qa_confirmed=True, opener=opener, validator=validator)
        self.assertTrue(validator.call_args.kwargs["topology_qa"])
        self.assertTrue(validator.call_args.kwargs["geometry_census"])

    def test_coverage_requires_prior_topology_approval_before_metadata(self):
        request = Mock()
        with self.assertRaisesRegex(ValueError, "separately approved topology QA"):
            audit(request, authorized=True, coverage_qa_confirmed=True)
        request.assert_not_called()

    @patch("scripts.lantmateriet_rike_ephemeral_audit._build_plan")
    def test_coverage_mismatch_denied_without_publication(self, plan):
        plan.return_value = ("https://dl1.lantmateriet.se/test.zip", {"declared_bytes": EXPECTED_BYTES})
        from contextlib import nullcontext
        response = Mock(status=200, headers={})
        response.geturl.return_value = plan.return_value[0]
        response.read.side_effect = [b"x" * EXPECTED_BYTES, b""]
        opener = Mock()
        opener.open.return_value = nullcontext(response)
        validator = Mock(return_value={
            "status": "complete_offline_schema_inventory",
            "source_zip_sha256": EXPECTED_SOURCE_SHA256,
            "geometry_census": {"status": "complete_header_census"},
            "topology_qa": {"status": "complete_topology_qa"},
            "coverage_qa": {
                "status": "requires_review",
                "layers": [
                    {"table_name": name, "feature_count": n,
                     "sum_area_km2": 531929.321, "union_area_km2": 531929.32,
                     "within_layer_overlap_m2": 0.0, "uncovered_vs_rike_m2": 2.0,
                     "outside_rike_m2": 0.0, "coverage_tolerance_m2": 1.0,
                     "within_tolerance": False}
                    for name, n in (("kommun", 290), ("lan", 21), ("rike", 1))
                ],
            },
        })
        with self.assertRaisesRegex(ValueError, "Inter-layer coverage review is incomplete"):
            audit(Mock(), authorized=True, geometry_census_confirmed=True,
                  topology_qa_confirmed=True, coverage_qa_confirmed=True,
                  opener=opener, validator=validator)
        self.assertTrue(validator.call_args.kwargs["coverage_qa"])
        self.assertTrue(validator.call_args.kwargs["topology_qa"])

    def test_coverage_review_diagnostic_whitelists_aggregate_fields(self):
        from scripts.lantmateriet_rike_ephemeral_audit import CoverageReviewRequired
        rows = [
            {"table_name": name, "feature_count": count,
             "sum_area_km2": 531929.321, "union_area_km2": 531929.320,
             "within_layer_overlap_m2": 6.0,
             "uncovered_vs_rike_m2": 3.25,
             "outside_rike_m2": 0.0,
             "coverage_tolerance_m2": 1.0,
             "within_tolerance": False,
             "private_identifier": "MUST_NOT_APPEAR"}
            for name, count in (("kommun", 290), ("lan", 21), ("rike", 1))
        ]
        err = CoverageReviewRequired({
            "status": "requires_review", "layers": rows,
            "source_url": "https://private.example.test/secret",
            "secret": "MUST_NOT_APPEAR",
        })
        with patch("scripts.lantmateriet_rike_ephemeral_audit.audit", side_effect=err), \
                patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                patch("sys.argv", ["audit", "--confirm-authorized-download"]):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main()
        self.assertEqual(rc, 2)
        text = stream.getvalue()
        report = json.loads(text)
        self.assertEqual(report["reason"], "measured_difference_requires_review")
        self.assertEqual(report["stage"], "coverage_qa")
        self.assertEqual(report["aggregate_layers"][0]["uncovered_vs_rike_m2"], 3.25)
        self.assertEqual(len(report["aggregate_layers"]), 3)
        self.assertNotIn("MUST_NOT_APPEAR", text)
        self.assertNotIn("private.example", text)
        self.assertNotIn("source_url", text)
        self.assertEqual(report["persistent_files"], 0)
        self.assertFalse(report["customer_publication"])

    def test_untrusted_coverage_report_does_not_bypass_diagnostic_whitelist(self):
        from scripts.lantmateriet_rike_ephemeral_audit import CoverageReviewRequired
        def row(name, n):
            return {"table_name": name, "feature_count": n,
                    "sum_area_km2": 1., "union_area_km2": 1.,
                    "within_layer_overlap_m2": 0., "uncovered_vs_rike_m2": 0.,
                    "outside_rike_m2": 0., "coverage_tolerance_m2": 1.,
                    "within_tolerance": True}
        rows = [row("kommun", 290), row("lan", 21), row("rike", 1)]
        for tampered in (
            [{**rows[0], "uncovered_vs_rike_m2": float("nan")}, *rows[1:]],
            [{**rows[0], "table_name": "secret table"}, *rows[1:]],
            [{**rows[0], "feature_count": 291}, *rows[1:]],
            [{**rows[0], "uncovered_vs_rike_m2": float("inf")}, *rows[1:]],
            [{**rows[0], "within_tolerance": "false"}, *rows[1:]],
        ):
            with self.subTest(tampered=tampered[0]), self.assertRaises(ValueError):
                CoverageReviewRequired({"status": "requires_review", "layers": tampered})

    def test_incomplete_overlay_has_only_fixed_stage_and_reason(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        with patch("scripts.lantmateriet_rike_ephemeral_audit.audit",
                   side_effect=CoverageComputationError("PRIVATE_GEOMETRY_DETAIL")), \
                patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                patch("sys.argv", ["audit", "--confirm-authorized-download"]):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main()
        self.assertEqual(rc, 2)
        report = json.loads(stream.getvalue())
        self.assertEqual(report["stage"], "coverage_qa")
        self.assertEqual(report["reason"], "coverage_computation_incomplete")
        self.assertEqual(report["operation"], "unknown")
        self.assertIsNone(report["negative_aggregate_magnitude_band"])
        self.assertIsNone(report["independent_sum_verdict"])
        self.assertIsNone(report["direct_overlap_verdict"])
        self.assertIsNone(report["cross_layer_difference_verdict"])
        self.assertEqual(report["aggregate_layers"], [])
        self.assertNotIn("PRIVATE_GEOMETRY_DETAIL", stream.getvalue())

    def test_negative_aggregate_magnitude_band_is_fixed_and_sanitized(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts.lantmateriet_rike_ephemeral_audit import main
        for candidate, expected in (
            ("under_1_m2", "under_1_m2"),
            ("1_to_100_m2", "1_to_100_m2"),
            ("100_to_10000_m2", "100_to_10000_m2"),
            ("at_least_10000_m2", "at_least_10000_m2"),
            ("PRIVATE_GEOMETRY_COORDINATE", None),
        ):
            with self.subTest(candidate=candidate), patch(
                "scripts.lantmateriet_rike_ephemeral_audit.audit",
                side_effect=CoverageComputationError(
                    "kommun_metrics_negative_aggregate",
                    aggregate_magnitude_band=candidate,
                ),
            ), patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                 patch("sys.argv", ["audit", "--confirm-authorized-download"]):
                stream = io.StringIO()
                with redirect_stdout(stream):
                    rc = main()
                report = json.loads(stream.getvalue())
                self.assertEqual(rc, 2)
                self.assertEqual(report["operation"], "kommun_metrics_negative_aggregate")
                self.assertEqual(report["negative_aggregate_magnitude_band"], expected)
                self.assertEqual(report["aggregate_layers"], [])
                self.assertNotIn("PRIVATE_GEOMETRY", stream.getvalue())
        other = CoverageComputationError(
            "kommun_metrics_nonfinite", aggregate_magnitude_band="at_least_10000_m2",
        )
        self.assertIsNone(other.aggregate_magnitude_band)

    def test_independent_summation_verdict_is_sanitized(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts.lantmateriet_rike_ephemeral_audit import main
        for candidate, expected in (
            ("still_negative", "still_negative"),
            ("nonnegative", "nonnegative"),
            ("nonfinite", "nonfinite"),
            ("PRIVATE_GEOMETRY_AND_URL", None),
        ):
            with self.subTest(candidate=candidate), patch(
                "scripts.lantmateriet_rike_ephemeral_audit.audit",
                side_effect=CoverageComputationError(
                    "kommun_metrics_negative_aggregate",
                    aggregate_magnitude_band="under_1_m2",
                    independent_sum_verdict=candidate,
                ),
            ), patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                 patch("sys.argv", ["audit", "--confirm-authorized-download"]):
                stream = io.StringIO()
                with redirect_stdout(stream):
                    rc = main()
                report = json.loads(stream.getvalue())
                self.assertEqual(rc, 2)
                self.assertEqual(report["independent_sum_verdict"], expected)
                self.assertEqual(report["negative_aggregate_magnitude_band"], "under_1_m2")
                self.assertEqual(report["aggregate_layers"], [])
                self.assertNotIn("PRIVATE_GEOMETRY", stream.getvalue())
        other = CoverageComputationError(
            "kommun_metrics_nonfinite", independent_sum_verdict="still_negative",
        )
        self.assertIsNone(other.independent_sum_verdict)

    def test_direct_overlap_verdict_is_sanitized_and_never_approves(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts.lantmateriet_rike_ephemeral_audit import main
        for candidate, expected in (
            ("no_positive_area", "no_positive_area"),
            ("positive_under_1_m2", "positive_under_1_m2"),
            ("positive_at_least_1_m2", "positive_at_least_1_m2"),
            ("incomplete", "incomplete"),
            ("PRIVATE_GEOMETRY_AND_URL", None),
        ):
            with self.subTest(candidate=candidate), patch(
                "scripts.lantmateriet_rike_ephemeral_audit.audit",
                side_effect=CoverageComputationError(
                    "kommun_metrics_negative_aggregate",
                    aggregate_magnitude_band="under_1_m2",
                    independent_sum_verdict="still_negative",
                    direct_overlap_verdict=candidate,
                ),
            ), patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                 patch("sys.argv", ["audit", "--confirm-authorized-download"]):
                stream = io.StringIO()
                with redirect_stdout(stream):
                    rc = main()
                report = json.loads(stream.getvalue())
                self.assertEqual(rc, 2)
                self.assertEqual(report["status"], "failed_closed")
                self.assertEqual(report["direct_overlap_verdict"], expected)
                self.assertEqual(report["aggregate_layers"], [])
                self.assertNotIn("PRIVATE_GEOMETRY", stream.getvalue())
        other = CoverageComputationError(
            "kommun_metrics_nonfinite", direct_overlap_verdict="no_positive_area",
        )
        self.assertIsNone(other.direct_overlap_verdict)

    def test_cross_layer_difference_classification_is_sanitized(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts.lantmateriet_rike_ephemeral_audit import main
        for candidate, expected in (
            ("all_within_1_m2", "all_within_1_m2"),
            ("difference_over_1_m2", "difference_over_1_m2"),
            ("incomplete", "incomplete"),
            ("PRIVATE_COORDINATES", None),
        ):
            with self.subTest(candidate=candidate), patch(
                "scripts.lantmateriet_rike_ephemeral_audit.audit",
                side_effect=CoverageComputationError(
                    "kommun_metrics_negative_aggregate",
                    aggregate_magnitude_band="under_1_m2",
                    independent_sum_verdict="still_negative",
                    direct_overlap_verdict="no_positive_area",
                    cross_layer_difference_verdict=candidate,
                ),
            ), patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                 patch("sys.argv", ["audit", "--confirm-authorized-download"]):
                stream = io.StringIO()
                with redirect_stdout(stream):
                    rc = main()
                report = json.loads(stream.getvalue())
                self.assertEqual(rc, 2)
                self.assertEqual(report["status"], "failed_closed")
                self.assertEqual(report["cross_layer_difference_verdict"], expected)
                self.assertEqual(report["aggregate_layers"], [])
                self.assertNotIn("PRIVATE_COORDINATES", stream.getvalue())
        other = CoverageComputationError(
            "kommun_metrics_nonfinite", cross_layer_difference_verdict="all_within_1_m2",
        )
        self.assertIsNone(other.cross_layer_difference_verdict)

    def test_incomplete_overlay_reports_allowlisted_operation(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        with patch("scripts.lantmateriet_rike_ephemeral_audit.audit",
                   side_effect=CoverageComputationError("kommun_uncovered")), \
                patch("scripts.lantmateriet_rike_ephemeral_audit.make_requester"), \
                patch("sys.argv", ["audit", "--confirm-authorized-download"]):
            stream = io.StringIO()
            with redirect_stdout(stream):
                rc = main()
        self.assertEqual(rc, 2)
        report = json.loads(stream.getvalue())
        self.assertEqual(report["stage"], "coverage_qa")
        self.assertEqual(report["reason"], "coverage_computation_incomplete")
        self.assertEqual(report["operation"], "kommun_uncovered")
        self.assertEqual(report["aggregate_layers"], [])
        self.assertNotIn("PRIVATE_GEOMETRY_DETAIL", stream.getvalue())
