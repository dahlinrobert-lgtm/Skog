"""Owner-run ARM metadata inventory from an existing authenticated Azure CLI.

No storage data plane, login, keys/SAS, role assignments writes, deployment,
restore, policy or source calls. No raw identifiers/errors in report.
The first page only is examined; pagination/caps/denials become incomplete.
"""
from __future__ import annotations

import argparse
from fnmatch import fnmatchcase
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


def collect_policy_followup(sub):
    """Rediscover only the reported one-account/nine-container shape.

    This is not persistent identity binding. A different shape stops before
    the policy GET; matching shape is merely a new metadata observation.
    """
    report = {
        "schema": "pm027_azure_custody_policy_followup_v1",
        "scope": "one_confirmed_subscription_one_container_policy_arm_metadata_only",
        "status": "stopped",
        "policy": None,
        "effective_permissions_verified": False,
        "independent_custody_verified": False,
        "provider_selected": False,
        "provisioning_authorized": False,
        "source_contact_authorized": False,
        "execution_allowed": False,
    }
    if type(sub) is not str or re.fullmatch(UUID, sub) is None:
        return report
    active = _az(["account", "show", "--query", "{id:id,state:state,environment:environmentName}"])
    if (type(active) is not dict or type(active.get("id")) is not str
            or active["id"].lower() != sub.lower() or active.get("state") != "Enabled"
            or active.get("environment") != "AzureCloud"):
        return report
    _, rows = _page(_get(sub, "/subscriptions/" + sub + "/providers/Microsoft.Storage/storageAccounts",
                         STORAGE_API), 1)
    report["status"] = "account_shape_unconfirmed"
    if rows is None or len(rows) != 1:
        return report
    row = rows[0]
    rid = row.get("id")
    match = ACCOUNT_ID.fullmatch(rid) if type(rid) is str else None
    if (not match or match[1].lower() != sub.lower() or match[2].endswith(".")
            or match[3] != match[3].lower() or row.get("location") != "swedencentral"
            or row.get("kind") != "StorageV2"):
        return report
    prefix = rid + "/blobServices/default/containers"
    _, containers = _page(_get(sub, prefix, STORAGE_API), 9)
    report["status"] = "container_shape_unconfirmed"
    if containers is None or len(containers) != 9:
        return report
    flags = [_bool(_map(c.get("properties")).get("hasImmutabilityPolicy")) for c in containers]
    if flags.count(True) != 1 or flags.count(False) != 8:
        return report
    target = containers[flags.index(True)]
    name = target.get("name")
    # Only ordinary Azure container names, no encoded/relative/system paths.
    if (type(name) is not str or not 3 <= len(name) <= 63
            or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) is None):
        return report
    target_id = target.get("id")
    if type(target_id) is not str or target_id.lower() != (prefix + "/" + name).lower():
        return report
    # Duplicate target identity would make even this limited observation ambiguous.
    if sum(type(c.get("id")) is str and c["id"].lower() == target_id.lower()
           for c in containers) != 1:
        return report
    path = prefix + "/" + name + "/immutabilityPolicies/default"
    policy = _get(sub, path, STORAGE_API)
    report["status"] = "policy_unavailable_or_invalid"
    if (type(policy) is not dict or type(policy.get("id")) is not str
            or policy["id"].lower() != path.lower() or type(policy.get("properties")) is not dict):
        return report
    props = policy["properties"]
    period = _days(props.get("immutabilityPeriodSinceCreationInDays"))
    report["policy"] = {
        "state": _enum(props.get("state"), ("Locked", "Unlocked")),
        "retention_days": period if period and period > 0 else None,
        "allow_protected_append_writes": _bool(props.get("allowProtectedAppendWrites")),
        "allow_protected_append_writes_all": _bool(props.get("allowProtectedAppendWritesAll")),
    }
    report["status"] = "policy_metadata_observed_not_readiness"
    if report["policy"]["state"] is None or report["policy"]["retention_days"] is None:
        report["status"] = "policy_metadata_incomplete"
    return report


