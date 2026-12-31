"""Full-size fake HTTP + real GIS/schema on existing storage CI, child only."""
import json
import os
import resource
import subprocess
import sys
import time
import types
import unittest
from scripts.samrad_history_host import ROOT, apply_host_limits, load_identity_helpers
from test_samrad_combined_replay_gis import pinned_bytes
from test_samrad_combined_transport import full_size_transport


def run_probe(*, real_gis=True):
    started=time.monotonic()
    apply_host_limits()
    helpers=load_identity_helpers(ROOT/"scripts/build_harvest_event_bundle.py")
    schema=json.loads(pinned_bytes(ROOT/"data-platform/schemas/event-bundle.schema.json",
                 "c87ca00397efd0cdb759f8997cf3912351c62915f3ad9b87954a42a119f31f6d"))
    path=ROOT/"data-platform/scripts/validate_event_bundle.py"
    source=pinned_bytes(path,"404eff4d4bb3114e79df00cc76310ff9fa3934fcaa3ecd12b12e88509d583011")
    validator=types.ModuleType("synthetic_transport_validator")
    validator.__file__=str(path)
    exec(compile(source,str(path),"exec"),validator.__dict__)
    if real_gis:
        import pyproj
        pyproj.network.set_network_enabled(False)
        if pyproj.network.is_network_enabled(): raise ValueError("network HOLD")
        from scripts.build_harvest_event_bundle import build_bundle
    else:
        from test_samrad_history_links import fixture_builder
        build_bundle=fixture_builder()
    report=full_size_transport(build_bundle,lambda b:not validator.validate_bundle(b,schema),helpers)
    report.update(geometry_mode="GIS" if real_gis else "STUB",runtime_identity_qualified=False,
                  peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                  elapsed_seconds=round(time.monotonic()-started,3))
    return report


class CombinedTransportGISTests(unittest.TestCase):
    def test_full_size_fake_http_real_gis_schema(self):
        command=[sys.executable,"-B","-c","import sys,json; sys.path.insert(0,'tests'); "
                 "from test_samrad_combined_transport_gis import run_probe; "
                 "print(json.dumps(run_probe(),sort_keys=True))"]
        child=subprocess.run(command,cwd=ROOT,env={**os.environ,"PROJ_NETWORK":"OFF"},
                             capture_output=True,text=True,timeout=90)
        self.assertEqual(child.returncode,0,"synthetic transport GIS child failed")
        report=json.loads(child.stdout)
        self.assertEqual(report["status"],"PASS_SYNTHETIC_COMPOSITION_ONLY",report)
        self.assertEqual(report["reader"]["status"],"PASS_READER_ONLY")
        self.assertEqual(report["transport_attempted"],50)
        self.assertTrue(report["ordered_calls_match"])
        self.assertFalse(report["transport_failed"])
        self.assertFalse(report["data_read_authorized"])
        print("SAMRAD_FULL_SIZE_TRANSPORT_GIS",json.dumps(report,sort_keys=True))


if __name__=="__main__":
    unittest.main()
