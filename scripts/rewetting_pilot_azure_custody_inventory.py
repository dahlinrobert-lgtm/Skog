"""Owner-run ARM metadata inventory from an existing authenticated Azure CLI.

No storage data plane, login, keys/SAS, role assignments writes, deployment,
restore, policy or source calls. No raw identifiers/errors in report.
The first page only is examined; pagination/caps/denials become incomplete.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ARM = "https://management.azure.com"
STORAGE_API = "2025-06-01"
AUTH_API = "2022-04-01"
MAX_ACCOUNTS = 6
MAX_ROWS = 1000
MAX_RESPONSE = 2 * 1024 * 1024  # post-capture parse bound, not a transport limit
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
ACCOUNT_ID = re.compile(r"/subscriptions/("+UUID+r")/resourceGroups/([A-Za-z0-9_.()-]{1,90})"
                        r"/providers/Microsoft\.Storage/storageAccounts/([a-z0-9]{3,24})",
                        re.IGNORECASE)


def _unique_pairs(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key]=value
    return out


def _az(args):
    env={**os.environ,"AZURE_EXTENSION_USE_DYNAMIC_INSTALL":"no",
         "AZURE_CORE_COLLECT_TELEMETRY":"no"}
    try:
        proc=subprocess.run(["az",*args,"--only-show-errors","-o","json"],
                            env=env,capture_output=True,timeout=25,check=True)
        if len(proc.stdout)>MAX_RESPONSE:
            return None
        return json.loads(proc.stdout,object_pairs_hook=_unique_pairs)
    except (OSError,ValueError,UnicodeError,subprocess.SubprocessError,RecursionError):
        return None


def _get(sub, path, api, *, role_filter=False):
    # Paths constructed from fixed templates and validated ARM IDs only.
    query="?api-version="+api
    if role_filter:
        query+="&%24filter=atScope%28%29"
    return _az(["rest","--method","get","--url",ARM+path+query,"--subscription",sub])


def _map(obj):
    return obj if type(obj) is dict else {}


def _bool(value):
    return value if type(value) is bool else None


def _days(value):
    return value if type(value) is int and 0<=value<=146000 else None


def _enum(value, choices):
    return value if type(value) is str and value in choices else None


def _page(obj, limit):
    if type(obj) is not dict or type(obj.get("value")) is not list:
        return "unavailable_or_invalid",None
    if obj.get("nextLink") not in (None,""):
        return "additional_pages_not_read",None
    rows=obj["value"]
    if len(rows)>limit:
        return "fixture_scope_limit",None
    if any(type(x) is not dict for x in rows):
        return "unavailable_or_invalid",None
    return "returned_page_observed",rows


def _flags(rows, key):
    values=[_bool(_map(row.get("properties")).get(key)) for row in rows]
    return {"true":sum(x is True for x in values),"false":sum(x is False for x in values),
            "unknown":sum(x is None for x in values)}


def _containers(obj):
    status,rows=_page(obj,MAX_ROWS)
    if rows is None:
        return {"status":status,"count":None}
    # ARM container metadata only; no container names, tags, or blob listing.
    version_flags=[_bool(_map(_map(x.get("properties")).get(
        "immutableStorageWithVersioning")).get("enabled")) for x in rows]
    states=[_enum(_map(_map(x.get("properties")).get("immutabilityPolicy")).get("state"),
                  ("Locked","Unlocked")) for x in rows]
    return {"status":status,"count":len(rows),
            "has_immutability_policy":_flags(rows,"hasImmutabilityPolicy"),
            "has_legal_hold":_flags(rows,"hasLegalHold"),
            "version_level_immutability":{"true":sum(x is True for x in version_flags),
                                          "false":sum(x is False for x in version_flags),
                                          "unknown":sum(x is None for x in version_flags)},
            "reported_policy_state":{"locked":states.count("Locked"),
                                     "unlocked":states.count("Unlocked"),
                                     "unknown":states.count(None)}}


def _roles(obj, account_id):
    status,rows=_page(obj,MAX_ROWS)
    if rows is None:
        return {"status":status,"count":None,"effective_permissions_verified":False}
    scopes=[];conditions=[]
    for row in rows:
        props=_map(row.get("properties"))
        scope=props.get("scope")
        scopes.append("account" if type(scope) is str and scope.lower()==account_id.lower()
                      else "other" if type(scope) is str and bool(scope) else "unknown")
        condition=props.get("condition")
        conditions.append("present" if type(condition) is str and bool(condition)
                          else "absent" if "condition" in props and condition is None else "unknown")
    return {"status":status,"count":len(rows),
            "scope_counts":{k:scopes.count(k) for k in ("account","other","unknown")},
            "condition_counts":{k:conditions.count(k) for k in ("present","absent","unknown")},
            "effective_permissions_verified":False}


def _service(obj):
    if type(obj) is not dict or type(obj.get("properties")) is not dict:
        return {"status":"unavailable_or_invalid"}
    p=obj["properties"]
    result={"status":"returned_metadata_observed",
            "versioning_enabled":_bool(p.get("isVersioningEnabled"))}
    for key,out in (("changeFeed","change_feed"),("deleteRetentionPolicy","blob_soft_delete"),
                    ("containerDeleteRetentionPolicy","container_soft_delete"),
                    ("restorePolicy","point_in_time_restore")):
        v=_map(p.get(key))
        result[out]={"enabled":_bool(v.get("enabled")),
                     "days":_days(v.get("retentionInDays") if key=="changeFeed" else v.get("days"))}
    return result


def collect(sub):
    report={"schema":"pm027_azure_custody_inventory_v1",
            "status":"stopped","accounts":[],
            "scope":"one_confirmed_subscription_arm_metadata_only",
            "effective_permissions_verified":False,"independent_custody_verified":False,
            "provider_selected":False,"provisioning_authorized":False,
            "source_contact_authorized":False,"execution_allowed":False}
    if type(sub) is not str or re.fullmatch(UUID,sub) is None:
        return report
    active=_az(["account","show","--query","{id:id,state:state,environment:environmentName}"])
    if (type(active) is not dict or type(active.get("id")) is not str
            or active["id"].lower()!=sub.lower() or active.get("state")!="Enabled"
            or active.get("environment")!="AzureCloud"):
        return report
    report["status"]="account_list_unavailable"
    status,rows=_page(_get(sub,"/subscriptions/"+sub+"/providers/Microsoft.Storage/storageAccounts",
                           STORAGE_API),MAX_ACCOUNTS)
    report["account_list_status"]=status
    if rows is None:
        return report
    validated=[]
    for row in rows:
        rid=row.get("id")
        match=ACCOUNT_ID.fullmatch(rid) if type(rid) is str else None
        if (not match or match[1].lower()!=sub.lower() or match[2].endswith(".")
                or match[3]!=match[3].lower()):
            report["status"]="invalid_account_metadata"
            return report
        validated.append((rid,row))
    if len({x[0].lower() for x in validated})!=len(validated):
        report["status"]="invalid_account_metadata"
        return report
    report["status"]="metadata_observed_not_readiness"
    for index,(rid,row) in enumerate(sorted(validated,key=lambda x:x[0].lower()),1):
        p=_map(row.get("properties"))
        service=_service(_get(sub,rid+"/blobServices/default",STORAGE_API))
        containers=_containers(_get(sub,rid+"/blobServices/default/containers",STORAGE_API))
        roles=_roles(_get(sub,rid+"/providers/Microsoft.Authorization/roleAssignments",AUTH_API,
                          role_filter=True),rid)
        if (service["status"]!="returned_metadata_observed" or
                containers["status"]!="returned_page_observed" or
                roles["status"]!="returned_page_observed"):
            report["status"]="incomplete_metadata"
        report["accounts"].append({
            "account":f"account_{index:02d}",
            "region":"swedencentral" if row.get("location")=="swedencentral" else
                     "other" if type(row.get("location")) is str and row["location"] else None,
            "kind":_enum(row.get("kind"),("Storage","StorageV2","BlobStorage","BlockBlobStorage","FileStorage")),
            "allow_shared_key_access":_bool(p.get("allowSharedKeyAccess")),
            "allow_blob_public_access":_bool(p.get("allowBlobPublicAccess")),
            "public_network_access":_enum(p.get("publicNetworkAccess"),("Enabled","Disabled","SecuredByPerimeter")),
            "network_default_action":_enum(_map(p.get("networkAcls")).get("defaultAction"),("Allow","Deny")),
            "hierarchical_namespace":_bool(p.get("isHnsEnabled")),
            "version_level_immutability":_bool(_map(p.get("immutableStorageWithVersioning")).get("enabled")),
            "service":service,"containers":containers,"role_assignment_metadata":roles})
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscription",required=True)
    parser.add_argument("--confirm-private-subscription",action="store_true",required=True)
    args=parser.parse_args()
    result=collect(args.subscription)
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0 if result["status"] in ("metadata_observed_not_readiness","incomplete_metadata") else 1


if __name__=="__main__":
    sys.exit(main())
