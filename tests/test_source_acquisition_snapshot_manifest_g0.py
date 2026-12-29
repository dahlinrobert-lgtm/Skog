"""Offline G0 regression; no actual signature, resolver or I/O under test."""
import copy
from dataclasses import asdict
import json
from pathlib import Path
import unittest

from scripts import source_acquisition_snapshot_manifest_g0 as m

def fixture():
    digest = "a" * 64
    fp = "b" * 40
    sid = "fixture-snapshot"
    objects = [
        dict(object_id="fixture-index", snapshot_id=sid, object_role="index",
             exact_name="fixture-index.db", claimed_size_bytes=100,
             claimed_sha256=digest, signature_object_id="fixture-sig"),
        dict(object_id="fixture-archive", snapshot_id=sid, object_role="archive",
             exact_name="fixture-package.tar", claimed_size_bytes=200,
             claimed_sha256=digest, signature_object_id="fixture-sig"),
        dict(object_id="fixture-sig", snapshot_id=sid, object_role="signature",
             exact_name="fixture-signature.sig", claimed_size_bytes=20,
             claimed_sha256=digest, signature_object_id=None),
    ]
    dependency = dict(edge_id="fixture-edge", from_entry_id="fixture-entry",
                      raw_spec="fixture-library=1.0", dependency_kind="runtime",
                      target_name="fixture-library", relation="=", version_constraint="1.0")
    package = dict(entry_id="fixture-entry", snapshot_id=sid, index_object_id="fixture-index",
                   name="fixture-package", epoch=0, upstream_version="1.0", pkgrel="1",
                   architecture="fixture-x86_64", archive_object_id="fixture-archive",
                   claimed_sha256=digest, signature_object_id="fixture-sig",
                   source_identity="fixture-source", provides=[], conflicts=[], replaces=[],
                   dependency_specs=[dependency])
    return dict(schema_version=m.SCHEMA, fixture_scope=m.SCOPE,
                snapshot=dict(snapshot_id=sid, channel="fixture-channel", repository="fixture-repo",
                              architecture="fixture-x86_64", immutable_identity_kind="fixture-opaque-id",
                              immutable_identity_value="fixture-revision", observed_at_utc_epoch=100,
                              object_roster=objects),
                trust_claims=[dict(trust_policy_id="fixture-policy", signer_full_fingerprint=fp,
                                   anchor_reference="fixture-anchor", valid_from_utc_epoch=1,
                                   valid_until_utc_epoch=200, revocation_status="unknown")],
                index_claims=[dict(index_object_id="fixture-index", snapshot_id=sid,
                                   claimed_sha256=digest, signature_object_id="fixture-sig",
                                   signer_full_fingerprint=fp, entry_ids=["fixture-entry"])],
                package_claims=[package], dependency_edges=[], roots=["fixture-entry"],
                policy={"profile": "claims_only"}, witness_observations=[],
                transport_plan={k: None for k in m.FIELDS["transport_plan"]})

def wire(p):
    return json.dumps(p, ensure_ascii=True, separators=(",", ":")).encode("ascii")

