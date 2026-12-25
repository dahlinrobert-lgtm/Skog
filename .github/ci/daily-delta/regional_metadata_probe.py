"""One bounded HTTPS metadata request for each exact regional harvest layer.

Not a source query, collection, or completeness qualification.
"""
import http.client
import json
import socket
import ssl
import time

HOST = "geodpags.skogsstyrelsen.se"
PREFIX = "/arcgis/rest/services/Geodataportal/"
TARGETS = (
    ("planned", PREFIX + "GeodataportalVisaAvverkningsanmalan/MapServer/0?f=json", 0),
    ("completed", PREFIX + "GeodataportalVisaUtfordavverkning/MapServer/1?f=json", 1),
)
MAX_BYTES = 128 * 1024
TIMEOUT = 8


def classify_metadata(raw, layer_id):
    try:
        def unique(pairs):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise ValueError("duplicate key")
                obj[k] = v
            return obj
        def invalid(_):
            raise ValueError("nonfinite JSON")
        obj = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
    except (ValueError, UnicodeError, RecursionError):
        return "invalid_metadata"
    if not isinstance(obj, dict) or "error" in obj:
        return "service_error_or_invalid_metadata"
    if type(obj.get("id")) is not int or obj["id"] != layer_id:
        return "unexpected_layer"
    if obj.get("type") != "Feature Layer" or obj.get("geometryType") != "esriGeometryPolygon":
        return "unexpected_layer_shape"
    capabilities = obj.get("capabilities")
    if not isinstance(capabilities, str) or "query" not in {x.strip().lower() for x in capabilities.split(",")}:
        return "query_capability_unconfirmed"
    return "metadata_verified"


def probe(target, connection_factory=http.client.HTTPSConnection):
    label, path, layer_id = target
    started = time.monotonic()
    report = {"layer": label, "expected_layer_id": layer_id, "status": "HOLD",
              "http_status": None, "metadata_bytes": 0}
    conn = None
    stage = "connect"
    try:
        conn = connection_factory(HOST, 443, timeout=TIMEOUT, context=ssl.create_default_context())
        conn.connect()
        stage = "metadata_request"
        conn.request("GET", path, headers={"Accept": "application/json", "Accept-Encoding": "identity", "Connection": "close"})
        res = conn.getresponse()
        report["http_status"] = res.status
        if res.status != 200:  # no redirect follow, no retries
            report["reason"] = "non_200"
        elif (res.getheader("Content-Encoding") or "identity").lower() != "identity":
            report["reason"] = "unexpected_content_encoding"
        else:
            length = res.getheader("Content-Length")
            if length is not None and (not length.isascii() or not length.isdecimal() or len(length) > 10 or int(length) > MAX_BYTES):
                report["reason"] = "length_limit_or_invalid"
            else:
                stage = "metadata_read"
                raw = res.read(MAX_BYTES + 1)
                report["metadata_bytes"] = len(raw)
                if len(raw) > MAX_BYTES:
                    report["reason"] = "body_limit"
                else:
                    reason = classify_metadata(raw, layer_id)
                    report["reason"] = reason
                    if reason == "metadata_verified":
                        report["status"] = "PASS"
    except socket.gaierror:
        report["reason"] = "dns_failure"
    except ssl.SSLError:
        report["reason"] = "tls_failure"
    except (TimeoutError, socket.timeout):
        report["reason"] = "timeout"
    except (OSError, http.client.HTTPException):
        report["reason"] = "transport_or_http_failure"
    finally:
        if conn is not None:
            conn.close()
    report["stage"] = stage
    report["elapsed_ms"] = round((time.monotonic() - started) * 1000)
    return report


def main():
    reports = [probe(target) for target in TARGETS]
    ready = all(r["status"] == "PASS" for r in reports)
    print(json.dumps({"status": "PASS" if ready else "HOLD", "layers": reports,
                      "metadata_only": True, "source_query_or_collection": False,
                      "source_completeness_claim": False}, sort_keys=True))
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
