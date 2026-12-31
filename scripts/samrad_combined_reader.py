"""Staged combined-scope bounded reader seam; no HTTP client, token or live CLI.

The injected response opener is synthetic-only in this revision. A separate
immutable owner gate and reviewed transport/host must precede real data use.
"""
import base64
from dataclasses import dataclass

from .samrad_archive_receipt import decode, sha
from .samrad_compatibility_audit import MAX_BLOB, OID, git_blob_id
from .samrad_history_audit import validate_bundle_pin, BUNDLE_PIN_SHA256
from .samrad_dual_profile_audit import PINS_SHA256, COHORT_SHA256
from .samrad_planned_context import assess_context

MAX_OBJECTS = 50
MAX_RAW_BYTES = 27_221_950
MAX_HISTORY_BYTES = 4_410_986
MAX_ENVELOPE_BYTES = 2 * MAX_RAW_BYTES + 8192 * MAX_OBJECTS
HISTORY = "data/notification_history.json"
BUNDLE = "data/harvest_event_bundle.json"
CHUNK = 64 * 1024


def need(ok):
    if not ok:
        raise ValueError("combined_reader_hold")


@dataclass(frozen=True)
class Pin:
    path: str
    blob: str
    size: int
    sha256: str | None = None

    def entry(self):
        return {"path": self.path, "blob": self.blob, "bytes": self.size}


def exact_roster(pins_raw, cohort_raw, bundle_raw, context_raw):
    """No data I/O. Only exact previously nominated four metadata digests."""
    report = assess_context(pins_raw, cohort_raw, bundle_raw, context_raw)
    need(report["metadata_status"] == "PASS_CONTEXT_METADATA_ONLY"
         and report["proposed_objects"] == MAX_OBJECTS
         and report["proposed_raw_bytes"] == MAX_RAW_BYTES)
    pins, context = decode(pins_raw), decode(context_raw)
    bundle = validate_bundle_pin(bundle_raw, approved_bundle_sha256=BUNDLE_PIN_SHA256,
                                 pins_sha256=PINS_SHA256, cohort_sha256=COHORT_SHA256)
    entries = pins["archives"] + pins["legacy"] + [bundle] + context["planned"]
    roster = tuple(Pin(e["path"], e["blob"], e["bytes"],
                       context["retained_bundle_sha256"] if e["path"] == BUNDLE else None)
                   for e in entries)
    _validate(roster)
    return roster


def _validate(roster):
    need(type(roster) is tuple and len(roster) == MAX_OBJECTS
         and all(type(p) is Pin and isinstance(p.path, str)
                 and isinstance(p.blob, str) and OID.fullmatch(p.blob)
                 and type(p.size) is int and 0 < p.size <=
                 (MAX_HISTORY_BYTES if p.path == HISTORY else MAX_BLOB)
                 for p in roster))
    need(len({p.path for p in roster}) == len({p.blob for p in roster}) == MAX_OBJECTS
         and sum(p.size for p in roster) == MAX_RAW_BYTES
         and roster[-3].path == BUNDLE and roster[-2].path == "data/latest.json"
         and roster[-1].path == HISTORY and roster[-1].size == MAX_HISTORY_BYTES)


class _Reader:
    """Single ordered traversal; any failure poisons the instance permanently.

    Opener receives only the exact immutable Git object ID; it returns a
    context manager yielding (HTTP status, content encoding, byte stream).
    It must not redirect or retry. This seam limits consumed response body,
    not socket-level transfer or an untrusted opener's internal buffering.
    """
    def __init__(self, roster, opener):
        _validate(roster)
        need(callable(opener))
        self._roster = roster
        self._opener = opener
        self.attempted = self.verified = self.raw_bytes = self.envelope_bytes = 0
        self.failed = False

    def read(self, entry):
        try:
            need(not self.failed and self.attempted < MAX_OBJECTS)
            pin = self._roster[self.attempted]
            # Exact field types; bool/int equivalence is not accepted.
            need(type(entry) is dict and type(entry.get("bytes")) is int
                 and entry == pin.entry())
            self.attempted += 1
            limit = 2 * pin.size + 8192
            body = bytearray()
            with self._opener(pin.blob) as (status, encoding, stream):
                need(type(status) is int and status == 200 and encoding in (None, "identity"))
                while True:
                    want = min(CHUNK, limit - len(body) + 1,
                               MAX_ENVELOPE_BYTES - self.envelope_bytes + 1)
                    need(want > 0)
                    chunk = stream.read(want)
                    need(type(chunk) is bytes and len(chunk) <= want)
                    if not chunk:
                        break
                    self.envelope_bytes += len(chunk)
                    need(len(body) + len(chunk) <= limit
                         and self.envelope_bytes <= MAX_ENVELOPE_BYTES)
                    body.extend(chunk)
            value = decode(body)
            need(value.get("sha") == pin.blob and value.get("encoding") == "base64"
                 and type(value.get("size")) is int and value["size"] == pin.size
                 and type(value.get("content")) is str)
            raw = base64.b64decode(value["content"].replace("\n", ""), validate=True)
            need(len(raw) == pin.size and git_blob_id(raw) == pin.blob
                 and (pin.sha256 is None or sha(raw) == pin.sha256))
            self.verified += 1
            self.raw_bytes += len(raw)
            return raw
        except Exception:
            self.failed = True
            raise ValueError("combined_reader_hold") from None

    def summary(self):
        return {"status": "PASS_READER_ONLY" if not self.failed and self.verified == MAX_OBJECTS
                and self.raw_bytes == MAX_RAW_BYTES else "HOLD",
                "attempted_objects": self.attempted, "verified_objects": self.verified,
                "verified_raw_bytes": self.raw_bytes, "consumed_envelope_bytes": self.envelope_bytes,
                "data_read_authorized": False, "publication_authorized": False,
                "absence_authorized": False, "baseline_authorized": False,
                "event_authorized": False}


def stage_reader(pins_raw, cohort_raw, bundle_raw, context_raw, *, synthetic_opener):
    """Validate all exact pins before constructing the inert injected seam."""
    return _Reader(exact_roster(pins_raw, cohort_raw, bundle_raw, context_raw), synthetic_opener)
