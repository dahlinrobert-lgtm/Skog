#!/usr/bin/env python3
"""One owner-run metadata-only PM037/038 Entra pilot census; no authority.

Run only in an already authenticated PRIVATE AzureCloud Cloud Shell. Raw
identifiers stay in process memory; return only sanitized counts/booleans.
No login, consent, key/credential material, data plane, resource or write.
"""
from __future__ import annotations

import getpass
import json
import os
import subprocess
import sys
import uuid
from urllib.parse import urlencode

MAX_CALLS = 8
MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 100
GRAPH = "https://graph.microsoft.com/v1.0"
ARM = "https://management.azure.com"
PILOT_NAME = "skogssikt-approval-pilot"
CONFIRM = "PM037_READONLY_ONCE"


class Hold(ValueError):
    pass


def guid(value):
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise Hold("id_format")
    return value


def require(condition):
    if not condition:
        raise Hold("response_mismatch")


def page(value):
    require(isinstance(value, dict) and isinstance(value.get("value"), list))
    require(all(value.get(k) is None for k in ("nextLink","@odata.nextLink","@odata.deltaLink")))
    rows = value["value"]
    require(len(rows) <= MAX_ROWS and all(isinstance(row, dict) for row in rows))
    return rows


def count_list(value):
    require(isinstance(value,list) and len(value)<=MAX_ROWS)
    return len(value)


def selected(path, names):
    return GRAPH + path + "?" + urlencode({"$select":names})


