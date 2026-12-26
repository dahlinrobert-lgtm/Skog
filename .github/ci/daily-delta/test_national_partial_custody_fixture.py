"""Isolated file-backed synthetic SQLite tests; no production DB or network."""
import copy
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from national_partial_observation_fixture import SCOPE
from national_partial_custody_fixture import (
    RIGHTS, PRODUCT, LAYER, MAX_CAPTURES, MAX_PACKET_BYTES, append, baseline_pin,
    canonical, digest, initialize, make_packet, read, verify_packet,
)


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.sqlite"
        self.conn = sqlite3.connect(self.path)
        self.addCleanup(lambda: self.conn.close())
        self.inputs = dict(scope=SCOPE, observed_at="2026-01-03T12:00:00Z",
                           initial_ids=["FX0001", "FX0002", "FX0003"],
                           observed_ids=["FX0001", "FX0003"], integrity_verified=True,
                           final_status="observed",
                           final_ids=["FX0001", "FX0002", "FX0003"],
                           baseline={"scope": SCOPE, "observed_at": "2026-01-01T12:00:00Z",
                                     "ids": ["FX0001", "FX0002"]})
        self.rows = [{"id": "FX0001", "value": "fixture-a"},
                     {"id": "FX0003", "value": "fixture-b"}]
        self.pin = baseline_pin(self.inputs["baseline"])
        self.head = initialize(self.conn, self.pin)
        self.baseline_file = Path(self.temp.name) / "complete-sentinel"
        self.baseline_file.write_bytes(b"fixture complete archive sentinel")
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection"):
            guard = patch(name, side_effect=AssertionError("network denied"))
            guard.start()
            self.addCleanup(guard.stop)

    def packet(self, run_id="FXRUN0001", inputs=None, records=None, **kw):
        return make_packet(run_id=run_id, rights=kw.get("rights", RIGHTS),
                           product=kw.get("product", PRODUCT), layer=kw.get("layer", LAYER),
                           decision_inputs=self.inputs if inputs is None else inputs,
                           records=self.rows if records is None else records)

    def put(self, raw, head=None, packet_sha=None):
        return append(self.conn, pin=self.pin,
                      expected_head=self.head if head is None else head, raw=raw,
                      expected_packet_sha=digest(raw) if packet_sha is None else packet_sha)

    def view(self, head=None):
        r = read(self.conn, pin=self.pin, expected_head=self.head if head is None else head)
        for key in ("baseline_replaced", "customer_publication_allowed", "alerts_allowed", "production_authority"):
            self.assertIs(r[key], False)
        self.assertEqual(self.baseline_file.read_bytes(), b"fixture complete archive sentinel")
        return r

    def next_packet(self, **kw):
        return self.packet(run_id="FXRUN0002", inputs={**self.inputs,
                           "observed_at": "2026-01-08T12:00:00Z"}, **kw)

    def test_file_backed_restart_and_partial_history(self):
        a = self.packet()
        self.head = self.put(a)
        self.conn.close()
        self.conn = sqlite3.connect(self.path)
        self.head = self.put(self.next_packet())
        result = self.view()
        self.assertEqual(len(result["captures"]), 2)
        self.assertEqual([p["decision"]["observed_at"] for p in result["captures"]],
                         ["2026-01-03T12:00:00Z", "2026-01-08T12:00:00Z"])
        self.assertEqual(result["captures"][0]["decision"]["last_complete_baseline"],
                         self.inputs["baseline"])
        self.assertEqual(result["captures"][0]["records"][0]["sha256"], digest(canonical(self.rows[0])))
        self.assertEqual(result["captures"][0]["records"], result["captures"][1]["records"])

    def test_exact_replay_deduplicates_but_new_capture_is_distinct(self):
        a = self.packet()
        self.head = self.put(a)
        self.assertEqual(self.put(a), self.head)
        self.assertEqual(len(self.view()["captures"]), 1)
        self.head = self.put(self.next_packet())
        self.assertEqual(len(self.view()["captures"]), 2)
        self.assertEqual(self.put(a), self.head)

    def test_conflicting_same_run_rejected(self):
        self.head = self.put(self.packet())
        with self.assertRaisesRegex(ValueError, "conflicting replay"):
            self.put(self.packet(records=[{"id": "FX0001", "value": "fixture-c"}, self.rows[1]]))
        self.assertEqual(len(self.view()["captures"]), 1)

    def test_stale_writer_rejected(self):
        old = self.head
        self.head = self.put(self.packet())
        with self.assertRaisesRegex(ValueError, "checkpoint mismatch"):
            self.put(self.next_packet(), head=old)
        self.assertEqual(len(self.view()["captures"]), 1)

    def test_input_pin_and_record_hash_mutation(self):
        raw = self.packet()
        with self.assertRaisesRegex(ValueError, "packet digest mismatch"):
            self.put(raw, packet_sha="0" * 64)
        packet = verify_packet(raw, digest(raw))
        packet["records"][0]["content"]["value"] = "fixture-c"
        tampered = canonical(packet)
        with self.assertRaisesRegex(ValueError, "altered packet"):
            self.put(tampered)
        self.assertEqual(self.view()["captures"], [])

    def test_stale_baseline_and_wrong_provenance(self):
        for kw in ({"rights": "customer"}, {"product": "other"}, {"layer": "other"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.packet(**kw)
        alt = copy.deepcopy(self.inputs)
        alt["baseline"]["ids"] = ["FX0002"]
        with self.assertRaisesRegex(ValueError, "packet baseline mismatch"):
            self.put(self.packet(inputs=alt))

    def test_reject_missing_duplicate_or_unexpected_record(self):
        for rows in (self.rows[:1], self.rows + self.rows[:1],
                     [{"id": "FX0002", "value": "fixture-a"}, self.rows[1]],
                     [{"id": "FX0001", "value": "real"}, self.rows[1]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.packet(records=rows)

    def test_complete_or_no_positive_is_not_partial_custody(self):
        for ids in (self.inputs["initial_ids"], []):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "not a positive partial"):
                self.packet(inputs={**self.inputs, "observed_ids": ids})

    def test_unknown_final_inventory_can_retain_positive_rows(self):
        raw = self.packet(inputs={**self.inputs, "final_status": "failed", "final_ids": None})
        self.head = self.put(raw)
        self.assertIsNone(self.view()["captures"][0]["decision"]["diagnostic"]["inventory_stable"])

    def test_order_and_packet_canonicalization(self):
        raw = self.packet()
        reordered = {**self.inputs, "initial_ids": list(reversed(self.inputs["initial_ids"])),
                     "observed_ids": list(reversed(self.inputs["observed_ids"])),
                     "final_ids": list(reversed(self.inputs["final_ids"]))}
        self.assertEqual(raw, self.packet(inputs=reordered, records=list(reversed(self.rows))))
        with self.assertRaises(ValueError):
            self.put(raw + b" ")

    def test_corruption_and_recomputed_digest_still_fail_checkpoint(self):
        self.head = self.put(self.packet())
        replacement = self.packet(records=[{"id": "FX0001", "value": "fixture-c"}, self.rows[1]])
        self.conn.execute("UPDATE fixture_captures SET packet=?, packet_sha=?",
                          (replacement, digest(replacement)))
        self.conn.commit()
        with self.assertRaisesRegex(ValueError, "checkpoint mismatch"):
            self.view()
        with self.assertRaisesRegex(ValueError, "checkpoint mismatch"):
            self.put(self.next_packet())

    def test_deleted_capture_and_gap_fail_checkpoint(self):
        self.head = self.put(self.packet())
        self.head = self.put(self.next_packet())
        self.conn.execute("DELETE FROM fixture_captures WHERE ordinal=1")
        self.conn.commit()
        with self.assertRaisesRegex(ValueError, "invalid stored packet shape"):
            self.view()

    def test_truncated_tail_fails_checkpoint(self):
        self.head = self.put(self.packet())
        self.head = self.put(self.next_packet())
        self.conn.execute("DELETE FROM fixture_captures WHERE ordinal=2")
        self.conn.commit()
        with self.assertRaisesRegex(ValueError, "checkpoint mismatch"):
            self.view()

    def test_rollback_on_write_error(self):
        self.head = self.put(self.packet())
        self.conn.execute("""CREATE TRIGGER fixture_abort BEFORE INSERT ON fixture_captures
                          BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
        self.conn.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.put(self.next_packet())
        self.assertEqual(len(self.view()["captures"]), 1)
        self.conn.execute("DROP TRIGGER fixture_abort")
        self.head = self.put(self.next_packet())
        self.assertEqual(len(self.view()["captures"]), 2)

    def test_out_of_order_capture_rejected(self):
        self.head = self.put(self.packet())
        with self.assertRaisesRegex(ValueError, "nonmonotonic capture"):
            self.put(self.packet(run_id="FXRUN0002", inputs={**self.inputs,
                                 "observed_at": "2026-01-02T12:00:00Z"}))
        self.assertEqual(len(self.view()["captures"]), 1)

    def test_create_only_and_external_transaction_rejected(self):
        with self.assertRaisesRegex(ValueError, "not empty"):
            initialize(self.conn, self.pin)
        self.conn.execute("BEGIN")
        with self.assertRaisesRegex(ValueError, "own its transaction"):
            self.put(self.packet())
        self.conn.rollback()
        self.assertEqual(self.view()["captures"], [])

    def test_capacity_fails_closed_without_eviction(self):
        for i in range(1, MAX_CAPTURES + 1):
            raw = self.packet(run_id=f"FXRUN{i:04d}", inputs={**self.inputs,
                              "observed_at": f"2026-01-03T12:{i:02d}:00Z"})
            self.head = self.put(raw)
        with self.assertRaisesRegex(ValueError, "capacity reached"):
            self.put(self.packet(run_id="FXRUN0033", inputs={**self.inputs,
                                 "observed_at": "2026-01-08T12:00:00Z"}))
        self.assertEqual(len(self.view()["captures"]), MAX_CAPTURES)

    def test_first_partial_without_baseline_does_not_create_one(self):
        with closing(sqlite3.connect(Path(self.temp.name) / "first.sqlite")) as other:
            pin = baseline_pin(None)
            head = initialize(other, pin)
            raw = self.packet(inputs={**self.inputs, "baseline": None})
            head = append(other, pin=pin, expected_head=head, raw=raw,
                          expected_packet_sha=digest(raw))
            result = read(other, pin=pin, expected_head=head)
            self.assertIsNone(result["captures"][0]["decision"]["last_complete_baseline"])
            self.assertFalse(result["baseline_replaced"])

    def test_independent_connection_cannot_advance_stale_checkpoint(self):
        with closing(sqlite3.connect(self.path)) as second:
            old = self.head
            self.head = self.put(self.packet())
            raw = self.next_packet()
            with self.assertRaisesRegex(ValueError, "checkpoint mismatch"):
                append(second, pin=self.pin, expected_head=old, raw=raw,
                       expected_packet_sha=digest(raw))
            self.assertEqual(len(read(second, pin=self.pin, expected_head=self.head)["captures"]), 1)

    def test_oversize_stored_packet_rejected(self):
        self.head = self.put(self.packet())
        self.conn.execute("UPDATE fixture_captures SET packet=?", (b"x" * (MAX_PACKET_BYTES+1),))
        self.conn.commit()
        with self.assertRaisesRegex(ValueError, "invalid stored packet shape"):
            self.view()


if __name__ == "__main__":
    unittest.main()
