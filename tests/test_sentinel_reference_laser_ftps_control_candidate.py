import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_control_candidate as c
from scripts import sentinel_reference_laser_ftps_directory_discovery as d

RAW = b"type=dir; artificial folder\r\ntype=file;size=9; artificial.tif\r\n"


def fixture(raw=RAW):
    values = (220, 234, True, "TLSv1.2", 331, 230, 200, 200, 200, 229,
              49152, True, 150, True, "TLSv1.3", [raw], 226, 221, True)
    return [{"event": event, "value": value, "elapsed_ms": n*100}
            for n, ((event, _), value) in enumerate(zip(c.EVENTS, values))]


class Candidate(unittest.TestCase):
    def result(self, events, reason, scope=None):
        r = c.rehearse_candidate(d.SCOPE if scope is None else scope, events)
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(r["reason"], reason)
        for key in ("actual_control_tls_verified", "actual_data_tls_verified",
                    "actual_credentials_verified", "actual_provider_mode_verified",
                    "actual_provider_port_verified", "actual_listing_complete",
                    "owner_activation_authorized", "second_listing_authorized",
                    "download_authorized", "storage_write_authorized", "retry_authorized"):
            self.assertIs(r[key], False)
        for key in ("network_requests", "source_files_opened", "source_bytes_downloaded", "storage_writes"):
            self.assertEqual(r[key], 0)
        self.assertNotIn("artificial folder", str(r))
        self.assertNotIn("artificial.tif", str(r))
        if reason != "synthetic_ftps_candidate_complete":
            self.assertIsNone(r["synthetic_census"])
            self.assertIsNone(r["synthetic_listing_sha256"])
        return r

    def mutate(self, index, value, reason="synthetic_candidate_phase_failed"):
        events = fixture()
        events[index]["value"] = value
        self.result(events, reason)

    def test_complete(self):
        r = self.result(fixture(), "synthetic_ftps_candidate_complete")
        self.assertEqual(r["synthetic_census"]["directories"], 1)
        self.assertEqual(r["synthetic_census"]["declared_file_bytes"], 9)
        self.assertEqual(len(r["synthetic_listing_sha256"]), 64)

    def test_command_limit(self):
        self.assertEqual(c.COMMAND_LIMIT, 9)
        self.assertEqual(len([v for v, _ in c.EVENTS if v in
            {"AUTH_TLS", "USER_fixture_only", "PASS_fixture_only", "PBSZ_0", "PROT_P",
             "TYPE_I", "EPSV", "MLSD_no_argument", "QUIT"}]), 9)

    def test_scope(self):
        self.result(fixture(), "synthetic_scope_mismatch", {**d.SCOPE, "retry_limit": 1})

    def test_greeting(self):
        self.mutate(0, 421)

    def test_no_tls_downgrade(self):
        self.mutate(1, 500)
        self.mutate(3, "TLSv1.1")

    def test_control_certificate(self):
        self.mutate(2, False)
        self.mutate(2, 1)

    def test_user_pass(self):
        self.mutate(4, 230)
        self.mutate(5, 530)

    def test_no_credential_material(self):
        self.mutate(5, "secret fixture text")
        r = fixture()
        r[5]["credential"] = "secret fixture text"
        self.result(r, "synthetic_candidate_order")

    def test_protection(self):
        self.mutate(6, 500)
        self.mutate(7, 534)

    def test_binary_mode(self):
        self.mutate(8, 504)

    def test_epsv_no_fallback(self):
        self.mutate(9, 500)
        self.mutate(9, 227)

    def test_invalid_port(self):
        for value in (0, 65536, True, "49152", -1):
            self.mutate(10, value, "synthetic_epsv_port_invalid")

    def test_data_peer(self):
        self.mutate(11, False)
        self.mutate(13, False)

    def test_data_tls_version(self):
        self.mutate(14, "TLSv1")

    def test_no_cwd_retr_or_extra_listing(self):
        for label in ("CWD", "RETR", "MLSD path", "PASV"):
            r = fixture()
            r[12]["event"] = label
            self.result(r, "synthetic_candidate_order")
        self.result(fixture()+fixture(), "synthetic_candidate_shape")

    def test_data_budget(self):
        self.mutate(15, [b"x"*65537], "synthetic_data_invalid")

    def test_terminal_failure(self):
        self.mutate(16, 426)
        self.mutate(17, 421)
        self.mutate(18, False)

    def test_deadline(self):
        for elapsed in (10001, -1, True):
            r = fixture()
            r[-1]["elapsed_ms"] = elapsed
            self.result(r, "synthetic_deadline")

    def test_wire_failure(self):
        self.result(fixture(RAW+b"type=file;size=x; late.tif\r\n"), "invalid_size")

    def test_cli_inert(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", c.__file__, "--live"], capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stderr, "")
        self.assertEqual(json.loads(p.stdout), {"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0})
