"""Supervised synthetic MemoryBIO HTTP metadata + original fixture, no sockets.

Only fixed .invalid routes, fixed fixture files in an owned disposable directory,
and a fixed child program. Even a successful rehearsal remains HOLD.
"""
import base64
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import tempfile
import time

from scripts import diary_aiv_https_custody_rehearsal as tls
from scripts import diary_aiv_metadata_transport_rehearsal as pipe
from scripts import source_acquisition_metadata_mappers as m
from scripts import source_acquisition_transport_rehearsal as prior
from scripts import source_acquisition_policy_rehearsal as core

ORIGINAL = base64.b64decode(
    "UEsDBBQAAAAAAAAAIVxGYY2eGAAAABgAAAALAAAAZml4dHVyZS50eHRTeW50aGV0aWMgb3JpZ2luYWwgb25seQpQSwECFAMUAAAAAAAAACFcRmGNnhgAAAAYAAAACwAAAAAAAAAAAAAAgAEAAAAAZml4dHVyZS50eHRQSwUGAAAAAAEAAQA5AAAAQQAAAAAA")
PIN = "636eb0a4500eae642ac2e51f7dcf21cc5a600103cde2d3f351a66551fc01080a"
SIZE = 144
TARGET = "https://github-objects.invalid/fixture/object.zip"
HOSTS = ("github-api.invalid", "github-objects.invalid", "stac-api.invalid", "stac-assets.invalid")
SCENARIOS = frozenset({"ok", "wrong_trust", "wrong_host", "redirect", "cookie",
                       "bad_schema", "short", "extra", "abrupt", "bad_digest",
                       "wrong_target", "forward_auth", "stall", "oversize"})
_CHILD = """
import sys
sys.path.insert(0, sys.argv[1])
from scripts.source_acquisition_https_rehearsal import _worker
_worker(sys.argv[2], int(sys.argv[3]), sys.argv[4])
"""


@dataclass(frozen=True)
class Result:
    decision: str
    classification: str
    reason: str
    attempts: int
    header_bytes: int
    body_bytes: int
    reaped_workers: int
    synthetic_bytes_verified: int = 0
    synthetic_cleanup_verified: bool = False
    live_acquisition_allowed: bool = False
    custody_verified: bool = False
    authenticated_provenance: bool = False
    publication_allowed: bool = False


def _fixture(profile):
    # Reuse normalized metadata fixtures, but bind this distinct explicit ZIP pin.
    if profile == "github":
        p, docs = prior.github()
        for obj in (docs[1]["artifacts"][0], docs[2]):
            obj.update(size_in_bytes=SIZE, digest="sha256:" + PIN)
        routes = m.github_routes(p)
    else:
        p, docs = prior.stac()
        for obj in (docs[0]["items"][0], docs[1], docs[2]["items"][0]):
            obj["assets"][0].update(file_size=SIZE, checksum="1220" + PIN)
        p = replace(p, inventory_sha256=hashlib.sha256(prior.encode(docs[0])).hexdigest())
        routes = m.stac_routes(p)
    frames = tuple(m.Frame(u, "GET", 200, (("content-type", "application/json"),
                        ("content-length", str(len(prior.encode(d))))),
                        (prior.encode(d),), True, 0) for u, d in zip(routes, docs))
    policy, obs = _evidence(profile, p, frames)
    core._pin(policy, obs)
    return p, docs, routes, policy, obs


def _evidence(profile, p, frames):
    return (m._github_evidence if profile == "github" else m._stac_evidence)(p, frames)


def _expected(profile, phase, routes, policy):
    if phase < len(routes):
        return routes[phase], "metadata"
    if phase == len(routes):
        return policy.source_url, "redirect" if profile == "github" else "original"
    if profile == "github" and phase == len(routes) + 1:
        return TARGET, "original"
    raise pipe.Hold("phase")


def _response(kind, status, pairs, policy, rec):
    headers = core._headers(pairs)
    if kind == "metadata":
        m._need(status == 200, "metadata_status")
        return m._metadata_length(pairs)
    if kind == "redirect":
        core._need(core._redirect_location(policy, status, headers) == TARGET, "target_pin")
        return 0
    return core._response_length(policy, rec, status, headers)


