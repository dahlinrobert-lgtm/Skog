"""Arithmetic-only capacity model for the proposed Boden P0b two-domain fixture.

No filesystem, network, extraction, resource enforcement or approval. All inputs
are artificial scenario values; a fit must never be treated as runtime evidence.
"""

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
