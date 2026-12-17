"""In-memory synthetic pre-evaluation lock and result-binding contract.

The caller supplies an independently retained current checkpoint. This is not a
durable append-only store, signature, trusted clock, CAS or evaluation authority.
"""
from dataclasses import asdict, dataclass
import hashlib
import hmac
import json
import re

from scripts.sentinel_reference_selection_manifest import verify_synthetic_selection

SCHEMA = "sentinel-reference-synthetic-lock-ledger-v1"
GENESIS = hashlib.sha256((SCHEMA + ":genesis").encode("ascii")).hexdigest()
MAX_ENTRIES = 128
MAX_RESULT_BYTES = 65536
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")
DIGEST = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Checkpoint:
    count: int
    head_sha256: str


@dataclass(frozen=True)
class Lock:
    sequence: int
    previous_sha256: str
    lock_id: str
    run_id: str
    manifest_sha256: str
    model_sha256: str
    protocol_sha256: str


@dataclass(frozen=True)
class ResultClaim:
    lock_id: str
    run_id: str
    manifest_sha256: str
    model_sha256: str
    protocol_sha256: str
    lock_receipt_sha256: str


@dataclass(frozen=True)
class Result:
    sequence: int
    previous_sha256: str
    result_id: str
    claim: ResultClaim
    payload_sha256: str


def _token(value):
    if type(value) is not str or TOKEN.fullmatch(value) is None:
        raise ValueError("invalid bounded synthetic identifier")
    return value


def _digest(value):
    if type(value) is not str or DIGEST.fullmatch(value) is None:
        raise ValueError("invalid digest")
    return value


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _entry_hash(entry):
    kind = "lock" if type(entry) is Lock else "result"
    encoded = json.dumps({"schema": SCHEMA, "kind": kind, "entry": asdict(entry)},
                         sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                         allow_nan=False).encode("ascii")
    return _hash(encoded)


def _claim(lock, receipt):
    return ResultClaim(lock.lock_id, lock.run_id, lock.manifest_sha256,
                       lock.model_sha256, lock.protocol_sha256, receipt)


def _validate_claim(claim):
    if type(claim) is not ResultClaim:
        raise ValueError("invalid result claim")
    _token(claim.lock_id)
    _token(claim.run_id)
    for value in (claim.manifest_sha256, claim.model_sha256, claim.protocol_sha256,
                  claim.lock_receipt_sha256):
        _digest(value)


def _validate_checkpoint(checkpoint):
    if (type(checkpoint) is not Checkpoint or type(checkpoint.count) is not int
            or not 0 <= checkpoint.count <= MAX_ENTRIES):
        raise ValueError("invalid trusted checkpoint")
    _digest(checkpoint.head_sha256)


def _scan(history, checkpoint, confirm_synthetic):
    if confirm_synthetic is not True:
        raise ValueError("synthetic confirmation required")
    _validate_checkpoint(checkpoint)
    if type(history) is not tuple or len(history) > MAX_ENTRIES or len(history) != checkpoint.count:
        raise ValueError("history length differs from trusted checkpoint")
    head = GENESIS
    locks = {}
    used_ids = set()
    runs = set()
    manifests = set()
    completed = set()
    results = {}
    for seq, entry in enumerate(history, 1):
        if type(entry) not in (Lock, Result):
            raise ValueError("invalid ledger entry")
        if type(entry.sequence) is not int or entry.sequence != seq:
            raise ValueError("invalid sequence")
        if _digest(entry.previous_sha256) != head:
            raise ValueError("broken previous digest")
        if type(entry) is Lock:
            _token(entry.lock_id)
            _token(entry.run_id)
            for value in (entry.manifest_sha256, entry.model_sha256, entry.protocol_sha256):
                _digest(value)
            if entry.lock_id in used_ids or entry.run_id in runs or entry.manifest_sha256 in manifests:
                raise ValueError("duplicate lock, run or manifest")
            used_ids.add(entry.lock_id)
            runs.add(entry.run_id)
            manifests.add(entry.manifest_sha256)
            head = _entry_hash(entry)
            locks[entry.lock_id] = (entry, head)
        else:
            _token(entry.result_id)
            _digest(entry.payload_sha256)
            _validate_claim(entry.claim)
            if entry.result_id in used_ids or entry.claim.lock_id in completed:
                raise ValueError("duplicate result or consumed lock")
            pair = locks.get(entry.claim.lock_id)
            if pair is None or entry.claim != _claim(*pair):
                raise ValueError("result claim does not match registered lock")
            used_ids.add(entry.result_id)
            completed.add(entry.claim.lock_id)
            head = _entry_hash(entry)
            results[entry.result_id] = (entry, head)
    if not hmac.compare_digest(head, checkpoint.head_sha256):
        raise ValueError("history differs from trusted head")
    return locks, used_ids, runs, manifests, completed, results


