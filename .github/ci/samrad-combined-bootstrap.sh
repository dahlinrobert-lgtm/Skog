#!/usr/bin/env bash
# Shared prospective real/PR-only route. No credentials, source or archives.
set -euo pipefail
: "${RUNNER_TEMP:?runner temp required}"
venv="$RUNNER_TEMP/samrad-combined-venv"
report="$RUNNER_TEMP/samrad-combined-install-report.json"
wheelhouse="$RUNNER_TEMP/samrad-combined-wheelhouse"
test ! -e "$venv"
test ! -L "$venv"
test ! -e "$report"
test ! -L "$report"
test ! -e "$wheelhouse"
test ! -L "$wheelhouse"
test "$(python -B -c 'import platform; print(platform.python_version())')" = "3.12.16"
python -m venv "$venv"
# Require the observed venv bootstrap pip; no upgrade.
test "$("$venv/bin/python" -B -c 'from importlib.metadata import version; print(version("pip"))')" = "25.0.1"
mkdir "$wheelhouse"
# Fetch only exact reviewed wheels (all 10 hash-locked, no dependency expansion).
PIP_CONFIG_FILE=/dev/null timeout --kill-after=5s 90s "$venv/bin/python" -m pip --isolated download \
  --index-url https://pypi.org/simple --disable-pip-version-check --only-binary=:all: \
  --no-cache-dir --retries 0 --timeout 15 --no-deps --require-hashes --dest "$wheelhouse" \
  -r .github/ci/samrad-combined-wheels.txt
# Offline resolution preserves the four direct/six transitive REQUESTED flags.
PIP_CONFIG_FILE=/dev/null timeout --kill-after=5s 90s "$venv/bin/python" -m pip --isolated install \
  --no-index --find-links "$wheelhouse" --disable-pip-version-check --only-binary=:all: \
  --no-cache-dir --retries 0 --timeout 15 --report "$report" \
  -r .github/ci/samrad-combined-runtime-requirements.txt
"$venv/bin/python" -m pip --isolated check
"$venv/bin/python" -B -m scripts.samrad_combined_bootstrap_probe
