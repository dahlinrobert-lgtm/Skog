"""Offline advisory terminal-PR release gate; not a lock or live adapter.

The historical pilot route remains available for replay. A v2 caller must use
this path for terminal release, retain the receipt independently and perform
fresh PR/ref checks before any separately authorized expected-head mutation.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
from scripts import pr_advisory_pilot as pilot
from scripts import pr_conflict_preflight as p
from scripts import pr_scope_reservation as reservation


def binding_digest(binding):
    return pilot.digest(binding)


def evaluate(packet, now, config_pin, binding_pin, review_pin=None):
    """Return HOLD/REVIEW or an inert proposal, never a release authorization."""
    p.require(type(packet) is dict and set(packet) == {
        "pilot", "binding", "observation"}, "invalid packet")
    env, bind, obs = (packet[k] for k in ("pilot", "binding", "observation"))
    p.require(type(env) is dict and env.get("operation") == "release",
              "terminal release only")
    p.require(type(bind) is dict and set(bind) == {
        "repository", "pilot", "actor", "lease_id", "issued_at", "base_sha",
        "number", "head_sha", "created_at", "candidate_paths"}, "invalid binding")
    p.require(binding_digest(bind) == binding_pin, "retained binding mismatch")
    p.require(pilot.config_digest(env) == config_pin, "pilot configuration mismatch")
    _, pilot_id = pilot.validate_target(env)
    p.require(bind["repository"] == p.REPOSITORY and bind["pilot"] == pilot_id
              and bind["actor"] == env["actor"] and bind["lease_id"] == env["actor"]+"-lease",
              "binding actor or pilot mismatch")
    p.require(type(bind["number"]) is int and bind["number"] > 0, "invalid PR number")
    scope = p.paths(bind["candidate_paths"])
    p.sha(bind["head_sha"])
    p.sha(bind["base_sha"])
    ledger = env["ledger"]
    reservation.validate(ledger)
    lease = next((r for r in ledger["records"] if r["id"] == bind["lease_id"]), None)
    p.require(lease is not None and lease["status"] == "held"
              and (lease["actor"], lease["issued_at"], lease["base_sha"]) ==
              (bind["actor"], bind["issued_at"], bind["base_sha"])
              and set(lease["paths"]).issubset(scope), "binding does not match held lease")
    issued, created = (p.timestamp(bind[k]) for k in ("issued_at", "created_at"))
    current = p.timestamp(now)
    p.require(issued <= created < p.timestamp(lease["expires_at"]),
              "publication outside lease lifetime")
    # Validate direct observation shape and exact correspondence before any plan.
    p.require(type(obs) is dict and set(obs) == {
        "repository", "number", "head_sha", "created_at", "files", "state",
        "merged", "merged_at", "closed_at", "merge_commit_sha", "captured_at",
        "updated_at"}, "invalid PR observation")
    p.require(obs["repository"] == bind["repository"] and type(obs["number"]) is int
              and obs["number"] == bind["number"] and obs["head_sha"] == bind["head_sha"]
              and obs["created_at"] == bind["created_at"]
              and p.paths(obs["files"]) == scope, "observed PR differs from binding")
    observed, updated = (p.timestamp(obs[k]) for k in ("captured_at", "updated_at"))
    p.require(created <= updated <= observed <= current
              and current-observed <= pilot.FRESHNESS, "stale or inconsistent PR observation")
    p.require(type(obs["merged"]) is bool, "invalid merged flag")
    report = dict(decision="HOLD", reason="pr_not_terminal", plan=None,
                  mutation_authorized=False, publication_authorized=False,
                  merge_authorized=False, advisory_only=True)
    if obs["state"] == "open":
        p.require(not obs["merged"] and obs["closed_at"] is None
                  and obs["merged_at"] is None and obs["merge_commit_sha"] is None,
                  "inconsistent open PR")
        return report
    p.require(obs["state"] == "closed", "unknown PR state")
    closed = p.timestamp(obs["closed_at"])
    p.require(created <= closed <= updated, "invalid closure time")
    if obs["merged"]:
        merged = p.timestamp(obs["merged_at"])
        p.require(created <= merged <= closed, "invalid merge time")
        p.sha(obs["merge_commit_sha"])
    else:
        p.require(obs["merged_at"] is None and obs["merge_commit_sha"] is None,
                  "inconsistent unmerged closure")
    # The existing pilot verifies direct ledger head, freshness, time window
    # and plans the same non-force release transition without performing it.
    proposed = pilot._evaluate(env, now, config_pin, terminal_release=True)
    p.require(proposed["decision"] == "PROPOSED_UPDATE", "no release proposal")
    review_digest = pilot.digest(packet)
    report.update(decision="REVIEW", reason="terminal_pr_owner_review_required",
                  review_digest=review_digest)
    if review_pin != review_digest:
        return report
    report.update(decision="PROPOSED_UPDATE", reason="terminal_pr_release_candidate",
                  plan=proposed["plan"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("--config-digest", required=True)
    parser.add_argument("--binding-digest", required=True)
    parser.add_argument("--review-digest")
    parser.add_argument("--at", help="offline replay only")
    args = parser.parse_args()
    try:
        p.require(args.packet.stat().st_size <= 16*1024*1024, "packet too large")
        now = args.at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        from scripts.pr_post_publication_review import _unique_pairs, _invalid_constant
        packet = json.loads(args.packet.read_text(encoding="utf-8"),
                            object_pairs_hook=_unique_pairs, parse_constant=_invalid_constant)
        result = evaluate(packet, now, args.config_digest, args.binding_digest,
                          args.review_digest)
    except (OSError, ValueError, TypeError, KeyError) as error:
        result = dict(decision="HOLD", reason="invalid_evidence", error=str(error),
                      plan=None, mutation_authorized=False, publication_authorized=False,
                      merge_authorized=False, advisory_only=True)
    print(json.dumps(result, indent=2))
    return {"HOLD": 3, "REVIEW": 2, "PROPOSED_UPDATE": 0}[result["decision"]]


if __name__ == "__main__":
    sys.exit(main())
