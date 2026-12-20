"""Spawned native FTPS loopback fixture; no provider or owner entry point.

The parent creates and owns the temporary artificial PKI before starting any
worker. Worker creates sockets/threads only, never OpenSSL subprocesses, and
has no arbitrary target or endpoint. All observed local listeners are checked
for refusal after confirmed worker exit; this is not general OS containment.
"""
from contextlib import ExitStack
import errno
import multiprocessing as mp
import os
from pathlib import Path
import socket
import ssl
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

from scripts import sentinel_reference_laser_ftps_supervisor_rehearsal as supervisor
import test_sentinel_reference_laser_ftps_loopback_rehearsal as loop
from test_sentinel_reference_laser_ftps_native_tls_rehearsal import PKI

REFUSAL_PROBE_SECONDS = 3.0

SCENARIOS = frozenset({"complete", "transfer_failed", "epsv_wrong_port",
                       "no_reuse", "hang_control", "hang_data",
                       "hang_after_receipt", "crash_after_receipt",
                       "tampered", "oversize", "missing"})


def expected():
    # Independently specified successful fixture receipt; no child parsing.
    return {"reason": "fixture_complete",
            "synthetic_census": supervisor._expected()["synthetic_census"],
            "attempts": 9, "data_connected": True, "session_reused": True,
            "server_session_reused": True, "server_data_accepted": True,
            "server_commands": list(range(9)), "server_exited": True,
            "actual_provider_requests": 0, "live_execution_authorized": False}


