"""Plan-only and offline review candidate for the primary-meter retail query.

No network, authentication, execution authorization or provider selection.
The original reviewer's exact bytes and all row gates are retained.
"""
import argparse
import hashlib
import json
import os
import stat
from urllib.parse import urlencode

BASE_REVIEW_SHA256 = "15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764"
BASE_REVIEW_BYTES = 6666
API_VERSION = "2023-01-01-preview"
FILTER = ("armRegionName eq 'swedencentral' and serviceName eq 'Storage' "
          "and productName eq 'General Block Blob v2' and skuName eq 'Hot ZRS' "
          "and priceType eq 'Consumption'")
URL = "https://prices.azure.com/api/retail/prices?" + urlencode({
    "api-version": API_VERSION, "meterRegion": "'primary'",
    "currencyCode": "'USD'", "$filter": FILTER,
})
FALSE_FLAGS = ("provider_selected", "price_quote_verified", "total_cost_verified",
               "budget_approved", "effective_permissions_verified",
               "independent_custody_verified", "provisioning_authorized",
               "execution_allowed", "source_contact_authorized",
               "request_url_verified", "source_transport_verified",
               "meter_selection_verified")


class Hold(ValueError):
    """Fixed diagnostic only."""


def load_reviewer(code):
    if (type(code) is not bytes or len(code) != BASE_REVIEW_BYTES
            or hashlib.sha256(code).hexdigest() != BASE_REVIEW_SHA256):
        raise Hold("baseline_reviewer_pin_mismatch")
    namespace = {"__name__": "pm027_pinned_baseline"}
    exec(compile(code, "<pinned baseline reviewer>", "exec"), namespace)
    return namespace


def read_reviewer(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != BASE_REVIEW_BYTES:
            raise Hold("baseline_reviewer_file_shape")
        code = file.read(BASE_REVIEW_BYTES + 1)
    return load_reviewer(code)


def review(raw, *, as_of, reviewer):
    try:
        candidate = reviewer["inspect"](raw, as_of=as_of)
    except reviewer["Rejected"]:
        raise Hold("baseline_response_rejected") from None
    # The legacy URL is not the expected URL of this distinct plan.
    # No claim about the actual acquisition URL or transport is made.
    candidate["baseline_validator_url"] = candidate.pop("expected_url")
    return {**candidate, "schema": "pm027-primary-retail-review-v1",
            "expected_url": URL, "api_version_candidate": API_VERSION,
            "baseline_reviewer_sha256": BASE_REVIEW_SHA256,
            **dict.fromkeys(FALSE_FLAGS, False)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="print exact query only")
    mode.add_argument("--input", help="one already acquired local regular file")
    parser.add_argument("--reviewer", help="exact existing baseline reviewer file")
    parser.add_argument("--as-of", help="explicit observation date YYYY-MM-DD")
    args = parser.parse_args()
    if args.plan:
        if args.reviewer or args.as_of:
            parser.error("--reviewer and --as-of apply only to --input")
        print(URL)
        return 0
    if not args.reviewer or not args.as_of:
        parser.error("--reviewer and --as-of are required with --input")
    try:
        reviewer = read_reviewer(args.reviewer)
        result = review(reviewer["read_bounded"](args.input), as_of=args.as_of,
                        reviewer=reviewer)
    except (Hold, OSError, ValueError):
        print(json.dumps({"status": "hold_invalid_or_incomplete_response",
                          **dict.fromkeys(FALSE_FLAGS, False)}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
