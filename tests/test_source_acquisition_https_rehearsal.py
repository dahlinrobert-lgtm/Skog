import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import source_acquisition_https_rehearsal as t


@unittest.skipUnless(os.name == "posix" and shutil.which("openssl"), "POSIX/OpenSSL fixture")
class SharedHttps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.certs = cls.root / "certs"
        cls.certs.mkdir()
        for host in t.HOSTS:
            subprocess.run([shutil.which("openssl"), "req", "-x509", "-newkey", "rsa:2048",
                            "-nodes", "-days", "1", "-subj", "/CN=" + host,
                            "-addext", "subjectAltName=DNS:" + host,
                            "-keyout", str(cls.certs / (host + ".key")),
                            "-out", str(cls.certs / (host + ".crt"))],
                           env={}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=True, timeout=15)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        shutil.copytree(self.certs, self.directory / "certs")
        self.counter = 0

    def execute(self, profile, faults=None, seconds=20):
        self.counter += 1
        self.grant = "g" + str(self.counter)
        n = 6 if profile == "github" else 4
        plan = ["ok"] * n
        for i, scenario in (faults or {}).items():
            plan[i] = scenario
        result = t.run(self.directory, self.grant, profile, tuple(plan), session_seconds=seconds)
        self.assertEqual(result.decision, "HOLD")
        self.assertFalse(any((result.live_acquisition_allowed, result.custody_verified,
                              result.authenticated_provenance, result.publication_allowed)))
        self.assertFalse(list(self.directory.glob("tls-stage-*")))
        self.assertEqual(result.attempts, result.reaped_workers)
        return result

    def rejected(self, profile, faults, attempts):
        result = self.execute(profile, faults)
        self.assertEqual((result.classification, result.synthetic_bytes_verified,
                          result.synthetic_cleanup_verified, result.attempts),
                         ("unverified", 0, False, attempts))
        return result

    def test_actual_tls_pipe_metadata_original_custody_parity(self):
        for profile, n in (("github", 6), ("stac", 4)):
            with patch.object(t.pipe, "_exchange_frame", wraps=t.pipe._exchange_frame) as supervisor, \
                 patch.object(t.core, "review_transfer", wraps=t.core.review_transfer) as review, \
                 patch.object(t.tls, "_save_checked", wraps=t.tls._save_checked) as save:
                r = self.execute(profile)
                self.assertEqual((r.classification, r.attempts, r.synthetic_bytes_verified,
                                  r.synthetic_cleanup_verified), ("synthetic_bytes_consistent", n, 144, True))
                self.assertEqual(supervisor.call_count, n)
                self.assertEqual(review.call_count, 1)
                self.assertEqual(save.call_count, 1)
                _, _, transfer = review.call_args.args
                self.assertEqual(tuple(h.auth_present for h in transfer.hops),
                                 (True, False) if profile == "github" else (False,))
                self.assertTrue(all(not h.cookie_present for h in transfer.hops))
                self.assertEqual(transfer.chunks, (t.ORIGINAL,))

    def test_trust_and_hostname_independent(self):
        for profile in ("github", "stac"):
            for scenario in ("wrong_trust", "wrong_host"):
                r = self.rejected(profile, {0:scenario}, 1)
                self.assertEqual(r.body_bytes, 0)
        self.rejected("github", {5:"wrong_host"}, 6)

    def test_metadata_fault_stops_at_each_phase(self):
        for profile, n in (("github",4),("stac",3)):
            for idx in range(n):
                self.rejected(profile, {idx:"bad_schema"}, idx + 1)

    def test_redirect_denial_and_actual_auth_stripping(self):
        for scenario in ("wrong_target","cookie","extra","abrupt"):
            self.rejected("github", {4:scenario}, 5)
        self.rejected("github", {5:"forward_auth"}, 6)
        self.rejected("stac", {3:"redirect"}, 4)

    def test_response_framing_and_digest_faults(self):
        for profile, index in (("github",5),("stac",3)):
            for scenario in ("short","extra","abrupt","oversize","bad_digest","cookie"):
                self.rejected(profile, {index:scenario}, index+1)

    def test_metadata_redirect_is_not_followed(self):
        for profile in ("github","stac"):
            for scenario in ("redirect","cookie","oversize","abrupt"):
                r = self.rejected(profile, {0:scenario}, 1)
                self.assertEqual(r.body_bytes, 0)

    def test_parent_deadline_and_reaping(self):
        r = self.execute("stac", {0:"stall"}, seconds=.6)
        self.assertEqual((r.reason,r.attempts,r.reaped_workers), ("deadline",1,1))

    def test_partial_write_and_readback_fault_cleanup(self):
        def partial(path, body):
            path.write_bytes(body[:7])
            raise t.pipe.Hold("short_write")
        with patch.object(t.tls,"_write_once",side_effect=partial):
            self.rejected("stac", {}, 4)
        with patch.object(t.tls,"_readback",return_value=b"changed"):
            self.rejected("stac", {}, 4)

    def test_one_shot_after_failure_and_after_success(self):
        for scenario in ("ok","wrong_trust"):
            result = self.execute("stac", {0:scenario})
            repeat = t.run(self.directory,self.grant,"stac",("ok",)*4)
            self.assertEqual((repeat.reason,repeat.attempts),("grant_consumed",0))

    def test_invalid_scope_before_spawn(self):
        for grant, profile, scenarios in (("../bad","stac",("ok",)*4),
                ("bad","actual",("ok",)*4),("bad","stac",("ok",)*3),
                ("bad","stac",("actual",)*4)):
            got = t.run(self.directory,grant,profile,scenarios)
            self.assertEqual((got.reason,got.attempts),("invalid_envelope",0))
