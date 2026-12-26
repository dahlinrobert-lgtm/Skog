"""Pure synthetic Phase C receipt rehearsal. No host inspection or execution.

No real receipt is accepted; a declaration is not evidence or a gate promotion.
No argv generation, process, network, Docker, browser or filesystem operations.
"""
import hashlib
import json
from types import MappingProxyType

VERSION = "1.66.1"
SCHEMA = "pm035-isolation-1661-synthetic-v1"
PINS = MappingProxyType({
    "pm035-consolidated-qualification.cjs": "27d8ac17b7c8621e2081e3a67d2dfb86f519b55a57a17e0c720cd62e72aca4dc",
    "pm035-github-host-qualification.cjs": "b46f699073193b2443b480f70eb01c062c0e889e63292195eae78a8b2f1475b1",
    "pm035-status-qualification.cjs": "de4cc0fe036647e03884951e857a080e6fd45aca2d48bd718eac582021c56952",
    "pm035-metadata-1661-readback.py": "1ef92f6e2657efaa31e6a87cc183e4073cea0ac9b1979228ee98e854c1d38821",
})
GATES = ("runtime_origin_and_support", "dependency_and_engine_byte_lock",
         "private_disposable_host", "nonroot_sandbox_and_os_no_egress",
         "external_supervisor_deadline_and_cleanup", "blank_context_route_ownership",
         "capture_free_private_report_custody", "separate_owner_execution_decision")
# Proposed synthetic values only; not operational ceilings or execution approval.
MAX_RECEIPT = 16384
DEADLINE = 10000
CLEANUP_LIMIT = 5000
PROBES = ("loopback_v4", "loopback_v6", "ipv4_tcp", "ipv4_udp",
          "ipv6_tcp", "ipv6_udp", "dns_udp", "dns_tcp", "host_service")
CONFIG = MappingProxyType({
    "network_mode": "none", "host_network": False, "host_pid": False,
    "host_ipc": False, "privileged": False, "docker_socket": False,
    "secret_mounts": False, "host_device_mounts": False, "host_env_inherited": False,
    "rootfs_read_only": True, "source_read_only": True,
    "writable_mounts": [], "capabilities_added": [], "capabilities_dropped": "ALL",
    "no_new_privileges": True, "seccomp_mode": "REVIEWED_FILTER",
    "chromium_sandbox_requested": True, "no_sandbox_override": False,
    "tmp_limit_bytes": 67108864, "shm_limit_bytes": 67108864,
    "memory_limit_bytes": 1073741824, "pid_limit": 128,
})
ZERO = MappingProxyType({
    "browser_starts": 0, "provider_calls": 0, "external_requests": 0,
    "captures": 0, "raw_public_uploads": 0, "live_container_starts": 0,
    "installations": 0,
})


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def exact(actual, expected):
    # JSON serialization compares bool vs integer and nested types strictly.
    if canonical(actual) != canonical(expected):
        raise ValueError("mismatch")


