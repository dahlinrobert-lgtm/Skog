"""C2a local disposable custody tests, including terminating isolated workers."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import multiprocessing
import os
from pathlib import Path
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch

import api_attempt_custody_rehearsal as custody
from test_api_route_rehearsal import fixtures


def arguments(kind="completion"):
    f = fixtures(kind)
    f.pop("witness")
    f.pop("witness_pin")
    p = custody.preview(**{k: f[k] for k in (
        "tasks", "spec", "prepared_at", "order_history", "kind", "tariff_pin", "attempt")})
    return f, p


def crash_worker(scope, plan, retained, f, filename):
    # A real process exit after a shared primitive persisted a marker; no
    # network, arbitrary callbacks in the production fixture, or real provider.
    create = custody._create
    def exit_after_marker(path, raw):
        create(path, raw)
        if path.name == filename:
            os._exit(73)
    with patch.object(custody, "_create", side_effect=exit_after_marker):
        custody.run_once(scope, plan, retained, **f)


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix=custody.ROOT_PREFIX)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for directory in ("journal", "witness"):
            (self.root / directory).mkdir()
        self.f, self.plan = arguments()
        self.scope = custody.bind_empty(self.root, self.plan)
        self.genesis = custody.head_at(self.plan, 0)

    def verify_inert(self, result):
        self.assertEqual(result.status, "HOLD")
        for flag in ("provider_contacted", "actual_usage_verified", "actual_cost_verified",
                     "transport_qualified", "independent_authority_verified", "dispatch_allowed",
                     "retry_allowed", "execution_allowed", "integration_allowed", "grant_allowed",
                     "promotion_evidence", "budget_reserved"):
            self.assertIs(getattr(result, flag), False, flag)
        return result

    def run_once(self, **overrides):
        f = dict(self.f, **overrides)
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            return self.verify_inert(custody.run_once(self.scope, self.plan, self.genesis, **f))

    def observe(self, retained=None, **kw):
        return self.verify_inert(custody.inspect(self.scope, self.plan,
                                  self.genesis if retained is None else retained,
                                  quiescent=kw.get("quiescent", True)))

    def count_files(self):
        return sum(len(list((self.root / d).iterdir())) for d in ("journal", "witness"))

    def test_completion_and_no_replay_new_instance(self):
        r = self.run_once()
        self.assertEqual(r.reason, "consumed_fixture_observed")
        self.assertEqual(r.envelope_result.disposition, "AWAIT_REVIEW")
        self.assertEqual(r.retained_candidate, custody.head_at(self.plan, 3))
        self.assertEqual(self.count_files(), 3)
        fresh = custody.Scope(self.scope.root, self.scope.identities, self.scope.genesis_sha256)
        self.assertEqual(custody.run_once(fresh, self.plan, self.genesis, **self.f).reason,
                         "custody_hold_no_retry")
        self.assertEqual(self.observe(r.retained_candidate).reason, "consumed_outcome_unknown")
        self.assertEqual(self.count_files(), 3)

    def test_census_separately_bound(self):
        f, plan = arguments("census")
        scope = custody.bind_empty(self.root, plan)
        r = self.verify_inert(custody.run_once(scope, plan, custody.head_at(plan, 0), **f))
        self.assertEqual(r.envelope_result.disposition, "FIXTURE_CENSUS_DRAFT")
        self.assertNotEqual(plan.request_sha256, self.plan.request_sha256)
        self.assertEqual(self.run_once().reason, "custody_hold_no_retry")

    def test_cross_plan_scope_before_reservation(self):
        f, plan = arguments("census")
        r = custody.run_once(self.scope, plan, custody.head_at(plan, 0), **f)
        self.assertEqual(r.reason, "custody_hold_no_retry")
        self.assertEqual(self.count_files(), 0)

    def test_ambiguous_marker_failure_consumes(self):
        create = custody._create
        def fail_after(path, raw):
            create(path, raw)
            raise custody.CustodyError("simulated lost acknowledgement")
        with patch.object(custody, "_create", side_effect=fail_after):
            r = self.run_once()
        self.assertEqual(r.reason, "custody_hold_no_retry")
        self.assertEqual(self.observe().reason, "partial_attempt_no_retry")
        self.assertEqual(self.count_files(), 1)
        self.assertIsNone(self.run_once().envelope_result)

    def test_preview_pure_and_hash_only(self):
        self.assertEqual(self.count_files(), 0)
        self.assertNotIn("classify", repr(self.plan))
        self.assertNotIn("https://", repr(self.plan))
        self.assertNotEqual(custody.head_at(self.plan, 0), custody.head_at(self.plan, 3))

    def test_initial_stop_revoke_expiry_history(self):
        for kw in (dict(stop=True), dict(revoked=True), dict(stop=None), dict(revoked=0),
                   dict(now=1200), dict(now=1050), dict(now=True),
                   dict(consumed_messages=[self.plan.message_id]), dict(consumed_messages=None)):
            self.assertIsNone(self.run_once(**kw).envelope_result)
            self.assertEqual(self.count_files(), 0)

    def test_plan_and_attempt_mutation(self):
        for change in (dict(ordinal=True), dict(ordinal=2), dict(work_id="mock-work-002"),
                       dict(attempt_at=1052), dict(mode="live"), dict(credential="extra")):
            a = dict(self.f["attempt"], **change)
            self.assertEqual(self.run_once(attempt=a).reason, "plan_or_history_or_time")
        for name, value in (("request_sha256", "9"*64), ("payload_sha256", "8"*64),
                            ("kind", "census"), ("prepared_at", True), ("expires_at", 1300)):
            p = replace(self.plan, **{name:value})
            r = custody.run_once(self.scope, p, self.genesis, **self.f)
            self.assertIsNone(r.envelope_result)
        self.assertEqual(self.count_files(), 0)

    def test_retained_wrong_head_or_non_genesis(self):
        for h in (None, custody.Head(True, self.genesis.sha256),
                  custody.Head(0, "0"*64), custody.head_at(self.plan, 1)):
            self.assertEqual(custody.run_once(self.scope, self.plan, h, **self.f).reason,
                             "custody_hold_no_retry")
        self.assertEqual(self.count_files(), 0)

    def test_scope_and_quiescence(self):
        self.assertEqual(self.observe(quiescent=False).reason, "divergent_or_unavailable")
        scope = replace(self.scope, identities=((0, 0),)*3)
        self.assertEqual(custody.run_once(scope, self.plan, self.genesis, **self.f).reason,
                         "custody_hold_no_retry")
        self.assertEqual(self.observe().reason, "empty_fixture_only")

    def test_stop_after_intent(self):
        r = self.run_once(fault="stop_after_intent")
        self.assertEqual((r.reason, r.visible_count), ("stop_after_intent_no_retry", 1))
        self.assertEqual(self.observe(r.retained_candidate).reason, "partial_attempt_no_retry")
        self.assertIsNone(self.run_once().envelope_result)
        self.assertEqual(self.count_files(), 1)

    def test_revoke_after_witness(self):
        r = self.run_once(fault="revoke_after_witness")
        self.assertEqual((r.reason, r.visible_count), ("revoke_after_witness_no_retry", 2))
        self.assertIsNone(r.envelope_result)
        self.assertEqual(self.observe(r.retained_candidate).reason, "partial_attempt_no_retry")
        self.assertIsNone(self.run_once().envelope_result)
        self.assertEqual(self.count_files(), 2)

    def test_lost_after_attempt(self):
        r = self.run_once(fault="lost_after_attempt")
        self.assertEqual(r.reason, "consumed_outcome_unknown")
        self.assertIsNone(r.envelope_result)
        self.assertEqual(self.observe(r.retained_candidate).reason, "consumed_outcome_unknown")
        self.assertIsNone(self.run_once().envelope_result)

    def test_timeout_and_bad_response_consume(self):
        exchange = replace(self.f["exchange"], outcome="timeout", status=None, body=b"")
        r = self.run_once(exchange=exchange)
        self.assertEqual(r.envelope_result.reason, "fixture_transport_not_returned")
        self.assertEqual(self.count_files(), 3)
        self.assertEqual(self.run_once().reason, "custody_hold_no_retry")

    def test_invalid_json_consumes(self):
        r = self.run_once(exchange=replace(self.f["exchange"], body=b'{"bad":'))
        self.assertEqual(r.envelope_result.reason, "invalid_response_json")
        self.assertEqual(self.count_files(), 3)
        self.assertIsNone(self.run_once().envelope_result)

    def test_tamper_and_extra(self):
        r = self.run_once()
        f = self.root / "witness/reserved.json"
        f.write_bytes(f.read_bytes()+b" ")
        self.assertEqual(self.observe(r.retained_candidate).reason, "divergent_or_unavailable")
        self.assertIsNone(self.run_once().envelope_result)

    def test_nonprefix_extra_symlink_hardlink(self):
        p = self.root / "journal/attempt.json"
        p.write_bytes(b"partial")
        self.assertEqual(self.observe().reason, "divergent_or_unavailable")
        p.unlink()
        p.symlink_to(self.root / "witness/nonexistent")
        self.assertEqual(self.observe().reason, "divergent_or_unavailable")
        p.unlink()
        q = self.root / "journal/intent.json"
        q.write_bytes(b"fake")
        os.link(q, self.root / "witness/reserved.json")
        self.assertEqual(self.observe().reason, "divergent_or_unavailable")

    def test_older_prefix_rollback_with_retained_head(self):
        r = self.run_once()
        (self.root / "journal/attempt.json").unlink()
        self.assertEqual(self.observe(r.retained_candidate).reason, "rollback_relative_to_retained_head")
        self.assertIsNone(self.run_once().envelope_result)

    def test_total_rollback_current_floor_holds(self):
        r = self.run_once()
        for d, name in custody.NAMES:
            (self.root / d / name).unlink()
        self.assertEqual(self.observe(r.retained_candidate).reason, "rollback_relative_to_retained_head")
        self.assertIsNone(custody.run_once(self.scope, self.plan, r.retained_candidate,
                                          **self.f).envelope_result)

    def test_total_rollback_stale_floor_limitation(self):
        self.run_once()
        for d, name in custody.NAMES:
            (self.root / d / name).unlink()
        self.assertEqual(self.observe().reason, "empty_fixture_only")
        # Explicit limitation: no independent remote monotonic service yet.
        r = self.run_once()
        self.assertEqual(r.reason, "consumed_fixture_observed")
        self.assertFalse(r.dispatch_allowed)

    def test_root_directory_substitution(self):
        p = self.root / "witness"
        p.rename(self.root / "old-witness")
        p.mkdir()
        (self.root / "old-witness").rmdir()
        self.assertEqual(self.observe().reason, "divergent_or_unavailable")
        self.assertIsNone(self.run_once().envelope_result)

    def test_cannot_adopt_nonempty(self):
        self.run_once(fault="stop_after_intent")
        with self.assertRaises(custody.CustodyError):
            custody.bind_empty(self.root, self.plan)

    def test_competing_threads_only_one_observation(self):
        barrier = Barrier(2)
        def run():
            barrier.wait(timeout=3)
            return custody.run_once(self.scope, self.plan, self.genesis, **self.f)
        with ThreadPoolExecutor(max_workers=2) as pool:
            a, b = pool.submit(run), pool.submit(run)
            results = (a.result(timeout=5), b.result(timeout=5))
        self.assertEqual(sum(r.envelope_result is not None for r in results), 1)
        self.assertEqual(self.count_files(), 3)
        for r in results:
            self.verify_inert(r)

    def test_real_process_lost_ack_after_witness(self):
        self.crash_at("reserved.json", 2)

    def test_real_process_lost_ack_after_attempt(self):
        self.crash_at("attempt.json", 3)

    def crash_at(self, filename, count):
        ctx = multiprocessing.get_context("spawn")
        p = ctx.Process(target=crash_worker,
                        args=(self.scope, self.plan, self.genesis, self.f, filename))
        p.start()
        p.join(8)
        if p.is_alive():
            p.terminate()
            p.join(3)
            self.fail("worker did not exit")
        self.assertEqual(p.exitcode, 73)
        self.assertEqual(self.observe().visible_count, count)
        self.assertIsNone(self.run_once().envelope_result)
        self.assertEqual(self.count_files(), count)


if __name__ == "__main__":
    unittest.main()