def _request(url, kind, scenario):
    p = core._url(url)
    auth = kind == "redirect" or scenario == "forward_auth"
    path = p.path + ("?" + p.query if p.query else "")
    marker = "Authorization: Synthetic fixture-only\r\n" if auth else ""
    return (f"GET {path} HTTP/1.1\r\nHost: {p.hostname}\r\n"
            f"Accept-Encoding: identity\r\nConnection: close\r\n{marker}\r\n").encode("ascii")


def _worker(profile, phase, scenario):
    # No arbitrary request/body/header/command input. Trusted fixture root only.
    if profile not in ("github", "stac") or scenario not in SCENARIOS:
        raise pipe.Hold("scope")
    _, docs, routes, policy, obs = _fixture(profile)
    url, kind = _expected(profile, phase, routes, policy)
    host = core._url(url).hostname
    pipe._need(host in HOSTS, "fixture_host")
    alternate = next(h for h in HOSTS if h != host)
    peer = alternate if scenario == "wrong_host" else host
    trust = alternate if scenario in ("wrong_host", "wrong_trust") else host
    certdir = Path.cwd() / "certs"
    cc, sc = tls._contexts(certdir / (peer + ".crt"), certdir / (peer + ".key"),
                          certdir / (trust + ".crt"))
    if scenario == "stall":
        time.sleep(10)
    body = prior.encode(docs[phase]) if kind == "metadata" else (b"" if kind == "redirect" else ORIGINAL)
    if scenario == "bad_schema":
        body = b"{}"
    if scenario == "bad_digest":
        body = b"X" + body[1:]
    status = 302 if kind == "redirect" or scenario == "redirect" else 200
    pairs = [("content-length", str(len(body)))]
    if status == 302:
        pairs.append(("location", "https://foreign.invalid/object" if scenario == "wrong_target" else TARGET))
    else:
        pairs.append(("content-type", "application/json" if kind == "metadata" else "application/zip"))
    if scenario == "cookie":
        pairs.append(("set-cookie", "synthetic-only"))
    if scenario == "oversize":
        pairs[0] = ("content-length", str(tls.PER_RESPONSE + 1))
    wire = ("HTTP/1.1 " + ("302 Found" if status == 302 else "200 OK") + "\r\n"
            + "".join(f"{k}: {v}\r\n" for k, v in pairs) + "Connection: close\r\n\r\n").encode()
    if scenario == "short":
        body = body[:-1]
    if scenario == "extra":
        body += b"x"
    actual = None
    def parse(raw):
        nonlocal actual
        line, headers = tls._header_fields(raw)
        statuses = {"HTTP/1.1 200 OK": 200, "HTTP/1.1 302 Found": 302}
        tls._need(line in statuses, "http_status")
        actual = statuses[line], headers
        return _response(kind, *actual, policy, obs.exact)
    body, received = tls._exchange_request(cc, sc, tls.Fixture(wire + body, scenario != "abrupt"),
                    _request(url, kind, scenario), time.monotonic() + 60,
                    hostname=host, parse_header=parse)
    # From the server's actually decrypted, exact-bound request, not supplied flags.
    names = {line.split(b":", 1)[0].lower() for line in received.split(b"\r\n")[1:] if b":" in line}
    header = prior.encode(dict(url=url, status=actual[0], headers=actual[1],
                              auth=b"authorization" in names, cookie=b"cookie" in names)) + b"\n"
    for data in (header, body):
        view = memoryview(data)
        while view:
            view = view[os.write(1, view):]


