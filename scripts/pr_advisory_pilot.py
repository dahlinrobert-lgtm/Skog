"""Offline advisory pilot planner: never performs a GitHub mutation or grants authority."""
import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from scripts import pr_conflict_preflight as p
from scripts import pr_scope_reservation as r

REF = "ci-advisory-reservation-pilot-20261220"
PILOT = "ci-advisory-pilot-001"
NEXT_REF = "ci-advisory-reservation-pilot-002"
NEXT_PILOT = "ci-advisory-pilot-002"
LEGACY_END = "2026-12-20T21:52:01Z"
SECOND_END = "2026-12-23T23:30:00Z"
REVIEW_REF = "ci-advisory-reservation-pilot-003"
REVIEW_PILOT = "ci-advisory-pilot-003"
PARTICIPANTS = ("pilot-a", "pilot-b")
SCOPES = (["docs/AI_HANDOVER.md"],)
FRESHNESS = timedelta(minutes=2)
MAX_WINDOW = timedelta(hours=2)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                 ensure_ascii=True).encode("ascii")).hexdigest()


def config_digest(envelope):
    """Canonical owner-pinned pilot configuration; not an authenticated grant."""
    return digest({k: envelope[k] for k in ("repository", "ref", "pilot", "scope",
                                          "window_start", "window_end")})


def validate_target(envelope):
    """Fixed ref/ID pairs; old generations cannot extend their recorded windows."""
    target = envelope["ref"], envelope["pilot"]
    p.require(envelope["repository"] == p.REPOSITORY and
              target in ((REF, PILOT), (NEXT_REF, NEXT_PILOT),
                         (REVIEW_REF, REVIEW_PILOT)), "wrong pilot target")
    start, end = (p.timestamp(envelope[k]) for k in ("window_start", "window_end"))
    cutoff = p.timestamp(LEGACY_END)
    second_end = p.timestamp(SECOND_END)
    p.require((target == (REF, PILOT) and end <= cutoff) or
              (target == (NEXT_REF, NEXT_PILOT) and cutoff <= start < end <= second_end) or
              (target == (REVIEW_REF, REVIEW_PILOT) and start >= second_end),
              "pilot generation outside allowed time")
    return target


def evaluate(envelope, now, approved_config_digest):
    """Public planner: v2/v3 releases must go through the terminal review gate."""
    return _evaluate(envelope, now, approved_config_digest, terminal_release=False)


def _evaluate(envelope, now, approved_config_digest, *, terminal_release):
    """Plan a single non-force successor or return HOLD/REVIEW, never execute it.

    All inputs are observations supplied by the caller, including time and review
    digest. No signature or chat identity is authenticated here.
    """
    p.require(isinstance(envelope, dict) and set(envelope) == {
        "repository", "ref", "pilot", "scope", "window_start", "window_end",
        "captured_at", "head_before", "head_after", "ledger", "operation",
        "actor", "preflight", "review_digest"}, "invalid envelope")
    ref, pilot_id = validate_target(envelope)
    p.require(config_digest(envelope) == approved_config_digest, "pilot configuration mismatch")
    p.require(envelope["scope"] in SCOPES, "out of pilot scope")
    scope = envelope["scope"]
    actor = envelope["actor"]
    p.require(actor in PARTICIPANTS, "not a pilot participant")
    operation = envelope["operation"]
    p.require(operation in ("acquire", "check", "release"), "operation outside pilot")
    start, end, observed = (p.timestamp(envelope[k]) for k in
                           ("window_start", "window_end", "captured_at"))
    current = p.timestamp(now)
    p.require(start < end <= start + MAX_WINDOW, "invalid pilot window")
    p.require(start <= observed <= current < end and current-observed <= FRESHNESS,
              "pilot inactive or stale observation")
    before, after = (p.sha(envelope[k]) for k in ("head_before", "head_after"))
    p.require(before == after, "ledger head moved")
    state = envelope["ledger"]
    ledger_time = r.validate(state)
    p.require(start <= ledger_time <= observed, "ledger outside observation")
    records = state["records"]
    p.require(len(records) <= 2 and state["version"] == len(records) +
              sum(q["status"] == "released" for q in records), "unexpected ledger history")
    seen = set()
    for q in records:
        a = q["actor"]
        p.require(a in PARTICIPANTS and a not in seen and q["id"] == a+"-lease"
                  and q["task"] == pilot_id and q["paths"] == scope
                  and q["status"] in ("held", "released")
                  and start <= p.timestamp(q["issued_at"]) < p.timestamp(q["expires_at"]) <= end,
                  "record outside pilot")
        seen.add(a)
    report = {"decision": "HOLD", "publication_authorized": False,
              "mutation_authorized": False, "advisory_only": True, "plan": None}
    key = actor+"-lease"
    if operation == "release":
        p.require(pilot_id == PILOT or terminal_release,
                  "v2/v3 release requires terminal PR review")
        p.require(envelope["preflight"] is None and envelope["review_digest"] is None,
                  "release takes no PR evidence")
        successor = r.transition(state, dict(op="release", id=key, actor=actor),
                                 now, state["version"])
    else:
        snapshot = envelope["preflight"]
        pf = p.evaluate(snapshot, current)
        p.require(p.timestamp(snapshot["captured_at"]) >= start and
                  set(scope).issubset(pf["scope"]), "preflight outside pilot scope")
        report["preflight"] = pf
        # Review is per exact snapshot AND ledger observation, not an authorization.
        review = digest({k: envelope[k] for k in envelope if k != "review_digest"})
        report["review_digest"] = review
        if pf["decision"] == "HOLD":
            return report
        if pf["decision"] == "REVIEW" and envelope["review_digest"] != review:
            report["decision"] = "REVIEW"
            return report
        if operation == "check":
            matched = r.check(state, now, key, actor, pf["base_sha"], scope)
            report["decision"] = matched["decision"]
            return report
        p.require(current+r.TTL <= end, "lease exceeds pilot window")
        successor = r.transition(state, dict(op="acquire", id=key, actor=actor,
            task=pilot_id, base_sha=pf["base_sha"], paths=scope), now, state["version"])
    report["decision"] = "PROPOSED_UPDATE"
    report["plan"] = {"repository": p.REPOSITORY, "ref": ref, "expected_sha": after,
                      "force": False, "config_digest": approved_config_digest, "ledger": successor,
                      "ledger_digest": digest(successor)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--config-digest", required=True, help="owner-supplied configuration digest")
    parser.add_argument("--at", help="synthetic replay only, not for active pilot")
    args = parser.parse_args()
    try:
        p.require(args.snapshot.stat().st_size <= 16*1024*1024, "snapshot too large")
        now = args.at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        result = evaluate(json.loads(args.snapshot.read_text(encoding="utf-8")), now, args.config_digest)
    except (OSError, ValueError, TypeError, KeyError) as error:
        result = {"decision": "HOLD", "error": str(error), "plan": None,
                  "publication_authorized": False, "mutation_authorized": False,
                  "advisory_only": True}
    print(json.dumps(result, indent=2))
    return {"HOLD": 3, "REVIEW": 2, "PROPOSED_UPDATE": 0, "RESERVATION_MATCH": 0}[result["decision"]]


if __name__ == "__main__":
    raise SystemExit(main())