def _next(history, entry):
    if len(history) >= MAX_ENTRIES:
        raise ValueError("ledger capacity reached")
    return history + (entry,), Checkpoint(len(history) + 1, _entry_hash(entry))


def append_synthetic_lock(history, *, trusted_checkpoint, lock_id, run_id,
                          manifest, expected_manifest_sha256, candidates, quotas,
                          frame_version, seed, model_sha256, protocol_sha256,
                          confirm_synthetic):
    """Verify a pinned manifest before issuing a one-use hypothetical lock."""
    _, used_ids, runs, manifests, _, _ = _scan(history, trusted_checkpoint, confirm_synthetic)
    _token(lock_id)
    _token(run_id)
    for value in (expected_manifest_sha256, model_sha256, protocol_sha256):
        _digest(value)
    if lock_id in used_ids or run_id in runs or expected_manifest_sha256 in manifests:
        raise ValueError("duplicate lock, run or manifest")
    verify_synthetic_selection(manifest, expected_sha256=expected_manifest_sha256,
                               candidates=candidates, quotas=quotas,
                               frame_version=frame_version, seed=seed, confirm_synthetic=True)
    # Safe to decode only after byte-for-byte reconstruction against expected inputs.
    audited = json.loads(manifest)["selected_audit"]
    if audited["blockers"] or audited["test_binary_candidate_group_count"] is None:
        raise ValueError("blocked synthetic selection cannot be locked")
    entry = Lock(len(history) + 1, trusted_checkpoint.head_sha256, lock_id, run_id,
                 expected_manifest_sha256, model_sha256, protocol_sha256)
    updated, checkpoint = _next(history, entry)
    return updated, checkpoint, _claim(entry, checkpoint.head_sha256)


def _payload_digest(payload):
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_RESULT_BYTES:
        raise ValueError("invalid bounded synthetic payload")
    return _hash(payload)


def append_synthetic_result(history, *, trusted_checkpoint, claim, result_id,
                            payload, confirm_synthetic):
    """Bind dummy result bytes to the earlier lock; no evaluation is performed."""
    locks, used_ids, _, _, completed, _ = _scan(history, trusted_checkpoint, confirm_synthetic)
    _validate_claim(claim)
    _token(result_id)
    payload_sha = _payload_digest(payload)
    if result_id in used_ids or claim.lock_id in completed:
        raise ValueError("duplicate result or consumed lock")
    pair = locks.get(claim.lock_id)
    if pair is None or claim != _claim(*pair):
        raise ValueError("result claim does not match registered lock")
    updated, checkpoint = _next(history, Result(len(history) + 1, trusted_checkpoint.head_sha256,
                                               result_id, claim, payload_sha))
    return updated, checkpoint


def verify_synthetic_result(history, *, trusted_checkpoint, claim, result_id,
                            payload, confirm_synthetic):
    """Verify a stored binding against the independently retained current head."""
    _, _, _, _, _, results = _scan(history, trusted_checkpoint, confirm_synthetic)
    _validate_claim(claim)
    _token(result_id)
    pair = results.get(result_id)
    payload_sha = _payload_digest(payload)
    if pair is None or pair[0].claim != claim or not hmac.compare_digest(pair[0].payload_sha256, payload_sha):
        raise ValueError("unknown or substituted result")
    return {"synthetic_only": True, "binding_verified": True,
            "result_receipt_sha256": pair[1], "manifest_sha256": claim.manifest_sha256,
            "real_reference_verified": False, "model_evaluation_authorized": False,
            "statistical_independence_verified": False, "trusted_time_verified": False,
            "durable_custody_verified": False}
