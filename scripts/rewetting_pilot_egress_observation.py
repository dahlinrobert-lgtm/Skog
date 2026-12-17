"""Read-only local Linux runner network census, not an egress attestation.

No DNS queries, sockets, network probes, sudo, firewall changes, credentials
or source access. GitHub-hosted jobs may run on different machines. The census
always leaves egress, live execution, owner approval and publication disabled.
"""
from __future__ import annotations

import ipaddress
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_plan_only as base
from scripts import rewetting_live_exchange_candidate as live

WORKFLOW = ".github/workflows/rewetting-pilot-egress-observation.yml"
OUTPUT = "rewetting-egress-observation"
MAX_FILE = 64 * 1024
FILES = {
    "ipv4": "/proc/net/route",
    "ipv6": "/proc/net/ipv6_route",
    "resolver": "/etc/resolv.conf",
    "nss": "/etc/nsswitch.conf",
    "capabilities": "/proc/self/status",
}


def _hex(value, size):
    if re.fullmatch(r"[a-fA-F0-9]{"+str(size)+r"}", value) is None:
        raise ValueError("invalid_hex")
    return int(value, 16)


def _ipv4(text):
    lines = text.splitlines()
    if not lines or lines[0].split() != [
        "Iface","Destination","Gateway","Flags","RefCnt","Use","Metric","Mask","MTU","Window","IRTT"
    ]:
        raise ValueError("invalid_route_header")
    default = 0
    for line in lines[1:]:
        row = line.split()
        if len(row) != 11:
            raise ValueError("invalid_route_row")
        dest, mask = _hex(row[1],8), _hex(row[7],8)
        _hex(row[2],8)
        flags = _hex(row[3],4)
        if dest == mask == 0 and flags & 1 and not flags & 0x200:
            default += 1
    return {"up_nonreject_default_entries":default}


def _ipv6(text):
    default = 0
    for line in text.splitlines():
        row = line.split()
        if len(row) != 10:
            raise ValueError("invalid_ipv6_route")
        dest, prefix = _hex(row[0],32), _hex(row[1],2)
        src, src_prefix = _hex(row[2],32), _hex(row[3],2)
        _hex(row[4],32)
        flags = _hex(row[8],8)
        if prefix > 128 or src_prefix > 128:
            raise ValueError("invalid_prefix")
        if dest == prefix == src == src_prefix == 0 and flags & 1 and not flags & 0x200:
            default += 1
    return {"up_nonreject_unqualified_default_entries":default}


def _resolver(text):
    counts = {"loopback":0,"link_local":0,"global_unicast":0,"other":0}
    for line in text.splitlines():
        row = line.split("#",1)[0].split(";",1)[0].split()
        if not row or row[0] != "nameserver":
            continue
        if len(row) != 2 or "%" in row[1]:
            raise ValueError("invalid_nameserver")
        ip = ipaddress.ip_address(row[1])
        key = ("loopback" if ip.is_loopback else "link_local" if ip.is_link_local
               else "global_unicast" if ip.is_global and not ip.is_multicast and not ip.is_reserved
               else "other")
        counts[key] += 1
    return {"nameserver_declarations":sum(counts.values()),"address_classes":counts}


def _nss(text):
    rows = [line.split("#",1)[0].split(":",1)[1].split()
            for line in text.splitlines() if re.match(r"^\s*hosts\s*:",line)]
    if len(rows) != 1 or not rows[0]:
        raise ValueError("invalid_hosts_database")
    # Presence only, not NSS execution/order semantics or proof the modules work.
    return {"files_token": "files" in rows[0], "dns_token":"dns" in rows[0],
            "resolve_token":"resolve" in rows[0]}


def _caps(text):
    rows = [line.split(":",1)[1].strip() for line in text.splitlines()
            if line.startswith("CapEff:")]
    if len(rows)!=1 or re.fullmatch(r"[a-fA-F0-9]{16}", rows[0]) is None:
        raise ValueError("invalid_cap_eff")
    return {"effective_cap_net_admin":bool(int(rows[0],16) & (1<<12))}


PARSERS = {"ipv4":_ipv4,"ipv6":_ipv6,"resolver":_resolver,"nss":_nss,"capabilities":_caps}


def _read(path):
    with Path(path).open("rb") as stream:
        return stream.read(MAX_FILE+1)


