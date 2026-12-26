"""T1G: exact finite posterior over four binary synthetic subcells."""
from dataclasses import dataclass
from itertools import product
from math import exp, isfinite, log
from random import Random
from statistics import mean

MAPS = tuple(product((0, 1), repeat=4))
SUPPORTS = ((.25, .25, .25, .25), (.5, .5, 0., 0.),
            (.5, 0., .5, 0.), (.6, .2, .1, .1))
SIGMA = .055
MODELS = ("uniform", "ortho", "laser", "naive")
SCENARIOS = ("clean", "anchor_only", "masked", "conflict", "shared_wrong",
             "shared_wrong_ambiguous", "hidden_shift", "hidden_change", "declared_unstable",
             "weak_temporal", "missing_anchor")


@dataclass(frozen=True)
class Case:
    values: tuple[float | None, ...]
    ortho: tuple[float, ...]
    laser: tuple[float, ...]
    stable: bool = True
    temporal_eligible: bool = True


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def rotate(x):
    return (x[2],x[0],x[3],x[1])


def area(x):
    return sum(x)/4


def likelihood(values, x):
    return -.5*sum(((v-dot(a,x))/SIGMA)**2 for a,v in zip(SUPPORTS,values)
                   if v is not None)


def prior_log(x, probs):
    return sum(log(p if bit else 1-p) for bit,p in zip(x,probs))


def posterior(case, model):
    if model not in MODELS:
        raise ValueError("unknown model")
    weights = []
    for x in MAPS:
        w = likelihood(case.values,x)
        if model in ("ortho","laser","naive"):
            w += prior_log(x, case.ortho if model != "laser" else case.laser)
        if model == "naive":
            w += prior_log(x,case.laser)
        weights.append(w)
    peak=max(weights)
    weights=[exp(v-peak) for v in weights]
    total=sum(weights)
    return tuple(v/total for v in weights)


def quantile_area(probs, q):
    c=0.
    for a in (0.,.25,.5,.75,1.):
        c+=sum(p for x,p in zip(MAPS,probs) if area(x)==a)
        if c>=q:
            return a
    return 1.


def describe(probs):
    i=max(range(len(MAPS)),key=probs.__getitem__)
    return {"map":MAPS[i],"confidence":probs[i],
            "cells":tuple(sum(p*x[j] for x,p in zip(MAPS,probs)) for j in range(4)),
            "interval":(quantile_area(probs,.05),quantile_area(probs,.95))}


def infer(case):
    if len(case.values)!=4 or len(case.ortho)!=4 or len(case.laser)!=4:
        raise ValueError("expected four supports and four prior cells")
    if any(v is not None and not isfinite(v) for v in case.values):
        raise ValueError("nonfinite observation")
    if any(not isfinite(p) or not 0<p<1 for p in case.ortho+case.laser):
        raise ValueError("invalid prior")
    if case.values[0] is None:
        return {"decision":"missing_anchor","anchor":None}
    models={m:describe(posterior(case,m)) for m in MODELS}
    intervals=[v["interval"] for v in models.values()]
    union=(min(i[0] for i in intervals),max(i[1] for i in intervals))
    ll=[likelihood(case.values,x) for x in MAPS]
    # Relative likelihood >= .05 is an illustrative ambiguity set, not a CI.
    plausible=tuple(x for x,l in zip(MAPS,ll) if l>=max(ll)+log(.05))
    candidate=models["uniform"]["map"]
    max_res=max(abs(v-dot(a,candidate))/SIGMA for a,v in zip(SUPPORTS,case.values)
                if v is not None)
    if not case.stable:
        decision="unstable"
    elif not case.temporal_eligible:
        decision="weak_temporal"
    elif len(plausible)!=1:
        decision="likelihood_ambiguous"
    elif max_res>3:
        decision="residual"
    elif any(m["map"]!=candidate or m["confidence"]<.8 for m in models.values()):
        decision="prior_sensitive"
    elif not any(candidate):
        decision="no_positive_map"
    else:
        decision="synthetic_detail"
    # Alternative orientation: likelihood is exactly invariant to simultaneous
    # rotation of the truth map and all auxiliary supports (anchor unchanged).
    # Under unverified orientation require the same map in both hypotheses.
    orientation_detail = (candidate if decision=="synthetic_detail" and
                          rotate(candidate)==candidate else None)
    # Diagnostic posteriors even when gate abstains; no claimed customer map.
    return {"decision":decision,"anchor":case.values[0],"models":models,
            "area_envelope":union,"plausible_count":len(plausible),
            "detail":candidate if decision=="synthetic_detail" else None,
            "orientation_detail":orientation_detail}


