"""Full-size fake HTTP + real GIS/schema on existing storage CI, child only."""
import json
import os
import resource
import subprocess
import sys
import time
import unittest
from scripts.samrad_history_host import ROOT, apply_host_limits, load_identity_helpers
from scripts.samrad_combined_audit_cli import load_schema_check, load_replay
from test_samrad_combined_transport import full_size_transport


def run_probe(*, real_gis=True):
    started=time.monotonic()
    apply_host_limits()
    helpers=load_identity_helpers(ROOT/"scripts/build_harvest_event_bundle.py")
    schema_check=load_schema_check(ROOT)
    if real_gis:
        import pyproj
        pyproj.network.set_network_enabled(False)
        if pyproj.network.is_network_enabled(): raise ValueError("network HOLD")
        exact = load_replay(ROOT)
        build_bundle = exact.pop("builder")
        schema_check = exact.pop("schema_check")
        helpers = exact
    else:
        from test_samrad_history_links import fixture_builder
        build_bundle=fixture_builder()
    report=full_size_transport(build_bundle,schema_check,helpers)
    report.update(geometry_mode="GIS" if real_gis else "STUB",runtime_identity_qualified=False,
                  peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
                  elapsed_seconds=round(time.monotonic()-started,3))
    return report


def run_entry_preflight():
    """Exact isolated runtime and CLI loader, intentionally empty synthetic token.

    No real token is read, no transport may be constructed, no archive data.
    Run only in the isolated qualification job, not broad storage CI.
    """
    from unittest.mock import patch
    from scripts import samrad_combined_audit_cli as cli
    from test_samrad_combined_audit_cli import env

    head = cli.checkout_head(ROOT)
    synthetic = dict(env(), EXPECTED_EXECUTION_SHA=head,
                     APPROVED_EXECUTION_SHA=head, GITHUB_TOKEN="")
    with patch.object(cli, "_compose", side_effect=AssertionError("unexpected composition")) as compose, \
         patch.object(cli, "_Transport", side_effect=AssertionError("unexpected transport")) as transport, \
         patch.object(cli.http.client, "HTTPSConnection", side_effect=AssertionError("unexpected connection")) as connection:
        result = cli.run(synthetic)
        compose.assert_not_called()
        transport.assert_not_called()
        connection.assert_not_called()
    if (result["status"] != "HOLD" or result["reason"] != "token_shape_hold"
            or result["attempted_reads"] != 0 or result["installed_record_pin_match"] is not True):
        raise ValueError("isolated real-loader preflight HOLD: " + json.dumps(result, sort_keys=True))
    return {"status": "PASS_REAL_LOADER_EMPTY_TOKEN_DENIED_ONLY", "attempted_reads": 0,
            "data_read_authorized": False, "publication_authorized": False}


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
