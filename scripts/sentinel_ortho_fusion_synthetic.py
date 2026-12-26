"""Invented 1 m canopy fields; no file, provider, or network input."""
from collections import defaultdict
from itertools import product
from random import Random
import json

SIZE = 40
TILE = tuple((x, y) for y in range(10, 30) for x in range(10, 30))
THRESHOLD = 0.05  # illustrative, not calibrated


def support(x, y, side, shift=0, blur=False):
    """Finite weighted footprint; 1 m shift in x, optional 3-tap smoothing."""
    kernel = ((0, 1),) if not blur else ((-1, 1), (0, 2), (1, 1))
    weights = defaultdict(int)
    for i, j in product(range(x, x + side), range(y, y + side)):
        for (dx, wx), (dy, wy) in product(kernel, repeat=2):
            p = (i + dx + shift, j + dy)
            if not all(0 <= k < SIZE for k in p):
                raise ValueError("footprint outside synthetic field")
            weights[p] += wx * wy
    total = sum(weights.values())
    return {p: w / total for p, w in weights.items()}


def mean(field, weights):
    return sum(field[p] * w for p, w in weights.items())


def field(percent, pattern, contrast, seed):
    if percent not in (0, 5, 10, 20, 40):
        raise ValueError("unsupported loss")
    rng = Random(seed)
    # A stable vertical crown/opening edge crosses evaluation tile.
    before = {(x, y): int(x >= 14) for x, y in product(range(SIZE), repeat=2)}
    signature = {p: (0.2 if contrast == "uniform" else
                     (0.10 if p[0] < 20 else 0.30)) for p in before}
    if contrast not in ("uniform", "mixed"):
        raise ValueError("unsupported contrast")
    candidates = [p for p in TILE if before[p]]
    if pattern == "cluster":
        candidates.sort(key=lambda p: ((p[0]-19.5)**2 + (p[1]-19.5)**2, p))
    elif pattern == "diffuse":
        rng.shuffle(candidates)
    else:
        raise ValueError("unsupported pattern")
    removed = set(candidates[:percent * 4])
    after = {p: v * int(p not in removed) for p, v in before.items()}
    return before, after, signature


def estimate(drop, contrast):
    """No access to after truth; mask is represented by None."""
    if drop is None or contrast is None or contrast <= 0:
        return None
    return min(1.0, max(0.0, drop / contrast))


def observation(before, after, signature, x, y, side, shift, blur, noise, rng, masked, stale):
    nominal = support(x, y, side)
    first, second = support(x, y, side, blur=blur), support(x, y, side, shift, blur)
    # Invented reflectance: opening=0.25, crown=opening+local contrast.
    r0 = {p: 0.25 + before[p]*signature[p] for p in before}
    r1 = {p: 0.25 + after[p]*signature[p] for p in after}
    truth = mean(before, nominal) - mean(after, nominal)
    drop = None if masked else mean(r0, first)-mean(r1, second)+rng.gauss(0, noise)
    # Guided proxy assumes known prior contrast of crowns, not actual ortho SWIR.
    # Stale proxy deliberately reverses horizontal contrast pattern.
    crown = sum(w*before[p] for p, w in nominal.items())
    proxy = (sum(w*before[p]*signature[(SIZE-1-p[0],p[1]) if stale else p]
                 for p,w in nominal.items()) / crown if crown else None)
    a, b = estimate(drop, 0.2), estimate(drop, proxy)
    return truth, a, b


def sweep():
    # Fixed independent generated seeds. Paired observations for both estimators.
    for loss, pattern, contrast, sigma, shift, blur, stale, cloud, seed in product(
            (0,5,10,20,40), ("cluster","diffuse"), ("uniform","mixed"),
            (0.0,0.02), (0,1), (False,True), (False,True), (False,True), (101,202)):
        before, after, signatures = field(loss, pattern, contrast, seed)
        for side in (10,20):
            rng = Random(seed + side)
            for x,y in product(range(10,30,side),repeat=2):
                masked = cloud and x == 10 and y == 10
                truth,a,b = observation(before,after,signatures,x,y,side,shift,blur,
                                         sigma,rng,masked,stale)
                yield (side,stale,contrast,shift,blur,sigma,cloud,loss,truth,a,b)


def summarize(rows):
    buckets = defaultdict(lambda: {"n":0,"paired":0,"abstain_a":0,"abstain_b":0,
        "error_a":0.0,"error_b":0.0,"negative_a":0,"negative_b":0,
        "fp_a":0,"fp_b":0,"positive_a":0,"positive_b":0,"tp_a":0,"tp_b":0})
    for side,stale,contrast,shift,blur,sigma,cloud,loss,truth,a,b in rows:
        key = (side, "all")
        subgroup = (side, "stale" if stale else "fresh")
        for group in (key,subgroup):
            d=buckets[group]; d["n"]+=1
            if a is None: d["abstain_a"]+=1
            if b is None: d["abstain_b"]+=1
            if a is None or b is None: continue
            d["paired"]+=1
            for name,value in (("a",a),("b",b)):
                d["error_"+name]+=abs(value-truth)
                if truth <= 1e-12:
                    d["negative_"+name]+=1
                    d["fp_"+name]+=value>=THRESHOLD
                elif truth >= THRESHOLD-1e-12:
                    d["positive_"+name]+=1
                    d["tp_"+name]+=value>=THRESHOLD
    for d in buckets.values():
        for name in ("a","b"):
            err=d.pop("error_"+name)
            d["mae_"+name]=round(err/d["paired"],6) if d["paired"] else None
    return {f"{side}m_{kind}":d for (side,kind),d in sorted(buckets.items())}


def ambiguous_pair():
    """Two distinct loss maps, same prior and identical 10/20 m box means."""
    before = {(x,y):1 for x,y in product(range(SIZE),repeat=2)}
    a,b = before.copy(),before.copy()
    a[(11,11)] = 0
    b[(12,12)] = 0
    measurements = []
    for side in (10,20):
        w = support(10,10,side)
        measurements.append((mean(a,w),mean(b,w)))
    return a!=b, measurements


if __name__ == "__main__":
    print(json.dumps({"synthetic_only":True,"metrics":summarize(sweep()),
                      "ambiguity":ambiguous_pair()},indent=2,sort_keys=True))
