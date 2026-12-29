"""Render inert review text from exact public source bytes. Never dispatch."""
import base64
import hashlib

PINS = {
    "pm035-offline-supervisor-host-01.py": "c6bfbe8ce0c4aaf5f155fa2dae19abdbfb9374b0cb6c08ea4cf5c8b81c562609",
    "pm035-runtime-evidence-supervisor-worker.py": "b31184b72a15704d6339ae8d754c9d4453d48f027d0c88849b3efdef89e59564",
    "pm035-runtime-evidence-supervisor-rehearsal.py": "d319ca0cdd94c1c099464b992395c2e1260a6a28e6b25fffa181373c15e93da5",
}
HEAD = """# INERT REVIEW FIXTURE ONLY. Not installed or authorized as a workflow.
name: PM035 offline supervisor host 01 (one-shot candidate)
on:
  workflow_dispatch:
    inputs:
      confirm:
        description: STOP - replace DO-NOT-RUN with approved RUN-OFFLINE-SUPERVISOR:<reviewed SHA> before final click
        required: true
        type: string
        default: DO-NOT-RUN
permissions: {}
jobs:
  offline-host:
    runs-on: ubuntu-24.04
    timeout-minutes: 3
    steps:
      - name: Validate scope and stage offline synthetic receipt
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
          timeout --signal=TERM --kill-after=5s 45s python3 -I -S -B - <<'PM035_SEALED_PY'
          import base64, hashlib
"""
TAIL = """          PM035_SEALED_PY
      - name: Upload single private synthetic JSON
        if: ${{ success() && steps.stage.outputs.packaged == 'true' }}
        uses: actions/upload-artifact@bbbca2ddaa5d8feaa63e36b76fdaad77386f024f
        with:
          path: ${{ steps.stage.outputs.path }}
          archive: false
          if-no-files-found: error
          retention-days: 3
          overwrite: false
          include-hidden-files: false
      - name: Distinguish offline observation from HOLD
        if: ${{ success() && steps.stage.outputs.packaged == 'true' }}
        shell: bash
        env:
          PM_RESULT: ${{ steps.stage.outputs.outcome }}
        run: |
          set -euo pipefail
          if [[ "$PM_RESULT" != "OFFLINE_SUPERVISOR_OBSERVED_NO_RELEASE" ]]; then
            printf '%s\\n' 'PM035_OFFLINE_HOST_HOLD'
            exit 2
          fi
          printf '%s\\n' 'PM035_OFFLINE_SUPERVISOR_OBSERVED_NO_RELEASE'
"""


def render(sources):
    if set(sources) != set(PINS):
        raise ValueError("exact source roster")
    for name, digest in PINS.items():
        raw = sources[name]
        if type(raw) is not bytes or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("exact source pin")
    text = HEAD
    for var, name in zip(("adapter", "worker", "supervisor"), PINS):
        b64 = base64.b64encode(sources[name]).decode("ascii")
        text += "          "+var+" = base64.b64decode("+repr(b64)+", validate=True)\n"
        text += "          if hashlib.sha256("+var+").hexdigest() != "+repr(PINS[name])+":\n"
        text += "              raise SystemExit(2)\n"
    text += '          ns = {"__name__": "pm035_candidate"}\n'
    text += '          exec(compile(adapter, "sealed-host-adapter", "exec"), ns)\n'
    text += '          raise SystemExit(ns["candidate"](worker, supervisor))\n'
    return (text+TAIL).encode("utf-8")
