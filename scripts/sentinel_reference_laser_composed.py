"""Composed two-root synthetic rehearsal only; no live activation.

Every public rehearsal uses a fake connection, including in spawned workers.
The private adapter validates child receipts before allowing the second root.
"""
import functools
import json
import multiprocessing
import secrets
import sys
import time

# Direct isolated CLI must remain inert without repository imports.
CONTRACT = "laser-two-root-synthetic-v1"
SCENARIOS = frozenset(("ok", "dns_timeout", "connect_timeout", "tls_timeout",
                       "header_timeout", "read_timeout", "tls_error", "redirect",
                       "short_body", "arcgis_error"))
TIMEOUT_STAGES = frozenset(("dns_timeout", "connect_timeout", "tls_timeout",
                            "header_timeout", "read_timeout"))
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized")
FAILURES = frozenset(("deadline", "deadline_or_receipt", "worker_failure",
                      "request_outside_plan", "worker_cleanup_unverified",
                      "deadline_or_io_timeout", "transport_error", "http_status",
                      "header_contract", "transfer_encoding", "content_type",
                      "content_encoding", "body_budget", "body_length", "tls_context",
                      "arcgis_error", "invalid_json", "invalid_number",
                      "duplicate_json_key", "json_structure_budget",
                      "unexpected_data_payload", "root_object_required",
                      "service_version_missing", "image_schema", "map_schema",
                      "map_layer_schema", "unexpected_service_shape"))


def _report(status, reason, started, services):
    return {"status": status, "reason": reason, "synthetic_workers_started": started,
            "network_requests": 0, "live_execution_authorized": False,
            **dict.fromkeys(FLAGS, False), "services": services}


def _exact(value, keys):
    return type(value) is dict and set(value) == set(keys)


def _service(value, index):
    common = ("service", "status")
    keys = common + (("band_count", "signed_16_bit", "one_unit_pixel_size") if index == 0
                     else ("layer_count", "layer_zero_present"))
    if not _exact(value, keys):
        return False
    if value["service"] != ("tree_height", "scan_date")[index] or value["status"] != "schema_observed":
        return False
    if index == 0:
        return (type(value["band_count"]) is int and 1 <= value["band_count"] <= 64
                and type(value["signed_16_bit"]) is bool and type(value["one_unit_pixel_size"]) is bool)
    return (type(value["layer_count"]) is int and 1 <= value["layer_count"] <= 128
            and type(value["layer_zero_present"]) is bool)


def _receipt(value, index):
    if not _exact(value, ("status", "reason", "service", *FLAGS)):
        return None
    if any(value[key] is not False for key in FLAGS):
        return None
    if value["status"] == "blocked" and type(value["reason"]) is str and value["reason"] in FAILURES and value["service"] is None:
        return ("blocked", value["reason"], None)
    if value["status"] == "schema_observed" and value["reason"] is None and _service(value["service"], index):
        return ("schema_observed", None, value["service"].copy())
    return None


def _bound_receipt(envelope, index, nonce):
    if not _exact(envelope, ("contract", "index", "nonce", "receipt")):
        return None
    if (envelope["contract"] != CONTRACT or type(envelope["index"]) is not int
            or envelope["index"] != index or type(envelope["nonce"]) is not str
            or not envelope["nonce"].isascii()
            or not secrets.compare_digest(envelope["nonce"], nonce)):
        return None
    return _receipt(envelope["receipt"], index)


class _FakeResponse:
    def __init__(self, connection, index):
        self.connection = connection
        scenario = connection.scenario
        body = (b'{"currentVersion":11.3,"bandCount":1,"pixelType":"S16","pixelSizeX":1,"pixelSizeY":1}'
                if index == 0 else b'{"currentVersion":11.3,"layers":[{"id":0,"name":"PRIVATE_FIXTURE"}]}')
        self.body = b'{"error":{"message":"PRIVATE_FIXTURE"}}' if scenario == "arcgis_error" else body
        self.status = 302 if scenario == "redirect" else 200

    def getheaders(self):
        return [("Content-Type", "application/json"), ("Content-Length", str(len(self.body)))]

    def read(self, size):
        self.connection.stage("read_timeout")
        return self.body[:-1] if self.connection.scenario == "short_body" else self.body[:size]

    def close(self):
        pass