def observe():
    result = {}
    for key,path in FILES.items():
        try:
            raw = _read(path)
            if type(raw) is not bytes or len(raw)>MAX_FILE:
                raise ValueError("oversized")
            result[key] = {"status":"observed", **PARSERS[key](raw.decode("utf-8","strict"))}
        except (OSError,ValueError,UnicodeError):
            result[key] = {"status":"unknown"}
    return result


def _context(root, env):
    # Reuse plan-only's strict context validation with only the exact workflow
    # name translated; the actual egress workflow ref is independently checked.
    base.require(env.get("GITHUB_WORKFLOW_REF") ==
                 f"{base.REPOSITORY}/{WORKFLOW}@{base.REF}", "wrong_egress_workflow")
    copied = dict(env)
    copied["GITHUB_WORKFLOW_REF"] = f"{base.REPOSITORY}/{base.WORKFLOW}@{base.REF}"
    revision = base.validate_context(root,copied)
    base.verify_checkout(root,revision)
    return revision


def generate(root, env):
    root = Path(root).resolve(strict=True)
    revision = _context(root,env)
    base.require(live.LIVE_ENABLED is False,"live_candidate_not_disabled")
    plan_revision, plan_digest = env.get("REVIEW_PLAN_REVISION"), env.get("REVIEW_PLAN_SHA256")
    raw = gate.canonical_plan(plan_revision)
    gate.validate_plan(raw,expected_revision=plan_revision,expected_sha256=plan_digest)
    host = urlsplit(json.loads(raw)["layer_url"]).hostname
    base.require(host == live.wire.HOST and live.PORT == 443, "candidate_authority_mismatch")
    temp_value = env.get("RUNNER_TEMP")
    base.require(type(temp_value) is str and bool(temp_value) and Path(temp_value).is_absolute(),
                 "invalid_runner_temp")
    temp = Path(temp_value).resolve(strict=True)
    base.require(temp.is_dir() and not temp.is_relative_to(root),"runner_temp_inside_checkout")
    output = temp/OUTPUT
    base.require(not output.exists() and not output.is_symlink(),"output_already_exists")
    observations = observe()
    report = {
        "schema":"rewetting-egress-observation-v1",
        "status":"local_census_only",
        "repository":base.REPOSITORY,
        "checkout_revision":revision,
        "workflow_revision":env["GITHUB_WORKFLOW_SHA"],
        "workflow_ref":env["GITHUB_WORKFLOW_REF"],
        "run_id":env["GITHUB_RUN_ID"],
        "run_attempt":env["GITHUB_RUN_ATTEMPT"],
        "runner_environment":env["RUNNER_ENVIRONMENT"],
        "runner_os":env["RUNNER_OS"],
        "runner_arch":env["RUNNER_ARCH"],
        "declared_plan_revision":plan_revision,
        "declared_plan_sha256":plan_digest,
        "plan_artifact_retrieved_by_this_job":False,
        "observations":observations,
        "all_local_observations_available":all(x["status"]=="observed" for x in observations.values()),
        "environment_override_present":{name:any(k.upper()==name for k in env)
                                         for name in base.OVERRIDES},
        "declared_candidate_transport_policy":{"authority":host,"port":443,"ipv4_only":True,
                                      "proxy":False,"redirects":False,"retries":0,"fallback":False},
        "dns_queries_performed":False,
        "network_probes_performed":False,
        "source_contact_performed":False,
        "firewall_policy_verified":False,
        "runner_egress_verified":False,
        "same_host_for_future_run_verified":False,
        "owner_approval_verified":False,
        "execution_allowed":False,
        "live_enabled":False,
        "publication_allowed":False,
    }
    data = base.canonical_json(report)
    digest = base.sha256(data)
    files = {"egress-observation.json":data,
             "SHA256SUMS":f"{digest}  egress-observation.json\n".encode("ascii")}
    output.mkdir(mode=0o700,exist_ok=False)
    for name,value in files.items():
        with (output/name).open("xb") as stream:
            stream.write(value)
    for name,value in files.items():
        base.require((output/name).read_bytes()==value,"readback_mismatch")
    base.verify_checkout(root,revision)
    return digest


def main():
    try:
        base.require(len(sys.argv)==1,"unexpected_arguments")
        digest = generate(Path(__file__).resolve().parents[1],os.environ)
        print("Local census only; execution disabled. SHA-256: "+digest)
        return 0
    except (base.PlanOnlyRejected,gate.PilotRejected,OSError):
        print("Local census rejected; no artifact upload permitted.",file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
