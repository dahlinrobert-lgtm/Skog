"""G1 synthetic index/anchor consistency, never cryptographic verification.

Four caller-supplied byte strings; no file, provider, keyring or network access.
The pinned anchor and signature envelope below are fictional test vocabulary.
"""
import hashlib
import json

from scripts import source_acquisition_snapshot_manifest_g0 as g0

ANCHOR = {
    "trust_policy_id": "fixture-policy",
    "anchor_reference": "fixture-anchor",
    "signer_full_fingerprint": "b" * 40,
    "valid_from_utc_epoch": 1,
    "valid_until_utc_epoch": 200,
    "revocation_status": "claimed_current",
}
INDEX_ACTOR = "fixture-index-reviewer"
ANCHOR_ACTOR = "fixture-independent-anchor-reviewer"


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _parse(data):
    text = data.decode("utf-8", "strict")
    g0._depth(text)
    value = json.loads(text, object_pairs_hook=g0._pairs, parse_int=g0._int,
                       parse_float=g0._noninteger, parse_constant=g0._noninteger)
    g0._bounded(value)
    return value


def _keys(value, keys, reason):
    g0._need(type(value) is dict and set(value) == set(keys), reason)


def _check(claims, index, signature, witness, raw_claims, raw_index, raw_sig):
    need = g0._need
    s = claims["snapshot"]
    sid = s["snapshot_id"]
    # One index and one policy in this explicitly narrow synthetic profile.
    need(len(claims["index_claims"]) == len(claims["trust_claims"]) == 1, "HOLD_INDEX")
    i = claims["index_claims"][0]
    t = claims["trust_claims"][0]
    roster = {o["object_id"]: o for o in s["object_roster"]}
    ix_id, sig_id = i["index_object_id"], i["signature_object_id"]
    ix, sig = roster.get(ix_id), roster.get(sig_id)
    need(ix is not None and sig is not None and ix_id != sig_id, "HOLD_INDEX")
    need(ix["object_role"] == "index" and sig["object_role"] == "signature"
         and ix["signature_object_id"] == sig_id and sig["signature_object_id"] is None
         and sum(o["object_role"] == "index" for o in roster.values()) == 1
         and [o["object_id"] for o in roster.values() if o["signature_object_id"] == sig_id] == [ix_id],
         "HOLD_INDEX")
    h, sh = _digest(raw_index), _digest(raw_sig)
    need(ix["claimed_sha256"] == i["claimed_sha256"] == h
         and ix["claimed_size_bytes"] == len(raw_index)
         and sig["claimed_sha256"] == sh and sig["claimed_size_bytes"] == len(raw_sig), "HOLD_INDEX")
    identity = {k: s[k] for k in ("snapshot_id", "channel", "repository", "architecture",
                                  "immutable_identity_kind", "immutable_identity_value")}
    _keys(index, ("schema", "fixture_scope", "identity", "index_object_id", "entries"), "HOLD_INDEX")
    need(index["schema"] == "fixture-index-v1" and index["fixture_scope"] == g0.SCOPE
         and index["identity"] == identity and index["index_object_id"] == ix_id, "HOLD_INDEX")
    # Exact member records, not an asserted list of IDs. A package claim is
    # still not an observed archive. Order is intentionally fixed in this profile.
    packages = claims["package_claims"]
    need(type(index["entries"]) is list and bool(packages)
         and len(index["entries"]) == len(packages)
         and all(p["index_object_id"] == ix_id and p["signature_object_id"] != sig_id for p in packages)
         and i["entry_ids"] == [p["entry_id"] for p in packages], "HOLD_INDEX")
    # Canonical serialization avoids Python bool == int equality on nested entries.
    need(json.dumps(index["entries"], sort_keys=True) == json.dumps(packages, sort_keys=True),
         "HOLD_INDEX")

    _keys(signature, ("schema", "fixture_scope", "identity", "subject_object_id",
                      "signature_object_id", "covered_sha256", "signer_full_fingerprint",
                      "policy_id", "signed_at_utc_epoch"), "HOLD_TRUST")
    need(signature["schema"] == "fixture-signature-envelope-not-crypto-v1"
         and signature["fixture_scope"] == g0.SCOPE and signature["identity"] == identity
         and signature["subject_object_id"] == ix_id and signature["signature_object_id"] == sig_id
         and signature["covered_sha256"] == h, "HOLD_TRUST")
    need(t == ANCHOR and i["signer_full_fingerprint"] == ANCHOR["signer_full_fingerprint"]
         and signature["signer_full_fingerprint"] == ANCHOR["signer_full_fingerprint"]
         and signature["policy_id"] == ANCHOR["trust_policy_id"], "HOLD_TRUST")
    signed = signature["signed_at_utc_epoch"]
    observed = s["observed_at_utc_epoch"]
    g0._natural(signed)
    need(ANCHOR["valid_from_utc_epoch"] <= signed <= observed <= ANCHOR["valid_until_utc_epoch"],
         "HOLD_TRUST")

    _keys(witness, ("schema", "fixture_scope", "claims_sha256", "signature_sha256",
                    "index_review_actor", "anchor_review_actor", "anchor_review",
                    "observations"), "HOLD_EVIDENCE")
    need(witness["schema"] == "fixture-g1-witness-v1" and witness["fixture_scope"] == g0.SCOPE
         and witness["claims_sha256"] == _digest(raw_claims)
         and witness["signature_sha256"] == sh, "HOLD_EVIDENCE")
    need(witness["index_review_actor"] == INDEX_ACTOR
         and witness["anchor_review_actor"] == ANCHOR_ACTOR, "HOLD_INDEPENDENCE")
    _keys(witness["anchor_review"], ("anchor_reference", "status", "reviewed_at_utc_epoch"), "HOLD_TRUST")
    ar = witness["anchor_review"]
    g0._natural(ar["reviewed_at_utc_epoch"])
    need(ar["anchor_reference"] == ANCHOR["anchor_reference"] and ar["status"] == "fixture-current"
         and ar["reviewed_at_utc_epoch"] == observed, "HOLD_TRUST")
    obs = witness["observations"]
    need(type(obs) is list and len(obs) == 2, "HOLD_EVIDENCE")
    for record, (wid, role, kind, subject, digest) in zip(obs, (
        ("fixture-index-witness", "fixture-index-review", "fixture-index-coverage", ix_id, h),
        ("fixture-anchor-witness", "fixture-anchor-review", "fixture-anchor-status", sig_id, sh),
    )):
        g0._keys(record, "witness")
        g0._natural(record["observed_at_utc_epoch"])
        expected = dict(witness_id=wid, fixture_scope=g0.SCOPE, role=role,
                        subject_object_id=subject, snapshot_id=sid, bound_sha256=digest,
                        signer_full_fingerprint=ANCHOR["signer_full_fingerprint"],
                        policy_id=ANCHOR["trust_policy_id"], observation_kind=kind,
                        result="fixture-consistent", observed_at_utc_epoch=observed)
        need(record == expected, "HOLD_TRUST")


def inspect_index(claims_bytes, index_bytes, signature_bytes, witness_bytes):
    """Check fictional evidence consistency; all actual flags stay false."""
    try:
        blobs = (claims_bytes, index_bytes, signature_bytes, witness_bytes)
        g0._need(all(type(b) is bytes for b in blobs))
        g0._need(sum(map(len, blobs)) <= g0.MAX_BYTES, "HOLD_LIMIT")
        prior = g0.inspect_claims(claims_bytes)
        g0._need(prior.classification == "SYNTHETIC_G0_PASS", prior.reason)
        claims, index, signature, witness = map(_parse, blobs)
        g0._bounded([claims, index, signature, witness])
        _check(claims, index, signature, witness, claims_bytes, index_bytes, signature_bytes)
    except g0._Reject as e:
        return g0.Result("REJECTED", str(e))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        return g0.Result("REJECTED", "HOLD_SCHEMA")
    return g0.Result("SYNTHETIC_G1_PASS", "FIXTURE_INDEX_TRUST_CONSISTENCY_ONLY")
