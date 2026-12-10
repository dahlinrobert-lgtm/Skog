from __future__ import annotations

import hashlib
import io
import tempfile
import unittest
from pathlib import Path

from scripts.lantmateriet_bounded_readonly_download import (
    build_download_plan,
    execute_ephemeral_download_plan,
)


def inventory(payload: bytes = b"synthetic zip bytes"):
    return {
        "status": "complete",
        "item_count": 2,
        "items": [
            {
                "item_id": code,
                "collection_id": "fastighetsindelning-2026.12",
                "updated": "2026-12-06T00:00:00Z",
                "assets": [{
                    "key": "data",
                    "href": f"https://downloads.example.test/{code}.zip",
                    "type": "application/zip",
                    "roles": ["data"],
                    "file_size": len(payload),
                    "checksum": hashlib.sha256(payload).hexdigest(),
                }],
            }
            for code in ("2580", "2582")
        ],
    }


class FakeResponse:
    def __init__(self, payload: bytes, *, content_length: int | None = None):
        self.payload = io.BytesIO(payload)
        self.status = 200
        declared_length = len(payload) if content_length is None else content_length
        self.headers = {"Content-Length": str(declared_length)}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        return self.payload.read(size)


class FakeOpener:
    def __init__(self, payload: bytes, *, content_length: int | None = None):
        self.payload = payload
        self.content_length = content_length
        self.urls = []

    def open(self, request, timeout):
        self.urls.append(request.full_url)
        if timeout != 60:
            raise AssertionError("unexpected network timeout")
        return FakeResponse(self.payload, content_length=self.content_length)


