"""Generate a local plan-only evidence bundle for a manual main workflow.

No source DNS/network calls, live transport, approval, publisher or credentials.
GitHub metadata is context evidence, not cryptographic attestation of identity,
network policy or runner integrity. Only a separate reviewed pilot may go live.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_live_exchange_candidate as live

REPOSITORY = "dahlinrobert-lgtm/Skog"
WORKFLOW = ".github/workflows/rewetting-pilot-plan-only.yml"
REF = "refs/heads/main"
OUTPUT = "rewetting-plan-only"
OVERRIDES = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "SSL_CERT_FILE", "SSL_CERT_DIR", "PYTHONPATH", "PYTHONHOME")


class PlanOnlyRejected(ValueError):
    """Fixed diagnostic codes; no environment values, payload or Git output."""


def require(condition, code):
    if not condition:
        raise PlanOnlyRejected(code)


def canonical_json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def _git(root, *args):
    # Local-only commands. Do not allow inherited GIT_DIR/INDEX/CONFIG overrides.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        result = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                                env=env, capture_output=True, check=True, timeout=30)
        return result.stdout.decode("utf-8").strip()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        raise PlanOnlyRejected("local_git_check_failed") from None


def verify_checkout(root, revision):
    require(Path(_git(root, "rev-parse", "--show-toplevel")).resolve() == root,
            "checkout_root_mismatch")
    require(_git(root, "rev-parse", "--verify", "HEAD") == revision, "checkout_revision_mismatch")
    require(_git(root, "status", "--porcelain=v1", "--untracked-files=all",
                 "--ignore-submodules=none") == "", "checkout_not_clean")


def validate_context(root, env):
    for name, value in {
        "GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": REPOSITORY,
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": REF,
        "GITHUB_WORKFLOW_REF": f"{REPOSITORY}/{WORKFLOW}@{REF}",
        "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "Linux",
        "RUNNER_ARCH": "X64",
    }.items():
        require(env.get(name) == value, "unsupported_workflow_context")
    revision = env.get("GITHUB_SHA")
    require(type(revision) is str and re.fullmatch(r"[0-9a-f]{40}", revision)
            is not None and revision != "0"*40, "invalid_revision")
    require(env.get("GITHUB_WORKFLOW_SHA") == revision, "workflow_revision_mismatch")
    for name in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        value = env.get(name)
        require(type(value) is str and re.fullmatch(r"[1-9][0-9]{0,19}", value)
                is not None, "invalid_run_identity")
    workspace = env.get("GITHUB_WORKSPACE")
    require(type(workspace) is str and bool(workspace) and Path(workspace).is_absolute()
            and Path(workspace).resolve() == root, "workspace_mismatch")
    require(sys.version_info[:2] == (3, 12), "unexpected_python_version")
    return revision


def generate(root, env):
    """Create exactly three files outside the checkout; no overwrite/reuse.

    Caller-supplied env for tests is not authorization. Main passes os.environ.
    """
    root = Path(root).resolve(strict=True)
    revision = validate_context(root, env)
    verify_checkout(root, revision)
    require(live.LIVE_ENABLED is False, "live_candidate_not_disabled")
    temp_value = env.get("RUNNER_TEMP")
    require(type(temp_value) is str and bool(temp_value) and Path(temp_value).is_absolute(),
            "invalid_runner_temp")
    temp = Path(temp_value).resolve(strict=True)
    require(temp.is_dir() and not temp.is_relative_to(root), "runner_temp_inside_checkout")
    output = temp / OUTPUT
    require(not output.exists() and not output.is_symlink(), "output_already_exists")

    plan = gate.canonical_plan(revision)
    digest = sha256(plan)
    gate.validate_plan(plan, expected_revision=revision, expected_sha256=digest)
    evidence = canonical_json({
        "schema": "rewetting-pilot-plan-only-evidence-v1",
        "status": "plan_only",
        "repository": REPOSITORY,
        "ref": REF,
        "checkout_revision": revision,
        "workflow_revision": env["GITHUB_WORKFLOW_SHA"],
        "workflow_ref": env["GITHUB_WORKFLOW_REF"],
        "run_id": env["GITHUB_RUN_ID"],
        "run_attempt": env["GITHUB_RUN_ATTEMPT"],
        "runner_environment": env["RUNNER_ENVIRONMENT"],
        "runner_os": env["RUNNER_OS"],
        "runner_arch": env["RUNNER_ARCH"],
        "python_version": ".".join(map(str, sys.version_info[:3])),
        "checkout_clean_tracked_and_nonignored": True,
        "environment_override_present": {name: any(k.upper() == name for k in env)
                                         for name in OVERRIDES},
        "plan_sha256": digest,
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
    })
    files = {"plan.json": plan, "evidence.json": evidence}
    manifest = "".join(f"{sha256(raw)}  {name}\n" for name, raw in sorted(files.items())).encode("ascii")
    files["SHA256SUMS"] = manifest
    output.mkdir(mode=0o700, exist_ok=False)
    for name, raw in files.items():
        with (output/name).open("xb") as stream:
            stream.write(raw)
    for name, raw in files.items():
        require((output/name).read_bytes() == raw, "bundle_readback_mismatch")
    gate.validate_plan((output/"plan.json").read_bytes(),
                       expected_revision=revision, expected_sha256=digest)
    verify_checkout(root, revision)
    return digest


def main():
    try:
        require(len(sys.argv) == 1, "unexpected_arguments")
        digest = generate(Path(__file__).resolve().parents[1], os.environ)
        print("Plan-only bundle verified. SHA-256: " + digest)
        return 0
    except (PlanOnlyRejected, gate.PilotRejected, OSError):
        # No arbitrary diagnostic values or workspace paths in CI log.
        print("Plan-only generation failed; no upload permitted.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
