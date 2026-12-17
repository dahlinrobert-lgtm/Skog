"""Offline cross-review of the plan ZIP and local egress census ZIP.

Expected context/digests come from independently inspected GitHub metadata and
logs. Receipt is decision support, never permission, firewall proof, a trusted
owner approval, or a claim that the next hosted job uses the same machine.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from scripts import rewetting_pilot_artifact_review as artifact
from scripts import rewetting_pilot_egress_observation as census
from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_plan_only as base

require = artifact.require
ReviewRejected = artifact.ReviewRejected
NAMES = {"egress-observation.json", "SHA256SUMS"}


@dataclass(frozen=True)
class EgressExpected:
    revision: str
    run_id: str
    run_attempt: str
    artifact_id: str
    archive_bytes: int
    archive_sha256: str
    report_sha256: str

    def __post_init__(self):
        # Same independently obtained identity/digest formats; the final digest
        # refers specifically to the census report rather than the plan.
        artifact.Expected(self.revision,self.run_id,self.run_attempt,self.artifact_id,
                          self.archive_bytes,self.archive_sha256,self.report_sha256)


def _count(value):
    return type(value) is int and 0 <= value <= census.MAX_FILE


def _observations(value):
    require(type(value) is dict and set(value) == set(census.FILES),"invalid_observation_keys")
    for key,row in value.items():
        require(type(row) is dict,"invalid_observation")
        if row == {"status":"unknown"}:
            continue
        require(row.get("status") == "observed","invalid_observation_status")
        fields = set(row)-{"status"}
        if key == "ipv4":
            name = "up_nonreject_default_entries"
            require(fields == {name} and _count(row[name]),"invalid_ipv4_summary")
        elif key == "ipv6":
            name = "up_nonreject_unqualified_default_entries"
            require(fields == {name} and _count(row[name]),"invalid_ipv6_summary")
        elif key == "capabilities":
            require(fields == {"effective_cap_net_admin"} and
                    type(row["effective_cap_net_admin"]) is bool,"invalid_capability_summary")
        elif key == "nss":
            require(fields == {"files_token","dns_token","resolve_token"} and
                    all(type(row[x]) is bool for x in fields),"invalid_nss_summary")
        elif key == "resolver":
            require(fields == {"nameserver_declarations","address_classes"} and
                    _count(row["nameserver_declarations"]),"invalid_resolver_summary")
            classes = row["address_classes"]
            require(type(classes) is dict and set(classes)=={"loopback","link_local","global_unicast","other"}
                    and all(_count(n) for n in classes.values()) and
                    sum(classes.values())==row["nameserver_declarations"],"invalid_resolver_counts")
    return all(row["status"]=="observed" for row in value.values())


def _report(raw, expected, plan):
    try:
        report = json.loads(raw)
    except (ValueError,UnicodeError,RecursionError):
        raise ReviewRejected("invalid_census_json") from None
    require(type(report) is dict,"invalid_census")
    obs = report.get("observations")
    complete = _observations(obs)
    flags = report.get("environment_override_present")
    require(type(flags) is dict and set(flags)==set(base.OVERRIDES) and
            all(type(value) is bool for value in flags.values()),"invalid_override_flags")
    host = urlsplit(json.loads(gate.canonical_plan(plan.revision))["layer_url"]).hostname
    exact = {
        "schema":"rewetting-egress-observation-v1",
        "status":"local_census_only",
        "repository":base.REPOSITORY,
        "checkout_revision":expected.revision,
        "workflow_revision":expected.revision,
        "workflow_ref":f"{base.REPOSITORY}/{census.WORKFLOW}@{base.REF}",
        "run_id":expected.run_id,
        "run_attempt":expected.run_attempt,
        "runner_environment":"github-hosted","runner_os":"Linux","runner_arch":"X64",
        "declared_plan_revision":plan.revision,
        "declared_plan_sha256":plan.plan_sha256,
        "plan_artifact_retrieved_by_this_job":False,
        "observations":obs,
        "all_local_observations_available":complete,
        "environment_override_present":flags,
        "declared_candidate_transport_policy":{"authority":host,"port":443,"ipv4_only":True,
                                               "proxy":False,"redirects":False,"retries":0,"fallback":False},
        "dns_queries_performed":False,"network_probes_performed":False,
        "source_contact_performed":False,"firewall_policy_verified":False,
        "runner_egress_verified":False,"same_host_for_future_run_verified":False,
        "owner_approval_verified":False,"execution_allowed":False,"live_enabled":False,
        "publication_allowed":False,
    }
    require(raw==base.canonical_json(exact),"census_context_mismatch")
    return obs,complete,any(flags.values())


def review(plan_raw, plan_expected, egress_raw, egress_expected):
    require(type(plan_expected) is artifact.Expected and
            type(egress_expected) is EgressExpected,"invalid_expected_context")
    require(plan_expected.run_id != egress_expected.run_id and
            plan_expected.artifact_id != egress_expected.artifact_id,"reused_identity")
    plan_receipt = artifact.review(plan_raw,plan_expected)
    require(type(egress_raw) is bytes and 0<len(egress_raw)<=artifact.MAX_ZIP and
            len(egress_raw)==egress_expected.archive_bytes,"census_archive_size_mismatch")
    require(base.sha256(egress_raw)==egress_expected.archive_sha256,"census_archive_digest_mismatch")
    files = artifact._members(egress_raw,NAMES)
    raw = files["egress-observation.json"]
    digest=base.sha256(raw)
    require(digest==egress_expected.report_sha256,"census_report_digest_mismatch")
    manifest=f"{digest}  egress-observation.json\n".encode("ascii")
    require(files["SHA256SUMS"]==manifest,"census_manifest_mismatch")
    obs,complete,overrides = _report(raw,egress_expected,plan_expected)
    return {
        "schema":"rewetting-pilot-network-decision-review-v1",
        "status":"artifacts_verified_network_decision_pending",
        "plan":{"revision":plan_expected.revision,"sha256":plan_expected.plan_sha256,
                "run_id":plan_expected.run_id,"run_attempt":plan_expected.run_attempt,
                "artifact_id":plan_expected.artifact_id,"archive_sha256":plan_expected.archive_sha256,
                "review_sha256":base.sha256(base.canonical_json(plan_receipt))},
        "census":{"revision":egress_expected.revision,"run_id":egress_expected.run_id,
                  "run_attempt":egress_expected.run_attempt,"artifact_id":egress_expected.artifact_id,
                  "archive_sha256":egress_expected.archive_sha256,"report_sha256":digest,
                  "manifest_sha256":base.sha256(manifest),"all_local_observations_available":complete,
                  "observations":obs,"environment_overrides_present":overrides},
        "runner_decision":"pending_explicit_choice",
        "options":[
            "github_hosted_application_controls_only_explicit_risk_acceptance",
            "require_verified_network_egress_on_separate_runner",
        ],
        "remaining_gates":[
            "explicit_runner_network_decision",
            "bind_reviewed_activation_revision_and_exact_plan",
            "verify_explicit_owner_approval_and_single_use_expiry",
        ] + (["resolve_missing_local_observation"] if not complete else [])
          + (["resolve_reported_environment_overrides"] if overrides or
                plan_receipt["environment_overrides_present"] else []),
        "network_level_enforcement_verified":False,
        "same_host_for_future_run_verified":False,
        "trusted_owner_approval_verified":False,
        "execution_allowed":False,"live_enabled":False,"publication_allowed":False,
    }


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for prefix in ("plan","egress"):
        parser.add_argument("--"+prefix+"-archive",required=True,type=Path)
        for name in ("revision","run-id","run-attempt","artifact-id","archive-sha256"):
            parser.add_argument("--"+prefix+"-"+name,required=True)
        parser.add_argument("--"+prefix+"-archive-bytes",required=True,type=int)
    parser.add_argument("--plan-sha256",required=True)
    parser.add_argument("--egress-report-sha256",required=True)
    args=parser.parse_args()
    try:
        plan=artifact.Expected(args.plan_revision,args.plan_run_id,args.plan_run_attempt,args.plan_artifact_id,
                               args.plan_archive_bytes,args.plan_archive_sha256,args.plan_sha256)
        egress=EgressExpected(args.egress_revision,args.egress_run_id,args.egress_run_attempt,
                              args.egress_artifact_id,args.egress_archive_bytes,args.egress_archive_sha256,
                              args.egress_report_sha256)
        with args.plan_archive.open("rb") as stream:
            plan_raw=stream.read(artifact.MAX_ZIP+1)
        with args.egress_archive.open("rb") as stream:
            egress_raw=stream.read(artifact.MAX_ZIP+1)
        print(base.canonical_json(review(plan_raw,plan,egress_raw,egress)).decode("ascii"))
        return 0
    except (ReviewRejected,OSError):
        print("Offline cross-review rejected; execution remains disabled.",file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
