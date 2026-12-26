"""Review-only adapter and sealed workflow-text generator. Never auto-executes.

The generated .yml.txt is inert in Skog. Installation and dispatch require
separate owner decisions; context checks are not authenticated authority.
"""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import signal
import ssl
import stat
import subprocess
import sys
import tempfile
import zipfile

TARGET = "dahlinrobert-lgtm/skogssikt-beta-qualification"
OWNER = "dahlinrobert-lgtm"
WORKFLOW = ".github/workflows/pm035-consolidated-metadata-01.yml"
REF = "refs/heads/main"
SCOPE = "PM035-METADATA-ONLY-1.66.0"
UPLOAD_PIN = "bbbca2ddaa5d8feaa63e36b76fdaad77386f024f"
PINS = {
    "pm035-playwright-metadata-preflight.py":
        (7540, "fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d"),
    "pm035-playwright-metadata-preflight.test.py":
        (5542, "56057420e7f611dc73e6af8256dc497561ab61c5bf997a0565d90712b0d57a66"),
    "pm035-playwright-metadata-transport.py":
        (11622, "33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2"),
    "pm035-playwright-metadata-transport.test.py":
        (9995, "82a93cf05b3d0d7587e925435de5f0cef23dbf3cc953bd3d2daa44ed38c26dd3"),
}
PREFIX = ("attempt-started.json", "index.json", "tag-receipt.json",
          "manifest.json", "playwright.json", "playwright-core.json", "release.json")
SUMMARY = "summary.json"
LIMITS = {name: 4096 if name in (PREFIX[0], PREFIX[2], SUMMARY)
          else 2 * 1024 * 1024 for name in (*PREFIX, SUMMARY)}
MAX_TOTAL = 5 * 2 * 1024 * 1024 + 3 * 4096
MAX_MANIFEST = 4096
MAX_ZIP = MAX_TOTAL + MAX_MANIFEST + 65536
ARCHIVE = "pm035-private-metadata-01.zip"
MANIFEST = "custody-manifest.json"
BLOCK_ENV = {"ssl_cert_file", "ssl_cert_dir", "sslkeylogfile",
             "http_proxy", "https_proxy", "all_proxy", "no_proxy"}
SCOPE_ENV = {
    "PM_REPO": TARGET, "PM_REF": REF, "PM_PRIVATE": "true",
    "PM_ACTOR": OWNER, "PM_TRIGGER": OWNER, "PM_EVENT": "workflow_dispatch",
    "PM_RUN": "1", "PM_ATTEMPT": "1",
    "PM_WORKFLOW_REF": TARGET + "/" + WORKFLOW + "@" + REF,
}
TRANSPORT_TIMEOUT = 135


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def validate_context(env):
    for name, value in SCOPE_ENV.items():
        require(env.get(name) == value, "invocation guard")
    revision = env.get("PM_HEAD", "")
    require(re.fullmatch(r"[a-f0-9]{40}", revision) is not None
            and env.get("PM_WORKFLOW_SHA") == revision
            and env.get("PM_CONFIRM") == "RUN-METADATA-ONLY:" + revision,
            "reviewed revision guard")
    return revision


def verify_host(env, observation, cert_count):
    expected = {"system": "Linux", "machine": "x86_64", "distribution": "ubuntu",
                "release": "24.04", "python": (3, 12)}
    require(observation == expected, "host capability")
    require(env.get("RUNNER_OS") == "Linux" and env.get("RUNNER_ARCH") == "X64"
            and env.get("RUNNER_ENVIRONMENT") == "github-hosted", "runner capability")
    require(not any(k.lower() in BLOCK_ENV and v for k, v in env.items()),
            "TLS/proxy override")
    require(type(cert_count) is int and cert_count > 0, "TLS CA capability")


def inspect_host(env):
    os_id = platform.freedesktop_os_release()
    observation = {"system": platform.system(), "machine": platform.machine(),
                   "distribution": os_id.get("ID"), "release": os_id.get("VERSION_ID"),
                   "python": sys.version_info[:2]}
    # Reject overrides before constructing a trust context.
    require(not any(k.lower() in BLOCK_ENV and v for k, v in env.items()),
            "TLS/proxy override")
    context = ssl.create_default_context()
    require(context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname,
            "TLS verification capability")
    verify_host(env, observation, context.cert_store_stats().get("x509_ca", 0))


def validate_sources(sources):
    require(type(sources) is dict and set(sources) == set(PINS), "source scope")
    for name, (size, digest) in PINS.items():
        raw = sources[name]
        require(type(raw) is bytes and len(raw) == size and sha(raw) == digest,
                "source byte pin")


