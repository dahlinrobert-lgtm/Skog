"""Separate private Windows console-metadata-only candidate.
No input, prompt, credentials, provider calls or queue mutations. No approval issued.
"""
import datetime as dt
import functools
import hashlib
import importlib
import importlib.machinery
import json
import multiprocessing
import os
import re
from pathlib import Path
import secrets
import stat
import sys
import time

NAME = "sentinel_reference_laser_console_metadata_owner_candidate.py"
CONSOLE = "sentinel_reference_laser_console_metadata_rehearsal.py"
PREFLIGHT = "sentinel_reference_laser_console_preflight_contract.py"
PINS = {CONSOLE: "22bf4cc415439aed4d95cb5ce98d8c85dda416735c36b1c8815e032d82059bb6",
        PREFLIGHT: "dfee4ea65ee08dbefb033afb7b7347d1334522d3a14127692bc55b8c300db94e"}
INTENT = "laser-local-console-metadata-owner-20261219-v1"
CONFIRM = "--confirm-owner-one-shot-console-metadata-only"
SCOPE = {"purpose":"console_metadata_only","max_workers":1,"deadline_seconds":20,
         "network":False,"credentials":False,"prompt":False,
         "queue_records":False,"mode_changes":False}
CONTRACT = "laser-local-console-metadata-owner-v1"
PYTHON_PIN = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"
APPROVAL = INTENT + ".approval.json"
MARKER = INTENT + ".consumed"
FLAGS = ("actual_console_verified","actual_credential_input_verified",
         "actual_reference_verified","actual_historical_coverage_verified",
         "model_evaluation_authorized","live_execution_authorized")
FAILURES = ("deadline","deadline_or_receipt","worker_failure",
            "request_outside_plan","worker_cleanup_unverified","input_cancelled")
REASONS = {"console_handle_unavailable":None,"console_modes_unavailable":"console_unavailable",
           "vt_input_enabled":"console_input_not_clean",
           "queue_count_unavailable":"console_input_not_clean",
           "queue_has_pending_events":"console_input_not_clean",
           "synthetic_queue_empty":None,"console_metadata_failure":None,
           "console_metadata_cleanup_unverified":None,"console_metadata_binding_unavailable":None}
OBSERVATIONS = tuple("queue_empty_observed" if reason=="synthetic_queue_empty" else reason
                     for reason in REASONS) + ("console_not_shared","deadline","input_cancelled")


class Stop(ValueError):
    pass


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _info(path, directory):
    s = path.lstat()
    if (getattr(s, "st_file_attributes", 0) & 0x441400
            or not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode))):
        raise Stop("unsafe_path")
    return s


def _chain(path):
    if not path.is_absolute() or ".." in path.parts:
        raise Stop("unsafe_path")
    for item in (path, *path.parents):
        _info(item, True)


def _read(path, cap):
    before = _info(path, False)
    if not 0 < before.st_size <= cap:
        raise Stop("byte_budget")
    with path.open("rb") as f:
        raw = f.read(cap + 1)
    after = _info(path, False)
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if len(raw) != before.st_size or identity(before) != identity(after):
        raise Stop("file_changed")
    return raw


def _is_digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _fixed_windows(path):
    if os.name != "nt" or not path.is_absolute() or len(path.drive) != 2 or path.drive[1] != ":":
        raise Stop("owner_windows_required")
    import ctypes
    drive_type = ctypes.WinDLL("kernel32", use_last_error=True, winmode=0x800).GetDriveTypeW
    drive_type.argtypes = [ctypes.c_wchar_p]
    drive_type.restype = ctypes.c_uint
    if drive_type(path.anchor) != 3:
        raise Stop("unsafe_path")
    _chain(path)


def _runtime():
    if (os.name != "nt" or not sys.flags.isolated or not sys.flags.no_site
            or not sys.dont_write_bytecode or sys.version_info[:2] != (3, 12)):
        raise Stop("owner_runtime_required")
    exe = Path(sys.executable)
    if exe.name.lower() != "python.exe":
        raise Stop("owner_runtime_required")
    _fixed_windows(exe.parent)
    if _digest(_read(exe, 64 * 1024 * 1024)) != PYTHON_PIN:
        raise Stop("interpreter_digest")


