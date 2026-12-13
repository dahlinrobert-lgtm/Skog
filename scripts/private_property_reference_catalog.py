"""Read-only synthetic source-reference catalog for the future private search index.

The exact resolver contract is retained: all representations per reference, original
source hashes, unresolved/null references, and original component signatures.
No production source import, no HTTP server and no customer publication.
"""
from collections import defaultdict
from scripts.resolve_lantmateriet_property import COMPONENT_FIELDS, LAYERS
from scripts.private_property_search_index import normalize

FIELDS = ("fid", "objektidentitet", "registerenhetsreferens", "objekttyp",
          "etikett", "kommunkod", "kommunnamn", "trakt", "block", "enhet",
          "omradesnummer", "samjelittera")

def _validate(row, code, digest):
    if type(row) is not dict or set(row) != {"synthetic", "attributes", "source"} or row["synthetic"] is not True:
        raise ValueError("synthetic row envelope required")
    s, a = row["source"], row["attributes"]
    if type(s) is not dict or set(s) != {"package_municipality_code", "archive_sha256", "layer", "fid"}:
        raise ValueError("invalid provenance")
    if s["package_municipality_code"] != code or s["archive_sha256"] != digest or s["layer"] not in LAYERS:
        raise ValueError("source mismatch")
    if type(s["fid"]) is not int or s["fid"] < 0:
        raise ValueError("invalid FID")
    if type(a) is not dict or set(a) != set(FIELDS):
        raise ValueError("missing source attributes")
    if a["fid"] != s["fid"] or a["kommunkod"] != code:
        raise ValueError("attribute/source mismatch")
    if type(a["enhet"]) is not int or type(a["trakt"]) is not str or type(a["block"]) is not str:
        raise ValueError("invalid components")
    if a["registerenhetsreferens"] is not None and (
            type(a["registerenhetsreferens"]) is not str
            or not a["registerenhetsreferens"].startswith("SYNTHETIC-")):
        raise ValueError("synthetic reference required")
    if type(a["objektidentitet"]) is not str or not a["objektidentitet"].startswith("SYNTHETIC-"):
        raise ValueError("synthetic feature identity required")
    normalize(a["trakt"])
    normalize(a["block"])


def build_catalog(packages):
    """Build immutable-value output from an explicitly complete synthetic package set."""
    if type(packages) is not dict or not packages:
        raise ValueError("package scope required")
    refs = defaultdict(list)
    unresolved = []
    provenance = set()
    fingerprints = set()
    for code in sorted(packages):
        package = packages[code]
        if (type(code) is not str or len(code) != 4 or not code.isascii() or not code.isdigit()
                or type(package) is not dict or set(package) != {"archive_sha256", "status", "rows"}
                or package["status"] != "complete"
                or type(package["rows"]) is not list
                or type(package["archive_sha256"]) is not str
                or len(package["archive_sha256"]) != 64
                or any(x not in "0123456789abcdef" for x in package["archive_sha256"])):
            raise ValueError("incomplete or invalid synthetic package")
        for row in package["rows"]:
            _validate(row, code, package["archive_sha256"])
            s = row["source"]
            ident = (code,s["archive_sha256"],s["layer"],s["fid"])
            if ident in provenance:
                raise ValueError("duplicate source provenance")
            provenance.add(ident)
            a = row["attributes"]
            if a["objektidentitet"] in fingerprints:
                # Do not silently deduplicate two source records.
                raise ValueError("duplicate fixture feature identity")
            fingerprints.add(a["objektidentitet"])
            representation = {**a, "source": dict(s)}
            if a["registerenhetsreferens"] is None:
                unresolved.append(representation)
            else:
                refs[a["registerenhetsreferens"]].append(representation)
    return {"read_only":True, "synthetic":True, "customer_publication":False,
            "scope_complete_within_fixture":True,
            "packages": {code:{"archive_sha256":packages[code]["archive_sha256"],
                               "source_row_count":len(packages[code]["rows"])}
                         for code in sorted(packages)},
            "references":{key:rows for key,rows in sorted(refs.items())},
            "unresolved":unresolved,
            "source_row_count":len(provenance)}


def lookup_catalog(catalog, designation):
    """Candidate generation uses normalized components; expansion uses full reference."""
    if type(designation) is not dict or set(designation) != set(COMPONENT_FIELDS):
        raise ValueError("invalid designation")
    code = designation["kommunkod"]
    if type(code) is not str or code not in catalog["packages"] or type(designation["enhet"]) is not int:
        return {"status":"blocked","reason":"package_unavailable_or_invalid",
                "customer_publication":False}
    key = (code,normalize(designation["trakt"]),normalize(designation["block"]),designation["enhet"])
    found = []
    ambiguous_reasons = []
    for reference,rows in catalog["references"].items():
        signatures = {(r["kommunkod"],normalize(r["trakt"]),normalize(r["block"]),r["enhet"])
                      for r in rows}
        if key in signatures:
            if len(signatures) > 1:
                ambiguous_reasons.append("reference_has_multiple_component_signatures")
            found.append({"reference":reference,"representations":rows})
    unresolved_matches = [r for r in catalog["unresolved"]
                          if (r["kommunkod"],normalize(r["trakt"]),normalize(r["block"]),r["enhet"]) == key]
    if len(found)>1:
        ambiguous_reasons.append("multiple_registerenhetsreferenser")
    if unresolved_matches and found:
        ambiguous_reasons.append("matching_features_without_reference")
    status = ("ambiguous" if ambiguous_reasons else "candidate" if found
              else "missing_reference" if unresolved_matches else "no_match_in_synthetic_scope")
    return {"status":status,"customer_publication":False,"synthetic":True,
            "source_attested":False,"national_coverage_verified":False,
            "candidates":found,"unresolved_matching_features":unresolved_matches,
            "ambiguous_reasons":sorted(set(ambiguous_reasons))}
