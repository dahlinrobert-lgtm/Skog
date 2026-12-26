"""Generate review-only sealed YAML text; never installs or dispatches."""
import base64
import hashlib
from pathlib import Path
import runpy

ROOT = Path(__file__).parent
ADAPTER = "pm035-private-metadata-runner.py"
CANDIDATE = "pm035-private-metadata-runner.yml.txt"


def render(root=ROOT):
    # Load trusted review code from the local candidate (no provider call).
    adapter = (root / ADAPTER).read_bytes()
    ns = runpy.run_path(str(root / ADAPTER))
    sources = {n: (root / n).read_bytes() for n in ns["PINS"]}
    ns["validate_sources"](sources)
    payload = {n: base64.b64encode(b).decode("ascii") for n, b in sources.items()}
    encoded = base64.b64encode(adapter).decode("ascii")
    # Inline Python bootstrap verifies adapter bytes before execution; no checkout,
    # package install, GitHub token input or user values interpolated in shell.
    script = [
        "import base64, hashlib",
        "raw = base64.b64decode(" + repr(encoded) + ", validate=True)",
        "if hashlib.sha256(raw).hexdigest() != " + repr(hashlib.sha256(adapter).hexdigest()) + ":",
        "    raise SystemExit(2)",
        'ns = {"__name__": "pm035_candidate"}',
        'exec(compile(raw, "sealed-adapter", "exec"), ns)',
        "payload = " + repr(payload),
        'raise SystemExit(ns["candidate"](payload))',
    ]
    header = """# INERT REVIEW FIXTURE ONLY. Not installed or authorized as a workflow.
name: PM035 private metadata 01 (one-shot candidate)
on:
  workflow_dispatch:
    inputs:
      confirm:
        description: Explicit approved RUN-METADATA-ONLY:<reviewed SHA>
        required: true
        type: string
        default: DO-NOT-RUN
permissions: {}
jobs:
  metadata:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - name: Validate scope and stage private metadata receipt
        id: stage
        shell: bash
        env:
          PM_REPO: ${{ github.repository }}
          PM_REF: ${{ github.ref }}
          PM_PRIVATE: ${{ github.event.repository.private }}
          PM_ACTOR: ${{ github.actor }}
          PM_TRIGGER: ${{ github.triggering_actor }}
          PM_EVENT: ${{ github.event_name }}
          PM_RUN: ${{ github.run_number }}
          PM_ATTEMPT: ${{ github.run_attempt }}
          PM_WORKFLOW_REF: ${{ github.workflow_ref }}
          PM_HEAD: ${{ github.sha }}
          PM_WORKFLOW_SHA: ${{ github.workflow_sha }}
          PM_CONFIRM: ${{ inputs.confirm }}
        run: |
          set -euo pipefail
          umask 077
          python3 -I -S -B - <<'PM035_SEALED_PY'
"""
    footer = """          PM035_SEALED_PY
      - name: Upload single private original ZIP without re-archiving
        if: ${{ success() && steps.stage.outputs.packaged == 'true' }}
        uses: actions/upload-artifact@PIN
        with:
          path: ${{ steps.stage.outputs.path }}
          archive: false
          if-no-files-found: error
          retention-days: 3
          overwrite: false
          include-hidden-files: false
      - name: Distinguish metadata consistency from HOLD
        if: ${{ success() && steps.stage.outputs.packaged == 'true' }}
        shell: bash
        env:
          TRANSPORT_RESULT: ${{ steps.stage.outputs.transport }}
        run: |
          set -euo pipefail
          if [[ "$TRANSPORT_RESULT" != "CONSISTENT_METADATA_ONLY" ]]; then
            printf '%s\\n' 'PM035_METADATA_HOLD'
            exit 2
          fi
          printf '%s\\n' 'PM035_METADATA_CONSISTENCY_REPORTED_NO_RELEASE'
"""
    return header + "".join("          " + line + "\n" for line in script) + footer.replace("PIN", ns["UPLOAD_PIN"])


if __name__ == "__main__":
    # Explicit offline stdout generation. No workflow path mutation.
    print(render(), end="")
