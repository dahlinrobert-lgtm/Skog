import json
import unittest
from unittest.mock import Mock, patch
from scripts.private_property_synthetic_transport import handle
from scripts.private_property_versioned_index import SyntheticIndexStore

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.verify = Mock(return_value="synthetic-user")
        self.entitled = Mock(return_value=True)
        self.admit = Mock(return_value=True)
        self.store = SyntheticIndexStore("/synthetic-fixture-do-not-read")
        self.body = [b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1}}']
        self.result = {"status":"ambiguous","synthetic":True,"customer_publication":False,
                       "source_attested":False,"national_coverage_verified":False,
                       "candidates":[{"reference":"SYNTHETIC-A","representations":[{"secret":"internal"}]}]}
    def call(self, **kw):
        args = dict(store=self.store, method="POST", content_type="application/json",
                    token="synthetic-token", chunks=self.body, verify=self.verify,
                    entitled=self.entitled, admit=self.admit)
        args.update(kw)
        return handle(**args)
    def test_denials_before_read(self):
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for case, (kw, status) in zip(('missing_token', 'wrong_method', 'wrong_content_type', 'failed_verification', 'not_entitled', 'not_admitted', 'oversize_body', 'duplicate_json_key'),
                        [({"token":None},401),({"method":"GET"},405),
                               ({"content_type":"text/plain"},415),
                               ({"verify":lambda _:None},401),
                               ({"entitled":lambda _:False},403),
                               ({"admit":lambda _:False},429),
                               ({"chunks":[b"x"*4097]},413),
                               ({"chunks":[b'{"a":1,"a":2}']},400)], strict=True):
                with self.subTest(case=case):
                    self.assertEqual(self.call(**kw)[0],status)
            search.assert_not_called()
    def test_verifier_error(self):
        self.verify.side_effect = RuntimeError("private")
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            self.assertEqual(self.call()[0],503)
            search.assert_not_called()
    def test_minimized_response(self):
        with patch("scripts.private_property_synthetic_transport.private_search",return_value=self.result) as search:
            status, headers, body = self.call()
            self.assertEqual(status,200)
            self.assertEqual(headers["cache-control"],"no-store")
            self.assertEqual(json.loads(body)["references"],["SYNTHETIC-A"])
            self.assertNotIn(b"internal",body)
            self.assertNotIn(b"synthetic-token",body)
            search.assert_called_once_with(self.store,json.loads(self.body[0]),offline_authorized=True)
    def test_blocked_never_no_match(self):
        with patch("scripts.private_property_synthetic_transport.private_search",return_value={"status":"blocked","reason":"private"}):
            status, _, body = self.call()
            self.assertEqual(status,503)
            self.assertNotIn(b"private",body)
    def test_unexpected_scope(self):
        self.result["customer_publication"]=True
        with patch("scripts.private_property_synthetic_transport.private_search",return_value=self.result):
            self.assertEqual(self.call()[0],503)
    def test_backend_exception(self):
        with patch("scripts.private_property_synthetic_transport.private_search",side_effect=RuntimeError("secret")):
            self.assertEqual(self.call()[0],503)
    def test_response_limit(self):
        self.result["candidates"]=[{"reference":"x"*256} for _ in range(100)]
        with patch("scripts.private_property_synthetic_transport.private_search",return_value=self.result):
            self.assertEqual(self.call()[0],503)

    def test_strict_scope_prevents_results_from_invalid_backend_flags(self):
        for flag, value in (("source_attested", True), ("national_coverage_verified", True),
                            ("source_attested", None), ("national_coverage_verified", None)):
            with self.subTest(flag=flag, value=value):
                original = self.result[flag]
                self.result[flag] = value
                try:
                    with patch("scripts.private_property_synthetic_transport.private_search", return_value=self.result):
                        status, _, body = self.call()
                    self.assertEqual(status, 503)
                    self.assertNotIn(b"SYNTHETIC-A", body)
                finally:
                    self.result[flag] = original

    def test_duplicate_reference_rejected_without_partial_response(self):
        data = dict(self.result, candidates=[
            {"reference": "SYNTHETIC-A"}, {"reference": "SYNTHETIC-A"}])
        with patch("scripts.private_property_synthetic_transport.private_search", return_value=data):
            status, _, body = self.call()
        self.assertEqual(status, 503)
        self.assertNotIn(b"references", body)

    def test_invalid_json_and_request_scope_denied_before_store(self):
        samples = (
            b'{"designation":{},"debug":true}',
            b'{"designation":[]}',
            b'{"designation": {"kommunkod":"2580"}}',
            b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":1},"extra":1}',
            b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":NaN}}',
            b'{"designation":{"kommunkod":"2580","trakt":"TEST","block":"1","enhet":Infinity}}',
        )
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for sample in samples:
                with self.subTest(body=sample):
                    status, _, body = self.call(chunks=[sample])
                    self.assertEqual(status, 400)
                    self.assertNotIn(b"references", body)
            search.assert_not_called()

    def test_untrusted_chunk_iterators_fail_closed(self):
        def broken():
            yield self.body[0]
            raise OSError("private")
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, _, body = self.call(chunks=broken())
            self.assertEqual(status, 400)
            self.assertNotIn(b"private", body)
            search.assert_not_called()

    def test_bad_backend_shape_fails_closed(self):
        for result in ([], {"status":"candidate"}, dict(self.result, candidates=[None]),
                       dict(self.result, candidates=[{"reference":123}])):
            with self.subTest(result=result):
                with patch("scripts.private_property_synthetic_transport.private_search", return_value=result):
                    status, _, body = self.call()
                self.assertEqual(status, 503)
                self.assertNotIn(b"references", body)

    def test_unsupported_store_denied_before_any_fixture_decision(self):
        verify = Mock(side_effect=AssertionError("verification forbidden"))
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            status, _, body = self.call(store=object(), verify=verify)
        self.assertEqual(status, 503)
        self.assertNotIn(b"references", body)
        verify.assert_not_called()
        search.assert_not_called()

    def test_invalid_component_schema_denied_before_index_read(self):
        valid = {"kommunkod": "2580", "trakt": "TEST", "block": "1", "enhet": 1}
        samples = (
            dict(valid, kommunkod="25/0"),
            dict(valid, enhet=True),
            dict(valid, enhet=-1),
            dict(valid, trakt="   "),
            dict(valid, trakt="X"*201),
            dict(valid, block=8),
        )
        with patch("scripts.private_property_synthetic_transport.private_search") as search:
            for designation in samples:
                with self.subTest(designation=designation):
                    payload = json.dumps({"designation": designation}).encode()
                    status, _, body = self.call(chunks=[payload])
                    self.assertEqual(status, 400)
                    self.assertNotIn(b"references", body)
            search.assert_not_called()

    def test_missing_auth_callbacks_fail_closed_without_index_read(self):
        for callback in ("verify", "entitled", "admit"):
            with self.subTest(callback=callback):
                with patch("scripts.private_property_synthetic_transport.private_search") as search:
                    status, headers, body = self.call(**{callback: None})
                self.assertEqual(status, 503)
                self.assertEqual(headers["cache-control"], "no-store")
                self.assertNotIn(b"references", body)
                search.assert_not_called()

    def test_truthy_nonboolean_entitlement_and_admission_are_denied(self):
        for callback in ("entitled", "admit"):
            for payload in (1, "yes", {"allow": True}, [True]):
                with self.subTest(callback=callback, payload=payload):
                    with patch("scripts.private_property_synthetic_transport.private_search") as search:
                        status, _, body = self.call(**{callback: lambda _: payload})
                    self.assertEqual(status, 403 if callback == "entitled" else 429)
                    self.assertNotIn(b"references", body)
                    search.assert_not_called()

    def test_invalid_identity_shape_is_denied_before_private_search(self):
        for subject in (None, 42, True, "", "x" * 257, {"id": "test"}):
            with self.subTest(subject=subject):
                with patch("scripts.private_property_synthetic_transport.private_search") as search:
                    status, _, body = self.call(verify=lambda _: subject)
                self.assertEqual(status, 401)
                self.assertNotIn(b"references", body)
                search.assert_not_called()

    def test_callback_faults_are_not_leaked_to_response(self):
        for callback in ("verify", "entitled", "admit"):
            with self.subTest(callback=callback):
                def faulty(_):
                    raise RuntimeError("sensitive-secret-should-not-leak")
                with patch("scripts.private_property_synthetic_transport.private_search") as search:
                    status, _, body = self.call(**{callback: faulty})
                self.assertEqual(status, 503)
                self.assertNotIn(b"sensitive-secret-should-not-leak", body)
                search.assert_not_called()