# Fixed diagnostic probes, not a complete Azure authorization model.
_STORAGE = "Microsoft.Storage/storageAccounts"
_CONTAINER = _STORAGE + "/blobServices/containers"
ROLE_PROBES = {
    "account_write": ("actions", _STORAGE + "/write"),
    "account_delete": ("actions", _STORAGE + "/delete"),
    "key_list": ("actions", _STORAGE + "/listKeys/action"),
    "account_sas": ("actions", _STORAGE + "/listAccountSas/action"),
    "service_sas": ("actions", _STORAGE + "/listServiceSas/action"),
    "delegation_key": ("actions", _STORAGE + "/blobServices/generateUserDelegationKey/action"),
    "restore": ("actions", _STORAGE + "/restoreBlobRanges/action"),
    "policy_write": ("actions", _CONTAINER + "/immutabilityPolicies/write"),
    "policy_delete": ("actions", _CONTAINER + "/immutabilityPolicies/delete"),
    "container_delete": ("actions", _CONTAINER + "/delete"),
    "role_assignment_write": ("actions", "Microsoft.Authorization/roleAssignments/write"),
    "role_definition_write": ("actions", "Microsoft.Authorization/roleDefinitions/write"),
    "blob_write": ("dataActions", _CONTAINER + "/blobs/write"),
    "blob_delete": ("dataActions", _CONTAINER + "/blobs/delete"),
}


def _role_path(value, sub):
    if type(value) is not str:
        return None
    match = re.fullmatch(r"(?:(/subscriptions/(" + UUID + r")))?"
                         r"/providers/Microsoft\.Authorization/roleDefinitions/(" + UUID + r")",
                         value, re.IGNORECASE)
    if not match or (match[2] is not None and match[2].lower() != sub.lower()):
        return None
    return ("/subscriptions/" + sub if match[2] is not None else "") + \
        "/providers/Microsoft.Authorization/roleDefinitions/" + match[3].lower()


def _role_probe_result(obj, path):
    if (type(obj) is not dict or type(obj.get("id")) is not str
            or obj["id"].lower() != path.lower()):
        return None
    entries = _map(obj.get("properties")).get("permissions")
    if type(entries) is not list or not 1 <= len(entries) <= 32:
        return None
    for entry in entries:
        if type(entry) is not dict:
            return None
        for key in ("actions", "notActions", "dataActions", "notDataActions"):
            values = entry.get(key)
            if (type(values) is not list or len(values) > 1000
                    or any(type(v) is not str or not 1 <= len(v) <= 256
                           or re.fullmatch(r"[a-zA-Z0-9._/*-]+", v) is None for v in values)):
                return None
    def matches(values, action):
        return any(fnmatchcase(action.lower(), v.lower()) for v in values)
    return {
        label: any(matches(entry[kind], operation) and
                   not matches(entry["notActions" if kind == "actions" else "notDataActions"], operation)
                   for entry in entries)
        for label, (kind, operation) in ROLE_PROBES.items()
    }


def collect_role_followup(sub):
    """Two reported account/ancestor assignments; no effective-access claims."""
    report = {
        "schema": "pm027_azure_custody_role_followup_v1",
        "scope": "one_confirmed_subscription_two_observed_assignments_role_definitions_only",
        "status": "stopped",
        "observed_assignments": None,
        "distinct_definitions_requested": None,
        "potential_operation_counts": None,
        "effective_permissions_verified": False,
        "independent_custody_verified": False,
        "provider_selected": False,
        "provisioning_authorized": False,
        "source_contact_authorized": False,
        "execution_allowed": False,
    }
    if type(sub) is not str or re.fullmatch(UUID, sub) is None:
        return report
    active = _az(["account", "show", "--query", "{id:id,state:state,environment:environmentName}"])
    if (type(active) is not dict or type(active.get("id")) is not str
            or active["id"].lower() != sub.lower() or active.get("state") != "Enabled"
            or active.get("environment") != "AzureCloud"):
        return report
    base = "/subscriptions/" + sub
    _, rows = _page(_get(sub, base + "/providers/Microsoft.Storage/storageAccounts", STORAGE_API), 1)
    report["status"] = "account_shape_unconfirmed"
    if rows is None or len(rows) != 1:
        return report
    row = rows[0]
    rid = row.get("id")
    match = ACCOUNT_ID.fullmatch(rid) if type(rid) is str else None
    if (not match or match[1].lower() != sub.lower() or match[2].endswith(".")
            or match[3] != match[3].lower() or row.get("location") != "swedencentral"
            or row.get("kind") != "StorageV2"):
        return report
    _, assignments = _page(_get(sub, rid + "/providers/Microsoft.Authorization/roleAssignments",
                                AUTH_API, role_filter=True), 2)
    report["status"] = "assignment_shape_unconfirmed"
    if assignments is None or len(assignments) != 2:
        return report
    scopes, ids, paths = [], [], []
    for assignment in assignments:
        props = _map(assignment.get("properties"))
        scope = props.get("scope")
        # Only same account, same resource group or same subscription.
        # Other ancestors (management group/tenant) stop this limited review.
        allowed = (rid.lower(), (base + "/resourceGroups/" + match[2]).lower(), base.lower())
        if type(scope) is not str or scope.lower() not in allowed:
            return report
        scopes.append(scope.lower())
        aid = assignment.get("id")
        if (type(aid) is not str or re.fullmatch(re.escape(scope) +
                r"/providers/Microsoft\.Authorization/roleAssignments/" + UUID,
                aid, re.IGNORECASE) is None):
            return report
        ids.append(aid.lower())
        path = _role_path(props.get("roleDefinitionId"), sub)
        if path is None:
            return report
        paths.append(path)
    if len(set(ids)) != 2 or scopes.count(rid.lower()) != 1:
        return report
    report["observed_assignments"] = 2
    definitions = {}
    for path in sorted(set(paths)):
        definitions[path] = _role_probe_result(_get(sub, path, AUTH_API), path)
    report["distinct_definitions_requested"] = len(definitions)
    counts = {}
    for label in ROLE_PROBES:
        observed = [definitions[path][label] if definitions[path] is not None else None
                    for path in paths]
        counts[label] = {"pattern_allows": observed.count(True),
                         "pattern_not_granted": observed.count(False),
                         "unknown": observed.count(None)}
    report["potential_operation_counts"] = counts
    report["status"] = ("role_metadata_incomplete" if any(v is None for v in definitions.values())
                        else "role_patterns_observed_not_effective_access")
    return report



