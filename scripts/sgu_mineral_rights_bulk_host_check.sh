#!/bin/bash
# MRR-003c offline host qualification; never imports or runs HEAD transport.
set -euo pipefail
if [[ "$#" != 0 ]]; then
  echo "HOLD: bulk host check accepts no arguments"
  exit 2
fi
if ! printf '%s  %s\n' '5b98d548a26112cdeefaea36b1d01e03cedbee43b99f36786215f921a7a4005c' scripts/sgu_mineral_rights_bulk_metadata_contract.py '624e7f47d6ceae021e7f0bb9dea16bc21aea90b96d2746a50d99f88cbf3e3aef' scripts/sgu_mineral_rights_bulk_head.py | /usr/bin/sha256sum --check --status; then
  echo "HOLD: bulk contract or transport pin mismatch"
  exit 2
fi
echo "MRR bulk code pins matched"
if [[ ! -x /usr/bin/python3 || ! -x /usr/bin/timeout || ! -x /usr/bin/env ]]; then
  echo "HOLD: fixed host executable unavailable"
  exit 2
fi
/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 /usr/bin/python3 -I -B -c '
import sys
v = sys.version_info
print("MRR bulk host Python {}.{}.{}".format(v.major, v.minor, v.micro), flush=True)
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
echo "MRR bulk host qualification PASS"
