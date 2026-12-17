"""Offline byte review of the completed *inert* run, never an activation grant.

Expected values originate outside the ZIP: GitHub run/artifact API and logs,
and exact-revision GitHub file bytes/blob IDs. Callers must verify provenance
independently. Receipt cannot authenticate identities or authorize a new run.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys

from scripts import rewetting_pilot_activation_candidate as candidate
from scripts import rewetting_pilot_artifact_review as archive
from scripts import rewetting_pilot_plan_only as base

NAMES = {"candidate.json", "SHA256SUMS"}
FALSE_FLAGS = (
    "actual_activation_run", "run_provenance_authenticated",
    "activation_review_verified", "approval_request_issued",
    "trusted_owner_approval_verified", "trusted_clock_verified",
    "authoritative_ledger_verified", "runner_egress_verified",
    "source_contact_authorized", "source_contact_performed",
    "execution_allowed", "publication_allowed", "live_enabled",
)


@dataclass(frozen=True)
class Expected:
    revision: str
    run_id: str
    run_attempt: str
    artifact_id: str
    archive_bytes: int
    archive_sha256: str
    candidate_sha256: str
    workflow_blob_sha: str
    entrypoint_blob_sha: str

    def __post_init__(self):
        # Reuse the same bounded archive/identity validation, not plan semantics.
        archive.Expected(self.revision, self.run_id, self.run_attempt,
                         self.artifact_id, self.archive_bytes,
                         self.archive_sha256, self.candidate_sha256)
        archive.require(self.run_attempt == "1", "only_first_attempt_allowed")
        for value in (self.workflow_blob_sha, self.entrypoint_blob_sha):
            archive.require(type(value) is str and re.fullmatch(r"[a-f0-9]{40}", value)
                            is not None and value != "0"*40, "invalid_blob_identity")


def _file_identity(raw, blob, path):
    archive.require(type(raw) is bytes and 0 < len(raw) <= candidate.MAX_FILE_BYTES,
                    "invalid_reviewed_file_size")
    actual = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    archive.require(actual == blob, "reviewed_file_blob_mismatch")
    return {"path": path, "git_blob_sha": actual, "sha256": base.sha256(raw),
            "bytes": len(raw)}


def review(raw, expected, workflow_bytes, entrypoint_bytes):
    archive.require(type(expected) is Expected, "invalid_expected_context")
    archive.require(type(raw) is bytes and len(raw) == expected.archive_bytes
                    and 0 < len(raw) <= archive.MAX_ZIP, "archive_size_mismatch")
    archive.require(base.sha256(raw) == expected.archive_sha256, "archive_digest_mismatch")
    files = archive._members(raw, NAMES)
    evidence = files["candidate.json"]
    archive.require(base.sha256(evidence) == expected.candidate_sha256,
                    "candidate_digest_mismatch")
    manifest = f"{expected.candidate_sha256}  candidate.json\n".encode("ascii")
    archive.require(files["SHA256SUMS"] == manifest, "manifest_mismatch")

    workflow = _file_identity(workflow_bytes, expected.workflow_blob_sha, candidate.WORKFLOW)
    entrypoint = _file_identity(entrypoint_bytes, expected.entrypoint_blob_sha, candidate.ENTRYPOINT)
    try:
        obj = json.loads(evidence)
    except (ValueError, UnicodeError, RecursionError):
        raise archive.ReviewRejected("invalid_candidate_evidence") from None
    archive.require(type(obj) is dict, "invalid_candidate_evidence")
    py = obj.get("python_version")
    flags = obj.get("environment_override_present")
    archive.require(type(py) is str and re.fullmatch(r"3\.12\.[0-9]{1,4}", py)
                    is not None, "unexpected_python_version")
    archive.require(type(flags) is dict and set(flags) == set(base.OVERRIDES)
                    and all(type(x) is bool for x in flags.values()), "invalid_override_flags")
    exact = {
        "schema": "rewetting-inert-activation-candidate-v1",
        "status": "inert_identity_observation_only",
        "repository": base.REPOSITORY,
        "ref": base.REF,
        "revision": expected.revision,
        "workflow": workflow,
        "entrypoint": entrypoint,
        "workflow_ref": f"{base.REPOSITORY}/{candidate.WORKFLOW}@{base.REF}",
        "run_id": expected.run_id,
        "run_attempt": "1",
        "runner_environment": "github-hosted",
        "runner_os": "Linux",
        "runner_arch": "X64",
        "python_version": py,
        "environment_override_present": flags,
        "checkout_clean_tracked_and_nonignored": True,
        **dict.fromkeys(FALSE_FLAGS, False),
    }
    # Rehashed alternate schema, duplicate/missing keys, or widened scope fails.
    archive.require(evidence == base.canonical_json(exact), "candidate_scope_mismatch")
    return {
        "schema": "rewetting-inert-activation-review-v1",
        "status": "inert_artifact_byte_reviewed",
        "repository": base.REPOSITORY,
        "revision": expected.revision,
        "run_id": expected.run_id,
        "run_attempt": "1",
        "artifact_id": expected.artifact_id,
        "archive_bytes": expected.archive_bytes,
        "archive_sha256": expected.archive_sha256,
        "candidate_sha256": expected.candidate_sha256,
        "manifest_sha256": base.sha256(manifest),
        "workflow": workflow,
        "entrypoint": entrypoint,
        "environment_overrides_present": any(flags.values()),
        "inert_run_reusable_for_activation": False,
        "required_before_execution": [
            "separate_reviewed_actual_activation_revision_and_new_run",
            "independently_authenticate_run_and_owner_approval",
            "protected_policy_and_trusted_clock",
            "authoritative_durable_single_use_reservation",
        ] + (["resolve_reported_environment_overrides"] if any(flags.values()) else []),
        **dict.fromkeys(FALSE_FLAGS, False),
    }


def _read(path, limit):
    with path.open("rb") as stream:
        return stream.read(limit + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "workflow-file", "entrypoint-file"):
        parser.add_argument("--"+name, required=True, type=Path)
    for name in ("revision", "run-id", "run-attempt", "artifact-id", "archive-sha256",
                 "candidate-sha256", "workflow-blob-sha", "entrypoint-blob-sha"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--archive-bytes", type=int, required=True)
    args = parser.parse_args()
    try:
        expected = Expected(args.revision, args.run_id, args.run_attempt, args.artifact_id,
                            args.archive_bytes, args.archive_sha256, args.candidate_sha256,
                            args.workflow_blob_sha, args.entrypoint_blob_sha)
        result = review(_read(args.archive, archive.MAX_ZIP), expected,
                        _read(args.workflow_file, candidate.MAX_FILE_BYTES),
                        _read(args.entrypoint_file, candidate.MAX_FILE_BYTES))
        print(base.canonical_json(result).decode("ascii"))
        return 0
    except (archive.ReviewRejected, OSError):
        print("Inert candidate review rejected; execution remains disabled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
