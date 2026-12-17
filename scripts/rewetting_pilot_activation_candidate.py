"""Inert identity census for a future activation workflow.

Not an approval request, signed evidence, trusted clock or live entry point.
The completed census run must never be repurposed as an authorized live run.
No source requests, token acquisition, publisher or ledger reservation.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_plan_only as base

WORKFLOW = approval.PROPOSED_WORKFLOW
ENTRYPOINT = "scripts/rewetting_pilot_activation_candidate.py"
OUTPUT = "rewetting-inert-candidate"
MAX_FILE_BYTES = 64 * 1024


def checked_file(root, revision, relative):
    """Match bounded on-disk bytes against the exact committed regular blob."""
    path = root / relative
    base.require(path.resolve(strict=True) == path and path.is_file(),
                 "nonregular_candidate_file")
    tree = base._git(root, "ls-tree", revision, "--", relative)
    meta, sep, name = tree.partition("\t")
    fields = meta.split()
    base.require(sep and name == relative and len(fields) == 3 and
                 fields[:2] == ["100644", "blob"], "candidate_not_regular_blob")
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    base.require(0 < len(raw) <= MAX_FILE_BYTES, "invalid_candidate_file_size")
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    base.require(blob == fields[2], "candidate_blob_mismatch")
    return {"path": relative, "git_blob_sha": blob, "sha256": base.sha256(raw),
            "bytes": len(raw)}


def generate(root, env):
    root = Path(root).resolve(strict=True)
    # Reuse the existing local context policy after separately checking our path.
    base.require(env.get("GITHUB_WORKFLOW_REF") ==
                 f"{base.REPOSITORY}/{WORKFLOW}@{base.REF}", "wrong_candidate_workflow")
    base.require(env.get("GITHUB_RUN_ATTEMPT") == "1", "only_first_attempt_allowed")
    revision = base.validate_context(root, {**env, "GITHUB_WORKFLOW_REF":
                                            f"{base.REPOSITORY}/{base.WORKFLOW}@{base.REF}"})
    base.verify_checkout(root, revision)
    base.require(base.live.LIVE_ENABLED is False, "live_candidate_not_disabled")
    workflow = checked_file(root, revision, WORKFLOW)
    entrypoint = checked_file(root, revision, ENTRYPOINT)

    value = env.get("RUNNER_TEMP")
    base.require(type(value) is str and Path(value).is_absolute(), "invalid_runner_temp")
    temp = Path(value).resolve(strict=True)
    base.require(temp.is_dir() and not temp.is_relative_to(root), "runner_temp_inside_checkout")
    output = temp / OUTPUT
    base.require(not output.exists() and not output.is_symlink(), "output_already_exists")
    evidence = base.canonical_json({
        "schema": "rewetting-inert-activation-candidate-v1",
        "status": "inert_identity_observation_only",
        "repository": base.REPOSITORY,
        "ref": base.REF,
        "revision": revision,
        "workflow": workflow,
        "entrypoint": entrypoint,
        "workflow_ref": env["GITHUB_WORKFLOW_REF"],
        "run_id": env["GITHUB_RUN_ID"],
        "run_attempt": "1",
        "runner_environment": env["RUNNER_ENVIRONMENT"],
        "runner_os": env["RUNNER_OS"],
        "runner_arch": env["RUNNER_ARCH"],
        "python_version": ".".join(map(str, sys.version_info[:3])),
        "environment_override_present": {name: any(k.upper() == name for k in env)
                                         for name in base.OVERRIDES},
        "checkout_clean_tracked_and_nonignored": True,
        "actual_activation_run": False,
        "run_provenance_authenticated": False,
        "activation_review_verified": False,
        "approval_request_issued": False,
        "trusted_owner_approval_verified": False,
        "trusted_clock_verified": False,
        "authoritative_ledger_verified": False,
        "runner_egress_verified": False,
        "source_contact_authorized": False,
        "source_contact_performed": False,
        "execution_allowed": False,
        "publication_allowed": False,
        "live_enabled": False,
    })
    digest = base.sha256(evidence)
    files = {"candidate.json": evidence,
             "SHA256SUMS": f"{digest}  candidate.json\n".encode("ascii")}
    output.mkdir(mode=0o700, exist_ok=False)
    for name, raw in files.items():
        with (output/name).open("xb") as stream:
            stream.write(raw)
    for name, raw in files.items():
        base.require((output/name).read_bytes() == raw, "bundle_readback_mismatch")
    base.verify_checkout(root, revision)
    base.require(checked_file(root, revision, WORKFLOW) == workflow and
                 checked_file(root, revision, ENTRYPOINT) == entrypoint and
                 base.live.LIVE_ENABLED is False, "candidate_changed")
    return digest


def main():
    try:
        base.require(len(sys.argv) == 1, "unexpected_arguments")
        digest = generate(Path(__file__).resolve().parents[1], os.environ)
        print("Inert candidate evidence only. SHA-256: " + digest)
        return 0
    except (base.PlanOnlyRejected, OSError, RuntimeError):
        print("Inert candidate check failed; no upload permitted.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
