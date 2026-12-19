"""Bounded local offline aggregate rehearsal; no CLI or archive acquisition.

Linux direct-child lifecycle boundary, not a sandbox or owner authorization.
A trusted caller pins an existing local decoded-JSON export, restore report and
(optional) reviewed CRS evidence. No upload, restore, writes or raw result.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import os
import re
import signal
import stat
import struct
import sys
import time
from dataclasses import dataclass
from datetime import datetime

from scripts.monitor_national import canonical_hash
from scripts.national_archive_record_census import (
    census_restored_records, IDENTITIES, FORMATS, GEOMETRIES, DATE_FIELDS, DATES,
)
from scripts.national_archive_record_topology import (
    assess_restored_topology, _validate_crs_pin, BUCKETS, SHAPELY_VERSION,
)
from scripts.private_property_synchronized_resource_sampler import (
    proc_rss, IncompleteSampling,
)

VERSION = "national-offline-resource-v1"
_MIB = 1024 * 1024
_CHUNK = 64 * 1024
_MAGIC = b"SKOGQA01"
_GROUPS = (("identity", IDENTITIES), ("format", FORMATS), ("geometry_structure", GEOMETRIES))
_COUNTERS = ("duplicate_id_groups", "duplicate_extra_records", "malformed_properties")
_N = sum(len(keys) for _, keys in _GROUPS) + len(DATE_FIELDS)*len(DATES) + len(_COUNTERS) + 3 + len(BUCKETS) + 5
# header: magic, input SHA, state SHA, CRS pin SHA (zero if census-only),
# record count, input bytes, census positions, topology positions, peak RSS,
# then fixed count vector and three GEOS version numbers (last in vector).
# No arbitrary strings, exceptions, feature IDs, dates, coordinates, pickle
# results, or process-dependent paths cross the child result boundary.
_PACKET = struct.Struct("!8s32s32s32s" + "Q" * (5 + _N))
_REPORT_KEYS = ("status", "read_only", "source_archive_modified", "customer_publication",
                "azure_writes", "network_requests", "record_count",
                "source_snapshot_id", "source_captured_at_utc", "source_archive_path",
                "canonical_sha256")
_GRACE = 0.5
_CASES = {"ok", "hang", "ignore_term", "crash", "partial", "crash_after", "hang_after", "wrong", "oversize_rss", "alloc_over_limit"}


@dataclass(frozen=True)
class Policy:
    max_input_bytes: int
    max_address_space_bytes: int
    max_rss_bytes: int
    deadline_ms: int
    max_records: int
    max_positions: int

    def validate(self):
        if (any(type(v) is not int or v <= 0 for v in vars(self).values())
                or self.max_input_bytes > 1024*_MIB
                or not 32*_MIB <= self.max_address_space_bytes <= 8192*_MIB
                or self.max_rss_bytes > self.max_address_space_bytes
                or not 100 <= self.deadline_ms <= 120_000
                or self.max_records > 200_000 or self.max_positions > 100_000_000):
            raise ValueError("invalid_resource_policy")


def _sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _report_pin(report, policy):
    if not isinstance(report, dict) or any(k not in report for k in _REPORT_KEYS):
        raise ValueError("invalid_resource_restore_pin")
    p = {k: report[k] for k in _REPORT_KEYS}
    if (p["status"] != "complete" or p["read_only"] is not True
            or p["source_archive_modified"] is not False or p["customer_publication"] is not False
            or any(type(p[k]) is not int or p[k] != 0 for k in ("azure_writes", "network_requests"))
            or type(p["record_count"]) is not int or not 0 < p["record_count"] <= policy.max_records
            or not _sha(p["canonical_sha256"])
            or not isinstance(p["source_snapshot_id"], str)
            or not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", p["source_snapshot_id"])
            or not isinstance(p["source_captured_at_utc"], str)
            or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z", p["source_captured_at_utc"])
            or p["source_archive_path"] != f'data/national/snapshots/{p["source_snapshot_id"]}.json.gz'):
        raise ValueError("invalid_resource_restore_pin")
    if datetime.fromisoformat(p["source_captured_at_utc"].replace("Z","+00:00")).strftime("%Y%m%dT%H%M%SZ") != p["source_snapshot_id"]:
        raise ValueError("invalid_resource_restore_pin")
    return p


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("nonfinite_json")


def _read_pinned(path, size, digest):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size != size:
            raise ValueError("input_not_pinned_regular_file")
        data = bytearray()
        h = hashlib.sha256()
        while len(data) < size:
            chunk = os.read(fd, min(_CHUNK, size-len(data)))
            if not chunk:
                raise ValueError("short_input")
            h.update(chunk)
            data.extend(chunk)
        after = os.fstat(fd)
        attributes = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before,k) != getattr(after,k) for k in attributes) or h.hexdigest() != digest:
            raise ValueError("input_digest_or_identity_mismatch")
        return json.loads(data.decode("utf-8"), object_pairs_hook=_strict_object, parse_constant=_reject_constant)
    finally:
        os.close(fd)


def _vector(census, topology):
    values = [census[group][k] for group, keys in _GROUPS for k in keys]
    values += [census["date_representations"][field][k] for field in DATE_FIELDS for k in DATES]
    values += [census[k] for k in _COUNTERS]
    values += [int(census["crs"]["state_or_collection_declaration_present"]),
               census["crs"]["records_with_declaration"], int(topology is not None)]
    values += [topology["topology"][k] if topology else 0 for k in BUCKETS]
    # Two reserved slots require zero, three GEOS components only if topology.
    values += [0,0] + ([int(x) for x in topology["engine"]["geos_version"].split(".")] if topology else [0,0,0])
    if len(values) != _N or any(type(x) is not int or not 0 <= x < 2**64 for x in values):
        raise ValueError("invalid_counter_vector")
    return values


def _child_peak_rss():
    # Linux getrusage(RUSAGE_SELF).ru_maxrss may retain the parent's fork
    # high-water before exec. The spawned Python worker's /proc VmHWM is
    # scoped to its current executable address space instead.
    with open("/proc/self/status",encoding="ascii") as stream:
        fields = [line.split() for line in stream if line.startswith("VmHWM:")]
    if (len(fields) != 1 or len(fields[0]) != 3 or fields[0][2] != "kB"
            or not re.fullmatch(r"[0-9]+",fields[0][1])):
        raise ValueError("child_peak_rss_unavailable")
    kib = int(fields[0][1])
    if kib <= 0:
        raise ValueError("child_peak_rss_unavailable")
    return kib * 1024


def _silence():
    # Keep any native engine diagnostics out of the parent logs.
    fd = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(fd, 1)
        os.dup2(fd, 2)
    finally:
        if fd > 2:
            os.close(fd)


def _block():
    while True:
        time.sleep(60)


def _worker(path, size, digest, report, pin, policy, case, packet, ready):
    try:
        _silence()
        import resource
        # Bound numerical backend thread fan-out before any optional import.
        for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
            os.environ[name] = "1"
        # Applies inside this spawned worker, not to parent or pre-limit startup.
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        limit = policy.max_address_space_bytes
        if any(v != resource.RLIM_INFINITY and v < limit for v in (soft,hard)):
            raise ValueError("address_space_ceiling_unavailable")
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        if resource.getrlimit(resource.RLIMIT_AS) != (limit, limit):
            raise ValueError("address_space_ceiling_unavailable")
        if case == "ignore_term":
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        ready.value = 1
        if case in ("hang", "ignore_term"):
            _block()
        if case == "crash":
            os._exit(73)
        if case == "alloc_over_limit":
            try:
                bytearray(limit + 1)
            except MemoryError:
                os._exit(76)
            os._exit(77)
        state = _read_pinned(path, size, digest)
        limits = dict(max_records=policy.max_records,max_positions=policy.max_positions)
        census = census_restored_records(state, report, **limits)
        topology = assess_restored_topology(state, report, pin, **limits) if pin is not None else None
        values = _vector(census, topology)
        peak = _child_peak_rss()
        if case == "oversize_rss":
            peak = policy.max_rss_bytes + 1
        result = _PACKET.pack(_MAGIC,bytes.fromhex(digest),bytes.fromhex(report["canonical_sha256"]),
            bytes.fromhex(canonical_hash(pin)) if pin is not None else bytes(32),
            census["record_count"],size,census["visited_positions"],
            topology["visited_positions"] if topology else 0,peak,*values)
        if case == "partial":
            packet[:12] = result[:12]
            return
        result += hashlib.sha256(result).digest()
        if case == "wrong":
            result = result[:-1] + bytes([result[-1] ^ 1])
        packet[:] = result
        ready.value = 2
        if case == "crash_after":
            os._exit(75)
        if case == "hang_after":
            _block()
    except BaseException:
        # Fixed exit code: no raw exception or child traceback.
        os._exit(74)


def _decode(raw, size, digest, report, pin, policy):
    if len(raw) != _PACKET.size + 32 or hashlib.sha256(raw[:-32]).digest() != raw[-32:]:
        raise ValueError("resource_packet_digest_mismatch")
    magic, file_hash, state_hash, pin_hash, records, bytes_read, cpos, tpos, peak, *values = _PACKET.unpack(raw[:-32])
    if (magic != _MAGIC or file_hash.hex() != digest or state_hash.hex() != report["canonical_sha256"]
            or pin_hash != (bytes.fromhex(canonical_hash(pin)) if pin is not None else bytes(32))
            or records != report["record_count"] or bytes_read != size
            or cpos > policy.max_positions or tpos > policy.max_positions
            or not 0 < peak <= policy.max_rss_bytes):
        raise ValueError("resource_receipt_invalid")
    offset = 0
    def take(keys):
        nonlocal offset
        result = dict(zip(keys,values[offset:offset+len(keys)]))
        offset += len(keys)
        return result
    groups = {name:take(keys) for name, keys in _GROUPS}
    dates = {field:take(DATES) for field in DATE_FIELDS}
    counters = take(_COUNTERS)
    collection, declared, has_topology = (values[offset+i] for i in range(3))
    offset += 3
    topo = take(BUCKETS)
    zero1,zero2,major,minor,patch = values[offset:]
    if (any(sum(g.values()) != records for g in (*groups.values(),*dates.values()))
            or any(n > records for n in counters.values())
            or counters["duplicate_id_groups"] > counters["duplicate_extra_records"]
            or counters["duplicate_extra_records"] >= records
            or collection not in (0,1) or declared > records
            or has_topology != int(pin is not None) or zero1 or zero2):
        raise ValueError("resource_counter_mismatch")
    if pin is None:
        if any(topo.values()) or tpos or major or minor or patch:
            raise ValueError("resource_unrequested_topology")
        topology = None
    else:
        if sum(topo.values()) != records or major <= 0 or max(major,minor,patch) > 999:
            raise ValueError("resource_topology_counter_mismatch")
        topology = {"counts":topo,"visited_positions":tpos,"crs_pin_sha256":pin_hash.hex(),
                    "engine":{"shapely_version":SHAPELY_VERSION,"geos_version":f"{major}.{minor}.{patch}"},
                    "assessment":"conditional_on_trusted_provenance"}
    return {"source_snapshot_id":report["source_snapshot_id"],
            "source_captured_at_utc":report["source_captured_at_utc"],
            "state_sha256":state_hash.hex(),"input_sha256":file_hash.hex(),"input_bytes":bytes_read,
            "record_count":records,"census_positions":cpos,"child_peak_rss_bytes":peak,
            "child_peak_rss_basis":"linux_proc_self_VmHWM_since_exec",
            **groups,**counters,"date_representations":dates,
            "crs_declarations":{"collection":bool(collection),"records":declared},
            "topology":topology,"actual_axis_order":"not_assessed","geodetic_topology":"not_assessed",
            "cross_feature_overlap":"not_assessed","date_semantics":"not_assessed",
            "cross_snapshot_identity":"not_assessed","customer_visibility":"not_assessed",
            "rights_evidence_ref":None,"disposition":"hold"}


def _reap(process):
    if process.exitcode is not None:
        process.join(0)
        return True
    for action in (process.terminate,process.kill):
        try:
            action()
        except (OSError,ValueError):
            pass
        process.join(_GRACE)
        if process.exitcode is not None:
            return True
    return False


def _supervise(path, *, expected_bytes, expected_sha256, report, crs_pin, policy, case):
    if sys.platform != "linux" or not isinstance(policy,Policy):
        raise ValueError("unsupported_resource_environment")
    policy.validate()
    if (type(expected_bytes) is not int or not 0 < expected_bytes <= policy.max_input_bytes
            or not _sha(expected_sha256) or case not in _CASES):
        raise ValueError("invalid_resource_input_pin")
    path = os.fspath(path)
    if not isinstance(path,str) or not path or len(path) > 4096 or "\x00" in path:
        raise ValueError("invalid_resource_path")
    rp = _report_pin(report,policy)
    if crs_pin is not None:
        _validate_crs_pin(crs_pin,rp)
        crs_pin = dict(crs_pin)
    started = time.monotonic_ns()
    deadline = started + policy.deadline_ms*1_000_000
    ctx = mp.get_context("spawn")
    packet = ctx.RawArray("B",_PACKET.size+32)
    ready = ctx.RawValue("B",0)
    process = ctx.Process(target=_worker,args=(path,expected_bytes,expected_sha256,rp,crs_pin,policy,case,packet,ready),daemon=True)
    status, receipt, code, observed_peak = "SUPERVISOR_ERROR", None, None, 0
    try:
        if time.monotonic_ns() < deadline:
            process.start()
            while process.exitcode is None and time.monotonic_ns() < deadline:
                # Do not attribute a pre-exec fork's inherited RSS to the
                # worker. Sample after its own address-space limit is set.
                if ready.value >= 1:
                    try:
                        observed_peak = max(observed_peak,proc_rss(process.pid))
                    except IncompleteSampling:
                        # Exiting child can vanish between poll and proc read;
                        # acceptance requires its own kernel VmHWM in the packet.
                        pass
                if observed_peak > policy.max_rss_bytes:
                    status = "RSS_LIMIT"
                    break
                process.join(min(0.01,max(0,deadline-time.monotonic_ns())/1e9))
            if status != "RSS_LIMIT":
                if process.exitcode is None or time.monotonic_ns() >= deadline:
                    status = "DEADLINE"
                elif process.exitcode != 0 or ready.value != 2:
                    status = "REJECTED"
                else:
                    try:
                        receipt = _decode(bytes(packet),expected_bytes,expected_sha256,rp,crs_pin,policy)
                        status = "COMPLETE" if time.monotonic_ns() < deadline else "DEADLINE"
                    except (ValueError,struct.error):
                        status = "REJECTED"
        else:
            status = "DEADLINE"
    except (OSError,RuntimeError,ValueError):
        status,receipt = "SUPERVISOR_ERROR",None
    finally:
        if process.pid is not None:
            try:
                reaped = _reap(process)
            except (OSError,ValueError):
                reaped = False
            if reaped:
                code = process.exitcode
                process.close()
            else:
                status = "CLEANUP_UNCONFIRMED"
        else:
            process.close()
    if status != "COMPLETE" or code != 0:
        receipt = None
    return {"resource_version":VERSION,"status":status,"exit_code":code,
            "elapsed_ms":(time.monotonic_ns()-started)//1_000_000,
            "worker_phase":{0:"not_ready",1:"started",2:"result_written"}.get(ready.value,"unknown"),
            "observed_child_rss_bytes":observed_peak or None,
            "policy":dict(vars(policy)),"receipt":receipt,"disposition":"hold"}


def supervise_local_export(path, *, expected_bytes, expected_sha256, report, crs_pin, policy):
    """Run one trusted local-file assessment, never grant permission to run it.

    No CLI, no default path, no auto-restore, no retries. crs_pin=None means
    explicitly census-only; topology is absent, never counted as zero.
    """
    return _supervise(path,expected_bytes=expected_bytes,expected_sha256=expected_sha256,
                      report=report,crs_pin=crs_pin,policy=policy,case="ok")
