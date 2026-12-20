"""No SDK, real storage, authentication or writes in the reader."""
import dataclasses
import unittest

from scripts.lantmateriet_active_version_reader import ActiveReadPin, read_active_version
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor, _canonical, _hash, _json
from scripts.lantmateriet_pinned_version_custody import activate_version_pinned
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, replace_manifest, SCOPE, POINTER


def active(store, approval):
    result = activate_version_pinned(store, approval)
    return ActiveReadPin(approval, result["pointer_sha256"], result["committed_etag"])


class ReaderTests(unittest.TestCase):
    def setUp(self):
        self.s = VersionStore()
        self.a = prepare(self.s)
        self.pin = active(self.s, self.a)
        self.s.reads.clear()
        self.s.writes.clear()

    def deny(self, pin=None):
        with self.assertRaises(ActivationRejected):
            read_active_version(self.s, self.pin if pin is None else pin)
        self.assertEqual(self.s.writes, [])

    def raw(self, p):
        return self.s.versions[(p.scope, p.name, p.version_id)].raw

    def test_exact_full_bytes_despite_latest_replacement(self):
        for p in (self.a.package, self.a.manifest):
            self.s.put_version(p.name, b"latest replacement")
        result = read_active_version(self.s, self.pin)
        self.assertEqual(result.package, self.raw(self.a.package))
        self.assertEqual(result.manifest, self.raw(self.a.manifest))
        self.assertEqual(result.pin, self.pin)
        self.assertFalse(result.live_readiness_verified)
        self.assertEqual(self.s.reads, [(p.scope,p.name,p.version_id,p.size)
                                       for p in (self.a.manifest,self.a.package)])
        self.assertEqual(self.s.writes, [])

    def test_rotation_during_read_old_snapshot_completes_new_reader_uses_new_pin(self):
        old = self.s.store[POINTER]
        b = prepare(self.s, "v2", Predecessor("v1",_hash(old.raw),old.etag))
        newer = active(self.s,b)
        new = self.s.store[POINTER]
        self.s.store[POINTER] = old  # deterministic interleaving fixture
        self.s.writes.clear()
        def rotate(name, result):
            self.s.store[POINTER] = new
            return result
        self.s.override = rotate
        result = read_active_version(self.s,self.pin)
        self.assertEqual(result.package,self.raw(self.a.package))
        self.deny()
        self.s.override = None
        self.assertEqual(read_active_version(self.s,newer).package,self.raw(b.package))
        self.assertEqual(self.s.writes,[])

    def test_revision_and_absence_rejected_before_delivery_reads(self):
        old = self.s.store[POINTER]
        self.s.put(POINTER,old.raw)
        self.deny()
        del self.s.store[POINTER]
        self.deny()
        self.assertEqual(self.s.reads,[])

    def test_untrusted_or_invalid_independent_pins_denied_before_reads(self):
        for changes in ({"pointer_sha256":"0"*64},{"pointer_etag":"*"},
                        {"pointer_etag":'W/"weak"'},{"approval":None}):
            self.deny(dataclasses.replace(self.pin,**changes))
        self.assertEqual(self.s.reads,[])

    def test_pointer_mutation_legacy_duplicate_and_extra_fields_denied_even_with_rehash(self):
        original = self.s.store[POINTER].raw
        for case, raw in zip(('duplicate_custody_schema_version', 'latest_package_version', 'extra_field', 'missing_package_version', 'trailing_whitespace'),
                    (original[:-1]+b',"custody_schema_version":1}',
                    _canonical(dict(_json(original), package_version_id="latest")),
                    _canonical(dict(_json(original), extra=True)),
                    _canonical({k:v for k,v in _json(original).items() if k != "package_version_id"}),
                    original+b" "), strict=True):
            with self.subTest(case=case):
                snap = self.s.put(POINTER,raw)
                self.deny(dataclasses.replace(self.pin,pointer_sha256=_hash(raw),pointer_etag=snap.etag))
        self.assertEqual(self.s.reads,[])

    def test_missing_historical_manifest_or_package_does_not_follow_latest(self):
        for p in (self.a.manifest,self.a.package):
            key = (p.scope,p.name,p.version_id)
            old = self.s.versions.pop(key)
            self.s.put_version(p.name,old.raw)
            self.deny()
            self.s.versions[key] = old

    def test_same_size_corruption_and_wrong_version_denied(self):
        for p in (self.a.manifest,self.a.package):
            for altered in (lambda v:dataclasses.replace(v,raw=b"x"*v.actual.size),
                            lambda v:dataclasses.replace(v,actual=dataclasses.replace(v.actual,etag='"wrong"')),
                            lambda v:dataclasses.replace(v,actual=dataclasses.replace(v.actual,version_id="2026-12-19T12:00:00.9999999Z"))):
                self.s.override = lambda name,v: altered(v) if name==p.name else v
                self.deny()

    def test_qa_and_custody_revalidated_even_if_pointer_has_matching_hash(self):
        from scripts.lantmateriet_pinned_activation import _pointer_payload
        from scripts.lantmateriet_pinned_version_custody import _version_pointer_fields
        for mutate in (lambda m:m["qa_candidate"].update(customer_publication_authorized=True),
                       lambda m:m["custody"].update(activation_authorized=True)):
            a = replace_manifest(self.s,self.a,mutate)
            raw = _canonical(_pointer_payload(a.activation,_version_pointer_fields(a)))
            snap = self.s.put(POINTER,raw)
            self.deny(ActiveReadPin(a,_hash(raw),snap.etag))

    def test_transport_scope_mismatch_denied(self):
        self.s.scope = dataclasses.replace(SCOPE,account="otheraccount")
        self.deny()
        self.assertEqual(self.s.reads,[])


if __name__ == "__main__":
    unittest.main()
