"""A10 host-fit report shape rehearsal. No host queries or authorization."""
import json
import re

SCOPE = "owner_sdk_host_fit_only"
ROLES = ("system", "program_files", "program_files_x86", "local_app_data", "temp")
STAGES = ("architecture", "os_metadata", "capacity")
FALSE = ("acquisition_allowed", "installation_allowed", "compiler_executed")
COMMON = {"decision", "scope", "observation_complete", "network_requests",
          "external_programs_executed", *FALSE}
COMPLETE = {"os_edition", "display_version", "build", "ubr", "architecture",
            "is_64bit_process", "logical_processors", "root_capacity"}
MAX_JSON = 16384


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate_key")
        result[key] = value
    return result


def reject_number(_):
    raise Hold("noninteger_number")


def validate(value):
    require(type(value) is dict, "fields")
    complete = value.get("observation_complete")
    require(type(complete) is bool, "completion")
    require(set(value) == COMMON | (COMPLETE if complete else {"stopped_at"}), "fields")
    require(value["decision"] == "HOLD" and value["scope"] == SCOPE, "scope")
    require(all(value[k] is False for k in FALSE), "authority")
    require(all(integer(value[k], 0, 0) for k in
                ("network_requests", "external_programs_executed")), "activity")
    if not complete:
        require(value["stopped_at"] in STAGES, "stage")
        return False
    require(type(value["os_edition"]) is str and
            re.fullmatch(r"[A-Za-z0-9]{1,40}", value["os_edition"]), "edition")
    require(type(value["display_version"]) is str and
            re.fullmatch(r"[0-9]{2}H[12]", value["display_version"]), "version")
    require(integer(value["build"], 1000, 999999) and integer(value["ubr"], 0, 999999), "build")
    require(value["architecture"] == "AMD64" and value["is_64bit_process"] is True, "architecture")
    require(integer(value["logical_processors"], 1, 4096), "processors")
    rows = value["root_capacity"]
    require(type(rows) is list and len(rows) == len(ROLES), "capacity")
    groups = {}
    for row, role in zip(rows, ROLES):
        require(type(row) is dict and set(row) == {"role", "root_group", "free_gib_floor"},
                "capacity_fields")
        require(row["role"] == role and integer(row["root_group"], 0, 4)
                and integer(row["free_gib_floor"], 0, 1000000), "capacity")
        group, free = row["root_group"], row["free_gib_floor"]
        if group in groups:
            require(groups[group] == free, "capacity_conflict")
        else:
            require(group == len(groups), "group_order")
            groups[group] = free
    return True


def assess(raw):
    """Bounded injected JSON only; even valid shape cannot verify host or authorize."""
    result = dict(decision="HOLD", shape_valid=False, observation_complete=False,
                  host_support_verified=False, provenance_verified=False,
                  acquisition_allowed=False, installation_allowed=False,
                  compiler_execution_allowed=False, browser_execution_allowed=False,
                  google_requests_allowed=False)
    try:
        require(type(raw) is bytes and 0 < len(raw) <= MAX_JSON, "input_limit")
        value = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                           parse_float=reject_number, parse_constant=reject_number)
        complete = validate(value)
        result.update(shape_valid=True, observation_complete=complete,
                      reason="shape_only_no_authority" if complete else "reported_stop_no_authority")
    except Hold as exc:
        result["reason"] = str(exc)
    except (ValueError, UnicodeError, RecursionError, TypeError):
        result["reason"] = "invalid_report"
    return result
