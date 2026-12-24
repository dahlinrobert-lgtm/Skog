"""Owner-local, metadata-only candidate. Never run without separate approval.

No install, binary/layer/tarball download, login, proxy, redirect or retry.
An exclusive new private destination consumes the attempt; never reuse it.
"""
import argparse
import hashlib
import http.client
import json
import multiprocessing as mp
import os
from pathlib import Path
import re
import ssl
import time
import types

VERSION = "1.66.0"
GATE_SHA256 = "fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d"
MAX_BYTES = 2 * 1024 * 1024
MAX_REQUESTS = 5
TOTAL_SECONDS = 120
REQUEST_SECONDS = 20
APPROVAL = "PM035-METADATA-ONLY-1.66.0"
GATE_FILE = Path(__file__).with_name("pm035-playwright-metadata-preflight.py")
TAG = "/v2/playwright/manifests/v" + VERSION + "-noble"
PREFIX = "/v2/playwright/manifests/"
RELEASE = "/repos/microsoft/playwright/releases/tags/v" + VERSION
INDEX_TYPES = ("application/vnd.oci.image.index.v1+json",
               "application/vnd.docker.distribution.manifest.list.v2+json")
MANIFEST_TYPES = ("application/vnd.oci.image.manifest.v1+json",
                  "application/vnd.docker.distribution.manifest.v2+json")
JSON_TYPES = ("application/json", "application/vnd.github+json")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def gate():
    raw = GATE_FILE.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == GATE_SHA256, "offline gate changed")
    module = types.ModuleType("pm035_pinned_gate")
    module.__file__ = str(GATE_FILE)
    exec(compile(raw, str(GATE_FILE), "exec"), module.__dict__)
    require(module.VERSION == VERSION and module.MAX_BYTES == MAX_BYTES, "gate contract changed")
    return module


def route(host, path, kinds):
    """Allow only exact reviewed metadata GET routes; no arbitrary URLs."""
    return ((host == "mcr.microsoft.com" and
             ((path == TAG and kinds == INDEX_TYPES) or
              (re.fullmatch(re.escape(PREFIX) + r"sha256:[a-f0-9]{64}", path)
               and kinds == MANIFEST_TYPES))) or
            (host == "registry.npmjs.org" and
             path in ("/playwright/" + VERSION, "/playwright-core/" + VERSION)
             and kinds == JSON_TYPES) or
            (host == "api.github.com" and path == RELEASE and kinds == JSON_TYPES))


def header(response, name):
    values = [v for k, v in response.getheaders() if k.lower() == name.lower()]
    require(len(values) <= 1, "duplicate response header")
    return values[0] if values else None


def read_response(response, kinds, docker=False):
    require(response.status == 200, "non-200 response")
    media = header(response, "Content-Type")
    require(media and media.split(";", 1)[0].strip().lower() in kinds,
            "unexpected content type")
    require(header(response, "Content-Encoding") in (None, "identity"),
            "encoded response not allowed")
    length = header(response, "Content-Length")
    transfer = header(response, "Transfer-Encoding")
    require(transfer in (None, "chunked") and not (transfer and length),
            "ambiguous transfer framing")
    if length is not None:
        require(re.fullmatch(r"[0-9]{1,10}", length) and 0 < int(length) <= MAX_BYTES,
                "response size limit")
        raw = response.read(int(length))
        require(len(raw) == int(length), "truncated response")
    else:
        raw = response.read(MAX_BYTES)
        # When framing is not known in advance, reject at the boundary without
        # reading an extra byte or assuming the response is complete.
        require(0 < len(raw) < MAX_BYTES, "response size limit")
    digest = header(response, "Docker-Content-Digest") if docker else None
    if docker:
        require(digest == "sha256:" + hashlib.sha256(raw).hexdigest(),
                "registry content digest mismatch")
    return raw, digest


