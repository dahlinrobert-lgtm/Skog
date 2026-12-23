"""Offline one-shot read seam. No live GitHub client, discovery, or authority.

The caller supplies separately trusted, synthetic approval and context.
Transport metadata is compared, not authenticated: this seam cannot prove
commit membership or the real identity of an actor. A real bounded transport
must enforce response caps before allocating bytes and obtain independent pins.
"""
from dataclasses import dataclass
import hashlib
import re
from typing import Callable, Optional

from project_manager_ai_message_validation import Context, Decision, MAX_BYTES, Pin, assess

_REPO = "dahlinrobert-lgtm/skogssikt-ai-reviews"
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
_SHA1 = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class ReadPin:
    repository: str
    path: str
    message: Pin
    blob_sha: str
    byte_count: int
    wire_format: str


@dataclass(frozen=True)
class TransportObject:
    repository: str
    path: str
    commit: str
    blob_sha: str
    raw: bytes


@dataclass(frozen=True)
class ReadResult:
    status: str
    reason: str
    integrity_checked: bool = False
    decision: Optional[Decision] = None
    execution_allowed: bool = False


def _matches(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def _valid(pin):
    if type(pin) is not ReadPin or type(pin.message) is not Pin:
        return False
    msg = pin.message
    if not (_matches(_ID, msg.work_id) and _matches(_ID, msg.message_id)
            and _matches(_SHA1, msg.publication_commit)
            and _matches(_SHA256, msg.digest) and _matches(_SHA1, pin.blob_sha)
            and type(pin.byte_count) is int and 0 < pin.byte_count <= MAX_BYTES
            and type(pin.repository) is str and pin.repository == _REPO
            and type(pin.path) is str and type(pin.wire_format) is str):
        return False
    suffix = {"json-v1": ".json", "markdown-evidence": ".UTKAST.md"}.get(pin.wire_format)
    return suffix is not None and pin.path == "communications/" + msg.message_id + suffix


def git_blob_sha(raw):
    """SHA-1 Git blob convention for this synthetic, SHA-256-bound transport."""
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def read_once(request: ReadPin, approved: Optional[ReadPin], context: Context,
              fetch: Callable[[ReadPin], TransportObject]) -> ReadResult:
    """Pass exactly one approved pin to an injected mock. Never retry or follow links."""
    if not _valid(request):
        return ReadResult("REJECT", "request_invalid")
    if approved is None:
        return ReadResult("HOLD", "approval_missing")
    if not _valid(approved) or request != approved:
        return ReadResult("HOLD", "approval_mismatch")
    try:
        obj = fetch(request)
    except Exception:
        # Never echo connector exception text, URLs, credentials or message bytes.
        return ReadResult("HOLD", "transport_unavailable")
    if type(obj) is not TransportObject or type(obj.raw) is not bytes:
        return ReadResult("HOLD", "transport_shape")
    if (type(obj.repository) is not str or type(obj.path) is not str
            or type(obj.commit) is not str or type(obj.blob_sha) is not str):
        return ReadResult("HOLD", "transport_metadata_unknown")
    if (obj.repository, obj.path, obj.commit, obj.blob_sha) != (
            request.repository, request.path, request.message.publication_commit,
            request.blob_sha):
        return ReadResult("REJECT", "transport_pin_mismatch")
    raw = obj.raw
    if len(raw) != request.byte_count or len(raw) > MAX_BYTES:
        return ReadResult("REJECT", "size_mismatch")
    if hashlib.sha256(raw).hexdigest() != request.message.digest or git_blob_sha(raw) != request.blob_sha:
        return ReadResult("REJECT", "byte_integrity")
    try:
        raw.decode("utf-8", errors="strict")
    except UnicodeError:
        return ReadResult("REJECT", "encoding", True)
    if request.wire_format == "markdown-evidence":
        # No conversion to JSON and no inferred role or authority from Markdown.
        return ReadResult("HOLD", "markdown_evidence_only", True)
    decision = assess(raw, request.message.digest, request.message.publication_commit, context)
    if decision.pin is not None and decision.pin != request.message:
        return ReadResult("REJECT", "message_pin_mismatch", True)
    # Defense in depth: no future validator response may promote this seam.
    if decision.execution_allowed is not False:
        return ReadResult("HOLD", "validator_execution_violation", True)
    return ReadResult(decision.status, "validator:" + decision.reason, True, decision)
