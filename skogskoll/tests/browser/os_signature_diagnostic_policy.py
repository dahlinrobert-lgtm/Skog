"""F1R-A10c mock-only diagnostic report contract; no OS calls or authorization."""
import json
from sdk_host_fit_policy import Hold, require, integer, pairs, reject_number

SCOPE = "synthetic_os_signature_diagnostic_only"
SAMPLE = "system32/mssip32.dll"
SIZE = 32768
SHA256 = "8c71160a0039e55aedf566465882076060d74989ba8b67a9b808ef0f2ac574cd"
STATUSES = ("Valid", "UnknownError", "NotSigned", "HashMismatch", "NotTrusted",
            "NotSupportedFileFormat", "Incompatible")
TYPES = ("None", "Authenticode", "Catalog")
GATES = ("prior_nine_pins_match", "retained_identity_match",
         "external_isolation_confirmed", "worker_exit_confirmed", "restoration_confirmed")
DENIED = ("live_signature_called", "trust_store_accessed", "provenance_verified",
          "signature_verified", "acquisition_allowed", "installation_allowed",
          "google_requests_allowed", "browser_execution_allowed")
COMMON = {"scope", "decision", "mock_complete", "sample", "sample_bytes",
          "sample_sha256", "mock_calls", *DENIED}
COMPLETE = {"mock_gates", "mock_status", "mock_signature_type", "mock_elapsed_ms",
            "mock_signer_present", "mock_timestamp_present"}
STOPS = ("preflight", "isolation", "worker", "timeout", "postcheck", "restoration")
MAX_JSON = 4096
MAX_MS = 60000


def assess(raw):
    result = dict(decision="HOLD", shape_valid=False, mock_complete=False,
                  provenance_verified=False, signature_verified=False,
                  live_execution_allowed=False, acquisition_allowed=False,
                  installation_allowed=False, google_requests_allowed=False,
                  browser_execution_allowed=False)
    try:
        require(type(raw) is bytes and 0 < len(raw) <= MAX_JSON, "input_limit")
        v = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                       parse_float=reject_number, parse_constant=reject_number)
        require(type(v) is dict and type(v.get("mock_complete")) is bool, "fields")
        complete = v["mock_complete"]
        require(set(v) == COMMON | (COMPLETE if complete else {"stopped_at"}), "fields")
        require(v["scope"] == SCOPE and v["decision"] == "HOLD", "scope")
        require(all(v[k] is False for k in DENIED), "authority")
        require(v["sample"] == SAMPLE and integer(v["sample_bytes"], SIZE, SIZE)
                and v["sample_sha256"] == SHA256, "sample")
        require(integer(v["mock_calls"], int(complete), 1), "calls")
        if complete:
            gates = v["mock_gates"]
            require(type(gates) is dict and set(gates) == set(GATES)
                    and all(gates[k] is True for k in GATES), "mock_gates")
            require(v["mock_status"] in STATUSES and v["mock_signature_type"] in TYPES,
                    "status")
            require(integer(v["mock_elapsed_ms"], 0, MAX_MS), "deadline")
            require(type(v["mock_signer_present"]) is bool and
                    type(v["mock_timestamp_present"]) is bool, "presence")
            if v["mock_status"] == "Valid":
                require(v["mock_signature_type"] != "None" and v["mock_signer_present"],
                        "inconsistent_valid")
            result.update(shape_valid=True, mock_complete=True, reason="mock_only_no_authority")
        else:
            require(v["stopped_at"] in STOPS, "stage")
            if v["stopped_at"] in ("preflight", "isolation"):
                require(v["mock_calls"] == 0, "calls")
            result.update(shape_valid=True, reason="mock_stop_no_authority")
    except Hold as exc:
        result["reason"] = str(exc)
    except (ValueError, UnicodeError, RecursionError, TypeError):
        result["reason"] = "invalid_report"
    return result
