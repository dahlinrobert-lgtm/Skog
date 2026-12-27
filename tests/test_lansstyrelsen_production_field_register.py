"""Documentary contract tests only; no real source/payload access."""
import copy
import unittest

from scripts import lansstyrelsen_production_field_register as register


class ProductionFieldRegisterTests(unittest.TestCase):
    def setUp(self):
        self.raw = register.REGISTER.read_bytes()
        self.body = register.decode(self.raw)

    def rejected(self, edit):
        changed = copy.deepcopy(self.body)
        edit(changed)
        with self.assertRaises((ValueError, TypeError)):
            register._validate(changed)

    def test_exact_register_counts_and_no_authority(self):
        report = register.report()
        self.assertEqual(report["decision"], "HOLD")
        self.assertEqual(report["products"]["diary"]["fields"], 51)
        self.assertEqual(report["products"]["life2taiga"]["fields"], 22)
        self.assertEqual(sum(v["actual_population_unknown"] for v in report["products"].values()), 73)
        self.assertEqual(sum(v["unresolved_gates"] for v in report["products"].values()), 24)
        self.assertTrue(all(v is False for k, v in report.items() if k.endswith("_allowed")))

    def test_pin_and_bounds(self):
        for value in (b"", self.raw + b"\n", b"a" * (register.MAX_BYTES + 1), self.raw.decode()):
            with self.subTest(value_type=type(value)):
                with self.assertRaises(ValueError):
                    register.decode(value)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            register._pairs([("scope", "documentary_only"), ("scope", "release")])

    def test_no_scope_upgrade(self):
        self.rejected(lambda b: b.update(scope="production"))
        self.rejected(lambda b: b["products"]["diary"].update(decision="PASS"))

    def test_current_missing_not_zero_or_pass(self):
        self.rejected(lambda b: b["products"]["life2taiga"].update(current_coverage=0))
        self.rejected(lambda b: b["products"]["diary"].update(freshness_limit=86400))
        self.rejected(lambda b: b["views"]["life_archive"]["fields"][0].update(current_population="complete"))

    def test_wrong_kind_or_cross_source_evidence(self):
        self.rejected(lambda b: b["evidence"]["life_history"].update(kind="collector_code"))
        self.rejected(lambda b: b["products"]["life2taiga"].update(rights_evidence="diary_rights"))
        self.rejected(lambda b: b["products"]["diary"]["gates"][0]["evidence"].append("life_rights"))
        self.rejected(lambda b: b["products"]["diary"]["gates"][0].update(evidence=["p1a"]))

    def test_historical_counts_are_not_current(self):
        self.rejected(lambda b: b["products"]["diary"]["history"].update(kind="current_inventory"))
        self.rejected(lambda b: b["products"]["diary"]["history"].update(file_entries=61))
        self.rejected(lambda b: b["products"]["life2taiga"]["history"].update(utc_gap_dates=[]))

    def test_no_gate_omission_or_grant(self):
        self.rejected(lambda b: b["products"]["diary"]["gates"].pop())
        self.rejected(lambda b: b["products"]["life2taiga"]["gates"][0].update(current="PASS"))
        self.rejected(lambda b: b["products"]["diary"]["gates"][1].update(id="authority"))

    def test_duplicate_field_and_view_mismatch(self):
        self.rejected(lambda b: b["views"]["diary_state"]["fields"][1].update(path="diary_number"))
        self.rejected(lambda b: b["views"]["life_geojson"].update(product="diary"))

    def test_no_pii_display_or_detail_upgrade(self):
        def expose(b):
            field = next(x for x in b["views"]["diary_state"]["fields"] if "Avsändare" in x["path"])
            field["display_lane"] = "derived_candidate"
        self.rejected(expose)
        self.rejected(lambda b: b["views"]["diary_detail"]["fields"][0].update(display_lane="derived_candidate"))
        self.rejected(lambda b: b["products"]["diary"]["proposed_customer_fields"].append("raw_title"))

    def test_implications_separated(self):
        arcgis = self.body["views"]["life_archive"]["fields"]
        geojson = self.body["views"]["life_geojson"]["fields"]
        self.assertEqual(next(x for x in arcgis if x["path"] == "features[].geometry")["expected_type"],
                         "arcgis_polygon")
        self.assertEqual(next(x for x in geojson if x["path"] == "features[].geometry")["expected_type"],
                         "geojson_polygon")
        self.assertNotIn("approved_derived_polygon", self.body["products"]["diary"]["proposed_customer_fields"])
        self.assertEqual(self.body["products"]["diary"]["current_freshness"], "unknown")

    def test_bool_schema_is_not_integer(self):
        self.rejected(lambda b: b.update(schema=True))


if __name__ == "__main__":
    unittest.main()