# Scope census reports only aggregate metadata from one previously observed
# container shape, never effective access or proof of ancestor membership.
SCOPE_MAX_ROWS = 32
SCOPE_LABELS = ("container", "account", "resource_group", "subscription",
                "management_group_unverified", "tenant_root_unverified")
PRINCIPAL_LABELS = ("User", "Group", "ServicePrincipal", "ForeignGroup", "Device",
                    "AgentUser", "AgentServicePrincipal", "unknown")


def _scope_label(scope, known):
    if type(scope) is not str:
        return None
    if scope.lower() in known:
        return known[scope.lower()]
    if re.fullmatch(r"/providers/Microsoft\.Management/managementGroups/[A-Za-z0-9_.()-]{1,90}",
                    scope, re.IGNORECASE):
        return "management_group_unverified"
    if scope == "/":
        return "tenant_root_unverified"
    return None


def _condition_label(props):
    v = props.get("condition")
    return ("present" if type(v) is str and bool(v.strip()) else
            "absent" if "condition" in props and v is None else "unknown")


def _counts(values, labels):
    return {k: values.count(k) for k in labels}


def _presence(props, key):
    rows = props.get(key)
    if (type(rows) is not list or len(rows) > SCOPE_MAX_ROWS
            or any(type(row) is not dict or type(row.get("id")) is not str
                   or re.fullmatch(UUID, row["id"]) is None for row in rows)):
        return "unknown"
    return "present" if rows else "absent"


def _scope_page(obj, known, kind):
    status, rows = _page(obj, SCOPE_MAX_ROWS)
    omitted = {"status": status, "count": None}
    if rows is None:
        return omitted
    props_list, labels, ids = [], [], set()
    for row in rows:
        props = row.get("properties")
        if type(props) is not dict:
            return {"status": "invalid_assignment_metadata", "count": None}
        scope = props.get("scope")
        label = _scope_label(scope, known)
        aid = row.get("id")
        if (label is None or type(aid) is not str
                or re.fullmatch(re.escape(scope.rstrip("/")) +
                                r"/providers/Microsoft\.Authorization/" + kind + "/" + UUID,
                                aid, re.IGNORECASE) is None
                or aid.lower() in ids):
            return {"status": "invalid_assignment_metadata", "count": None}
        ids.add(aid.lower())
        props_list.append(props)
        labels.append(label)
    result = {"status": status, "count": len(rows),
              "scope_counts": _counts(labels, SCOPE_LABELS),
              "condition_counts": _counts([_condition_label(p) for p in props_list],
                                          ("present", "absent", "unknown"))}
    if kind == "roleAssignments":
        types = []
        for p in props_list:
            pid = p.get("principalId")
            typ = p.get("principalType")
            valid_id = type(pid) is str and re.fullmatch(UUID, pid) is not None
            types.append(typ if valid_id and type(typ) is str and typ in PRINCIPAL_LABELS
                         else "unknown")
        result["principal_type_counts"] = _counts(types, PRINCIPAL_LABELS)
    else:
        for field in ("isSystemProtected", "doNotApplyToChildScopes"):
            values = [_bool(p.get(field)) for p in props_list]
            result[field + "_counts"] = {"true": sum(v is True for v in values),
                                        "false": sum(v is False for v in values),
                                        "unknown": sum(v is None for v in values)}
        for field in ("principals", "excludePrincipals"):
            result[field + "_presence_counts"] = _counts(
                [_presence(p, field) for p in props_list], ("present", "absent", "unknown"))
    if (any(label.endswith("_unverified") for label in labels)
            or any(isinstance(v, dict) and v.get("unknown", 0) > 0 for v in result.values())):
        result["status"] = "page_observed_with_unknown_metadata"
    return result


