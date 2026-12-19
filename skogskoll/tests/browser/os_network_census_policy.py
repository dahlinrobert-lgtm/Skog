"""Owner-local network census report shape only; never proves isolation."""
import json
from sdk_host_fit_policy import Hold, require, integer, pairs, reject_number

SCOPE = "owner_local_network_census_only"
MAX_JSON = 4096
MAX_ADAPTERS = 128
MAX_ROUTES = 4096
ADAPTERS = ("hardware_up", "hardware_other", "nonhardware_up",
            "nonhardware_other", "unknown_up", "unknown_other")
ROUTES = ("ipv4_default", "ipv6_default", "other")
FALSE = ("network_configuration_changed", "signature_checked",
         "trust_store_accessed", "isolation_verified", "restoration_verified",
         "acquisition_allowed", "installation_allowed")
COMMON = {"decision", "scope", "observation_complete", "local_provider_calls",
          "explicit_network_probes", *FALSE}
COMPLETE = {"adapter_count", "adapter_classes", "route_count", "route_classes"}
STOPS = ("scope", "module_origin", "adapters", "routes", "report")


def counts(value, names, count, limit):
    require(type(value) is dict and set(value) == set(names), "count_fields")
    require(integer(count, 0, limit)
            and all(integer(value[k], 0, limit) for k in names), "count_range")
    require(sum(value.values()) == count, "count_reconciliation")


def assess(raw):
    result = dict(decision="HOLD", shape_valid=False, observation_complete=False,
                  isolation_verified=False, restoration_verified=False,
                  live_execution_allowed=False, acquisition_allowed=False,
                  installation_allowed=False, browser_execution_allowed=False)
    try:
        require(type(raw) is bytes and 0 < len(raw) <= MAX_JSON, "input_limit")
        v = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                       parse_float=reject_number, parse_constant=reject_number)
        require(type(v) is dict and type(v.get("observation_complete")) is bool, "fields")
        complete = v["observation_complete"]
        require(set(v) == COMMON | (COMPLETE if complete else {"stopped_at"}), "fields")
        require(v["scope"] == SCOPE and v["decision"] == "HOLD", "scope")
        require(all(v[k] is False for k in FALSE), "authority")
        require(integer(v["explicit_network_probes"], 0, 0), "probes")
        require(integer(v["local_provider_calls"], 2 if complete else 0, 2), "calls")
        if complete:
            counts(v["adapter_classes"], ADAPTERS, v["adapter_count"], MAX_ADAPTERS)
            counts(v["route_classes"], ROUTES, v["route_count"], MAX_ROUTES)
            result.update(shape_valid=True, observation_complete=True,
                          reason="shape_only_not_isolation")
        else:
            require(v["stopped_at"] in STOPS, "stage")
            expected = {"scope": (0,), "module_origin": (0,), "adapters": (0, 1),
                        "routes": (1, 2), "report": (2,)}
            require(v["local_provider_calls"] in expected[v["stopped_at"]], "stage_calls")
            result.update(shape_valid=True, reason="reported_stop_no_authority")
    except Hold as exc:
        result["reason"] = str(exc)
    except (ValueError, UnicodeError, RecursionError, TypeError):
        result["reason"] = "invalid_report"
    return result
