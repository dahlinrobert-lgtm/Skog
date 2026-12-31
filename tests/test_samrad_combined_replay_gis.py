"""Existing GIS CI route: isolated, size-shaped synthetic replay, real schema.

No dependency installation here, no live inputs. Runtime observation is not
immutable dependency attestation or fit proof for real geometry complexity.
"""
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
import unittest

from scripts.samrad_history_host import apply_host_limits, load_identity_helpers, ROOT


def pinned_bytes(path, expected, ceiling=128*1024):
    with path.open("rb") as stream:
        raw = stream.read(ceiling + 1)
    if len(raw) > ceiling or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("synthetic replay source pin HOLD")
    return raw


def run_probe(*, real_gis=True):
    started = time.monotonic()
    apply_host_limits()
    helpers = load_identity_helpers(ROOT / "scripts/build_harvest_event_bundle.py")
    schema = json.loads(pinned_bytes(ROOT / "data-platform/schemas/event-bundle.schema.json",
                 "c87ca00397efd0cdb759f8997cf3912351c62915f3ad9b87954a42a119f31f6d"))
    path = ROOT / "data-platform/scripts/validate_event_bundle.py"
    source = pinned_bytes(path, "404eff4d4bb3114e79df00cc76310ff9fa3934fcaa3ecd12b12e88509d583011")
    # Execute exact reviewed validator definitions with its real module path.
    import types
    validator = types.ModuleType("synthetic_pinned_validator")
    validator.__file__ = str(path)
    exec(compile(source, str(path), "exec"), validator.__dict__)
    from test_samrad_combined_replay import make_fixture, run_fixture, fixture_builder
    if real_gis:
        import pyproj
        import shapely
        # The test subprocess is isolated; no change to other tests or the
        # workstation. Network remains disabled throughout geometry work.
        pyproj.network.set_network_enabled(False)
        if pyproj.network.is_network_enabled():
            raise ValueError("PROJ network HOLD")
        from scripts import build_harvest_event_bundle
        build = build_harvest_event_bundle.build_bundle
        db = Path(pyproj.datadir.get_data_dir()) / "proj.db"
        with db.open("rb") as stream:
            raw = stream.read(64*1024*1024 + 1)
        if not (0 < len(raw) <= 64*1024*1024):
            raise ValueError("PROJ database bound HOLD")
        runtime = {"packages": {k: version(k) for k in ("shapely", "pyproj", "jsonschema")},
                   "geos": shapely.geos_version_string, "proj": pyproj.proj_version_str,
                   "proj_db_sha256": hashlib.sha256(raw).hexdigest(), "proj_network": False}
    else:
        build = fixture_builder()
        runtime = {"geometry": "STUB", "jsonschema": version("jsonschema")}
    data = make_fixture(build, padding_bytes=1_000_000)
    if len(data[-1]["relationships"]) != 1 or data[-1]["relationships"][0]["match_method"] != "exact_case_reference":
        raise ValueError("synthetic expected link HOLD")
    report = run_fixture(data, build, lambda b: not validator.validate_bundle(b, schema), helpers)
    report.update(runtime_observation=runtime, runtime_identity_qualified=False,
                  peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                  elapsed_seconds=round(time.monotonic() - started, 3))
    return report


class CombinedReplayGISTests(unittest.TestCase):
    def test_isolated_real_geometry_schema_and_size_shaped_synthetic_replay(self):
        command = [sys.executable, "-B", "-c",
                   "import sys,json; sys.path.insert(0,'tests'); "
                   "from test_samrad_combined_replay_gis import run_probe; "
                   "print(json.dumps(run_probe(),sort_keys=True))"]
        child = subprocess.run(command, cwd=ROOT, env={**os.environ, "PROJ_NETWORK": "OFF"},
                               capture_output=True, text=True, timeout=90)
        self.assertEqual(child.returncode, 0, "isolated synthetic GIS process failed")
        report = json.loads(child.stdout)
        self.assertEqual(report["status"], "PASS_SYNTHETIC_COMPOSITION_ONLY", report)
        self.assertEqual((report["attempted_reads"], report["native_replayed"], report["legacy_witnesses"]),
                         (50, 21, 24))
        self.assertGreater(report["profile"]["strict"]["expanded_archive_bytes"], 45_000_000)
        self.assertFalse(report["runtime_identity_qualified"])
        self.assertFalse(report["data_read_authorized"])
        self.assertFalse(report["runtime_observation"]["proj_network"])
        # Fixed aggregates and dependency identity observations only.
        print("SAMRAD_SYNTHETIC_COMBINED_HOST", json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
