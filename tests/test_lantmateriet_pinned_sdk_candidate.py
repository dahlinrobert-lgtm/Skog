"""SDK-shaped fake only; no accounts, credentials or real network."""
from __future__ import annotations

import copy
import dataclasses
import json
import unittest
from types import SimpleNamespace

from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError

from scripts.lantmateriet_pinned_activation import (
    ActivationConflict, ActivationOutcomeUnknown, ActivationRejected, ApprovalPins,
    Predecessor, activate_pinned,
)
from scripts.lantmateriet_pinned_sdk_candidate import SdkTransportCandidate
from tests import test_lantmateriet_qa_publication_chain as chain
from tests.test_lantmateriet_pinned_activation import FakeTransport, seed, digest, encode

CODE = chain.CODE
POINTER = chain.POINTER
MANIFEST = "deliveries/v1/manifest.json"
PACKAGE = f"deliveries/v1/packages/{CODE}.zip"


class ResponseError(HttpResponseError):
    def __init__(self, status, code):
        super().__init__(message="synthetic SDK response")
        self.status_code, self.error_code = status, code


class Client:
    """Independent SDK call recording and simulated atomic conditional backend."""
    def __init__(self, store=None):
        self.store = {} if store is None else store
        self.calls = []
        self.revision = 0
        self.head_error = self.get_error = self.write_error = None
        self.before_get = self.before_write = None
        self.lost_ack = self.bad_revision = self.short_read = False

    def get_blob_client(self, name):
        return Blob(self, name)

    def put(self, name, raw, metadata=None):
        self.revision += 1
        self.store[name] = dict(data=raw, etag=f'"sdk-{self.revision}"',
                                metadata=metadata or {})
        return self.store[name]

    def record(self, method, name, kwargs):
        self.calls.append((method, name, kwargs.copy()))
        for key in ("retry_total", "retry_connect", "retry_read", "retry_status"):
            if kwargs.get(key) != 0:
                raise AssertionError("retry must be disabled")
        if kwargs.get("retry_to_secondary") is not False:
            raise AssertionError("secondary retry must be disabled")

    @property
    def writes(self):
        return [call for call in self.calls if call[0] == "PUT"]


class Blob:
    def __init__(self, client, name):
        self.c, self.name = client, name

    def get_blob_properties(self, **kw):
        self.c.record("HEAD", self.name, kw)
        if self.c.head_error:
            raise self.c.head_error
        item = self.c.store.get(self.name)
        if item is None:
            raise ResponseError(404, "BlobNotFound")
        return SimpleNamespace(size=len(item["data"]), etag=item["etag"])

    def download_blob(self, **kw):
        self.c.record("GET", self.name, kw)
        if self.c.before_get:
            self.c.before_get(self.name)
        if self.c.get_error:
            raise self.c.get_error
        item = self.c.store.get(self.name)
        if item is None:
            raise ResponseError(404, "BlobNotFound")
        if kw["match_condition"] != MatchConditions.IfNotModified or kw["etag"] != item["etag"]:
            raise ResponseError(412, "ConditionNotMet")
        if kw["offset"] != 0 or kw["length"] != len(item["data"]) or kw["max_concurrency"] != 1:
            raise AssertionError("unexpected range or concurrency")
        raw = item["data"][:-1] if self.c.short_read else item["data"]
        etag = '"different"' if self.c.bad_revision else item["etag"]
        return SimpleNamespace(properties=SimpleNamespace(etag=etag), readall=lambda: raw)

    def upload_blob(self, raw, **kw):
        self.c.record("PUT", self.name, kw)
        if self.c.before_write:
            self.c.before_write(self.name)
        if self.c.write_error:
            raise self.c.write_error
        current = self.c.store.get(self.name)
        if kw["match_condition"] == MatchConditions.IfMissing:
            if kw["overwrite"] or kw["etag"] != "*":
                raise AssertionError("create is not conditional")
            if current is not None:
                raise ResponseError(409, "BlobAlreadyExists")
        elif kw["match_condition"] == MatchConditions.IfNotModified:
            if not kw["overwrite"]:
                raise AssertionError("update is not conditional")
            if current is None or kw["etag"] != current["etag"]:
                raise ResponseError(412, "ConditionNotMet")
        else:
            raise AssertionError("unconditional write")
        if kw["length"] != len(raw) or kw["max_concurrency"] != 1:
            raise AssertionError("unexpected upload size or concurrency")
        item = self.c.put(self.name, raw, kw["metadata"])
        if self.c.lost_ack:
            raise TimeoutError("synthetic acknowledgement loss")
        return {"etag": item["etag"]}


