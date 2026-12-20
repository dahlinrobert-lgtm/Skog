"""Paired owner-local census shape and comparison, never external isolation proof."""
import json
from sdk_host_fit_policy import Hold, require, pairs, reject_number
from os_network_census_policy import assess, SCOPE, MAX_JSON

REHEARSAL_SCOPE = "owner_local_network_rehearsal_only"


def phase_report(raw, expected_phase):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_JSON, "input_limit")
    v = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                   parse_float=reject_number, parse_constant=reject_number)
    require(type(v) is dict and v.get("scope") == REHEARSAL_SCOPE
            and v.get("phase") == expected_phase, "phase_scope")
    v.pop("phase")
    v["scope"] = SCOPE
    r = assess(json.dumps(v, separators=(",", ":")).encode())
    require(r["shape_valid"] and r["observation_complete"], "phase_incomplete")
    return v


def compare(baseline_raw, offline_raw, restored_raw):
    result = dict(decision="HOLD", comparison_complete=False,
                  isolation_verified=False, restoration_verified=False,
                  service_quiescence_verified=False, live_execution_allowed=False,
                  acquisition_allowed=False, installation_allowed=False,
                  browser_execution_allowed=False)
    try:
        base = assess(baseline_raw)
        require(base["shape_valid"] and base["observation_complete"], "baseline_shape")
        baseline = json.loads(baseline_raw.decode("utf-8", "strict"))
        offline = phase_report(offline_raw, "offline")
        restored = phase_report(restored_raw, "restored")
        ac, rc = offline["adapter_classes"], offline["route_classes"]
        # Positive observations are only prompts to investigate, not proof either way.
        result.update(
            comparison_complete=True,
            offline_hardware_or_unknown_up=(ac["hardware_up"] + ac["unknown_up"] > 0),
            offline_nonhardware_up=(ac["nonhardware_up"] > 0),
            offline_default_routes=(rc["ipv4_default"] + rc["ipv6_default"] > 0),
            restored_counts_match_baseline=all(
                restored[k] == baseline[k]
                for k in ("adapter_count", "adapter_classes", "route_count", "route_classes")),
            reason="aggregate_comparison_only",
        )
    except Hold as exc:
        result["reason"] = str(exc)
    except (ValueError, UnicodeError, RecursionError, TypeError):
        result["reason"] = "invalid_report"
    return result
