"""No-provider, read-only Linux preflight for a proposed disposable runner.

Never sends network traffic, reads credentials/trust-store bytes, spawns a
worker or enables execution. Observations are not an isolation attestation.
Run with an independently reviewed absolute Python: -I -S -B this_file.py.
"""
import json
import os
import re
import stat
import sys

MAX_OS_BYTES = 16 * 1024
MAX_PROC_BYTES = 128 * 1024
ENV_NAMES = ("GITHUB_TOKEN", "GH_TOKEN", "ACTIONS_RUNTIME_TOKEN",
             "ACTIONS_ID_TOKEN_REQUEST_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_URL",
             "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy",
             "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
             "PYTHONPATH", "PYTHONHOME", "LD_PRELOAD", "LD_LIBRARY_PATH")
# Fixed paths only. Proc pseudo-files have zero stat size and dynamic contents.
FILES = {"release": ("/usr/lib/os-release", MAX_OS_BYTES),
         "status": ("/proc/self/status", MAX_PROC_BYTES),
         "ipv4": ("/proc/self/net/route", MAX_PROC_BYTES),
         "ipv6": ("/proc/self/net/ipv6_route", MAX_PROC_BYTES)}


class PreflightHold(ValueError):
    """Fixed reason codes only."""


def need(test, reason):
    if not test:
        raise PreflightHold(reason)


def read_fixed(name):
    need(type(name) is str and name in FILES, "file_scope")
    path, limit = FILES[name]
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_size <= limit, "file_type_or_size")
        data = bytearray()
        while len(data) <= limit:
            part = os.read(fd, min(8192, limit+1-len(data)))
            if not part:
                break
            data.extend(part)
        need(len(data) <= limit, "file_bound")
        return bytes(data).decode("ascii", "strict")
    finally:
        os.close(fd)


def release_match(raw):
    values = {}
    for line in raw.splitlines():
        if line.startswith(("ID=", "VERSION_ID=")):
            key, value = line.split("=", 1)
            need(key not in values, "release_duplicate")
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            need(re.fullmatch(r"[a-z0-9._-]{1,32}", value), "release_value")
            values[key] = value
    need(set(values) == {"ID", "VERSION_ID"}, "release_missing")
    return values == {"ID": "ubuntu", "VERSION_ID": "24.04"}


def process_controls(raw):
    values = {}
    names = {"NoNewPrivs", "Seccomp", "CapEff"}
    for line in raw.splitlines():
        key, sep, value = line.partition(":")
        if sep and key in names:
            need(key not in values, "status_duplicate")
            values[key] = value.strip()
    need(set(values) == names, "status_missing")
    need(values["NoNewPrivs"] in ("0", "1") and values["Seccomp"] in ("0", "1", "2")
         and re.fullmatch(r"[0-9a-fA-F]{16}", values["CapEff"]), "status_value")
    return dict(no_new_privs=values["NoNewPrivs"] == "1",
                seccomp_filter=values["Seccomp"] == "2",
                effective_capabilities_zero=int(values["CapEff"], 16) == 0)


def route_observation(ipv4, ipv6):
    """Count only rows using non-loopback interfaces, no route/address output."""
    v4 = ipv4.splitlines()
    need(bool(v4) and v4[0].split() ==
         ["Iface","Destination","Gateway","Flags","RefCnt","Use","Metric","Mask","MTU","Window","IRTT"],
         "ipv4_header")
    nonloop4 = nonloop6 = 0
    for line in v4[1:]:
        fields = line.split()
        need(len(fields) == 11 and re.fullmatch(r"[A-Za-z0-9_.:-]{1,32}", fields[0])
             and all(re.fullmatch("[0-9a-fA-F]{8}", fields[i]) for i in (1,2,7))
             and re.fullmatch("[0-9a-fA-F]{4}", fields[3])
             and all(re.fullmatch("[0-9]{1,12}", fields[i]) for i in (4,5,6,8,9,10)),
             "ipv4_row")
        nonloop4 += fields[0] != "lo"
    for line in ipv6.splitlines():
        fields = line.split()
        need(len(fields) == 10 and re.fullmatch(r"[A-Za-z0-9_.:-]{1,32}", fields[-1])
             and all(re.fullmatch("[0-9a-fA-F]{32}", fields[i]) for i in (0,2,4))
             and all(re.fullmatch("[0-9a-fA-F]{2}", fields[i]) for i in (1,3))
             and all(re.fullmatch("[0-9a-fA-F]{8}", fields[i]) for i in (5,6,7,8)),
             "ipv6_row")
        nonloop6 += fields[-1] != "lo"
    return dict(ipv4_nonloopback_routes=nonloop4, ipv6_nonloopback_routes=nonloop6)


def preflight():
    report = dict(schema="skogssikt-v1-metadata-runner-preflight-1", status="hold",
                  candidate="ubuntu-24.04-linux-x86_64", observation_status="incomplete",
                  ubuntu_release_match=None, architecture_match=None,
                  python_major_minor_match=None, isolated_flags_match=None,
                  nonroot=None, no_new_privs=None, seccomp_filter=None,
                  effective_capabilities_zero=None, forbidden_env_names_absent=None,
                  ipv4_nonloopback_routes=None, ipv6_nonloopback_routes=None,
                  candidate_indicators_match=False, reason="platform_unsupported",
                  runner_identity_verified=False, runtime_trust_verified=False,
                  dependency_closure_verified=False, process_isolation_verified=False,
                  network_isolation_verified=False, hard_deadline_verified=False,
                  network_bytes_verified=False, transport_verified=False,
                  acquisition_authorized=False, execution_authorized=False)
    if os.name != "posix" or sys.platform != "linux":
        return report
    try:
        report.update(ubuntu_release_match=release_match(read_fixed("release")),
                      architecture_match=os.uname().machine == "x86_64",
                      python_major_minor_match=sys.version_info[:2] == (3,12),
                      isolated_flags_match=bool(sys.flags.isolated and sys.flags.no_site
                                                and sys.flags.dont_write_bytecode
                                                and sys.flags.ignore_environment),
                      nonroot=os.geteuid() != 0,
                      forbidden_env_names_absent=not any(name in os.environ for name in ENV_NAMES))
        report.update(process_controls(read_fixed("status")))
        report.update(route_observation(read_fixed("ipv4"), read_fixed("ipv6")))
        booleans = ("ubuntu_release_match", "architecture_match", "python_major_minor_match",
                    "isolated_flags_match", "nonroot", "no_new_privs", "seccomp_filter",
                    "effective_capabilities_zero", "forbidden_env_names_absent")
        match = (all(report[k] is True for k in booleans)
                 and report["ipv4_nonloopback_routes"] == report["ipv6_nonloopback_routes"] == 0)
        report.update(observation_status="complete", candidate_indicators_match=match,
                      reason="independent_runner_evidence_required" if match
                      else "candidate_indicators_not_met")
    except PreflightHold as exc:
        report["reason"] = str(exc)
    except (OSError, ValueError, UnicodeError, TypeError):
        report["reason"] = "observation_unavailable"
    return report


if __name__ == "__main__":
    # No options, no escalation or execution branch. Exit 0 means only that
    # a report was emitted; the status is always HOLD.
    if len(sys.argv) != 1:
        print(json.dumps({"schema":"skogssikt-v1-metadata-runner-preflight-1",
                          "status":"hold","reason":"unexpected_arguments",
                          "execution_authorized":False,"acquisition_authorized":False}))
        raise SystemExit(2)
    print(json.dumps(preflight(), sort_keys=True))
