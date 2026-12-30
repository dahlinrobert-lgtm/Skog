"""N11 fictional catalog/recipe identity comparison after exact G3.

No Git access, recipe execution, source retrieval, actual provenance or grant.
The immutable reference is a SHA-256 of caller-supplied fictional recipe bytes,
not a real Git revision or evidence of independently authenticated origin.
"""
from scripts import source_acquisition_snapshot_manifest_g0 as g0
from scripts import source_acquisition_snapshot_manifest_g1 as g1
from scripts import source_acquisition_snapshot_manifest_g3 as g3

IDENTITY = ("entry_id", "name", "epoch", "upstream_version", "pkgrel",
            "architecture", "source_identity")
SNAPSHOT = ("snapshot_id", "channel", "repository", "architecture",
            "immutable_identity_kind", "immutable_identity_value")


def _check(claims, catalog, recipe, predecessors, recipe_bytes):
    need = g0._need
    g1._keys(catalog, ("schema", "fixture_scope", "identity", "predecessor_sha256",
                      "recipe_source_ref", "entries"), "HOLD_IDENTITY")
    g1._keys(recipe, ("schema", "fixture_scope", "identity", "entries"), "HOLD_IDENTITY")
    need(catalog["schema"] == "fixture-catalog-identity-v1"
         and recipe["schema"] == "fixture-git-recipe-not-real-v1"
         and catalog["fixture_scope"] == recipe["fixture_scope"] == g0.SCOPE, "HOLD_SCOPE")
    identity = {k: claims["snapshot"][k] for k in SNAPSHOT}
    need(g3._exact(catalog["identity"], identity) and g3._exact(recipe["identity"], identity),
         "HOLD_IDENTITY")
    need(catalog["predecessor_sha256"] == [g1._digest(b) for b in predecessors], "HOLD_IDENTITY")
    ref = catalog["recipe_source_ref"]
    g1._keys(ref, ("kind", "value"), "HOLD_IDENTITY")
    need(ref["kind"] == "fixture-recipe-content-sha256"
         and ref["value"] == g1._digest(recipe_bytes), "HOLD_IDENTITY")
    packages = claims["package_claims"]
    a, b = catalog["entries"], recipe["entries"]
    need(type(a) is list and type(b) is list and len(a) == len(b) == len(packages),
         "HOLD_IDENTITY")
    for p, catalog_entry, recipe_entry in zip(packages, a, b):
        expected = {k: p[k] for k in IDENTITY}
        g1._keys(catalog_entry, IDENTITY, "HOLD_IDENTITY")
        g1._keys(recipe_entry, IDENTITY, "HOLD_IDENTITY")
        # No version comparator or normalization. Compare exact version tuple,
        # source claim and entry identity; bool-as-int must never compare equal.
        need(g3._exact(catalog_entry, expected) and g3._exact(recipe_entry, expected),
             "HOLD_IDENTITY")


def inspect_source_identity(claims_bytes, index_bytes, index_signature_bytes,
                            index_witness_bytes, package_pairs, package_witness_bytes,
                            graph_bytes, graph_witness_bytes, catalog_bytes, recipe_bytes):
    """Check fictional identity consistency; all actual flags stay false/HOLD."""
    try:
        g0._need(type(package_pairs) is tuple)
        g0._need(0 < len(package_pairs) <= g0.MAX_PACKAGES, "HOLD_LIMIT")
        g0._need(all(type(p) is tuple and len(p) == 2 for p in package_pairs))
        predecessors = (claims_bytes, index_bytes, index_signature_bytes, index_witness_bytes,
                        package_witness_bytes) + tuple(b for p in package_pairs for b in p) + (
                        graph_bytes, graph_witness_bytes)
        blobs = predecessors + (catalog_bytes, recipe_bytes)
        g0._need(all(type(b) is bytes for b in blobs))
        g0._need(sum(map(len, blobs)) <= g0.MAX_BYTES, "HOLD_LIMIT")
        prior = g3.inspect_graph(claims_bytes, index_bytes, index_signature_bytes,
                                 index_witness_bytes, package_pairs, package_witness_bytes,
                                 graph_bytes, graph_witness_bytes)
        g0._need(prior.classification == "SYNTHETIC_G3_PASS", prior.reason)
        parsed = [g1._parse(b) for b in blobs]
        g0._bounded(parsed)
        _check(parsed[0], parsed[-2], parsed[-1], predecessors, recipe_bytes)
    except g0._Reject as e:
        return g0.Result("REJECTED", str(e))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        return g0.Result("REJECTED", "HOLD_SCHEMA")
    return g0.Result("SYNTHETIC_IDENTITY_PASS", "FIXTURE_CATALOG_RECIPE_IDENTITY_ONLY")
