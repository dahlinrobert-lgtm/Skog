"""Reviewed one-shot candidate; no automatic execution. Outputs HOLD metadata only."""
import argparse
import hashlib
import json
import re
import ssl
import time
import urllib.request
from urllib.parse import urlsplit
from email.parser import BytesParser
from email.policy import default
from pathlib import Path

LEDGER_SHA="d13d33ce7eaa4aa764866c6a2d147db12a560ad8c526d6168b596ecd7f8889c9"
MAX_REQUESTS=85 # 40 index + 40 metadata + up to 5 OSV batches
MAX_TOTAL=100*1024*1024
MAX_INDEX=16*1024*1024
MAX_METADATA=512*1024
MAX_OSV=2*1024*1024
MAX_SECONDS=240
OSV="https://api.osv.dev/v1/querybatch"
HEX=re.compile(r"[0-9a-f]{64}")
NAME=re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
WHEEL=re.compile(r"[A-Za-z0-9_.-]+\.whl")
VERSION=re.compile(r"[0-9]+(?:\.[0-9]+){1,5}")

def sha(data):return hashlib.sha256(data).hexdigest()

def norm(name):return re.sub(r"[-_.]+","-",name).lower()

def checked_hash(value):
    if not isinstance(value,str) or not HEX.fullmatch(value):raise ValueError("invalid digest")
    return value

def unique_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs)

def load_ledger(path):
    with open(path,"rb") as f:raw=f.read(131073)
    if len(raw)>131072 or sha(raw)!=LEDGER_SHA:raise ValueError("unexpected ledger bytes")
    rows=unique_json(raw)["packages"]
    if len(rows)!=40 or len({r["distribution"] for r in rows})!=40:raise ValueError("wrong cohort")
    for r in rows:
        if not NAME.fullmatch(r["distribution"]) or not VERSION.fullmatch(r["version"]) or not WHEEL.fullmatch(r["observed_wheel_filename"]):
            raise ValueError("invalid pinned package identity")
        n,v,*_=r["observed_wheel_filename"].split("-")
        if norm(n)!=r["distribution"] or v!=r["version"]:raise ValueError("wheel identity mismatch")
    return rows

def metadata_url(url,filename):
    p=urlsplit(url)
    if (p.scheme!="https" or p.netloc!="files.pythonhosted.org" or p.query or p.fragment
        or not re.fullmatch(r"/packages/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{60}/"+re.escape(filename),p.path)):
        raise ValueError("unexpected distribution URL")
    return url+".metadata"

def request_allowed(method,url,rows):
    if method=="POST":return url==OSV
    if method!="GET":return False
    if url in {f"https://pypi.org/simple/{r['distribution']}/" for r in rows}:return True
    if not url.endswith(".metadata"):return False
    for r in rows:
        try:
            if metadata_url(url[:-9],r["observed_wheel_filename"])==url:return True
        except ValueError:pass
    return False

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("redirect refused")

class Transport:
    """Only direct TLS, no environment proxy, credentials, cookies, or redirects."""
    def __init__(self,rows):
        self.rows=rows;self.started=time.monotonic();self.requests=0;self.total=0
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),
                         urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    def remaining(self):
        return MAX_SECONDS-(time.monotonic()-self.started)
    def __call__(self,method,url,body,limit):
        if not request_allowed(method,url,self.rows):raise ValueError("request outside allowlist")
        if self.requests>=MAX_REQUESTS or self.remaining()<=0:raise ValueError("request/time budget exhausted")
        if limit not in (MAX_INDEX,MAX_METADATA,MAX_OSV):raise ValueError("unexpected limit")
        if method=="POST":
            if url!=OSV or type(body) is not bytes or len(body)>65536:raise ValueError("invalid OSV request")
        elif body is not None:raise ValueError("unexpected GET body")
        h={"User-Agent":"Skogssikt-CI-metadata-observation/1","Accept-Encoding":"identity"}
        if url.startswith("https://pypi.org/"):h["Accept"]="application/vnd.pypi.simple.v1+json"
        elif method=="POST":h.update({"Accept":"application/json","Content-Type":"application/json"})
        req=urllib.request.Request(url,data=body,headers=h,method=method)
        self.requests+=1
        with self.opener.open(req,timeout=min(8,self.remaining())) as res:
            if res.status!=200 or res.geturl()!=url:raise ValueError("unexpected HTTP response")
            if res.headers.get("Content-Encoding","identity")!="identity":raise ValueError("unexpected content encoding")
            expected="application/vnd.pypi.simple.v1+json" if url.startswith("https://pypi.org/") else "application/json" if method=="POST" else "application/octet-stream"
            ctype=res.headers.get_content_type()
            if ctype!=expected and not (url.endswith(".metadata") and ctype=="text/plain"):
                raise ValueError("unexpected content type")
            chunks=[];size=0
            while True:
                if self.remaining()<=0:raise ValueError("time budget exhausted")
                chunk=res.read(min(65536,limit-size+1,MAX_TOTAL-self.total-size+1))
                if not chunk:break
                size+=len(chunk)
                if size>limit or self.total+size>MAX_TOTAL:raise ValueError("response budget exhausted")
                chunks.append(chunk)
            self.total+=size
        return b"".join(chunks)

