"""Integrated OFFLINE fixture: fixed-root claim, bounded mock exchange, review.

No live transport, approval mechanism or command-line execution. An injected
fixture callback runs in a local child process; not a network sandbox.
Local directory identity is not evidence of independent retention or rollback protection.
"""
import hashlib
import math
import os
import select
import signal
import stat
import time

CLAIM_PIN = (4749, "fa76b397b253486a844982679482a173a26cbeb32457477ee789191f7f2e6cd8")
CANDIDATE_PIN = (4032, "cda48015ffa335ab62369d4cd81c0022519cab7b09e181aabfb90877b4e7a885")
BASELINE_PIN = (6666, "15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764")
PLAN_SHA = "aebb9da3b6cd1905c29109ff5df81e2eb12f858faada3f2173a21f8ee0201979"
RESPONSE = "pm027-retail-primary-observation-01.fixture-response"
CAP = 262144
FALSE_FLAGS = ("execution_allowed", "public_get_authorized", "source_contact_authorized",
               "provisioning_authorized", "budget_approved", "price_quote_verified",
               "provider_selected", "independent_custody_verified",
               "effective_permissions_verified", "network_used",
               "source_transport_verified", "request_url_verified")


class Hold(ValueError):
    pass


def pinned(path, pin):
    size, digest = pin
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != size:
            raise Hold("pin_shape")
        raw = f.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise Hold("pin_mismatch")
    return raw


def namespace(code):
    ns = {"__name__": "pm027_fixture_pinned"}
    exec(compile(code, "<pinned fixture>", "exec"), ns)
    return ns


def durable_create(root_fd, name, data):
    try:
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=root_fd)
    except FileExistsError:
        raise Hold("slot_already_present") from None
    try:
        if os.write(fd, data) != len(data):
            raise Hold("short_write")
        os.fsync(fd)
    finally:
        os.close(fd)
    os.fsync(root_fd)


def require_absent(root_fd, name):
    try:
        os.stat(name, dir_fd=root_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise Hold("orphan_response_present")


def mock_exchange(exchange, plan, timeout, root_fd):
    # Raw nonblocking pipe; no pickle or unbounded framed receive. Only the
    # direct fixture child is supervised; no arbitrary process-tree warranty.
    deadline = time.monotonic() + timeout
    r, w = os.pipe()
    try:
        pid = os.fork()
    except OSError:
        os.close(r)
        os.close(w)
        raise
    if pid == 0:
        try:
            os.close(r)
            os.close(root_fd)
            status, body = exchange(dict(plan))
            if type(status) is not int or not 100 <= status <= 599:
                os._exit(3)
            if type(body) is not bytes or not 0 < len(body) <= CAP:
                os._exit(4)
            view = memoryview(str(status).encode("ascii") + b"\n" + body)
            while view:
                written = os.write(w, view)
                if written <= 0:
                    os._exit(5)
                view = view[written:]
            os.close(w)
            os._exit(0)
        except BaseException:
            os._exit(6)
    os.close(w)
    buf = bytearray()
    reaped = False
    try:
        os.set_blocking(r, False)
        while True:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([r], [], [], max(0, left))[0]:
                raise Hold("exchange_deadline")
            chunk = os.read(r, min(65536, CAP + 5 - len(buf)))
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > CAP + 4:
                raise Hold("exchange_capacity")
        while True:
            if time.monotonic() >= deadline:
                raise Hold("exchange_deadline")
            got, status = os.waitpid(pid, os.WNOHANG)
            if got:
                reaped = True
                if status != 0:
                    raise Hold("exchange_unknown")
                break
            time.sleep(0.002)
        if time.monotonic() >= deadline:
            raise Hold("exchange_deadline")
        if len(buf) <= 4 or bytes(buf[:4]) != b"200\n":
            raise Hold("exchange_not_200_or_empty")
        return bytes(buf[4:])
    finally:
        os.close(r)
        if not reaped:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            # Bounded reap. If the OS cannot reap within the window, the
            # caller still holds permanently; no response is accepted.
            until = time.monotonic() + 0.25
            while time.monotonic() < until:
                try:
                    got, _ = os.waitpid(pid, os.WNOHANG)
                except ChildProcessError:
                    break
                if got:
                    break
                time.sleep(0.002)


def readback(root_fd, data):
    fd = os.open(RESPONSE, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=root_fd)
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != len(data):
            raise Hold("response_readback_shape")
        observed = f.read(CAP + 1)
    if observed != data:
        raise Hold("response_readback_mismatch")


def rehearse(root, *, root_identity, claim, candidate, baseline, exchange,
             as_of, timeout=20):
    report = {"schema": "pm027-retail-integrated-fixture-v1", "fixture_only": True,
              "claim_persisted": False, "fixture_response_retained": False,
              "fixture_candidate_rows": 0, "plan_sha256": PLAN_SHA,
              **dict.fromkeys(FALSE_FLAGS, False)}
    root_fd = None
    try:
        if (type(timeout) not in (int, float) or not math.isfinite(timeout)
                or not 0 < timeout <= 20):
            raise Hold("invalid_fixture_deadline")
        claim_ns = namespace(pinned(claim, CLAIM_PIN))
        cand = namespace(pinned(candidate, CANDIDATE_PIN))
        base = cand["load_reviewer"](pinned(baseline, BASELINE_PIN))
        if (claim_ns["PLAN_SHA256"] != PLAN_SHA or claim_ns["URL"] != cand["URL"]):
            raise Hold("plan_mismatch")
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        info = os.fstat(root_fd)
        if (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700
                or root_identity != (info.st_dev, info.st_ino)):
            raise Hold("fixture_root_identity")
        # No recreation, no reset, no fresh root selected by the function.
        require_absent(root_fd, RESPONSE)
        durable_create(root_fd, claim_ns["SLOT"], claim_ns["RECORD"])
        report["claim_persisted"] = True
        data = mock_exchange(exchange, claim_ns["PLAN"], timeout, root_fd)
        durable_create(root_fd, RESPONSE, data)
        readback(root_fd, data)
        report.update(fixture_response_retained=True,
                      response_bytes=len(data), response_sha256=hashlib.sha256(data).hexdigest())
        try:
            out = cand["review"](data, as_of=as_of, reviewer=base)
        except cand["Hold"]:
            raise Hold("fixture_review_rejected") from None
        report.update(status="fixture_candidate_only", fixture_candidate_rows=out["row_count"])
        return report
    except Hold as exc:
        return {**report, "status": "hold", "reason": str(exc)}
    except (OSError, ValueError):
        return {**report, "status": "hold", "reason": "local_io_or_validation_unknown"}
    finally:
        if root_fd is not None:
            os.close(root_fd)
