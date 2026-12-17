"""Offline inspection of a downloaded plan-only artifact.

Expected identity/digests must be obtained independently from GitHub metadata
and the job log. This is not a GitHub client, signer, approval ledger, egress
proof or permission to run a pilot. The receipt always denies execution.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import stat
import sys
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_plan_only as generator

MAX_ZIP = 64 * 1024
MAX_MEMBER = 4096
NAMES = {"plan.json", "evidence.json", "SHA256SUMS"}


class ReviewRejected(ValueError):
    """Fixed diagnostic codes; do not echo archive data or arbitrary paths."""


def require(condition, code):
    if not condition:
        raise ReviewRejected(code)


@dataclass(frozen=True)
class Expected:
    revision: str
    run_id: str
    run_attempt: str
    artifact_id: str
    archive_bytes: int
    archive_sha256: str
    plan_sha256: str

    def __post_init__(self):
        require(type(self.revision) is str and re.fullmatch(r"[a-f0-9]{40}", self.revision)
                is not None and self.revision != "0"*40, "invalid_revision")
        for value in (self.run_id, self.run_attempt, self.artifact_id):
            require(type(value) is str and re.fullmatch(r"[1-9][0-9]{0,19}", value)
                    is not None, "invalid_identity")
        for value in (self.archive_sha256, self.plan_sha256):
            require(type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value)
                    is not None, "invalid_digest")
        require(type(self.archive_bytes) is int and 0 < self.archive_bytes <= MAX_ZIP,
                "invalid_archive_size")


def _members(raw, names=NAMES):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = archive.infolist()
            require(len(members) == len(names) and {m.filename for m in members} == names,
                    "unexpected_archive_members")
            result = {}
            for entry in members:
                kind = stat.S_IFMT(entry.external_attr >> 16)
                require(entry.orig_filename == entry.filename and not entry.is_dir() and kind in (0, stat.S_IFREG)
                        and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        and not entry.flag_bits & 1 and 0 < entry.file_size <= MAX_MEMBER,
                        "invalid_archive_member")
                # No filesystem extraction. Bound decompression even if metadata lied.
                with archive.open(entry) as stream:
                    value = stream.read(MAX_MEMBER + 1)
                require(len(value) == entry.file_size <= MAX_MEMBER, "invalid_member_size")
                result[entry.filename] = value
            return result
    except (OSError, EOFError, RuntimeError, NotImplementedError, UnicodeError, zipfile.BadZipFile, zlib.error):
        raise ReviewRejected("invalid_zip") from None


def _evidence(raw, expected, plan):
    try:
        value = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        raise ReviewRejected("invalid_evidence") from None
    require(type(value) is dict, "invalid_evidence")
    py = value.get("python_version")
    flags = value.get("environment_override_present")
    require(type(py) is str and re.fullmatch(r"3\.12\.[0-9]{1,4}", py) is not None,
            "unexpected_python_version")
    require(type(flags) is dict and set(flags) == set(generator.OVERRIDES)
            and all(type(x) is bool for x in flags.values()), "invalid_override_flags")
    exact = {
        "schema": "rewetting-pilot-plan-only-evidence-v1",
        "status": "plan_only",
        "repository": generator.REPOSITORY,
        "ref": generator.REF,
        "checkout_revision": expected.revision,
        "workflow_revision": expected.revision,
        "workflow_ref": f"{generator.REPOSITORY}/{generator.WORKFLOW}@{generator.REF}",
        "run_id": expected.run_id,
        "run_attempt": expected.run_attempt,
        "runner_environment": "github-hosted",
        "runner_os": "Linux",
        "runner_arch": "X64",
        "python_version": py,
        "checkout_clean_tracked_and_nonignored": True,
        "environment_override_present": flags,
        "plan_sha256": expected.plan_sha256,
        "plan_bytes": len(plan),
        "owner_approval_verified": False,
        "runner_egress_verified": False,
        "source_dns_checked": False,
        "source_tls_checked": False,
        "live_enabled": False,
        "source_contact_performed": False,
        "publication_performed": False,
        "source_completeness": "unknown",
        "source_freshness": "unknown",
    }
    # Exact canonical comparison rejects duplicate keys, alternate types,
    # additional fields or manipulated authority even if hashes were recomputed.
    require(raw == generator.canonical_json(exact), "evidence_scope_mismatch")
    return any(flags.values())


def review(raw, expected):
    require(type(expected) is Expected, "invalid_expected_context")
    require(type(raw) is bytes and len(raw) == expected.archive_bytes
            and 0 < len(raw) <= MAX_ZIP, "archive_size_mismatch")
    require(generator.sha256(raw) == expected.archive_sha256, "archive_digest_mismatch")
    files = _members(raw)
    manifest = "".join(f"{generator.sha256(files[name])}  {name}\n"
                       for name in ("evidence.json", "plan.json")).encode("ascii")
    require(files["SHA256SUMS"] == manifest, "manifest_mismatch")
    try:
        gate.validate_plan(files["plan.json"], expected_revision=expected.revision,
                           expected_sha256=expected.plan_sha256)
    except gate.PilotRejected:
        raise ReviewRejected("canonical_plan_mismatch") from None
    overrides = _evidence(files["evidence.json"], expected, files["plan.json"])
    return {
        "schema": "rewetting-pilot-artifact-review-v1",
        "status": "plan_artifact_verified",
        "repository": generator.REPOSITORY,
        "revision": expected.revision,
        "run_id": expected.run_id,
        "run_attempt": expected.run_attempt,
        "artifact_id": expected.artifact_id,
        "archive_bytes": expected.archive_bytes,
        "archive_sha256": expected.archive_sha256,
        "plan_sha256": expected.plan_sha256,
        "evidence_sha256": generator.sha256(files["evidence.json"]),
        "manifest_sha256": generator.sha256(manifest),
        "environment_overrides_present": overrides,
        "required_before_execution": [
            "review_intended_runner_egress_and_dns_policy",
            "bind_reviewed_activation_revision_and_exact_plan",
            "verify_explicit_owner_approval_and_single_use_expiry",
        ] + (["resolve_reported_environment_overrides"] if overrides else []),
        "trusted_owner_approval_verified": False,
        "runner_egress_verified": False,
        "source_dns_checked": False,
        "source_tls_checked": False,
        "execution_allowed": False,
        "live_enabled": False,
        "publication_allowed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    for name in ("revision", "run-id", "run-attempt", "artifact-id", "archive-sha256", "plan-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--archive-bytes", required=True, type=int)
    args = parser.parse_args()
    try:
        expected = Expected(args.revision, args.run_id, args.run_attempt, args.artifact_id,
                            args.archive_bytes, args.archive_sha256, args.plan_sha256)
        with args.archive.open("rb") as stream:
            raw = stream.read(MAX_ZIP + 1)
        result = review(raw, expected)
        print(generator.canonical_json(result).decode("ascii"))
        return 0
    except (ReviewRejected, OSError):
        print("Offline artifact review rejected; execution remains disabled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
