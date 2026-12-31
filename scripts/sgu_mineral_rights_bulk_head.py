"""MRR-003c: fixed one-HEAD candidate; explicit approval required."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import ssl
import sys
import types

HOST = "resource.sgu.se"
PATH = "/data/oppnadata/mineralrattigheter/mineralrattigheter.zip"
URL = "https://" + HOST + PATH
REQUEST = ("HEAD " + PATH + " HTTP/1.1\r\nHost: " + HOST +
           "\r\nAccept: application/zip, application/octet-stream\r\n"
           "Accept-Encoding: identity\r\nConnection: close\r\n"
           "User-Agent: Skogssikt-MRR-metadata/1\r\n\r\n").encode("ascii")
HEADER_CAP = 16384
PAIR_CAP = 64
SOCKET_TIMEOUT = 15
CONTRACT_SHA256 = "5b98d548a26112cdeefaea36b1d01e03cedbee43b99f36786215f921a7a4005c"
OWNER = "dahlinrobert-lgtm"
FIXED = {
    "MRRB_EVENT": "workflow_dispatch", "MRRB_REF": "refs/heads/main",
    "MRRB_REPO": OWNER + "/Skog", "MRRB_ACTOR": OWNER,
    "MRRB_TRIGGERING_ACTOR": OWNER, "MRRB_ATTEMPT": "1", "MRRB_CONFIRM": "true",
}


def approved(env):
    sha = env.get("MRRB_SHA", "")
    return (all(env.get(k) == v for k, v in FIXED.items())
            and bool(re.fullmatch(r"[a-f0-9]{40}", sha))
            and env.get("MRRB_APPROVED_SHA") == sha)


def load_contract(path):
    body = path.read_bytes()
    if hashlib.sha256(body).hexdigest() != CONTRACT_SHA256:
        raise ValueError("pin")
    module = types.ModuleType("pinned_mrr_bulk")
    exec(compile(body, "<pinned-mrr-bulk>", "exec"), module.__dict__)
    if module.URL != URL:
        raise ValueError("scope")
    return module


@contextlib.contextmanager
def open_tls():
    # Direct TLS, default system trust, hostname verification, no HTTP proxy.
    context = ssl.create_default_context()
    context.set_alpn_protocols(["http/1.1"])
    with socket.create_connection((HOST, 443), timeout=SOCKET_TIMEOUT) as raw:
        with context.wrap_socket(raw, server_hostname=HOST) as connection:
            connection.settimeout(SOCKET_TIMEOUT)
            yield connection


def read_headers(connection):
    # One application byte at a time: never call recv beyond header terminator.
    # TLS/OS may buffer more bytes; not proof of no upstream body or wire bytes.
    raw = bytearray()
    while len(raw) < HEADER_CAP:
        piece = connection.recv(1)
        if type(piece) is not bytes or len(piece) != 1:
            raise ValueError("incomplete")
        raw.extend(piece)
        if raw.endswith(b"\r\n\r\n"):
            break
    else:
        raise ValueError("header_cap")
    lines = bytes(raw[:-4]).decode("ascii").split("\r\n")
    match = re.fullmatch(r"HTTP/1\.[01] ([1-5][0-9]{2})(?: [ -~]*)?", lines[0])
    if not match or not 1 <= len(lines) - 1 <= PAIR_CAP:
        raise ValueError("header_shape")
    pairs = []
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        if not sep or not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name):
            raise ValueError("header_name")
        if any(not 32 <= ord(ch) <= 126 for ch in value):
            raise ValueError("header_value")
        pairs.append((name, value))
    return int(match.group(1)), pairs


def execute(env, loader, opener, emit):
    attempted = 0
    def hold(reason, **details):
        emit(dict(result="HOLD", reason=reason, attempted=attempted,
                  source_activation=False, download_authorized=False, **details))
        return 2
    if not approved(env):
        return hold("approval_gate")
    try:
        contract = loader()
    except Exception:
        return hold("contract_pin_gate")
    try:
        with opener() as connection:
            attempted = 1  # attempted send, not proof complete request reached server
            connection.sendall(REQUEST)
            status, pairs = read_headers(connection)
        if status != 200:
            return hold("http_status", http_status=status)
        result = contract.rehearse_head(dict(url=URL, method="HEAD", status=status,
            redirected=False, complete=True, body_read=0, headers=pairs))
        # Never emit upstream text or arbitrary keys, including raw validators.
        if (type(result) is not dict or set(result) != {
            "result", "reported_bytes", "etag_kind", "last_modified_present",
            "source_activation", "download_authorized"
        } or result["result"] != "SYNTHETIC_PASS"
                or type(result["reported_bytes"]) is not int
                or not 0 < result["reported_bytes"] <= 2**63 - 1
                or result["etag_kind"] not in ("absent", "weak", "strong")
                or type(result["last_modified_present"]) is not bool
                or result["source_activation"] is not False
                or result["download_authorized"] is not False):
            return hold("metadata_contract")
    except Exception:
        return hold("transport_or_header_gate")
    emit(dict(result="PASS", attempted=1, http_status=200,
              reported_bytes=result["reported_bytes"], etag_kind=result["etag_kind"],
              last_modified_present=result["last_modified_present"],
              application_body_read=0, source_activation=False, download_authorized=False))
    return 0


def main():
    return execute(os.environ, lambda: load_contract(
        Path(__file__).resolve().with_name("sgu_mineral_rights_bulk_metadata_contract.py")),
        open_tls, lambda row: print(json.dumps(row, sort_keys=True), flush=True))


if __name__ == "__main__":
    sys.exit(main())