def _owner_paths():
    # No CLI-supplied path, no new directory or file created here.
    local = Path(os.environ["LOCALAPPDATA"])
    _fixed_windows(local)
    parent = local / "Skogssikt"
    custody = parent / "LaserConsoleMetadataOwner"
    launcher = Path(__file__).absolute().parent
    workspace = launcher.parent
    if (launcher.name != "launcher" or workspace.parent != parent
            or not re.fullmatch(r"LaserConsoleMetadata-code-[0-9a-f]{32}", workspace.name)):
        raise Stop("owner_staging_required")
    for p in (parent, workspace, launcher, custody):
        _fixed_windows(p)
    return workspace, custody


def _layout(workspace, launcher_pin):
    if not _is_digest(launcher_pin):
        raise Stop("bundle_digest")
    _runtime()
    owner_workspace, custody = _owner_paths()
    if workspace != owner_workspace:
        raise Stop("owner_staging_required")
    launcher = workspace / "launcher"
    root = workspace / "bundle"
    directory = root / "scripts"
    for p in (root, directory):
        _fixed_windows(p)
    if ({p.name for p in workspace.iterdir()} != {"launcher", "bundle"}
            or {p.name for p in launcher.iterdir()} != {NAME}
            or Path(__file__).absolute() != launcher / NAME
            or _digest(_read(launcher / NAME, 65536)) != launcher_pin
            or {p.name for p in root.iterdir()} != {"scripts"}
            or {p.name for p in directory.iterdir()} != set(PINS)):
        raise Stop("bundle_shape")
    for name, pin in PINS.items():
        if _digest(_read(directory / name, 65536)) != pin:
            raise Stop("bundle_digest")
    return root, directory, custody


def _load(workspace, launcher_pin):
    """Use only the exact pinned namespace, then recheck bytes and origins."""
    root, directory, custody = _layout(workspace, launcher_pin)
    if any(n == "scripts" or n.startswith("scripts.") for n in sys.modules):
        raise Stop("import_already_loaded")
    # Child spawn inherits sys.path; remove duplicate bundle roots.
    sys.path[:] = [str(root)] + [p for p in sys.path if p != str(root)]
    finder = importlib.machinery.PathFinder
    spec = finder.find_spec("scripts", sys.path)
    if (spec is None or spec.origin is not None
            or list(spec.submodule_search_locations or ()) != [str(directory)]):
        raise Stop("import_origin")
    for name in PINS:
        spec = finder.find_spec("scripts." + name[:-3], [str(directory)])
        if spec is None or spec.origin != str(directory / name) or type(spec.loader) is not importlib.machinery.SourceFileLoader:
            raise Stop("import_origin")
    modules = {}
    for name in PINS:
        module = importlib.import_module("scripts." + name[:-3])
        if (module.__file__ != str(directory / name) or module.__spec__.origin != str(directory / name)
                or type(module.__loader__) is not importlib.machinery.SourceFileLoader):
            raise Stop("import_origin")
        modules[name] = module
    _layout(workspace, launcher_pin)
    return modules, custody


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Stop("approval_record")
        result[key] = value
    return result


def _exact(value, expected):
    return type(value) is type(expected) and (
        value.keys()==expected.keys() and all(_exact(value[k], v) for k,v in expected.items())
        if type(expected) is dict else value==expected)


def _utc(value):
    if type(value) is not str:
        raise Stop("approval_record")
    stamp=dt.datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    if stamp.strftime("%Y-%m-%dT%H:%M:%SZ")!=value:
        raise Stop("approval_record")
    return stamp


def _approval(custody, digest, launcher_pin):
    raw=_read(custody / APPROVAL,4096)
    if not _is_digest(digest) or not secrets.compare_digest(_digest(raw),digest):
        raise Stop("approval_digest")
    static={"intent":INTENT,"owner_confirmed":True,"private_windows":True,
            "no_retry_no_credentials":True,"scope":SCOPE,"launcher_sha256":launcher_pin,
            "interpreter_sha256":PYTHON_PIN,"dependency_sha256":PINS}
    try:
        record=json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        if type(record) is not dict or set(record)!={*static,"issued_utc","expires_utc"}:
            raise Stop("approval_record")
        if not all(_exact(record[k],v) for k,v in static.items()):
            raise Stop("approval_record")
        issued,expires=_utc(record["issued_utc"]),_utc(record["expires_utc"])
        if not issued<=dt.datetime.now(dt.timezone.utc)<expires<=issued+dt.timedelta(minutes=30):
            raise Stop("approval_expiry")
    except Stop:
        raise
    except (ValueError,TypeError,RecursionError,OverflowError):
        raise Stop("approval_record") from None


