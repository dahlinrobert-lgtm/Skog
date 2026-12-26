"""T1D: ideal finite shifted footprints, not HST Drizzle or Sentinel imagery."""
from functools import lru_cache
from itertools import product
from random import Random
from math import sqrt
import json

# Unit = 2.5 m, inner tile [0,4]^2; outside change assumed zero by estimator.
FINE = tuple(product(range(4),repeat=2))
LIMITED_OFFSETS = tuple(product((-3,-1,0,1,3),repeat=2))
DIVERSE_OFFSETS = tuple(product((-3,-2,0,2,3),repeat=2))
SCHEDULES=("repeated","limited","diverse")
SCENARIOS=("clean","blur_known","shift_hidden","psf_hidden","halo_hidden",
           "change_hidden","declared_unstable")
PIVOT_LIMIT=.05
RESIDUAL_LIMIT=.04
SEEDS=(1601,1602)


def overlap(a,b,c,d):
    return max(0.,min(b,d)-max(a,c))


@lru_cache(maxsize=256)
def footprint(dx,dy,blur=False):
    """Integrate 10 m footprint with optional normalized separable PSF proxy."""
    kernel=((-0.5,.25),(0.,.5),(.5,.25)) if blur else ((0.,1.),)
    return tuple(sum(wx*wy*overlap(x,x+1,dx+sx,dx+sx+4)*
                     overlap(y,y+1,dy+sy,dy+sy+4)/16
                     for (sx,wx),(sy,wy) in product(kernel,repeat=2))
                 for x,y in FINE)


