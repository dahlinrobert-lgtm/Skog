"""Numeric-status integration rehearsal: fixed fake I/O only, no live entrypoint.

Uses the unchanged historical exchange with an unconditional fake factory.
Numeric diagnostics are captured at fake getresponse, then bound to a synthetic
worker receipt. This is not a trusted live worker or fresh owner approval.
"""
import functools
import json
import secrets
import sys

CONTRACT = "laser-http-status-synthetic-v1"
DEFAULT = ((200, "ok"), (200, "ok"))
MODES = ("ok", "short_body", "arcgis_error")
LOCAL_FAILURES = ("deadline", "deadline_or_receipt", "worker_failure",
                  "worker_cleanup_unverified", "request_outside_plan")
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized")


def _report(status, reason, started, services, diagnostics):
    return {"status": status, "reason": reason, "synthetic_workers_started": started,
            "network_requests": 0, "services": services, "diagnostics": diagnostics,
            **dict.fromkeys(FLAGS, False)}


def _plan_ok(plan):
    return (type(plan) is tuple and len(plan) == 2 and all(
        type(item) is tuple and len(item) == 2
        and (item[0] is None or type(item[0]) is int and 100 <= item[0] <= 599)
        and type(item[1]) is str and item[1] in MODES
        and (item[0] == 200 or item[1] == "ok") for item in plan))


def _exact(value, keys):
    return (type(value) is dict and all(type(k) is str for k in value)
            and set(value) == set(keys))


class _Response:
    def __init__(self, index, status, mode):
        self.status = status
        self.mode = mode
        self.closed = False
        self.body = (b'{"currentVersion":11.3,"bandCount":1,"pixelType":"S16","pixelSizeX":1,"pixelSizeY":1}'
                     if index == 0 else b'{"currentVersion":11.3,"layers":[{"id":0,"name":"PRIVATE_FIXTURE"}]}')
        if mode == "arcgis_error":
            self.body = b'{"error":{"message":"PRIVATE_FIXTURE"}}'

    def getheaders(self):
        if self.status != 200:
            raise AssertionError("non_200_headers")
        return [("Content-Type", "application/json"), ("Content-Length", str(len(self.body)))]

    def read(self, size):
        if self.status != 200:
            raise AssertionError("non_200_body")
        return self.body[:-1] if self.mode == "short_body" else self.body[:size]

    def close(self):
        self.closed = True


class _Connection:
    def __init__(self, index, item):
        self.index = index
        self.status, self.mode = item
        self.sock = self
        self.observed = None
        self.response = None
        self.requests = 0
        self.closed = False

    def connect(self):
        if self.status is None:
            raise OSError("PRIVATE_FIXTURE")

    def settimeout(self, timeout):
        pass

    def request(self, method, path, headers):
        self.requests += 1
        if self.requests != 1 or method != "GET":
            raise AssertionError("unexpected_request")

    def getresponse(self):
        if self.requests != 1 or self.response is not None:
            raise AssertionError("unexpected_response")
        self.response = _Response(self.index, self.status, self.mode)
        self.observed = self.response.status
        return self.response

    def close(self):
        self.closed = True


def _worker(index, deadline, *, item, nonce):
    from scripts import sentinel_reference_laser_http_status_contract as diagnostic
    from scripts import sentinel_reference_laser_https_transport as transport
    if type(index) is not int or index not in (0, 1) or not _plan_ok((item, item)):
        raise ValueError("outside_synthetic_plan")
    conn = _Connection(index, item)

    def fake_factory(host, port, **kwargs):
        return conn

    receipt = transport._exchange(index, deadline, connection_factory=fake_factory)
    if (conn.observed is not None and (conn.requests != 1 or not conn.closed
                                      or not conn.response.closed)):
        raise AssertionError("fake_cleanup_unverified")
    return {"contract": CONTRACT, "index": index, "nonce": nonce,
            "diagnostic": diagnostic.classify_status(index, conn.observed),
            "receipt": receipt}


def _legacy(value, index):
    from scripts import sentinel_reference_laser_composed as composed
    if not _exact(value, ("status", "reason", "service", *composed.FLAGS)):
        return None
    if type(value["status"]) is not str:
        return None
    service = value["service"]
    if service is not None and (type(service) is not dict or
                                type(service.get("service")) is not str or
                                type(service.get("status")) is not str):
        return None
    return composed._receipt(value, index)


def _bound(envelope, index, nonce, item):
    from scripts import sentinel_reference_laser_http_status_contract as diagnostic
    if not _exact(envelope, ("contract", "index", "nonce", "diagnostic", "receipt")):
        return None
    if (type(envelope["contract"]) is not str or envelope["contract"] != CONTRACT
            or type(envelope["index"]) is not int or envelope["index"] != index
            or type(envelope["nonce"]) is not str or not envelope["nonce"].isascii()
            or not secrets.compare_digest(envelope["nonce"], nonce)):
        return None
    try:
        diag = diagnostic.validate_receipt(envelope["diagnostic"], index)
    except diagnostic.Blocked:
        return None
    legacy = _legacy(envelope["receipt"], index)
    if legacy is None:
        return None
    status = diag["http_status"]
    # Synthetic fixture consistency only, not auth of a live worker.
    if status is not None and status != item[0]:
        return None
    if status is None:
        if legacy[0] != "blocked" or legacy[1] == "http_status":
            return None
    elif status != 200:
        if legacy[:2] != ("blocked", "http_status"):
            return None
    elif legacy[1] == "http_status" or (legacy[0] == "schema_observed" and item != (200, "ok")):
        return None
    return diag, legacy


def _compose(plan, seconds, supervisor):
    if (not _plan_ok(plan) or type(seconds) not in (int, float)
            or not 0 < seconds <= 15):
        return _report("blocked", "outside_synthetic_plan", 0, [], [])
    services, diagnostics = [], []
    for index, item in enumerate(plan):
        nonce = secrets.token_hex(16)
        worker = functools.partial(_worker, item=item, nonce=nonce)
        try:
            raw = supervisor(worker, index, seconds)
        except RuntimeError:
            return _report("blocked", "worker_cleanup_unverified", index + 1, services, diagnostics)
        bound = _bound(raw, index, nonce, item)
        if bound is None:
            local = _legacy(raw, index)
            reason = local[1] if local and local[0] == "blocked" and local[1] in LOCAL_FAILURES else "untrusted_receipt"
            return _report("blocked", reason, index + 1, services, diagnostics)
        diag, legacy = bound
        diagnostics.append(diag)
        if legacy[0] == "blocked":
            return _report("blocked", legacy[1], index + 1, services, diagnostics)
        services.append(legacy[2])
    return _report("synthetic_transport_complete", None, 2, services, diagnostics)


def rehearse(plan=DEFAULT, seconds=5):
    """Fixed synthetic worker; no caller-selected connection, address or transport."""
    from scripts import sentinel_reference_laser_https_transport as transport
    return _compose(plan, seconds, transport._supervise)


def main():
    print(json.dumps(_report("blocked", "offline_diagnostic_only", 0, [], []), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
