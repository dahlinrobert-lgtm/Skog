import hashlib
import unittest
from authenticode_policy import Hold
from authenticode_trust_lifecycle import FLAGS
from authenticode_provider_borrow import MockBorrow, fixture_state, rehearse, MAX_CERT, signer
from test_authenticode_file_evidence import Reader, fixture


class BorrowTests(unittest.TestCase):
    def run_case(self, provider=None, **kw):
        provider = provider if provider is not None else MockBorrow()
        data = fixture()
        args = dict(expected_bytes=len(data), expected_sha256=hashlib.sha256(data).hexdigest())
        args.update(kw)
        result = rehearse(Reader(data), provider, **args)
        self.assertEqual(result["decision"], "HOLD")
        for flag in FLAGS:
            self.assertIs(result[flag], False)
        if not result["copied"]:
            self.assertNotIn("mock_evidence", result)
        return result

    def reject(self, provider, reason, events=("verify", "read", "close")):
        result = self.run_case(provider)
        self.assertFalse(result["copied"])
        self.assertEqual(result["reason"], reason)
        self.assertEqual(provider.events, list(events))
        self.assertEqual(result["close_attempted"], "close" in events)

    def test_complete(self):
        p = MockBorrow()
        r = self.run_case(p)
        self.assertTrue(r["copied"])
        self.assertTrue(r["close_confirmed"])
        self.assertTrue(r["retained_unchanged"])
        self.assertEqual(r["mock_evidence"]["primary_mock_digests"][0],
                         (22, hashlib.sha256(b"synthetic primary leaf").hexdigest()))
        self.assertEqual(p.events, ["verify", "read", "close"])
        self.assertIsNone(p.value)
        self.assertIsNone(p.state)
        self.assertIsNone(p.owner)

    def test_wrong_state_and_handle(self):
        p, h, state = MockBorrow(), object(), object()
        p.verify(h, state)
        for args in ((h, object()), (object(), state)):
            with self.assertRaises(Hold):
                p.read(*args)
        self.assertEqual(p.close(h, state), 0)
        with self.assertRaises(Hold):
            p.read(h, state)
        with self.assertRaises(Hold):
            p.close(h, state)

    def test_reuse(self):
        p = MockBorrow()
        self.assertTrue(self.run_case(p)["copied"])
        r = self.run_case(p)
        self.assertEqual(r["reason"], "synthetic_scope")
        self.assertFalse(r["close_attempted"])
        self.assertEqual(p.events, ["verify", "read", "close"])

    def test_wrong_pin(self):
        r = self.run_case(expected_sha256="f"*64)
        self.assertEqual(r["reason"], "file_pin")
        self.assertFalse(r["close_attempted"])

    def test_boolean_status(self):
        self.reject(MockBorrow(status=False), "mock_status", ("verify", "close"))

    def test_verify_fault(self):
        self.reject(MockBorrow(fault="verify"), "mock_failure", ("verify", "close"))

    def test_read_fault(self):
        self.reject(MockBorrow(fault="read"), "mock_failure")

    def test_close_fault(self):
        self.reject(MockBorrow(fault="close"), "mock_close_unconfirmed")

    def test_close_nonzero(self):
        self.reject(MockBorrow(close_status=1), "mock_close_unconfirmed")

    def test_close_boolean(self):
        self.reject(MockBorrow(close_status=False), "mock_close_unconfirmed")

    def test_changed_bytes(self):
        self.reject(MockBorrow(fault="mutate_at_close"), "file_changed")

    def test_selection(self):
        for key, value in (("signature_index", 1), ("secondary", None), ("secondary", False)):
            with self.subTest(key=key, value=value):
                d = fixture_state()
                d[key] = value
                self.reject(MockBorrow(d), "signature_selection")

    def test_top_level_counts(self):
        for count in (0, 2, True, 999999):
            with self.subTest(count=count):
                d = fixture_state()
                d["count"] = count
                self.reject(MockBorrow(d), "bounded_count")

    def test_chain_count_mismatch(self):
        d = fixture_state()
        d["signers"][0]["count"] = 3
        self.reject(MockBorrow(d), "bounded_count")

    def test_chain_cap(self):
        d = fixture_state()
        d["signers"][0].update(count=9, chain=(b"x",)*9)
        self.reject(MockBorrow(d), "bounded_count")

    def test_invalid_cert(self):
        for raw in (b"", b"x"*(MAX_CERT+1), bytearray(b"mock"), None):
            with self.subTest(raw_type=type(raw)):
                d = fixture_state()
                d["signers"][0].update(count=1, chain=(raw,))
                self.reject(MockBorrow(d), "certificate_scope")

    def test_duplicate_cert(self):
        d = fixture_state()
        d["signers"][0].update(count=2, chain=(b"x", b"x"))
        self.reject(MockBorrow(d), "duplicate_certificate")

    def test_missing_counter(self):
        d = fixture_state()
        d["signers"][0].update(counters_count=0, counters=())
        self.reject(MockBorrow(d), "bounded_count")

    def test_nested_counter(self):
        d = fixture_state()
        d["signers"][0]["counters"][0].update(counters_count=1, counters=(signer((b"x",)),))
        self.reject(MockBorrow(d), "bounded_count")

    def test_wrong_role_error(self):
        for key, value in (("kind", "primary"), ("error", 1), ("error", False)):
            with self.subTest(key=key, value=value):
                d = fixture_state()
                d["signers"][0]["counters"][0][key] = value
                self.reject(MockBorrow(d), "signer_role_or_error")

    def test_leaf_alias(self):
        d = fixture_state()
        d["signers"][0]["counters"][0]["chain"] = (d["signers"][0]["chain"][0], b"root")
        self.reject(MockBorrow(d), "leaf_alias")

    def test_extra_fields(self):
        d = fixture_state()
        d["native_verified"] = True
        self.reject(MockBorrow(d), "fields")

    def test_nonmock_denied(self):
        self.assertEqual(self.run_case(object())["reason"], "synthetic_scope")


if __name__ == "__main__":
    unittest.main()
