import copy
import dataclasses
import hashlib
import json
import unittest

from scripts.lantmateriet_pinned_activation import (
    ActivationConflict, ActivationOutcomeUnknown, ActivationRejected, ApprovalPins,
    DefinitiveConflict, Predecessor, Snapshot, activate_pinned,
)

CODE = "9768"
POINTER = f"municipalities/{CODE}/active.json"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class FakeTransport:
    def __init__(self):
        self.store = {}
        self.writes = []
        self.revision = 0
        self.before_write = None
        self.after_write = None
        self.unknown = False
        self.fail_readback = False

    def put(self, name, raw):
        self.revision += 1
        self.store[name] = Snapshot(raw, f'"r{self.revision}"')
        return self.store[name]

    def read_snapshot(self, name, max_bytes):
        if self.fail_readback and self.writes and name == POINTER:
            raise TimeoutError()
        result = self.store.get(name)
        if result is not None and len(result.raw) > max_bytes:
            raise ActivationRejected("snapshot limit")
        return result

    def write_pointer_once(self, name, raw, *, expected_etag):
        self.writes.append((name, expected_etag))
        if self.before_write:
            self.before_write()
        current = self.store.get(name)
        if (current.etag if current else None) != expected_etag:
            raise DefinitiveConflict()
        written = self.put(name, raw)
        if self.after_write:
            self.after_write()
        if self.unknown:
            raise TimeoutError()
        return written.etag


def seed(fake, version="v1", predecessor=None):
    raw = ("fixture payload " + version).encode()
    entry = {"file": f"packages/{CODE}.zip", "bytes": len(raw), "sha256": digest(raw)}
    candidate = {
        "status": "qa_candidate_only", "municipality_code": CODE,
        "package_sha256": digest(raw), "package_bytes": len(raw),
        "qa": {"geometry_layers": {"fixture": {"feature_count": 1}}},
        "delivery_manifest_candidate": {"schema_version": 1, "delivery_id": version,
            "status": "qa_candidate_only", "complete": False, "packages": [entry]},
        "azure_write_authorized": False, "pointer_activation_authorized": False,
        "national_release_authorized": False, "customer_publication_authorized": False,
    }
    manifest = {"status": "complete", "complete": True, "delivery_id": version,
                "packages": [entry], "qa_candidate_sha256": digest(encode(candidate)),
                "qa_candidate": candidate}
    fake.put(f"deliveries/{version}/manifest.json", encode(manifest))
    fake.put(f"deliveries/{version}/packages/{CODE}.zip", raw)
    return ApprovalPins(CODE, version, digest(encode(manifest)), digest(encode(candidate)),
                        digest(raw), len(raw), predecessor)


def pin_current(fake):
    current = fake.store[POINTER]
    return Predecessor(json.loads(current.raw)["delivery_id"], digest(current.raw), current.etag)


class StrictActivationTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeTransport()

    def baseline(self):
        activate_pinned(self.fake, seed(self.fake))
        self.fake.writes.clear()
        return self.fake.store[POINTER]

    def test_create_and_update_exact_pins_preserve_history(self):
        p = seed(self.fake)
        first = activate_pinned(self.fake, p)
        self.assertEqual(self.fake.writes, [(POINTER, None)])
        old = copy.deepcopy(self.fake.store)
        next_pins = seed(self.fake, "v2", pin_current(self.fake))
        result = activate_pinned(self.fake, next_pins)
        self.assertEqual(self.fake.writes[-1], (POINTER, first["committed_etag"]))
        self.assertEqual(result["manifest_sha256"], next_pins.manifest_sha256)
        self.assertEqual(result["pointer"]["package_sha256"], next_pins.package_sha256)
        self.assertFalse(result["live_readiness_verified"])
        for name in old.keys() - {POINTER}:
            self.assertEqual(self.fake.store[name], old[name])

    def test_create_only_replay_never_rebases(self):
        pins = seed(self.fake)
        activate_pinned(self.fake, pins)
        old = self.fake.store[POINTER]
        with self.assertRaises(ActivationRejected):
            activate_pinned(self.fake, pins)
        self.assertEqual(len(self.fake.writes), 1)
        self.assertEqual(self.fake.store[POINTER], old)

    def test_stale_update_replay_rejected_before_write(self):
        self.baseline()
        pins = seed(self.fake, "v2", pin_current(self.fake))
        activate_pinned(self.fake, pins)
        current = self.fake.store[POINTER]
        with self.assertRaises(ActivationRejected):
            activate_pinned(self.fake, pins)
        self.assertEqual(len(self.fake.writes), 1)
        self.assertEqual(self.fake.store[POINTER], current)

    def test_self_consistent_substitute_manifest_rejected(self):
        self.baseline()
        pins = seed(self.fake, "v2", pin_current(self.fake))
        name = "deliveries/v2/manifest.json"
        m = json.loads(self.fake.store[name].raw)
        m["qa_candidate"]["qa"]["geometry_layers"]["fixture"]["feature_count"] = 2
        m["qa_candidate_sha256"] = digest(encode(m["qa_candidate"]))
        self.fake.put(name, encode(m))
        with self.assertRaisesRegex(ActivationRejected, "manifest digest"):
            activate_pinned(self.fake, pins)
        self.assertEqual(self.fake.writes, [])

    def test_manifest_approval_cannot_substitute_qa_pin(self):
        pins = seed(self.fake)
        with self.assertRaisesRegex(ActivationRejected, "QA pin"):
            activate_pinned(self.fake, dataclasses.replace(pins, qa_candidate_sha256="0"*64))
        self.assertEqual(self.fake.writes, [])

    def test_qa_binding_mismatch_even_with_matching_hashes(self):
        pins = seed(self.fake)
        name = "deliveries/v1/manifest.json"
        m = json.loads(self.fake.store[name].raw)
        m["qa_candidate"]["delivery_manifest_candidate"]["delivery_id"] = "other"
        m["qa_candidate_sha256"] = digest(encode(m["qa_candidate"]))
        raw = encode(m)
        self.fake.put(name, raw)
        pins = dataclasses.replace(pins, manifest_sha256=digest(raw),
                                   qa_candidate_sha256=m["qa_candidate_sha256"])
        with self.assertRaisesRegex(ActivationRejected, "QA delivery"):
            activate_pinned(self.fake, pins)
        self.assertEqual(self.fake.writes, [])

    def test_package_corruption_stops_before_pointer_write(self):
        pins = seed(self.fake)
        self.fake.put(f"deliveries/v1/packages/{CODE}.zip", b"x"*pins.package_bytes)
        with self.assertRaisesRegex(ActivationRejected, "package digest"):
            activate_pinned(self.fake, pins)
        self.assertEqual(self.fake.writes, [])

    def test_same_predecessor_bytes_new_etag_is_not_approved(self):
        old = self.baseline()
        pins = seed(self.fake, "v2", pin_current(self.fake))
        self.fake.put(POINTER, old.raw)
        with self.assertRaisesRegex(ActivationRejected, "predecessor"):
            activate_pinned(self.fake, pins)
        self.assertEqual(self.fake.writes, [])

    def test_competing_writer_between_read_and_cas_wins(self):
        self.baseline()
        pins = seed(self.fake, "v2", pin_current(self.fake))
        winner = encode({"municipality_code": CODE, "delivery_id": "winner", "status": "active"})
        self.fake.before_write = lambda: self.fake.put(POINTER, winner)
        with self.assertRaises(ActivationConflict):
            activate_pinned(self.fake, pins)
        self.assertEqual(len(self.fake.writes), 1)
        self.assertEqual(self.fake.store[POINTER].raw, winner)

    def test_create_race_does_not_fall_back_to_overwrite(self):
        pins = seed(self.fake)
        self.fake.before_write = lambda: self.fake.put(POINTER, b"winner")
        with self.assertRaises(ActivationConflict):
            activate_pinned(self.fake, pins)
        self.assertEqual(self.fake.writes, [(POINTER, None)])
        self.assertEqual(self.fake.store[POINTER].raw, b"winner")

    def test_lost_ack_is_unknown_not_retry(self):
        pins = seed(self.fake)
        self.fake.unknown = True
        with self.assertRaises(ActivationOutcomeUnknown):
            activate_pinned(self.fake, pins)
        self.assertEqual(len(self.fake.writes), 1)
        self.assertEqual(json.loads(self.fake.store[POINTER].raw)["delivery_id"], "v1")

    def test_readback_failure_is_unknown_not_retry(self):
        pins = seed(self.fake)
        self.fake.fail_readback = True
        with self.assertRaises(ActivationOutcomeUnknown):
            activate_pinned(self.fake, pins)
        self.assertEqual(len(self.fake.writes), 1)

    def test_same_readback_bytes_different_etag_is_unknown(self):
        pins = seed(self.fake)
        self.fake.after_write = lambda: self.fake.put(POINTER, self.fake.store[POINTER].raw)
        with self.assertRaises(ActivationOutcomeUnknown):
            activate_pinned(self.fake, pins)
        self.assertEqual(len(self.fake.writes), 1)

    def test_duplicate_manifest_key_rejected_even_with_matching_pin(self):
        pins = seed(self.fake)
        name = "deliveries/v1/manifest.json"
        raw = self.fake.store[name].raw.replace(b'"complete":true', b'"complete":false,"complete":true')
        self.fake.put(name, raw)
        with self.assertRaises(ActivationRejected):
            activate_pinned(self.fake, dataclasses.replace(pins, manifest_sha256=digest(raw)))
        self.assertEqual(self.fake.writes, [])

    def test_nonfinite_json_rejected_even_with_matching_pin(self):
        pins = seed(self.fake)
        name = "deliveries/v1/manifest.json"
        raw = self.fake.store[name].raw.replace(b'"feature_count":1', b'"feature_count":1e999')
        self.fake.put(name, raw)
        with self.assertRaises(ActivationRejected):
            activate_pinned(self.fake, dataclasses.replace(pins, manifest_sha256=digest(raw)))
        self.assertEqual(self.fake.writes, [])

    def test_invalid_predecessor_and_bool_size_reject(self):
        pins = seed(self.fake)
        for bad in (dataclasses.replace(pins, package_bytes=True),
                    dataclasses.replace(pins, predecessor=Predecessor("v1", "0"*64, '"old"')),
                    dataclasses.replace(pins, predecessor=Predecessor("v0", "0"*64, "*"))):
            with self.subTest(bad=bad), self.assertRaises(ActivationRejected):
                activate_pinned(self.fake, bad)
        self.assertEqual(self.fake.writes, [])


if __name__ == "__main__":
    unittest.main()
