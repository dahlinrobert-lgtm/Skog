"""Inert capacity and synthetic ZIP metadata fixtures for Boden P0a/P0b.

No filesystem, network, extraction, resource enforcement or approval. All inputs
are artificial scenario values; a fit must never be treated as runtime evidence.
"""

import hashlib
import io
import stat
import zipfile

GIB = 1024**3
WORK_QUOTA = 8 * GIB
STAGE_QUOTA_CANDIDATE = 16 * GIB
RESERVE = 2 * GIB
COMPLETED_MEMBER_BYTES = 7546355712  # historical #1686 pinned member


def capacity_fixture(*, separate_domains, stage_used_bytes=None,
                     stage_free_bytes=None, stage_other_increment_bytes=None,
                     work_used_bytes=None, work_free_bytes=None,
                     work_increment_bytes=None):
    """Check proposed fixed quotas and independently bounded incremental bytes.

    Free means effective allocatable capacity inside each domain, not host free.
    Stage increments always include the entire pinned member plus all other
    conservative incremental allocations, even if a fixture claims zero.
    Work increments include the entire derived data/index/journal/cleanup budget.
    """
    base = {
        "status": "hold", "fixture_only": True, "execution_allowed": False,
        "provisioning_authorized": False, "custody_verified": False,
        "resource_enforcement_verified": False, "private_pilot_ready": False,
        "stage_quota_candidate_bytes": STAGE_QUOTA_CANDIDATE,
        "work_quota_bytes": WORK_QUOTA, "reserve_each_bytes": RESERVE,
        "completed_member_bytes": COMPLETED_MEMBER_BYTES,
    }
    if separate_domains is not True:
        return {**base, "reason": "separate_domains_not_assumed"}
    fields = (stage_used_bytes, stage_free_bytes, stage_other_increment_bytes,
              work_used_bytes, work_free_bytes, work_increment_bytes)
    if any(type(n) is not int or n < 0 for n in fields):
        return {**base, "reason": "unknown_or_invalid_capacity"}
    domains = (
        ("stage", STAGE_QUOTA_CANDIDATE, stage_used_bytes, stage_free_bytes,
         COMPLETED_MEMBER_BYTES + stage_other_increment_bytes),
        ("work", WORK_QUOTA, work_used_bytes, work_free_bytes, work_increment_bytes),
    )
    for name, quota, used, free, increment in domains:
        if used > quota or free > quota - used:
            return {**base, "reason": f"{name}_inconsistent_capacity"}
        if used + increment > quota - RESERVE or free < increment + RESERVE:
            return {**base, "reason": f"{name}_budget_exceeded"}
    return {**base, "status": "fits_candidate_arithmetic_only", "reason": None}


PROPERTY_MEMBER_BYTES = 43380736  # historical Boden GPKG member, not current custody


def p0a_capacity_fixture(*, originals_outside_work_domain,
                         planned_member_bytes=None, work_used_bytes=None,
                         work_free_bytes=None, work_other_increment_bytes=None):
    """Arithmetic-only P0a scenario: property + planned, no completed layer.

    Charge both expanded members in the work domain, even if a hypothetical
    caller assumes one has already been extracted. Original ZIPs remain
    separately retained/read-only; they are not assumed to be available.
    The planned member size must be supplied as a hypothetical expanded-byte
    bound, never inferred from compressed ZIP size, count or free host disk.
    Other increment covers all additional allocations (copy, index, journal,
    logs, cleanup and uncertainty). No actual capacity or custody is verified.
    """
    base = dict(status="hold", phase="P0a", fixture_only=True,
                execution_allowed=False, provisioning_authorized=False,
                custody_verified=False, resource_enforcement_verified=False,
                private_pilot_ready=False, completed_phase_authorized=False,
                work_quota_bytes=WORK_QUOTA, reserve_each_bytes=RESERVE,
                property_member_bytes=PROPERTY_MEMBER_BYTES,
                required_increment_bytes=None)
    if originals_outside_work_domain is not True:
        return {**base, "reason": "original_domain_scope_unconfirmed"}
    if type(planned_member_bytes) is not int or planned_member_bytes <= 0:
        return {**base, "reason": "planned_expanded_size_unknown_or_invalid"}
    fields = (work_used_bytes, work_free_bytes, work_other_increment_bytes)
    if any(type(n) is not int or n < 0 for n in fields):
        return {**base, "reason": "unknown_or_invalid_capacity"}
    if work_used_bytes > WORK_QUOTA or work_free_bytes > WORK_QUOTA - work_used_bytes:
        return {**base, "reason": "work_inconsistent_capacity"}
    increment = PROPERTY_MEMBER_BYTES + planned_member_bytes + work_other_increment_bytes
    base["required_increment_bytes"] = increment
    if (work_used_bytes + increment > WORK_QUOTA - RESERVE
            or work_free_bytes < increment + RESERVE):
        return {**base, "reason": "work_budget_exceeded"}
    return {**base, "status": "fits_candidate_arithmetic_only", "reason": None}


