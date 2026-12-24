"""Only disposable SQLite files and the fixed public synthetic receipt corpus."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from test_project_manager_ai_message_broker_fixture import (
    A1, A2, G1, G2, R1, FIXTURES, consent,
)
from project_manager_ai_message_broker_custody import (
    CustodyError, CustodyFixture, FILENAME, JournalHead, MAX_ROWS, OWNER,
    RECEIPTS, Revoke, Stop, Submit, canonical,
)


class BrokerCustodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / FILENAME
        self.raw = (FIXTURES / "mock-shared-read-001.json").read_bytes()
        self.view = (FIXTURES / "mock-shared-view-001.txt").read_text(encoding="utf-8")
        self.fixture = self.open()
        self.genesis = self.fixture.genesis
        self.fixture.initialize(self.genesis)

    def open(self, grants=(G1, G2), path=None):
        return CustodyFixture(self.path if path is None else path, self.raw, self.view,
                              grants, tuple(consent(g) for g in grants))

    def submit(self, actor=A1, now=101, variant=0, key="mock-request-1"):
        return Submit(actor, now, key, RECEIPTS[variant])

    def append(self, head, command, fixture=None):
        fixture = self.fixture if fixture is None else fixture
        candidate = fixture.preview(head, command)
        return fixture.append(head, candidate, command)

    def rows(self):
        with sqlite3.connect(self.path) as db:
            return db.execute("SELECT seq,payload FROM journal ORDER BY seq").fetchall()

    def alter(self, sql, args=()):
        with sqlite3.connect(self.path) as db:
            db.execute(sql, args)

    def inert(self, evidence):
        self.assertEqual(evidence.status, "HOLD")
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(evidence, flag), False)

    def test_exclusive_create_and_exact_genesis(self):
        before = self.path.read_bytes()
        with self.assertRaises(CustodyError):
            self.fixture.initialize(self.genesis)
        with self.assertRaises(CustodyError):
            self.fixture.initialize(JournalHead(0, "0"*64))
        self.assertEqual(self.path.read_bytes(), before)

    def test_no_recreate_on_missing_path(self):
        self.path.unlink()
        with self.assertRaises(CustodyError):
            self.open().inspect(self.genesis)
        self.assertFalse(self.path.exists())

    def test_pure_read_and_preview_do_not_change_file(self):
        before = self.path.read_bytes()
        r = self.fixture.read(self.genesis, A1, 101)
        self.assertEqual(r.content, self.view)
        self.inert(r)
        self.fixture.preview(self.genesis, self.submit())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.rows(), [])

    def test_two_receipts_reopened_and_exact_bytes(self):
        first = self.append(self.genesis, self.submit())
        second = self.append(first.head, self.submit(A2, 102, 4))
        reopened = self.open().inspect(second.head)
        self.assertEqual(reopened, second)
        self.inert(reopened)
        self.assertEqual([x.classification for x in reopened.broker.events],
                         ["TEXT_MATCH_ONLY", "TEXT_MATCH_ONLY"])
        for (_, payload), idx in zip(self.rows(), (0, 4)):
            self.assertEqual(bytes.fromhex(json.loads(payload)["command"]["receipt_hex"]), RECEIPTS[idx])
        self.assertEqual(hashlib.sha256(self.rows()[-1][1]).hexdigest(), second.head.sha256)

    def test_replay_conflict_audit_separate_from_broker(self):
        first = self.append(self.genesis, self.submit())
        second = self.append(first.head, self.submit(now=102))
        third = self.append(second.head, self.submit(now=103, variant=4))
        self.assertEqual(first.broker, second.broker)
        self.assertEqual(second.broker, third.broker)
        self.assertEqual(third.reasons, ("synthetic_receipt_observed", "exact_replay",
                                         "terminal_receipt_conflict"))
        self.assertEqual(self.open().inspect(third.head), third)

    def test_unknown_and_reject_terminal(self):
        first = self.append(self.genesis, self.submit(variant=1))
        second = self.append(first.head, self.submit(A2, 102, 3))
        self.assertEqual([x.classification for x in self.open().inspect(second.head).broker.events],
                         ["UNKNOWN", "REJECT"])
        third = self.append(second.head, self.submit(now=103))
        self.assertEqual(third.reasons[-1], "terminal_receipt_conflict")

    def test_wrong_actor_audited_not_granted(self):
        s = self.append(self.genesis, self.submit(replace(A1, actor_id=A2.actor_id)))
        self.assertEqual(s.reasons, ("actor_scope_mismatch",))
        self.assertEqual(s.broker.events, ())
        self.inert(s)

    def test_revocation_survives_restart(self):
        s = self.append(self.genesis, Revoke(R1, 101))
        reopened = self.open()
        self.assertEqual(reopened.read(s.head, A1, 102).reason, "revoked")
        self.assertEqual(reopened.read(s.head, A2, 102).content, self.view)
        attempted = self.append(s.head, self.submit(now=103), reopened)
        self.assertEqual(attempted.reasons[-1], "revoked")

    def test_stop_survives_restart_and_is_terminal(self):
        s = self.append(self.genesis, Stop(OWNER, self.genesis.sha256, 101))
        reopened = self.open()
        self.assertTrue(reopened.inspect(s.head).stopped)
        r = reopened.read(s.head, A2, 102)
        self.inert(r)
        self.assertIsNone(r.content)
        with self.assertRaises(CustodyError):
            reopened.preview(s.head, self.submit(now=103))
        self.assertEqual(len(self.rows()), 1)

    def test_wrong_stop_owner_or_genesis_not_terminal(self):
        first = self.append(self.genesis, Stop("mock-other", self.genesis.sha256, 101))
        second = self.append(first.head, Stop(OWNER, "0"*64, 102))
        self.assertFalse(self.open().inspect(second.head).stopped)
        self.assertEqual(second.reasons, ("stop_scope_mismatch",)*2)

    def test_clock_rollback_after_rejected_command(self):
        s = self.append(self.genesis, self.submit(replace(A1, actor_id=A2.actor_id), now=110))
        with self.assertRaises(CustodyError):
            self.open().preview(s.head, self.submit(now=109))
        self.assertEqual(self.fixture.read(s.head, A1, 109).reason, "audit_clock_rollback")
        self.assertIsNone(self.fixture.read(s.head, A1, 400).content)
        self.assertEqual(len(self.rows()), 1)

    def test_unlisted_receipt_and_bool_time_refused(self):
        for command in (replace(self.submit(), receipt=b"arbitrary"),
                        replace(self.submit(), receipt=b"x"*4096),
                        replace(self.submit(), now=True)):
            with self.assertRaises(CustodyError):
                self.fixture.preview(self.genesis, command)
        self.assertEqual(self.rows(), [])

    def test_independent_candidate_mismatch_no_append(self):
        candidate = self.fixture.preview(self.genesis, self.submit())
        with self.assertRaises(CustodyError):
            self.fixture.append(self.genesis, candidate, self.submit(variant=4))
        self.assertEqual(self.rows(), [])

    def test_old_new_invalid_and_wrong_configuration_pins(self):
        s = self.append(self.genesis, self.submit())
        for wrong in (self.genesis, JournalHead(2, s.head.sha256),
                      JournalHead(1, "0"*64), JournalHead(True, s.head.sha256), None):
            with self.assertRaises(CustodyError):
                self.open().inspect(wrong)
        with self.assertRaises(CustodyError):
            self.open((G2, G1)).inspect(s.head)

    def test_truncation_and_sequence_gap(self):
        a = self.append(self.genesis, self.submit())
        b = self.append(a.head, self.submit(A2, 102))
        self.alter("DELETE FROM journal WHERE seq=2")
        with self.assertRaises(CustodyError):
            self.open().inspect(b.head)
        self.alter("UPDATE journal SET seq=2")
        with self.assertRaises(CustodyError):
            self.open().inspect(a.head)

    def test_altered_result_and_noncanonical_record_rejected(self):
        s = self.append(self.genesis, self.submit())
        original = self.rows()[0][1]
        obj = json.loads(original)
        obj["result"]["identity_verified"] = True
        for changed in (canonical(obj), original + b"\n", b'{"command":{},"command":{}}',
                        b"x"*5000):
            self.alter("UPDATE journal SET payload=?", (changed,))
            with self.assertRaises(CustodyError):
                self.open().inspect(s.head)
        self.alter("UPDATE journal SET payload=?", (original,))
        self.assertEqual(self.open().inspect(s.head), s)

    def test_schema_change_refused(self):
        self.alter("CREATE TABLE unrelated(a INTEGER)")
        with self.assertRaises(CustodyError):
            self.open().inspect(self.genesis)

    def test_exception_after_insert_before_commit_rolls_back(self):
        c = self.submit()
        pin = self.fixture.preview(self.genesis, c)
        insert = self.fixture._insert
        def fail(db, seq, record):
            insert(db, seq, record)
            raise RuntimeError("synthetic fault before commit")
        with patch.object(self.fixture, "_insert", side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.fixture.append(self.genesis, pin, c)
        self.assertEqual(self.open().inspect(self.genesis).head, self.genesis)
        with self.assertRaises(CustodyError):
            self.open().inspect(pin)

    def test_ack_lost_after_commit_only_pre_retained_candidate_works(self):
        c = self.submit()
        pre_retained = self.fixture.preview(self.genesis, c)
        self.fixture.append(self.genesis, pre_retained, c)  # discard acknowledgement
        with self.assertRaises(CustodyError):
            self.open().inspect(self.genesis)
        self.assertEqual(self.open().inspect(pre_retained).head, pre_retained)

    def test_two_concurrent_cas_candidates_only_one_commits(self):
        commands = (self.submit(), self.submit(A2))
        candidates = tuple(self.fixture.preview(self.genesis, c) for c in commands)
        def run(i):
            try:
                return self.open().append(self.genesis, candidates[i], commands[i]).head
            except CustodyError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(run, range(2)))
        self.assertEqual(sum(r is not None for r in result), 1)
        self.assertEqual(len(self.rows()), 1)
        self.open().inspect(next(r for r in result if r is not None))

    def test_finite_audit_budget(self):
        pin = self.genesis
        for n in range(MAX_ROWS):
            pin = self.append(pin, self.submit(now=101+n)).head
        with self.assertRaises(CustodyError):
            self.open().preview(pin, self.submit(now=120))
        self.assertEqual(len(self.rows()), MAX_ROWS)
        self.assertEqual(self.open().inspect(pin).broker.head.count, 1)


if __name__ == "__main__":
    unittest.main()
