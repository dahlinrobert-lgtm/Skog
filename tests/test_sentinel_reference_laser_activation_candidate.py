import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts import sentinel_reference_laser_activation_candidate as a
from scripts import sentinel_reference_laser_composed as composed
from scripts import sentinel_reference_laser_https_transport as transport

NOW = dt.datetime(2026, 12, 19, 0, 0, tzinfo=dt.timezone.utc)
CODE = "a"*64


def record(**changes):
    value={"intent":a.INTENT,"owner_confirmed":True,"activation_sha256":CODE,
           "dependency_sha256":a.PINS,"expires_utc":"2026-12-19T01:00:00Z"}
    value.update(changes)
    return json.dumps(value).encode()


def fake_worker(index, deadline, *, nonce):
    service=({"service":"tree_height","status":"schema_observed","band_count":1,"signed_16_bit":True,
              "one_unit_pixel_size":True} if index==0 else
             {"service":"scan_date","status":"schema_observed","layer_count":1,"layer_zero_present":True})
    return {"contract":a.CONTRACT,"index":index,"nonce":nonce,
            "receipt":transport._result("schema_observed",service=service)}


class ActivationTests(unittest.TestCase):
    def assert_no_authority(self, result):
        for flag in a.FLAGS:
            self.assertIs(result[flag],False)

    def test_exact_record(self):
        raw=record()
        self.assertTrue(a._parse_approval(raw,a._digest(raw),CODE,NOW))

    def test_digest_and_size(self):
        for raw,digest in ((record(),"b"*64),(b"x"*(a.MAX_RECORD+1),"b"*64),(record(),"A"*64)):
            with self.assertRaisesRegex(a.Stop,"approval_digest"):
                a._parse_approval(raw,digest,CODE,NOW)

    def test_record_mutation(self):
        for changes in ({"owner_confirmed":1},{"owner_confirmed":False},{"intent":"other"},
                        {"activation_sha256":"b"*64},{"dependency_sha256":{}},{"extra":True}):
            raw=record(**changes)
            with self.assertRaisesRegex(a.Stop,"approval_record"):
                a._parse_approval(raw,a._digest(raw),CODE,NOW)

    def test_duplicate_keys(self):
        raw=record()[:-1]+b',"owner_confirmed":true}'
        with self.assertRaisesRegex(a.Stop,"approval_record"):
            a._parse_approval(raw,a._digest(raw),CODE,NOW)

    def test_expiry(self):
        for expiry in ("2026-12-19T00:00:00Z","2026-12-19T02:00:01Z"):
            raw=record(expires_utc=expiry)
            with self.assertRaisesRegex(a.Stop,"approval_expiry"):
                a._parse_approval(raw,a._digest(raw),CODE,NOW)
        raw=record(expires_utc="invalid")
        with self.assertRaisesRegex(a.Stop,"approval_record"):
            a._parse_approval(raw,a._digest(raw),CODE,NOW)

    def test_marker_create_once(self):
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/"consumed"
            a._consume_marker(marker)
            self.assertEqual(marker.read_bytes(),b"consumed\n")
            with self.assertRaisesRegex(a.Stop,"approval_already_consumed"):
                a._consume_marker(marker)
            self.assertEqual(marker.read_bytes(),b"consumed\n")

    def test_code_pins_and_extra_file(self):
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d).resolve()
            original=Path(a.__file__).parent
            for name in (*a.PINS,Path(a.__file__).name):
                (directory/name).write_bytes((original/name).read_bytes())
            self.assertEqual(a._verify_code(directory,Path(a.__file__).name),
                             a._digest(Path(a.__file__).read_bytes()))
            (directory/"extra.py").write_text("extra")
            with self.assertRaisesRegex(a.Stop,"code_directory_contract"):
                a._verify_code(directory,Path(a.__file__).name)
            (directory/"extra.py").unlink()
            pinned = directory/next(iter(a.PINS))
            original_bytes = pinned.read_bytes()
            self.assertNotIn(b"\r\n", original_bytes)
            # Never normalize CRLF to make a modified file pass the raw-byte pin.
            pinned.write_bytes(original_bytes.replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(a.Stop,"code_digest"):
                a._verify_code(directory,Path(a.__file__).name)
            pinned.write_bytes(original_bytes)
            self.assertEqual(a._verify_code(directory,Path(a.__file__).name),
                             a._digest(Path(a.__file__).read_bytes()))
            pinned.write_bytes(b"tamper")
            with self.assertRaisesRegex(a.Stop,"code_digest"):
                a._verify_code(directory,Path(a.__file__).name)

    def test_plan_fake_spawned_worker(self):
        result=a._run_plan(transport._supervise,fake_worker,composed)
        self.assertEqual(result["status"],"live_root_schema_observed")
        self.assertEqual(result["request_attempts_upper_bound"],2)
        self.assertEqual([x["service"] for x in result["services"]],["tree_height","scan_date"])
        self.assert_no_authority(result)

    def test_first_error_stops(self):
        calls=[]
        def supervisor(worker,index,seconds):
            calls.append(index)
            return transport._result("blocked","deadline")
        result=a._run_plan(supervisor,fake_worker,composed)
        self.assertEqual((result["reason"],result["request_attempts_upper_bound"]),("deadline",1))
        self.assertEqual(calls,[0])
        self.assert_no_authority(result)

    def test_owner_http_status_receipt_is_ambiguous_and_stops_first_root(self):
        # Reproduce the sanitized owner outcome entirely with injected I/O.
        # Neither a specific HTTP code nor a response body can be recovered
        # from this historical receipt; even redirects are not followed.
        import time

        for status in (201, 206, 301, 302, 307, 308, 400, 401, 403, 404,
                       405, 410, 429, 500, 502, 503, 504):
            with self.subTest(status=status):
                dispatches = []
                exchanges = []
                requests = []
                closed = []

                class Response:
                    def getheaders(self):
                        raise AssertionError("non-200 headers must not be inspected")

                    def read(self, size):
                        raise AssertionError("non-200 body must not be read")

                    def close(self):
                        closed.append("response")

                class Connection:
                    def __init__(self):
                        self.sock = self

                    def connect(self):
                        pass

                    def settimeout(self, timeout):
                        pass

                    def request(self, method, path, headers):
                        requests.append((method, path))

                    def getresponse(self):
                        response = Response()
                        response.status = status
                        return response

                    def close(self):
                        closed.append("connection")

                def factory(host, port, **kwargs):
                    exchanges.append((host, port))
                    return Connection()

                def worker(index, deadline, *, nonce):
                    return {"contract": a.CONTRACT, "index": index, "nonce": nonce,
                            "receipt": transport._exchange(index, deadline, factory)}

                def supervisor(call, index, seconds):
                    dispatches.append(index)
                    return call(index, time.monotonic() + 5)

                result = a._run_plan(supervisor, worker, composed)
                self.assertEqual(result, {
                    "actual_historical_coverage_verified": False,
                    "actual_reference_verified": False,
                    "approval_consumed": True,
                    "model_evaluation_authorized": False,
                    "reason": "http_status",
                    "request_attempts_upper_bound": 1,
                    "services": [],
                    "status": "blocked",
                })
                self.assertEqual(dispatches, [0])
                self.assertEqual(exchanges, [("geodata.skogsstyrelsen.se", 443)])
                self.assertEqual(requests, [
                    ("GET", "/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json")])
                self.assertEqual(closed, ["response", "connection"])

    def test_second_error_partial_not_complete(self):
        def supervisor(worker,index,seconds):
            return worker(index,0) if index==0 else transport._result("blocked","http_status")
        result=a._run_plan(supervisor,fake_worker,composed)
        self.assertEqual((result["status"],result["reason"],result["request_attempts_upper_bound"]),
                         ("blocked","http_status",2))
        self.assertEqual(len(result["services"]),1)
        self.assert_no_authority(result)

    def test_untrusted_receipt(self):
        for field,value in (("contract","synthetic"),("index",True),("nonce","replay")):
            def supervisor(worker,index,seconds):
                raw=worker(index,0); raw[field]=value
                return raw
            result=a._run_plan(supervisor,fake_worker,composed)
            self.assertEqual((result["reason"],result["request_attempts_upper_bound"]),("untrusted_receipt",1))
            self.assert_no_authority(result)

    def test_cli_no_approval(self):
        for args in ([],["--confirm-live"],[a.CONFIRM,"incorrect"]):
            result=subprocess.run([sys.executable,"-I","-S","-B",a.__file__,*args],capture_output=True,timeout=5)
            self.assertEqual(result.returncode,2)
            payload=json.loads(result.stdout)
            self.assertEqual(payload["request_attempts_upper_bound"],0)
            self.assertFalse(payload["approval_consumed"])
            self.assertEqual(payload["reason"],"confirmation_required")
            self.assert_no_authority(payload)


if __name__ == "__main__":
    unittest.main()