def _collect_scope_observation(sub):
    """Five CLI calls max: only selected-shape container at/above metadata.

    No Graph, PIM, role-definition reads, deny evaluation, effective permissions,
    provider selection, data plane, new resources or automatic escalation.
    """
    report = {
        "schema": "pm027_azure_custody_scope_followup_v1",
        "scope": "one_confirmed_subscription_one_shape_matched_container_at_or_above_metadata",
        "status": "stopped",
        "role_assignment_metadata": None, "deny_assignment_metadata": None,
        "group_membership_verified": False, "pim_verified": False,
        "management_group_ancestry_verified": False, "principal_mapping_verified": False,
        "effective_permissions_verified": False, "independent_custody_verified": False,
        "provider_selected": False, "provisioning_authorized": False,
        "source_contact_authorized": False, "execution_allowed": False,
    }
    if type(sub) is not str or re.fullmatch(UUID, sub) is None:
        return report, None, None
    active = _az(["account", "show", "--query", "{id:id,state:state,environment:environmentName}"])
    if (type(active) is not dict or type(active.get("id")) is not str
            or active["id"].lower() != sub.lower() or active.get("state") != "Enabled"
            or active.get("environment") != "AzureCloud"):
        return report, None, None
    base = "/subscriptions/" + sub
    _, rows = _page(_get(sub, base + "/providers/Microsoft.Storage/storageAccounts", STORAGE_API), 1)
    report["status"] = "account_shape_unconfirmed"
    if rows is None or len(rows) != 1:
        return report, None, None
    row = rows[0]
    rid = row.get("id")
    match = ACCOUNT_ID.fullmatch(rid) if type(rid) is str else None
    if (not match or match[1].lower() != sub.lower() or match[2].endswith(".")
            or match[3] != match[3].lower() or row.get("location") != "swedencentral"
            or row.get("kind") != "StorageV2"):
        return report, None, None
    prefix = rid + "/blobServices/default/containers"
    _, containers = _page(_get(sub, prefix, STORAGE_API), 9)
    report["status"] = "container_shape_unconfirmed"
    if containers is None or len(containers) != 9:
        return report, None, None
    flags = [_bool(_map(c.get("properties")).get("hasImmutabilityPolicy")) for c in containers]
    if flags.count(True) != 1 or flags.count(False) != 8:
        return report, None, None
    # Validate all identities, not only the target. Never follow a returned URL.
    validated = []
    for c in containers:
        name, cid = c.get("name"), c.get("id")
        if (type(name) is not str or not 3 <= len(name) <= 63
                or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) is None
                or type(cid) is not str or cid.lower() != (prefix + "/" + name).lower()):
            return report, None, None
        validated.append(prefix + "/" + name)
    if len(set(p.lower() for p in validated)) != 9:
        return report, None, None
    target = validated[flags.index(True)]
    known = {target.lower(): "container", rid.lower(): "account",
             (base + "/resourceGroups/" + match[2]).lower(): "resource_group",
             base.lower(): "subscription"}
    raw_roles = None
    for kind, field in (("roleAssignments", "role_assignment_metadata"),
                        ("denyAssignments", "deny_assignment_metadata")):
        result = _get(sub, target + "/providers/Microsoft.Authorization/" + kind,
                      AUTH_API, role_filter=True)
        report[field] = _scope_page(result, known, kind)
        if kind == "roleAssignments":
            raw_roles = result
    report["status"] = (
        "scope_metadata_observed_not_effective_access"
        if all(report[f]["status"] == "returned_page_observed"
               for f in ("role_assignment_metadata", "deny_assignment_metadata"))
        else "scope_metadata_incomplete")
    return report, raw_roles, known


