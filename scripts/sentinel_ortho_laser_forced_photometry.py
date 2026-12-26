"""T1C: invented two-object forward model, not satellite/LiDAR measurements."""
from dataclasses import dataclass
from itertools import product
from random import Random
from math import sqrt
import json

DEV = (1101, 1102)
EVAL = (1301, 1302)
CELLS = tuple(product(range(20), repeat=2))
PIXELS = tuple(tuple(i for i,(x,y) in enumerate(CELLS)
                     if x//10==a and y//10==b)
               for a,b in product(range(2),repeat=2))
GATES = tuple(product((.02,.15),(.10,.25),(.20,.50)))
RESIDUAL_LIMIT = .10
MODES = ("ortho","laser","fusion")


@dataclass(frozen=True)
class Input:
    pre: tuple
    drop: tuple
    ortho: tuple
    laser: tuple


@dataclass(frozen=True)
class Case:
    inp: Input
    truth: tuple
    shape: str
    event: tuple
    ortho_error: int
    laser_error: int
    bias: int
    noise: float
    masked: int
    seed: int


def corrupt(labels, pct, seed):
    rng=Random(seed)
    result=list(labels)
    for i in rng.sample(range(len(labels)),len(labels)*pct//100):
        result[i]=rng.choice(tuple(x for x in (0,1,2) if x!=result[i]))
    return tuple(result)


def make_case(shape,event,oe,le,bias,noise,masked,seed):
    def label(x,y):
        if (x+y)%5==0:
            return 0
        if shape=="split":
            return 1 if x<10 else 2
        if shape=="diagonal":
            return 1 if x+y<19 else 2
        if shape=="mixed":
            return 1 if x%2==0 else 2
        raise ValueError("unknown shape")
    labels=tuple(label(x,y) for x,y in CELLS)
    truth=[0]*len(labels)
    rng=Random(seed)
    for group,rate in enumerate(event,1):
        ids=[i for i,v in enumerate(labels) if v==group]
        for i in rng.sample(ids,round(len(ids)*rate)):
            truth[i]=1
    ortho=corrupt(labels,oe,seed+10000)
    old_laser=corrupt(labels,le,seed+20000)
    hrng=Random(seed+30000)
    heights=tuple(max(0,(0,8,18)[v]+bias+hrng.uniform(-2,2))
                  for v in old_laser)
    laser=tuple(0 if h<3 else 1 if h<13 else 2 for h in heights)
    nrng=Random(seed+40000)
    # Equal, known contrast converts invented reflectances to fraction units.
    pre=[]; drop=[]
    for j,ids in enumerate(PIXELS):
        p=sum(labels[i]!=0 for i in ids)/len(ids)+nrng.gauss(0,noise)
        d=sum(truth[i] for i in ids)/len(ids)+nrng.gauss(0,noise)
        pre.append(None if j<masked else p)
        drop.append(None if j<masked else d)
    return Case(Input(tuple(pre),tuple(drop),ortho,laser),tuple(truth),
                shape,event,oe,le,bias,noise,masked,seed)


def cases(seeds):
    for args in product(("split","diagonal","mixed"),
                        ((0,0),(.2,.2),(.4,0),(0,.4)),
                        (0,20),(0,20),(0,6),(0.,.02),(0,1,2),seeds):
        yield make_case(*args)


def templates(inp,mode):
    if mode not in MODES: raise ValueError("unknown mode")
    sources=(inp.ortho,) if mode=="ortho" else (inp.laser,) if mode=="laser" else (inp.ortho,inp.laser)
    return tuple(tuple(sum(s[i]==k for s in sources)/len(sources) for k in (1,2))
                 for i in range(len(CELLS)))


def bounded_fit(rows,ys):
    """Exact 2-variable box-constrained least squares via interior and edges.
    Rank score is 1-cos^2 of columns; near-zero implies nonseparability."""
    aa=sum(a*a for a,b in rows); ab=sum(a*b for a,b in rows)
    bb=sum(b*b for a,b in rows)
    ay=sum(a*y for (a,b),y in zip(rows,ys,strict=True))
    by=sum(b*y for (a,b),y in zip(rows,ys,strict=True))
    det=aa*bb-ab*ab
    rank=max(0.,det/(aa*bb)) if aa and bb else 0.
    if rank<=1e-12:
        return None,rank,None
    clamp=lambda x:min(1.,max(0.,x))
    candidates=[(x,clamp((by-ab*x)/bb)) for x in (0.,1.)]
    candidates += [(clamp((ay-ab*y)/aa),y) for y in (0.,1.)]
    x=(ay*bb-by*ab)/det; y=(by*aa-ay*ab)/det
    if 0<=x<=1 and 0<=y<=1: candidates.append((x,y))
    def error(pair):
        return sum((a*pair[0]+b*pair[1]-v)**2
                   for (a,b),v in zip(rows,ys,strict=True))
    pair=min(candidates,key=error)
    return pair,rank,sqrt(error(pair)/len(ys))


def baseline(inp):
    out=[None]*len(CELLS)
    for ids,v in zip(PIXELS,inp.drop,strict=True):
        if v is not None:
            for i in ids: out[i]=min(1.,max(0.,v))
    return tuple(out)


def candidate(inp,mode):
    valid=[j for j in range(len(PIXELS)) if inp.drop[j] is not None
           and inp.pre[j] is not None]
    if len(valid)<3: return None,"insufficient",None
    if max(inp.drop[j] for j in valid)<.05: return None,"weak",None
    t=templates(inp,mode)
    rows=[tuple(sum(t[i][k] for i in PIXELS[j])/len(PIXELS[j])
                for k in (0,1)) for j in valid]
    fit,rank,res=bounded_fit(rows,[inp.drop[j] for j in valid])
    if fit is None: return None,"rank",None
    discrepancy=max(abs(sum(row)-inp.pre[j])
                    for j,row in zip(valid,rows,strict=True))
    ids=[i for j in valid for i in PIXELS[j]]
    conflict=sum(inp.ortho[i]!=inp.laser[i] for i in ids)/len(ids)
    out=[None]*len(CELLS)
    for i in ids: out[i]=sum(t[i][k]*fit[k] for k in (0,1))
    return tuple(out),"candidate",(rank,discrepancy,conflict,res)


def choose(base,cand,gate,mode):
    result,reason,stats=cand
    if result is None: return base,reason
    if gate is None: return base,"disabled"
    rank,discrepancy,conflict,res=stats
    if rank<gate[0]: return base,"rank"
    if discrepancy>gate[1]: return base,"discrepancy"
    if mode=="fusion" and conflict>gate[2]: return base,"conflict"
    if res>RESIDUAL_LIMIT: return base,"residual"
    return result,"used"


def errors(scores,truth):
    pairs=[(s,t) for s,t in zip(scores,truth,strict=True) if s is not None]
    if not pairs: return None
    n=len(pairs)
    return (sum((s-t)**2 for s,t in pairs)/n,
            abs(sum(s-t for s,t in pairs)/n))


def calibrate(rows):
    # Choose a gate separately for each prior type, using only dev cases.
    gains={m:{g:[0,0.] for g in GATES} for m in MODES}
    for c in rows:
        if c.seed not in DEV: raise ValueError("not a dev seed")
        u=baseline(c.inp); e=errors(u,c.truth)[0]
        for mode in MODES:
            cand=candidate(c.inp,mode)
            if cand[0] is None: continue
            gain=e-errors(cand[0],c.truth)[0]
            for g in GATES:
                if choose(u,cand,g,mode)[1]=="used":
                    gains[mode][g][0]+=1; gains[mode][g][1]+=gain
    gates={}
    for mode in MODES:
        rows=gains[mode]
        choices=[g for g,(n,gain) in rows.items() if n and gain>0]
        gates[mode]=max(choices,key=lambda g:(rows[g][1],rows[g][0],g[0],-g[1],-g[2]),
                        default=None)
    return gates


def summarize(rows,gates):
    groups={}
    for c in rows:
        if c.seed not in EVAL: raise ValueError("not an eval seed")
        u=baseline(c.inp)
        predictions={"uniform":(u,"used")}
        for mode in MODES:
            predictions[mode]=choose(u,candidate(c.inp,mode),gates[mode],mode)
        for group in ("all",c.shape,f"ortho_{c.ortho_error}",
                      f"laser_{c.laser_error}",f"bias_{c.bias}",
                      f"mask_{c.masked}",f"noise_{c.noise}",
                      f"event_{c.event}"):
            d=groups.setdefault(group,{"n":0,"valid_cells":0,"modes":{}})
            d["n"]+=1; d["valid_cells"]+=sum(v is not None for v in u)
            for mode,(s,r) in predictions.items():
                m=d["modes"].setdefault(mode,{"mse":0.,"area_mae":0.,"disposition":{}})
                e=errors(s,c.truth)
                m["mse"]+=e[0]; m["area_mae"]+=e[1]
                m["disposition"][r]=m["disposition"].get(r,0)+1
    for d in groups.values():
        for m in d["modes"].values():
            m["mse"]=round(m["mse"]/d["n"],6)
            m["area_mae"]=round(m["area_mae"]/d["n"],6)
    return groups


def run():
    gates=calibrate(cases(DEV))
    return {"synthetic_only":True,"gates":gates,"evaluation":summarize(cases(EVAL),gates)}


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
