"""First-root status-only candidate, deliberately not connected to activation.

No default connection factory, live CLI, approval or custody access. A future
separately reviewed owner gate would have to provide a trusted real factory and
bounded spawned worker. Tests inject fake I/O only.
"""
import http.client
import json
import ssl
import sys
import time

HOST = "geodata.skogsstyrelsen.se"
PATH = "/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json"
CONTRACT = "laser-first-root-status-only-candidate-v1"
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized",
         "root_schema_observed")


class Stop(ValueError):
    pass


def _remaining(deadline):
    now = time.monotonic()
    if not now < deadline <= now + 15:
        raise Stop("deadline")
    return deadline - now


def _report(reason, attempts, diagnostic=None):
    return {"contract": CONTRACT, "status": "blocked", "reason": reason,
            "request_attempts_upper_bound": attempts, "diagnostic": diagnostic,
            **dict.fromkeys(FLAGS, False)}


def _capture(index, deadline, *, connection_factory):
    """Private one-GET status capture, not a live authorization or entrypoint.

    HTTP library parses headers internally; application does not access
    headers or body. Any bytes buffered by the library are not a wire cap.
    """
    from scripts import sentinel_reference_laser_http_status_contract as status
    from scripts import sentinel_reference_laser_service_metadata as schema
    if type(index) is not int or index != 0:
        return _report("request_outside_plan", 0)
    if type(deadline) not in (int, float):
        return _report("deadline", 0)
    plan = schema.PLAN[0]
    if (plan.service, plan.url, plan.method, plan.redirects) != (
            "tree_height", "https://" + HOST + PATH, "GET", 0):
        return _report("request_outside_plan", 0)
    connection = response = None
    attempts = 0
    observed = None
    reason = "transport_error"
    try:
        _remaining(deadline)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_default_certs(ssl.Purpose.SERVER_AUTH)
        if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
            raise Stop("tls_context")
        connection = connection_factory(HOST, 443, timeout=_remaining(deadline), context=context)
        connection.connect()
        connection.auto_open = 0
        connection.sock.settimeout(_remaining(deadline))
        attempts = 1  # upper bound only; not a measured wire counter
        connection.request("GET", PATH, headers={
            "Accept": "application/json", "Accept-Encoding": "identity",
            "Connection": "close", "User-Agent": "Skogssikt-metadata-status/1"})
        connection.sock.settimeout(_remaining(deadline))
        response = connection.getresponse()
        _remaining(deadline)
        # One property read only: no reason phrase, Location, headers or body.
        numeric = response.status
        if type(numeric) is not int or not 100 <= numeric <= 599:
            raise Stop("invalid_http_status")
        observed = status.classify_status(0, numeric)
        reason = observed["reason"]
    except Stop as exc:
        reason = exc.args[0] if len(exc.args) == 1 and type(exc.args[0]) is str and exc.args[0] in ("deadline", "tls_context", "invalid_http_status") else "transport_error"
    except TimeoutError:
        reason = "deadline_or_io_timeout"
    except (OSError, http.client.HTTPException, ValueError, AttributeError, TypeError):
        reason = "transport_error"
    finally:
        cleanup = True
        for item in (response, connection):
            if item is not None:
                try:
                    item.close()
                except Exception:
                    cleanup = False
        if not cleanup:
            reason, observed = "cleanup_unverified", None
    if observed is not None:
        try:
            _remaining(deadline)
        except Stop:
            reason, observed = "deadline", None
    return _report(reason, attempts, observed)


def main():
    # No command-line flag, including the historical confirmation, can activate.
    print(json.dumps({**_report("activation_not_implemented", 0),
                      "network_requests": 0}, sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
