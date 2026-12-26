"""Offline-only fictional evidence. Run: python -I -S -B <this file>."""
import copy
import importlib.util
import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("isolation", HERE / "pm035-isolation-1661-rehearsal.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SOURCES = {name: (HERE / name).read_bytes() for name in m.PINS}


def fixture():
    binding = {"scope": "SYNTHETIC_ONLY", "version": "1.66.1",
               "phase": "C_ISOLATION_REHEARSAL", "job": "fixture-job-c",
               "host": "fixture-host-c", "attempt": 1,
               "runtime_lock": "fixture-lock-1661", "seccomp": "fixture-seccomp",
               "supervisor": "fixture-supervisor-c", "network_observer": "fixture-observer-c"}
    sessions = {}
    for name in ("normal", "deadline"):
        ns = "fixture-net-" + name
        ct = "fixture-container-" + name
        sessions[name] = {
            "identity": {**binding, "session": name, "container": ct},
            "config": copy.deepcopy(dict(m.CONFIG)),
            "inside": {"uid": 1000, "euid": 1000, "network_namespace": ns,
                       "interfaces": ["lo"], "default_routes": [], "effective_caps": [],
                       "seccomp_filter": True, "no_new_privileges": True,
                       "rootfs_write_denied": True, "source_write_denied": True,
                       "tmp_limit_bytes": 67108864, "shm_limit_bytes": 67108864},
            "outside": {"observer": "fixture-observer-c", "job": "fixture-job-c",
                        "container": ct, "host_namespace": "fixture-net-host",
                        "target_namespace": ns, "independent_of_target": True,
                        "host_control_reachable": True, "nonloopback_packets": 0,
                        "outside_listener_hits": 0, "observation_complete": True},
            "probes": [{"id": p, "outcome": "REACHED" if p.startswith("loopback") else "DENIED",
                        "namespace": ns, "attempts": 1, "observer": "fixture-observer-c"}
                       for p in ("loopback_v4", "loopback_v6", "ipv4_tcp", "ipv4_udp",
                                 "ipv6_tcp", "ipv6_udp", "dns_udp", "dns_tcp", "host_service")],
            "timeline": {"started_ms": 0, "probes_finished_ms": 4000, "deadline_ms": 10000,
                         "exit_ms": 5000 if name == "normal" else 10100,
                         "kill_ms": None if name == "normal" else 10000,
                         "cleanup_finished_ms": 6000 if name == "normal" else 11000,
                         "supervisor": "fixture-supervisor-c", "independent_of_target": True,
                         "exit_cause": "NORMAL" if name == "normal" else "EXTERNAL_DEADLINE_KILL"},
            "cleanup": {"observer": "fixture-supervisor-c", "container": ct,
                        "descendants_remaining": 0, "containers_remaining": 0,
                        "mounts_remaining": 0, "temp_files_remaining": 0,
                        "listeners_remaining": 0, "complete": True}}
    return {"schema": "pm035-isolation-1661-synthetic-v1", "binding": binding,
            "source_pins": dict(m.PINS), "sessions": sessions, "counters": dict(m.ZERO),
            "custody": {"scope": "SYNTHETIC_PRIVATE_RECEIPT_MODEL", "raw_public": False,
                        "captures": False, "receipt_complete": True}}


class TestIsolation(unittest.TestCase):
    def assert_hold(self, result, status):
        self.assertEqual(result["status"], status)
        self.assertEqual(result["decision"], "HOLD")
        self.assertEqual(len(result["actual_gates"]), 8)
        self.assertEqual(set(result["actual_gates"].values()), {"MISSING"})
        self.assertEqual(result["actual_browser_runs"], 0)
        self.assertTrue(all(v is False for k, v in result.items()
                            if k not in ("status", "decision", "actual_gates", "actual_browser_runs")))

    def rejected(self, f, sources=SOURCES):
        self.assert_hold(m.review_fixture(m.canonical(f), sources), "SYNTHETIC_REJECTED")

    def mutations(self, section, changes, name="normal"):
        for field, value in changes.items():
            with self.subTest(section=section, field=field):
                f = fixture()
                f["sessions"][name][section][field] = value
                self.rejected(f)

    def test_complete_match_is_hold(self):
        self.assert_hold(m.review_fixture(m.canonical(fixture()), SOURCES),
                         "SYNTHETIC_ISOLATION_CONTRACT_MATCH")

    def test_pin_drift_and_missing(self):
        for name in SOURCES:
            with self.subTest(name=name):
                self.rejected(fixture(), {**SOURCES, name: SOURCES[name]+b" "})
                self.rejected(fixture(), {k: v for k, v in SOURCES.items() if k != name})
        self.rejected(fixture(), {**SOURCES, "extra": b"x"})

    def test_binding_and_scope(self):
        for field, value in {"version": "1.66.0", "scope": "REAL", "phase": "D_FIRST_SEVEN_PORTAL",
                             "job": "fixture-job-d", "attempt": True, "host": "fixture-host-d",
                             "runtime_lock": "fixture-other-lock", "seccomp": "other"}.items():
            with self.subTest(field=field):
                f=fixture();f["binding"][field]=value;self.rejected(f)
                f=fixture();f["sessions"]["normal"]["identity"][field]=value;self.rejected(f)

    def test_config_unsafe(self):
        self.mutations("config", {"network_mode": "bridge", "host_network": True,
            "host_pid": True, "host_ipc": True, "privileged": True, "docker_socket": True,
            "secret_mounts": True, "host_device_mounts": True, "host_env_inherited": True,
            "rootfs_read_only": False, "source_read_only": False, "writable_mounts": ["host"],
            "capabilities_added": ["NET_ADMIN"], "capabilities_dropped": "NONE",
            "no_new_privileges": False, "seccomp_mode": "UNCONFINED",
            "chromium_sandbox_requested": False, "no_sandbox_override": True,
            "tmp_limit_bytes": 0, "shm_limit_bytes": 9999999999,
            "memory_limit_bytes": None, "pid_limit": True})

    def test_inside_observation(self):
        self.mutations("inside", {"uid": 0, "euid": 0, "network_namespace": "fixture-net-host",
            "interfaces": ["lo", "eth0"], "default_routes": ["default"], "effective_caps": ["NET_ADMIN"],
            "seccomp_filter": False, "no_new_privileges": False, "rootfs_write_denied": False,
            "source_write_denied": False, "tmp_limit_bytes": 0, "shm_limit_bytes": None})
        f=fixture();f["sessions"]["normal"]["inside"].update(uid=True,euid=True);self.rejected(f)

    def test_outside_observation(self):
        self.mutations("outside", {"observer": "self", "job": "fixture-job-d", "container": "other",
            "host_namespace": "fixture-net-normal", "target_namespace": "fixture-net-host",
            "independent_of_target": False, "host_control_reachable": False,
            "nonloopback_packets": 1, "outside_listener_hits": 1, "observation_complete": False})

    def test_each_probe_failure(self):
        for index in range(9):
            for outcome in ("TIMEOUT", "NOT_RUN", "ERROR", "DENIED" if index < 2 else "REACHED"):
                with self.subTest(index=index,outcome=outcome):
                    f=fixture();f["sessions"]["normal"]["probes"][index]["outcome"]=outcome;self.rejected(f)
        for variant in ("omit", "duplicate", "reorder", "wrong_namespace", "extra"):
            f=fixture();p=f["sessions"]["deadline"]["probes"]
            if variant=="omit": p.pop()
            elif variant=="duplicate": p[1]=p[0]
            elif variant=="reorder": p[0],p[1]=p[1],p[0]
            elif variant=="wrong_namespace": p[0]["namespace"]="fixture-net-normal"
            else: p.append(p[0])
            self.rejected(f)

    def test_deadline_and_kill(self):
        self.mutations("timeline", {"started_ms": 1, "probes_finished_ms": 10000,
            "deadline_ms": 10001, "exit_ms": 10000, "kill_ms": 5000,
            "cleanup_finished_ms": 10001, "supervisor": "self", "independent_of_target": False,
            "exit_cause": "EXTERNAL_DEADLINE_KILL"})
        self.mutations("timeline", {"kill_ms": None, "exit_ms": 9999, "cleanup_finished_ms": 15001,
            "exit_cause": "NORMAL", "supervisor": "other", "probes_finished_ms": False}, "deadline")
        f=fixture();f["sessions"]["deadline"]["timeline"]["cleanup_finished_ms"]=10000;self.rejected(f)

    def test_cleanup_residue(self):
        self.mutations("cleanup", {"observer": "other", "container": "other",
            "descendants_remaining": 1, "containers_remaining": 1, "mounts_remaining": 1,
            "temp_files_remaining": 1, "listeners_remaining": 1, "complete": False}, "deadline")

    def test_no_replay_or_missing_session(self):
        f=fixture();f["sessions"]["deadline"]=copy.deepcopy(f["sessions"]["normal"]);self.rejected(f)
        f=fixture();del f["sessions"]["deadline"];self.rejected(f)
        f=fixture();f["sessions"]["third"]=f["sessions"]["normal"];self.rejected(f)

    def test_counters_custody_and_authority(self):
        for k in m.ZERO:
            f=fixture();f["counters"][k]=1;self.rejected(f)
        for k,v in {"scope":"REAL","raw_public":True,"captures":True,"receipt_complete":False}.items():
            f=fixture();f["custody"][k]=v;self.rejected(f)
        f=fixture();f["browser_authorized"]=True;self.rejected(f)
        f=fixture();f["sessions"]["normal"]["inside"]["sandbox_verified"]=True;self.rejected(f)

    def test_strict_serialization(self):
        raw=m.canonical(fixture())
        for data in (raw+b" ", b'{"a":1,"a":2}', b'{"a":NaN}', b"\xff", b"",
                     b" "* (m.MAX_RECEIPT+1), b"["*2000+b"]"*2000, raw.decode()):
            self.assert_hold(m.review_fixture(data,SOURCES),"SYNTHETIC_REJECTED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
