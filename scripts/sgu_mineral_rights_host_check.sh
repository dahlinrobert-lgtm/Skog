#!/bin/bash
# Shared offline-only qualification; does not import or execute the SGU probe.
set -euo pipefail

if [[ "$#" != 0 ]]; then
  echo "HOLD: host check accepts no arguments"
  exit 2
fi
if ! printf '%s  %s\n' '88e0883e659339065d7e15f0ea97c374d888d8e611f5bcf4549912fd5390cc41' scripts/sgu_mineral_rights_metadata.py '6ad180870480af3ad8c5f2206be834c03edd843aa7482f6e33a43cefacfd0124' scripts/sgu_mineral_rights_runner.py | /usr/bin/sha256sum --check --status; then
  echo "HOLD: source or runner pin mismatch"
  exit 2
fi
echo "MRR host code pins matched"
if [[ ! -x /usr/bin/python3 || ! -x /usr/bin/timeout || ! -x /usr/bin/env ]]; then
  echo "HOLD: fixed host executable unavailable"
  exit 2
fi
/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 /usr/bin/python3 -I -B -c '
import sys
v = sys.version_info
print("MRR host Python {}.{}.{}".format(v.major, v.minor, v.micro), flush=True)
if sys.executable != "/usr/bin/python3" or v[:2] != (3, 12):
    print("HOLD: fixed Python interpreter contract mismatch", flush=True)
    raise SystemExit(2)
'
rc=0
/usr/bin/timeout --signal=TERM --kill-after=1s 0.1s /usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 /bin/sleep 5 || rc=$?
if [[ "$rc" != 124 ]]; then
  echo "HOLD: host timeout rehearsal failed"
  exit 2
fi
echo "MRR host qualification PASS"