def make_case(seed, scenario, truth, repeat):
    rng=Random(seed*1000+repeat)
    noise=[rng.gauss(0,SIGMA) for _ in SUPPORTS]
    wrong=tuple(1-b for b in truth)
    # Optimistic oracle-like template correlation in clean case, not measured.
    ortho=truth
    laser=truth
    if scenario=="conflict":
        laser=wrong
    if scenario in ("shared_wrong","shared_wrong_ambiguous"):
        ortho=laser=wrong
    rotated=rotate(truth)
    alternate=rotated if scenario in ("hidden_shift","hidden_change") else truth
    values=[dot(a,truth if i==0 else alternate)+noise[i]
            for i,a in enumerate(SUPPORTS)]
    if scenario=="hidden_change":
        # First auxiliary is before change, others after change; anchor before.
        values[1]=dot(SUPPORTS[1],truth)+noise[1]
    if scenario in ("anchor_only","shared_wrong_ambiguous"):
        values[1:]=[None]*3
    if scenario=="masked":
        values[2:]=[None]*2
    if scenario=="missing_anchor":
        values[0]=None
    return Case(tuple(values),tuple(.9 if b else .1 for b in ortho),
                tuple(.9 if b else .1 for b in laser),
                scenario!="declared_unstable",scenario!="weak_temporal")


def sweep():
    rows=[]
    for seed in (1901,1902):
        for scenario in SCENARIOS:
            for truth in MAPS:
                for rep in range(8):
                    case=make_case(seed,scenario,truth,rep)
                    rows.append((scenario,truth,infer(case)))
    return rows


def metrics(rows):
    observed=[(t,r) for _,t,r in rows if r["anchor"] is not None]
    accepted=[(t,r) for t,r in observed if r["detail"] is not None]
    orientation=[(t,r) for t,r in observed if r["orientation_detail"] is not None]
    d={"orientation_accepted":len(orientation),
       "orientation_wrong":sum(t!=r["orientation_detail"] for t,r in orientation),
       "n":len(rows),"observed":len(observed),"accepted":len(accepted),
       "wrong_detail":sum(t!=r["detail"] for t,r in accepted),
       "null_detail":sum(not any(t) for t,r in accepted),
       "decisions":{k:sum(r["decision"]==k for _,_,r in rows)
                    for k in sorted({r["decision"] for _,_,r in rows})}}
    if not observed:
        return d
    d["anchor_mae"]=round(mean(abs(r["anchor"]-area(t)) for t,r in observed),6)
    d["envelope_coverage"]=sum(r["area_envelope"][0]<=area(t)<=r["area_envelope"][1]
                              for t,r in observed)
    d["envelope_width"]=round(mean(r["area_envelope"][1]-r["area_envelope"][0]
                                  for t,r in observed),6)
    for m in MODELS:
        desc=[(t,r["models"][m]) for t,r in observed]
        confident=[(t,v) for t,v in desc if v["confidence"]>=.8]
        d[m]={"mse":round(mean(mean((p-b)**2 for p,b in zip(v["cells"],t))
                               for t,v in desc),6),
              "interval_coverage":sum(v["interval"][0]<=area(t)<=v["interval"][1]
                                      for t,v in desc),
              "interval_width":round(mean(v["interval"][1]-v["interval"][0]
                                          for t,v in desc),6),
              "confident":len(confident),
              "wrong_confident":sum(t!=v["map"] for t,v in confident)}
    return d


if __name__=="__main__":
    rows=sweep()
    print("ALL",metrics(rows))
    for scenario in SCENARIOS:
        print(scenario,metrics([r for r in rows if r[0]==scenario]))