def keys(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError("fields")


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("integer")
    return value


def distinct_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate")
        result[key] = value
    return result


def decode(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_RECEIPT:
        raise ValueError("size/type")
    obj = json.loads(raw.decode("ascii"), object_pairs_hook=distinct_pairs)
    if canonical(obj) != raw:
        raise ValueError("noncanonical")
    return obj


def digest(value):
    return hashlib.sha256(value).hexdigest()


def fixture_binding():
    # Entire identity space is fictional; no real repo/run IDs or OCI digests.
    return {"scope": "SYNTHETIC_ONLY", "version": VERSION,
            "phase": "C_ISOLATION_REHEARSAL", "job": "fixture-job-c",
            "host": "fixture-host-c", "attempt": 1,
            "runtime_lock": "fixture-lock-1661", "seccomp": "fixture-seccomp",
            "supervisor": "fixture-supervisor-c", "network_observer": "fixture-observer-c"}


def review_session(session, name):
    keys(session, ("identity", "config", "inside", "outside", "probes", "timeline", "cleanup"))
    identity = {**fixture_binding(), "session": name, "container": "fixture-container-" + name}
    exact(session["identity"], identity)
    exact(session["config"], dict(CONFIG))
    # Independent declared observations, not only Docker config or route mocks.
    inside = session["inside"]
    keys(inside, ("uid", "euid", "network_namespace", "interfaces", "default_routes",
                  "effective_caps", "seccomp_filter", "no_new_privileges", "rootfs_write_denied",
                  "source_write_denied", "tmp_limit_bytes", "shm_limit_bytes"))
    integer(inside["uid"], 1, 65535)
    exact(inside["uid"], inside["euid"])
    exact({k: v for k, v in inside.items() if k not in ("uid", "euid")}, {
        "network_namespace": "fixture-net-" + name, "interfaces": ["lo"], "default_routes": [],
        "effective_caps": [], "seccomp_filter": True, "no_new_privileges": True,
        "rootfs_write_denied": True, "source_write_denied": True,
        "tmp_limit_bytes": CONFIG["tmp_limit_bytes"], "shm_limit_bytes": CONFIG["shm_limit_bytes"]})
    exact(session["outside"], {
        "observer": identity["network_observer"], "job": identity["job"],
        "container": identity["container"], "host_namespace": "fixture-net-host",
        "target_namespace": inside["network_namespace"], "independent_of_target": True,
        "host_control_reachable": True, "nonloopback_packets": 0,
        "outside_listener_hits": 0, "observation_complete": True})
    # Explicit allowed loopback and explicit denials; timeout is not proof of denial.
    exact(session["probes"], [
        {"id": p, "outcome": "REACHED" if p.startswith("loopback") else "DENIED",
         "namespace": inside["network_namespace"], "attempts": 1,
         "observer": identity["network_observer"]} for p in PROBES])
    t = session["timeline"]
    keys(t, ("started_ms", "probes_finished_ms", "deadline_ms", "exit_ms", "kill_ms",
             "cleanup_finished_ms", "supervisor", "independent_of_target", "exit_cause"))
    exact(t["started_ms"], 0)
    exact(t["deadline_ms"], DEADLINE)
    exact(t["supervisor"], identity["supervisor"])
    exact(t["independent_of_target"], True)
    p = integer(t["probes_finished_ms"], 1, DEADLINE - 1)
    if name == "normal":
        e = integer(t["exit_ms"], p, DEADLINE - 1)
        exact(t["kill_ms"], None)
        exact(t["exit_cause"], "NORMAL")
    else:
        exact(t["kill_ms"], DEADLINE)
        e = integer(t["exit_ms"], DEADLINE, DEADLINE + CLEANUP_LIMIT)
        exact(t["exit_cause"], "EXTERNAL_DEADLINE_KILL")
    integer(t["cleanup_finished_ms"], e, min(e + CLEANUP_LIMIT, DEADLINE + CLEANUP_LIMIT))
    exact(session["cleanup"], {"observer": identity["supervisor"], "container": identity["container"],
          "descendants_remaining": 0, "containers_remaining": 0, "mounts_remaining": 0,
          "temp_files_remaining": 0, "listeners_remaining": 0, "complete": True})


def hold(status):
    return {"status": status, "decision": "HOLD", "actual_gates": dict.fromkeys(GATES, "MISSING"),
            "actual_browser_runs": 0, "actual_isolation_verified": False,
            "external_binding_authenticated": False, "sandbox_verified": False,
            "runtime_qualified": False, "same_job_recheck_verified": False,
            "acquisition_authorized": False, "browser_authorized": False,
            "dispatch_authorized": False, "hosting_authorized": False,
            "publication_authorized": False}


def review_fixture(raw, source_bytes):
    """Review canonical fictional receipts and exact pinned source bytes in memory."""
    try:
        keys(source_bytes, PINS)
        for name, pin in PINS.items():
            value = source_bytes[name]
            if type(value) is not bytes or len(value) > 32768 or digest(value) != pin:
                raise ValueError("source pin")
        r = decode(raw)
        keys(r, ("schema", "binding", "source_pins", "sessions", "counters", "custody"))
        exact(r["schema"], SCHEMA)
        exact(r["binding"], fixture_binding())
        exact(r["source_pins"], dict(PINS))
        exact(r["counters"], dict(ZERO))
        exact(r["custody"], {"scope": "SYNTHETIC_PRIVATE_RECEIPT_MODEL",
                            "raw_public": False, "captures": False, "receipt_complete": True})
        keys(r["sessions"], ("normal", "deadline"))
        for name in ("normal", "deadline"):
            review_session(r["sessions"][name], name)
        return hold("SYNTHETIC_ISOLATION_CONTRACT_MATCH")
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        return hold("SYNTHETIC_REJECTED")
