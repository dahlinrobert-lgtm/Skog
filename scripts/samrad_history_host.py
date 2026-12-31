"""S3d.4b2: bounded Linux/CPython host and pinned builder identity seam.

No live reader or data access. This module is used by a PR-only host rehearsal;
a later immutable, owner-approved run must use the same guard before any read.
"""
import ast
import hashlib
import json
from pathlib import Path
import platform
import resource
import signal
import sys
from typing import Any

BUILDER_SHA256 = "419b7517b2ff17b779bd73e17daf5a1e7cd0688c3c1e13de2a53dc504cd52b22"
MAX_BUILDER_BYTES = 64 * 1024
ADDRESS_BYTES = 2 * 1024**3
CPU_SECONDS = 480
WALL_SECONDS = 540
ROOT = Path(__file__).resolve().parents[1]
HELPERS = ("canonical_hash", "usable_case_number")


def need(ok):
    if not ok:
        raise ValueError("history host HOLD")


def load_identity_helpers(path):
    """Use only the two exact reviewed builder definitions, no module import.

    Never execute source with a different digest. The pinned definitions use
    only standard-library json/hashlib and builtins, no geometry, files or I/O.
    No dynamic dependency installation or production builder change.
    """
    with path.open("rb") as stream:
        raw = stream.read(MAX_BUILDER_BYTES + 1)
    need(len(raw) <= MAX_BUILDER_BYTES and hashlib.sha256(raw).hexdigest() == BUILDER_SHA256)
    tree = ast.parse(raw)
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in HELPERS]
    need(len(nodes) == len(HELPERS) and {node.name for node in nodes} == set(HELPERS)
         and all(not node.decorator_list for node in nodes))
    env = {"Any": Any, "json": json, "hashlib": hashlib}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<pinned-builder-identity>", "exec"), env)
    return {name: env[name] for name in HELPERS}


def apply_host_limits():
    """Only call in a dedicated subprocess, before any approved blob access.

    Limits stop this process, not all runner activity. Wall timer defaults to
    terminating the process; no partial successful result is emitted on expiry.
    """
    need(platform.system() == "Linux" and sys.implementation.name == "cpython"
         and sys.version_info[:2] == (3, 12) and sys.maxsize > 2**32)
    limits = ((resource.RLIMIT_AS, ADDRESS_BYTES), (resource.RLIMIT_CPU, CPU_SECONDS))
    # Do not silently relax or accept tighter pre-existing limits.
    for kind, value in limits:
        current = resource.getrlimit(kind)
        need(all(x == resource.RLIM_INFINITY or x >= value for x in current))
    need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0))
    for kind, value in limits:
        resource.setrlimit(kind, (value, value))
        need(resource.getrlimit(kind) == (value, value))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    need(resource.getrlimit(resource.RLIMIT_CORE) == (0, 0))
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.alarm(WALL_SECONDS)


def rehearsal():
    """No network, source data, archive, or bundle access."""
    report = {"status": "HOLD", "reason": "host_or_helper_hold",
              "publication_authorized": False, "data_read_authorized": False}
    try:
        apply_host_limits()
        helpers = load_identity_helpers(ROOT / "scripts/build_harvest_event_bundle.py")
        need(helpers["canonical_hash"]({"b": 2, "a": 1})
             == hashlib.sha256(b'{"a":1,"b":2}').hexdigest())
        need(helpers["usable_case_number"](" saknas ") is None)
        need(helpers["usable_case_number"](" Synthetic ") == "Synthetic")
        report.update(status="PASS_HOST_CONTRACT_ONLY", reason="limits_and_helpers_verified",
                      address_bytes=ADDRESS_BYTES, cpu_seconds=CPU_SECONDS,
                      wall_seconds=WALL_SECONDS)
    except Exception:
        pass
    return report


def main():
    report = rehearsal()
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS_HOST_CONTRACT_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
