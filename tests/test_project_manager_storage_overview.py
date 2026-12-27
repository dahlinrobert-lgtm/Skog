import json
from pathlib import Path
import unittest

from scripts import project_manager_storage_overview as v
from scripts import skogssikt_documented_storage_register as base

DOCS = Path(__file__).resolve().parents[1] / "docs"
INPUTS = tuple((DOCS / name).read_bytes() for name in (
    "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_REGISTER_V1.json",
    "SKOGSSIKT_GD9_4_DOCUMENTED_STORAGE_EXTENSION_V1.json",
    "SKOGSSIKT_GD9_5_RECOVERY_PRIORITY_V1.json",
    "SKOGSSIKT_GD9_5_RECOVERY_GATES_V1.json",
))
EXPECTED = {"national-harvest", "scb-municipality", "lm-property",
            "lm-municipality-county-country", "life2taiga", "lansstyrelsen-diary",
            "samrad", "nvr", "algdata", "satmosaik", "sentinel-laser",
            "ai-workspace-synthetic", "completed-harvest", "trafikverket-miljowebb",
            "trafikverket-nvdb-wildlife-frequency", "trafikverket-nvdb-lastkajen",
            "lm-ortnamn", "rovbase-four-species", "viltdata-kill-statistics",
            "skogsstyrelsen-burned-areas", "police-events-raw-archive"}


class StorageOverview(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        self.assertIs(result["owner_approval"], False)
        self.assertIs(result["operation_allowed"], False)
        self.assertIs(result["current_inventory_verified"], False)
        self.assertEqual(result["customer_readiness"], "unknown")
        self.assertTrue(all(result[k] is False for k in base.AUTHORITY))

    def test_summary_oracle(self):
        r = v.project_storage_overview(*INPUTS)
        self.assert_hold(r)
        self.assertEqual(r["classification"], "documentary_pm_storage_overview")
        self.assertEqual(r["coverage"], "partial")
        self.assertEqual(r["summary"], {
            "documented_aliases": 21, "source_analysis_aliases": 20,
            "synthetic_aliases": 1, "supplemental_scopes": 1,
            "historical_scoped_restore_aliases": 3, "current_unknown_aliases": 21,
            "proposed_priority_counts": {"P1": 10, "P2": 7, "HOLD": 3, "TEST_ONLY": 1},
            "routes": 6, "requirements_per_route": 16,
            "unresolved_gate_requirements": 96, "unknown_gate_requirements": 90,
            "not_granted_owner_dispositions": 6, "verified_current_gate_passes": 0,
        })

    def test_alias_exactness_and_supplement(self):
        r = v.project_storage_overview(*INPUTS)
        rows = {x["alias"]: x for x in r["datasets"]}
        self.assertEqual(set(rows), EXPECTED)
        self.assertEqual(len(r["datasets"]), 21)
        nvr = rows["nvr"]["documentary_scopes"]
        self.assertEqual([(x["register"], x["kind"]) for x in nvr],
                         [("base", "source"), ("extension", "supplement")])
        self.assertIn("onedrive_documented_archive", nvr[0]["documented_custody_roles"])
        self.assertIn("usb_historical_backup", nvr[1]["documented_custody_roles"])
        self.assertEqual(sum(len(x["documentary_scopes"]) for x in rows.values()), 22)

    def test_lossless_scoped_projection(self):
        r = v.project_storage_overview(*INPUTS)
        for origin, raw in zip(("base", "extension"), INPUTS[:2]):
            for source in json.loads(raw)["rows"]:
                row = next(x for x in r["datasets"] if x["alias"] == source["alias"])
                projected = next(x for x in row["documentary_scopes"] if x["register"] == origin)
                for key, original in (("documented_custody_roles","custody"),
                                      ("historical_observations","observations"),
                                      ("historical_scoped_metrics","metrics")):
                    self.assertEqual(projected[key], source[original])
        self.assertNotIn("total_bytes", r["summary"])

    def test_proposed_not_actual(self):
        r = v.project_storage_overview(*INPUTS)
        for row, original in zip(r["datasets"], json.loads(INPUTS[2])["rows"]):
            self.assertEqual(row["alias"], original["alias"])
            self.assertEqual(row["proposed_priority"], original["priority"])
            self.assertEqual(row["proposed_rpo_hours"], original["proposed_rpo_hours"])
            self.assertEqual(row["proposed_rto_hours"], original["proposed_rto_hours"])
            for key in ("actual_rpo", "actual_rto", "current_availability", "current_freshness",
                        "absence", "independent_backup", "customer_readiness"):
                self.assertEqual(row[key], "unknown")
            self.assertEqual(row["decision"], "HOLD")
            self.assertIs(row["operation_allowed"], False)

    def test_historical_scope_never_current_backup(self):
        rows = v.project_storage_overview(*INPUTS)["datasets"]
        self.assertEqual({x["alias"]: x["historical_restore_scope"] for x in rows
                          if x["historical_restore_scope"] is not None},
                         {"national-harvest": "git_five_snapshots",
                          "nvr": "usb_20261113_restore",
                          "police-events-raw-archive": "azure_restore_20261111"})

    def test_route_boundaries(self):
        r = v.project_storage_overview(*INPUTS)
        self.assertEqual([x["route"] for x in r["routes"]],
                         ["private_pc", "onedrive", "google_drive", "azure", "github", "cross_environment"])
        self.assertEqual(r["routes"][2]["scope"], "synthetic_workspace_only")
        self.assertEqual(r["routes"][5]["scope"], "possible_future_route_not_selected")
        for row in r["routes"]:
            self.assertEqual((row["unknown_count"], row["not_granted_count"]), (15, 1))
            self.assertEqual(row["decision"], "HOLD")
            self.assertIs(row["operation_allowed"], False)

    def test_each_bad_input_suppresses_entire_view(self):
        for index, exact in enumerate(INPUTS):
            for bad in (None, b"", bytearray(exact), exact+b"\n", b'{"a":1,"a":2}',
                        b"private-secret", b" "*16385):
                inputs = list(INPUTS)
                inputs[index] = bad
                r = v.project_storage_overview(*inputs)
                self.assert_hold(r)
                self.assertEqual(r["classification"], "unavailable")
                self.assertIsNone(r["summary"])
                self.assertIsNone(r["source_pins"])
                self.assertEqual((r["datasets"], r["routes"]), ([], []))
                self.assertNotIn("private-secret", repr(r))

    def test_deterministic_fresh_projection(self):
        r1 = v.project_storage_overview(*INPUTS)
        r2 = v.project_storage_overview(*INPUTS)
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))
        r1["datasets"][0]["documentary_scopes"][0]["documented_custody_roles"].clear()
        r1["routes"][0]["historical_evidence"].clear()
        self.assertEqual(r2, v.project_storage_overview(*INPUTS))

    def test_no_physical_or_operational_fields(self):
        r = v.project_storage_overview(*INPUTS)
        def walk(x):
            if isinstance(x, dict):
                self.assertFalse(set(x) & {"path", "file_id", "credentials", "token",
                                           "live_url", "restore_action", "migration_action"})
                for value in x.values():
                    walk(value)
            elif isinstance(x, list):
                for value in x:
                    walk(value)
        walk(r)
