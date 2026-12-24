"""Actual fixed spawned clients over anonymous byte pipes; no real models."""
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from test_project_manager_ai_message_broker_fixture import FIXTURES
from project_manager_ai_message_broker_custody import (
    CustodyError, CustodyFixture, FILENAME, RECEIPTS, canonical,
)
from project_manager_ai_message_broker_witness import ATTEMPT, INTENT, OBSERVATION, WitnessFixture
from project_manager_ai_message_local_exchange import (
    ACTORS, CONSENTS, GRANTS, MAX_FRAME, _RecordHold, _decode, _exchange, _offer, _record, _reply,
    _text_receipt, _verify_reply, rehearse,
)


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_DIRECTORY"),
                     "POSIX disposable witness and IPC rehearsal")
class LocalExchangeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.raw = (FIXTURES / "mock-shared-read-001.json").read_bytes()
        self.view = (FIXTURES / "mock-shared-view-001.txt").read_text(encoding="utf-8")

    def fresh(self):
        return Path(tempfile.mkdtemp(dir=self.root))

    def broker_at(self, directory):
        return CustodyFixture(directory / "broker" / FILENAME, self.raw, self.view,
                              GRANTS, CONSENTS)

    def run_case(self, cases=("match", "match"), stop_before=None):
        directory = self.fresh()
        before = {p.pid for p in multiprocessing.active_children()}
        report = rehearse(directory, self.raw, self.view, cases, stop_before)
        after = {p.pid for p in multiprocessing.active_children()}
        self.assertEqual(after-before, set())
        self.assertTrue(report.workers_exited)
        self.assertEqual(report.status, "HOLD")
        for flag in ("identity_verified", "model_bytes_verified", "provenance_verified",
                     "execution_allowed", "mutation_authorized"):
            self.assertIs(getattr(report, flag), False)
        return directory, report

    def markers(self, directory):
        return sorted(x.name for x in directory.iterdir() if x.name != "broker")

    def assert_no_receipt(self, directory, r):
        self.assertEqual(r.launched, 1)
        self.assertEqual(r.send_attempts, 1)
        self.assertEqual(r.accepted_replies, 0)
        self.assertEqual(r.observations, ())
        self.assertEqual(self.markers(directory), [])
        self.assertEqual(self.broker_at(directory).inspect(r.last_confirmed_head).broker.events, ())

    def test_two_spawned_clients_exact_distinct_receipts(self):
        directory, r = self.run_case()
        self.assertEqual(r.reason, "two_advisory_receipts")
        self.assertIsNone(r.record_failure_stage)
        self.assertIsNone(r.record_commit_observation)
        self.assertEqual((r.launched, r.send_attempts, r.accepted_replies), (2, 2, 2))
        self.assertEqual([(o.slot, o.classification) for o in r.observations],
                         [(a.slot, "TEXT_MATCH_ONLY") for a in ACTORS])
        s = self.broker_at(directory).inspect(r.last_confirmed_head)
        self.assertEqual(s.head.count, 2)
        self.assertEqual([e.grant_id for e in s.broker.events], [g.grant_id for g in GRANTS])
        self.assertEqual([e.evidence_sha256 for e in s.broker.events],
                         [hashlib.sha256(RECEIPTS[0]).hexdigest()]*2)
        for i in (1, 2):
            marker = directory / f"mock-local-intent-{i}"
            self.assertEqual(sorted(x.name for x in marker.iterdir()), sorted((INTENT, ATTEMPT, OBSERVATION)))
        with self.assertRaises(CustodyError):
            rehearse(directory, self.raw, self.view)

    def test_owner_stop_before_any_process(self):
        directory, r = self.run_case(stop_before=0)
        self.assertTrue(r.stopped)
        self.assertEqual(r.reason, "synthetic_owner_stop")
        self.assertEqual((r.launched, r.send_attempts, r.accepted_replies), (0, 0, 0))
        s = self.broker_at(directory).inspect(r.last_confirmed_head)
        self.assertTrue(s.stopped)
        self.assertEqual(s.broker.events, ())
        self.assertEqual(self.markers(directory), ["mock-stop"])

    def test_owner_stop_between_clients_persisted(self):
        directory, r = self.run_case(stop_before=1)
        self.assertTrue(r.stopped)
        self.assertEqual((r.launched, r.send_attempts, r.accepted_replies), (1, 1, 1))
        s = self.broker_at(directory).inspect(r.last_confirmed_head)
        self.assertTrue(s.stopped)
        self.assertEqual(len(s.broker.events), 1)
        self.assertIsNone(self.broker_at(directory).read(r.last_confirmed_head, ACTORS[1], 103).content)

    def test_owner_stop_after_two_receipts(self):
        directory, r = self.run_case(stop_before=2)
        self.assertTrue(r.stopped)
        self.assertEqual(len(r.observations), 2)
        self.assertTrue(self.broker_at(directory).inspect(r.last_confirmed_head).stopped)

    def test_unknown_reject_and_malformed_receipt_audited_not_promoted(self):
        for case, classification in (("unknown", "UNKNOWN"), ("reject", "REJECT"),
                                     ("malformed_receipt", "REJECT")):
            with self.subTest(case=case):
                directory, r = self.run_case((case, "match"))
                self.assertEqual(r.reason, "advisory_receipt_hold")
                self.assertEqual((r.launched, r.accepted_replies), (1, 1))
                self.assertEqual(r.observations[0].classification, classification)
                self.assertEqual(self.broker_at(directory).inspect(r.last_confirmed_head).head.count, 1)

    def test_wrong_binding_or_slot_never_submitted(self):
        for case in ("wrong_binding", "wrong_slot"):
            with self.subTest(case=case):
                directory, r = self.run_case((case, "match"))
                self.assert_no_receipt(directory, r)

    def test_oversized_and_extra_frame_never_submitted(self):
        for case in ("oversize", "extra_frame"):
            with self.subTest(case=case):
                directory, r = self.run_case((case, "match"))
                self.assert_no_receipt(directory, r)

    def test_malformed_envelope_and_unlisted_receipt_never_submitted(self):
        for case in ("bad_json", "out_of_corpus"):
            with self.subTest(case=case):
                directory, r = self.run_case((case, "match"))
                self.assert_no_receipt(directory, r)

    def test_missing_reply_and_abnormal_exit_no_retry(self):
        for case in ("exit", "crash"):
            with self.subTest(case=case):
                directory, r = self.run_case((case, "match"))
                self.assert_no_receipt(directory, r)
                if case == "crash":
                    self.assertEqual(r.reason, "worker_abnormal_exit")

    def test_actual_stalled_child_killed_no_retry(self):
        start = time.monotonic()
        directory, r = self.run_case(("stall", "match"))
        self.assertEqual(r.reason, "worker_timeout")
        self.assert_no_receipt(directory, r)
        # Generous test bound, not a hard runtime/OS deadline guarantee.
        self.assertLess(time.monotonic()-start, 10.0)

    def test_first_receipt_preserved_when_second_fails(self):
        directory, r = self.run_case(("match", "wrong_binding"))
        self.assertEqual((r.launched, r.send_attempts, r.accepted_replies), (2, 2, 1))
        self.assertEqual(len(r.observations), 1)
        self.assertEqual(self.broker_at(directory).inspect(r.last_confirmed_head).head.count, 1)
        self.assertEqual(self.markers(directory), ["mock-local-intent-1"])

    def test_invalid_source_no_process(self):
        directory = self.fresh()
        r = rehearse(directory, self.raw[:-1], self.view)
        self.assertEqual((r.launched, r.accepted_replies), (0, 0))
        self.assertIsNone(r.last_confirmed_head)

    def test_invalid_scope_refused_before_any_file(self):
        for cases, stop in ((("match",), None), (("match", "arbitrary"), None),
                            (("match", "match"), True), (("match", "match"), 3)):
            directory = self.fresh()
            with self.assertRaises(CustodyError):
                rehearse(directory, self.raw, self.view, cases, stop)
            self.assertEqual(list(directory.iterdir()), [])

    def test_metadata_derived_from_exact_view_and_bound_envelope(self):
        directory = self.fresh()
        (directory / "broker").mkdir()
        broker = self.broker_at(directory)
        offer = _offer(0, broker.genesis, self.view)
        receipt = _text_receipt(json.loads(offer)["view"])
        self.assertEqual(receipt, RECEIPTS[0])
        self.assertEqual(_verify_reply(0, offer, canonical(_reply(0, offer, receipt))), receipt)
        with self.assertRaises(CustodyError):
            _text_receipt(self.view.replace("A1E2E", "00000"))
        with self.assertRaises(CustodyError):
            _verify_reply(1, offer, canonical(_reply(0, offer, receipt)))

    def test_expired_deadline_does_not_spawn(self):
        directory = self.fresh()
        (directory / "broker").mkdir()
        broker = self.broker_at(directory)
        offer = _offer(0, broker.genesis, self.view)
        r = _exchange(0, broker.genesis, offer, "match", time.monotonic()-1)
        self.assertEqual((r.launched, r.sent, r.receipt), (0, 0, None))
        self.assertEqual(r.reason, "deadline_before_start")

    def test_commit_without_retained_observation_stops_next_client(self):
        retained = []
        def fail(_witness, intent, observed):
            retained.append((intent, observed))
            raise CustodyError("synthetic acknowledgement failure")
        with patch.object(WitnessFixture, "retain_observation", autospec=True, side_effect=fail):
            directory, r = self.run_case()
        self.assertEqual(r.reason, "storage_or_contract_hold")
        self.assertEqual(r.record_failure_stage, "observation_retain")
        self.assertEqual(r.record_commit_observation, "append_returned")
        self.assertEqual((r.launched, r.accepted_replies, r.observations), (1, 1, ()))
        self.assertEqual(len(retained), 1)
        intent, observed = retained[0]
        self.assertEqual(r.last_confirmed_head, intent.previous)
        self.assertEqual(observed.observed, intent.candidate)
        broker = self.broker_at(directory)
        with self.assertRaises(CustodyError):
            broker.inspect(r.last_confirmed_head)
        self.assertEqual(broker.inspect(intent.candidate).head.count, 1)
        self.assertTrue((directory / "mock-local-intent-1" / ATTEMPT).is_file())
        self.assertFalse((directory / "mock-local-intent-1" / OBSERVATION).exists())

    def _mock_context(self):
        # No real worker or PID is accessed by these failure tests.
        endpoints = tuple(Mock() for _ in range(4))
        ctx = Mock()
        ctx.Pipe.side_effect = [endpoints[:2], endpoints[2:]]
        proc = ctx.Process.return_value
        proc.pid = 12345  # mock only; kill/join methods are mocks
        proc.is_alive.return_value = True
        return ctx, endpoints, proc

    def _fake_exchange(self, ctx):
        with patch("project_manager_ai_message_local_exchange.multiprocessing.get_context",
                   return_value=ctx):
            return _exchange(0, None, b"fixture", "match", time.monotonic()+10)

    def test_second_pipe_acquisition_failure_closes_first_pair(self):
        ctx, endpoints, proc = self._mock_context()
        ctx.Pipe.side_effect = [endpoints[:2], OSError("synthetic setup fault")]
        r = self._fake_exchange(ctx)
        self.assertEqual((r.reason, r.launched, r.sent, r.exited, r.receipt),
                         ("transport_setup_hold", 0, 0, True, None))
        ctx.Process.assert_not_called()
        for endpoint in endpoints[:2]:
            endpoint.close.assert_called_once_with()

    def test_process_construction_failure_closes_both_pairs(self):
        ctx, endpoints, proc = self._mock_context()
        ctx.Process.side_effect = OSError("synthetic construction fault")
        r = self._fake_exchange(ctx)
        self.assertEqual(r.reason, "transport_setup_hold")
        self.assertEqual((r.launched, r.sent, r.receipt), (0, 0, None))
        for endpoint in endpoints:
            endpoint.close.assert_called_once_with()

    def test_one_failed_close_does_not_skip_other_handles(self):
        ctx, endpoints, proc = self._mock_context()
        ctx.Process.side_effect = OSError("synthetic construction fault")
        endpoints[3].close.side_effect = OSError("synthetic close fault")
        r = self._fake_exchange(ctx)
        self.assertEqual(r.reason, "transport_cleanup_hold")
        self.assertIsNone(r.receipt)
        for endpoint in endpoints:
            endpoint.close.assert_called_once_with()

    def test_unresolved_worker_stops_with_no_receipt_or_next_slot(self):
        ctx, endpoints, proc = self._mock_context()
        r = self._fake_exchange(ctx)
        self.assertEqual((r.reason, r.launched, r.sent, r.exited, r.receipt),
                         ("worker_exit_unresolved", 1, 1, False, None))
        proc.kill.assert_called_once_with()
        self.assertEqual(proc.join.call_count, 2)
        proc.close.assert_not_called()
        for endpoint in endpoints:
            endpoint.close.assert_called_once_with()
        directory = self.fresh()
        with patch("project_manager_ai_message_local_exchange._exchange",
                   return_value=r) as exchange:
            report = rehearse(directory, self.raw, self.view)
        self.assertEqual(report.reason, "worker_exit_unresolved")
        self.assertFalse(report.workers_exited)
        self.assertEqual((report.launched, report.accepted_replies, report.observations), (1, 0, ()))
        self.assertEqual(exchange.call_count, 1)
        self.assertEqual(self.markers(directory), [])
        self.assertEqual(self.broker_at(directory).inspect(report.last_confirmed_head).head.count, 0)

    def test_failed_signal_still_has_bounded_exit_observation(self):
        ctx, endpoints, proc = self._mock_context()
        proc.kill.side_effect = OSError("synthetic signal fault")
        r = self._fake_exchange(ctx)
        self.assertEqual(r.reason, "worker_exit_unresolved")
        self.assertFalse(r.exited)
        proc.kill.assert_called_once_with()
        self.assertEqual(proc.join.call_count, 2)
        proc.close.assert_not_called()

    def test_start_failure_without_pid_reports_uncertain_exit(self):
        ctx, endpoints, proc = self._mock_context()
        proc.pid = None
        proc.start.side_effect = OSError("synthetic start fault")
        r = self._fake_exchange(ctx)
        self.assertEqual((r.reason, r.launched, r.sent, r.exited, r.receipt),
                         ("worker_exit_unresolved", 0, 0, False, None))
        proc.kill.assert_not_called()
        proc.close.assert_called_once_with()
        for endpoint in endpoints:
            endpoint.close.assert_called_once_with()

    def test_failed_pipe_close_does_not_skip_worker_cleanup(self):
        ctx, endpoints, proc = self._mock_context()
        endpoints[0].close.side_effect = OSError("synthetic early close fault")
        # No reply can be admitted; liveness is observed after kill/join.
        proc.is_alive.side_effect = [True, False]
        r = self._fake_exchange(ctx)
        self.assertEqual(r.reason, "transport_cleanup_hold")
        self.assertTrue(r.exited)
        self.assertIsNone(r.receipt)
        proc.kill.assert_called_once_with()
        proc.close.assert_called_once_with()
        for endpoint in endpoints[1:]:
            endpoint.close.assert_called_once_with()

    def test_valid_reply_discarded_on_final_cleanup_failure(self):
        for fault in ("pipe", "process"):
            with self.subTest(fault=fault):
                ctx, endpoints, proc = self._mock_context()
                proc.is_alive.return_value = False
                proc.exitcode = 0
                endpoints[2].recv_bytes.side_effect = [
                    canonical(_reply(0, b"fixture", RECEIPTS[0])), EOFError()]
                if fault == "pipe":
                    endpoints[2].close.side_effect = OSError("synthetic close fault")
                else:
                    proc.close.side_effect = OSError("synthetic process close fault")
                r = self._fake_exchange(ctx)
                self.assertEqual(r.reason, "transport_cleanup_hold")
                self.assertTrue(r.exited)
                self.assertIsNone(r.receipt)
                proc.close.assert_called_once_with()

    def test_deadline_before_append_is_not_a_commit_attempt(self):
        with patch("project_manager_ai_message_local_exchange.WitnessFixture") as witness, \
                patch("project_manager_ai_message_local_exchange.time.monotonic",
                      side_effect=[0, 2]):
            with self.assertRaises(_RecordHold) as caught:
                _record(self.fresh(), Mock(), Mock(), "mock-deadline", Mock(), 1)
        self.assertEqual(caught.exception.stage, "before_append")
        self.assertEqual(caught.exception.commit_observation, "append_not_attempted")
        witness.return_value.retain.assert_called_once()
        witness.return_value.commit_once.assert_not_called()

    def test_record_failure_stages_preserve_prior_and_stop_next_slot(self):
        for method, stage, commit_observation, committed in (
                ("plan", "intent_prepare", "append_not_attempted", False),
                ("retain", "intent_retain", "append_not_attempted", False),
                ("commit_once", "append", "append_outcome_unknown", False),
                ("observe", "observation_readback", "append_returned", True),
                ("verify_observation", "observation_verify", "append_returned", True)):
            with self.subTest(method=method):
                with patch.object(WitnessFixture, method, autospec=True,
                                  side_effect=CustodyError("synthetic stage fault")):
                    directory, r = self.run_case()
                self.assertEqual(r.reason, "storage_or_contract_hold")
                self.assertEqual(r.record_failure_stage, stage)
                self.assertEqual(r.record_commit_observation, commit_observation)
                self.assertEqual((r.launched, r.accepted_replies, r.observations), (1, 1, ()))
                self.assertEqual(r.last_confirmed_head, self.broker_at(directory).genesis)
                if committed:
                    with self.assertRaises(CustodyError):
                        self.broker_at(directory).inspect(r.last_confirmed_head)
                else:
                    self.assertEqual(self.broker_at(directory).inspect(r.last_confirmed_head).head.count, 0)

    def test_canonical_bytes_duplicate_keys_and_frame_limits(self):
        for raw in (b'{"x":1,"x":1}', b'{"a":1} ', b"x"*(MAX_FRAME+1), b"[]"):
            with self.assertRaises(CustodyError):
                _decode(raw)


if __name__ == "__main__":
    unittest.main()
