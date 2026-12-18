"""Staged, unconnected laser root HTTPS transport. No live CLI or workflow.

The private exchange is tested with fake HTTPS connections. A separately
reviewed activation must connect the process supervisor to the real worker.
"""
import http.client
import json
import multiprocessing
import ssl
import sys
import time
from urllib.parse import urlsplit


MAX_RESULT = 2048
CLEANUP_SECONDS = 1.0

class Stop(ValueError):
    pass


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Stop("deadline")
    return remaining


def _result(status, reason=None, service=None):
    return {"status": status, "reason": reason, "service": service,
            "actual_historical_coverage_verified": False,
            "actual_reference_verified": False, "model_evaluation_authorized": False}


def _header(response, name, required=True):
    values = [value for key, value in response.getheaders() if key.lower() == name]
    if not values and not required:
        return ""
    if len(values) != 1 or type(values[0]) is not str:
        raise Stop("header_contract")
    return values[0]


def _exchange(index, deadline, connection_factory=http.client.HTTPSConnection):
    """Fixed root, single GET, bounded JSON body; call only inside isolated worker."""
    if type(index) is not int or index not in (0, 1):
        return _result("blocked", "request_outside_plan")
    from scripts import sentinel_reference_laser_service_metadata as schema
    request = schema.PLAN[index]
    endpoint = urlsplit(request.url)
    connection = None
    response = None
    try:
        # Use platform trust with certificate and hostname verification enabled.
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_default_certs(ssl.Purpose.SERVER_AUTH)
        if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
            raise Stop("tls_context")
        connection = connection_factory(endpoint.hostname, 443,
                                        timeout=_remaining(deadline), context=context)
        connection.connect()
        connection.auto_open = 0  # no implicit reconnect if the connection disappears
        connection.sock.settimeout(_remaining(deadline))
        connection.request("GET", endpoint.path + "?" + endpoint.query,
                           headers={"Accept": "application/json",
                                    "Accept-Encoding": "identity", "Connection": "close",
                                    "User-Agent": "Skogssikt-metadata-root/1"})
        connection.sock.settimeout(_remaining(deadline))
        response = connection.getresponse()
        _remaining(deadline)
        if response.status != 200:
            raise Stop("http_status")
        # Intentionally reject transfer coding, unknown length and compressed bodies.
        if any(key.lower() == "transfer-encoding" for key, _ in response.getheaders()):
            raise Stop("transfer_encoding")
        content_type = _header(response, "content-type")
        encoding = _header(response, "content-encoding", required=False)
        if content_type.lower() not in ("application/json", "application/json; charset=utf-8"):
            raise Stop("content_type")
        if encoding.lower() not in ("", "identity"):
            raise Stop("content_encoding")
        length = _header(response, "content-length")
        if not length.isascii() or not length.isdigit() or len(length) > 6:
            raise Stop("body_budget")
        size = int(length)
        if not 0 < size <= request.max_bytes:
            raise Stop("body_budget")
        # HTTPConnection may relinquish its socket for a Connection: close response.
        # Parent process deadline remains mandatory, including blocking reads.
        if connection.sock is not None:
            connection.sock.settimeout(_remaining(deadline))
        body = response.read(size)
        _remaining(deadline)
        if type(body) is not bytes or len(body) != size:
            raise Stop("body_length")
        observed = schema._parse(schema.Fixture(request, 200, content_type, encoding, body), request)
        return _result("schema_observed", service=observed)
    except (Stop, schema.Blocked) as exc:
        return _result("blocked", str(exc))
    except TimeoutError:
        return _result("blocked", "deadline_or_io_timeout")
    except (OSError, http.client.HTTPException, ValueError, AttributeError):
        return _result("blocked", "transport_error")
    finally:
        if response is not None:
            try:
                response.close()
            except OSError:
                pass
        if connection is not None:
            try:
                connection.close()
            except OSError:
                pass


def _worker_entry(send, worker, index, deadline):
    try:
        payload = json.dumps(worker(index, deadline), allow_nan=False).encode("utf-8")
        if len(payload) <= MAX_RESULT:
            send.send_bytes(payload)
    except Exception:
        # Do not export arbitrary exception text or response content.
        pass
    finally:
        send.close()


def _supervise(worker, index, seconds):
    """Spawn one isolated worker; wait for its exit before reading a small receipt.

    No retry. Start/kill OS scheduling and cleanup are outside a hard realtime
    guarantee; a late receipt is rejected. This function is not a live entry point.
    """
    if type(index) is not int or index not in (0, 1) or type(seconds) not in (int, float) or not 0 < seconds <= 15:
        return _result("blocked", "request_outside_plan")
    deadline = time.monotonic() + seconds
    ctx = multiprocessing.get_context("spawn")
    receive, send = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_worker_entry, args=(send, worker, index, deadline))
    started = False
    try:
        process.start()
        started = True
        send.close()
        process.join(max(0, deadline - time.monotonic()))
        if process.is_alive() or time.monotonic() >= deadline:
            return _result("blocked", "deadline")
        if process.exitcode != 0 or not receive.poll(0):
            return _result("blocked", "worker_failure")
        try:
            payload = json.loads(receive.recv_bytes(MAX_RESULT))
        except (OSError, EOFError, ValueError):
            return _result("blocked", "worker_failure")
        if time.monotonic() >= deadline or type(payload) is not dict:
            return _result("blocked", "deadline_or_receipt")
        return payload
    except (OSError, ValueError):
        return _result("blocked", "worker_failure")
    finally:
        send.close()
        receive.close()
        if started:
            if process.is_alive():
                process.kill()
                process.join(CLEANUP_SECONDS)
            if not process.is_alive():
                process.close()
            else:
                # Fail beyond the normal receipt path; never report completion
                # if the worker has not been reaped.
                raise RuntimeError("worker_cleanup_unverified")


def main():
    # Deliberately inert even if an arbitrary CLI flag is supplied.
    print(json.dumps({"status": "blocked", "reason": "live_activation_not_implemented",
                      "network_requests": 0, "live_execution_authorized": False}, sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