# Deliberately tiny and fixed synthetic scope, NOT limits for real archives.
SYNTHETIC_PLANNED_MEMBER = "synthetic-planned.gpkg"
SYNTHETIC_ZIP_LIMIT = 64 * 1024
SYNTHETIC_EXPANDED_LIMIT = 1024 * 1024


def p0a_planned_zip_fixture(*, archive_bytes, expected_zip_bytes,
                           expected_zip_sha256, originals_outside_work_domain,
                           work_used_bytes=None, work_free_bytes=None,
                           work_other_increment_bytes=None):
    """Replay pinned synthetic ZIP metadata into the P0a arithmetic fixture.

    Inputs are in-memory synthetic bytes and an independently retained fixture
    pin. The central directory advertises an expanded size; it does not prove
    local headers, CRC, payload bytes, SQLite, geography or actual custody.
    Never opens a member, extracts data, accepts a path or authorizes a trial.
    """
    base = dict(originals_outside_work_domain=originals_outside_work_domain,
                work_used_bytes=work_used_bytes, work_free_bytes=work_free_bytes,
                work_other_increment_bytes=work_other_increment_bytes)

    def hold(reason):
        return {**p0a_capacity_fixture(**base), "status": "hold",
                "reason": reason, "synthetic_metadata_accepted": False,
                "advertised_planned_member_bytes": None,
                "member_payload_verified": False}

    if (type(archive_bytes) is not bytes
            or type(expected_zip_bytes) is not int
            or not 0 < expected_zip_bytes <= SYNTHETIC_ZIP_LIMIT
            or len(archive_bytes) != expected_zip_bytes
            or type(expected_zip_sha256) is not str
            or hashlib.sha256(archive_bytes).hexdigest() != expected_zip_sha256):
        return hold("synthetic_zip_pin_mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            members = archive.infolist()
            if len(members) != 1 or archive.comment:
                return hold("synthetic_zip_shape_rejected")
            m = members[0]
            mode = stat.S_IFMT(m.external_attr >> 16)
            if (m.orig_filename != SYNTHETIC_PLANNED_MEMBER
                    or m.filename != SYNTHETIC_PLANNED_MEMBER
                    or m.is_dir() or mode not in (0, stat.S_IFREG)
                    or m.external_attr & 0x10 or m.flag_bits != 0
                    or m.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or m.extra or m.comment or m.header_offset != 0
                    or not 0 < m.compress_size <= expected_zip_bytes
                    or not 0 < m.file_size <= SYNTHETIC_EXPANDED_LIMIT
                    or (m.compress_type == zipfile.ZIP_STORED
                        and m.compress_size != m.file_size)):
                return hold("synthetic_zip_member_rejected")
            expanded = m.file_size
    except (zipfile.BadZipFile, UnicodeError, ValueError, NotImplementedError):
        return hold("synthetic_zip_invalid")
    return {**p0a_capacity_fixture(planned_member_bytes=expanded, **base),
            "synthetic_metadata_accepted": True,
            "advertised_planned_member_bytes": expanded,
            "member_payload_verified": False}
