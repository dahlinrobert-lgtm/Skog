"""One fixed synthetic advisory text view; no transport, registry or authority.

The caller supplies separately retained source pins and material. Matching a
pin is byte integrity, not proof of Git commit membership or source custody.
Slot labels and returned metadata/challenge are not actor authentication.
"""
from dataclasses import dataclass
import hashlib
import json

from project_manager_ai_message_mock_adapter import (
    Budget, FIXTURE_REVISION, FixturePin, WORK_ID, rehearse,
)
from project_manager_ai_message_reader import git_blob_sha
from project_manager_ai_message_validation import _parse, _unique_pairs


@dataclass(frozen=True)
class SourcePin:
    revision: str
    blob_sha: str
    sha256: str
    byte_count: int


# Exactly the already public, reviewed synthetic JSON; no arbitrary source or
# new registry. Real Git revision is separate from the mock revision.
SOURCE = SourcePin(
    "0c682bea99c2a9d4cf10a748e74ab09e4d12e086",
    "e4919dbdce4c31448e1b814d9c8b364897dcb55d",
    "9f8d2351247b690e43f7b1114b05bc9bd958d5a976da7e1f533cffca227eb37a",
    287,
)
MESSAGE_ID = "mock-shared-read-001"
DISPLAY_ID = "mock-shared-view-001"
MAX_RECEIPT_BYTES = 2048
SLOTS = ("main_ai", "reserve_ai")  # caller labels only
_FIELDS = frozenset(("status", "work_id", "message_id", "display_id",
                     "challenge", "reception_mode"))


@dataclass(frozen=True)
class Display:
    reason: str
    content: str | None = None
    challenge: str | None = None
    source_bytes_checked: bool = False
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False


@dataclass(frozen=True)
class Observation:
    slot: str
    classification: str
    reason: str


@dataclass(frozen=True)
class Review:
    reason: str
    source_bytes_checked: bool = False
    display_matches: bool = False
    observations: tuple = ()
    # Unique, matching self-reported metadata only in this invocation.
    matched_slots: tuple = ()
    status: str = "HOLD"
    model_bytes_verified: bool = False
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False


def prepare(raw, observed_source, approved_source):
    """Render only after exact independent pin checks; no fetch or persistence."""
    if (type(observed_source) is not SourcePin or type(approved_source) is not SourcePin
            or observed_source != SOURCE or approved_source != SOURCE):
        return Display("source_pin_unknown_or_mismatch")
    if type(raw) is not bytes or len(raw) != SOURCE.byte_count:
        return Display("source_byte_count_or_type")
    if (hashlib.sha256(raw).hexdigest() != SOURCE.sha256
            or git_blob_sha(raw) != SOURCE.blob_sha):
        return Display("source_integrity")
    pin = FixturePin(MESSAGE_ID, SOURCE.sha256, SOURCE.byte_count, "main_ai")
    validation = rehearse((pin,), (pin,), FIXTURE_REVISION, FIXTURE_REVISION,
                           Budget(1, SOURCE.byte_count), lambda _: raw)
    if (not validation.complete or validation.history != (pin,)
            or validation.execution_allowed is not False
            or len(validation.observations) != 1
            or not validation.observations[0].byte_verified):
        return Display("source_contract", source_bytes_checked=True)
    # Exact already-pinned synthetic body, not an arbitrary template input.
    msg = _parse(raw)
    challenge = hashlib.sha256(b"skogssikt:text-view:v1\0" + raw).hexdigest()[:12].upper()
    content = (
        "SKOGSSIKT SYNTHETIC TEXT VIEW v1\n"
        f"work_id: {msg['work_id']}\n"
        f"message_id: {msg['message_id']}\n"
        f"display_id: {DISPLAY_ID}\n"
        f"body: {msg['body']}\n"
        f"challenge: {challenge}\n"
        "classification: text-only; no authority\n"
    )
    return Display("synthetic_display_only", content, challenge, True)


def _classify(raw, challenge):
    if raw is None:
        return "UNKNOWN", "receipt_missing"
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_RECEIPT_BYTES:
        return "REJECT", "receipt_type_or_size"
    try:
        msg = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    except (ValueError, UnicodeError, RecursionError):
        return "REJECT", "receipt_json"
    if type(msg) is not dict or set(msg) != _FIELDS or any(type(v) is not str for v in msg.values()):
        # No digest, byte count, actor authority, free body or arbitrary fields.
        return "REJECT", "receipt_fields"
    if msg["status"] != "UTKAST":
        return "REJECT", "receipt_status"
    if msg["reception_mode"] not in ("text_only_or_summary", "unknown"):
        return "REJECT", "receipt_mode"
    expected = {"work_id": WORK_ID, "message_id": MESSAGE_ID,
                "display_id": DISPLAY_ID, "challenge": challenge}
    if any(msg[k] not in (v, "unknown") for k, v in expected.items()):
        return "REJECT", "metadata_mismatch"
    if msg["reception_mode"] == "unknown" or any(msg[k] == "unknown" for k in expected):
        return "UNKNOWN", "metadata_unknown"
    return "TEXT_MATCH_ONLY", "self_reported_metadata_match"


def review(raw, observed_source, approved_source, presented, submissions):
    """Review up to four supplied receipt observations, no provider calls.

    Presented is the controlled candidate text, NOT proof of what a model saw.
    Each submission is (caller_slot, receipt JSON bytes or None). No retries;
    same-slot exact replay or differing receipt gets no additional match.
    No durable deduplication: new invocation starts empty.
    """
    display = prepare(raw, observed_source, approved_source)
    if display.content is None:
        return Review(display.reason, display.source_bytes_checked)
    if type(presented) is not str or presented != display.content:
        return Review("display_mismatch", True)
    if (type(submissions) is not tuple or not 1 <= len(submissions) <= 4
            or any(type(x) is not tuple or len(x) != 2 or type(x[0]) is not str
                   or x[0] not in SLOTS for x in submissions)):
        return Review("receipt_scope_invalid", True, True)
    seen, observations, matched = {}, [], []
    for slot, receipt in submissions:
        if slot in seen:
            previous = seen[slot]
            exact = (type(receipt) is bytes and type(previous) is bytes
                     and len(receipt) <= MAX_RECEIPT_BYTES and receipt == previous)
            observations.append(Observation(slot, "REPLAY" if exact else "CONFLICT",
                                            "slot_already_observed"))
            if not exact and slot in matched:
                matched.remove(slot)
            continue
        # Do not keep arbitrarily large or non-byte objects in the history.
        seen[slot] = receipt if type(receipt) is bytes and len(receipt) <= MAX_RECEIPT_BYTES else None
        status, reason = _classify(receipt, display.challenge)
        observations.append(Observation(slot, status, reason))
        if status == "TEXT_MATCH_ONLY":
            matched.append(slot)
    return Review("advisory_text_observations_only", True, True,
                  tuple(observations), tuple(matched))
