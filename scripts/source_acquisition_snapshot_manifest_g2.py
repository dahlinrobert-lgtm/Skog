"""G2 fictional archive/index binding only; no real archive reader or crypto.

Revalidate original G1 inputs. No paths, unpacking, keys, provider or I/O.
Synthetic acceptance is never source provenance, closure or authority.
"""
from scripts import source_acquisition_snapshot_manifest_g0 as g0
from scripts import source_acquisition_snapshot_manifest_g1 as g1

PACKAGE_ACTOR = "fixture-package-reviewer"
PACKAGE_IDENTITY = ("entry_id", "name", "epoch", "upstream_version", "pkgrel",
                    "architecture", "archive_object_id")


def _check(claims, parsed_pairs, witness, predecessors, pairs):
    need = g0._need
    s = claims["snapshot"]
    identity = {k: s[k] for k in ("snapshot_id", "channel", "repository", "architecture",
                                  "immutable_identity_kind", "immutable_identity_value")}
    roster = {o["object_id"]: o for o in s["object_roster"]}
    index = claims["index_claims"][0]
    packages = claims["package_claims"]
    need(len(packages) == len(pairs), "HOLD_PACKAGE")
    used = {index["index_object_id"], index["signature_object_id"]}
    g1._keys(witness, ("schema", "fixture_scope", "predecessor_sha256",
                      "package_review_actor", "observations"), "HOLD_EVIDENCE")
    need(witness["schema"] == "fixture-g2-witness-v1" and witness["fixture_scope"] == g0.SCOPE
         and witness["predecessor_sha256"] == [g1._digest(b) for b in predecessors],
         "HOLD_EVIDENCE")
    need(witness["package_review_actor"] == PACKAGE_ACTOR, "HOLD_INDEPENDENCE")
    obs = witness["observations"]
    need(type(obs) is list and len(obs) == len(packages), "HOLD_EVIDENCE")
    observed = s["observed_at_utc_epoch"]
    for p, (archive, signature), (ab, sb), record in zip(packages, parsed_pairs, pairs, obs):
        aid, sid = p["archive_object_id"], p["signature_object_id"]
        need(aid != sid and aid not in used and sid not in used, "HOLD_PACKAGE")
        used.update((aid, sid))
        a, t = roster.get(aid), roster.get(sid)
        need(a is not None and t is not None, "HOLD_PACKAGE")
        need(a["object_role"] == "archive" and t["object_role"] == "signature"
             and a["signature_object_id"] == sid and t["signature_object_id"] is None,
             "HOLD_PACKAGE")
        ah, sh = g1._digest(ab), g1._digest(sb)
        need(a["claimed_sha256"] == p["claimed_sha256"] == ah
             and a["claimed_size_bytes"] == len(ab)
             and t["claimed_sha256"] == sh and t["claimed_size_bytes"] == len(sb),
             "HOLD_PACKAGE")
        g1._keys(archive, ("schema", "fixture_scope", "identity", "index_object_id",
                           "package_identity", "exact_name", "payload"), "HOLD_PACKAGE")
        need(archive["schema"] == "fixture-archive-envelope-not-an-archive-v1"
             and archive["fixture_scope"] == g0.SCOPE and archive["identity"] == identity
             and archive["index_object_id"] == index["index_object_id"]
             and archive["exact_name"] == a["exact_name"]
             and archive["payload"] == "fixture-content", "HOLD_PACKAGE")
        ident = archive["package_identity"]
        g1._keys(ident, PACKAGE_IDENTITY, "HOLD_PACKAGE")
        g0._natural(ident["epoch"])
        need(ident == {k: p[k] for k in PACKAGE_IDENTITY}, "HOLD_PACKAGE")
        # source_identity remains only an index claim; never verified here.
        g1._keys(signature, ("schema", "fixture_scope", "identity", "subject_object_id",
                             "signature_object_id", "covered_sha256", "signer_full_fingerprint",
                             "policy_id", "signed_at_utc_epoch"), "HOLD_TRUST")
        need(signature["schema"] == "fixture-signature-envelope-not-crypto-v1"
             and signature["fixture_scope"] == g0.SCOPE and signature["identity"] == identity
             and signature["subject_object_id"] == aid and signature["signature_object_id"] == sid
             and signature["covered_sha256"] == ah
             and signature["signer_full_fingerprint"] == g1.ANCHOR["signer_full_fingerprint"]
             and signature["policy_id"] == g1.ANCHOR["trust_policy_id"], "HOLD_TRUST")
        signed = signature["signed_at_utc_epoch"]
        g0._natural(signed)
        need(g1.ANCHOR["valid_from_utc_epoch"] <= signed <= observed <=
             g1.ANCHOR["valid_until_utc_epoch"], "HOLD_TRUST")
        g1._keys(record, ("archive_observation", "signature_sha256"), "HOLD_EVIDENCE")
        need(record["signature_sha256"] == sh, "HOLD_EVIDENCE")
        o = record["archive_observation"]
        g0._keys(o, "witness")
        g0._natural(o["observed_at_utc_epoch"])
        expected = dict(witness_id=p["entry_id"], fixture_scope=g0.SCOPE,
                        role="fixture-package-review", subject_object_id=aid,
                        snapshot_id=s["snapshot_id"], bound_sha256=ah,
                        signer_full_fingerprint=g1.ANCHOR["signer_full_fingerprint"],
                        policy_id=g1.ANCHOR["trust_policy_id"],
                        observation_kind="fixture-archive-coverage",
                        result="fixture-consistent", observed_at_utc_epoch=observed)
        need(o == expected, "HOLD_EVIDENCE")
    # Narrow profile: exact all-index-entry roster, no recycled or unused object.
    need(used == set(roster), "HOLD_PACKAGE")


def inspect_packages(claims_bytes, index_bytes, index_signature_bytes,
                     index_witness_bytes, package_pairs, package_witness_bytes):
    """Ordered tuple of (fictional archive bytes, signature bytes) per index entry."""
    try:
        predecessors = (claims_bytes, index_bytes, index_signature_bytes, index_witness_bytes)
        g0._need(type(package_pairs) is tuple)
        g0._need(0 < len(package_pairs) <= g0.MAX_PACKAGES, "HOLD_LIMIT")
        g0._need(all(type(p) is tuple and len(p) == 2 for p in package_pairs))
        blobs = predecessors + (package_witness_bytes,) + tuple(b for p in package_pairs for b in p)
        g0._need(all(type(b) is bytes for b in blobs))
        g0._need(sum(map(len, blobs)) <= g0.MAX_BYTES, "HOLD_LIMIT")
        prior = g1.inspect_index(*predecessors)
        g0._need(prior.classification == "SYNTHETIC_G1_PASS", prior.reason)
        parsed = [g1._parse(b) for b in blobs]
        g0._bounded(parsed)
        pairs = list(zip(parsed[5::2], parsed[6::2]))
        _check(parsed[0], pairs, parsed[4], predecessors, package_pairs)
    except g0._Reject as e:
        return g0.Result("REJECTED", str(e))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        return g0.Result("REJECTED", "HOLD_SCHEMA")
    return g0.Result("SYNTHETIC_G2_PASS", "FIXTURE_PACKAGE_BINDING_ONLY")
