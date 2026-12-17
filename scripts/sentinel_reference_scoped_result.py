"""Synthetic label-free scope and dummy result claim, not model execution or custody."""
from dataclasses import dataclass
import hashlib
import hmac
import json

from scripts.sentinel_reference_blind_batch import _bounded, _pinned_exact
from scripts.sentinel_reference_blind_review import _canonical, _digest, _sha
from scripts.sentinel_reference_evaluation_intent import verify_synthetic_evaluation_intent
from scripts.sentinel_reference_selection_manifest import MAX_ROWS

SCOPE_SCHEMA = "sentinel-reference-synthetic-opaque-result-scope-v1"
CLAIM_SCHEMA = "sentinel-reference-synthetic-scoped-dummy-result-v1"
MAX_SCOPE_BYTES = 128 * 1024
DUMMY_BYTES = 32


@dataclass(frozen=True)
class SyntheticScopedResult:
    token: str
    dummy_payload: bytes


def freeze_synthetic_result_scope(frozen_intent: bytes, *, expected_intent_sha256: str,
                                  fixture_scope_key: bytes, confirm_synthetic: bool,
                                  **intent_inputs) -> bytes:
    """Private-side projection; only the opaque result scope is exported.

    The caller-held 32-byte fixture key is never emitted. Tokens bind the exact
    intent digest and a frozen group ID using domain-separated HMAC. This is
    synthetic pseudonymization, not a proof of secret custody or real blinding.
    The intent digest commits run/model/protocol identity without copying raw
    run, candidate, group, row or reference-class fields into the scope.
    """
    if confirm_synthetic is not True or type(fixture_scope_key) is not bytes or len(fixture_scope_key) != 32:
        raise ValueError("synthetic 32-byte fixture scope key required")
    verify_synthetic_evaluation_intent(
        frozen_intent, expected_intent_sha256=expected_intent_sha256,
        confirm_synthetic=True, **intent_inputs)
    intent = json.loads(frozen_intent)
    tokens = sorted(
        hmac.new(fixture_scope_key, _canonical([SCOPE_SCHEMA, expected_intent_sha256, gid]),
                 hashlib.sha256).hexdigest()
        for gid in intent["binary_test_group_ids"])
    if (not 2 <= len(tokens) <= MAX_ROWS or len(set(tokens)) != len(tokens)
            or len(tokens) != intent["binary_test_candidate_group_count"]):
        raise ValueError("invalid or duplicate opaque scope")
    scope = _bounded({
        "schema": SCOPE_SCHEMA, "synthetic_only": True,
        "intent_sha256": expected_intent_sha256, "model_sha256": intent["model_sha256"],
        "protocol_sha256": intent["protocol_sha256"], "tokens": tokens,
        "token_count": len(tokens), "model_evaluation_authorized": False,
    })
    if len(scope) > MAX_SCOPE_BYTES:
        raise ValueError("opaque scope exceeds bound")
    return scope


def _read_scope(scope, expected_scope_sha256):
    if (type(scope) is not bytes or not 1 <= len(scope) <= MAX_SCOPE_BYTES
            or not hmac.compare_digest(_sha(scope), _digest(expected_scope_sha256))):
        raise ValueError("scope pin or bound mismatch")
    try:
        body = json.loads(scope)
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid opaque scope JSON") from exc
    if (type(body) is not dict or set(body) != {
            "schema", "synthetic_only", "intent_sha256", "model_sha256", "protocol_sha256",
            "tokens", "token_count", "model_evaluation_authorized"}
            or body["schema"] != SCOPE_SCHEMA or body["synthetic_only"] is not True
            or body["model_evaluation_authorized"] is not False):
        raise ValueError("invalid opaque scope schema")
    for name in ("intent_sha256", "model_sha256", "protocol_sha256"):
        _digest(body[name])
    tokens = body["tokens"]
    if (type(tokens) is not list or not 2 <= len(tokens) <= MAX_ROWS
            or type(body["token_count"]) is not int or body["token_count"] != len(tokens)):
        raise ValueError("scope token count mismatch")
    for value in tokens:
        _digest(value)
    if tokens != sorted(set(tokens)) or _canonical(body) != scope:
        raise ValueError("scope must be unique and canonical")
    return body


def build_synthetic_scoped_result(scope: bytes, *, expected_scope_sha256: str,
                                  results: tuple[SyntheticScopedResult, ...],
                                  confirm_synthetic: bool) -> bytes:
    """Result-side only: exact pinned scope plus fixed-size dummy bytes.

    Does not require private reference labels or group mapping. A scope pin
    proves consistency with a caller-provided digest, not private provenance;
    use the private verifier for the complete upstream rebuild.
    """
    if confirm_synthetic is not True:
        raise ValueError("synthetic fixture confirmation required")
    body = _read_scope(scope, expected_scope_sha256)
    if type(results) is not tuple or len(results) != body["token_count"]:
        raise ValueError("exactly one dummy result per opaque token required")
    expected = set(body["tokens"])
    seen = {}
    for value in results:
        if type(value) is not SyntheticScopedResult:
            raise ValueError("invalid synthetic result")
        token = _digest(value.token)
        if token not in expected or token in seen:
            raise ValueError("unexpected or duplicate opaque token")
        if type(value.dummy_payload) is not bytes or len(value.dummy_payload) != DUMMY_BYTES:
            raise ValueError("expected exactly 32 dummy fixture bytes")
        seen[token] = _sha(value.dummy_payload)
    if seen.keys() != expected:
        raise ValueError("incomplete opaque result set")
    return _bounded({
        "schema": CLAIM_SCHEMA, "synthetic_only": True, "scope_sha256": expected_scope_sha256,
        "intent_sha256": body["intent_sha256"], "model_sha256": body["model_sha256"],
        "protocol_sha256": body["protocol_sha256"],
        "results": [{"token": token, "dummy_payload_sha256": seen[token]} for token in sorted(seen)],
        "result_count": len(seen), "model_evaluation_authorized": False,
        "one_use_consumption_verified": False,
    })


def verify_synthetic_scoped_result(claim: bytes, *, expected_claim_sha256: str,
                                   scope: bytes, expected_scope_sha256: str,
                                   frozen_intent: bytes, expected_intent_sha256: str,
                                   fixture_scope_key: bytes, results: tuple[SyntheticScopedResult, ...],
                                   confirm_synthetic: bool, **intent_inputs) -> dict:
    """Rebuild the private upstream chain, projected scope and dummy claim.

    Caller must retain expected pins, key, inputs and dummy submissions
    independently. No signature, time, identity, prediction truth, actual
    execution or one-use replay protection is implied.
    """
    rebuilt_scope = freeze_synthetic_result_scope(
        frozen_intent, expected_intent_sha256=expected_intent_sha256,
        fixture_scope_key=fixture_scope_key, confirm_synthetic=confirm_synthetic, **intent_inputs)
    _pinned_exact(scope, expected_scope_sha256, rebuilt_scope)
    rebuilt_claim = build_synthetic_scoped_result(
        scope, expected_scope_sha256=expected_scope_sha256, results=results,
        confirm_synthetic=confirm_synthetic)
    _pinned_exact(claim, expected_claim_sha256, rebuilt_claim)
    return {"synthetic_only": True, "claim_sha256": expected_claim_sha256,
            "scope_sha256": expected_scope_sha256, "intent_sha256": expected_intent_sha256,
            "exact_rebuild_verified": True, "complete_dummy_token_set_verified": True,
            "actual_blinding_verified": False, "actual_model_execution_verified": False,
            "one_use_consumption_verified": False, "real_reference_verified": False,
            "model_evaluation_authorized": False}
