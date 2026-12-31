"""Staged, owner-gated combined replay. No production or source writes.

Workflow is deliberately unbound in S3d.4c1g. Only a later separately
reviewed immutable workflow binding may supply an execution SHA.
"""
import http.client
import json
import os
import re
import subprocess
import types

from .samrad_archive_receipt import canonical, decode, sha
from .samrad_compatibility_audit import OID, REPOSITORY
from .samrad_combined_candidate import _compose
from .samrad_combined_transport import _Transport, SYNTHETIC_TOKEN
from .samrad_combined_replay import _report
from .samrad_combined_runtime import observe_runtime
from .samrad_combined_schema import strict_format_checker
from .samrad_dual_profile_audit import _read_metadata
from .samrad_history_audit_cli import METADATA, OWNER, checkout_head
from .samrad_history_host import ROOT, apply_host_limits, load_identity_helpers
from .samrad_planned_context import CONTEXT_SHA256

RUNTIME_FILE = "samrad-combined-runtime-pin-20261231.json"
RUNTIME_SHA256 = "e1256378f3c8349ada929b740a56fa71445318dd41722e3b5df591b9f0327be8"
WORKFLOW_REF = REPOSITORY + "/.github/workflows/samrad-combined-replay-audit.yml@refs/heads/main"
ALL_METADATA = METADATA + (("samrad-s3d-planned-context-20261231.json", CONTEXT_SHA256),)
SCHEMA_SHA256 = "c87ca00397efd0cdb759f8997cf3912351c62915f3ad9b87954a42a119f31f6d"
VALIDATOR_SHA256 = "404eff4d4bb3114e79df00cc76310ff9fa3934fcaa3ecd12b12e88509d583011"


def approval_matches(env):
    expected = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_REF": "refs/heads/main",
                "GITHUB_WORKFLOW_REF": WORKFLOW_REF, "GITHUB_RUN_ATTEMPT": "1",
                "GITHUB_ACTOR": OWNER, "GITHUB_TRIGGERING_ACTOR": OWNER,
                "CONFIRM_COMBINED_AUDIT": "true",
                "APPROVED_RUNTIME_SHA256": RUNTIME_SHA256}
    for key, (_, digest) in zip(("PINS", "COHORT", "BUNDLE", "CONTEXT"), ALL_METADATA, strict=True):
        expected["APPROVED_" + key + "_SHA256"] = digest
    execution = env.get("EXPECTED_EXECUTION_SHA", "")
    workflow = env.get("GITHUB_WORKFLOW_SHA", "")
    return (all(env.get(key) == value for key, value in expected.items())
            and isinstance(execution, str) and OID.fullmatch(execution) is not None
            and env.get("APPROVED_EXECUTION_SHA") == execution
            and isinstance(workflow, str) and OID.fullmatch(workflow) is not None
            and env.get("APPROVED_WORKFLOW_SHA") == workflow)


def runtime_matches(pin_raw, observation):
    """Exact typed content and digest, not a version-only check."""
    try:
        return (type(pin_raw) is bytes and 0 < len(pin_raw) <= 16384
                and sha(pin_raw) == RUNTIME_SHA256
                and type(observation) is dict
                and observation.get("status") == "PASS_RUNTIME_OBSERVATION_ONLY"
                and canonical(decode(pin_raw)) == canonical(observation))
    except Exception:
        return False


def pinned_bytes(path, digest, maximum=256*1024):
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    if not (0 < len(raw) <= maximum and sha(raw) == digest):
        raise ValueError("pinned code HOLD")
    return raw


def verified_checkout(root, expected):
    return checkout_head(root) == expected and not subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
        check=True, capture_output=True, timeout=5).stdout


def load_schema_check(root):
    """Pinned validator with a diagnostic-local mandatory date-time checker."""
    schema = decode(pinned_bytes(root / "data-platform/schemas/event-bundle.schema.json", SCHEMA_SHA256))
    path = root / "data-platform/scripts/validate_event_bundle.py"
    source = pinned_bytes(path, VALIDATOR_SHA256)
    validator = types.ModuleType("combined_audit_validator")
    validator.__file__ = str(path)
    exec(compile(source, str(path), "exec"), validator.__dict__)
    validator.FormatChecker = strict_format_checker
    return lambda bundle: not validator.validate_bundle(bundle, schema)


def load_replay(root):
    helpers = load_identity_helpers(root / "scripts/build_harvest_event_bundle.py")
    schema_check = load_schema_check(root)
    from . import build_harvest_event_bundle as builder
    if builder.__file__ != str(root / "scripts/build_harvest_event_bundle.py"):
        raise ValueError("builder path HOLD")
    return dict(builder=builder.build_bundle,
                schema_check=schema_check,
                **helpers)


def run(env, root=ROOT):
    report = _report()
    report.update(reason="approval_or_setup_hold", runtime_identity_qualified=False, installed_record_pin_match=False,
                  approved_attempt=False)
    try:
        if not approval_matches(env) or not verified_checkout(root, env["EXPECTED_EXECUTION_SHA"]):
            return report
        apply_host_limits()
        report["reason"] = "metadata_hold"
        folder = root / "docs/snapshot-rehearsals"
        raw = [_read_metadata(folder / name) for name, _ in ALL_METADATA]
        if any(sha(value) != digest for value, (_, digest) in zip(raw, ALL_METADATA, strict=True)):
            return report
        report["reason"] = "runtime_hold"
        pin = _read_metadata(folder / RUNTIME_FILE)
        if sha(pin) != RUNTIME_SHA256 or not runtime_matches(pin, observe_runtime()):
            return report
        report["installed_record_pin_match"] = True
        report["reason"] = "builder_load_hold"
        helpers = load_replay(root)
        report["reason"] = "token_shape_hold"
        token = env.get("GITHUB_TOKEN", "")
        if (type(token) is not str or token == SYNTHETIC_TOKEN
                or re.fullmatch(r"[A-Za-z0-9_-]{20,256}", token) is None):
            return report
        # An unexpected escape from composition does not prove zero reads.
        report["reason"] = "composition_exception_hold"
        report["attempted_reads"] = None
        # The factory is constructed by _compose only after exact roster validation.
        report = _compose(*raw, transport_factory=lambda roster: _Transport(
            roster, connection_factory=http.client.HTTPSConnection, token=token), **helpers)
        report.update(runtime_identity_qualified=False, installed_record_pin_match=True, approved_attempt=True)
        if report["status"] == "PASS_STAGED_EXACT_COMPOSITION_ONLY":
            report["status"] = "PASS_SCOPED_REAL_DIAGNOSTIC_ONLY"
        return report
    except (Exception, SystemExit):
        return report


def main():
    report = run(os.environ)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS_SCOPED_REAL_DIAGNOSTIC_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
