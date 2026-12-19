import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_first_root_authenticated_gate_rehearsal as g
from scripts import sentinel_reference_laser_first_root_auth_rehearsal as auth
from scripts import sentinel_reference_laser_http_status_contract as status


class GateTests(unittest.TestCase):
    def blocked(self,r,reason,consumed,attempts):
        self.assertEqual(r["status"],"blocked")
        self.assertEqual(r["reason"],reason)
        self.assertIs(r["synthetic_marker_consumed"],consumed)
        self.assertEqual(r["synthetic_request_attempts_upper_bound"],attempts)
        self.assertEqual(r["network_requests"],0)
        self.assertTrue(all(r[k] is False for k in g.FLAGS))

    def test_inert_cli(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",g.__file__,"--activate"],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.blocked(json.loads(p.stdout),"authenticated_activation_not_implemented",False,0)

    def test_fixed_fixtures(self):
        for v in (False,201,999,"401"):
            self.blocked(g.rehearse(v),"fixture_scope",False,0)
        self.blocked(g.rehearse(mode="live"),"fixture_scope",False,0)

    def test_pins(self):
        g._pins()
        with patch.dict(g.PINS,{next(iter(g.PINS)):"0"*64}):
            self.blocked(g.rehearse(),"bundle_digest",False,0)

    def test_marker_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); digest="b"*64
            g._consume(root,digest); g._marker(root,digest)
            with self.assertRaisesRegex(g.Stop,"already_consumed"): g._consume(root,digest)
            with self.assertRaisesRegex(g.Stop,"marker_mismatch"): g._marker(root,"c"*64)

    def test_scope_and_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); nonce="nonce"; record=g._record(nonce)
            raw=g._encode(record); g._create(root/g.AUTH,raw);g._approval(root,nonce,g._digest(raw))
            with self.assertRaisesRegex(g.Stop,"approval_digest"):g._approval(root,nonce,"a"*64)
            record=dict(record,scope=dict(g.SCOPE,index=False));raw=g._encode(record)
            (root/g.AUTH).write_bytes(raw)
            with self.assertRaisesRegex(g.Stop,"approval_scope"):g._approval(root,nonce,g._digest(raw))

    def test_spawn_401(self):
        r=g.rehearse(401)
        self.blocked(r,"http_status",True,1)
        self.assertEqual(r["diagnostic"]["http_status"],401)

    def test_spawn_200_still_blocked(self):
        r=g.rehearse(200)
        self.blocked(r,"http_200_unvalidated",True,1)
        self.assertEqual(r["diagnostic"]["http_status"],200)

    def test_redirect_not_followed(self):
        r=g.rehearse(302)
        self.blocked(r,"http_status",True,1)
        self.assertEqual(r["diagnostic"]["http_status"],302)

    def test_cancel_before_permit(self):
        self.blocked(g.rehearse(mode="cancel"),"input_phase_blocked",True,0)

    def test_forged_ready_and_result(self):
        self.blocked(g.rehearse(mode="bad_ready"),"untrusted_ready",True,0)
        self.blocked(g.rehearse(mode="bad_result"),"untrusted_receipt",True,1)

    def test_distinct_phase_timeouts(self):
        self.blocked(g.rehearse(mode="input_stall",input_seconds=1),"input_phase_blocked",True,0)
        self.blocked(g.rehearse(mode="network_stall",network_seconds=1),"network_phase_blocked",True,1)

    def test_receipt_rejects_secret_or_wrong_role(self):
        r=auth._report("http_status",1,status.classify_status(0,401))
        envelope={**g._message("result","n","d"),"receipt":r}
        self.blocked(g._validate_result(envelope,"n","d"),"http_status",True,1)
        for forged in (dict(r,secret="never output"),dict(r,diagnostic=status.classify_status(1,401)),dict(r,network_requests=False)):
            with self.assertRaisesRegex(g.Stop,"untrusted_receipt"):
                g._validate_result(dict(envelope,receipt=forged),"n","d")
