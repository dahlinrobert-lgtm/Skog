#!/usr/bin/env python3
"""PM037/038 targeted owner-only read-only ARM role diagnostics; no authority."""
from __future__ import annotations

import getpass
import json
import os
import re
import subprocess
import sys
import uuid
from urllib.parse import urlencode

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 100
GRAPH = "https://graph.microsoft.com/v1.0"
ARM = "https://management.azure.com"
CONFIRM = "PM037_ARM_DIAGNOSTIC_ONCE"
PILOT_NAME = "skogssikt-approval-pilot"
# Only fixed tokens may leave the process, never error text, IDs or URLs.
ERROR_CODES = frozenset({"AuthorizationFailed","AuthenticationFailed","InvalidAuthenticationToken",
                         "InvalidFilter","InvalidRequestContent","BadRequest","Forbidden",
                         "TooManyRequests","SubscriptionNotFound","ResourceNotFound"})


class Hold(ValueError):
    def __init__(self, category, code=None):
        super().__init__(category)
        self.category = category
        self.code = code


def guid(value):
    try:
        if not isinstance(value,str) or str(uuid.UUID(value)) != value:
            raise ValueError
        return value
    except (ValueError,TypeError,AttributeError):
        raise Hold("invalid_identifier") from None


def require(condition, category="response_mismatch"):
    if not condition:
        raise Hold(category)


def selected(path, names):
    return GRAPH + path + "?" + urlencode({"$select":names})


def unique_pairs(pairs):
    result = {}
    for key,value in pairs:
        require(key not in result, "invalid_json")
        result[key] = value
    return result


def error_token(*streams):
    found = set()
    for raw in streams:
        text = raw.decode("utf-8",errors="replace")
        for code in ERROR_CODES:
            if re.search(r"(?<![A-Za-z0-9_])"+re.escape(code)+r"(?![A-Za-z0-9_])", text):
                found.add(code)
    return next(iter(found)) if len(found)==1 else None


def cli(args):
    env = dict(os.environ,AZURE_EXTENSION_USE_DYNAMIC_INSTALL="no",
               AZURE_CORE_COLLECT_TELEMETRY="no",AZURE_CORE_ONLY_SHOW_ERRORS="true")
    try:
        p = subprocess.run(["az",*args,"--only-show-errors","--output","json"],
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,
                           check=False,env=env)
    except subprocess.TimeoutExpired:
        raise Hold("cli_timeout") from None
    except OSError:
        raise Hold("cli_unavailable") from None
    require(len(p.stdout)<=MAX_BYTES and len(p.stderr)<=MAX_BYTES,"response_oversized")
    if p.returncode != 0:
        raise Hold("cli_nonzero",error_token(p.stdout,p.stderr))
    try:
        obj=json.loads(p.stdout.decode("utf-8"),object_pairs_hook=unique_pairs,
                       parse_constant=lambda _: (_ for _ in ()).throw(Hold("invalid_json")))
    except (UnicodeError,json.JSONDecodeError):
        raise Hold("invalid_json") from None
    require(isinstance(obj,dict),"response_shape")
    return obj


