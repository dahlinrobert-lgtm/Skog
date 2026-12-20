"""Spawned, fixed-fixture-only supervisor; no owner or live activation.

No credentials, paths, stream objects, arbitrary worker targets or external
commands accepted. Shared memory is fixed-size, lock-free and never deserialized
as a child-supplied Python object. No child processes are created by the worker.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import hashlib
import json
import math
import multiprocessing as mp
import os
import time

from . import sentinel_reference_laser_ftps_connected_rehearsal as connected
from . import sentinel_reference_laser_ftps_control_candidate as candidate

MAX_RECEIPT_BYTES = 4096
MAX_SECONDS = 10
CLEANUP_GRACE = 0.5
PAYLOAD = b"type=file;size=42; tile.tif\r\ntype=dir; folder\r\n"
SCENARIOS = frozenset({"complete", "transfer_failed", "hang_in_send",
                       "hang_after_receipt", "crash", "crash_after_receipt",
                       "no_receipt", "oversize", "malformed", "tampered"})


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _expected():
    # Independently specified fixture totals, not a second run of the parser.
    census = {"entries": 2, "files": 1, "directories": 1,
              "declared_file_bytes": 42, "largest_declared_file_bytes": 42,
              "entries_with_modify": 0,
              "suffix_counts": {"archive": 0, "raster_extension": 1, "other": 0}}
    return connected._report("synthetic_connected_rehearsal_complete", 9,
                             census, hashlib.sha256(PAYLOAD).hexdigest())


def _publish(buffer, length, raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_RECEIPT_BYTES:
        raise ValueError("receipt_budget")
    buffer[:len(raw)] = raw
    # Length is the last write. Parent never reads until confirmed child exit.
    length.value = len(raw)


def _worker(scenario, buffer, length, marker):
    if scenario == "crash":
        os._exit(7)
    if scenario == "no_receipt":
        return
    if scenario == "oversize":
        length.value = MAX_RECEIPT_BYTES + 1
        return
    if scenario == "malformed":
        _publish(buffer, length, b'{"bad":')
        return
    raw = connected.FixtureStream([b"220 ready\r\n", b"234 TLS\r\n"])
    control = connected.FixtureStream([
        b"331 fixture\r\n", b"230 fixture\r\n", b"200 ok\r\n",
        b"200 ok\r\n", b"200 ok\r\n", b"229 (|||2021|)\r\n",
        b"150 start\r\n", b"226 complete\r\n", b"221 bye\r\n"])
    data = connected.FixtureStream([], ("192.0.2.1", 2021))
    protected = connected.FixtureStream([PAYLOAD, b""], data.peer)
    raw.secured = control
    data.secured = protected
    if scenario == "transfer_failed":
        control.chunks[7] = b"426 failed\r\n"
    if scenario == "hang_in_send":
        # Deliberately ignore the inner deadline in an artificial send.
        def stalled_send(value):
            marker.value = 1
            time.sleep(60)
        raw.sendall = stalled_send
    receipt = connected.rehearse_connected(dict(connected.discovery.SCOPE), raw, data)
    if scenario == "tampered":
        receipt["live_execution_authorized"] = True
    _publish(buffer, length, _encode(receipt))
    if scenario == "hang_after_receipt":
        marker.value = 2
        time.sleep(60)
    if scenario == "crash_after_receipt":
        os._exit(7)


def _stop(process):
    """Bounded terminate/kill escalation; return observed exit, not a promise."""
    if process.exitcode is not None:
        return True
    for action in (process.terminate, process.kill):
        try:
            action()
        except Exception:
            pass
        try:
            process.join(CLEANUP_GRACE)
        except Exception:
            pass
        if process.exitcode is not None:
            return True
    return False


def _report(reason, started=False, exited=False, released=False,
            timed_out=False, receipt=None, hang_entered=False):
    census = receipt["synthetic_census"] if receipt is not None else None
    digest = receipt["synthetic_listing_sha256"] if receipt is not None else None
    return {**candidate._report(reason, census, digest),
            "synthetic_command_attempts": 9 if receipt is not None else None,
            "synthetic_receipt_accepted": receipt is not None,
            "worker_started": started, "worker_exit_confirmed": exited,
            "worker_handle_released": released, "worker_timed_out": timed_out,
            "synthetic_hang_fixture_entered": hang_entered,
            "actual_command_execution_authorized": False}


def rehearse_supervised(scenario="complete", timeout_seconds=MAX_SECONDS):
    """Run exactly one fixed offline worker under a separate wall clock.
    No result is accepted before normal exit, matching exact bounded receipt,
    deadline and process-handle release. Cleanup has its own bounded grace.
    """
    if type(scenario) is not str or scenario not in SCENARIOS:
        return _report("synthetic_scenario_rejected")
    if (type(timeout_seconds) not in (int, float)
            or not 0.1 <= timeout_seconds <= MAX_SECONDS
            or not math.isfinite(timeout_seconds)):
        return _report("synthetic_timeout_rejected")
    deadline = time.monotonic() + timeout_seconds
    process = None
    started = exited = released = timed_out = False
    receipt = None
    marker = None
    hang_entered = False
    reason = "synthetic_supervisor_failed"
    try:
        ctx = mp.get_context("spawn")
        buffer = ctx.RawArray("B", MAX_RECEIPT_BYTES)
        length = ctx.RawValue("I", 0)
        marker = ctx.RawValue("I", 0)
        process = ctx.Process(target=_worker, args=(scenario, buffer, length, marker),
                              daemon=True)
        if time.monotonic() >= deadline:
            timed_out = True
            reason = "synthetic_worker_timeout"
        else:
            process.start()
            started = True
            process.join(max(0, deadline - time.monotonic()))
            exited = process.exitcode is not None
            if not exited or time.monotonic() >= deadline:
                timed_out = True
                reason = "synthetic_worker_timeout"
            elif process.exitcode != 0:
                reason = "synthetic_worker_exit_failed"
            elif not 0 < length.value <= MAX_RECEIPT_BYTES:
                reason = "synthetic_receipt_size_rejected"
            else:
                # Exact canonical bytes: no unpickling or parsing attacker-
                # controlled output, no unknown fields, no bool/int aliases.
                expected = _expected()
                if bytes(buffer[:length.value]) != _encode(expected):
                    reason = "synthetic_receipt_rejected"
                else:
                    receipt = expected
                    reason = "synthetic_supervised_rehearsal_complete"
    except Exception:
        reason = "synthetic_supervisor_failed"
    finally:
        if process is not None:
            try:
                # A partially failed start may still have created a child.
                started = started or process.pid is not None
                if started:
                    exited = _stop(process)
                    if exited and marker is not None:
                        hang_entered = ((scenario == "hang_in_send" and marker.value == 1)
                                        or (scenario == "hang_after_receipt" and marker.value == 2))
                if not started or exited:
                    process.close()
                    released = True
            except Exception:
                reason = "synthetic_cleanup_unverified"
            if started and not exited or not released:
                reason = "synthetic_cleanup_unverified"
        if reason == "synthetic_supervised_rehearsal_complete":
            if time.monotonic() >= deadline:
                timed_out = True
                reason = "synthetic_worker_timeout"
            elif not (started and exited and released):
                reason = "synthetic_cleanup_unverified"
    if reason != "synthetic_supervised_rehearsal_complete":
        receipt = None
    return _report(reason, started, exited, released, timed_out, receipt, hang_entered)
