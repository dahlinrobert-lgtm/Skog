"""T1B: bounded invented reference geometry; no actual imagery or providers."""
from dataclasses import dataclass
from itertools import product
from random import Random
import json

DEV_SEEDS = (701, 702)
EVAL_SEEDS = (901, 902)
AGES = (0, 1, 3)  # synthetic corruption steps, NOT years
GATES = tuple(product(AGES, (0.05, 0.15, 0.30)))
MIN_SIGNAL = 0.05
MIN_DEV_COVERAGE = 0.25


@dataclass(frozen=True)
class Input:
    side: int
    age: int
    prior: tuple
    before: float | None
    after: float | None
    contrast: float


@dataclass(frozen=True)
class Case:
    features: Input
    truth: tuple
    shape: str
    loss: int
    pattern: str
    noise: float
    bias: float
    seed: int


def synthetic_case(side, shape, loss, pattern, age, contrast, noise, bias,
                   masked, seed):
    if side not in (10, 20) or age not in AGES or loss not in (0, 5, 20, 40):
        raise ValueError("outside fixed synthetic scope")
    rng = Random(seed)
    cells = tuple(product(range(side), repeat=2))
    n = len(cells)
    masks = {
        "edge": lambda x,y: x >= side//4,
        "diagonal": lambda x,y: x+y >= side//2,
        "islands": lambda x,y: (x//2+y//2) % 4 != 0,
        "dense": lambda x,y: True,
    }
    pre = tuple(int(masks[shape](*p)) for p in cells)
    indices = [i for i,v in enumerate(pre) if v]
    if pattern == "diffuse":
        rng.shuffle(indices)
    elif pattern == "cluster":
        indices.sort(key=lambda i: (sum((k-(side-1)/2)**2 for k in cells[i]),i))
    else:
        raise ValueError("unknown pattern")
    removed = set(indices[:n*loss//100])
    if len(removed) != n*loss//100:
        raise ValueError("not enough synthetic crown area")
    truth = tuple(int(i in removed) for i in range(n))
    # Independent reference corruption, no use of post-event truth.
    prior = list(pre)
    for i in Random(seed+10000).sample(range(n), n*age//10):
        prior[i] = 1-prior[i]
    # Both estimators receive the same invented known contrast. Isolates
    # geometry allocation, NOT cross-spectral estimation or real radiometry.
    nrng = Random(seed+20000)
    before = 0.25+contrast*sum(pre)/n+nrng.gauss(0,noise)
    after = 0.25+contrast*(sum(pre)-sum(truth))/n+nrng.gauss(0,noise)+bias
    if masked:
        before = after = None
    return Case(Input(side,age,tuple(prior),before,after,contrast),
                truth,shape,loss,pattern,noise,bias,seed)


def cases(seeds):
    for args in product((10,20),("edge","diagonal","islands","dense"),
                        (0,5,20,40),("cluster","diffuse"),AGES,
                        (0.10,0.30),(0.0,0.01),(0.0,0.02),(False,True),seeds):
        yield synthetic_case(*args)


def estimate(inp):
    if inp.before is None or inp.after is None:
        return None
    return min(1.0,max(0.0,(inp.before-inp.after)/inp.contrast))


def discrepancy(inp):
    if inp.before is None:
        return None
    observed = min(1.0,max(0.0,(inp.before-0.25)/inp.contrast))
    return abs(observed-sum(inp.prior)/len(inp.prior))


def allocate(fraction,prior):
    """Equal mass within prior crowns, then spread excess outside; no ranking
    within a group, all values in [0,1], sum = fraction*N."""
    n = len(prior)
    crown = sum(prior)
    mass = fraction*n
    in_mass = min(mass,crown)
    in_value = in_mass/crown if crown else 0
    out_value = (mass-in_mass)/(n-crown) if crown<n else 0
    return tuple(in_value if v else out_value for v in prior)


def predict(inp,gate):
    fraction = estimate(inp)
    if fraction is None:
        return None,None,None,"masked"
    uniform = (fraction,)*len(inp.prior)
    guided = allocate(fraction,inp.prior)
    if fraction < MIN_SIGNAL:
        return uniform,guided,uniform,"weak_signal"
    if gate is None:
        return uniform,guided,uniform,"prior_rejected"
    if inp.age <= gate[0] and discrepancy(inp) <= gate[1]:
        return uniform,guided,guided,"prior_used"
    return uniform,guided,uniform,"prior_rejected"


def mse(scores,truth):
    return sum((s-t)**2 for s,t in zip(scores,truth,strict=True))/len(truth)


def features_and_errors(case):
    u,g,_,reason = predict(case.features,None)
    if u is None:
        return None
    return (estimate(case.features),discrepancy(case.features),
            mse(u,case.truth),mse(g,case.truth))


def calibrate(development):
    """Fixed candidate grid, dev only, maximum total policy gain with
    at least 25% of signal-bearing dev rows accepting the prior."""
    counts = {gate:[0,0.0] for gate in GATES}
    eligible=0
    for case in development:
        if case.seed not in DEV_SEEDS:
            raise ValueError("evaluation seed cannot calibrate")
        values=features_and_errors(case)
        if values is None or values[0] < MIN_SIGNAL:
            continue
        eligible+=1
        _,diff,u,g=values
        for gate in GATES:
            if case.features.age<=gate[0] and diff<=gate[1]:
                counts[gate][0]+=1
                counts[gate][1]+=u-g
    candidates=[gate for gate,(n,gain) in counts.items()
                if eligible and n/eligible>=MIN_DEV_COVERAGE and gain>0]
    # No positive dev gain or coverage -> no prior at all.
    best=max(candidates,key=lambda k:(counts[k][1],counts[k][0],-k[0],-k[1]),
             default=None)
    return best,eligible,counts


def summarize(evaluation,gate):
    groups={}
    for case in evaluation:
        if case.seed not in EVAL_SEEDS:
            raise ValueError("development seed cannot enter evaluation")
        inp=case.features
        u,g,p,reason=predict(inp,gate)
        keys=("all",f"age_{inp.age}",f"support_{inp.side}",
              f"contrast_{inp.contrast}",f"noise_{case.noise}",f"bias_{case.bias}",
              f"shape_{case.shape}",f"pattern_{case.pattern}")
        for key in keys:
            d=groups.setdefault(key,dict(n=0,masked=0,weak_signal=0,prior_rejected=0,
                prior_used=0,valid=0,area_error=0.,uniform=0.,guided=0.,policy=0.,
                accepted_uniform=0.,accepted_guided=0.))
            d["n"]+=1
            d[reason]+=1
            if u is None: continue
            d["valid"]+=1
            d["area_error"]+=abs(estimate(inp)-sum(case.truth)/len(case.truth))
            eu,eg,ep=(mse(s,case.truth) for s in (u,g,p))
            d["uniform"]+=eu; d["guided"]+=eg; d["policy"]+=ep
            if reason=="prior_used":
                d["accepted_uniform"]+=eu; d["accepted_guided"]+=eg
    for d in groups.values():
        for key in ("area_error","uniform","guided","policy"):
            d[key]=round(d[key]/d["valid"],6) if d["valid"] else None
        for key in ("accepted_uniform","accepted_guided"):
            d[key]=round(d[key]/d["prior_used"],6) if d["prior_used"] else None
    return groups


def run():
    gate,eligible,candidates=calibrate(cases(DEV_SEEDS))
    return {"synthetic_only":True,"gate":gate,"dev_eligible":eligible,
            "dev_candidates":[[list(g),n,round(gain,6)]
                              for g,(n,gain) in candidates.items()],
            "evaluation":summarize(cases(EVAL_SEEDS),gate)}


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
