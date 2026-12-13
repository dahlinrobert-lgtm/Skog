"""Offline policy simulation only. No transport, authorization or live execution."""
from scripts.harvest_crs_response_evidence import require

def simulate(scope=None, attempts=()):
    # No caller-supplied scope can authorize real network access.
    if scope is None:
        require(not attempts)
        return {"simulated_attempts":0,"live_budget":0,"live_authorized":False}
    require(type(scope) is dict and set(scope)=={"synthetic","endpoint","layer","ids","budget"})
    require(scope["synthetic"] is True and scope["endpoint"]=="https://example.invalid/MapServer"
            and scope["layer"]=="0" and type(scope["budget"]) is int and scope["budget"]==2)
    ids=scope["ids"]
    require(type(ids) is list and 1<=len(ids)<=5 and all(type(i) is int and i>0 for i in ids)
            and ids==sorted(set(ids)))
    require(type(attempts) in (list,tuple) and len(attempts)<=2)
    failed=False
    for index,attempt in enumerate(attempts):
        require(not failed and type(attempt) is dict and set(attempt)==
                {"endpoint","layer","ids","format","outSR","result"})
        require(attempt["endpoint"]==scope["endpoint"] and attempt["layer"]==scope["layer"]
                and attempt["ids"]==ids and all(type(i) is int for i in attempt["ids"])
                and attempt["format"]==("json","geojson")[index]
                and type(attempt["outSR"]) is int and attempt["outSR"]==4326
                and attempt["result"] in ("success","failure"))
        failed=attempt["result"]=="failure"
    return {"simulated_attempts":len(attempts),"live_budget":0,"live_authorized":False,
            "synthetic_pair_complete":len(attempts)==2 and not failed}
