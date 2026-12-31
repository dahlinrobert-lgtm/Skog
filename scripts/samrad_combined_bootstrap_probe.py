"""Bounded qualification-only isolation/closure/installation observation.

No archive transport, credentials, data fetch, publication or runtime pin changes.
Selected local wheels are rehashed against observed digests, not independently
verified signatures. Exact closure and prior nine installed RECORD fingerprints
must match before this process can return PASS_BOOTSTRAP_OBSERVATION_ONLY.
"""
import json
import os
import platform
import re
import site
import sys
from importlib.metadata import distributions
from pathlib import Path
from urllib.parse import urlsplit, unquote

from .samrad_combined_runtime import PACKAGES, file_digest, fingerprint_distribution, observe_runtime
from .samrad_combined_schema import strict_format_checker
from .samrad_archive_receipt import decode, sha
from .samrad_combined_audit_cli import RUNTIME_FILE, runtime_matches
from .samrad_history_host import ROOT, apply_host_limits

EXPECTED = {**PACKAGES, "typing-extensions": "4.16.0"}
DIRECT = {"shapely", "pyproj", "jsonschema", "numpy"}
MAX_REPORT = 512 * 1024
HEX = re.compile(r"[0-9a-f]{64}")
BOOTSTRAP_PIN = "samrad-combined-bootstrap-pin-20261231.json"
BOOTSTRAP_SHA256 = "52c06e116b587b80d71ec42fd5d72803c60358ed0b316aed0a0be9a1b329c2ad"


def need(ok):
    if not ok:
        raise ValueError("bootstrap_hold")


def norm(name):
    need(type(name) is str and 0 < len(name) <= 80 and name.isascii())
    return re.sub(r"[-_.]+", "-", name).lower()


def selected_wheels(report, wheelhouse):
    """Report only allowlisted package metadata, never URLs or raw pip output."""
    need(type(report) is dict and report.get("version") == "1"
         and type(report.get("install")) is list
         and len(report["install"]) == len(EXPECTED))
    found = {}
    seen_paths = set()
    budget = {"bytes": 0, "files": 0}
    need(wheelhouse.resolve(strict=True) == wheelhouse and wheelhouse.is_dir())
    for item in report["install"]:
        name = norm(item["metadata"]["name"])
        version = item["metadata"]["version"]
        need(name in EXPECTED and name not in found and version == EXPECTED[name]
             and item["requested"] is (name in DIRECT)
             and item["is_direct"] is False and item["is_yanked"] is False)
        url = urlsplit(item["download_info"]["url"])
        need(url.scheme == "file" and not url.netloc and
             not url.query and not url.fragment)
        path = Path(unquote(url.path))
        need(path.parent == wheelhouse and path.suffix == ".whl"
             and path.resolve(strict=True) == path and path.is_file()
             and path not in seen_paths)
        seen_paths.add(path)
        # Re-read the exact downloaded wheel, not just pip's report hash.
        digest = file_digest(path, path.stat().st_size, budget).hexdigest()
        reported = item["download_info"]["archive_info"].get("hashes", {}).get("sha256")
        need(reported is None or reported == digest)
        found[name] = {"version": version, "requested": name in DIRECT, "wheel_sha256": digest}
    need(set(found) == set(EXPECTED) and set(wheelhouse.iterdir()) == seen_paths)
    return found


def installed_inventory(items, prefix):
    found = {}
    for dist in items:
        name = norm(dist.metadata["Name"])
        need(name not in found and name in (EXPECTED.keys() | {"pip"})
             and Path(dist.locate_file("")).resolve(strict=True).is_relative_to(prefix))
        need(type(dist.version) is str and 0 < len(dist.version) <= 80)
        if name != "pip":
            need(dist.version == EXPECTED[name])
        found[name] = dist
    need(set(found) == EXPECTED.keys() | {"pip"})
    return found


def probe():
    report = {"status": "HOLD", "reason": "isolation_hold", "data_read_authorized": False,
              "publication_authorized": False, "runtime_identity_qualified": False}
    try:
        prefix = (Path(os.environ["RUNNER_TEMP"]) / "samrad-combined-venv").resolve(strict=True)
        need(Path(sys.prefix).resolve(strict=True) == prefix
             and sys.prefix != sys.base_prefix and site.ENABLE_USER_SITE is False
             and platform.python_version() == "3.12.16"
             and "include-system-site-packages = false" in (prefix / "pyvenv.cfg").read_text().splitlines())
        report["reason"] = "install_report_hold"
        path = Path(os.environ["RUNNER_TEMP"]) / "samrad-combined-install-report.json"
        with path.open("rb") as stream:
            raw = stream.read(MAX_REPORT + 1)
        need(0 < len(raw) <= MAX_REPORT)
        pin_path = ROOT / "docs/snapshot-rehearsals" / BOOTSTRAP_PIN
        with pin_path.open("rb") as stream:
            bootstrap_raw = stream.read(16385)
        need(0 < len(bootstrap_raw) <= 16384 and sha(bootstrap_raw) == BOOTSTRAP_SHA256)
        bootstrap = decode(bootstrap_raw)
        wheelhouse = Path(os.environ["RUNNER_TEMP"]) / "samrad-combined-wheelhouse"
        report["selected_wheels"] = selected_wheels(json.loads(raw), wheelhouse)
        need(report["selected_wheels"] == bootstrap["selected_wheels"])
        report["reason"] = "closure_hold"
        installed = installed_inventory(distributions(), prefix)
        budget = {"bytes": 0, "files": 0}
        report["typing_extensions_record"] = fingerprint_distribution(installed["typing-extensions"], budget)
        report["pip_version"] = installed["pip"].version
        report["closure_count"] = len(installed) - 1
        need(report["pip_version"] == bootstrap["pip_version"]
             and report["typing_extensions_record"] == bootstrap["typing_extensions_record"])
        report["reason"] = "runtime_pin_hold"
        observation = observe_runtime()
        report["runtime_observation"] = observation
        pin = (ROOT / "docs/snapshot-rehearsals" / RUNTIME_FILE).read_bytes()
        need(runtime_matches(pin, observation))
        report["reason"] = "schema_format_observation_hold"
        checker = strict_format_checker()
        report["date_time_checker_active"] = (checker.conforms("2026-01-01T00:00:00Z", "date-time")
            and not checker.conforms("2026-02-30T00:00:00Z", "date-time")
            and not checker.conforms("not-a-date-time", "date-time"))
        need(report["date_time_checker_active"])
        report.update(status="PASS_BOOTSTRAP_OBSERVATION_ONLY",
                      reason="isolated_wheel_and_record_pins_and_date_time_match")
    except Exception:
        pass
    return report


def main():
    apply_host_limits()
    result = probe()
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS_BOOTSTRAP_OBSERVATION_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