def run(root, grant, profile, scenarios, *, session_seconds=60):
    """Fixed fixture cert/key files in root/certs; no real CA or source allowed."""
    counts = [0, 0, 0, 0]
    def outcome(reason, passed=False):
        return Result("HOLD", "synthetic_bytes_consistent" if passed else "unverified",
                      reason, *counts, SIZE if passed else 0, passed)
    if (os.name != "posix" or not isinstance(root, Path) or not root.is_absolute()
            or root.is_symlink() or type(grant) is not str
            or re.fullmatch(r"[a-z0-9_-]{1,39}", grant) is None
            or type(profile) is not str or profile not in ("github", "stac")
            or type(scenarios) is not tuple or len(scenarios) != (6 if profile == "github" else 4)
            or any(type(s) is not str or s not in SCENARIOS for s in scenarios)
            or type(session_seconds) not in (int, float) or not 0 < session_seconds <= 60):
        return outcome("invalid_envelope")
    end = time.monotonic() + session_seconds
    lease = None
    try:
        lease = pipe._lease(root, "tls-" + grant)
        p, _, routes, policy, obs = _fixture(profile)
        frames, values, hops = [], [], []
        for phase, scenario in enumerate(scenarios):
            url, kind = _expected(profile, phase, routes, policy)
            headers, status, auth, cookie = (), None, None, None
            started = time.monotonic()
            def parse(raw):
                nonlocal headers, status, auth, cookie
                obj = json.loads(raw.decode("ascii"), object_pairs_hook=m._pairs,
                                 parse_constant=m._constant)
                m._need(type(obj) is dict and set(obj) == {"url","status","headers","auth","cookie"}
                        and obj["url"] == url and type(obj["status"]) is int
                        and type(obj["auth"]) is bool and type(obj["cookie"]) is bool,
                        "worker_frame")
                m._need(type(obj["headers"]) is list and all(type(pair) is list and len(pair) == 2
                        for pair in obj["headers"]), "worker_headers")
                headers = tuple(tuple(pair) for pair in obj["headers"])
                status, auth, cookie = obj["status"], obj["auth"], obj["cookie"]
                m._need(auth == (kind == "redirect") and not cookie, "request_auth")
                return _response(kind, status, headers, policy, obs.exact)
            body = pipe._exchange_frame(root, [sys.executable, "-I", "-S", "-c", _CHILD,
                     str(Path(__file__).resolve().parents[1]), profile, str(phase), scenario],
                     parse, lambda data: data, end, counts)
            elapsed = int((time.monotonic() - started)*1000)
            if kind == "metadata":
                frame = m.Frame(url, "GET", status, headers, (body,), True, elapsed)
                value, = m._frames((frame,), (url,))
                prior._stage(profile, p, values, value)
                frames.append(frame)
                values.append(value)
                if len(frames) == len(routes):
                    policy_actual, obs_actual = _evidence(profile, p, tuple(frames))
                    m._need(policy_actual == policy and obs_actual == obs
                            and core.review_pin(policy_actual, obs_actual).classification ==
                                "synthetic_pin_consistent", "metadata_pin")
                    policy, obs = policy_actual, obs_actual
            else:
                hops.append(core.Hop(url, "GET", auth, cookie, status, headers, elapsed))
            pipe._deadline(end)
        review = core.review_transfer(policy, obs, core.Transfer(tuple(hops), (body,), True,
                                     0, obs.observed_at))
        m._need(review.classification == "synthetic_bytes_consistent"
                and review.bytes_verified == SIZE, review.reason)
        # Reuse create-only, exact readback custody seam. Disposable staging only,
        # no accepted directory or lasting raw payload; cleanup must finish.
        with tempfile.TemporaryDirectory(prefix="tls-stage-", dir=root) as directory:
            path = Path(directory) / "original.bin"
            tls._save_checked(path, body)
            tls._sync_dir(path.parent)
            m._need(hashlib.sha256(tls._readback(path, SIZE)).hexdigest() == PIN,
                    "custody_readback")
            pipe._deadline(end)
        pipe._deadline(end)
        return outcome("fixture_verified_and_cleaned", True)
    except (pipe.Hold, core._Reject, m._Reject) as exc:
        return outcome(str(exc))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError,
            RecursionError, ssl.SSLError, subprocess.SubprocessError):
        return outcome("local_or_malformed")
    finally:
        if lease is not None:
            os.close(lease)