class G0Tests(unittest.TestCase):
    def assert_hold(self, result, reason=None, positive=False):
        self.assertEqual(result.decision, "HOLD")
        self.assertEqual(result.classification, "SYNTHETIC_G0_PASS" if positive else "REJECTED")
        if reason is not None:
            self.assertEqual(result.reason, reason)
        for k, v in asdict(result).items():
            if k not in ("classification", "reason", "decision"):
                self.assertIs(v, False, k)

    def test_valid_claims_not_closure(self):
        self.assert_hold(m.inspect_claims(wire(fixture())), "CLAIMED_METADATA_ONLY", True)

    def test_empty_graph_and_unverified_references_not_resolution(self):
        p = fixture()
        p["roots"] = ["fixture-missing"]
        self.assert_hold(m.inspect_claims(wire(p)), positive=True)

    def test_v1_roster_and_limits_pinned(self):
        contract = json.loads((Path(__file__).resolve().parents[1] / "docs" /
            "SKOGSSIKT_GD9_6E6F2B4A1G2B4B4A_SNAPSHOT_MANIFEST_CONTRACT_V1.json").read_text())
        self.assertEqual(m.FIELDS, contract["field_roster"])
        l = contract["synthetic_validator_design_limits"]
        self.assertEqual((m.MAX_BYTES, m.MAX_DEPTH, m.MAX_RECORDS, m.MAX_PACKAGES, m.MAX_EDGES, m.MAX_STRING),
                         tuple(l[k] for k in ("packet_bytes","max_depth","max_records","max_packages",
                                             "max_edges","max_string_utf8_bytes")))

    def test_raw_type_and_invalid_utf8(self):
        for value in (None, {}, "{}", bytearray(b"{}"), b"\xff", b"\xef\xbb\xbf{}"):
            with self.subTest(value=value):
                self.assert_hold(m.inspect_claims(value), "HOLD_SCHEMA")

    def test_duplicate_keys_at_multiple_depths(self):
        for data in (b'{"x":1,"x":2}', b'{"a":{"x":1,"x":2}}', b'{"x":1,"\\u0078":2}'):
            with self.subTest(data=data):
                self.assert_hold(m.inspect_claims(data), "HOLD_SCHEMA")

    def test_malformed_noninteger_and_trailing(self):
        for data in (b'{', b'{}{}', b'NaN', b'Infinity', b'1.2', b'1e1', b'[]', b'null'):
            with self.subTest(data=data):
                self.assert_hold(m.inspect_claims(data), "HOLD_SCHEMA")

    def test_escaped_surrogate(self):
        p = fixture()
        p["snapshot"]["immutable_identity_value"] = "\ud800"
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")

    def test_limit_bytes_depth_string_and_integer(self):
        for data in (b" "*(m.MAX_BYTES+1), b"["*13+b"0"+b"]"*13,
                     b"9"*21, wire({"x":"é"*257})):
            with self.subTest(size=len(data)):
                self.assert_hold(m.inspect_claims(data), "HOLD_LIMIT")

    def test_depth_scan_respects_escaped_quotes_and_brackets(self):
        # Parsed but structurally rejected; depth scanner must not count text.
        self.assert_hold(m.inspect_claims(wire({"x":'\\\"'+"["*30})), "HOLD_SCHEMA")

    def test_boundary_bytes_and_trailing_whitespace(self):
        x = wire(fixture())
        self.assert_hold(m.inspect_claims(x + b" "*(m.MAX_BYTES-len(x))), positive=True)
        self.assert_hold(m.inspect_claims(x + b" "*(m.MAX_BYTES-len(x)+1)), "HOLD_LIMIT")

    def test_record_limit_global(self):
        p = fixture()
        p["trust_claims"] *= 128
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_LIMIT")

    def test_package_limit(self):
        p = fixture()
        q = p["package_claims"][0]
        q["dependency_specs"] = []
        p["package_claims"] = [dict(q, entry_id=f"fixture-entry-{i}") for i in range(33)]
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_LIMIT")

    def test_edge_limit(self):
        p = fixture()
        e = p["package_claims"][0]["dependency_specs"][0]
        p["package_claims"][0]["dependency_specs"] = [dict(e, edge_id=f"fixture-edge-{i}") for i in range(129)]
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_LIMIT")

    def test_exact_keys_all_record_types(self):
        for section in ("packet","snapshot","object","trust_claim","index_claim","package_claim","dependency_spec","transport_plan"):
            for mutation in ("extra","missing"):
                p = fixture()
                record = {"packet":p, "snapshot":p["snapshot"], "object":p["snapshot"]["object_roster"][0],
                          "trust_claim":p["trust_claims"][0], "index_claim":p["index_claims"][0],
                          "package_claim":p["package_claims"][0],
                          "dependency_spec":p["package_claims"][0]["dependency_specs"][0],
                          "transport_plan":p["transport_plan"]}[section]
                if mutation == "extra":
                    record["unknown"] = False
                else:
                    del record[next(iter(record))]
                with self.subTest(section=section, mutation=mutation):
                    self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")

    def test_strict_integer_types(self):
        for value in (True, False, -1, "1", 1.0, None, 2**64):
            p = fixture()
            p["package_claims"][0]["epoch"] = value
            with self.subTest(value=value):
                self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")

    def test_invalid_digest_fingerprint(self):
        for value in ("A"*64, "a"*63, "g"*64, None, 42):
            p = fixture()
            p["index_claims"][0]["claimed_sha256"] = value
            self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")
        p = fixture()
        p["trust_claims"][0]["signer_full_fingerprint"] = "b"*39
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")

    def test_no_real_identity_or_scope(self):
        for field in ("fixture_scope","source_identity","repository","exact_name"):
            p = fixture()
            if field == "fixture_scope":
                p[field] = "real"
            elif field == "source_identity":
                p["package_claims"][0][field] = "https://example.com/a"
            elif field == "repository":
                p["snapshot"][field] = "msys2"
            else:
                p["snapshot"]["object_roster"][0][field] = "../private"
            self.assert_hold(m.inspect_claims(wire(p)))

    def test_bad_path_like_names(self):
        for name in ("fixture-../x","fixture-a\\x","fixture-a..b","fixture-a.","fixture-C:"):
            p = fixture()
            p["snapshot"]["object_roster"][0]["exact_name"] = name
            self.assert_hold(m.inspect_claims(wire(p)))

    def test_duplicate_ids_and_casefold_object_names(self):
        for mode in ("object","package","edge","root","cross","case"):
            p = fixture()
            if mode == "object":
                p["snapshot"]["object_roster"].append(copy.deepcopy(p["snapshot"]["object_roster"][0]))
            elif mode == "package":
                p["package_claims"].append(copy.deepcopy(p["package_claims"][0]))
            elif mode == "edge":
                p["package_claims"][0]["dependency_specs"] *= 2
            elif mode == "root":
                p["roots"] *= 2
            elif mode == "cross":
                p["snapshot"]["object_roster"][0]["object_id"] = "fixture-entry"
            else:
                p["snapshot"]["object_roster"][1]["exact_name"] = "fixture-INDEX.db"
            with self.subTest(mode=mode):
                self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")

    def test_mixed_snapshot_and_arch(self):
        for field in ("snapshot_id","architecture"):
            p = fixture()
            p["package_claims"][0][field] = "fixture-other"
            self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SNAPSHOT")

    def test_exact_dependency_spec_and_no_semantics(self):
        p = fixture()
        e = p["package_claims"][0]["dependency_specs"][0]
        e["raw_spec"] = "fixture-library<1.0"
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")
        e.update(raw_spec="fixture-library", relation="any", version_constraint=None)
        self.assert_hold(m.inspect_claims(wire(p)), positive=True)

    def test_witness_or_resolution_not_admitted(self):
        for field in ("witness_observations","dependency_edges"):
            p = fixture()
            p[field] = [{"result":"verified"}]
            self.assert_hold(m.inspect_claims(wire(p)), "HOLD_EVIDENCE")

    def test_transport_fields_all_null(self):
        for key in m.FIELDS["transport_plan"]:
            p = fixture()
            p["transport_plan"][key] = 0
            self.assert_hold(m.inspect_claims(wire(p)), "HOLD_TRANSPORT")

    def test_authority_escalation(self):
        for policy in ({"profile":"actual"}, {"profile":"claims_only","grant":True},
                       {"profile":"claims_only","decision":"PASS"}, True):
            p = fixture()
            p["policy"] = policy
            self.assert_hold(m.inspect_claims(wire(p)), "HOLD_AUTHORITY")
        p = fixture()
        p["actual_index_verified"] = True
        self.assert_hold(m.inspect_claims(wire(p)), "HOLD_SCHEMA")

if __name__ == "__main__":
    unittest.main()
