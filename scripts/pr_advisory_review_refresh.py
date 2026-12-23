"""Offline v3 review refresh: separate approval age from observation freshness.

No network, authentication, durable receipt, mutation or publication authority.
The separately supplied pin binds the entire original review packet, including
its original observation times. Only capture timestamps may change, and the
existing gates must independently validate both observations.
"""
import argparse
import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from scripts import pr_advisory_pilot as pilot
from scripts import pr_advisory_release_review as terminal
from scripts import pr_conflict_preflight as p
from scripts.pr_post_publication_review import _unique_pairs, _invalid_constant

REVIEW_AGE = timedelta(minutes=15)


def _parts(packet):
    p.require(type(packet) is dict and set(packet) == {
        "kind", "main_before", "main_after", "evidence"}, "invalid refresh packet")
    kind, evidence = packet["kind"], packet["evidence"]
    p.require(kind in ("reservation", "terminal_release") and type(evidence) is dict,
              "unknown review kind")
    main = p.sha(packet["main_before"])
    p.require(p.sha(packet["main_after"]) == main, "main moved during observation")
    if kind == "reservation":
        env = evidence
        p.require(env["operation"] in ("acquire", "check"), "wrong reservation operation")
        snapshot = env["preflight"]
        p.require(type(snapshot) is dict and snapshot["main_before"] == main
                  and snapshot["main_after"] == main, "preflight main mismatch")
        times = (env["captured_at"], snapshot["captured_at"])
    else:
        env = evidence["pilot"]
        p.require(env["operation"] == "release", "terminal release only")
        times = (env["captured_at"], evidence["observation"]["captured_at"])
    p.require(pilot.validate_target(env) == (pilot.REVIEW_REF, pilot.REVIEW_PILOT),
              "refresh only supported for v3")
    p.require(env["review_digest"] is None, "embedded review pin not allowed")
    parsed = tuple(p.timestamp(t) for t in times)
    p.require(all(p.timestamp(env["window_start"]) <= t for t in parsed),
              "capture outside pilot window")
    return kind, evidence, parsed


def _check_times(times, now):
    current = p.timestamp(now)
    p.require(all(t <= current and current-t <= pilot.FRESHNESS for t in times),
              "stale or future technical observation")


def _semantic(packet):
    """Remove only designated capture times, not PR or ledger state timestamps."""
    result = copy.deepcopy(packet)
    e = result["evidence"]
    if result["kind"] == "reservation":
        del e["captured_at"]
        del e["preflight"]["captured_at"]
    else:
        del e["pilot"]["captured_at"]
        del e["observation"]["captured_at"]
    return pilot.digest(result)


def _review(packet, now, config_pin, binding_pin):
    kind, evidence, times = _parts(packet)
    _check_times(times, now)
    if kind == "reservation":
        p.require(binding_pin is None, "unexpected terminal binding pin")
        result = pilot.evaluate(evidence, now, config_pin)
    else:
        p.require(binding_pin is not None, "missing terminal binding pin")
        result = terminal.evaluate(evidence, now, config_pin, binding_pin)
    if result["decision"] == "REVIEW":
        result["underlying_review_digest"] = result["review_digest"]
        result["review_digest"] = pilot.digest(packet)
    return result


def evaluate(current, now, config_pin, *, previous=None, review_pin=None, binding_pin=None):
    """Initial review or bounded refreshed review of the exact prior packet.

    Approval expires 15 min after the oldest original capture (not after a
    client-supplied approval clock). A new packet is always <=2 min old.
    All comparisons use complete canonical JSON except designated capture times.
    """
    fresh = _review(current, now, config_pin, binding_pin)
    if previous is None and review_pin is None:
        return fresh
    p.require(previous is not None and review_pin is not None, "missing original review or pin")
    p.require(pilot.digest(previous) == review_pin, "original review pin mismatch")
    _, _, old_times = _parts(previous)
    kind, evidence, new_times = _parts(current)
    instant = p.timestamp(now)
    p.require(all(t <= instant and instant-t <= REVIEW_AGE for t in old_times),
              "original review expired or future")
    p.require(all(before <= after for before, after in zip(old_times, new_times)),
              "refreshed capture precedes original")
    p.require(_semantic(previous) == _semantic(current), "review evidence changed")
    old_now = max(old_times).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = _review(previous, old_now, config_pin, binding_pin)
    p.require(old["decision"] == "REVIEW" and old["review_digest"] == review_pin,
              "original packet did not require this review")
    # Any newly calculated HOLD or changed classification is non-overridable.
    p.require(fresh["decision"] == "REVIEW" and
              old.get("preflight") == fresh.get("preflight"),
              "fresh gate no longer matches reviewed decision")
    if kind == "reservation":
        approved = dict(evidence, review_digest=fresh["underlying_review_digest"])
        result = pilot.evaluate(approved, now, config_pin)
    else:
        result = terminal.evaluate(evidence, now, config_pin, binding_pin,
                                   fresh["underlying_review_digest"])
    # The base gates remain the sole producers of inert plans.
    result["original_review_digest"] = review_pin
    result["refreshed_review_digest"] = fresh["review_digest"]
    result["review_valid_until"] = (min(old_times)+REVIEW_AGE).strftime("%Y-%m-%dT%H:%M:%SZ")
    result["observation_valid_until"] = (min(new_times)+pilot.FRESHNESS).strftime("%Y-%m-%dT%H:%M:%SZ")
    return result


def _load(path):
    p.require(path.stat().st_size <= 16*1024*1024, "packet too large")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_pairs,
                      parse_constant=_invalid_constant)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--config-digest", required=True)
    parser.add_argument("--review-digest")
    parser.add_argument("--binding-digest")
    parser.add_argument("--at", help="offline replay only")
    args = parser.parse_args()
    try:
        now = args.at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        result = evaluate(_load(args.current), now, args.config_digest,
                          previous=_load(args.previous) if args.previous else None,
                          review_pin=args.review_digest, binding_pin=args.binding_digest)
    except (OSError, ValueError, TypeError, KeyError) as error:
        result = dict(decision="HOLD", error=str(error), plan=None, advisory_only=True,
                      mutation_authorized=False, publication_authorized=False,
                      merge_authorized=False)
    print(json.dumps(result, indent=2))
    return {"HOLD":3,"REVIEW":2,"PROPOSED_UPDATE":0,"RESERVATION_MATCH":0}[result["decision"]]


if __name__ == "__main__":
    raise SystemExit(main())
