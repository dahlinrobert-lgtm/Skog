"""Synthetic SDK package-closure / independent reviewer rehearsal only.
No actual Visual Studio catalog parser, signature check, IO or authority.
"""
from bootstrap_policy import Hold, require, fields, hex_digest, integer, digest
import re

SCOPE = "synthetic_sdk_package_closure_only"
ROOTS = ("mock-msvc", "mock-sdk")
MAX_PACKAGES = 32
MAX_DEPS = 12
MAX_PACKAGE_BYTES = 64 * 1024**2
MAX_TOTAL_BYTES = 256 * 1024**2
MOCK_ID = re.compile(r"mock-[a-z0-9-]{1,48}")


def ident(value):
    require(type(value) is str and MOCK_ID.fullmatch(value), "mock_identity")


def package_graph(plan):
    fields(plan, ("scope", "release", "roots", "catalog_sha256", "packages", "total_bytes"))
    require(plan["scope"] == SCOPE and plan["release"] == "mock-release", "scope")
    require(type(plan["roots"]) is list and plan["roots"] == list(ROOTS), "roots")
    hex_digest(plan["catalog_sha256"])
    packages = plan["packages"]
    require(type(packages) is list and 2 <= len(packages) <= MAX_PACKAGES, "package_count")
    graph, hashes, total = {}, set(), 0
    for p in packages:
        fields(p, ("id", "sha256", "bytes", "dependencies"))
        ident(p["id"])
        hex_digest(p["sha256"])
        require(p["id"] not in graph and p["sha256"] not in hashes and
                p["sha256"] != plan["catalog_sha256"], "duplicate_package")
        integer(p["bytes"])
        require(0 < p["bytes"] <= MAX_PACKAGE_BYTES, "package_bytes")
        deps = p["dependencies"]
        require(type(deps) is list and len(deps) <= MAX_DEPS, "dependency_count")
        for dep in deps:
            ident(dep)
        require(len(set(deps)) == len(deps), "duplicate_dependency")
        graph[p["id"]] = deps
        hashes.add(p["sha256"])
        total += p["bytes"]
    integer(plan["total_bytes"])
    require(total == plan["total_bytes"] and total <= MAX_TOTAL_BYTES, "total_bytes")
    visited, active = set(), set()

    def visit(name):
        require(name in graph, "missing_dependency")
        require(name not in active, "dependency_cycle")
        if name in visited:
            return
        active.add(name)
        for dep in graph[name]:
            visit(dep)
        active.remove(name)
        visited.add(name)

    for root in ROOTS:
        visit(root)
    require(visited == set(graph), "unrequested_package")
    return hashes


def assess(plan, review, *, now, expected_plan_sha256, expected_review_sha256):
    result = dict(decision="HOLD", fixture_ready=False, provenance_verified=False,
                  acquisition_allowed=False, installation_allowed=False,
                  signature_verified=False, compiler_execution_allowed=False,
                  google_requests_allowed=False, browser_execution_allowed=False)
    try:
        integer(now)
        hex_digest(expected_plan_sha256)
        hex_digest(expected_review_sha256)
        package_hashes = package_graph(plan)
        fields(review, ("scope", "plan_sha256", "catalog_sha256", "verifier_sha256",
                        "preexisting_inventory_sha256", "anchor_evidence_sha256",
                        "reviewed_at", "expires_at"))
        require(review["scope"] == SCOPE, "scope")
        for key in ("plan_sha256", "catalog_sha256", "verifier_sha256",
                    "preexisting_inventory_sha256", "anchor_evidence_sha256"):
            hex_digest(review[key])
        require(review["plan_sha256"] == expected_plan_sha256 and
                review["catalog_sha256"] == plan["catalog_sha256"], "review_binding")
        independent = [review[k] for k in ("verifier_sha256", "preexisting_inventory_sha256",
                                           "anchor_evidence_sha256")]
        require(len(set(independent)) == len(independent) and
                not set(independent).intersection(package_hashes | {plan["catalog_sha256"],
                                                                  expected_plan_sha256}),
                "candidate_self_trust")
        integer(review["reviewed_at"])
        integer(review["expires_at"])
        require(review["reviewed_at"] <= now < review["expires_at"] and
                0 < review["expires_at"] - review["reviewed_at"] <= 86400, "review_age")
        require(digest(plan) == expected_plan_sha256 and
                digest(review) == expected_review_sha256, "pin_mismatch")
        result.update(fixture_ready=True, reason="synthetic_closure_matches_no_authority")
    except Hold as exc:
        result["reason"] = str(exc)
    return result
