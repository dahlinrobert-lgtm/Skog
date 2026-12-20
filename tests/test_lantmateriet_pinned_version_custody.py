"""Version-addressed fake custody, QA and single CAS; no SDK or network."""
import copy
import dataclasses
import io
import json
import unittest
import zipfile

from scripts.lantmateriet_municipal_qa_candidate import GEOMETRY_LAYERS
from scripts.lantmateriet_pinned_activation import (
    ActivationRejected, ActivationConflict, ActivationOutcomeUnknown,
    ApprovalPins, Predecessor, _canonical, _hash,
)
from scripts.lantmateriet_pinned_version_custody import (
    CustodyApproval, Scope, VersionPin, VersionSnapshot, activate_version_pinned,
    prepare_version_qa,
)
from tests.test_lantmateriet_pinned_activation import FakeTransport, CODE, POINTER

SCOPE = Scope("syntheticaccount", "fixture-custody")


def archive(data=b"synthetic"):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("fixture.gpkg", data)
    return out.getvalue()


def audit_fixture(path):
    # Trusted injected deterministic unit fixture, not real geometry QA.
    assert path.is_file()
    layers = {name: {"data_type": "features", "feature_count": 1}
              for name in GEOMETRY_LAYERS}
    geometry = {name: dict(feature_count=1, null_or_empty_geometry=0, decode_errors=0,
                          invalid_geometry_count=0, geometry_type_mismatch_count=0,
                          non_simple_line_count=0) for name in GEOMETRY_LAYERS}
    return {"structural_validation": dict(status="complete", sqlite_integrity="ok",
            import_performed=False, publication_performed=False, layers=layers,
            layer_count=len(layers), total_layer_rows=len(layers)),
            "geometry_qa": dict(status="complete", geometry_audit_read_only=True,
                source_geometry_modified=False,
                repair_union_simplification_or_deduplication_performed=False, layers=geometry)}


class VersionStore(FakeTransport):
    def __init__(self):
        super().__init__()
        self.scope = SCOPE
        self.versions, self.latest, self.reads = {}, {}, []
        self.version_counter = 0
        self.override = None

    def put_version(self, name, raw):
        self.version_counter += 1
        version = f"2026-12-19T12:00:00.{self.version_counter:07d}Z"
        pin = VersionPin(self.scope, name, version, f'"v{self.version_counter}"', _hash(raw), len(raw))
        self.versions[(self.scope, name, version)] = VersionSnapshot(pin, raw)
        self.latest[name] = pin
        return pin

    def read_version(self, scope, name, version_id, max_bytes):
        self.reads.append((scope, name, version_id, max_bytes))
        result = self.versions.get((scope, name, version_id))
        if self.override:
            result = self.override(name, result)
        return result

    def read_snapshot(self, name, max_bytes):
        if name != POINTER:
            raise AssertionError("latest delivery read forbidden")
        return super().read_snapshot(name, max_bytes)


def prepare(store, delivery="v1", predecessor=None, raw=None, auditor=audit_fixture):
    raw = archive(delivery.encode()) if raw is None else raw
    pkg = store.put_version(f"deliveries/{delivery}/packages/{CODE}.zip", raw)
    evidence = prepare_version_qa(store, pkg, municipality_code=CODE,
                                  delivery_id=delivery, auditor=auditor)
    qa = evidence["qa_candidate"]
    manifest = copy.deepcopy(qa["delivery_manifest_candidate"])
    manifest.update(status="complete", complete=True, qa_candidate=qa,
                    qa_candidate_sha256=_hash(_canonical(qa)),
                    custody=evidence["custody"], custody_sha256=evidence["custody_sha256"])
    man = store.put_version(f"deliveries/{delivery}/manifest.json", _canonical(manifest))
    p = ApprovalPins(CODE, delivery, man.sha256, _hash(_canonical(qa)),
                     pkg.sha256, pkg.size, predecessor)
    return CustodyApproval(p, pkg, man, evidence["custody_sha256"])


