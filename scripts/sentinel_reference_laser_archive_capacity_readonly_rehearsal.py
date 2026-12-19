"""Offline-only root-capacity binding and manual quota display rehearsal.

No DLL loader, real Win32 call, filesystem enumeration, credentials, actual
clock, cloud API or live activation. The injected API is a fabricated fixture.
A fixed-root capacity reading does not identify any future archive directory.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"capacity_readonly_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import ctypes as C
from . import sentinel_reference_laser_private_archive_contract as archive

# The candidate deliberately targets only the previously selected local C drive.
# This is NOT a proof that a future OneDrive folder or working copy is on C.
ROOT = "C:\\"
DRIVE_FIXED = 3
DWORD = C.c_uint32
BOOL = C.c_int32
U64 = C.c_uint64
GIB = 1 << 30
UNWRITTEN = (1 << 64) - 1
QUOTA_KEYS = {"synthetic_only", "private_account_selected", "display_kind",
              "quota_state", "total_bytes", "used_bytes", "remaining_bytes"}


def _report(reason, local_floor=None, cloud_floor=None):
    return {**archive._report(reason),
            "synthetic_local_available_floor_gib": local_floor,
            "synthetic_cloud_remaining_floor_gib": cloud_floor,
            "actual_root_capacity_verified": False,
            "actual_cloud_quota_verified": False,
            "actual_target_volume_verified": False,
            "actual_clock_verified": False,
            "actual_capacity_reserved": False,
            "capacity_plan_authorized": False,
            "retry_authorized": False}


class _RootBinding:
    def __init__(self, library):
        self.drive_type = library.GetDriveTypeW
        self.drive_type.argtypes = [C.c_wchar_p]
        self.drive_type.restype = DWORD
        self.free = library.GetDiskFreeSpaceExW
        self.free.argtypes = [C.c_wchar_p, C.POINTER(U64), C.POINTER(U64), C.POINTER(U64)]
        self.free.restype = BOOL


def _success(value):
    return type(value) is int and -(2**31) <= value < 2**31 and value != 0


def rehearse_local_root(library):
    """Two immediate fixture readings, no real elapsed time or identity proof."""
    try:
        binding = _RootBinding(library)
    except Exception:
        return _report("root_binding_unavailable")
    minimum = archive.MAX_CAPACITY
    previous_caller_total = None
    try:
        for _ in range(2):
            kind = binding.drive_type(ROOT)
            if type(kind) is not int or kind != DRIVE_FIXED:
                return _report("root_not_fixed")
            available, caller_total, raw_free = (U64(UNWRITTEN) for _ in range(3))
            if not _success(binding.free(ROOT, C.byref(available),
                                         C.byref(caller_total), C.byref(raw_free))):
                return _report("root_capacity_query_failed")
            a, t, f = available.value, caller_total.value, raw_free.value
            if (max(a, t, f) > archive.MAX_CAPACITY or t == 0 or a > t or a > f):
                return _report("root_capacity_inconsistent")
            # GetDiskFreeSpaceExW total is caller-scoped, not physical total.
            # raw_free may legitimately exceed caller_total under a quota.
            if previous_caller_total is not None and t != previous_caller_total:
                return _report("caller_total_changed")
            previous_caller_total = t
            minimum = min(minimum, a)
        # Privacy-preserving coarse lower bound only; not an exact plan input.
        return _report("synthetic_root_capacity_complete", local_floor=minimum // GIB)
    except Exception:
        return _report("root_capacity_fixture_failure")


def rehearse_manual_quota_display(fixture):
    """Model a human-selected personal account display, NOT account verification.

    Rounded GB/TB figures cannot be translated into exact byte observations.
    Even exact displayed counters are merely owner-reported, not API evidence.
    """
    if not archive._exact_dict(fixture, QUOTA_KEYS):
        return _report("quota_display_shape")
    if fixture["synthetic_only"] is not True:
        return _report("quota_display_not_synthetic")
    if fixture["private_account_selected"] is not True:
        return _report("quota_account_unverified")
    if type(fixture["display_kind"]) is not str:
        return _report("quota_display_kind")
    if fixture["display_kind"] == "rounded_or_unknown":
        return _report("quota_display_not_exact")
    if fixture["display_kind"] != "exact_bytes":
        return _report("quota_display_kind")
    if type(fixture["quota_state"]) is not str or fixture["quota_state"] != "normal":
        return _report("quota_display_state")
    values = [fixture[k] for k in ("total_bytes", "used_bytes", "remaining_bytes")]
    if any(type(n) is not int or not 0 <= n <= archive.MAX_CAPACITY for n in values):
        return _report("quota_display_bytes")
    total, used, remaining = values
    if total == 0 or used > total or remaining > total - used:
        return _report("quota_display_inconsistent")
    return _report("synthetic_manual_quota_display_complete", cloud_floor=remaining // GIB)