class _FakeConnection:
    def __init__(self, index, scenario, reached):
        self.index = index
        self.scenario = scenario
        self.reached = reached
        self.sock = self
        self.requests = 0

    def stage(self, stage):
        if self.scenario == stage:
            self.reached.set()
            time.sleep(60)  # parent must cancel the worker, not wait for fake I/O

    def connect(self):
        # Simulated substages only; no resolver, socket or SSL handshake.
        for stage in ("dns_timeout", "connect_timeout", "tls_timeout"):
            self.stage(stage)
        if self.scenario == "tls_error":
            raise OSError("PRIVATE_FIXTURE")

    def settimeout(self, timeout):
        pass

    def request(self, method, path, headers):
        self.requests += 1
        if self.requests != 1 or method != "GET":
            raise OSError("PRIVATE_FIXTURE")

    def getresponse(self):
        self.stage("header_timeout")
        return _FakeResponse(self, self.index)

    def close(self):
        pass


def _synthetic_worker(index, deadline, *, scenario, nonce, reached):
    from scripts import sentinel_reference_laser_https_transport as transport
    if scenario not in SCENARIOS:
        raise ValueError("outside_synthetic_plan")
    def fake_factory(host, port, **kwargs):
        return _FakeConnection(index, scenario, reached)
    receipt = transport._exchange(index, deadline, connection_factory=fake_factory)
    return {"contract": CONTRACT, "index": index, "nonce": nonce, "receipt": receipt}


def _compose(scenarios, seconds, supervisor, reached):
    """Private orchestration seam; selected worker is always synthetic."""
    if (type(scenarios) is not tuple or len(scenarios) != 2
            or any(type(s) is not str or s not in SCENARIOS for s in scenarios)
            or type(seconds) not in (int, float) or not 0 < seconds <= 15
            or type(reached) is not tuple or len(reached) != 2):
        return _report("blocked", "outside_synthetic_plan", 0, [])
    started = 0
    services = []
    for index, scenario in enumerate(scenarios):
        nonce = secrets.token_hex(16)
        worker = functools.partial(_synthetic_worker, scenario=scenario, nonce=nonce, reached=reached[index])
        started += 1
        try:
            raw = supervisor(worker, index, seconds)
        except RuntimeError:
            return _report("blocked", "worker_cleanup_unverified", started, services)
        bound = _bound_receipt(raw, index, nonce)
        if bound is None:
            # Supervisor itself may emit a fixed local failure without child receipt.
            local = _receipt(raw, index)
            if local and local[0] == "blocked":
                return _report("blocked", local[1], started, services)
            return _report("blocked", "untrusted_receipt", started, services)
        if bound[0] == "blocked":
            return _report("blocked", bound[1], started, services)
        services.append(bound[2])
    return _report("synthetic_transport_complete", None, started, services)


def rehearse(scenarios=("ok", "ok"), seconds=5):
    """No arbitrary worker, address, input file or network path."""
    if (type(scenarios) is not tuple or len(scenarios) != 2
            or any(type(s) is not str or s not in SCENARIOS for s in scenarios)
            or type(seconds) not in (int, float) or not 0 < seconds <= 15):
        return _report("blocked", "outside_synthetic_plan", 0, [])
    from scripts import sentinel_reference_laser_https_transport as transport
    ctx = multiprocessing.get_context("spawn")
    reached = (ctx.Event(), ctx.Event())
    return _compose(scenarios, seconds, transport._supervise, reached)


def main():
    print(json.dumps(_report("blocked", "live_activation_not_implemented", 0, []), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
