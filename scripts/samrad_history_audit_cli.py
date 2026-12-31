"""Owner-gated, aggregate-only Samråd history identity audit entrypoint.

The separate manual workflow binds the exact execution commit and approval inputs.
This process checks that binding again; no source access, writes or publication.
"""
import json
import os
import subprocess

from .samrad_archive_receipt import sha
from .samrad_compatibility_audit import OID, REPOSITORY, github_reader
from .samrad_dual_profile_audit import PINS_SHA256, COHORT_SHA256, _read_metadata
from .samrad_history_audit import BUNDLE_PIN_SHA256, aggregate_history_support
from .samrad_history_host import ROOT, apply_host_limits, load_identity_helpers

OWNER = "dahlinrobert-lgtm"
WORKFLOW_REF = REPOSITORY + "/.github/workflows/samrad-history-identity-audit.yml@refs/heads/main"
METADATA = (
    ("samrad-s3d-pins-20261230.json", PINS_SHA256),
    ("samrad-s3d-profile-cohort-20261230.json", COHORT_SHA256),
    ("samrad-s3d-history-bundle-20261231.json", BUNDLE_PIN_SHA256),
)


def approval_matches(env):
    expected = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_REF": "refs/heads/main",
                "GITHUB_WORKFLOW_REF": WORKFLOW_REF, "GITHUB_RUN_ATTEMPT": "1",
                "GITHUB_ACTOR": OWNER, "GITHUB_TRIGGERING_ACTOR": OWNER,
                "CONFIRM_HISTORY_AUDIT": "true", "APPROVED_PINS_SHA256": PINS_SHA256,
                "APPROVED_COHORT_SHA256": COHORT_SHA256,
                "APPROVED_BUNDLE_SHA256": BUNDLE_PIN_SHA256}
    execution = env.get("EXPECTED_EXECUTION_SHA", "")
    workflow = env.get("GITHUB_WORKFLOW_SHA", "")
    return (all(env.get(key) == value for key, value in expected.items())
            and isinstance(execution, str) and OID.fullmatch(execution) is not None
            and env.get("APPROVED_EXECUTION_SHA") == execution
            and isinstance(workflow, str) and OID.fullmatch(workflow) is not None
            and env.get("APPROVED_WORKFLOW_SHA") == workflow)


def checkout_head(root):
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                            check=True, capture_output=True, text=True, timeout=5)
    return result.stdout.strip()


def run(env, root=ROOT):
    """Call from a dedicated process. Never emit exception details or input rows."""
    report = {"status": "HOLD", "reason": "approval_or_setup_failure",
              "attempted_reads": 0, "publication_authorized": False,
              "absence_authorized": False, "baseline_authorized": False,
              "event_authorized": False, "runner_attested": False,
              "source_total_reconciled": False}
    try:
        if not approval_matches(env):
            return report
        if checkout_head(root) != env["EXPECTED_EXECUTION_SHA"]:
            return report
        apply_host_limits()
        helpers = load_identity_helpers(root / "scripts/build_harvest_event_bundle.py")
        raw = []
        for filename, digest in METADATA:
            value = _read_metadata(root / "docs/snapshot-rehearsals" / filename)
            if sha(value) != digest:
                return report
            raw.append(value)
        # The underlying aggregate additionally validates metadata shapes, digests,
        # exact ordered membership, counts and byte ceilings before this factory.
        return aggregate_history_support(*raw, approved_pins_sha256=PINS_SHA256,
            approved_cohort_sha256=COHORT_SHA256, approved_bundle_sha256=BUNDLE_PIN_SHA256,
            reader_factory=lambda: github_reader(env.get("GITHUB_TOKEN")), **helpers)
    except Exception:
        return report


def main():
    report = run(os.environ)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS_IDENTITY_SUPPORT_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