def synthetic(client, version="v1", predecessor=None):
    fixture = FakeTransport()
    pins = seed(fixture, version, predecessor)
    for name, snapshot in fixture.store.items():
        client.put(name, snapshot.raw)
    return pins


def predecessor(client):
    item = client.store[POINTER]
    return Predecessor(json.loads(item["data"])["delivery_id"], digest(item["data"]), item["etag"])


class SdkContractTests(unittest.TestCase):
    def setUp(self):
        self.client = Client()
        self.transport = SdkTransportCandidate(self.client)
        self.pins = synthetic(self.client)

    def test_create_update_and_exact_revision_receipt(self):
        first = activate_pinned(self.transport, self.pins)
        self.assertEqual(first["committed_etag"], self.client.store[POINTER]["etag"])
        prior = copy.deepcopy(self.client.store)
        second = synthetic(self.client, "v2", predecessor(self.client))
        result = activate_pinned(self.transport, second)
        self.assertEqual(result["pointer"]["delivery_id"], "v2")
        self.assertEqual(len(self.client.writes), 2)
        self.assertEqual(self.client.writes[0][2]["match_condition"], MatchConditions.IfMissing)
        self.assertEqual(self.client.writes[1][2]["etag"], first["committed_etag"])
        for name in prior.keys() - {POINTER}:
            self.assertEqual(prior[name], self.client.store[name])

    def test_only_exact_blob_not_found_is_absence(self):
        self.assertIsNone(self.transport.read_snapshot(POINTER, 100))
        for status, code in ((404, "ContainerNotFound"), (403, "AuthorizationFailure"),
                             (404, None), (500, "InternalError")):
            with self.subTest(status=status, code=code):
                self.client.head_error = ResponseError(status, code)
                with self.assertRaises(HttpResponseError):
                    self.transport.read_snapshot(POINTER, 100)
        self.assertEqual(self.client.writes, [])

    def test_mutation_between_head_and_get_rejected(self):
        self.client.before_get = lambda name: self.client.put(name, b"changed")
        with self.assertRaises(HttpResponseError):
            activate_pinned(self.transport, self.pins)
        self.assertEqual(self.client.writes, [])

    def test_get_404_is_not_absence(self):
        self.client.get_error = ResponseError(404, "BlobNotFound")
        with self.assertRaises(HttpResponseError):
            self.transport.read_snapshot(MANIFEST, 262144)
        self.assertEqual(self.client.writes, [])

    def test_size_cap_stops_before_get(self):
        with self.assertRaises(ActivationRejected):
            self.transport.read_snapshot(MANIFEST, 1)
        self.assertEqual([x[0] for x in self.client.calls], ["HEAD"])

    def test_inconsistent_get_revision_and_short_read_rejected(self):
        for attr in ("bad_revision", "short_read"):
            with self.subTest(attr=attr):
                setattr(self.client, attr, True)
                with self.assertRaises(ActivationRejected):
                    activate_pinned(self.transport, self.pins)
                setattr(self.client, attr, False)
        self.assertEqual(self.client.writes, [])

    def test_create_race_single_attempt(self):
        self.client.before_write = lambda name: self.client.put(name, b"winner")
        with self.assertRaises(ActivationConflict):
            activate_pinned(self.transport, self.pins)
        self.assertEqual(len(self.client.writes), 1)
        self.assertEqual(self.client.store[POINTER]["data"], b"winner")

    def test_update_race_single_attempt(self):
        activate_pinned(self.transport, self.pins)
        pins = synthetic(self.client, "v2", predecessor(self.client))
        self.client.before_write = lambda name: self.client.put(name, b"winner")
        with self.assertRaises(ActivationConflict):
            activate_pinned(self.transport, pins)
        self.assertEqual(len(self.client.writes), 2)
        self.assertEqual(self.client.store[POINTER]["data"], b"winner")

    def test_other_409_412_are_unknown_not_definitive_conflict(self):
        for status, code in ((409, "LeaseAlreadyPresent"), (412, "LeaseIdMismatchWithBlobOperation"),
                             (500, "InternalError"), (404, "ContainerNotFound")):
            with self.subTest(status=status, code=code):
                self.client.write_error = ResponseError(status, code)
                before = len(self.client.writes)
                with self.assertRaises(ActivationOutcomeUnknown):
                    activate_pinned(self.transport, self.pins)
                self.assertEqual(len(self.client.writes), before + 1)

    def test_lost_ack_not_retried(self):
        self.client.lost_ack = True
        with self.assertRaises(ActivationOutcomeUnknown):
            activate_pinned(self.transport, self.pins)
        self.assertEqual(len(self.client.writes), 1)
        self.assertIn(POINTER, self.client.store)

    def test_scope_and_strong_etag(self):
        for name in ("../active.json", PACKAGE, MANIFEST):
            with self.subTest(name=name), self.assertRaises(ActivationRejected):
                self.transport.write_pointer_once(name, b"pointer", expected_etag=None)
        for etag in ("*", 'W/"weak"', '"a","b"', "unquoted"):
            with self.subTest(etag=etag), self.assertRaises(ActivationRejected):
                self.transport.write_pointer_once(POINTER, b"pointer", expected_etag=etag)
        self.assertEqual(self.client.calls, [])


