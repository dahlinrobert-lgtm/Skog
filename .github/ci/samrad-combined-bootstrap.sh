#!/usr/bin/env bash
# Shared prospective real/PR-only route. No credentials, source or archives.
set -euo pipefail
: "${RUNNER_TEMP:?runner temp required}"
venv="$RUNNER_TEMP/samrad-combined-venv"
report="$RUNNER_TEMP/samrad-combined-install-report.json"
test ! -e "$venv"
test ! -L "$venv"
test ! -e "$report"
test ! -L "$report"
test "$(python -B -c 'import platform; print(platform.python_version())')" = "3.12.16"
python -m venv "$venv"
# No config-file index/extra index, cache, source distributions, retries or pip upgrade.
PIP_CONFIG_FILE=/dev/null timeout --kill-after=5s 180s "$venv/bin/python" -m pip --isolated install \
  --index-url https://pypi.org/simple --disable-pip-version-check --only-binary=:all: \
  --no-cache-dir --retries 0 --timeout 15 --report "$report" \
  -r .github/ci/samrad-combined-runtime-requirements.txt
"$venv/bin/python" -m pip --isolated check
"$venv/bin/python" -B -m scripts.samrad_combined_bootstrap_probe
