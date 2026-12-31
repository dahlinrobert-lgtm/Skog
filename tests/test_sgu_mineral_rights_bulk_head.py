import contextlib
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import sgu_mineral_rights_bulk_head as head
from scripts import sgu_mineral_rights_bulk_metadata_contract as contract

GOOD = b"HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nContent-Length: 98765\r\nETag: W/\"fixture\"\r\n\r\n"
SHA = "a" * 40


def env():
    return dict(head.FIXED, MRRB_SHA=SHA, MRRB_APPROVED_SHA=SHA)


class Connection:
    def __init__(self, data, fail_send=False):
        self.data = data
        self.sent = []
        self.read = 0
        self.fail_send = fail_send

    def sendall(self, value):
        self.sent.append(value)
        if self.fail_send:
            raise OSError("private error")

    def recv(self, n):
        if n != 1:
            raise AssertionError("not one byte")
        self.read += 1
        data, self.data = self.data[:n], self.data[n:]
        return data


class HeadTest(unittest.TestCase):
    def run_fake(self, data=GOOD, settings=None, loader=lambda: contract, fail_send=False):
        conn = Connection(data, fail_send)
        opened = []
        rows = []

        @contextlib.contextmanager
        def opener():
            opened.append(True)
            yield conn

        rc = head.execute(env() if settings is None else settings, loader, opener, rows.append)
        return rc, rows, conn, opened

    def test_exact_head_no_body_read_and_sanitized_output(self):
        rc, rows, conn, opened = self.run_fake(GOOD + b"UNEXPECTED BODY")
        self.assertEqual(rc, 0)
        self.assertEqual(conn.sent, [head.REQUEST])
        self.assertEqual(head.REQUEST, (
            b"HEAD /data/oppnadata/mineralrattigheter/mineralrattigheter.zip HTTP/1.1\r\n"
            b"Host: resource.sgu.se\r\nAccept: application/zip, application/octet-stream\r\n"
            b"Accept-Encoding: identity\r\nConnection: close\r\n"
            b"User-Agent: Skogssikt-MRR-metadata/1\r\n\r\n"))
        self.assertEqual(opened, [True])
        self.assertEqual(conn.read, len(GOOD))
        self.assertEqual(conn.data, b"UNEXPECTED BODY")
        self.assertEqual(rows, [dict(result="PASS", attempted=1, http_status=200,
                                    reported_bytes=98765, etag_kind="weak",
                                    last_modified_present=False, application_body_read=0,
                                    source_activation=False, download_authorized=False)])
        self.assertNotIn("fixture", repr(rows))

    def test_all_approval_fields_fail_before_loader_or_transport(self):
        for key in env():
            bad = env()
            bad[key] = "wrong"
            with self.subTest(key=key):
                rc, rows, conn, opened = self.run_fake(settings=bad,
                    loader=lambda: self.fail("loaded without approval"))
                self.assertEqual(rc, 2)
                self.assertEqual(rows[0]["reason"], "approval_gate")
                self.assertEqual(opened, [])
                self.assertEqual(conn.sent, [])

    def test_contract_pin_exact_and_mutated(self):
        path = Path(contract.__file__)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), head.CONTRACT_SHA256)
        self.assertEqual(head.load_contract(path).URL, head.URL)
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.py"
            bad.write_bytes(path.read_bytes() + b"\n")
            rc, rows, conn, opened = self.run_fake(loader=lambda: head.load_contract(bad))
            self.assertEqual((rc, opened, conn.sent), (2, [], []))
            self.assertEqual(rows[0]["reason"], "contract_pin_gate")

    def test_statuses_no_redirect_or_retry(self):
        for status in (100, 206, 301, 302, 304, 403, 405, 500):
            data = GOOD.replace(b"200 OK", str(status).encode() + b" Other")
            rc, rows, conn, opened = self.run_fake(data)
            self.assertEqual(rc, 2)
            self.assertEqual(rows[0]["http_status"], status)
            self.assertEqual((opened, conn.sent), ([True], [head.REQUEST]))

    def test_incomplete_oversize_malformed_headers(self):
        for data in (GOOD[:-1], b"X" * (head.HEADER_CAP + 999), GOOD.replace(b"HTTP/1.1", b"HTTP/9.9"),
                     GOOD.replace(b"Content-Length", b" Content-Length"),
                     GOOD.replace(b"98765", b"1\n2"), GOOD.replace(b"98765", b"\xff"),
                     GOOD[:-2] + b"X: 1\r\n" * 64 + b"\r\n"):
            rc, rows, conn, opened = self.run_fake(data)
            self.assertEqual(rc, 2)
            self.assertEqual(rows[0]["reason"], "transport_or_header_gate")
            self.assertLessEqual(conn.read, head.HEADER_CAP)
            self.assertEqual(conn.sent, [head.REQUEST])

    def test_header_contract_rejections(self):
        for data in (GOOD.replace(b"98765", b"0"), GOOD.replace(b"application/zip", b"text/html"),
                     GOOD[:-2] + b"content-length: 98765\r\n\r\n",
                     GOOD[:-2] + b"Location: https://example.invalid\r\n\r\n"):
            rc, rows, conn, opened = self.run_fake(data)
            self.assertEqual(rc, 2)
            self.assertEqual(rows[0]["reason"], "metadata_contract")
            self.assertNotIn("reported_bytes", rows[0])
            self.assertEqual(conn.sent, [head.REQUEST])

    def test_send_failure_is_not_retried(self):
        rc, rows, conn, opened = self.run_fake(fail_send=True)
        self.assertEqual((rc, conn.sent, opened), (2, [head.REQUEST], [True]))
        self.assertEqual(rows[0]["attempted"], 1)
        self.assertNotIn("private error", repr(rows))

    def test_actual_tls_factory_with_fakes(self):
        from unittest.mock import MagicMock
        raw, tls, ctx = MagicMock(), MagicMock(), MagicMock()
        raw.__enter__.return_value = raw
        tls.__enter__.return_value = tls
        ctx.wrap_socket.return_value = tls
        with patch.object(head.ssl, "create_default_context", return_value=ctx), \
             patch.object(head.socket, "create_connection", return_value=raw) as connect:
            with head.open_tls() as conn:
                self.assertIs(conn, tls)
            connect.assert_called_once_with(("resource.sgu.se", 443), timeout=15)
            ctx.wrap_socket.assert_called_once_with(raw, server_hostname="resource.sgu.se")
            ctx.set_alpn_protocols.assert_called_once_with(["http/1.1"])
            tls.settimeout.assert_called_once_with(15)

    def test_connection_failure_and_no_raw_error(self):
        rows = []
        def fail():
            raise OSError("private network error")
        self.assertEqual(head.execute(env(), lambda: contract, fail, rows.append), 2)
        self.assertEqual(rows[0]["attempted"], 0)
        self.assertNotIn("private network error", repr(rows))

    def test_workflow_precheckout_gate_shell(self):
        import subprocess
        import textwrap
        workflow = (Path(__file__).resolve().parents[1] /
                    ".github/workflows/sgu-mineral-rights-bulk-head.yml").read_text()
        gate_section = workflow.split("name: Verify explicit owner gate before checkout", 1)[1]
        shell = textwrap.dedent(gate_section.split("        run: |\n", 1)[1]
                               .split("      - uses:", 1)[0])
        self.assertEqual(subprocess.run(["/bin/bash", "-c", shell], env=env(),
                                       capture_output=True).returncode, 0)
        for key in env():
            self.assertEqual(subprocess.run(["/bin/bash", "-c", shell],
                    env=env() | {key: "wrong"}, capture_output=True).returncode, 2, key)

    def test_workflow_manual_scope_and_host_envelope(self):
        workflow = (Path(__file__).resolve().parents[1] /
                    ".github/workflows/sgu-mineral-rights-bulk-head.yml").read_text()
        self.assertNotIn("  schedule:", workflow)
        self.assertNotIn("  push:", workflow)
        self.assertIn("if: github.event_name == 'pull_request'", workflow)
        self.assertIn("if: github.event_name == 'workflow_dispatch'", workflow)
        self.assertEqual(workflow.count("runs-on: ubuntu-24.04"), 2)
        self.assertEqual(workflow.count("timeout-minutes: 5"), 2)
        self.assertEqual(workflow.count("/bin/bash scripts/sgu_mineral_rights_bulk_host_check.sh"), 2)
        self.assertEqual(workflow.count("/usr/bin/python3 -I -B scripts/sgu_mineral_rights_bulk_head.py"), 1)
        self.assertIn("/usr/bin/timeout --signal=TERM --kill-after=5s 235s /usr/bin/env -i", workflow)
        self.assertIn('test "$(git rev-parse HEAD)" = "$MRRB_SHA"', workflow)