def _worker(path, scenario, version, buffer, length, marker, ports):
    # Only the parent-created fixture files are read; do not generate keys in
    # the killable worker or inherit the full PKI helper's environment mapping.
    pki = PKI.__new__(PKI)
    pki.path = Path(path)
    original_connect = socket.socket.connect
    original_bind = socket.socket.bind
    original_listener = loop.listener
    original_protect = loop.protect

    def checked_connect(sock, address):
        if type(address) is not tuple or len(address) != 2 or address[0] != loop.HOST:
            raise AssertionError("non-loopback connect forbidden")
        return original_connect(sock, address)

    def checked_bind(sock, address):
        if address != (loop.HOST, 0):
            raise AssertionError("non-ephemeral bind forbidden")
        return original_bind(sock, address)

    def no_dns(*args, **kwargs):
        raise AssertionError("DNS forbidden")

    def record_listener(stack, deadline):
        sock = original_listener(stack, deadline)
        port = sock.getsockname()[1]
        if ports[0] == 0:
            ports[0] = port
        elif ports[1] == 0 and ports[0] != port:
            ports[1] = port
        else:
            raise AssertionError("listener budget")
        return sock

    def observe_tls(stack, ctx, raw, deadline, server=False, session=None):
        secured = original_protect(stack, ctx, raw, deadline, server, session)
        if not server:
            if marker.value == 0 and secured.getpeername() == (loop.HOST, ports[0]):
                marker.value = 1
                if scenario == "hang_control":
                    time.sleep(60)
            elif (marker.value == 1 and secured.getpeername() == (loop.HOST, ports[1])
                  and secured.session_reused):
                marker.value = 2
                if scenario == "hang_data":
                    time.sleep(60)
        return secured

    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, {k: "" for k in
                             ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE")}))
        for target, replacement in (("socket.socket.connect", checked_connect),
                                    ("socket.socket.bind", checked_bind),
                                    ("socket.getaddrinfo", no_dns)):
            stack.enter_context(patch(target, replacement))
        stack.enter_context(patch.object(loop, "listener", record_listener))
        stack.enter_context(patch.object(loop, "protect", observe_tls))
        fixture = scenario if scenario in ("transfer_failed", "epsv_wrong_port", "no_reuse") else "complete"
        result = loop.rehearsal(pki, version, fixture)

    if scenario == "missing":
        return
    if scenario == "oversize":
        length.value = supervisor.MAX_RECEIPT_BYTES + 1
        return
    if scenario == "tampered":
        result["live_execution_authorized"] = True
    supervisor._publish(buffer, length, supervisor._encode(result))
    if scenario in ("hang_after_receipt", "crash_after_receipt"):
        # Prove the fault point follows an actually complete receipt, not
        # merely a failed fixture or an arbitrary publication.
        if supervisor._encode(result) != supervisor._encode(expected()):
            return
        marker.value = 3
        if scenario == "hang_after_receipt":
            time.sleep(60)
        else:
            os._exit(7)


def _listeners_refuse(ports, observations=None):
    """One bounded TCP-only probe per recorded ephemeral local listener.
    No DNS or bytes sent. Refusal is observation, not proof of every handle.
    A port unexpectedly reused by another process also fails conservatively.
    """
    if not ports or len(ports) > 2 or len(set(ports)) != len(ports):
        return False
    if any(type(p) is not int or not 1024 <= p <= 65535 for p in ports):
        return False
    refused = {errno.ECONNREFUSED, 10061}
    for port in ports:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                # A short polling timeout can precede Winsock's explicit
                # refusal. Allow one bounded wait, never retry or reinterpret
                # timeout / would-block as proof of a closed listener.
                sock.settimeout(REFUSAL_PROBE_SECONDS)
                code = sock.connect_ex((loop.HOST, port))
            status = "refused" if code in refused else "not_refused"
        except OSError as exc:
            code = getattr(exc, "winerror", None)
            if code is None:
                code = exc.errno
            status = "socket_error"
        if observations is not None:
            observations.append({"status": status, "code": code})
        if status != "refused":
            return False
    return True


def _supervised_fixture(pki, scenario, version, seconds):
    """Private test entry, one spawn, parent independently bounds the worker."""
    report = {"reason": "fixture_supervisor_failed", "synthetic_census": None,
              "receipt_accepted": False, "worker_started": False,
              "worker_exited": False, "handle_released": False,
              "timed_out": False, "tls_marker": 0, "listener_count": 0,
              "listeners_refused": False, "listener_probe_outcomes": [],
              "actual_provider_requests": 0,
              "live_execution_authorized": False}
    if (type(scenario) is not str or scenario not in SCENARIOS
            or version not in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3)
            or type(seconds) not in (int, float) or not 0.1 <= seconds <= 10):
        report["reason"] = "fixture_scope_rejected"
        return report
    deadline = time.monotonic() + seconds
    process = None
    candidate = False
    ports = marker = None
    try:
        ctx = mp.get_context("spawn")
        buffer = ctx.RawArray("B", supervisor.MAX_RECEIPT_BYTES)
        length = ctx.RawValue("I", 0)
        marker = ctx.RawValue("I", 0)
        ports = ctx.RawArray("I", 2)
        process = ctx.Process(target=_worker, args=(str(pki.path), scenario, version,
                              buffer, length, marker, ports), daemon=True)
        if time.monotonic() >= deadline:
            report["timed_out"] = True
            report["reason"] = "fixture_worker_timeout"
        else:
            process.start()
            report["worker_started"] = True
            process.join(max(0, deadline - time.monotonic()))
            if process.exitcode is None or time.monotonic() >= deadline:
                report["timed_out"] = True
                report["reason"] = "fixture_worker_timeout"
            elif process.exitcode != 0:
                report["reason"] = "fixture_worker_exit_failed"
            elif not 0 < length.value <= supervisor.MAX_RECEIPT_BYTES:
                report["reason"] = "fixture_receipt_size_rejected"
            elif bytes(buffer[:length.value]) != supervisor._encode(expected()):
                report["reason"] = "fixture_receipt_rejected"
            else:
                candidate = True
    except Exception:
        report["reason"] = "fixture_supervisor_failed"
    finally:
        if process is not None:
            try:
                report["worker_started"] = report["worker_started"] or process.pid is not None
                if report["worker_started"]:
                    report["worker_exited"] = supervisor._stop(process)
                if report["worker_exited"]:
                    report["tls_marker"] = marker.value
                    seen = [p for p in ports if p != 0]
                    report["listener_count"] = len(seen)
                else:
                    seen = []
                if not report["worker_started"] or report["worker_exited"]:
                    process.close()
                    report["handle_released"] = True
                if report["worker_exited"] and report["handle_released"]:
                    report["listeners_refused"] = _listeners_refuse(
                        seen, report["listener_probe_outcomes"])
            except Exception:
                candidate = False
                report["reason"] = "fixture_cleanup_unverified"
            if report["worker_started"] and (
                    not report["worker_exited"] or not report["handle_released"]
                    or (report["listener_count"] and not report["listeners_refused"])):
                report["reason"] = "fixture_cleanup_unverified"
                candidate = False
    if candidate:
        if time.monotonic() >= deadline:
            report["reason"] = "fixture_worker_timeout"
            report["timed_out"] = True
        elif (report["worker_exited"] and report["handle_released"]
              and report["listeners_refused"] and report["listener_count"] == 2
              and report["tls_marker"] == 2):
            report["reason"] = "fixture_supervised_complete"
            report["receipt_accepted"] = True
            report["synthetic_census"] = expected()["synthetic_census"]
        else:
            report["reason"] = "fixture_cleanup_unverified"
    return report


class SupervisedLoopbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="ftps-supervised-loopback-")
        cls.addClassCleanup(temp.cleanup)
        cls.pki = PKI(temp.name)

    def run_case(self, scenario, version=ssl.TLSVersion.TLSv1_2, timeout=10):
        before = {p.pid for p in mp.active_children()}
        result = _supervised_fixture(self.pki, scenario, version, timeout)
        self.assertTrue(result["worker_started"], result)
        self.assertTrue(result["worker_exited"], result)
        self.assertTrue(result["handle_released"], result)
        self.assertTrue(result["listeners_refused"], result)
        self.assertEqual(len(result["listener_probe_outcomes"]), result["listener_count"])
        self.assertTrue(all(x["status"] == "refused" for x in result["listener_probe_outcomes"]), result)
        self.assertEqual({p.pid for p in mp.active_children()}, before)
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual(result["actual_provider_requests"], 0)
        return result

    def blocked(self, scenario, reason, timeout=10, version=ssl.TLSVersion.TLSv1_2):
        result = self.run_case(scenario, version, timeout)
        self.assertEqual(result["reason"], reason, result)
        self.assertFalse(result["receipt_accepted"])
        self.assertIsNone(result["synthetic_census"])
        return result

    def complete(self, version):
        result = self.run_case("complete", version)
        self.assertEqual(result["reason"], "fixture_supervised_complete", result)
        self.assertTrue(result["receipt_accepted"])
        self.assertEqual(result["synthetic_census"], expected()["synthetic_census"])
        self.assertEqual(result["tls_marker"], 2)
        self.assertEqual(result["listener_count"], 2)

    def test_tls12(self): self.complete(ssl.TLSVersion.TLSv1_2)
    def test_tls13(self): self.complete(ssl.TLSVersion.TLSv1_3)

    def test_hang_control(self):
        result = self.blocked("hang_control", "fixture_worker_timeout", 3)
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["tls_marker"], 1)
        self.assertEqual(result["listener_count"], 1)

    def test_hang_data(self):
        result = self.blocked("hang_data", "fixture_worker_timeout", 3,
                              ssl.TLSVersion.TLSv1_3)
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["tls_marker"], 2)
        self.assertEqual(result["listener_count"], 2)

    def test_hang_after_receipt(self):
        result = self.blocked("hang_after_receipt", "fixture_worker_timeout", 3)
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["tls_marker"], 3)
        self.assertEqual(result["listener_count"], 2)

    def test_crash_after_receipt(self):
        result = self.blocked("crash_after_receipt", "fixture_worker_exit_failed")
        self.assertEqual(result["tls_marker"], 3)

    def test_failed_transfer(self):
        self.blocked("transfer_failed", "fixture_receipt_rejected")

    def test_wrong_port(self):
        self.blocked("epsv_wrong_port", "fixture_receipt_rejected")

    def test_no_reuse(self):
        self.blocked("no_reuse", "fixture_receipt_rejected")

    def test_tampered(self): self.blocked("tampered", "fixture_receipt_rejected")
    def test_oversize(self): self.blocked("oversize", "fixture_receipt_size_rejected")
    def test_missing(self): self.blocked("missing", "fixture_receipt_size_rejected")

    def test_listener_probe_refuses_live_listener(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind((loop.HOST, 0))
            listener.listen(1)
            self.assertFalse(_listeners_refuse([listener.getsockname()[1]]))

    def test_probe_invalid_ports(self):
        for ports in ([], [0], [65536], [2000, 2000], [True], [1024, 1025, 1026]):
            self.assertFalse(_listeners_refuse(ports))

    def test_reject_unknown_scenario(self):
        with patch.object(mp, "get_context") as context:
            result = _supervised_fixture(self.pki, "live", ssl.TLSVersion.TLSv1_2, 10)
            self.assertEqual(result["reason"], "fixture_scope_rejected")
            self.assertFalse(result["worker_started"])
            context.assert_not_called()

    def test_reject_bad_timeout(self):
        with patch.object(mp, "get_context") as context:
            for seconds in (True, 0, 11, float("nan"), float("inf"), "10"):
                result = _supervised_fixture(self.pki, "complete", ssl.TLSVersion.TLSv1_2, seconds)
                self.assertEqual(result["reason"], "fixture_scope_rejected")
            context.assert_not_called()

    def test_probe_failure_blocks_valid_receipt(self):
        with patch(__name__ + "._listeners_refuse", return_value=False):
            result = _supervised_fixture(self.pki, "complete", ssl.TLSVersion.TLSv1_2, 10)
        self.assertEqual(result["reason"], "fixture_cleanup_unverified")
        self.assertTrue(result["worker_exited"])
        self.assertFalse(result["receipt_accepted"])
        self.assertIsNone(result["synthetic_census"])


    def test_explicit_refusal_codes(self):
        for code in (errno.ECONNREFUSED, 10061):
            with self.subTest(code=code):
                sock = MagicMock()
                sock.__enter__.return_value = sock
                sock.connect_ex.return_value = code
                observed = []
                with patch.object(socket, "socket", return_value=sock):
                    self.assertTrue(_listeners_refuse([2345], observed))
                sock.settimeout.assert_called_once_with(3.0)
                sock.connect_ex.assert_called_once_with((loop.HOST, 2345))
                self.assertEqual(observed, [{"status": "refused", "code": code}])

    def test_timeout_and_other_codes_are_not_refusal(self):
        for code in (0, errno.ETIMEDOUT, errno.EWOULDBLOCK, 10060, 10035, 10013):
            with self.subTest(code=code):
                sock = MagicMock()
                sock.__enter__.return_value = sock
                sock.connect_ex.return_value = code
                observed = []
                with patch.object(socket, "socket", return_value=sock):
                    self.assertFalse(_listeners_refuse([2345, 2346], observed))
                sock.connect_ex.assert_called_once_with((loop.HOST, 2345))
                self.assertEqual(observed, [{"status": "not_refused", "code": code}])

    def test_probe_exception_is_not_refusal(self):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.connect_ex.side_effect = TimeoutError("private text")
        observed = []
        with patch.object(socket, "socket", return_value=sock):
            self.assertFalse(_listeners_refuse([2345], observed))
        self.assertEqual(observed, [{"status": "socket_error", "code": None}])
        sock.connect_ex.assert_called_once()
