"""Bounded review-read cap: local synthetic evidence, no provider calls."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import project_manager_ai_message_review_read_cap as cap
from project_manager_ai_message_broker_custody import CustodyError, canonical


def _kill_worker(root, ready):
    out = cap.ReviewReadCapFixture(root).reserve(cap.GENESIS, cap.request(0), cap.Context())
    ready.send(out)
    time.sleep(10)  # parent kills; bounded fallback, still no dispatch


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "trusted POSIX rehearsal only")
class ReviewReadCapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix=cap.PREFIX)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.gate = cap.ReviewReadCapFixture(self.root)

    def inert(self, out):
        self.assertEqual(out.status, "HOLD")
        self.assertEqual(out.actual_github_calls, 0)
        for key in ("execution_allowed", "identity_verified", "provenance_verified", "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(out, key), False)
        return out

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file() and not p.is_symlink()}

    def reserve(self, pin, i=0, context=cap.Context()):
        r = self.inert(self.gate.reserve(pin, cap.request(i), context))
        self.assertEqual(r.reason, "mock_attempt_retained")
        self.assertEqual(r.attempts, i + 1)
        self.assertTrue(r.pending)
        self.assertEqual(r.observed, i)
        return r

    def observed(self, r, i=0, context=cap.Context()):
        o = self.inert(self.gate.observe(r.pin, cap.request(i), context, cap.mock_response(i)))
        self.assertEqual(o.reason, "captured_exact")
        self.assertEqual(o.attempts, i + 1)
        self.assertEqual(o.observed, i + 1)
        self.assertFalse(o.pending)
        return o

    def denial(self, fn, reason):
        before = self.snapshot()
        out = self.inert(fn())
        self.assertEqual(out.reason, reason)
        self.assertEqual(self.snapshot(), before)
        return out

    def test_RC01_six_exact_and_seventh_denied(self):
        pin = cap.GENESIS
        for i in range(cap.LIMIT):
            c = cap.Context(now=100 + i)
            pin = self.observed(self.reserve(pin, i, c), i, c).pin
        self.assertEqual(len(self.snapshot()), 12)
        self.assertEqual(self.inert(self.gate.inspect(pin)).reason, "cap_exhausted")
        self.denial(lambda: self.gate.reserve(pin, cap.request(0), cap.Context(now=106)), "cap_exhausted")

    def test_RC02_attempt_is_persisted_before_response(self):
        r = self.reserve(cap.GENESIS)
        self.assertEqual(len(self.snapshot()), 1)
        obj = json.loads(next(iter(self.snapshot().values())))
        self.assertEqual(obj["kind"], "attempt")
        self.assertEqual(obj["request"], cap.asdict(cap.request(0)))
        self.assertEqual(self.inert(cap.ReviewReadCapFixture(self.root).inspect(r.pin)).reason, "attempt_pending")
        self.denial(lambda: self.gate.reserve(r.pin, cap.request(0), cap.Context()), "attempt_pending")

    def test_RC03_no_duplicate_even_before_cap(self):
        o = self.observed(self.reserve(cap.GENESIS))
        self.denial(lambda: self.gate.reserve(o.pin, cap.request(0), cap.Context()), "request_scope_or_duplicate")
        self.denial(lambda: self.gate.observe(o.pin, cap.request(0), cap.Context(), cap.mock_response(0)), "no_pending_attempt")
        self.observed(self.reserve(o.pin, 1), 1)

    def test_RC04_nested_capture_schema_failure_is_terminal(self):
        r = self.reserve(cap.GENESIS)
        # Correct bytes existed in the captured wrapper, but shape expected by the
        # capture interface is different. No second provider call can be requested.
        raw = canonical({"wrong_wrapper": json.loads(cap.mock_response(0))["result"]})
        o = self.inert(self.gate.observe(r.pin, cap.request(0), cap.Context(), raw))
        self.assertEqual((o.reason, o.attempts, o.observed), ("schema_or_bytes_hold", 1, 0))
        self.denial(lambda: self.gate.reserve(o.pin, cap.request(1), cap.Context()), "terminal_hold")
        self.denial(lambda: self.gate.reserve(o.pin, cap.request(0), cap.Context()), "terminal_hold")
        self.denial(lambda: self.gate.observe(o.pin, cap.request(0), cap.Context(), cap.mock_response(0)), "no_pending_attempt")

    def test_RC05_unknown_response_consumes_attempt(self):
        r = self.reserve(cap.GENESIS)
        o = self.inert(self.gate.observe(r.pin, cap.request(0), cap.Context(), None))
        self.assertEqual((o.reason, o.attempts, o.observed), ("response_unknown", 1, 0))
        self.denial(lambda: self.gate.reserve(o.pin, cap.request(1), cap.Context()), "terminal_hold")

    def test_RC06_wrong_binding_and_out_of_order(self):
        q = cap.request(0)
        for field in ("grant", "session", "repo", "revision", "operation", "path"):
            self.denial(lambda field=field: self.gate.reserve(cap.GENESIS, replace(q, **{field: "wrong"}), cap.Context()), "request_scope_or_duplicate")
        self.denial(lambda: self.gate.reserve(cap.GENESIS, cap.request(1), cap.Context()), "request_scope_or_duplicate")
        with self.assertRaises(CustodyError):
            cap.request(6)

    def test_RC07_context_unknown_stale_revoked_cost_bool(self):
        for c in (cap.Context(now=True), cap.Context(now=99), cap.Context(now=700),
                  cap.Context(approved=1), cap.Context(budget_known=False), cap.Context(deadline_known=False),
                  cap.Context(extra_cost_ore=True), cap.Context(extra_cost_ore=1), cap.Context(stopped=True), cap.Context(revoked=True), None):
            self.denial(lambda c=c: self.gate.reserve(cap.GENESIS, cap.request(0), c), "context_hold")
        o = self.observed(self.reserve(cap.GENESIS, context=cap.Context(now=101)), context=cap.Context(now=101))
        self.denial(lambda: self.gate.reserve(o.pin, cap.request(1), cap.Context(now=100)), "context_hold")

    def test_RC08_revocation_after_reservation_closes(self):
        r = self.reserve(cap.GENESIS)
        o = self.inert(self.gate.observe(r.pin, cap.request(0), cap.Context(revoked=True), cap.mock_response(0)))
        self.assertEqual((o.reason, o.attempts, o.observed), ("context_after_attempt_hold", 1, 0))
        self.denial(lambda: self.gate.reserve(o.pin, cap.request(1), cap.Context()), "terminal_hold")

    def test_RC09_pin_mismatch_no_adoption_or_reset(self):
        r = self.reserve(cap.GENESIS)
        self.denial(lambda: self.gate.reserve(cap.GENESIS, cap.request(0), cap.Context()), "retained_pin_mismatch")
        self.denial(lambda: self.gate.inspect(cap.GENESIS), "retained_pin_mismatch")
        (self.root / "record-01.json").unlink()  # test-only rollback
        self.denial(lambda: self.gate.inspect(r.pin), "retained_pin_mismatch")
        self.denial(lambda: self.gate.reserve(r.pin, cap.request(0), cap.Context()), "retained_pin_mismatch")

    def test_RC10_corrupt_and_extra_storage_fail_closed(self):
        r = self.reserve(cap.GENESIS)
        p = self.root / "record-01.json"
        raw = p.read_bytes()
        for corrupt in (raw + b"\n", b"{", b"[" * 1200 + b"]" * 1200, b"x" * (cap.MAX_BYTES + 1)):
            p.write_bytes(corrupt)
            out = self.inert(self.gate.inspect(r.pin))
            self.assertIn(out.reason, ("record_binding", "record_schema", "record_capacity"))
        p.write_bytes(raw)
        (self.root / "unknown.json").write_bytes(b"{}")
        self.denial(lambda: self.gate.reserve(r.pin, cap.request(0), cap.Context()), "nonprefix_inventory")

    def test_RC11_concurrent_reservations_one_winner(self):
        def go(_):
            return self.inert(cap.ReviewReadCapFixture(self.root).reserve(cap.GENESIS, cap.request(0), cap.Context()))
        with ThreadPoolExecutor(max_workers=8) as pool:
            outs = list(pool.map(go, range(8)))
        self.assertEqual(sum(r.reason == "mock_attempt_retained" for r in outs), 1)
        self.assertEqual(len(self.snapshot()), 1)

    def test_RC12_ambiguous_marker_failure_no_retry(self):
        original = cap._create
        def fail_after(path, raw):
            original(path, raw)
            raise CustodyError("simulated_ack_loss")
        with patch.object(cap, "_create", side_effect=fail_after):
            o = self.inert(self.gate.reserve(cap.GENESIS, cap.request(0), cap.Context()))
        self.assertEqual(o.reason, "simulated_ack_loss")
        self.assertEqual(len(self.snapshot()), 1)
        self.denial(lambda: self.gate.reserve(cap.GENESIS, cap.request(0), cap.Context()), "retained_pin_mismatch")

    def test_RC13_actual_process_kill_after_attempt(self):
        ctx = multiprocessing.get_context("spawn")
        recv, send = ctx.Pipe(duplex=False)
        p = ctx.Process(target=_kill_worker, args=(self.root, send))
        p.start()
        send.close()
        try:
            self.assertTrue(recv.poll(5))
            r = self.inert(recv.recv())
            self.assertEqual(r.reason, "mock_attempt_retained")
            p.kill()
            p.join(5)
            self.assertFalse(p.is_alive())
            self.assertEqual(self.inert(cap.ReviewReadCapFixture(self.root).inspect(r.pin)).reason, "attempt_pending")
            self.denial(lambda: self.gate.reserve(r.pin, cap.request(0), cap.Context()), "attempt_pending")
            self.denial(lambda: self.gate.observe(r.pin, cap.request(0), cap.Context(), cap.mock_response(0)), "no_live_mock_capture")
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            recv.close()

    def test_RC14_wrong_response_and_size_fail_closed(self):
        for raw in (cap.mock_response(1), b"x" * (cap.MAX_BYTES + 1), "not bytes", b"{bad"):
            with self.subTest(raw_type=type(raw).__name__), tempfile.TemporaryDirectory(prefix=cap.PREFIX) as root:
                g = cap.ReviewReadCapFixture(root)
                r = self.inert(g.reserve(cap.GENESIS, cap.request(0), cap.Context()))
                o = self.inert(g.observe(r.pin, cap.request(0), cap.Context(), raw))
                self.assertEqual((o.reason, o.attempts, o.observed), ("schema_or_bytes_hold", 1, 0))
                self.assertEqual(self.inert(g.reserve(o.pin, cap.request(1), cap.Context())).reason, "terminal_hold")

    def test_RC15_whole_system_rollback_limitation(self):
        r = self.reserve(cap.GENESIS)
        (self.root / "record-01.json").unlink()  # test-only deletion
        self.denial(lambda: self.gate.inspect(r.pin), "retained_pin_mismatch")
        # An independently enforced anchor is required. If both root and retained
        # anchor are reset, this rehearsal cannot recognize the prior attempt.
        self.assertEqual(self.inert(self.gate.inspect(cap.GENESIS)).reason, "prefix_exact")

    def test_RC16_symlink_not_trusted(self):
        r = self.reserve(cap.GENESIS)
        (self.root / "record-02.json").symlink_to(self.root / "record-01.json")
        self.assertEqual(self.inert(self.gate.inspect(r.pin)).reason, "inventory_extent_or_type")

    def test_RC17_new_instance_cannot_adopt_pending_capture(self):
        r = self.reserve(cap.GENESIS)
        fresh = cap.ReviewReadCapFixture(self.root)
        self.denial(lambda: fresh.observe(r.pin, cap.request(0), cap.Context(), cap.mock_response(0)), "no_live_mock_capture")
        self.observed(r)