def core_fields(raw,row,expected):
    if sha(raw)!=expected:raise ValueError("core metadata hash mismatch")
    return _parse_core_fields(raw,row)

def _parse_core_fields(raw,row):
    msg=BytesParser(policy=default).parsebytes(raw,headersonly=True)
    if msg.defects:raise ValueError("malformed core metadata")
    def single(k,required=False):
        vals=msg.get_all(k,[])
        if len(vals)>1 or (required and not vals):raise ValueError("metadata field cardinality")
        return safe_field(vals[0]) if vals else None
    def safe_field(v):
        v=str(v)
        if not v or len(v)>4096 or any(ord(c)<32 or ord(c)>126 for c in v):
            raise ValueError("unsupported metadata field")
        return v
    name=single("Name",True);version=single("Version",True)
    if norm(name)!=row["distribution"] or version!=row["version"]:raise ValueError("metadata identity mismatch")
    deps=[safe_field(x) for x in msg.get_all("Requires-Dist",[])]
    extras=[safe_field(x) for x in msg.get_all("Provides-Extra",[])]
    if len(deps)>512 or len(extras)>128:raise ValueError("metadata field budget")
    return {"metadata_version":single("Metadata-Version",True),"requires_python":single("Requires-Python"),
            "requires_dist":deps,"provides_extra":extras}

class PackageFailure(ValueError):
    """Fixed diagnostic stage and error category; never serialize exception text."""
    def __init__(self,stage,error):
        super().__init__(stage)
        self.stage=stage
        self.error=error

def package_observation(row,fetch):
    stage="index_request"
    try:
        index_url=f"https://pypi.org/simple/{row['distribution']}/"
        raw=fetch("GET",index_url,None,MAX_INDEX)
        stage="index_decode"
        index=unique_json(raw)
        stage="index_identity"
        if norm(index["name"])!=row["distribution"]:raise ValueError("index identity mismatch")
        stage="wheel_lookup"
        files=[f for f in index["files"] if f["filename"]==row["observed_wheel_filename"]]
        if len(files)!=1:raise ValueError("observed wheel missing or duplicate")
        stage="wheel_digest"
        f=files[0];wheel_hash=checked_hash(f["hashes"]["sha256"])
        old=row["pypi_published_sha256"]
        if old is not None and old!=wheel_hash:raise ValueError("published wheel hash changed")
        stage="wheel_yanked"
        if f.get("yanked",False) is not False:raise ValueError("yanked file")
        stage="metadata_descriptor"
        core=f.get("core-metadata",f.get("dist-info-metadata"))
        if "core-metadata" in f and "dist-info-metadata" in f and f["core-metadata"]!=f["dist-info-metadata"]:
            raise ValueError("conflicting metadata descriptors")
        if type(core) is not dict:raise ValueError("no independently published metadata digest")
        mh=checked_hash(core["sha256"])
        stage="metadata_url"
        u=metadata_url(f["url"],row["observed_wheel_filename"])
        stage="sidecar_request"
        md=fetch("GET",u,None,MAX_METADATA)
        stage="sidecar_digest"
        if sha(md)!=mh:raise ValueError("core metadata hash mismatch")
        stage="sidecar_fields"
        fields=_parse_core_fields(md,row)
        return {"distribution":row["distribution"],"version":row["version"],"filename":row["observed_wheel_filename"],
                "index_sha256":sha(raw),"pypi_wheel_published_sha256":wheel_hash,"metadata_sha256":mh,
                "upstream_published_sha256_matches":None if row["upstream_release_sha256"] is None else wheel_hash==row["upstream_release_sha256"],
                "metadata":fields,"artifact_bytes_verified":False}
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        # Fixed category instead of messages, provider-specific details or dynamic class names.
        error=next(t.__name__ for t in (json.JSONDecodeError,ValueError,TypeError,KeyError,OSError,AttributeError)
                   if isinstance(exc,t))
        raise PackageFailure(stage,error) from None

