"""N11 and deliberate earliest-gate diagnosis regressions; no external I/O."""
import copy
from dataclasses import asdict
import json
import unittest

from scripts import source_acquisition_snapshot_manifest_source_identity as m
from scripts import source_acquisition_snapshot_manifest_g0 as g0
from scripts import source_acquisition_snapshot_manifest_g1 as g1
from scripts import source_acquisition_snapshot_manifest_g2 as g2
from scripts import source_acquisition_snapshot_manifest_g3 as g3
from test_source_acquisition_snapshot_manifest_g0 import fixture
from test_source_acquisition_snapshot_manifest_g1 import specimen, bind, digest, wire
from test_source_acquisition_snapshot_manifest_g2 import setup, pack
from test_source_acquisition_snapshot_manifest_g3 import model, assemble, mutate


def packets(count=2, isl=False):
    f = model(count)
    if isl:
        f[0]["package_claims"][0]["name"] = "fixture-isl"
        f[4][0][0]["package_identity"]["name"] = "fixture-isl"
    prev = assemble(f)
    claim = json.loads(prev[0])
    identity = {k: claim["snapshot"][k] for k in (
        "snapshot_id","channel","repository","architecture","immutable_identity_kind","immutable_identity_value")}
    entries = [{k:p[k] for k in ("entry_id","name","epoch","upstream_version","pkgrel","architecture",
                                 "source_identity")} for p in claim["package_claims"]]
    prec = prev[:4]+(prev[5],)+tuple(b for pair in prev[4] for b in pair)+prev[6:8]
    recipe = dict(schema="fixture-git-recipe-not-real-v1",fixture_scope="synthetic_only.invalid",
                  identity=copy.deepcopy(identity),entries=copy.deepcopy(entries))
    catalog = dict(schema="fixture-catalog-identity-v1",fixture_scope="synthetic_only.invalid",
                   identity=identity,predecessor_sha256=[digest(b) for b in prec],
                   recipe_source_ref=dict(kind="fixture-recipe-content-sha256",value=digest(wire(recipe))),
                   entries=entries)
    return prev,catalog,recipe


def rebound(prev, catalog, recipe):
    rb=wire(recipe)
    catalog["recipe_source_ref"]["value"]=digest(rb)
    return (*prev,wire(catalog),rb)