def decode_sources(payload):
    require(type(payload) is dict and set(payload) == set(PINS), "source scope")
    result = {}
    for name, (size, _) in PINS.items():
        encoded = payload[name]
        require(type(encoded) is str and len(encoded) == 4 * ((size + 2) // 3),
                "sealed source length")
        raw = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(raw).decode("ascii") == encoded, "sealed source encoding")
        result[name] = raw
    validate_sources(result)
    return result


def safe_absolute(value):
    require(isinstance(value, str) and value and not any(c in value for c in "\r\n\x00"),
            "path envelope")
    path = Path(value)
    require(path.is_absolute() and path.resolve(strict=True) == path, "path identity")
    return path


def private_dir(path):
    st = path.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.geteuid()
            and stat.S_IMODE(st.st_mode) == 0o700, "private directory")


def file_stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def roster(names):
    names = set(names)
    body = names - {SUMMARY}
    require(names <= set(LIMITS) and body == set(PREFIX[:len(body)])
            and (SUMMARY not in names or PREFIX[0] in names), "receipt roster")
    return tuple(n for n in LIMITS if n in names)


def inventory(directory):
    """Bounded no-follow flat inventory; never extracts or normalizes originals."""
    private_dir(directory)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        # Never enumerate an unbounded directory into memory.
        with os.scandir(fd) as entries:
            names = []
            for entry in entries:
                require(len(names) < len(LIMITS), "receipt count")
                names.append(entry.name)
        ordered = roster(names)
        data = {}
        stamps = {}
        total = 0
        for name in ordered:
            sub = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            try:
                st = os.fstat(sub)
                require(stat.S_ISREG(st.st_mode) and st.st_uid == os.geteuid()
                        and st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == 0o600,
                        "receipt file identity")
                require(0 < st.st_size <= LIMITS[name], "receipt size")
                with os.fdopen(os.dup(sub), "rb") as stream:
                    raw = stream.read(LIMITS[name] + 1)
                require(len(raw) == st.st_size and file_stamp(st) == file_stamp(os.fstat(sub)),
                        "receipt changed")
                total += len(raw)
                require(total <= MAX_TOTAL, "receipt total")
                data[name] = raw
                stamps[name] = file_stamp(st)
            finally:
                os.close(sub)
        with os.scandir(fd) as entries:
            observed = set()
            for entry in entries:
                require(len(observed) < len(LIMITS) and entry.name in stamps
                        and file_stamp(entry.stat(follow_symlinks=False)) == stamps[entry.name],
                        "receipt changed after read")
                observed.add(entry.name)
        require(observed == set(stamps)
                and os.path.samestat(directory.lstat(), os.fstat(fd)), "receipt directory changed")
        return data
    finally:
        os.close(fd)


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def json_object(raw):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                       parse_constant=lambda _: require(False, "non-finite JSON"))
    require(type(value) is dict, "JSON object")
    return value


def transport_state(data, returncode):
    """A full shaped receipt alone is not success; gate remains unqualified."""
    if type(returncode) is not int or returncode != 0 or set(data) != set(LIMITS):
        return "HOLD"
    try:
        marker = json_object(data[PREFIX[0]])
        expected = {"scope": SCOPE, "max_gets": 5, "max_bytes_each": 2097152,
                    "outer_deadline_seconds": 120}
        require(marker == expected and all(type(marker[k]) is int for k in expected
                                           if k != "scope"), "attempt marker")
        result = json_object(data[SUMMARY])
        flags = ("source_authenticity_verified", "signature_verified",
                 "support_status_verified", "package_bytes_verified",
                 "acquisition_authorized", "browser_authorized")
        require(set(result) == {"decision", "attempts", "index_digest",
                               "manifest_digest", "release_tag", *flags}
                and result["decision"] == "CONSISTENT_METADATA_ONLY"
                and type(result["attempts"]) is int and result["attempts"] == 5
                and all(result[k] is False for k in flags)
                and result["release_tag"] == "v1.66.0", "transport receipt")
        require(result["index_digest"] == "sha256:" + sha(data["index.json"])
                and result["manifest_digest"] == "sha256:" + sha(data["manifest.json"]),
                "receipt digest")
        return "CONSISTENT_METADATA_ONLY"
    except (ValueError, KeyError, TypeError, RecursionError):
        return "HOLD"


