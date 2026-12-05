"""Synthetic tests for the read-only Lantmäteriet attribute audit."""
import sqlite3
import unittest

from scripts.audit_lantmateriet_attribute_semantics import audit_connection


LAYERS = (
    "registerenhetsomradesyta",
    "registerenhetsomradespunkt",
    "registerenhetsomradeslinje",
)
DDL = """
CREATE TABLE {layer} (
 fid INTEGER PRIMARY KEY,
 objektidentitet TEXT,
 registerenhetsreferens TEXT,
 objekttyp TEXT,
 etikett TEXT,
 kommunkod TEXT,
 kommunnamn TEXT,
 trakt TEXT,
 block TEXT,
 enhet INTEGER,
 omradesnummer INTEGER,
 samjelittera TEXT
)
"""


def make_db():
    connection = sqlite3.connect(":memory:")
    for layer in LAYERS:
        connection.execute(DDL.format(layer=layer))
    return connection


def insert(connection, layer, fid, identity, reference, object_type,
           label, tract="TEST", block="1", unit=1, area_number=1, samjelittera=None):
    connection.execute(
        f'INSERT INTO "{layer}" VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (fid, identity, reference, object_type, label, "2580", "LULEÅ",
         tract, block, unit, area_number, samjelittera),
    )


class AttributeSemanticsAuditTests(unittest.TestCase):
    def test_same_reference_different_types_are_reported_not_merged(self):
        db = make_db()
        insert(db, LAYERS[0], 1, "poly-1", "ref-1", "fastighetsområde", "1:1")
        insert(db, LAYERS[0], 2, "poly-2", "ref-1", "samfällighetsområde", "S:2")
        insert(db, LAYERS[1], 3, "point-1", "ref-1", "fastighetsområde", "(1:1)")

        report = audit_connection(db)
        area = report["layers"][LAYERS[0]]
        self.assertEqual(area["feature_count"], 2)
        self.assertEqual(area["distinct_objectidentities"], 2)
        self.assertEqual(
            area["registerenhetsreferens"]["groups_with_multiple_object_types"], 1
        )
        self.assertEqual(
            report["cross_layer"]["registerenhetsreferenser_present_in_multiple_layers"], 1
        )
        self.assertEqual(
            report["cross_layer"]["shared_reference_examples"][0]["feature_count"], 3
        )
        self.assertFalse(report["features_merged_or_deduplicated"])
        db.close()

    def test_exact_label_and_structured_components_are_kept_separate(self):
        db = make_db()
        insert(db, LAYERS[0], 1, "a", "ref-a", "fastighetsområde", "(1:1)")
        insert(db, LAYERS[0], 2, "b", "ref-a", "fastighetsområde", "1:1",
               tract="ANNAN", block="2", unit=8, area_number=2)

        report = audit_connection(db)
        group = report["layers"][LAYERS[0]]["registerenhetsreferens"]
        self.assertEqual(group["groups_with_multiple_exact_labels"], 1)
        self.assertEqual(group["groups_with_multiple_component_signatures"], 1)
        self.assertIn("(1:1)", group["multiple_label_examples"][0]["labels_exact"])
        self.assertIn("1:1", group["multiple_label_examples"][0]["labels_exact"])
        self.assertFalse(report["labels_parsed_or_normalized"])
        db.close()

    def test_null_reference_is_counted_but_not_grouped(self):
        db = make_db()
        insert(db, LAYERS[0], 1, "a", None, "outrett fastighetsområde", None)

        report = audit_connection(db)
        self.assertEqual(
            report["layers"][LAYERS[0]]["null_or_empty_counts"]["registerenhetsreferens"], 1
        )
        self.assertEqual(
            report["layers"][LAYERS[0]]["registerenhetsreferens"]["distinct_non_null"], 0
        )
        db.close()

    def test_duplicate_identity_is_reported_within_layer(self):
        db = make_db()
        insert(db, LAYERS[0], 1, "same", "ref-a", "fastighetsområde", "1:1")
        insert(db, LAYERS[0], 2, "same", "ref-b", "fastighetsområde", "1:2")

        report = audit_connection(db)
        self.assertEqual(report["layers"][LAYERS[0]]["duplicate_objectidentity_groups"], 1)
        self.assertEqual(
            report["layers"][LAYERS[0]]["duplicate_objectidentity_examples"][0]["fids"],
            [1, 2],
        )
        db.close()



    def test_samjelittera_is_preserved_as_a_separate_area_component(self):
        db = make_db()
        insert(db, LAYERS[0], 1, "a", "ref-a", "fastighetsområde",
               "20:7 A>1", tract="PERSÖN", block="20", unit=7,
               area_number=1, samjelittera="A")
        insert(db, LAYERS[0], 2, "b", "ref-a", "fastighetsområde",
               "20:7 B>5", tract="PERSÖN", block="20", unit=7,
               area_number=5, samjelittera="B")

        report = audit_connection(db)
        layer = report["layers"][LAYERS[0]]
        self.assertEqual(layer["null_or_empty_counts"]["samjelittera"], 0)
        self.assertEqual(layer["samjelittera_values"], [
            {"value_exact": "A", "count": 1},
            {"value_exact": "B", "count": 1},
        ])
        self.assertEqual(
            layer["registerenhetsreferens"]["groups_with_multiple_component_signatures"], 1
        )
        db.close()

if __name__ == "__main__":
    unittest.main()
