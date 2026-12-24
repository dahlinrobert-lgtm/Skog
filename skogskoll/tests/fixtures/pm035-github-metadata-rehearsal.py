"""Generate an inert GitHub Actions *fixture*, never a live workflow.

Only an offline synthetic rehearsal job is described. Actual provider GETs,
runtime acquisition, browser start, custody and workflow activation are
separate decisions. No API calls, dispatch, network or installation.
"""
import base64
import hashlib
from pathlib import Path
import sys
import textwrap

NAMES = {
    "pm035-playwright-metadata-preflight.py":
        (7540, "fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d"),
    "pm035-playwright-metadata-preflight.test.py":
        (5542, "56057420e7f611dc73e6af8256dc497561ab61c5bf997a0565d90712b0d57a66"),
    "pm035-playwright-metadata-transport.py":
        (11622, "33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2"),
    "pm035-playwright-metadata-transport.test.py":
        (9995, "82a93cf05b3d0d7587e925435de5f0cef23dbf3cc953bd3d2daa44ed38c26dd3"),
}
DRAFT_NAME = "pm035-github-metadata-rehearsal.yml"
HEADER = """# INERT REVIEW FIXTURE. Not in .github/workflows. Do not copy/activate without
# separate owner approval, review of runner/cost/custody and fresh source pins.
# This job rehearses ONLY the existing fake-HTTP tests. Provider phase is absent.
name: PM035 metadata transport offline rehearsal (candidate)
"on":
  workflow_dispatch:
    inputs:
      confirmation:
        description: Explicit offline rehearsal only; no provider GET or browser
        type: choice
        required: true
        options:
          - DO-NOT-RUN
          - RUN-OFFLINE-REHEARSAL-ONCE
        default: DO-NOT-RUN
permissions: {}
concurrency:
  group: pm035-metadata-offline-rehearsal
  cancel-in-progress: false
jobs:
  offline-rehearsal:
    # Intentionally disabled even if misplaced under .github/workflows.
    # Enabling is a separate reviewed change, not part of this fixture.
    if: ${{ false && github.event_name == 'workflow_dispatch' && github.repository == 'dahlinrobert-lgtm/Skog' && github.ref == 'refs/heads/main' && github.run_attempt == 1 && inputs.confirmation == 'RUN-OFFLINE-REHEARSAL-ONCE' }}
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - name: Sealed sources and offline tests only
        shell: bash
        run: |
"""
START = """set -euo pipefail
umask 077
stage="$(/usr/bin/mktemp -d "${RUNNER_TEMP:?}/pm035-offline.XXXXXXXX")"
trap '/usr/bin/rm -rf -- "$stage"' EXIT
test -d "$stage"
test -x /usr/bin/python3.12
test "$(/usr/bin/uname -m)" = x86_64
mkdir -m 700 "$stage/tmp" "$stage/home"
"""
END = """# ONLY CLI tests with fake HTTP and inert child processes.
# Do not call the transport main, --private-output, or any provider.
for script in pm035-playwright-metadata-preflight.test.py pm035-playwright-metadata-transport.test.py; do
  if ! /usr/bin/timeout --signal=KILL 30s /usr/bin/env -i PATH=/usr/bin:/bin LANG=C LC_ALL=C HOME="$stage/home" TMPDIR="$stage/tmp" /usr/bin/python3.12 -I -S -B "$stage/$script" >"$stage/test-output.txt" 2>&1; then
    printf '%s\\n' '{"decision":"HOLD","stage":"offline_tests","offline_rehearsal_complete":false,"acquisition_authorized":false,"browser_authorized":false}'
    exit 2
  fi
done
# No raw logs, artifacts or environment details; this is not OS-egress proof.
printf '%s\\n' '{"decision":"HOLD","stage":"offline_tests","offline_rehearsal_complete":true,"provider_phase_present":false,"actual_browser_runs":0,"acquisition_authorized":false,"browser_authorized":false}'
"""


def render(root):
    root = Path(root)
    script = START
    for name, (size, digest) in NAMES.items():
        raw = (root / name).read_bytes()
        if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("reviewed source drift")
        encoded = base64.b64encode(raw).decode("ascii")
        payload = "\n".join(textwrap.wrap(encoded, width=76))
        script += (
            f'/usr/bin/base64 --decode >"$stage/{name}" <<\'SEALED_SOURCE\'\n'
            f'{payload}\nSEALED_SOURCE\n'
            f'test "$(/usr/bin/wc -c < "$stage/{name}")" -eq {size}\n'
            f'printf \'%s  %s\\n\' \'{digest}\' "$stage/{name}" | /usr/bin/sha256sum --check --status\n'
        )
    script += END
    return (HEADER + textwrap.indent(script, "          ")).encode("utf-8")


def main():
    if sys.argv[1:] != ["--check"]:
        print("HOLD: --check only; no workflow activation, execution or network.", file=sys.stderr)
        return 2
    try:
        root = Path(__file__).parent
        if (root / DRAFT_NAME).read_bytes() != render(root):
            raise ValueError("draft drift")
    except (OSError, ValueError):
        print("HOLD: source or fixture drift.", file=sys.stderr)
        return 2
    print("HOLD: exact inert workflow fixture; no execution authorized.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
