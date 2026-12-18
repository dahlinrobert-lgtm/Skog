import json
import multiprocessing
import subprocess
import sys
import time
import unittest

from scripts import sentinel_reference_laser_composed as m
from scripts import sentinel_reference_laser_https_transport as transport


def markers():
    ctx = multiprocessing.get_context("spawn")
    return (ctx.Event(), ctx.Event())


def good_envelope(worker, index, seconds):
    service = ({"service":"tree_height", "status":"schema_observed", "band_count":1,
                "signed_16_bit":True, "one_unit_pixel_size":True} if index == 0 else
               {"service":"scan_date", "status":"schema_observed", "layer_count":1,
                "layer_zero_present":True})
    return {"contract":m.CONTRACT,"index":index,"nonce":worker.keywords["nonce"],
            "receipt":transport._result("schema_observed", service=service)}


class ComposedTests(unittest.TestCase):
    def assert_safe(self, result):
        self.assertEqual(result["network_requests"],0)
        self.assertIs(result["live_execution_authorized"],False)
        for key in m.FLAGS:
            self.assertIs(result[key],False)
        self.assertNotIn("PRIVATE_FIXTURE",json.dumps(result))
        self.assertNotIn("nonce",json.dumps(result))

    def test_two_real_spawned_fake_exchanges(self):
        result=m.rehearse()
        self.assertEqual(result["status"],"synthetic_transport_complete")
        self.assertEqual(result["synthetic_workers_started"],2)
        self.assertEqual([x["service"] for x in result["services"]],["tree_height","scan_date"])
        self.assert_safe(result)

    def test_first_failure_prevents_second(self):
        for scenario,reason in (("tls_error","transport_error"),("redirect","http_status"),
                                ("short_body","body_length"),("arcgis_error","arcgis_error")):
            result=m.rehearse((scenario,"ok"))
            self.assertEqual((result["status"],result["reason"],result["synthetic_workers_started"]),
                             ("blocked",reason,1))
            self.assertEqual(result["services"],[])
            self.assert_safe(result)

    def test_second_failure_preserves_first_observation_only(self):
        result=m.rehearse(("ok","short_body"))
        self.assertEqual((result["status"],result["reason"],result["synthetic_workers_started"]),
                         ("blocked","body_length",2))
        self.assertEqual([x["service"] for x in result["services"]],["tree_height"])
        self.assert_safe(result)

    def test_simulated_stalls_reached_and_reaped(self):
        for stage in sorted(m.TIMEOUT_STAGES):
            with self.subTest(stage=stage):
                reached=markers()
                before=set(p.pid for p in multiprocessing.active_children())
                begin=time.monotonic()
                result=m._compose((stage,"ok"),2,transport._supervise,reached)
                self.assertEqual((result["status"],result["reason"],result["synthetic_workers_started"]),
                                 ("blocked","deadline",1))
                self.assertTrue(reached[0].is_set(),"must reach selected fake stage")
                self.assertFalse(reached[1].is_set())
                self.assertLess(time.monotonic()-begin,8)
                self.assertTrue(set(p.pid for p in multiprocessing.active_children())<=before)
                self.assert_safe(result)

    def test_second_stall_reached_and_reaped(self):
        reached=markers()
        before=set(p.pid for p in multiprocessing.active_children())
        result=m._compose(("ok","read_timeout"),2,transport._supervise,reached)
        self.assertEqual((result["reason"],result["synthetic_workers_started"]),("deadline",2))
        self.assertTrue(reached[1].is_set())
        self.assertTrue(set(p.pid for p in multiprocessing.active_children())<=before)
        self.assertEqual(len(result["services"]),1)
        self.assert_safe(result)

    def test_mutated_envelope_rejects_before_second(self):
        for field,value in (("contract","other"),("index",True),("index",1),("nonce","replay"),("nonce","å"),("extra",1)):
            calls=[]
            def bad(worker,index,seconds):
                calls.append(index)
                e=good_envelope(worker,index,seconds); e[field]=value
                return e
            result=m._compose(("ok","ok"),5,bad,markers())
            self.assertEqual(result["reason"],"untrusted_receipt")
            self.assertEqual(calls,[0])
            self.assert_safe(result)

    def test_mutated_service_and_authority_fields(self):
        changes=[("service","scan_date"),("band_count",True),("band_count",0),("signed_16_bit",1),
                 ("one_unit_pixel_size","yes"),("status","other"),("extra","PRIVATE_FIXTURE")]
        for field,value in changes:
            def bad(worker,index,seconds):
                e=good_envelope(worker,index,seconds); e["receipt"]["service"][field]=value
                return e
            self.assertEqual(m._compose(("ok","ok"),5,bad,markers())["reason"],"untrusted_receipt")
        for flag in m.FLAGS:
            def bad(worker,index,seconds):
                e=good_envelope(worker,index,seconds); e["receipt"][flag]=True
                return e
            self.assertEqual(m._compose(("ok","ok"),5,bad,markers())["reason"],"untrusted_receipt")

    def test_replay_between_roots(self):
        receipts=[]
        def replay(worker,index,seconds):
            if index==0:
                receipts.append(good_envelope(worker,index,seconds))
            return receipts[0]
        result=m._compose(("ok","ok"),5,replay,markers())
        self.assertEqual((result["reason"],result["synthetic_workers_started"]),("untrusted_receipt",2))
        self.assertEqual(len(result["services"]),1)

    def test_unbound_success_is_not_trusted(self):
        def fake(worker,index,seconds):
            return good_envelope(worker,index,seconds)["receipt"]
        result=m._compose(("ok","ok"),5,fake,markers())
        self.assertEqual((result["reason"],result["synthetic_workers_started"]),("untrusted_receipt",1))

    def test_untrusted_failure_reason_sanitized(self):
        def fake(worker,index,seconds):
            return transport._result("blocked","PRIVATE_FIXTURE")
        result=m._compose(("ok","ok"),5,fake,markers())
        self.assertEqual(result["reason"],"untrusted_receipt")
        self.assert_safe(result)

    def test_cleanup_failure_stops(self):
        def fail(worker,index,seconds):
            raise RuntimeError("PRIVATE_FIXTURE")
        result=m._compose(("ok","ok"),5,fail,markers())
        self.assertEqual((result["reason"],result["synthetic_workers_started"]),("worker_cleanup_unverified",1))
        self.assert_safe(result)

    def test_invalid_synthetic_plan(self):
        for plan in ([],("ok",),("ok","live"),("ok",None)):
            result=m.rehearse(plan)
            self.assertEqual((result["reason"],result["synthetic_workers_started"]),("outside_synthetic_plan",0))
        for seconds in (0,True,16,float("nan")):
            self.assertEqual(m.rehearse(seconds=seconds)["reason"],"outside_synthetic_plan")

    def test_direct_cli_inert(self):
        for args in ([],["--confirm-live"],["--url","anything"]):
            result=subprocess.run([sys.executable,"-I","-S","-B",m.__file__,*args],capture_output=True,timeout=5)
            self.assertEqual(result.returncode,2)
            payload=json.loads(result.stdout)
            self.assertEqual(payload["reason"],"live_activation_not_implemented")
            self.assert_safe(payload)


if __name__ == "__main__":
    unittest.main()
