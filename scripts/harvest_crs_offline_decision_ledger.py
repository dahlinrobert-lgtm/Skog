"""Synthetic-only immutable decision-ledger replay. Never an authorization service."""
import hashlib
import json
from scripts.harvest_crs_response_evidence import require, unique

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def validate_request(request):
    require(type(request) is dict and set(request)=={"synthetic","endpoint","layer","ids","formats","outSR","max_attempts"})
    require(request["synthetic"] is True and request["endpoint"]=="https://example.invalid/MapServer"
            and request["layer"]=="0" and request["formats"]==["json","geojson"]
            and type(request["outSR"]) is int and request["outSR"]==4326
            and type(request["max_attempts"]) is int and request["max_attempts"]==2)
    ids=request["ids"]
    require(type(ids) is list and 1<=len(ids)<=5 and all(type(v) is int and v>0 for v in ids)
            and ids==sorted(set(ids)))
    return digest(request)

def replay(request, decision, events):
    request_hash=validate_request(request)
    require(type(decision) is dict and set(decision)=={"request_sha256","decision_id","owner_decision","synthetic"})
    require(decision["synthetic"] is True and decision["owner_decision"] in ("deny","approve")
            and type(decision["decision_id"]) is str and 1<=len(decision["decision_id"])<=64
            and decision["decision_id"].isascii() and decision["decision_id"].isalnum()
            and type(decision["request_sha256"]) is str and decision["request_sha256"]==request_hash)
    require(type(events) is list and len(events)<=3)
    seen=set()
    state="unconsumed"
    for event in events:
        require(type(event) is dict and set(event)=={"sequence","kind","decision_id","request_sha256"})
        require(type(event["sequence"]) is int and event["sequence"]==len(seen)+1)
        require(event["decision_id"]==decision["decision_id"] and event["request_sha256"]==request_hash)
        kind=event["kind"]
        require(type(kind) is str and kind in ("consume","stop"))
        require(state=="unconsumed" and kind=="consume" or state=="consumed" and kind=="stop")
        require(kind not in seen)
        seen.add(kind)
        state="consumed" if kind=="consume" else "stopped"
    if decision["owner_decision"]=="deny":
        require(not events)
    return {"schema_version":1,"request_sha256":request_hash,
            "synthetic_decision_replay_state":state,"synthetic_decision_approved":decision["owner_decision"]=="approve",
            "authentic_owner_verified":False,"durable_replay_protection":False,
            "live_budget":0,"live_authorized":False,"source_attested":False,
            "historical_crs_verified":False,"serving_approved":False}
