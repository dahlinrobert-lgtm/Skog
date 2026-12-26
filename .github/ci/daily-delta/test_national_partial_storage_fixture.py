"""Run explicitly; all fake objects are in memory, no provider connection."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from national_partial_observation_fixture import SCOPE
from national_partial_custody_fixture import (
    RIGHTS, PRODUCT, LAYER, baseline_pin, digest, make_packet, MAX_CAPTURES,
)
from national_partial_storage_fixture import (
    FixtureObjects, FixtureWriter, FixtureReader, FixtureAnchor, Hold,
    append, audit, checkpoint, PREFIX,
)


class StorageTests(TestCase):
    def setUp(self):
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection"):
            guard = patch(name, side_effect=AssertionError("network denied"))
            guard.start()
            self.addCleanup(guard.stop)
        self.baseline = {"scope": SCOPE, "observed_at": "2026-01-01T00:00:00Z",
                         "ids": ["FX0001", "FX0002"]}
        self.pin = baseline_pin(self.baseline)
        self.store = FixtureObjects()
        self.writer = FixtureWriter(self.store)
        self.reader = FixtureReader(self.store)
        self.anchor = FixtureAnchor(self.pin)
        self.head = checkpoint(self.pin, ())

    def packet(self, run=1, hour=1, value="fixture-a", baseline=None):
        day, hours = divmod(hour, 24)
        return make_packet(run_id=f"FXRUN{run:04d}", rights=RIGHTS,
                           product=PRODUCT, layer=LAYER,
                           decision_inputs=dict(scope=SCOPE,
                               observed_at=f"2026-01-{day+2:02d}T{hours:02d}:00:00Z",
                               initial_ids=["FX0001", "FX0002"], observed_ids=["FX0001"],
                               integrity_verified=True, final_status="observed",
                               final_ids=["FX0001", "FX0002"],
                               baseline=self.baseline if baseline is None else baseline),
                           records=[{"id": "FX0001", "value": value}])

    def add(self, raw=None, **kwargs):
        raw = self.packet() if raw is None else raw
        args = dict(pin=self.pin, expected_head=self.head, raw=raw,
                    expected_packet_sha=digest(raw))
        args.update(kwargs)
        return append(self.writer, self.reader, self.anchor, **args)

    def view(self):
        return audit(self.reader, self.anchor, pin=self.pin, expected_head=self.head)

    def test_create_and_independent_version_readback(self):
        self.head = self.add()
        view = self.view()
        self.assertEqual(len(view["packets"]), 1)
        self.assertEqual(view["entries"][0].sha, digest(self.packet()))
        self.assertFalse(view["baseline_replaced"])
        self.assertFalse(view["production_authority"])
        self.assertFalse(view["customer_publication_allowed"])
        self.assertFalse(view["alerts_allowed"])
        self.assertEqual((self.writer.calls, self.anchor.calls), (1, 1))

    def test_restart_read_new_capabilities(self):
        self.head = self.add()
        self.writer, self.reader = FixtureWriter(self.store), FixtureReader(self.store)
        self.assertEqual(self.add(), self.head)
        self.assertEqual(self.writer.calls, 0)
        self.assertEqual(len(self.view()["packets"]), 1)

    def test_exact_replay_after_later_capture(self):
        self.head = self.add()
        self.head = self.add(self.packet(2, 2))
        self.assertEqual(self.add(), self.head)
        self.assertEqual((self.writer.calls, self.anchor.calls), (2, 2))

    def test_conflicting_run_replay(self):
        self.head = self.add()
        with self.assertRaises(Hold):
            self.add(self.packet(value="fixture-b"))
        self.assertEqual(self.writer.calls, 1)

    def test_wrong_digest_prewrite(self):
        with self.assertRaises(ValueError):
            self.add(expected_packet_sha="0" * 64)
        self.assertEqual(self.writer.calls, 0)

    def test_wrong_baseline_prewrite(self):
        other = dict(self.baseline, ids=["FX0002"])
        with self.assertRaises(Hold):
            self.add(self.packet(baseline=other))
        self.assertEqual(self.writer.calls, 0)

    def test_stale_independent_checkpoint(self):
        old = self.head
        self.head = self.add()
        with self.assertRaises(Hold):
            self.add(self.packet(2, 2), expected_head=old)
        self.assertEqual(self.writer.calls, 1)

    def test_nonmonotonic_prewrite(self):
        self.head = self.add(self.packet(1, 2))
        with self.assertRaises(Hold):
            self.add(self.packet(2, 1))
        self.assertEqual(self.writer.calls, 1)

    def test_conditional_create_denies_overwrite(self):
        self.head = self.add()
        entry = self.view()["entries"][0]
        before = self.reader.exact(entry)
        with self.assertRaises(Hold):
            self.writer.create(entry.key, b"other")
        self.assertEqual(self.reader.exact(entry), before)

    def test_orphan_blocks_even_exact_replay(self):
        self.writer.create(PREFIX + "FXRUN0001.json", self.packet())
        self.assertEqual(self.view()["quarantined_keys"], (PREFIX + "FXRUN0001.json",))
        self.assertEqual(self.view()["packets"], [])
        with self.assertRaises(Hold):
            self.add()
        self.assertEqual((self.writer.calls, self.anchor.calls), (1, 0))

    def test_lost_create_response_quarantined_no_retry(self):
        original = self.writer.create
        def lost(key, raw):
            original(key, raw)
            raise TimeoutError("unknown create result")
        with patch.object(self.writer, "create", side_effect=lost):
            with self.assertRaises(TimeoutError):
                self.add()
        self.assertEqual(self.writer.calls, 1)
        self.assertEqual(len(self.view()["quarantined_keys"]), 1)
        self.assertEqual(self.anchor.calls, 0)

    def test_create_failure_without_object(self):
        with patch.object(self.writer, "create", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                self.add()
        self.assertEqual(self.view()["quarantined_keys"], ())
        self.assertEqual(self.anchor.calls, 0)

    def test_readback_corruption_quarantined(self):
        original = self.reader.exact
        with patch.object(self.reader, "exact", side_effect=lambda r: original(r)+b"x"):
            with self.assertRaises(Hold):
                self.add()
        self.assertEqual(len(self.view()["quarantined_keys"]), 1)
        self.assertEqual(self.anchor.calls, 0)

    def test_receipt_wrong_version_quarantined(self):
        original = self.writer.create
        with patch.object(self.writer, "create",
                          side_effect=lambda k,b: replace(original(k,b), version="FXV9999")):
            with self.assertRaises(Hold):
                self.add()
        self.assertEqual(len(self.view()["quarantined_keys"]), 1)
        self.assertEqual(self.anchor.calls, 0)

    def test_cas_failure_leaves_orphan_no_retry(self):
        with patch.object(self.anchor, "cas_append", side_effect=Hold("CAS conflict")) as cas:
            with self.assertRaises(Hold):
                self.add()
            cas.assert_called_once()
        self.assertEqual(self.writer.calls, 1)
        self.assertEqual(len(self.view()["quarantined_keys"]), 1)
        with self.assertRaises(Hold):
            self.add(self.packet(2, 2))
        self.assertEqual(self.writer.calls, 1)

    def test_lost_cas_response_needs_independent_head(self):
        original = self.anchor.cas_append
        def lost(head, entry):
            original(head, entry)
            raise TimeoutError("unknown CAS outcome")
        with patch.object(self.anchor, "cas_append", side_effect=lost):
            with self.assertRaises(TimeoutError):
                self.add()
        with self.assertRaises(Hold):
            self.view()
        # Simulated separately supplied authoritative checkpoint; not an auto-retry.
        self.head = self.anchor.snapshot()[2]
        self.assertEqual(len(self.view()["packets"]), 1)
        self.assertEqual(self.add(), self.head)
        self.assertEqual((self.writer.calls, self.anchor.calls), (1, 1))

    def test_competing_cas_rejected(self):
        old = self.head
        self.head = self.add()
        entry = self.writer.create(PREFIX+"FXRUN0002.json", self.packet(2,2))
        with self.assertRaises(Hold):
            self.anchor.cas_append(old, entry)
        self.assertEqual(len(self.view()["quarantined_keys"]), 1)

    def test_rollback_of_anchor_detected(self):
        old = self.anchor.snapshot()
        self.head = self.add()
        self.anchor._pin, self.anchor._entries, self.anchor._head = old
        with self.assertRaises(Hold):
            self.view()

    def test_missing_committed_object_detected(self):
        self.head = self.add()
        self.store._objects.clear()
        with self.assertRaises(Hold):
            self.view()

    def test_same_size_corrupt_committed_bytes(self):
        self.head = self.add()
        entry = self.view()["entries"][0]
        raw = self.reader.exact(entry)
        self.store._objects[entry.key] = (entry, b"x"+raw[1:])
        with self.assertRaises(ValueError):
            self.view()

    def test_version_substitution_detected(self):
        self.head = self.add()
        entry = self.view()["entries"][0]
        self.store._objects[entry.key] = (replace(entry, version="FXV9999"), self.packet())
        with self.assertRaises(Hold):
            self.view()

    def test_capacity_no_eviction(self):
        for i in range(1,MAX_CAPTURES+1):
            self.head = self.add(self.packet(i,i))
        with self.assertRaises(Hold):
            self.add(self.packet(MAX_CAPTURES+1,MAX_CAPTURES+1))
        self.assertEqual(len(self.view()["packets"]), MAX_CAPTURES)
        self.assertEqual(self.writer.calls, MAX_CAPTURES)

    def test_reader_writer_capability_shapes(self):
        self.assertFalse(hasattr(self.reader, "create"))
        self.assertFalse(hasattr(self.writer, "exact"))
        self.assertFalse(hasattr(self.writer, "cas_append"))
        self.assertFalse(hasattr(self.anchor, "create"))
        self.assertFalse(hasattr(self.writer, "delete"))

    def test_wrong_reader_no_write(self):
        raw = self.packet()
        with self.assertRaises(Hold):
            append(self.writer, object(), self.anchor, pin=self.pin,
                   expected_head=self.head, raw=raw, expected_packet_sha=digest(raw))
        self.assertEqual(self.writer.calls, 0)