class BoundedReadOnlyDownloadTests(unittest.TestCase):
    def make_plan(self, value=None, **kwargs):
        return build_download_plan(
            value or inventory(),
            expected_codes=["2580", "2582"],
            selected_codes=["2580", "2582"],
            allowed_hosts={"downloads.example.test"},
            **kwargs,
        )

    def test_exact_inventory_builds_two_package_plan(self):
        plan = self.make_plan()
        self.assertEqual([item["municipality_code"] for item in plan], ["2580", "2582"])
        self.assertEqual(sum(item["expected_bytes"] for item in plan), len(b"synthetic zip bytes") * 2)

    def test_incomplete_or_partial_inventory_fails_closed(self):
        value = inventory()
        value["status"] = "partial"
        with self.assertRaisesRegex(ValueError, "not explicitly complete"):
            self.make_plan(value)

    def test_inventory_must_cover_exact_expected_code_set(self):
        value = inventory()
        value["items"].pop()
        value["item_count"] = 1
        with self.assertRaisesRegex(ValueError, "does not exactly cover"):
            self.make_plan(value)

    def test_non_allowlisted_host_fails_closed(self):
        value = inventory()
        value["items"][0]["assets"][0]["href"] = "https://other.example.test/2580.zip"
        with self.assertRaisesRegex(ValueError, "not allowlisted"):
            self.make_plan(value)

    def test_non_default_https_port_fails_closed(self):
        value = inventory()
        value["items"][0]["assets"][0]["href"] = "https://downloads.example.test:8443/2580.zip"
        with self.assertRaisesRegex(ValueError, "default HTTPS port"):
            self.make_plan(value)

    def test_non_https_asset_fails_closed(self):
        value = inventory()
        value["items"][0]["assets"][0]["href"] = "http://downloads.example.test/2580.zip"
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            self.make_plan(value)

    def test_exactly_one_data_asset_required(self):
        value = inventory()
        value["items"][0]["assets"].append(dict(value["items"][0]["assets"][0], key="extra"))
        with self.assertRaisesRegex(ValueError, "exactly one data asset"):
            self.make_plan(value)

    def test_package_and_total_byte_ceilings_are_enforced(self):
        with self.assertRaisesRegex(ValueError, "max_package_bytes"):
            self.make_plan(max_package_bytes=4)
        with self.assertRaisesRegex(ValueError, "max_total_bytes"):
            self.make_plan(max_total_bytes=20)

    def test_unsupported_declared_checksum_fails_closed(self):
        value = inventory()
        value["items"][0]["assets"][0]["checksum"] = "md5:abcd"
        with self.assertRaisesRegex(ValueError, "unsupported STAC checksum"):
            self.make_plan(value)

    def test_download_is_hashed_validated_and_stays_in_temp_directory(self):
        payload = b"synthetic zip bytes"
        plan = self.make_plan()
        with tempfile.TemporaryDirectory() as temp:
            opener = FakeOpener(payload)
            result = execute_ephemeral_download_plan(
                plan,
                destination=Path(temp),
                max_package_bytes=1024,
                opener=opener,
                validator=lambda path: {"status": "complete", "name": path.name},
            )
            self.assertEqual(len(result), 2)
            self.assertEqual(result[0]["sha256"], hashlib.sha256(payload).hexdigest())
            self.assertEqual(result[0]["validation"]["status"], "complete")
            self.assertEqual(len(opener.urls), 2)
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()), ["2580.zip", "2582.zip"])

    def test_download_size_mismatch_fails_closed(self):
        plan = self.make_plan()
        expected_bytes = plan[0]["expected_bytes"]
        with tempfile.TemporaryDirectory() as temp:
            # The server declares the STAC size but sends a truncated body.
            # This reaches the streamed byte-count check rather than the
            # independent Content-Length header check.
            opener = FakeOpener(b"short", content_length=expected_bytes)
            with self.assertRaisesRegex(RuntimeError, "byte count differs"):
                execute_ephemeral_download_plan(
                    plan,
                    destination=Path(temp),
                    max_package_bytes=1024,
                    opener=opener,
                    validator=lambda _path: {"status": "complete"},
                )

    def test_http_content_length_mismatch_fails_closed_before_body_read(self):
        plan = self.make_plan()
        with tempfile.TemporaryDirectory() as temp:
            opener = FakeOpener(b"short")
            with self.assertRaisesRegex(RuntimeError, "Content-Length differs"):
                execute_ephemeral_download_plan(
                    plan,
                    destination=Path(temp),
                    max_package_bytes=1024,
                    opener=opener,
                    validator=lambda _path: {"status": "complete"},
                )

    def test_validator_failure_fails_closed(self):
        payload = b"synthetic zip bytes"
        plan = self.make_plan()
        with tempfile.TemporaryDirectory() as temp:
            opener = FakeOpener(payload)
            with self.assertRaisesRegex(RuntimeError, "did not return complete"):
                execute_ephemeral_download_plan(
                    plan,
                    destination=Path(temp),
                    max_package_bytes=1024,
                    opener=opener,
                    validator=lambda _path: {"status": "failed"},
                )

    def test_exact_inventory_supports_eleven_package_group(self):
        payload = b"synthetic zip bytes"
        codes = [f"{value:04d}" for value in range(10, 21)]
        value = {
            "status": "complete",
            "item_count": len(codes),
            "items": [
                {
                    "item_id": code,
                    "collection_id": "fastighetsindelning-2026.12",
                    "updated": "2026-12-06T00:00:00Z",
                    "assets": [{
                        "key": "data",
                        "href": f"https://downloads.example.test/{code}.zip",
                        "type": "application/zip",
                        "roles": ["data"],
                        "file_size": len(payload),
                        "checksum": hashlib.sha256(payload).hexdigest(),
                    }],
                }
                for code in codes
            ],
        }
        plan = build_download_plan(
            value,
            expected_codes=codes,
            selected_codes=codes,
            allowed_hosts={"downloads.example.test"},
        )
        self.assertEqual(len(plan), 11)
        self.assertEqual([item["municipality_code"] for item in plan], codes)

    def test_selection_above_eleven_is_rejected(self):
        codes = [f"{value:04d}" for value in range(10, 22)]
        value = {
            "status": "complete",
            "item_count": len(codes),
            "items": [
                {
                    "item_id": code,
                    "collection_id": "fastighetsindelning-2026.12",
                    "updated": "2026-12-06T00:00:00Z",
                    "assets": [{
                        "key": "data",
                        "href": f"https://downloads.example.test/{code}.zip",
                        "type": "application/zip",
                        "roles": ["data"],
                        "file_size": 1,
                        "checksum": None,
                    }],
                }
                for code in codes
            ],
        }
        with self.assertRaisesRegex(ValueError, "between one and 11"):
            build_download_plan(
                value,
                expected_codes=codes,
                selected_codes=codes,
                allowed_hosts={"downloads.example.test"},
            )


if __name__ == "__main__":
    unittest.main()