class SourceIdentityTests(unittest.TestCase):
    def assert_result(self, result, reason, positive=False):
        self.assertEqual(result.classification,"SYNTHETIC_IDENTITY_PASS" if positive else "REJECTED")
        self.assertEqual(result.reason,reason)
        self.assertEqual(result.decision,"HOLD")
        for k,v in asdict(result).items():
            if k not in ("classification","decision","reason"):
                self.assertIs(v,False,k)

    def test_exact_single_and_multiple_packages_no_actual_provenance(self):
        for count in (1,2):
            self.assert_result(m.inspect_source_identity(*rebound(*packets(count))),
                               "FIXTURE_CATALOG_RECIPE_IDENTITY_ONLY",True)

    def test_n11_isl_catalog_recipe_version_mismatch_even_rebound(self):
        prev,catalog,recipe=packets(1,isl=True)
        recipe["entries"][0]["upstream_version"]="2.0"
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_catalog_and_recipe_agree_but_index_version_differs(self):
        prev,catalog,recipe=packets()
        catalog["entries"][0]["upstream_version"]=recipe["entries"][0]["upstream_version"]="2.0"
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_source_name_epoch_pkgrel_and_architecture_mismatch(self):
        for k,v in (("source_identity","fixture-other-source"),("name","fixture-other"),("epoch",1),
                    ("pkgrel","2"),("architecture","fixture-other"),("entry_id","fixture-other")):
            prev,catalog,recipe=packets()
            recipe["entries"][0][k]=v
            self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_bool_epoch_denied_not_equal(self):
        prev,catalog,recipe=packets()
        recipe["entries"][0]["epoch"]=False
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_exact_immutable_recipe_bytes_not_semantic_only(self):
        prev,catalog,recipe=packets()
        self.assert_result(m.inspect_source_identity(*prev,wire(catalog),wire(recipe)+b" "),
                           "HOLD_IDENTITY")

    def test_wrong_reference_kind_or_hash(self):
        for k,v in (("kind","fixture-floating-ref"),("value","0"*64)):
            prev,catalog,recipe=packets()
            catalog["recipe_source_ref"][k]=v
            self.assert_result(m.inspect_source_identity(*prev,wire(catalog),wire(recipe)),"HOLD_IDENTITY")

    def test_mixed_snapshot_and_predecessor_digest(self):
        prev,catalog,recipe=packets()
        recipe["identity"]["immutable_identity_value"]="fixture-other"
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")
        prev,catalog,recipe=packets()
        catalog["predecessor_sha256"].pop()
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_missing_extra_reordered_or_duplicate_recipe_entries(self):
        for change in (lambda rows:rows.pop(), lambda rows:rows.append(copy.deepcopy(rows[0])),
                       lambda rows:rows.reverse(), lambda rows:rows.__setitem__(1,rows[0])):
            prev,catalog,recipe=packets()
            change(recipe["entries"])
            self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_g3_predecessor_required(self):
        prev,catalog,recipe=packets()
        a=list(prev)
        a[6]+=b" "
        self.assert_result(m.inspect_source_identity(*rebound(a,catalog,recipe)),"HOLD_EVIDENCE")

    def test_real_scope_and_authority_injection(self):
        prev,catalog,recipe=packets()
        recipe["fixture_scope"]="actual.example"
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_SCOPE")
        prev,catalog,recipe=packets()
        catalog["authenticated_provenance"]=True
        self.assert_result(m.inspect_source_identity(*rebound(prev,catalog,recipe)),"HOLD_IDENTITY")

    def test_strict_json_types_and_aggregate_caps(self):
        prev,catalog,recipe=packets()
        for value,reason in ((b'{"x":1,"x":2}',"HOLD_SCHEMA"),(None,"HOLD_SCHEMA"),
                             (b" "*65537,"HOLD_LIMIT"),(b"["*13+b"0"+b"]"*13,"HOLD_LIMIT")):
            self.assert_result(m.inspect_source_identity(*prev,wire(catalog),value),reason)

    def test_n03_rebound_repository_channel_architecture_earliest_index(self):
        for key in ("repository","channel","architecture"):
            p,i,s,w=specimen()
            i["identity"][key]="fixture-other"
            self.assert_result(g1.inspect_index(*bind(p,i,s,w)),"HOLD_INDEX")

    def test_n04_missing_index_bytes_and_wrong_subject(self):
        p,i,s,w=bind(*specimen())
        self.assert_result(g1.inspect_index(p,b"",s,w),"HOLD_SCHEMA")
        p,i,s,w=specimen()
        s["subject_object_id"]="fixture-archive"
        self.assert_result(g1.inspect_index(*bind(p,i,s,w)),"HOLD_TRUST")

    def test_n06_absent_membership_and_missing_archive_pair(self):
        p,i,s,w,pairs=setup()
        a=list(pack(p,i,s,w,pairs))
        # Remove index membership and rebind exact index/signature bytes.
        p,i,s,w=specimen()
        i["entries"]=[]
        self.assert_result(g1.inspect_index(*bind(p,i,s,w)),"HOLD_INDEX")
        a[4]=()
        self.assert_result(g2.inspect_packages(*a),"HOLD_LIMIT")

    def test_n17_literal_external_identity_and_policy_attempts(self):
        p=fixture()
        p["fixture_scope"]="actual.example"
        self.assert_result(g0.inspect_claims(wire(p)),"HOLD_SCOPE")
        p=fixture()
        p["package_claims"][0]["source_identity"]="https://example.invalid/fixture"
        self.assert_result(g0.inspect_claims(wire(p)),"HOLD_SCHEMA")
        p=fixture()
        p["policy"]={"profile":"actual"}
        self.assert_result(g0.inspect_claims(wire(p)),"HOLD_AUTHORITY")

    def test_n19_complete_graph_actual_flag_attempt_denied(self):
        a=assemble(model())
        self.assert_result(g3.inspect_graph(*mutate(a,change_witness=lambda w:w.update(
            actual_graph_resolved=True))),"HOLD_EVIDENCE")