def diagnostic(subscription,tenant,owner,app_id,*,runner=cli):
    report={"schema_version":1,"scope":"pm037_038_subscription_role_diagnostic_only",
            "status":"held","stage":"input","cli_invocations":0,"context_matches":False,
            "owner_matches":False,"pilot_sp_matches":False,"returned_subscription_role_count":None,
            "diagnostic_category":None,"observed_error_token":None,"role_page_complete":False,
            "effective_permissions_verified":False,"fresh_mfa_verified":False,
            "independent_verifier_verified":False,"independent_checkpoint_verified":False,
            "approval_authority_verified":False,"publication_authorized":False,
            "execution_authorized":False}
    def call(stage,args):
        report["stage"]=stage
        require(report["cli_invocations"]<4,"call_bound")
        report["cli_invocations"]+=1
        result=runner(args)
        require(isinstance(result,dict),"response_shape")
        return result
    def get(stage,url):
        return call(stage,["rest","--method","get","--url",url,"--subscription",subscription])
    try:
        subscription,tenant,owner,app_id=map(guid,(subscription,tenant,owner,app_id))
        require(len({subscription,tenant,owner,app_id})==4,"invalid_identifier")
        ctx=call("context",["account","show"])
        require(ctx.get("id")==subscription and ctx.get("tenantId")==tenant
                and ctx.get("state")=="Enabled" and ctx.get("environmentName")=="AzureCloud"
                and isinstance(ctx.get("user"),dict) and ctx["user"].get("type")=="user","context_mismatch")
        report["context_matches"]=True
        me=get("owner",selected("/me","id"))
        require(me.get("id")==owner,"owner_mismatch")
        report["owner_matches"]=True
        sp=get("service_principal",selected(f"/servicePrincipals(appId='{app_id}')",
               "id,appId,displayName,appOwnerOrganizationId,accountEnabled,appRoleAssignmentRequired,servicePrincipalType"))
        sp_id=guid(sp.get("id"))
        require(len({subscription,tenant,owner,app_id,sp_id})==5
                and sp.get("appId")==app_id and sp.get("displayName")==PILOT_NAME
                and sp.get("appOwnerOrganizationId")==tenant and sp.get("servicePrincipalType")=="Application"
                and sp.get("accountEnabled") is True and sp.get("appRoleAssignmentRequired") is True,"pilot_sp_mismatch")
        report["pilot_sp_matches"]=True
        url=ARM+f"/subscriptions/{subscription}/providers/Microsoft.Authorization/roleAssignments?"+urlencode(
            {"api-version":"2022-04-01","$filter":f"principalId eq {sp_id}"})
        result=get("subscription_roles",url)
        require(all(result.get(k) is None for k in ("nextLink","@odata.nextLink","@odata.deltaLink")),"pagination_or_continuation")
        rows=result.get("value")
        require(isinstance(rows,list) and all(isinstance(row,dict) for row in rows),"response_shape")
        require(len(rows)<=MAX_ROWS,"row_bound")
        for row in rows:
            require(isinstance(row.get("properties"),dict),"response_shape")
            require(row["properties"].get("principalId")==sp_id,"principal_mismatch")
        report.update(returned_subscription_role_count=len(rows),role_page_complete=True,
                      status="metadata_observed_not_readiness",stage="complete")
    except Hold as exc:
        # Only bounded internal categories and enumerated token; raw text never output.
        report["diagnostic_category"]=exc.category if exc.category in {
            "invalid_identifier","context_mismatch","owner_mismatch","pilot_sp_mismatch",
            "call_bound","cli_timeout","cli_unavailable","response_oversized","cli_nonzero",
            "invalid_json","response_shape","response_mismatch","pagination_or_continuation",
            "row_bound","principal_mismatch"} else "unknown_error"
        report["observed_error_token"]=exc.code if exc.code in ERROR_CODES else None
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError):
        report["diagnostic_category"]="unknown_error"
    return report


def main():
    if sys.argv[1:]==["--plan"]:
        print("Four bounded CLI invocations: account context, Graph me and existing pilot SP, exact principal-filtered ARM role page. No pagination or writes.")
        return 0
    if sys.argv[1:]!=["--owner-run"] or not sys.stdin.isatty():
        print("HOLD: explicit interactive private Cloud Shell --owner-run required")
        return 2
    try:
        sub=getpass.getpass("Verified private subscription ID (local only): ")
        tenant=getpass.getpass("Original private tenant ID (local only): ")
        owner=getpass.getpass("Original private owner object ID (local only): ")
        app=getpass.getpass("Existing skogssikt-approval-pilot Application (client) ID (local only): ")
        if input("Type PM037_ARM_DIAGNOSTIC_ONCE for this one owner-run: ")!=CONFIRM:
            print("HOLD: not confirmed")
            return 2
        report=diagnostic(sub,tenant,owner,app)
        print(json.dumps(report,sort_keys=True,separators=(",",":")))
        return 0 if report["role_page_complete"] else 2
    except (EOFError,KeyboardInterrupt):
        print("HOLD: cancelled")
        return 2


if __name__=="__main__":
    raise SystemExit(main())
