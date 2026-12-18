import hashlib
import unittest
from authenticode_trust_lifecycle import MockProvider, REQUEST, rehearse, FLAGS
from test_authenticode_file_evidence import Reader, fixture


class LifecycleTests(unittest.TestCase):
    def run_case(self, provider=None, data=None, **kw):
        data = fixture() if data is None else data
        reader = Reader(data)
        provider = provider or MockProvider()
        args = dict(expected_bytes=len(data), expected_sha256=hashlib.sha256(data).hexdigest())
        args.update(kw)
        report = rehearse(reader, provider, **args)
        self.assertEqual(report["decision"], "HOLD")
        for key in FLAGS:
            self.assertIs(report[key], False)
        return report, provider, reader

    def failure(self, provider, reason, events):
        report, p, _ = self.run_case(provider)
        self.assertFalse(report["mock_ready"])
        self.assertEqual(report["reason"], reason)
        self.assertEqual(p.events, events)
        self.assertEqual(report["close_attempted"], "close" in events)

    def test_complete(self):
        r, p, reader = self.run_case()
        self.assertTrue(r["mock_ready"])
        self.assertTrue(r["retained_unchanged"])
        self.assertTrue(r["close_confirmed"])
        self.assertEqual(p.events, ["verify", "observe", "close"])
        self.assertIs(p.binding[0], reader)
        self.assertIs(p.binding[2], REQUEST)
        self.assertEqual(REQUEST["retrieval"], "cache_only")
        self.assertEqual(REQUEST["ui"], "none")

    def test_wrong_hash(self):
        r,p,_ = self.run_case(expected_sha256="f"*64)
        self.assertEqual(r["reason"], "file_pin")
        self.assertEqual(p.events, [])

    def test_invalid_pe(self):
        r,p,_ = self.run_case(data=b"X"*544)
        self.assertFalse(r["mock_ready"])
        self.assertEqual(p.events, [])

    def test_boolean_size(self):
        r,p,_ = self.run_case(expected_bytes=True)
        self.assertEqual(r["reason"], "size")
        self.assertEqual(p.events, [])

    def test_wrong_statuses(self):
        for status in (1, -1, 0x800B0100, False, None, "0"):
            with self.subTest(status=status):
                self.failure(MockProvider(status=status), "mock_status", ["verify", "close"])

    def test_verify_raises(self):
        self.failure(MockProvider(fault="verify"), "mock_provider_failure", ["verify","close"])

    def test_observe_raises(self):
        self.failure(MockProvider(fault="observe"), "mock_provider_failure", ["verify","observe","close"])

    def test_close_raises(self):
        self.failure(MockProvider(fault="close"), "mock_close_unconfirmed", ["verify","observe","close"])

    def test_close_nonzero(self):
        self.failure(MockProvider(close_status=1), "mock_close_unconfirmed", ["verify","observe","close"])

    def test_close_boolean(self):
        self.failure(MockProvider(close_status=False), "mock_close_unconfirmed", ["verify","observe","close"])

    def test_secondary(self):
        self.failure(MockProvider(secondary=1), "mock_signature_scope", ["verify","observe","close"])

    def test_unknown_secondary(self):
        self.failure(MockProvider(secondary=None), "mock_signature_scope", ["verify","observe","close"])

    def test_multiple_signers(self):
        self.failure(MockProvider(signers=2), "mock_signature_scope", ["verify","observe","close"])

    def test_missing_timestamp(self):
        self.failure(MockProvider(timestamps=0), "mock_signature_scope", ["verify","observe","close"])

    def test_catalog(self):
        self.failure(MockProvider(kind="catalog"), "mock_signature_scope", ["verify","observe","close"])

    def test_boolean_count(self):
        self.failure(MockProvider(secondary=False), "mock_signature_scope", ["verify","observe","close"])

    def test_mutated_bytes(self):
        self.failure(MockProvider(mutate="verify_bytes"), "file_changed", ["verify","observe","close"])

    def test_mutated_identity_at_close(self):
        self.failure(MockProvider(mutate="close_identity"), "file_changed", ["verify","observe","close"])

    def test_reuse_denied(self):
        _,p,_ = self.run_case()
        r,p,_ = self.run_case(p)
        self.assertEqual(r["reason"], "synthetic_scope")
        self.assertEqual(p.events, ["verify","observe","close"])

    def test_nonmock_denied(self):
        r = rehearse(Reader(fixture()), object(), expected_bytes=544, expected_sha256="f"*64)
        self.assertEqual(r["reason"], "synthetic_scope")
        self.assertFalse(r["verify_attempted"])


if __name__ == "__main__":
    unittest.main()
