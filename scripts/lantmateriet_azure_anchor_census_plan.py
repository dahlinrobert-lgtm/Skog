"""Offline-only exact first-stage ARM metadata census contract.

No transport, subprocess invocation, login, owner approval, credential access,
data plane, or command-line dispatch. Plan identity is not authorization.
Only a private, trusted observation envelope may be reduced to a sanitized
HOLD report; metadata is not authenticated by this reducer.
"""
from dataclasses import asdict,dataclass
from hashlib import sha256
import json
import re

from scripts.rewetting_pilot_azure_custody_inventory import (
    ARM,STORAGE_API,AUTH_API,UUID,ACCOUNT_ID,_unique_pairs,_bool,_map,_service,_scope_page,_role_path,
)

MAX_REQUESTS=8
MAX_BODY=256*1024
MAX_TOTAL=MAX_REQUESTS*MAX_BODY
WINDOW_SECONDS=300
PER_REQUEST_SECONDS=25
SCHEMA="property_anchor_arm_census_plan_v1"


class Rejected(ValueError):
    pass


def _canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")


def _hash(value):
    return sha256(_canonical(value)).hexdigest()


def _guid(s):
    return type(s) is str and re.fullmatch(UUID,s) is not None


@dataclass(frozen=True)
class Scope:
    tenant: str
    subscription: str
    principal: str
    account_id: str
    container: str
    nonce: str
    not_before: int
    expires: int

    def __post_init__(self):
        match=ACCOUNT_ID.fullmatch(self.account_id) if type(self.account_id) is str else None
        if (not all(_guid(x) for x in (self.tenant,self.subscription,self.principal))
                or match is None or match[1].lower()!=self.subscription.lower()
                or match[2].endswith(".")
                or not re.fullmatch(r"[a-z0-9]{3,24}",match[3])
                or type(self.container) is not str
                or re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{1,61})[a-z0-9]",self.container) is None
                or "--" in self.container or type(self.nonce) is not str
                or re.fullmatch(r"[0-9a-f]{32}",self.nonce) is None
                or type(self.not_before) is not int or type(self.expires) is not int
                or not 0<self.not_before<self.expires<=253402300799
                or self.expires-self.not_before>WINDOW_SECONDS):
            raise Rejected("invalid exact proposed scope or window")

    @property
    def container_id(self):
        return self.account_id+"/blobServices/default/containers/"+self.container


@dataclass(frozen=True)
class Request:
    operation: str
    path: str
    api: str
    at_scope: bool=False

    @property
    def url(self):
        return ARM+self.path+"?api-version="+self.api+("&%24filter=atScope%28%29" if self.at_scope else "")

    @property
    def digest(self):
        return _hash({"method":"GET","operation":self.operation,"url":self.url})


def requests(scope):
    """Fixed order and exact routes only. No pagination or arbitrary URLs."""
    if type(scope) is not Scope:
        raise Rejected("exact scope required")
    a,c=scope.account_id,scope.container_id
    return (
        Request("account",a,STORAGE_API),
        Request("blob_service",a+"/blobServices/default",STORAGE_API),
        Request("container",c,STORAGE_API),
        Request("lifecycle",a+"/managementPolicies/default",STORAGE_API),
        Request("account_roles",a+"/providers/Microsoft.Authorization/roleAssignments",AUTH_API,True),
        Request("account_denies",a+"/providers/Microsoft.Authorization/denyAssignments",AUTH_API,True),
        Request("container_roles",c+"/providers/Microsoft.Authorization/roleAssignments",AUTH_API,True),
        Request("container_denies",c+"/providers/Microsoft.Authorization/denyAssignments",AUTH_API,True),
    )


def plan_digest(scope):
    """Private binding of proposed identity, scope, window, limits and exact GETs."""
    return _hash({"schema":SCHEMA,"scope":asdict(scope),"requests":[r.digest for r in requests(scope)],
                  "max_requests":MAX_REQUESTS,"max_body":MAX_BODY,"max_total":MAX_TOTAL,
                  "per_request_seconds":PER_REQUEST_SECONDS,"retry":False,"redirect":False,
                  "pagination":False,"live_authorized":False})


@dataclass(frozen=True)
class Observation:
    plan_sha256: str
    request_sha256: str
    observed_at: int
    status: int
    body: bytes


def _decode(raw):
    def invalid(_):
        raise ValueError("nonfinite")
    try:
        return json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_pairs,parse_constant=invalid)
    except (UnicodeError,ValueError,RecursionError) as exc:
        raise Rejected("invalid bounded metadata") from exc


def _known(scope,container):
    a=scope.account_id
    sub="/subscriptions/"+scope.subscription
    rg=a.split("/providers/")[0] if "/providers/" in a else a[:a.lower().index("/providers/")]
    known={sub.lower():"subscription",rg.lower():"resource_group",a.lower():"account"}
    if container:
        known[scope.container_id.lower()]="container"
    return known


def _object(obj,path):
    if (type(obj) is not dict or type(obj.get("id")) is not str
            or obj["id"].lower()!=path.lower() or type(obj.get("properties")) is not dict):
        raise Rejected("wrong resource identity or invalid metadata")
    return obj["properties"]


def _worm(p):
    return _bool(_map(p.get("immutableStorageWithVersioning")).get("enabled"))