def osv_observation(rows,fetch):
    pending=[(i,{"package":{"name":r["distribution"],"ecosystem":"PyPI"},"version":r["version"]}) for i,r in enumerate(rows)]
    hits=[{} for _ in rows];complete=[False for _ in rows];seen=set();pages=[]
    for _ in range(5):
        body=json.dumps({"queries":[q for _,q in pending]},sort_keys=True,separators=(",",":")).encode()
        raw=fetch("POST",OSV,body,MAX_OSV);result=unique_json(raw)
        results=result["results"]
        if type(results) is not list or len(results)!=len(pending):raise ValueError("OSV result count mismatch")
        pages.append({"request_sha256":sha(body),"response_sha256":sha(raw),"indices":[i for i,_ in pending]})
        nxt=[]
        for (i,q),r in zip(pending,results):
            if type(r) is not dict or set(r)-{"vulns","next_page_token"}:raise ValueError("unexpected OSV result shape")
            for v in r.get("vulns",[]):
                ident=v["id"];modified=v["modified"]
                if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",ident) or not isinstance(modified,str) or len(modified)>64:raise ValueError("invalid OSV identity")
                if ident in hits[i] and hits[i][ident]!=modified:raise ValueError("conflicting OSV record")
                hits[i][ident]=modified
            if "next_page_token" in r:
                token=r["next_page_token"]
                if type(token) is not str or not 1<=len(token)<=4096 or (i,token) in seen:raise ValueError("invalid or repeated OSV cursor")
                seen.add((i,token));nxt.append((i,{**q,"page_token":token}))
            else:complete[i]=True
        pending=nxt
        if not pending:break
    return {"pages":pages,"results":[{"distribution":r["distribution"],"version":r["version"],
                                      "complete":complete[i],"advisory_ids":hits[i]} for i,r in enumerate(rows)]}

def observe(rows,fetch):
    # Preserve bounded partial evidence if the first error stops further requests.
    result={"status":"HOLD_METADATA_OBSERVATION","packages":[],"osv":None,
            "failure_at":None,"dependency_graph_verified":False,"security_review_complete":False,
            "artifact_bytes_verified":False,"installation_authorized":False,"workflow_change_authorized":False}
    current="OSV"
    try:
        # Keep independent security lookup evidence even if later metadata acquisition fails.
        result["osv"]=osv_observation(rows,fetch)
        for r in rows:
            current=r["distribution"]
            result["packages"].append(package_observation(r,fetch))
    except PackageFailure as exc:
        result["status"]="HOLD_PARTIAL_OR_FAILED"
        result["failure_at"]={"source":current,"error":exc.error,"stage":exc.stage}
    except (ValueError,TypeError,KeyError,OSError) as exc:
        result["status"]="HOLD_PARTIAL_OR_FAILED"
        result["failure_at"]={"source":current,"error":type(exc).__name__}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger",required=True)
    parser.add_argument("--execute-reviewed",action="store_true")
    args=parser.parse_args()
    if not args.execute_reviewed:
        print(json.dumps({"status":"HOLD_NOT_EXECUTED"}));return 2
    try:
        rows=load_ledger(args.ledger);transport=Transport(rows);result=observe(rows,transport)
        result["request_count"]=transport.requests;result["response_bytes"]=transport.total
        print(json.dumps(result,sort_keys=True,indent=2))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(json.dumps({"status":"HOLD_FAILED_OR_INCOMPLETE","error":type(exc).__name__}));return 2
    return 2 # never reports production qualification
if __name__=="__main__":raise SystemExit(main())