def pack(data, returncode):
    """One bounded private ZIP, exact originals plus separate internal manifest."""
    require(type(data) is dict and bool(data), "no receipt")
    ordered = roster(data)
    for name in ordered:
        require(type(data[name]) is bytes and 0 < len(data[name]) <= LIMITS[name],
                "receipt bytes")
    require(sum(len(x) for x in data.values()) <= MAX_TOTAL, "receipt total")
    state = transport_state(data, returncode)
    manifest = json.dumps({
        "schema": "pm035-private-metadata-custody-01",
        "transport_result": state,
        "decision": "HOLD",
        "source_authenticity_verified": False, "custody_readback_verified": False,
        "acquisition_authorized": False, "browser_authorized": False,
        "files": {name: {"bytes": len(data[name]), "sha256": sha(data[name])}
                  for name in ordered},
    }, sort_keys=True, separators=(",", ":")).encode("ascii")
    require(len(manifest) <= MAX_MANIFEST, "manifest limit")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED, allowZip64=False) as archive:
        for name, raw in [*((n, data[n]) for n in ordered), (MANIFEST, manifest)]:
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, raw)
    raw = buf.getvalue()
    require(len(raw) <= MAX_ZIP, "archive limit")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.namelist() == [*ordered, MANIFEST]
                and all(archive.read(n) == data[n] for n in ordered)
                and archive.read(MANIFEST) == manifest, "local archive readback")
    return raw, state


def write_sources(directory, sources):
    validate_sources(sources)
    directory.mkdir(mode=0o700)
    for name, raw in sources.items():
        with (directory / name).open("xb") as file:
            file.write(raw)
    # Exact closed-world source readback before any script is executed.
    require(set(p.name for p in directory.iterdir()) == set(PINS), "source roster")
    reread = {}
    for name, (size, _) in PINS.items():
        path = directory / name
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            st = os.fstat(stream.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_uid == os.geteuid()
                    and st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == 0o600
                    and st.st_size == size, "source file identity")
            reread[name] = stream.read(size + 1)
    validate_sources(reread)


def group_exists(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def run_transport(source_dir, destination, timeout=TRANSPORT_TIMEOUT):
    # Existing transport owns all five routes and the inner deadline.
    command = [sys.executable, "-I", "-S", "-B",
               str(source_dir / "pm035-playwright-metadata-transport.py"),
               "--private-output", str(destination), "--reviewed-scope", SCOPE]
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
           "HOME": str(source_dir.parent), "TMPDIR": str(source_dir.parent)}
    child = subprocess.Popen(command, cwd=source_dir, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
    try:
        code = child.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=2)
        code = None
    if group_exists(child.pid):
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        # Cannot claim that residual descendants are quiescent.
        raise ValueError("residual process group")
    return code


def output_file(env):
    path = safe_absolute(env.get("GITHUB_OUTPUT"))
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK)
    st = os.fstat(fd)
    if not (stat.S_ISREG(st.st_mode) and st.st_uid == os.geteuid() and st.st_nlink == 1):
        os.close(fd)
        raise ValueError("output file identity")
    return fd


def stage(sources, env, host_check, transport):
    """Injected seams for offline tests; no implicit network call."""
    validate_context(env)
    host_check(env)
    validate_sources(sources)
    temp = safe_absolute(env.get("RUNNER_TEMP"))
    require(temp.is_dir() and temp.stat().st_uid == os.geteuid(), "runner temp")
    fd = output_file(env)
    try:
        root = Path(tempfile.mkdtemp(prefix="pm035-metadata-", dir=temp))
        private_dir(root)
        source_dir = root / "sources"
        write_sources(source_dir, sources)
        destination = root / "originals"
        code = transport(source_dir, destination)
        require(destination.exists(), "no receipt directory")
        data = inventory(destination)
        raw, state = pack(data, code)
        archive_path = root / ARCHIVE
        with archive_path.open("xb") as stream:
            stream.write(raw)
        require(archive_path.read_bytes() == raw, "local ZIP byte readback")
        # No raw metadata, digest, failure detail or IDs in console output.
        # Only the single generated archive path is passed privately to upload.
        with os.fdopen(os.dup(fd), "a", encoding="utf-8") as output:
            output.write("path=" + str(archive_path) + "\npackaged=true\ntransport=" + state + "\n")
        return state
    finally:
        os.close(fd)


def candidate(payload):
    # Called only by the generated review candidate if installed later.
    # No claim of external owner authorization, isolation or support here.
    os.umask(0o077)
    try:
        stage(decode_sources(payload), os.environ, inspect_host, run_transport)
    except Exception:  # Fail closed without logging raw metadata or tracebacks.
        print("PM035_METADATA_HOLD")
        return 2
    print("PM035_PRIVATE_RECEIPT_PREPARED")
    # Upload valid HOLD prefix first; final workflow step reports HOLD.
    return 0
