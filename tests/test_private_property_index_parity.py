"""Offline comparison of an index candidate set and the existing exact resolver."""
import sqlite3
import unittest

from scripts.private_property_search_index import build_index, search
from scripts.resolve_lantmateriet_property import LAYERS, resolve_connection
from tests.test_resolve_lantmateriet_property import make_connection, add

SHA = "0"*64
KEY = {"kommunkod":"2580","trakt":"TEST","block":"1","enhet":7}

def index_rows(resolver):
    result=[]
    seen=set()
    for candidate in resolver["candidates"]:
        for representation in candidate["representations"]:
            source=representation["source"]
            identity=(source["package_municipality_code"],source["archive_sha256"],
                      source["layer"],source["fid"])
            if identity in seen:
                raise ValueError("duplicate source identity")
            seen.add(identity)
            result.append({"synthetic":True,"kommunkod":representation["kommunkod"],
                           "trakt":representation["trakt"],"block":representation["block"],
                           "enhet":representation["enhet"],
                           "registerenhetsreferens":"SYNTHETIC-"+candidate["registerenhetsreferens"],
                           "source":{**source,"archive_sha256":SHA}})
    return result

class ParityTests(unittest.TestCase):
    def setUp(self):
        self.db=make_connection()
        self.addCleanup(self.db.close)
    def inspect(self):
        resolved=resolve_connection(self.db,KEY,"2580","A"*64)
        indexed=build_index(index_rows(resolved))
        self.addCleanup(indexed.close)
        return resolved,search(indexed,KEY)
    def test_exact_three_layer_feature_parity(self):
        for i,layer in enumerate(LAYERS,1):
            add(self.db,layer,i,f"id-{i}","ref-1","fastighetsområde",f"label-{i}")
        resolved,index=self.inspect()
        self.assertEqual(resolved["status"],"resolved")
        self.assertEqual(index["status"],"candidate")
        self.assertEqual(len(index["matches"]),3)
        self.assertEqual({(r["layer"],r["fid"]) for r in index["matches"]},
                         {(r["source"]["layer"],r["source"]["fid"])
                          for r in resolved["candidates"][0]["representations"]})
        self.assertFalse(index["customer_publication"])
    def test_multiple_refs_remain_ambiguous(self):
        add(self.db,LAYERS[0],1,"a","ref-a","fastighetsområde","1:7")
        add(self.db,LAYERS[0],2,"b","ref-b","fastighetsområde","1:7")
        resolved,index=self.inspect()
        self.assertEqual(resolved["status"],"ambiguous")
        self.assertEqual(index["status"],"ambiguous")
        self.assertEqual({x["reference"] for x in index["matches"]},
                         {"SYNTHETIC-ref-a","SYNTHETIC-ref-b"})
    def test_other_signature_is_preserved_but_not_false_match(self):
        add(self.db,LAYERS[0],1,"a","ref-a","fastighetsområde","1:7")
        add(self.db,LAYERS[0],2,"b","ref-a","fastighetsområde","1:8",unit=8)
        resolved,index=self.inspect()
        self.assertEqual(resolved["status"],"ambiguous")
        # Index matches the search key only, while resolver returns all
        # representations for the reference. This MUST NOT be called parity.
        self.assertEqual(index["status"],"candidate")
        self.assertEqual(len(index["matches"]),1)
        self.assertEqual(len(resolved["candidates"][0]["representations"]),2)
    def test_missing_reference_is_not_a_valid_index_candidate(self):
        add(self.db,LAYERS[0],1,"a",None,"outrett fastighetsområde","1:7")
        resolved=resolve_connection(self.db,KEY,"2580","A"*64)
        self.assertEqual(resolved["status"],"missing_reference")
        indexed=build_index([])
        self.addCleanup(indexed.close)
        self.assertEqual(search(indexed,KEY)["status"],"no_match_in_fixture")
        # The unresolved source feature cannot be silently transformed into not_found.
        self.assertEqual(len(resolved["unresolved_matching_features"]),1)
    def test_normalization_is_not_resolver_equivalence(self):
        add(self.db,LAYERS[0],1,"a","ref-a","fastighetsområde","1:7",tract="test")
        exact=resolve_connection(self.db,KEY,"2580","A"*64)
        self.assertEqual(exact["status"],"not_found")
        exact_lower=resolve_connection(self.db,{**KEY,"trakt":"test"},"2580","A"*64)
        indexed=build_index(index_rows(exact_lower))
        self.addCleanup(indexed.close)
        self.assertEqual(search(indexed,KEY)["status"],"candidate")
    def test_incomplete_scope_must_be_external_gate(self):
        add(self.db,LAYERS[0],1,"a","ref-a","fastighetsområde","1:7")
        _,indexed=self.inspect()
        self.assertFalse(indexed["national_coverage"])
        # A candidate or empty result says nothing about unindexed municipalities.
        self.assertNotIn("scope_complete",indexed)
    def test_cross_package_representation_requires_expansion(self):
        add(self.db,LAYERS[0],1,"a","ref-a","fastighetsområde","1:7")
        r=resolve_connection(self.db,KEY,"2580","A"*64)
        rows=index_rows(r)
        # Another municipality may contain a representation of the same
        # registerenhet. It is not discoverable from index query scoped to 2580.
        other={**rows[0],"kommunkod":"2582",
               "source":{**rows[0]["source"],"package_municipality_code":"2582"}}
        indexed=build_index(rows+[other])
        self.addCleanup(indexed.close)
        self.assertEqual(len(search(indexed,KEY)["matches"]),1)
        self.assertEqual(len(search(indexed,{**KEY,"kommunkod":"2582"})["matches"]),1)
    def test_duplicate_provenance_rejected(self):
        add(self.db,LAYERS[0],1,"a","ref-a","fastighetsområde","1:7")
        rows=index_rows(resolve_connection(self.db,KEY,"2580","A"*64))
        with self.assertRaises(sqlite3.IntegrityError):
            build_index(rows+rows)
