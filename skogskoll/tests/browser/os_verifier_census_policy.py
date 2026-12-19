"""Bounded owner OS verifier census shapes; no local queries or trust decisions."""
import json
import re
from sdk_host_fit_policy import Hold, require, integer, pairs, reject_number

NAMED = ("powershell.exe", "System.Management.Automation.dll",
         "Microsoft.PowerShell.Security.dll", "Microsoft.PowerShell.Security.psd1",
         "module.Security.dll", "wintrust.dll", "crypt32.dll", "cryptnet.dll",
         "softpub.dll", "mssip32.dll")
ASSEMBLIES = ("System.Management.Automation", "Microsoft.PowerShell.Security")
FILE_SCOPE = "existing_os_verifier_file_census_only"
GAC_SCOPE = "existing_os_verifier_gac_census_only"
FALSE = ("signature_checked", "trust_store_accessed", "provenance_verified",
         "acquisition_allowed", "installation_allowed")
COMMON = {"decision", "scope", "observation_complete", "network_requests",
          "external_programs_executed", *FALSE}
MAX_JSON = 32768


def file_pin(row):
    require(integer(row["bytes"], 1, 33554432) and type(row["sha256"]) is str
            and re.fullmatch(r"[a-f0-9]{64}", row["sha256"]), "file_identity")


def named(value):
    require(type(value["ps_version"]) is str and
            re.fullmatch(r"5\.1\.[0-9]{1,6}\.[0-9]{1,6}", value["ps_version"]), "version")
    rows = value["files"]
    require(type(rows) is list and len(rows) == len(NAMED), "file_count")
    count = 0
    for row, name in zip(rows, NAMED):
        require(type(row) is dict and row.get("name") == name, "file_order")
        if row.get("state") == "observed":
            require(set(row) == {"name", "state", "bytes", "sha256"}, "file_fields")
            file_pin(row)
            count += 1
        else:
            require(set(row) == {"name", "state"} and row["state"] == "not_observed", "file_fields")
    return count


def gac(value):
    require(integer(value["prior_pins_checked"], 7, 7) and value["prior_pins_unchanged"] is True,
            "prior_pins")
    rows = value["candidates"]
    require(type(rows) is list and len(rows) <= 32, "candidate_count")
    seen, names, per_path = set(), set(), {}
    for row in rows:
        require(type(row) is dict and set(row) == {"name", "bucket", "version_dir",
                                                 "bytes", "sha256"}, "candidate_fields")
        require(row["name"] in ASSEMBLIES and row["bucket"] in ("GAC_MSIL", "GAC_64")
                and type(row["version_dir"]) is str and re.fullmatch(
                r"v4\.0_[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}__[0-9a-f]{16}",
                row["version_dir"]), "candidate_scope")
        key = (row["name"], row["bucket"], row["version_dir"])
        require(key not in seen, "duplicate_candidate")
        seen.add(key)
        per_path[key[:2]] = per_path.get(key[:2], 0) + 1
        require(per_path[key[:2]] <= 8, "candidate_count")
        names.add(row["name"])
        file_pin(row)
    loaded = value["loaded_observations"]
    require(type(loaded) is list and len(loaded) == len(ASSEMBLIES), "loaded_count")
    for row, name in zip(loaded, ASSEMBLIES):
        require(type(row) is dict and set(row) == {"name", "state"} and row["name"] == name,
                "loaded_fields")
        require(row["state"] in ("not_loaded", "matches_named_gac_path", "outside_observed_paths"),
                "loaded_state")
        require(row["state"] != "matches_named_gac_path" or name in names, "loaded_binding")
    return len(rows)


def assess(raw):
    result = dict(decision="HOLD", shape_valid=False, observation_complete=False,
                  provenance_verified=False, signature_verified=False,
                  acquisition_allowed=False, installation_allowed=False,
                  google_requests_allowed=False, browser_execution_allowed=False)
    try:
        require(type(raw) is bytes and 0 < len(raw) <= MAX_JSON, "input_limit")
        v = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                       parse_float=reject_number, parse_constant=reject_number)
        require(type(v) is dict, "fields")
        scope, complete = v.get("scope"), v.get("observation_complete")
        require(scope in (FILE_SCOPE, GAC_SCOPE) and type(complete) is bool, "scope")
        extra = ({"ps_version", "files"} if scope == FILE_SCOPE else
                 {"prior_pins_checked", "prior_pins_unchanged", "candidates", "loaded_observations"})
        require(set(v) == COMMON | (extra if complete else {"stopped_at"}), "fields")
        require(v["decision"] == "HOLD" and all(v[k] is False for k in FALSE), "authority")
        require(all(integer(v[k], 0, 0) for k in ("network_requests", "external_programs_executed")), "activity")
        if complete:
            count = named(v) if scope == FILE_SCOPE else gac(v)
            result.update(shape_valid=True, observation_complete=True, observed_count=count,
                          reason="shape_only_no_authority")
        else:
            stages = ("scope", "file_inventory") if scope == FILE_SCOPE else (
                "scope", "prior_pins", "gac_census", "loaded_state", "pin_recheck")
            require(v["stopped_at"] in stages, "stage")
            result.update(shape_valid=True, reason="reported_stop_no_authority")
    except Hold as exc:
        result["reason"] = str(exc)
    except (ValueError, UnicodeError, RecursionError, TypeError):
        result["reason"] = "invalid_report"
    return result
