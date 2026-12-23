"""Offline projection of the two public Q-pilot Markdown header shapes.

This is not a general Markdown parser, identity proof, approval or JSON-wire
converter. Only the exact header is interpreted. The remaining bytes stay
opaque evidence. Claimed metadata never enters the authorization context.
"""
from dataclasses import dataclass
import hashlib
import re
from typing import Callable, Optional

from project_manager_ai_message_reader import (
    ReadPin, TransportObject, git_blob_sha, read_once,
)
from project_manager_ai_message_validation import Context, MAX_BYTES, Pin

_ID = r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}"
_SHA1 = r"[0-9a-f]{40}"
_SHA256 = r"[0-9a-f]{64}"
_HEADER = re.compile(
    r"# Meddelande från ChatGPT till Mistral\n\n"
    r"- Arbets-ID: `(?P<work>" + _ID + r")`\n"
    r"- Meddelande-ID: `(?P<message>" + _ID + r")`\n"
    r"(?:- in_reply_to: `(?P<parent>" + _ID + r")`\n"
    r"- Föräldrarevision: `(?P<parent_commit>" + _SHA1 + r")`\n"
    r"- Föräldrameddelandets SHA-256: `(?P<parent_digest>" + _SHA256 + r")`\n)?"
    r"- Avsändarroll: `main_ai`\n"
    r"- Mottagarroll: `reserve_ai`\n"
    r"- Typ: Teknisk beslutsfråga\n"
    r"- Status: UTKAST\n\n"
)


@dataclass(frozen=True)
class ClaimedMetadata:
    pin: Pin
    claimed_sender_role: str
    claimed_recipient_role: str
    kind: str
    declared_status: str
    claimed_parent: Optional[Pin]
    project_revision: Optional[str] = None
    identity_verified: bool = False
    parent_verified: bool = False


@dataclass(frozen=True)
class Projection:
    status: str
    reason: str
    integrity_checked: bool = False
    metadata: Optional[ClaimedMetadata] = None
    execution_allowed: bool = False


def _metadata(raw: bytes, request: ReadPin) -> Projection:
    """Recheck captured immutable bytes; return no free-form header or body."""
    if (type(raw) is not bytes or len(raw) != request.byte_count
            or len(raw) > MAX_BYTES or hashlib.sha256(raw).hexdigest() != request.message.digest
            or git_blob_sha(raw) != request.blob_sha):
        return Projection("REJECT", "captured_integrity")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeError:
        return Projection("REJECT", "encoding", True)
    if "\r" in text or "\0" in text or not text.endswith("\n"):
        return Projection("HOLD", "unsupported_format", True)
    match = _HEADER.match(text)
    if not match or not text[match.end():].strip():
        return Projection("HOLD", "unsupported_header", True)
    values = match.groupdict()
    if (values["work"], values["message"]) != (request.message.work_id, request.message.message_id):
        return Projection("REJECT", "header_pin_mismatch", True)
    parent = None
    if values["parent"] is not None:
        if values["parent"] == request.message.message_id:
            return Projection("REJECT", "self_parent", True)
        parent = Pin(values["work"], values["parent"], values["parent_commit"], values["parent_digest"])
    metadata = ClaimedMetadata(request.message, "main_ai", "reserve_ai",
                               "technical_question", "UTKAST", parent)
    return Projection("HOLD", "metadata_only_identity_unknown", True, metadata)


def read_markdown_once(request: ReadPin, approved: Optional[ReadPin],
                       fetch: Callable[[ReadPin], TransportObject]) -> Projection:
    """Reuse exact approval and one-shot integrity checks; never read the parent."""
    if type(request) is not ReadPin or type(request.wire_format) is not str or request.wire_format != "markdown-evidence":
        return Projection("REJECT", "markdown_required")
    captured = []

    def capture(pin):
        obj = fetch(pin)
        if type(obj) is TransportObject:
            captured.append(obj.raw)
        return obj

    result = read_once(request, approved, Context(None, None, None, None), capture)
    if result.execution_allowed is not False:
        return Projection("HOLD", "reader_execution_violation")
    if (result.status, result.reason, result.integrity_checked) != ("HOLD", "markdown_evidence_only", True):
        return Projection(result.status if result.status in ("HOLD", "REJECT") else "HOLD",
                          result.reason if result.status in ("HOLD", "REJECT") else "reader_unexpected",
                          result.integrity_checked)
    if len(captured) != 1:
        return Projection("HOLD", "capture_missing")
    return _metadata(captured[0], request)
