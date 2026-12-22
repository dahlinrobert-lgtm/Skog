"""Inert review-packet rehearsal for a future disposable execution boundary.

The records are artificial assertions, not attestation or permission. No
filesystem, network, crypto verification, process, VM or provider interface.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_disposable_review_contract"}')
    raise SystemExit(2)

import hashlib
from types import MappingProxyType

# Fixed fixture bytes, never production packages, manifests or artifacts.
FIXTURE_MANIFEST = b"synthetic publisher reference: isolated finite fixture v1"
FIXTURE_PACKAGE = b"synthetic package bytes: isolated finite fixture v1"
FIXTURE_ARTIFACT = b"synthetic inert artifact: isolated finite fixture v1"
MAX_FIXTURE_BYTES = 4096
MAX_EVIDENCE_MS = 10000
REVIEW_ID = "fixture_disposable_review_v1"
RUN_ID = "fixture_execution_v1"


def _sha(data):
    return hashlib.sha256(data).hexdigest()


PLAN = MappingProxyType({
    "synthetic_only": True, "review_id": REVIEW_ID, "run_id": RUN_ID,
    "boundary": "fixture_disposable_guest",
    "external_enforcement": True, "guest_network_attached": False,
    "shared_host_paths": False, "credentials_present": False,
    "provider_contact": False, "owner_files": False,
    "whole_tree_supervision": True, "separate_observer": True,
    "reference_review_before_execution": True,
    "artifact_sha256": _sha(FIXTURE_ARTIFACT),
})
REFERENCE = MappingProxyType({
    "synthetic_only": True, "review_id": REVIEW_ID,
    "role": "fixture_independent_reference_reviewer",
    "reference_origin": "fixture_publisher_manifest",
    "manifest_sha256": _sha(FIXTURE_MANIFEST),
    "package_sha256": _sha(FIXTURE_PACKAGE),
    "artifact_sha256": _sha(FIXTURE_ARTIFACT),
    "signature_or_authenticated_digest_reviewed": True,
    "build_recipe_reviewed": True,
    "runtime_dependency_custody_reviewed": True,
})
EXECUTION = MappingProxyType({
    "synthetic_only": True, "review_id": REVIEW_ID, "run_id": RUN_ID,
    "role": "fixture_executor", "artifact_before_sha256": _sha(FIXTURE_ARTIFACT),
    "artifact_after_sha256": _sha(FIXTURE_ARTIFACT),
    "package_sha256": _sha(FIXTURE_PACKAGE), "fixed_harmless_input_only": True,
    "normal_exit_observed": True, "stall_case_dispatched": True,
    "owner_or_provider_operations": 0,
})
OBSERVER = MappingProxyType({
    "synthetic_only": True, "review_id": REVIEW_ID, "run_id": RUN_ID,
    "role": "fixture_external_observer",
    "artifact_sha256": _sha(FIXTURE_ARTIFACT),
    "boundary_configuration_readback": True,
    "outside_control_before": True, "outside_control_after": True,
    "external_enforcement_observed": True,
    "guest_network_unattached": True, "guest_shared_paths_absent": True,
    "negative_control_refused": True,
    "normal_tree_empty": True, "stall_tree_empty": True,
    "external_deadline_action_observed": True,
    "boundary_disposed": True, "evidence_retained_outside": True,
    "owner_or_provider_operations": 0,
})


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()))


def _report(reason, consistent=False):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_review_packet_consistent": consistent,
            "actual_independent_reference_verified": False,
            "actual_runtime_provenance_verified": False,
            "actual_network_isolation_verified": False,
            "hard_os_deadline_verified": False,
            "disposable_execution_authorized": False,
            "private_windows_check_authorized": False,
            "native_binding_authorized": False,
            "certificate_check_authorized": False,
            "listing_authorized": False, "download_authorized": False}


def rehearse_review(plan, manifest, package, artifact, reference, execution, observer):
    """Check one fixed artificial packet, with no arbitrary execution input.

    Roles, signatures and observations are claims only. Success confirms
    fixture consistency and can never establish authentic independent evidence.
    """
    if not _exact(plan, PLAN):
        return _report("fixture_plan_rejected")
    blobs = (manifest, package, artifact)
    expected = (FIXTURE_MANIFEST, FIXTURE_PACKAGE, FIXTURE_ARTIFACT)
    if any(type(data) is not bytes or not 1 <= len(data) <= MAX_FIXTURE_BYTES
           for data in blobs) or blobs != expected:
        return _report("fixture_bytes_rejected")
    if not _exact(reference, REFERENCE):
        return _report("fixture_reference_rejected")
    if not _exact(execution, EXECUTION):
        return _report("fixture_execution_rejected")
    if type(observer) is not dict:
        return _report("fixture_observer_rejected")
    time_keys = {"ready_ms", "deadline_action_ms", "tree_empty_ms", "disposed_ms"}
    if set(observer) != set(OBSERVER) | time_keys or not _exact(
            {key: observer[key] for key in OBSERVER}, OBSERVER):
        return _report("fixture_observer_rejected")
    times = tuple(observer[key] for key in
                  ("ready_ms", "deadline_action_ms", "tree_empty_ms", "disposed_ms"))
    if (any(type(t) is not int or not 0 <= t <= MAX_EVIDENCE_MS for t in times)
            or not times[0] < times[1] < times[2] <= times[3]
            or times[1] - times[0] > 1000):
        return _report("fixture_observer_time_rejected")
    return _report("synthetic_review_packet_complete", True)
