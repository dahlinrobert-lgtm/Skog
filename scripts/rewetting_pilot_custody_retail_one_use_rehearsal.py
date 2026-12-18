"""Offline-only local one-use claim rehearsal for a future public price GET.

No network client, real approval, transport, or reset. Fixed slot within an
existing private POSIX fixture directory. Local rollback/recreated-directory
limitations are explicit: this rehearsal is not durable independent custody.
"""
import argparse
import hashlib
import json
import os
import stat

CANDIDATE_BYTES = 4032
CANDIDATE_SHA256 = "cda48015ffa335ab62369d4cd81c0022519cab7b09e181aabfb90877b4e7a885"
BASELINE_BYTES = 6666
BASELINE_SHA256 = "15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764"
URL = ("https://prices.azure.com/api/retail/prices?api-version=2023-01-01-preview"
       "&meterRegion=%27primary%27&currencyCode=%27USD%27&%24filter=armRegionName"
       "+eq+%27swedencentral%27+and+serviceName+eq+%27Storage%27+and+productName"
       "+eq+%27General+Block+Blob+v2%27+and+skuName+eq+%27Hot+ZRS%27"
       "+and+priceType+eq+%27Consumption%27")
SLOT = "pm027-retail-primary-observation-01.claim"
PLAN = {
    "schema": "pm027-retail-primary-local-claim-fixture-v1",
    "slot": SLOT, "url": URL, "method": "GET",
    "candidate_sha256": CANDIDATE_SHA256, "baseline_sha256": BASELINE_SHA256,
    "maximum_logical_requests": 1, "max_seconds": 20, "max_bytes": 262144,
    "redirects": False, "retries": False, "pagination": False,
    "fixture_only": True, "execution_allowed": False,
}
RECORD = (json.dumps(PLAN, sort_keys=True, separators=(",", ":"))+"\n").encode()
PLAN_SHA256 = hashlib.sha256(RECORD).hexdigest()
FALSE_FLAGS = ("execution_allowed", "public_get_authorized", "source_contact_authorized",
               "provisioning_authorized", "budget_approved", "price_quote_verified",
               "provider_selected", "independent_custody_verified",
               "effective_permissions_verified", "network_used")


class Hold(ValueError):
    """Fixed diagnostic only."""


def pinned_file(path, size, digest):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size != size:
            raise Hold("pin_file_shape")
        raw = file.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise Hold("pin_mismatch")


def claim_once(root):
    # The caller provides a preexisting fixture root. A fixed slot is never
    # removed, even on a partial write, crash, uncertain fsync or malformed marker.
    root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(root_fd)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o700):
            raise Hold("private_root_required")
        try:
            fd = os.open(SLOT, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=root_fd)
        except FileExistsError:
            raise Hold("slot_already_present") from None
        try:
            if os.write(fd, RECORD) != len(RECORD):
                raise Hold("claim_write_incomplete")
            os.fsync(fd)
        finally:
            os.close(fd)
        os.fsync(root_fd)
    finally:
        os.close(root_fd)


def rehearse(root, *, candidate, baseline):
    result = {"schema": "pm027-retail-local-claim-rehearsal-v1",
              "fixture_only": True, "plan_sha256": PLAN_SHA256,
              "fixture_claim_persisted": False, "fixture_handoff": False,
              **dict.fromkeys(FALSE_FLAGS, False)}
    try:
        pinned_file(candidate, CANDIDATE_BYTES, CANDIDATE_SHA256)
        pinned_file(baseline, BASELINE_BYTES, BASELINE_SHA256)
        claim_once(root)
    except Hold as exc:
        return {**result, "status": "hold", "reason": str(exc)}
    except OSError:
        return {**result, "status": "hold", "reason": "local_io_unknown"}
    # Only a synthetic flag, no callback or live transport.
    return {**result, "status": "fixture_claim_persisted",
            "fixture_claim_persisted": True, "fixture_handoff": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-root", required=True, help="existing private fixture directory")
    parser.add_argument("--candidate", required=True, help="exact pinned candidate file")
    parser.add_argument("--baseline", required=True, help="exact pinned baseline file")
    args = parser.parse_args()
    result = rehearse(args.fixture_root, candidate=args.candidate, baseline=args.baseline)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["fixture_handoff"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