def _consume(custody, digest):
    _chain(custody)
    try:
        fd = os.open(custody / MARKER, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Stop("already_consumed") from None
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write((digest + "\n").encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        raise Stop("marker_write_failed") from None


def _observation(reason, shared=False):
    return {"contract":CONTRACT,"reason":reason,"same_console_observed":shared}


def _same_console(parent_pid):
    # Explicit bounded GetConsoleProcessList, no PID output. A matching list
    # is local feasibility evidence only, not assurance of exclusive access.
    if os.name!="nt" or type(parent_pid) is not int or parent_pid<=0:
        return False
    import ctypes
    from ctypes import wintypes as w
    api=ctypes.WinDLL("kernel32",use_last_error=True,winmode=0x800).GetConsoleProcessList
    api.argtypes=[ctypes.POINTER(w.DWORD),w.DWORD]
    api.restype=w.DWORD
    pids=(w.DWORD*64)()
    n=api(pids,64)
    return 0<n<=64 and parent_pid in pids[:n] and os.getpid() in pids[:n]


def _metadata_reason(raw, contract):
    if (type(raw) is not dict or type(raw.get("reason")) is not str
            or raw["reason"] not in REASONS
            or not _exact(raw,contract._report(raw["reason"],REASONS[raw["reason"]]))):
        raise Stop("untrusted_receipt")
    return "queue_empty_observed" if raw["reason"]=="synthetic_queue_empty" else raw["reason"]


def _observe_metadata(module, contract):
    # This is the only actual metadata binding; reached solely inside the
    # consumed, verified Windows worker. No input or console modifications.
    import ctypes
    library=ctypes.WinDLL("kernel32",use_last_error=True,winmode=0x800)
    return _metadata_reason(module.rehearse_fixture(library),contract)


def _worker(index,deadline,*,workspace,launcher_pin,digest,nonce,parent_pid):
    if type(index) is not int or index!=0:
        raise Stop("outside_scope")
    modules,custody=_load(workspace,launcher_pin)
    _approval(custody,digest,launcher_pin)
    if _read(custody/MARKER,65)!=(digest+"\n").encode("ascii"):
        raise Stop("marker_mismatch")
    shared=False
    reason="console_metadata_failure"
    try:
        if not time.monotonic()<deadline<=time.monotonic()+20:
            reason="deadline"
        else:
            shared=_same_console(parent_pid)
            if not shared:
                reason="console_not_shared"
            else:
                reason=_observe_metadata(modules[CONSOLE],modules[PREFLIGHT])
                if time.monotonic()>=deadline:
                    reason="deadline"
    except KeyboardInterrupt:
        reason="input_cancelled"
    except Exception:
        reason="console_metadata_failure"
    return {"contract":CONTRACT,"index":0,"nonce":nonce,"approval_digest":digest,
            "receipt":_observation(reason,shared)}


def _binding(raw, nonce, digest):
    if (type(raw) is not dict or set(raw)!={"contract","index","nonce","approval_digest","receipt"}
            or not _exact(raw["contract"],CONTRACT) or not _exact(raw["index"],0)
            or type(raw["nonce"]) is not str or not raw["nonce"].isascii()
            or not secrets.compare_digest(raw["nonce"],nonce)
            or not _is_digest(raw["approval_digest"]) or not secrets.compare_digest(raw["approval_digest"],digest)):
        raise Stop("untrusted_receipt")
    r=raw["receipt"]
    if (type(r) is not dict or set(r)!=set(_observation("console_metadata_failure"))
            or not _exact(r["contract"],CONTRACT) or type(r["reason"]) is not str
            or r["reason"] not in OBSERVATIONS or type(r["same_console_observed"]) is not bool
            or (r["reason"]=="console_not_shared" and r["same_console_observed"])
            or (r["reason"] in OBSERVATIONS[:len(REASONS)] and r["reason"]!="console_metadata_failure"
                and not r["same_console_observed"])):
        raise Stop("untrusted_receipt")
    return _observation(r["reason"],r["same_console_observed"])


def _child_entry(send, worker, index, deadline):
    # Target is in this launcher rather than a repository dependency, so
    # spawned children start with a clean scripts namespace.
    try:
        payload = json.dumps(worker(index, deadline), allow_nan=False).encode()
        if len(payload) <= 2048:
            send.send_bytes(payload)
    except Exception:
        pass
    finally:
        send.close()


def _supervise(worker, index, seconds):
    def failure(reason):
        return {"status": "blocked", "reason": reason, "service": None,
                **dict.fromkeys(FLAGS[:3], False)}
    if type(index) is not int or index != 0 or type(seconds) is not int or not 0 < seconds <= 20:
        return failure("request_outside_plan")
    deadline = time.monotonic() + seconds
    ctx = multiprocessing.get_context("spawn")
    receive, send = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_child_entry, args=(send, worker, index, deadline))
    started = False
    try:
        process.start()
        started = True
        send.close()
        process.join(max(0, deadline - time.monotonic()))
        if process.is_alive() or time.monotonic() >= deadline:
            return failure("deadline")
        if process.exitcode != 0 or not receive.poll(0):
            return failure("worker_failure")
        try:
            payload = json.loads(receive.recv_bytes(2048), object_pairs_hook=_unique)
        except (OSError, EOFError, ValueError):
            return failure("worker_failure")
        if type(payload) is not dict or time.monotonic() >= deadline:
            return failure("deadline_or_receipt")
        return payload
    except (OSError, ValueError):
        return failure("worker_failure")
    except KeyboardInterrupt:
        return failure("input_cancelled")
    finally:
        send.close()
        receive.close()
        if started or process.pid is not None:
            if process.is_alive():
                process.kill()
                process.join(1)
            if process.is_alive():
                raise RuntimeError("worker_cleanup_unverified")
            process.close()


def _report(reason,consumed=False,started=0,shared=False):
    return {"status":"blocked","reason":reason,"approval_consumed":consumed,
            "console_worker_attempts_upper_bound":started,"network_requests":0,
            "same_console_observed":shared,"prompt_authorized":False,"retry_authorized":False,
            "queue_records_read":0,"queue_records_removed":0,"console_mode_changes":0,
            "visual_no_echo_verified":False,**dict.fromkeys(FLAGS,False)}


def _run(launcher_pin,digest):
    consumed=False
    started=0
    try:
        _runtime()
        workspace,custody=_owner_paths()
        _modules,verified_custody=_load(workspace,launcher_pin)
        if custody!=verified_custody:
            raise Stop("unsafe_path")
        _approval(custody,digest,launcher_pin)
        if {p.name for p in custody.iterdir()}-{APPROVAL,MARKER}:
            raise Stop("custody_shape")
        _consume(custody,digest)
        consumed=True
        nonce=secrets.token_hex(16)
        worker=functools.partial(_worker,workspace=workspace,launcher_pin=launcher_pin,
                                digest=digest,nonce=nonce,parent_pid=os.getpid())
        started=1
        raw=_supervise(worker,0,20)
        if (type(raw) is dict and set(raw)=={"status","reason","service",*FLAGS[:3]}
                and raw["status"]=="blocked" and raw["service"] is None
                and all(raw[k] is False for k in FLAGS[:3])
                and type(raw["reason"]) is str and raw["reason"] in FAILURES):
            return _report(raw["reason"],True,1)
        try:
            checked=_binding(raw,nonce,digest)
            return _report(checked["reason"],True,1,checked["same_console_observed"])
        except Stop:
            return _report("untrusted_receipt",True,1)
    except Stop as exc:
        fixed=("unsafe_path","owner_windows_required","owner_runtime_required",
               "interpreter_digest","owner_staging_required","bundle_shape","bundle_digest",
               "byte_budget","file_changed","import_already_loaded","import_origin",
               "approval_digest","approval_record","approval_expiry","custody_shape",
               "already_consumed","marker_write_failed","outside_scope")
        reason=exc.args[0] if len(exc.args)==1 and exc.args[0] in fixed else "local_failure"
        return _report(reason,consumed or reason in ("already_consumed","marker_write_failed"),started)
    except KeyboardInterrupt:
        return _report("input_cancelled",consumed,started)
    except RuntimeError:
        return _report("worker_cleanup_unverified" if started else "local_failure",consumed,started)
    except (OSError,ValueError,TypeError,AttributeError,ImportError,KeyError):
        return _report("local_failure",consumed,started)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    result = _report("confirmation_required")
    if len(argv) == 3 and argv[0] == CONFIRM and all(_is_digest(x) for x in argv[1:]):
        result = _run(argv[1], argv[2])
    print(json.dumps(result, sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
