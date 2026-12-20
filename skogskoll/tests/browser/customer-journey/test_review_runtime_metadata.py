"""Artificial metadata only; no provider contact."""
import copy
import json
import unittest
from unittest.mock import patch

from review_runtime_metadata import (review, digest, TAG, REGISTRY, RELEASE,
                                     INDEX_TYPES, MANIFEST_FOR, MAX_BYTES)


def raw(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


def fixtures():
    mt = MANIFEST_FOR[INDEX_TYPES[0]]
    def desc(media, c):
        return dict(mediaType=media, size=123, digest="sha256:" + c * 64)
    child = raw(dict(schemaVersion=2, mediaType=mt,
                     config=desc("application/vnd.oci.image.config.v1+json", "a"),
                     layers=[desc("application/vnd.oci.image.layer.v1.tar+gzip", "b")]))
    index = raw(dict(schemaVersion=2, mediaType=INDEX_TYPES[0], manifests=[
        dict(mediaType=mt, size=len(child), digest=digest(child),
             platform=dict(os="linux", architecture="amd64"))]))
    release = raw(dict(info=dict(name="playwright", version="1.66.0", yanked=False,
                                 requires_python=">=3.9", requires_dist=["fixture-dep==1"]),
                       urls=[dict(filename="playwright-1.66.0-py3-none-manylinux1_x86_64.whl",
                                  packagetype="bdist_wheel", yanked=False, size=100,
                                  digests=dict(sha256="c"*64))]))
    return [dict(url=url, method="GET", status=200, media_type=media,
                 content_digest=digest(body) if i < 2 else None,
                 start_ms=i*100, end_ms=i*100+100, body=body,
                 redirected=False, credentials=False, retried=False)
            for i, (url, media, body) in enumerate([
                (TAG, INDEX_TYPES[0], index), (REGISTRY+digest(child), mt, child),
                (RELEASE, "application/json", release)])]


def change_json(rows, i, mutate):
    obj = json.loads(rows[i]["body"])
    mutate(obj)
    rows[i]["body"] = raw(obj)
    if i < 2:
        rows[i]["content_digest"] = digest(rows[i]["body"])


class ReviewTests(unittest.TestCase):
    def assert_hold(self, rows, reason):
        result = review(rows)
        self.assertEqual(result["status"], "hold")
        self.assertEqual(result["metadata_status"], "unverified")
        self.assertEqual(result["reason"], reason)
        self.assertFalse(result["execution_authorized"])
        self.assertFalse(result["acquisition_authorized"])

    def test_positive_stays_hold_and_offline(self):
        with patch("socket.socket", side_effect=AssertionError), patch("socket.getaddrinfo", side_effect=AssertionError):
            result = review(fixtures())
        self.assertEqual(result["metadata_status"], "consistent")
        self.assertEqual(result["reviewed_responses"], 3)
        self.assertEqual(result["declared_layer_bytes"], 123)
        for key in ("transport_verified", "provenance_verified", "dependency_closure_verified",
                    "acquisition_authorized", "execution_authorized"):
            self.assertIs(result[key], False)
        self.assertEqual(result["status"], "hold")

    def test_count(self):
        for rows in ([], fixtures()[:2], fixtures()+fixtures()[:1]):
            self.assert_hold(rows, "observation_count")

    def test_scope_and_fail_position(self):
        for i in range(3):
            for key, value in (("url", "https://example.invalid"), ("method", "POST"),
                               ("redirected", True), ("credentials", True), ("retried", True)):
                rows = fixtures()
                rows[i][key] = value
                self.assert_hold(rows, "request_scope")
                self.assertEqual(review(rows)["reviewed_responses"], i)

    def test_http_and_media(self):
        for i in range(3):
            for status in (301, 401, 404, 429, 500, True):
                rows = fixtures()
                rows[i]["status"] = status
                self.assert_hold(rows, "http_status")
            rows = fixtures()
            rows[i]["media_type"] = "text/html"
            self.assert_hold(rows, "media_type")

    def test_time_and_bytes(self):
        rows = fixtures()
        rows[0]["end_ms"] = 30001
        self.assert_hold(rows, "time_bounds")
        rows = fixtures()
        rows[2]["start_ms"] = 119999
        rows[2]["end_ms"] = 120001
        self.assert_hold(rows, "time_bounds")
        rows = fixtures()
        rows[2]["body"] = b"x"*MAX_BYTES
        self.assert_hold(rows, "byte_bounds")

    def test_digest_and_child(self):
        rows = fixtures()
        rows[0]["body"] += b" "
        self.assert_hold(rows, "registry_digest")
        rows = fixtures()
        change_json(rows, 1, lambda obj: obj.update(extra=1))
        self.assert_hold(rows, "child_binding")

    def test_platform(self):
        rows = fixtures()
        change_json(rows, 0, lambda obj: obj["manifests"].append(copy.deepcopy(obj["manifests"][0])))
        self.assert_hold(rows, "platform_count")
        rows = fixtures()
        change_json(rows, 0, lambda obj: obj["manifests"][0].update(urls=["https://example.invalid"]))
        self.assert_hold(rows, "invalid_descriptor")
        rows = fixtures()
        change_json(rows, 0, lambda obj: obj["manifests"][0]["platform"].update(variant="v2"))
        self.assert_hold(rows, "platform_ambiguous")

    def test_docker_manifest_and_layer_schema(self):
        rows = fixtures()
        mt = MANIFEST_FOR[INDEX_TYPES[1]]
        obj = json.loads(rows[1]["body"])
        obj["mediaType"] = mt
        obj["config"]["mediaType"] = "application/vnd.docker.container.image.v1+json"
        obj["layers"][0]["mediaType"] = "application/vnd.docker.image.rootfs.diff.tar.gzip"
        def bind_child():
            rows[1].update(body=raw(obj), media_type=mt)
            rows[1]["content_digest"] = digest(rows[1]["body"])
            rows[1]["url"] = REGISTRY + rows[1]["content_digest"]
            def update(index):
                index["mediaType"] = INDEX_TYPES[1]
                index["manifests"][0].update(mediaType=mt, size=len(rows[1]["body"]),
                                             digest=rows[1]["content_digest"])
            change_json(rows, 0, update)
            rows[0]["media_type"] = INDEX_TYPES[1]
        bind_child()
        self.assertEqual(review(rows)["metadata_status"], "consistent")
        obj["layers"][0]["urls"] = ["https://example.invalid"]
        bind_child()
        self.assert_hold(rows, "invalid_descriptor")
        del obj["layers"][0]["urls"]
        obj["layers"] = []
        bind_child()
        self.assert_hold(rows, "manifest_schema")

    def test_release_identity_and_wheel(self):
        for key, value in (("version", "1.0"), ("yanked", True), ("requires_dist", [])):
            rows = fixtures()
            change_json(rows, 2, lambda obj: obj["info"].update({key:value}))
            self.assert_hold(rows, "release_identity")
        rows = fixtures()
        change_json(rows, 2, lambda obj: obj["urls"][0].update(digests={"sha256":"bad"}))
        self.assert_hold(rows, "wheel_metadata")
        rows = fixtures()
        change_json(rows, 2, lambda obj: obj["urls"].append(copy.deepcopy(obj["urls"][0])))
        self.assert_hold(rows, "wheel_count")

    def test_duplicate_json_and_sanitized_output(self):
        rows = fixtures()
        rows[2]["body"] = b'{"a":"PRIVATE_FIXTURE","a":2}'
        self.assert_hold(rows, "duplicate_json_key")
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(review(rows)))


if __name__ == "__main__":
    unittest.main()
