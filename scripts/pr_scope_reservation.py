"""Synthetic, offline reservation model. No GitHub writes or identity authentication."""
from copy import deepcopy
from datetime import timedelta
import re

from scripts.pr_conflict_preflight import paths, require, sha, timestamp

TTL = timedelta(minutes=30)
MAX_RECORDS = 1000


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value),
            "invalid identifier")
    return value


def canonical_paths(values):
    result = paths(values)
    require(len(result) <= 100, "scope too large")
    lowered = {p.casefold() for p in result}
    require(len(lowered) == len(result), "ambiguous casing")
    return sorted(result)


def overlap(a, b):
    # Also refuse case aliases and file/directory replacement ambiguity.
    return any(x == y or x.startswith(y + "/") or y.startswith(x + "/")
               for x in (p.casefold() for p in a)
               for y in (p.casefold() for p in b))


def utc(value):
    return timestamp(value)


def fmt(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def validate(state):
    require(isinstance(state, dict) and set(state) == {"version", "as_of", "records"},
            "invalid ledger")
    require(type(state["version"]) is int and state["version"] >= 0, "bad version")
    observed = utc(state["as_of"])
    records = state["records"]
    require(isinstance(records, list) and len(records) <= MAX_RECORDS, "bad records")
    ids = set()
    live = []
    for r in records:
        require(isinstance(r, dict) and set(r) == {"id", "task", "actor", "base_sha",
                "paths", "issued_at", "expires_at", "status"}, "bad record")
        key = identifier(r["id"])
        require(key not in ids, "duplicate reservation")
        ids.add(key)
        identifier(r["task"])
        identifier(r["actor"])
        sha(r["base_sha"])
        scope = canonical_paths(r["paths"])
        require(scope == r["paths"], "noncanonical scope")
        issued, expires = utc(r["issued_at"]), utc(r["expires_at"])
        require(issued <= observed and expires == issued + TTL, "invalid lease time")
        require(r["status"] in ("held", "released", "revoked"), "invalid status")
        if r["status"] == "held":
            require(not any(overlap(scope, other) for other in live), "conflicting ledger")
            live.append(scope)
    return observed


def empty(now):
    utc(now)
    return {"version": 0, "as_of": now, "records": []}


def transition(state, request, now, expected_version, *, owner_review=False):
    """Plan one successor; caller must use an atomic expected-head commit.

    owner_review is a synthetic test flag, NOT authentication or a live grant.
    No clock/source is contacted. A rejected proposal never changes state.
    """
    observed = validate(state)
    current = utc(now)
    require(current >= observed, "clock moved backwards")
    require(type(expected_version) is int and expected_version == state["version"],
            "stale version")
    require(type(owner_review) is bool, "bad review flag")
    require(isinstance(request, dict), "bad request")
    op = request.get("op")
    common = {"op", "id", "actor"}
    require(op in ("acquire", "renew", "release", "revoke"), "unknown operation")
    required = common | ({"task", "base_sha", "paths"} if op == "acquire"
                         else {"base_sha"} if op == "renew" else set())
    require(set(request) == required, "bad request fields")
    key, actor = identifier(request["id"]), identifier(request["actor"])
    if op != "revoke":
        require(not owner_review, "unexpected owner review")
    proposal = deepcopy(state)
    records = proposal["records"]
    record = next((r for r in records if r["id"] == key), None)
    if op == "acquire":
        require(record is None and len(records) < MAX_RECORDS, "id reuse or ledger full")
        task = identifier(request["task"])
        base = sha(request["base_sha"])
        scope = canonical_paths(request["paths"])
        require(not any(r["status"] == "held" and overlap(scope, r["paths"])
                        for r in records), "scope reserved or expired pending review")
        records.append(dict(id=key, actor=actor, task=task, base_sha=base, paths=scope,
                            issued_at=now, expires_at=fmt(current + TTL), status="held"))
    else:
        require(record is not None and record["status"] == "held", "reservation not held")
        if op == "revoke":
            require(owner_review, "owner review required")
            record["status"] = "revoked"
        else:
            require(record["actor"] == actor, "not matching actor")
            if op == "release":
                record["status"] = "released"
            else:
                require(current < utc(record["expires_at"]), "expired: review before reuse")
                require(sha(request["base_sha"]) == record["base_sha"], "base changed")
                record["issued_at"] = now
                record["expires_at"] = fmt(current + TTL)
    proposal["version"] += 1
    proposal["as_of"] = now
    validate(proposal)
    return proposal


def check(state, now, reservation_id, actor, base_sha, candidate_paths):
    """Advisory verdict only; existing PR preflight and owner review still required."""
    observed = validate(state)
    current = utc(now)
    require(current >= observed, "clock moved backwards")
    key, actor, base = identifier(reservation_id), identifier(actor), sha(base_sha)
    scope = canonical_paths(candidate_paths)
    r = next((r for r in state["records"] if r["id"] == key), None)
    ok = bool(r and r["status"] == "held" and r["actor"] == actor and
              r["base_sha"] == base and current < utc(r["expires_at"]) and
              r["paths"] == scope)
    return {"decision": "RESERVATION_MATCH" if ok else "HOLD",
            "publication_authorized": False, "ledger_version": state["version"]}
