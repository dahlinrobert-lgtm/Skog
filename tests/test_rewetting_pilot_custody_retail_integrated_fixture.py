import hashlib
import multiprocessing as mp
import os
import pathlib
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_retail_integrated_fixture as p
from scripts import rewetting_pilot_custody_retail_one_use_rehearsal as claim
from test_rewetting_pilot_custody_retail_review import row, raw, DATE

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
PATHS = {
    "claim": SCRIPTS / "rewetting_pilot_custody_retail_one_use_rehearsal.py",
    "candidate": SCRIPTS / "rewetting_pilot_custody_retail_primary_candidate.py",
    "baseline": SCRIPTS / "rewetting_pilot_custody_retail_review.py",
}


def valid(plan):
    assert plan["url"] == claim.URL and plan["maximum_logical_requests"] == 1
    assert plan["max_seconds"] == 20 and plan["max_bytes"] == 262144
    assert not plan["redirects"] and not plan["retries"] and not plan["pagination"]
    return 200, raw(row())


def slow(_):
    time.sleep(2)
    return 200, raw(row())


def killed(_):
    os._exit(19)


def call(root, identity, exchange=valid, **kw):
    return p.rehearse(root, root_identity=identity, exchange=exchange,
                      as_of=DATE, timeout=kw.pop("timeout", 3), **{**PATHS, **kw})


def competing(root, identity, start, queue):
    start.wait(5)
    queue.put(call(root, identity))


def exit_before_exchange(root, identity):
    with patch.object(p, "mock_exchange", side_effect=lambda *a: os._exit(17)):
        call(root, identity)


def exit_after_retention(root, identity):
    with patch.object(p, "readback", side_effect=lambda *a: os._exit(18)):
        call(root, identity)


@unittest.skipUnless(os.name == "posix", "POSIX mock fixture")
class IntegratedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        st = self.root.stat()
        self.identity = (st.st_dev, st.st_ino)

    def invoke(self, exchange=valid, **kw):
        return call(self.root, self.identity, exchange, **kw)

    def test_success_review_and_retention_no_network(self):
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            r = self.invoke()
        self.assertEqual(r["status"], "fixture_candidate_only")
        self.assertEqual(r["fixture_candidate_rows"], 1)
        self.assertEqual((self.root / claim.SLOT).read_bytes(), claim.RECORD)
        stored = (self.root / p.RESPONSE).read_bytes()
        self.assertEqual(stored, raw(row()))
        self.assertEqual(r["response_sha256"], hashlib.sha256(stored).hexdigest())
        self.assertTrue(all(r[k] is False for k in p.FALSE_FLAGS))

    def test_replay_does_not_call_exchange(self):
        self.invoke()
        with patch.object(p, "mock_exchange", side_effect=AssertionError("no second handoff")):
            self.assertEqual(self.invoke()["status"], "hold")

    def test_two_parallel_callers_exactly_one_response(self):
        ctx = mp.get_context("fork")
        queue, start = ctx.Queue(), ctx.Event()
        children = [ctx.Process(target=competing, args=(self.root, self.identity, start, queue)) for _ in range(2)]
        try:
            for child in children:
                child.start()
            start.set()
            outputs = [queue.get(timeout=10) for _ in children]
            for child in children:
                child.join(10)
                self.assertEqual(child.exitcode, 0)
            self.assertEqual(sum(r["status"] == "fixture_candidate_only" for r in outputs), 1)
            self.assertEqual(sum(r["claim_persisted"] for r in outputs), 1)
        finally:
            for child in children:
                if child.is_alive():
                    child.terminate()
                    child.join()
            queue.close()

    def crash_replay(self, target, expected):
        child = mp.get_context("fork").Process(target=target, args=(self.root, self.identity))
        child.start()
        child.join(10)
        if child.is_alive():
            child.terminate()
            child.join()
            self.fail("child deadline")
        self.assertEqual(child.exitcode, expected)
        with patch.object(p, "mock_exchange", side_effect=AssertionError("no replay")):
            self.assertEqual(self.invoke()["status"], "hold")

    def test_parent_exit_before_exchange(self):
        self.crash_replay(exit_before_exchange, 17)
        self.assertFalse((self.root / p.RESPONSE).exists())

    def test_parent_exit_after_retention(self):
        self.crash_replay(exit_after_retention, 18)
        self.assertEqual((self.root / p.RESPONSE).read_bytes(), raw(row()))

    def test_timeout_unknown_sticky(self):
        start = time.monotonic()
        r = self.invoke(slow, timeout=.1)
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual(r["reason"], "exchange_deadline")
        self.assertTrue(r["claim_persisted"])
        self.assertFalse(r["fixture_response_retained"])
        self.assertEqual(self.invoke()["status"], "hold")

    def test_child_exit_unknown_sticky(self):
        self.assertEqual(self.invoke(killed)["reason"], "exchange_unknown")
        self.assertEqual(self.invoke()["status"], "hold")

    def test_redirect_not_followed(self):
        r = self.invoke(lambda _: (302, b"redirect"))
        self.assertEqual(r["reason"], "exchange_not_200_or_empty")
        self.assertFalse((self.root / p.RESPONSE).exists())
        self.assertEqual(self.invoke()["status"], "hold")

    def test_oversize_sticky(self):
        r = self.invoke(lambda _: (200, b"x" * (p.CAP + 1)))
        self.assertEqual(r["status"], "hold")
        self.assertFalse(r["fixture_response_retained"])
        self.assertEqual(self.invoke()["status"], "hold")

    def test_full_capacity_bounded_then_strict_review(self):
        data = b"x" * p.CAP
        r = self.invoke(lambda _: (200, data))
        self.assertEqual(r["reason"], "fixture_review_rejected")
        self.assertEqual((self.root / p.RESPONSE).read_bytes(), data)

    def test_nonprimary_response_retained_but_rejected(self):
        data = raw(row(isPrimaryMeterRegion=False))
        r = self.invoke(lambda _: (200, data))
        self.assertEqual(r["reason"], "fixture_review_rejected")
        self.assertEqual((self.root / p.RESPONSE).read_bytes(), data)
        self.assertTrue(r["fixture_response_retained"])

    def test_pagination_not_followed(self):
        r = self.invoke(lambda _: (200, raw(row(), NextPageLink="next")))
        self.assertEqual(r["reason"], "fixture_review_rejected")
        self.assertEqual(self.invoke()["status"], "hold")

    def test_changed_root_pin_blocks_before_exchange(self):
        other = self.root / "other"
        other.mkdir(mode=0o700)
        with patch.object(p, "mock_exchange", side_effect=AssertionError("root mismatch")):
            r = call(other, self.identity)
        self.assertEqual(r["reason"], "fixture_root_identity")
        self.assertFalse((other / claim.SLOT).exists())

    def test_wrong_code_pin_blocks_before_claim(self):
        bad = self.root / "bad"
        bad.write_bytes(b"x" * p.CLAIM_PIN[0])
        self.assertEqual(self.invoke(claim=bad)["reason"], "pin_mismatch")
        self.assertFalse((self.root / claim.SLOT).exists())

    def test_orphan_response_holds_before_exchange(self):
        (self.root / p.RESPONSE).write_bytes(b"orphan")
        self.assertEqual(self.invoke()["reason"], "orphan_response_present")
        self.assertFalse((self.root / claim.SLOT).exists())

    def test_bad_deadline_blocks_before_claim(self):
        self.assertEqual(self.invoke(timeout=21)["reason"], "invalid_fixture_deadline")
        self.assertFalse((self.root / claim.SLOT).exists())