def _metadata(scope,r,obj):
    op=r.operation
    if op.endswith(("_roles","_denies")):
        roles=op.endswith("_roles")
        result=_scope_page(obj,_known(scope,op.startswith("container")),
                           "roleAssignments" if roles else "denyAssignments")
        if result["status"] not in ("returned_page_observed","page_observed_with_unknown_metadata"):
            raise Rejected("incomplete or invalid assignment page")
        if roles:
            rows=obj["value"]
            result["role_definition_reference_count"]=len(set(
                p for p in (_role_path(row["properties"].get("roleDefinitionId"),scope.subscription)
                            for row in rows) if p is not None))
            result["unknown_role_definition_references"]=sum(
                _role_path(row["properties"].get("roleDefinitionId"),scope.subscription) is None for row in rows)
        return result
    p=_object(obj,r.path)
    if op=="account":
        sku=_map(obj.get("sku")).get("name")
        default=_map(p.get("networkAcls")).get("defaultAction")
        return {"shared_key_allowed":_bool(p.get("allowSharedKeyAccess")),
                "public_blob_access_allowed":_bool(p.get("allowBlobPublicAccess")),
                "default_network_action":default if default in ("Allow","Deny") else None,
                "redundancy_sku":sku if sku in ("Standard_LRS","Standard_ZRS","Standard_GRS",
                    "Standard_RAGRS","Standard_GZRS","Standard_RAGZRS","Premium_LRS","Premium_ZRS") else None,
                "hns_enabled":_bool(p.get("isHnsEnabled")),
                "version_worm_enabled":_worm(p),
                "https_only":_bool(p.get("supportsHttpsTrafficOnly")),
                "public_network_access":p.get("publicNetworkAccess") if p.get("publicNetworkAccess") in
                    ("Enabled","Disabled","SecuredByPerimeter") else None}
    if op=="blob_service":
        return _service(obj)
    if op=="container":
        mode=p.get("publicAccess")
        return {"public_access":mode if mode in ("None","Blob","Container") else None,
                "version_worm_enabled":_worm(p),
                "has_immutability_policy":_bool(p.get("hasImmutabilityPolicy")),
                "has_legal_hold":_bool(p.get("hasLegalHold"))}
    if op=="lifecycle":
        rows=_map(p.get("policy")).get("rules")
        if type(rows) is not list or len(rows)>100 or any(type(row) is not dict for row in rows):
            raise Rejected("invalid or over-budget lifecycle metadata")
        counts={"rules":len(rows),"enabled":0,"disabled":0,"unknown_enabled":0,
                "delete_action_rules":0,"unknown_action_rules":0}
        for row in rows:
            enabled=_bool(row.get("enabled"))
            counts["enabled" if enabled is True else "disabled" if enabled is False else "unknown_enabled"]+=1
            actions=_map(row.get("definition")).get("actions")
            if (type(actions) is not dict or not actions or any(k not in ("baseBlob","snapshot","version")
                    or type(v) is not dict for k,v in actions.items())
                    or any("delete" in v and type(v["delete"]) is not dict for v in actions.values())):
                counts["unknown_action_rules"]+=1
            elif any("delete" in v for v in actions.values()):
                counts["delete_action_rules"]+=1
        return counts
    raise Rejected("unexpected operation")


def reduce_observations(scope,observations):
    """Strict ordered bounded prefix. No dispatch or identity/authentication claims.

    Stop at first unavailable/invalid response. Reject envelopes after a stop,
    swapped/replayed operations, malformed status, wrong binding or window.
    Return only counts, flags and fixed labels, never IDs/URLs/raw responses.
    """
    planned=requests(scope)
    digest=plan_digest(scope)
    if type(observations) not in (tuple,list) or len(observations)>MAX_REQUESTS:
        raise Rejected("invalid observation budget")
    rows=[]
    stop=None
    last=scope.not_before
    total=0
    for i,o in enumerate(observations):
        r=planned[i]
        if (stop is not None or type(o) is not Observation or o.plan_sha256!=digest
                or o.request_sha256!=r.digest or type(o.observed_at) is not int
                or not last<=o.observed_at<scope.expires or type(o.status) is not int
                or not 100<=o.status<=599 or type(o.body) is not bytes):
            raise Rejected("observation envelope mismatch")
        last=o.observed_at
        total+=len(o.body)
        if len(o.body)>MAX_BODY or total>MAX_TOTAL:
            stop="response_budget_exceeded"
        elif o.status!=200:
            stop="metadata_unavailable"
        else:
            try:
                m=_metadata(scope,r,_decode(o.body))
                rows.append({"operation":r.operation,"status":"observed_unverified","metadata":m})
            except (Rejected,ValueError,TypeError,KeyError,AttributeError,RecursionError):
                stop="invalid_or_incomplete_metadata"
        if stop:
            rows.append({"operation":r.operation,"status":stop,"metadata":None})
    return {"schema":"property_anchor_arm_census_report_v1","observed_requests":len(observations),
            "planned_requests":MAX_REQUESTS,"coverage":"all_responses_observed_unverified"
            if len(observations)==MAX_REQUESTS and stop is None else "partial",
            "stop":stop or ("missing_observations" if len(observations)<MAX_REQUESTS else None),
            "rows":rows,"effective_permissions_verified":False,"exact_version_worm_verified":False,
            "independent_restore_domain_verified":False,"owner_authorized":False,"release":False,
            "decision":"HOLD"}