class DirectTransport:
    def __init__(self):
        # Do not accept env-based CA overrides or TLS key logging.
        require(not any(os.environ.get(k) for k in ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE")),
                "TLS environment override")
        self.context = ssl.create_default_context()
        self.start = time.monotonic()
        self.attempts = 0

    def get(self, host, path, kinds):
        require(route(host, path, kinds), "route not allowed")
        remaining = TOTAL_SECONDS - (time.monotonic() - self.start)
        require(self.attempts < MAX_REQUESTS and remaining > 0, "request budget")
        self.attempts += 1
        connection = http.client.HTTPSConnection(host, 443,
                       timeout=min(REQUEST_SECONDS, remaining), context=self.context)
        try:
            # HTTPSConnection is direct; no proxy lookup, redirect handling,
            # automatic retries, cookies, credentials or authorization.
            connection.request("GET", path, headers={"Accept": ", ".join(kinds),
                "Accept-Encoding": "identity", "User-Agent": "Skogssikt-PM035-metadata/1",
                "Connection": "close"})
            response = connection.getresponse()
            return read_response(response, kinds, host == "mcr.microsoft.com")
        finally:
            connection.close()


def write_new(directory, name, data):
    with (directory / name).open("xb") as file:
        file.write(data)


def collect(directory, get, module):
    """Five exact resources only. Stop on first failure, never retry."""
    raw, observed = get("mcr.microsoft.com", TAG, INDEX_TYPES)
    require(observed == module.digest(raw), "index digest mismatch")
    write_new(directory, "index.json", raw)
    write_new(directory, "tag-receipt.json", json.dumps({
        "tag": "mcr.microsoft.com/playwright:v" + VERSION + "-noble",
        "observed_content_digest": observed}, sort_keys=True).encode())
    _, index = module.read_json(directory, "index.json")
    require(type(index.get("schemaVersion")) is int and index["schemaVersion"] == 2
            and index.get("mediaType") in INDEX_TYPES, "index type")
    items = index.get("manifests")
    require(isinstance(items, list) and 0 < len(items) <= 100, "manifest list")
    matches = []
    for item in items:
        require(isinstance(item, dict), "manifest item")
        platform = item.get("platform")
        if isinstance(platform, dict) and (platform.get("os"), platform.get("architecture")) == ("linux", "amd64"):
            require(platform.get("variant") in (None, ""), "amd64 variant")
            matches.append(item)
    require(len(matches) == 1, "amd64 descriptor not unique")
    digest, size = module.descriptor(matches[0], set(MANIFEST_TYPES))
    require(size <= MAX_BYTES, "manifest size exceeds budget")
    raw, observed = get("mcr.microsoft.com", PREFIX + digest, MANIFEST_TYPES)
    require(observed == digest == module.digest(raw) and len(raw) == size, "manifest identity")
    write_new(directory, "manifest.json", raw)
    _, manifest = module.read_json(directory, "manifest.json")
    require(type(manifest.get("schemaVersion")) is int and manifest["schemaVersion"] == 2
            and manifest.get("mediaType") == matches[0]["mediaType"], "manifest type")
    module.descriptor(manifest.get("config"), module.CONFIG_TYPES)
    layers = manifest.get("layers")
    require(isinstance(layers, list) and 0 < len(layers) <= 100, "layer descriptors")
    for item in layers:
        module.descriptor(item, module.LAYER_TYPES)
    for name in ("playwright", "playwright-core"):
        raw, _ = get("registry.npmjs.org", "/" + name + "/" + VERSION, JSON_TYPES)
        write_new(directory, name + ".json", raw)
        _, package = module.read_json(directory, name + ".json")
        checked = module.package(package, name)
        if name == "playwright":
            require(checked["dependencies"].get("playwright-core") == VERSION,
                    "core dependency mismatch")
    raw, _ = get("api.github.com", RELEASE, JSON_TYPES)
    write_new(directory, "release.json", raw)
    return module.evaluate(directory)


def worker(directory, sender):
    transport = None
    try:
        module = gate()
        transport = DirectTransport()
        result = collect(directory, transport.get, module)
        sender.send({"decision": result["decision"], "attempts": transport.attempts,
                     "index_digest": result["index_digest"],
                     "manifest_digest": result["manifest_digest"],
                     "release_tag": result["release_tag"],
                     "source_authenticity_verified": False, "signature_verified": False,
                     "support_status_verified": False, "package_bytes_verified": False,
                     "acquisition_authorized": False, "browser_authorized": False})
    except Exception as error:
        # Never output the remote body, local path, credentials or exception detail.
        sender.send({"decision": "HOLD", "attempts": transport.attempts if transport else 0,
                     "failure_type": type(error).__name__, "acquisition_authorized": False,
                     "browser_authorized": False})
    finally:
        sender.close()


def hold(reason):
    return {"decision": "HOLD", "reason": reason, "acquisition_authorized": False,
            "browser_authorized": False}


def supervise(directory, target=worker, seconds=TOTAL_SECONDS):
    context = mp.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=target, args=(directory, sender), daemon=True)
    deadline = time.monotonic() + seconds
    try:
        process.start()
        sender.close()
        if not receiver.poll(max(0, deadline - time.monotonic())):
            return hold("deadline_or_no_result")
        try:
            result = receiver.recv()
        except EOFError:
            return hold("worker_no_result")
        process.join(max(0, deadline - time.monotonic()))
        if process.is_alive() or time.monotonic() >= deadline or process.exitcode != 0:
            return hold("worker_or_deadline")
        return result
    finally:
        sender.close()
        receiver.close()
        if process.pid is not None and process.is_alive():
            process.terminate()
            process.join(1)
            if process.is_alive():
                process.kill()
                process.join(1)


def prepare(directory, approval):
    require(approval == APPROVAL, "explicit reviewed scope required")
    require(directory.is_absolute() and directory.parent.is_dir(), "absolute existing parent required")
    gate()
    # Existing or pre-created destinations (including links) consume the one-shot name.
    directory.mkdir(mode=0o700, exist_ok=False)
    write_new(directory, "attempt-started.json", json.dumps({
        "scope": APPROVAL, "max_gets": MAX_REQUESTS, "max_bytes_each": MAX_BYTES,
        "outer_deadline_seconds": TOTAL_SECONDS}).encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-output", type=Path, required=True)
    parser.add_argument("--reviewed-scope", required=True)
    args = parser.parse_args()
    try:
        prepare(args.private_output, args.reviewed_scope)
        result = supervise(args.private_output)
        write_new(args.private_output, "summary.json", json.dumps(result, indent=2, sort_keys=True).encode())
    except (OSError, ValueError, RuntimeError) as error:
        result = hold(type(error).__name__)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["decision"] == "CONSISTENT_METADATA_ONLY" else 2


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