def aggregate(values,side):
    if side==4: return tuple(values)
    if side!=2: raise ValueError("only 5 m and 2.5 m grids")
    return tuple(sum(values[i] for i,(x,y) in enumerate(FINE)
                     if x//2==a and y//2==b)/4
                 for a,b in product(range(2),repeat=2))


def model_row(row,side):
    # Coarse unknown is constant over its four fine cells.
    avg=aggregate(row,side)
    return avg if side==4 else tuple(4*v for v in avg)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def rank_proxy(rows,n):
    """Pivoted elimination; relative pivot proxy, not a singular-value bound."""
    a=[list(r) for r in rows]
    scale=max((abs(x) for r in a for x in r),default=0.)
    if not scale: return 0,0.
    rank=0; pivots=[]
    for col in range(n):
        if rank>=len(a): break
        k=max(range(rank,len(a)),key=lambda i:abs(a[i][col]))
        p=abs(a[k][col])
        if p<=1e-9*scale: continue
        a[k],a[rank]=a[rank],a[k]
        pivots.append(p/scale)
        for i in range(rank+1,len(a)):
            f=a[i][col]/a[rank][col]
            for j in range(col,n): a[i][j]-=f*a[rank][j]
        rank+=1
    return rank,min(pivots,default=0.)


def project(values,total):
    """Box/simplex projection by monotone bisection; fixed measured mass."""
    n=len(values)
    if not 0<=total<=n: raise ValueError("invalid mass")
    if total==0: return (0.,)*n
    if total==n: return (1.,)*n
    lo=min(values)-1.; hi=max(values)
    for _ in range(45):
        mid=(lo+hi)/2
        if sum(min(1.,max(0.,v-mid)) for v in values)>total: lo=mid
        else: hi=mid
    return tuple(min(1.,max(0.,v-(lo+hi)/2)) for v in values)


def fit(rows,ys,anchor,n):
    """Bounded projected least-squares; no learned or high-res prior."""
    # Conservative Lipschitz bound = trace(A^T A); fixed iteration budget.
    gram=tuple(tuple(sum(r[i]*r[j] for r in rows) for j in range(n))
               for i in range(n))
    target=tuple(sum(r[i]*y for r,y in zip(rows,ys,strict=True)) for i in range(n))
    step=1/max(sum(gram[i][i] for i in range(n)),1e-12)
    x=(anchor,)*n
    for _ in range(180):
        x=project(tuple(x[i]-step*(dot(gram[i],x)-target[i]) for i in range(n)),
                  anchor*n)
    residual=sqrt(sum((dot(r,x)-y)**2 for r,y in zip(rows,ys,strict=True))/len(ys))
    return x,residual


def truth_map(pattern,loss,seed):
    count=round(loss*16)
    ids=list(range(16))
    if pattern=="cluster":
        ids.sort(key=lambda i:(FINE[i][0]+FINE[i][1],i))
    elif pattern=="checker":
        ids.sort(key=lambda i:((sum(FINE[i])%2),i))
    elif pattern=="diffuse":
        Random(seed).shuffle(ids)
    else: raise ValueError("unknown pattern")
    selected=set(ids[:count])
    return tuple(float(i in selected) for i in range(16))


def observe(truth,scenario,noise,mask,seed,schedule):
    if scenario not in SCENARIOS or mask not in ("none","sparse") or schedule not in SCHEDULES:
        raise ValueError("unsupported experiment")
    rng=Random(seed+30000)
    # Separate nominal box anchor, identical for both schedules; not ground truth.
    anchor=min(1.,max(0.,sum(truth)/16+rng.gauss(0,noise)))
    samples=[]
    offsets=DIVERSE_OFFSETS if schedule=="diverse" else LIMITED_OFFSETS
    for i,(dx,dy) in enumerate(offsets):
        if schedule=="repeated": dx=dy=0
        actual=footprint(dx+(.25 if scenario=="shift_hidden" else 0),dy,
                         scenario in ("blur_known","psf_hidden"))
        state=tuple(reversed(truth)) if scenario=="change_hidden" and i>=12 else truth
        value=dot(actual,state)+rng.gauss(0,noise)
        if scenario=="halo_hidden": value+=(1-sum(actual))*.1
        assumed=footprint(dx,dy,scenario=="blur_known")
        if mask=="sparse" and i not in (0,6,18,24):
            value=None
        samples.append((assumed,value))
    return anchor,tuple(samples),scenario!="declared_unstable"


def reconstruct(anchor,samples,stable,side):
    n=side*side
    if anchor is None: return None,"no_anchor",None
    baseline=(anchor,)*n
    if not stable: return baseline,"unstable",None
    if anchor<=0.: return baseline,"zero_anchor",None
    rows=[(1/n,)*n]; ys=[anchor]
    for row,value in samples:
        if value is not None:
            rows.append(model_row(row,side)); ys.append(value)
    rank,pivot=rank_proxy(rows,n)
    if rank<n or pivot<PIVOT_LIMIT:
        return baseline,"rank",None
    x,res=fit(rows,ys,anchor,n)
    if res>RESIDUAL_LIMIT: return baseline,"residual",res
    if abs(sum(x)/n-anchor)>1e-9: return baseline,"mass",res
    return x,"detail_model",res


def mse(a,b):
    return sum((x-y)**2 for x,y in zip(a,b,strict=True))/len(a)


def sweep():
    for pattern,loss,scenario,noise,mask,seed in product(
            ("cluster","checker","diffuse"),(0.,.25,.5),SCENARIOS,
            (0.,.01),("none","sparse"),SEEDS):
        truth=truth_map(pattern,loss,seed)
        for schedule in SCHEDULES:
            anchor,samples,stable=observe(truth,scenario,noise,mask,seed,schedule)
            for side in (2,4):
                x,reason,res=reconstruct(anchor,samples,stable,side)
                target=aggregate(truth,side); u=(anchor,)*len(target)
                yield dict(side=side,schedule=schedule,scenario=scenario,mask=mask,
                           noise=noise,loss=loss,pattern=pattern,
                           baseline=mse(u,target),model=mse(x,target),
                           area_error=abs(sum(target)/len(target)-anchor),
                           mass_error=abs(sum(x)/len(x)-anchor),reason=reason)


def summarize(rows):
    groups={}
    for r in rows:
        mode=f"{10/r['side']:g}m_"+r["schedule"]
        for key in ("all",r["scenario"],"mask_"+r["mask"],"noise_"+str(r["noise"])):
            d=groups.setdefault(mode+"/"+key,dict(n=0,baseline=0.,model=0.,
                          area_error=0.,max_mass_error=0.,disposition={}))
            d["n"]+=1
            for k in ("baseline","model","area_error"): d[k]+=r[k]
            d["max_mass_error"]=max(d["max_mass_error"],r["mass_error"])
            reason=r["reason"]; d["disposition"][reason]=d["disposition"].get(reason,0)+1
    for d in groups.values():
        for k in ("baseline","model","area_error"): d[k]=round(d[k]/d["n"],6)
    return groups


if __name__=="__main__":
    print(json.dumps({"synthetic_only":True,"metrics":summarize(sweep())},
                     indent=2,sort_keys=True))
