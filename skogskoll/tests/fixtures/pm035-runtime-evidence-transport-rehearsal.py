"""B2b.2a inert plaintext response and resource-accounting rehearsal.

Supplied synthetic bytes and timestamps only; no socket, DNS, HTTP client, trust
store, environment, subprocess, actual clock, filesystem or provider access.
No receipt can authorize a run. Wire limits/real EOF/TLS are NOT demonstrated.
"""
import hashlib
import re
import types

DISCOVERY_PIN = "1dc1627863af95945d2401ef0df89c16181dccba35b132ed189b07a3dc240e14"
MAX_PLAN = 16 * 1024
MAX_HEADER = 16 * 1024  # inclusive status line and final CRLFCRLF
MAX_BODY = 256 * 1024
MAX_PLAINTEXT = 4 * MAX_HEADER + 2 * MAX_BODY
MAX_CHUNK = 4096
MAX_CHUNKS = 1024  # synthetic event count budget, not packet count
TOTAL_MS = 30_000
SLOT_MS = 7_500
SYNTHETIC_SCHEMA = "pm035-b2b2a-synthetic-plan-v1"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_discovery(source):
    require(type(source) is bytes and sha(source) == DISCOVERY_PIN, "discovery source pin")
    module = types.ModuleType("pm035_pinned_discovery")
    exec(compile(source, "pm035-pinned-discovery.py", "exec"), module.__dict__)
    require(module.MAX_BODY == MAX_BODY and module.MAX_HEADERS == MAX_HEADER,
            "discovery limit mismatch")
    return module


def bind(discovery, ledger, ledger_pin, packet, packet_size, packet_pin):
    """Synthetic envelope, not the actual saved private plan's schema."""
    require(type(packet) is bytes and type(packet_size) is int
            and 0 < packet_size == len(packet) <= MAX_PLAN
            and type(packet_pin) is str and re.fullmatch(r"[a-f0-9]{64}", packet_pin)
            and sha(packet) == packet_pin, "packet byte pin")
    roster = discovery.plan(ledger, ledger_pin)
    plan = discovery.json_object(packet, MAX_PLAN)
    required = {"schema", "ledger_sha256", "slots", "decision", "execution_authorized"}
    require(set(plan) == required and plan["schema"] == SYNTHETIC_SCHEMA
            and plan["ledger_sha256"] == ledger_pin and plan["decision"] == "HOLD"
            and plan["execution_authorized"] is False and plan["slots"] == roster,
            "synthetic plan roster/state")
    return roster


def strict_header(raw, discovery, method):
    """Only exactly framed HTTP/1.1 positive final status; no interim/fallback."""
    require(type(raw) is bytes and len(raw) <= MAX_HEADER and raw.endswith(b"\r\n\r\n"),
            "plaintext header limit/framing")
    lines = raw[:-4].split(b"\r\n")
    require(re.fullmatch(rb"HTTP/1\.1 200 [ -~]{0,80}", lines[0]) is not None
            and 1 <= len(lines) - 1 <= 64, "status or header count")
    pairs = []
    for line in lines[1:]:
        match = re.fullmatch(rb"([A-Za-z0-9-]{1,64}): ([ -~]{0,4096})", line)
        require(match is not None, "strict header line")
        pairs.append([match[1].decode("ascii"), match[2].decode("ascii")])
    h = discovery.headers(pairs)
    require(not set(h) & {"www-authenticate", "proxy-authenticate", "set-cookie",
                          "upgrade", "trailer", "refresh"}, "authentication/upgrade/alternate route")
    require(h.get("connection", "close").lower() == "close", "connection reuse")
    if method == "GET":
        require(h.get("content-type") == discovery.INDEX, "GET media")
        body_len = discovery.length(h, MAX_BODY)
    else:
        require(method == "HEAD" and h.get("content-type") in {
            "application/gzip", "application/x-gzip", "application/octet-stream"}, "HEAD media")
        discovery.length(h, discovery.MAX_ARCHIVE_HINT)
        body_len = 0  # HEAD hint cannot be used as receive size
    return pairs, h, body_len


def milliseconds(value):
    return type(value) is int and 0 <= value <= TOTAL_MS


def receive(discovery, request, row, prior_end, total):
    """One already-supplied response; supplied EOF and clock are not attestation."""
    require(type(row) is dict and set(row) == {"request", "start_ms", "eof_ms", "chunks"}
            and row["request"] == request, "exact ordered slot")
    start, end = row["start_ms"], row["eof_ms"]
    require(milliseconds(start) and milliseconds(end)
            and prior_end <= start <= end and end - start <= SLOT_MS,
            "synthetic time boundary")
    chunks = row["chunks"]
    require(type(chunks) is list and 0 < len(chunks) <= MAX_CHUNKS, "chunk count")
    header, body = bytearray(), bytearray()
    headers = None
    body_len = None
    current = start
    for event in chunks:
        require(type(event) is tuple and len(event) == 2, "chunk event")
        when, chunk = event
        require(milliseconds(when) and current <= when <= end, "chunk time boundary")
        require(type(chunk) is bytes and 0 < len(chunk) <= MAX_CHUNK, "chunk size")
        current = when
        total += len(chunk)
        require(total <= MAX_PLAINTEXT, "aggregate plaintext limit")
        if headers is None:
            # At most MAX_CHUNK extra transient bytes before locating delimiter;
            # only accepted header bytes count as header; reject overflow immediately.
            header.extend(chunk)
            position = header.find(b"\r\n\r\n")
            if position < 0:
                require(len(header) < MAX_HEADER, "unterminated or oversized header")
                continue
            boundary = position + 4
            require(boundary <= MAX_HEADER, "oversized header")
            headers, normalized, body_len = strict_header(bytes(header[:boundary]), discovery, request["method"])
            chunk = bytes(header[boundary:])
            header.clear()
        require(len(body) + len(chunk) <= body_len, "surplus response bytes")
        body.extend(chunk)
    require(headers is not None and len(body) == body_len, "incomplete body or header at synthetic EOF")
    raw = bytes(body)
    # Reject semantic failure in this slot before inspecting later transcripts.
    if request["method"] == "GET":
        discovery.referrers(raw, normalized)
    else:
        require(raw == b"", "HEAD body")
    return {"request": request, "status": 200, "headers": headers, "body": raw}, end, total


def rehearse(source, ledger, ledger_pin, packet, packet_size, packet_pin, rows):
    discovery = load_discovery(source)
    roster = bind(discovery, ledger, ledger_pin, packet, packet_size, packet_pin)
    require(type(rows) is list and len(rows) == len(roster), "complete four-slot transcript")
    previous, total = 0, 0
    observations = []
    for req, row in zip(roster, rows):
        obs, previous, total = receive(discovery, req, row, previous, total)
        observations.append(obs)
    reviewed = discovery.sanitized(discovery.review(ledger, ledger_pin, observations))
    return {**reviewed, "synthetic_transcript_consistent": True, "synthetic_slots": len(observations),
            "plaintext_limit_rehearsed": True, "actual_wire_bytes": None,
            "actual_elapsed_ms": None, "real_transport_qualified": False,
            "execution_authorized": False, "actual_provider_requests": 0}