def replace_manifest(store, approval, modify):
    raw = store.versions[(approval.manifest.scope, approval.manifest.name,
                          approval.manifest.version_id)].raw
    m = json.loads(raw)
    modify(m)
    man = store.put_version(approval.manifest.name, _canonical(m))
    return dataclasses.replace(approval, manifest=man, activation=dataclasses.replace(
        approval.activation, manifest_sha256=man.sha256))


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.s = VersionStore()

    def deny(self, a):
        before = len(self.s.writes)
        with self.assertRaises(ActivationRejected):
            activate_version_pinned(self.s, a)
        self.assertEqual(len(self.s.writes), before)

    def test_exact_pins_survive_latest_replacement_between_qa_and_cas(self):
        a = prepare(self.s)
        self.s.put_version(a.package.name, b"other latest")
        self.s.put_version(a.manifest.name, b"other latest")
        # A concurrent latest-name change during the actual CAS is harmless
        # only because historical versions remain immutable and retained.
        self.s.before_write = lambda: self.s.put_version(a.package.name, b"race")
        result = activate_version_pinned(self.s, a)
        pointer = json.loads(self.s.store[POINTER].raw)
        self.assertEqual(result["pointer"], pointer)
        self.assertEqual(result["pointer_sha256"], _hash(self.s.store[POINTER].raw))
        self.assertEqual(pointer["package_version_id"], a.package.version_id)
        self.assertEqual(pointer["delivery_manifest_version_id"], a.manifest.version_id)
        self.assertEqual(pointer["package_etag"], a.package.etag)
        self.assertEqual(pointer["storage_scope"], dataclasses.asdict(SCOPE))
        self.assertEqual(pointer["custody_sha256"], a.custody_sha256)
        self.assertEqual([r[2] for r in self.s.reads],
                         [a.package.version_id,a.manifest.version_id,a.package.version_id])
        self.assertFalse(result["live_readiness_verified"])

    def test_distinct_generation_cas_and_preserved_version_history(self):
        a = prepare(self.s)
        first = activate_version_pinned(self.s,a)
        old = copy.deepcopy(self.s.versions)
        predecessor = Predecessor("v1",first["pointer_sha256"],first["committed_etag"])
        b = prepare(self.s,"v2",predecessor)
        second = activate_version_pinned(self.s,b)
        self.assertEqual(second["pointer"]["package_version_id"],b.package.version_id)
        self.assertEqual(self.s.writes[-1],(POINTER,first["committed_etag"]))
        self.assertTrue(all(self.s.versions[k] == v for k,v in old.items()))
        self.deny(b)

    def test_same_bytes_different_package_version_not_approved(self):
        a = prepare(self.s)
        raw = self.s.versions[(SCOPE,a.package.name,a.package.version_id)].raw
        new = self.s.put_version(a.package.name, raw)
        self.deny(dataclasses.replace(a,package=new))

    def test_same_manifest_bytes_wrong_returned_version_not_approved(self):
        a = prepare(self.s)
        raw = self.s.versions[(SCOPE,a.manifest.name,a.manifest.version_id)].raw
        new = self.s.put_version(a.manifest.name,raw)
        self.s.override = lambda name,v: self.s.versions[(SCOPE,name,new.version_id)] if name == new.name else v
        self.deny(a)

    def test_deleted_version_never_falls_back_to_latest(self):
        a = prepare(self.s)
        self.s.put_version(a.package.name,b"replacement")
        del self.s.versions[(SCOPE,a.package.name,a.package.version_id)]
        self.deny(a)

    def test_wrong_returned_metadata_or_bytes_denied(self):
        a = prepare(self.s)
        for changes in ({"scope":Scope("otheraccount","fixture-custody")},
                        {"name":"deliveries/other/packages/9768.zip"},
                        {"etag":'"substitute"'},{"size":True},{"sha256":"0"*64},
                        {"version_id":"latest"}):
            with self.subTest(changes=changes):
                self.s.override = lambda name,v: dataclasses.replace(
                    v,actual=dataclasses.replace(v.actual,**changes)) if name == a.package.name else v
                self.deny(a)
        self.s.override = lambda name,v: dataclasses.replace(v,raw=b"x"*v.actual.size) if name==a.package.name else v
        self.deny(a)

    def test_custody_missing_or_tampered_even_with_updated_manifest_pin(self):
        a = prepare(self.s)
        for case, mutate in zip(('missing_custody', 'activation_authorized', 'latest_package_version', 'custody_digest_mismatch'),
                    (lambda m:m.pop("custody"),
                       lambda m:m["custody"].update(activation_authorized=True),
                       lambda m:m["custody"]["package"].update(version_id="latest"),
                       lambda m:m.update(custody_sha256="0"*64)), strict=True):
            with self.subTest(case=case):
                self.deny(replace_manifest(self.s,a,mutate))

    def test_recomputed_custody_digest_does_not_replace_exact_version_binding(self):
        a = prepare(self.s)
        def mutate(m):
            m["custody"]["package"]["etag"] = '"different"'
            m["custody_sha256"] = _hash(_canonical(m["custody"]))
        changed = replace_manifest(self.s,a,mutate)
        raw = self.s.versions[(SCOPE,changed.manifest.name,changed.manifest.version_id)].raw
        self.deny(dataclasses.replace(changed,custody_sha256=json.loads(raw)["custody_sha256"]))

    def test_scope_and_invalid_version_rejected_before_read(self):
        a = prepare(self.s)
        reads = len(self.s.reads)
        for value in ("latest","", "2026-02-31T12:00:00.0000001Z","a?versionid=foo"):
            self.deny(dataclasses.replace(a,package=dataclasses.replace(a.package,version_id=value)))
        self.s.scope = Scope("otheraccount","fixture-custody")
        self.deny(a)
        self.assertEqual(len(self.s.reads),reads)

    def test_qa_reads_exact_version_and_never_uses_changed_latest(self):
        raw = archive()
        pkg = self.s.put_version(f"deliveries/v1/packages/{CODE}.zip",raw)
        self.s.put_version(pkg.name,archive(b"different"))
        def auditor(path):
            self.assertEqual(path.read_bytes(),raw)
            return audit_fixture(path)
        result = prepare_version_qa(self.s,pkg,municipality_code=CODE,delivery_id="v1",auditor=auditor)
        self.assertFalse(result["custody"]["activation_authorized"])
        self.assertEqual(result["custody"]["package"]["version_id"],pkg.version_id)
        self.assertEqual(self.s.writes,[])

    def test_cas_conflict_and_unknown_outcomes_do_not_retry(self):
        a = prepare(self.s)
        self.s.before_write = lambda:self.s.put(POINTER,b"winner")
        with self.assertRaises(ActivationConflict):
            activate_version_pinned(self.s,a)
        self.assertEqual(len(self.s.writes),1)
        self.s = VersionStore()
        a = prepare(self.s)
        self.s.unknown = True
        with self.assertRaises(ActivationOutcomeUnknown):
            activate_version_pinned(self.s,a)
        self.assertEqual(len(self.s.writes),1)
        self.assertEqual(json.loads(self.s.store[POINTER].raw)["package_version_id"],a.package.version_id)

    def test_version_readback_pointer_mutation_unknown(self):
        a = prepare(self.s)
        self.s.after_write = lambda:self.s.put(POINTER,self.s.store[POINTER].raw)
        with self.assertRaises(ActivationOutcomeUnknown):
            activate_version_pinned(self.s,a)
        self.assertEqual(len(self.s.writes),1)


if __name__ == "__main__":
    unittest.main()