def collect_scope_followup(sub):
    # Public original mode: no identifiers or raw assignment rows are returned.
    report, _, _ = _collect_scope_observation(sub)
    return report


def collect_scope_role_followup(sub):
    """Repeat the exact owner-observed shape, then read at most five role definitions.

    Aggregates definition-pattern matches by returned assignment scope only.
    Does not apply resource-scope semantics or identify an effective grant.
    """
    observed, raw_roles, known = _collect_scope_observation(sub)
    report = {**observed,
              "schema": "pm027_azure_custody_scope_role_followup_v1",
              "scope": "one_confirmed_subscription_five_shape_matched_assignments_role_definitions_only",
              "scope_observation_status": observed["status"],
              "status": "scope_role_shape_unconfirmed",
              "distinct_definitions_requested": None,
              "potential_operation_counts_by_assignment_scope": None,
              "scope_applicability_evaluated": False}
    roles = observed["role_assignment_metadata"]
    denies = observed["deny_assignment_metadata"]
    expected_scopes = {k: {"container":3,"account":1,"subscription":1}.get(k,0) for k in SCOPE_LABELS}
    expected_types = {k: {"User":1,"ServicePrincipal":4}.get(k,0) for k in PRINCIPAL_LABELS}
    if (observed["status"] != "scope_metadata_observed_not_effective_access"
            or roles["count"] != 5 or denies["count"] != 0
            or roles["scope_counts"] != expected_scopes
            or roles["principal_type_counts"] != expected_types
            or roles["condition_counts"] != {"present":0,"absent":5,"unknown":0}):
        return report
    _, rows = _page(raw_roles, 5)
    if rows is None or len(rows) != 5:
        return report
    # Validate all referenced definition paths before any definition GET.
    # No raw role IDs, principal IDs or returned links appear in the report.
    assignments = []
    for row in rows:
        props = row["properties"]
        role_path = _role_path(props.get("roleDefinitionId"), sub)
        label = _scope_label(props.get("scope"), known)
        if role_path is None or label not in ("container","account","subscription"):
            report["status"] = "scope_role_definition_reference_unconfirmed"
            return report
        assignments.append((label, role_path))
    definitions = {}
    for path in sorted({path for _,path in assignments}):
        definitions[path] = _role_probe_result(_get(sub,path,AUTH_API),path)
    report["distinct_definitions_requested"] = len(definitions)
    counts = {}
    for scope in ("container","account","subscription"):
        selected = [definitions[path] for label,path in assignments if label == scope]
        counts[scope] = {}
        for op in ROLE_PROBES:
            values = [d[op] if d is not None else None for d in selected]
            counts[scope][op] = {"pattern_allows":values.count(True),
                                 "pattern_not_granted":values.count(False),
                                 "unknown":values.count(None)}
    report["potential_operation_counts_by_assignment_scope"] = counts
    report["status"] = ("scope_role_patterns_incomplete" if any(v is None for v in definitions.values())
                        else "scope_role_patterns_observed_not_effective_access")
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscription",required=True)
    parser.add_argument("--confirm-private-subscription",action="store_true",required=True)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument("--policy-followup", action="store_true",
                        help="read only the reported single container policy; no readiness decision")
    modes.add_argument("--role-followup", action="store_true",
                       help="classify limited role-definition patterns, not effective access")
    modes.add_argument("--scope-followup", action="store_true",
                       help="classify limited container role/deny metadata, not effective access")
    modes.add_argument("--scope-role-followup", action="store_true",
                       help="classify five shape-matched assignment role definitions by scope; not effective access")
    args=parser.parse_args()
    result=(collect_scope_role_followup(args.subscription) if args.scope_role_followup else
            collect_scope_followup(args.subscription) if args.scope_followup else
            collect_role_followup(args.subscription) if args.role_followup else
            collect_policy_followup(args.subscription) if args.policy_followup else collect(args.subscription))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
    return 0 if result["status"] in ("metadata_observed_not_readiness","incomplete_metadata",
                                        "policy_metadata_observed_not_readiness","policy_metadata_incomplete",
                                        "role_patterns_observed_not_effective_access","role_metadata_incomplete",
                                        "scope_metadata_observed_not_effective_access","scope_metadata_incomplete",
                                        "scope_role_patterns_observed_not_effective_access",
                                        "scope_role_patterns_incomplete") else 1


if __name__=="__main__":
    sys.exit(main())
