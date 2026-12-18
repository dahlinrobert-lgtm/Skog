import unittest
from scripts import sentinel_reference_scb_gml_schema_contract as contract


def fixture(year):
    return {"fixture_only": True, "year": year, "root": "FeatureCollection",
            "checks": dict.fromkeys(contract.CHECKS, True), "forbidden_events": (),
            "features": tuple({"municipality_code": code, "crs": "EPSG:3006",
                               "geometry_kind": "MultiPolygon"} for code in ("2580", "2582"))}


class GmlObservationContractTests(unittest.TestCase):
    def review(self, doc):
        return contract.review_fixture((doc, fixture(2025)))

    def reject(self, doc):
        with self.assertRaises(contract.Blocked):
            self.review(doc)

    def test_synthetic_success_never_accepts_reference(self):
        result = self.review(fixture(2022))
        self.assertEqual(result["synthetic_feature_counts"], {2022: 2, 2025: 2})
        self.assertEqual(result["network_requests"], 0)
        for key, value in result.items():
            if key.endswith(("verified", "authorized")) or key in (
                "xml_parsed", "accepted_reference", "customer_publication"
            ):
                self.assertIs(value, False)

    def test_real_input_rejected(self):
        self.reject(dict(fixture(2022), fixture_only=False))

    def test_year_duplicate_and_out_of_scope(self):
        for year in (2021, 2025, "2022", True):
            with self.subTest(year=year):
                self.reject(fixture(year))

    def test_wrong_document_count(self):
        with self.assertRaises(contract.Blocked):
            contract.review_fixture((fixture(2022),))

    def test_unknown_root(self):
        self.reject(dict(fixture(2022), root="Unknown"))

    def test_forbidden_and_unknown_parser_events(self):
        for event in (*contract.FORBIDDEN, "unexpected"):
            with self.subTest(event=event):
                self.reject(dict(fixture(2022), forbidden_events=(event,)))

    def test_missing_failed_or_nonboolean_checks(self):
        for key in contract.CHECKS:
            for value in (False, 1, None):
                doc = fixture(2022)
                doc["checks"][key] = value
                self.reject(doc)
            doc = fixture(2022)
            del doc["checks"][key]
            self.reject(doc)

    def test_duplicate_or_missing_municipality(self):
        doc = fixture(2022)
        self.reject(dict(doc, features=doc["features"][:1]))
        self.reject(dict(doc, features=(doc["features"][0],) * 2))

    def test_malformed_codes(self):
        for code in (2580, "258", "２５８０", "25a0"):
            doc = fixture(2022)
            doc["features"][0]["municipality_code"] = code
            self.reject(doc)

    def test_crs_and_geometry_rejected(self):
        for key, value in (("crs", "EPSG:4326"), ("geometry_kind", "LineString")):
            doc = fixture(2022)
            doc["features"][0][key] = value
            self.reject(doc)

    def test_feature_budget(self):
        self.reject(dict(fixture(2022), features=({},) * (contract.MAX_FEATURES + 1)))

    def test_unexpected_payload_field(self):
        self.reject(dict(fixture(2022), raw_xml="dummy"))
        doc = fixture(2022)
        doc["features"][0]["geometry"] = "dummy"
        self.reject(doc)
