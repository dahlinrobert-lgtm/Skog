"""Offline-only numeric HTTP-status diagnostic receipt contract.

Inputs are synthetic status observations, not network evidence. This module
does not import or invoke the historical one-shot transport or activation.
Even HTTP 200 is blocked here: a root schema requires separate validation.
"""
import json
import sys


CONTRACT = "laser-http-status-diagnostic-v1"
SERVICES = ("tree_height", "scan_date")
STATUS_CLASSES = ("informational", "success", "redirect", "client_error", "server_error")
FLAGS = (
    "actual_historical_coverage_verified",
    "actual_reference_verified",
    "model_evaluation_authorized",
    "live_execution_authorized",
    "root_schema_observed",
)


class Blocked(ValueError):
    """Fixed diagnostic reason only; never include untrusted input."""


def classify_status(index, http_status):
    """Build a bounded synthetic receipt, not proof of an actual HTTP response."""
    if type(index) is not int or index not in (0, 1):
        raise Blocked("request_outside_plan")
    if http_status is None:
        reason, status_class = "http_status_unavailable", None
    elif type(http_status) is not int or not 100 <= http_status <= 599:
        raise Blocked("invalid_http_status")
    else:
        status_class = STATUS_CLASSES[http_status // 100 - 1]
        reason = "http_200_unvalidated" if http_status == 200 else "http_status"
    return {
        "contract": CONTRACT,
        "service_index": index,
        "service": SERVICES[index],
        "status": "blocked",
        "reason": reason,
        "http_status": http_status,
        "http_status_class": status_class,
        **dict.fromkeys(FLAGS, False),
    }


def validate_receipt(receipt, expected_index):
    """Return canonical data only; no authenticity or worker provenance claim."""
    if type(expected_index) is not int or expected_index not in (0, 1):
        raise Blocked("request_outside_plan")
    if type(receipt) is not dict or any(type(key) is not str for key in receipt):
        raise Blocked("invalid_diagnostic_receipt")
    try:
        canonical = classify_status(expected_index, receipt.get("http_status"))
    except Blocked:
        raise Blocked("invalid_diagnostic_receipt") from None
    if receipt.keys() != canonical.keys():
        raise Blocked("invalid_diagnostic_receipt")
    for key, value in canonical.items():
        received = receipt[key]
        if type(received) is not type(value) or received != value:
            raise Blocked("invalid_diagnostic_receipt")
    return canonical


def main():
    # Deliberately inert for every CLI argument. No input or network access.
    print(json.dumps({
        "status": "blocked",
        "reason": "offline_diagnostic_only",
        "network_requests": 0,
        **dict.fromkeys(FLAGS, False),
    }, sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