def cli(args):
    env = dict(os.environ, AZURE_EXTENSION_USE_DYNAMIC_INSTALL="no",
               AZURE_CORE_COLLECT_TELEMETRY="no", AZURE_CORE_ONLY_SHOW_ERRORS="true")
    try:
        proc = subprocess.run(["az",*args,"--only-show-errors","--output","json"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=25, check=False, env=env)
        if proc.returncode != 0 or len(proc.stdout)>MAX_BYTES:
            raise Hold("cli_failed_or_oversized")
        data = json.loads(proc.stdout.decode("utf-8"))
        require(isinstance(data,dict))
        return data
    except (OSError,subprocess.TimeoutExpired,UnicodeError,json.JSONDecodeError):
        raise Hold("cli_failed_or_oversized") from None


def census(subscription, tenant, owner, app_id, *, runner=cli):
    """Fixed scope, strict stop; no opaque error text or identifiers emitted."""
    report = {"schema_version":1,"scope":"pm037_038_existing_pilot_metadata_only",
              "status":"held","stage":"input","cli_invocations":0,
              "context_matches":False,"owner_matches":False,"pilot_app_matches":False,
              "pilot_sp_matches":False,"required_api_resource_count":None,
              "redirect_counts":None,"assignment_required":None,"sp_enabled":None,
              "incoming_assignment_count":None,"only_owner_default_assignment":None,
              "outgoing_app_role_count":None,"delegated_grant_count":None,
              "returned_subscription_role_count":None,"metadata_complete":False,
              "credential_metadata_checked":False,"fresh_mfa_verified":False,
              "effective_permissions_verified":False,"independent_verifier_verified":False,
              "independent_checkpoint_verified":False,"approval_authority_verified":False,
              "person_independence_verified":False,"publication_authorized":False,
              "execution_authorized":False}
    def call(stage,args):
        report["stage"]=stage
        if report["cli_invocations"]>=MAX_CALLS:
            raise Hold("call_bound")
        report["cli_invocations"]+=1
        return runner(args)
    def get(stage,url):
        return call(stage,["rest","--method","get","--url",url,"--subscription",subscription])
    try:
        subscription,tenant,owner,app_id=map(guid,(subscription,tenant,owner,app_id))
        require(len({subscription,tenant,owner,app_id})==4)
        ctx=call("context",["account","show"])
        require(ctx.get("id")==subscription and ctx.get("tenantId")==tenant
                and ctx.get("state")=="Enabled" and ctx.get("environmentName")=="AzureCloud"
                and isinstance(ctx.get("user"),dict) and ctx["user"].get("type")=="user")
        report["context_matches"]=True
        me=get("owner",selected("/me","id"))
        require(me.get("id")==owner)
        report["owner_matches"]=True
        app=get("app",selected(f"/applications(appId='{app_id}')",
               "id,appId,displayName,signInAudience,requiredResourceAccess,publicClient,web,spa"))
        app_object=guid(app.get("id"))
        require(app.get("appId")==app_id and app.get("displayName")==PILOT_NAME
                and app.get("signInAudience")=="AzureADMyOrg")
        report["required_api_resource_count"]=count_list(app.get("requiredResourceAccess"))
        redirects={}
        for mode in ("publicClient","web","spa"):
            config=app.get(mode)
            require(isinstance(config,dict))
            values=config.get("redirectUris")
            require(isinstance(values,list) and all(isinstance(x,str) for x in values))
            redirects[mode]=count_list(values)
        report["redirect_counts"]=redirects
        report["pilot_app_matches"]=True
        sp=get("service_principal",selected(f"/servicePrincipals(appId='{app_id}')",
               "id,appId,appOwnerOrganizationId,accountEnabled,appRoleAssignmentRequired,servicePrincipalType"))
        sp_id=guid(sp.get("id"))
        require(len({subscription,tenant,owner,app_id,app_object,sp_id})==6
                and sp.get("appId")==app_id and sp.get("appOwnerOrganizationId")==tenant
                and sp.get("servicePrincipalType")=="Application"
                and type(sp.get("accountEnabled")) is bool and type(sp.get("appRoleAssignmentRequired")) is bool)
        report["sp_enabled"]=sp["accountEnabled"]
        report["assignment_required"]=sp["appRoleAssignmentRequired"]
        report["pilot_sp_matches"]=True
        root=f"/servicePrincipals/{sp_id}"
        incoming=page(get("incoming",selected(root+"/appRoleAssignedTo","principalId,principalType,appRoleId,resourceId")))
        for row in incoming:
            guid(row.get("principalId"));guid(row.get("appRoleId"))
            require(row.get("resourceId")==sp_id and row.get("principalType") in ("User","Group","ServicePrincipal"))
        report["incoming_assignment_count"]=len(incoming)
        report["only_owner_default_assignment"]=(len(incoming)==1 and incoming[0]["principalId"]==owner
            and incoming[0]["principalType"]=="User" and incoming[0]["appRoleId"]=="00000000-0000-0000-0000-000000000000")
        outgoing=page(get("outgoing",selected(root+"/appRoleAssignments","principalId,resourceId,appRoleId")))
        for row in outgoing:
            require(row.get("principalId")==sp_id);guid(row.get("resourceId"));guid(row.get("appRoleId"))
        report["outgoing_app_role_count"]=len(outgoing)
        delegated=page(get("delegated",selected(root+"/oauth2PermissionGrants","clientId,resourceId")))
        for row in delegated:
            require(row.get("clientId")==sp_id);guid(row.get("resourceId"))
        report["delegated_grant_count"]=len(delegated)
        url=ARM+f"/subscriptions/{subscription}/providers/Microsoft.Authorization/roleAssignments?"+urlencode(
            {"api-version":"2022-04-01","$filter":f"principalId eq {sp_id}"})
        rbac=page(get("subscription_roles",url))
        for row in rbac:
            require(isinstance(row.get("properties"),dict) and row["properties"].get("principalId")==sp_id)
        report["returned_subscription_role_count"]=len(rbac)
        report["metadata_complete"]=True
        report["status"]="metadata_observed_not_readiness"
        report["stage"]="complete"
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError):
        pass
    return report


def main():
    if sys.argv[1:]==["--plan"]:
        print("Eight bounded CLI invocations: account context; Graph me, existing pilot app, service principal, incoming/outgoing/delegated grants; ARM principal-filtered subscription role page. No pagination or writes.")
        return 0
    if sys.argv[1:]!=["--owner-run"] or not sys.stdin.isatty():
        print("HOLD: explicit interactive private Cloud Shell --owner-run required")
        return 2
    try:
        subscription=getpass.getpass("Verified private subscription ID (local only): ")
        tenant=getpass.getpass("Original private tenant ID (local only): ")
        owner=getpass.getpass("Original private owner object ID (local only): ")
        app=getpass.getpass("Existing skogssikt-approval-pilot Application (client) ID (local only): ")
        if input("Type PM037_READONLY_ONCE for this one owner-run: ")!=CONFIRM:
            print("HOLD: not confirmed")
            return 2
        report=census(subscription,tenant,owner,app)
        print(json.dumps(report,sort_keys=True,separators=(",",":")))
        return 0 if report["metadata_complete"] else 2
    except (EOFError,KeyboardInterrupt):
        print("HOLD: cancelled")
        return 2


if __name__=="__main__":
    raise SystemExit(main())