class RealSyntheticQaSdkChainTests(unittest.TestCase):
    """Reuse the actual #1839 GPKG/GEOS and create-only publication harness."""

    def setUp(self):
        self.harness = chain.QaPublicationChainTests("test_distinct_generation_switch_and_retained_original")
        self.addCleanup(self.harness.doCleanups)
        self.harness.setUp()
        self.client = Client(self.harness.fake.store)
        self.transport = SdkTransportCandidate(self.client)

    def prepare(self, version, offset=0, old=None):
        stage, raw, original = self.harness.prepare(version, offset)
        self.harness.publish(version, stage, raw)
        # Existing publication fake uses unquoted revisions. Normalize only the
        # newly created fixture objects to SDK-shaped strong ETags for this test.
        for name in (f"deliveries/{version}/manifest.json", f"deliveries/{version}/packages/{CODE}.zip"):
            item = self.client.store[name]
            item["etag"] = '"' + item["etag"] + '"'
        manifest = json.loads(raw)
        return ApprovalPins(CODE, version, digest(raw), digest(encode(manifest["qa_candidate"])),
                            digest(original), len(original), old)

    def test_two_real_qa_generations_and_preserved_history(self):
        first = self.prepare("fixture-v1")
        activate_pinned(self.transport, first)
        before = copy.deepcopy(self.client.store)
        next_pins = self.prepare("fixture-v2", 10, predecessor(self.client))
        result = activate_pinned(self.transport, next_pins)
        self.assertNotEqual(first.package_sha256, next_pins.package_sha256)
        self.assertEqual(result["pointer"]["package_sha256"], next_pins.package_sha256)
        self.assertFalse(result["live_readiness_verified"])
        for name in before.keys() - {POINTER}:
            self.assertEqual(before[name], self.client.store[name])

    def test_actual_qa_manifest_substitution_refused(self):
        first = self.prepare("fixture-v1")
        activate_pinned(self.transport, first)
        old = copy.deepcopy(self.client.store[POINTER])
        pins = self.prepare("fixture-v2", 10, predecessor(self.client))
        name = "deliveries/fixture-v2/manifest.json"
        m = json.loads(self.client.store[name]["data"])
        m["qa_candidate"]["qa"]["total_layer_rows"] += 1
        m["qa_candidate_sha256"] = digest(encode(m["qa_candidate"]))
        self.client.put(name, encode(m))
        with self.assertRaises(ActivationRejected):
            activate_pinned(self.transport, pins)
        self.assertEqual(self.client.store[POINTER], old)
        self.assertEqual(len(self.client.writes), 1)


if __name__ == "__main__":
    unittest.main()
