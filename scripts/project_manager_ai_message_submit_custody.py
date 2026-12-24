"""Disposable submit-only custody rehearsal, NOT an operational journal.

The existing in-memory submit fixture is a pure oracle: planning it creates no
durable object. The only simulated side effects here are fixed, create-only
files in three trusted temporary directories. Caller retains the exact plan
and prefix pins outside those directories. Never resume or retry an attempt.
"""
from dataclasses import asdict, dataclass
import os
from pathlib import Path
import tempfile

from project_manager_ai_message_broker_custody import CustodyError, canonical, digest, require
from project_manager_ai_message_broker_witness import _create, _check_exact, MAX_BYTES
from project_manager_ai_message_broker_fixture import Head
from project_manager_ai_message_submit_fixture import (
    Approval, Context, DRAFT, EXPECTED, Fault, GENESIS, GRANT, GRANT_HASH,
    GRANT_ID, REQUEST, ROUTES, STEPS, RetainedFixture, SubmitFixture, _same,
)

PILOT = "PM-036-PCP-DIRECT-RETURN-009"
ROOT_PREFIX = "pm036-submit-custody-"
DIRECTORIES = ("journal", "witness", "objects")
MAX_RECORDS = 19  # reservation + run attempt + 4*(intent, attempt, artifact, observed) + final
WIRE = canonical({"grant_id": GRANT_ID, "request_id": REQUEST, "draft": DRAFT})
# Fixed finite corpus; no URL, route, callback, caller-chosen payload or destination.
SCENARIOS = (("success", None),) + tuple(
    (f"{stage}:{kind}", Fault(stage, kind))
    for stage, kinds in (
        ("initial", ("stop", "base_drift", "budget_unknown")),
        ("reserve", ("crash", "revoke")),
        ("attempt", ("crash", "stop")),
        *((f"before-{g}", ("stop", "revoke", "base_drift", "budget_unknown")) for g in STEPS),
        *((g, ("lost_response", "timeout", "401")) for g in STEPS),
        *((f"after-{g}", ("stop", "revoke", "base_drift")) for g in STEPS),
        ("G1", ("wrong_bytes",)), ("G2", ("wrong_tree",)),
        ("G3", ("wrong_head",)), ("G4", ("missing_pr", "wrong_blob")),
        ("independent", ("missing", "base_drift", "witness_divergence")),
    )
    for kind in kinds
)
_CASES = dict(SCENARIOS)


@dataclass(frozen=True)
class Record:
    directory: str
    name: str
    kind: str
    stage: str | None
    raw: bytes
    prior: Head
    candidate: Head


@dataclass(frozen=True)
class Plan:
    scenario: str
    binding: str
    genesis: Head
    records: tuple
    final_observation: str
    reason: str
    mock_dispatches: int
    mock_reads: int


@dataclass(frozen=True)
class Observation:
    reason: str
    pin: Head | None
    retained_stage_attempts: int = 0
    retained_artifacts: int = 0
    retained_stage_observations: int = 0
    mock_observation: str = "HOLD"
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False
    actual_github_calls: int = 0


def plan(scenario="success"):
    """Pure bounded preview from unchanged #2228 oracle, not another dispatch."""
    require(type(scenario) is str and scenario in _CASES, "scenario_scope")
    fault = _CASES[scenario]
    oracle = RetainedFixture()
    result = SubmitFixture(oracle).submit(WIRE, GRANT, Approval(), Context(), GENESIS, fault)
    require(result.status == "HOLD" and result.actual_github_calls == 0
            and all(getattr(result, flag) is False for flag in (
                "execution_allowed", "identity_verified", "provenance_verified",
                "model_bytes_verified", "mutation_authorized")), "oracle_authority")
    require(tuple(oracle.dispatches) == ROUTES[:len(oracle.dispatches)]
            and len(oracle.dispatches) <= 4 and 0 <= oracle.reads <= 10,
            "oracle_budget")
    # Bind the whole frozen artificial request/grant/approval/context and
    # expected result. The supplied typed plan is kept outside the journal.
    scope = {
        "pilot": PILOT, "scenario": scenario,
        "request_sha256": digest(WIRE), "grant_sha256": GRANT_HASH,
        "approval_sha256": digest(canonical(asdict(Approval()))),
        "context_sha256": digest(canonical(asdict(Context()))),
        "source": GRANT.source_revision, "source_blob": GRANT.source_blob,
        "source_digest": GRANT.source_digest, "project": GRANT.project_revision,
        "parent": GRANT.parent_revision, "parent_digest": GRANT.parent_digest,
        "base": GRANT.base, "base_tree": GRANT.base_tree,
        "repo": GRANT.repo, "path": GRANT.path, "ref": GRANT.ref,
        "payload_sha256": GRANT.payload_sha256, "payload_blob": GRANT.payload_blob,
        "payload_size": GRANT.payload_size, "read_limit": GRANT.reads,
        "write_limit": GRANT.writes, "expires": GRANT.expires,
        "extra_cost_ore": GRANT.extra_cost_ore,
        "oracle_result": asdict(result), "oracle_events": tuple(oracle.events),
    }
    binding = digest(canonical(scope))
    genesis = Head(0, digest(canonical({"pilot": PILOT, "binding": binding})))
    records = []
    prior = genesis

    def add(directory, name, kind, stage, data):
        nonlocal prior
        raw = canonical({
            "pilot": PILOT, "binding": binding, "previous": asdict(prior),
            "sequence": prior.count + 1, "directory": directory, "name": name,
            "kind": kind, "stage": stage, "data": data,
        })
        require(0 < len(raw) <= MAX_BYTES, "record_capacity")
        candidate = Head(prior.count + 1, digest(raw))
        records.append(Record(directory, name, kind, stage, raw, prior, candidate))
        prior = candidate

    # This first record exclusively consumes the *local experiment*, even
    # when the policy oracle denies it before a G-stage. No later retry.
    add("witness", "reservation.json", "reservation", None, scope)
    add("witness", "run-attempt.json", "run_attempt", None,
        {"reservation_sha256": prior.sha256})
    for i, route in enumerate(oracle.dispatches):
        stage = STEPS[i]
        expected = EXPECTED[i]
        artifact = oracle.objects[i]
        add("journal", f"{stage}-intent.json", "stage_intent", stage,
            {"route": route, "expected_object_sha256": digest(canonical(asdict(expected))),
             "dispatch_index": i + 1})
        add("witness", f"{stage}-attempt.json", "stage_attempt", stage,
            {"intent_sha256": prior.sha256, "route": route})
        if artifact is not None:
            # This is invented object material from the pure oracle, not the
            # expected real Git object; mismatched fixture bytes remain visible.
            add("objects", f"{stage}-artifact.json", "fake_artifact", stage,
                {"attempt_sha256": prior.sha256, "artifact": asdict(artifact)})
        if f"observed:{stage}" in oracle.events:
            require(artifact is not None and _same(artifact, expected), "oracle_object")
            add("journal", f"{stage}-observed.json", "stage_observed", stage,
                {"artifact_record_sha256": prior.sha256,
                 "artifact_sha256": digest(canonical(asdict(artifact)))})
    add("journal", "final.json", "final", None,
        {"oracle_result": asdict(result), "oracle_stopped": oracle.stopped,
         "oracle_state": oracle.state, "oracle_events": tuple(oracle.events),
         "trace": tuple(oracle.dispatches), "independent_readback": result.observation == "SUBMITTED_UNREVIEWED"})
    require(1 <= len(records) <= MAX_RECORDS, "record_count")
    return Plan(scenario, binding, genesis, tuple(records), result.observation,
                result.reason, result.synthetic_dispatches, result.synthetic_reads)


def _bound(expected):
    """No disk-derived plan, new pin, arbitrary route, or caller content."""
    require(type(expected) is Plan and type(expected.scenario) is str, "plan_scope")
    exact = plan(expected.scenario)
    require(type(expected.binding) is str and expected.binding == exact.binding
            and _same(expected.genesis, exact.genesis)
            and type(expected.records) is tuple and len(expected.records) == len(exact.records)
            and type(expected.final_observation) is str and expected.final_observation == exact.final_observation
            and type(expected.reason) is str and expected.reason == exact.reason
            and type(expected.mock_dispatches) is int and expected.mock_dispatches == exact.mock_dispatches
            and type(expected.mock_reads) is int and expected.mock_reads == exact.mock_reads,
            "plan_binding")
    for a, b in zip(expected.records, exact.records):
        require(type(a) is Record and type(a.raw) is bytes and a.raw == b.raw
                and all(type(getattr(a, k)) is type(getattr(b, k)) and getattr(a, k) == getattr(b, k)
                        for k in ("directory", "name", "kind", "stage"))
                and _same(a.prior, b.prior) and _same(a.candidate, b.candidate), "plan_record")
    return exact


class SubmitCustodyFixture:
    """Trusted disposable POSIX root; bounded files, no resume/recovery writer."""

    def __init__(self, root):
        self.root = Path(root).absolute()
        require(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "posix_fixture_only")
        require(self.root.name.startswith(ROOT_PREFIX) and self.root.parent.resolve() == Path(tempfile.gettempdir()).resolve()
                and self.root.is_dir() and not self.root.is_symlink(), "disposable_root_required")
        self._directories()

    def _directories(self):
        try:
            with os.scandir(self.root) as items:
                entries = []
                for item in items:
                    require(len(entries) < len(DIRECTORIES) and item.is_dir(follow_symlinks=False)
                            and item.name in DIRECTORIES, "root_inventory")
                    entries.append(item.name)
            require(set(entries) == set(DIRECTORIES), "root_inventory")
            require(len({(self.root / name).resolve() for name in DIRECTORIES}) == len(DIRECTORIES),
                    "directory_alias")
        except OSError as error:
            raise CustodyError("root_unavailable") from error

    def _inventory(self):
        self._directories()
        found = set()
        try:
            for directory in DIRECTORIES:
                with os.scandir(self.root / directory) as items:
                    for item in items:
                        require(len(found) < MAX_RECORDS and item.is_file(follow_symlinks=False),
                                "inventory_extent_or_type")
                        found.add((directory, item.name))
        except OSError as error:
            raise CustodyError("inventory_unavailable") from error
        return found

    def _prefix(self, expected):
        found = self._inventory()
        prefix = expected.records[:len(found)]
        require(found == {(r.directory, r.name) for r in prefix}, "nonprefix_inventory")
        for r in prefix:
            _check_exact(self.root / r.directory / r.name, r.raw)
        pin = prefix[-1].candidate if prefix else expected.genesis
        return prefix, pin

    def _write_record(self, record):
        # This is the only filesystem write, fixed-name exclusive create, file
        # and directory fsync. No direct GitHub operation, retry or repair.
        _create(self.root / record.directory / record.name, record.raw)

    def run_once(self, expected, raw=WIRE, grant=GRANT, approval=Approval(), context=Context()):
        exact = _bound(expected)
        require(type(raw) is bytes and raw == WIRE and _same(grant, GRANT)
                and _same(approval, Approval()) and _same(context, Context()), "mandate_context_or_bytes")
        present, pin = self._prefix(exact)
        require(not present and _same(pin, exact.genesis), "experiment_consumed")
        # A new worker cannot pass the same first O_EXCL reservation while the
        # first one owns it. This is not a distributed/hostile-FS lease.
        for i, r in enumerate(exact.records):
            present, pin = self._prefix(exact)
            require(len(present) == i and _same(pin, r.prior), "prior_pin_changed")
            self._write_record(r)
            present, pin = self._prefix(exact)
            require(len(present) == i + 1 and _same(pin, r.candidate), "candidate_pin_changed")
        return self.observe(exact, exact.records[-1].candidate)

    def observe(self, expected, retained_observed=None):
        """Read-only after caller-observed quiescence. Never selects a new mandate.

        Empty/prior prefix is unresolved, not proof no attempt ever happened.
        A separately retained exact observed pin detects later rollback.
        """
        try:
            exact = _bound(expected)
            prefix, pin = self._prefix(exact)
            if retained_observed is not None:
                require(_same(retained_observed, pin), "retained_observation_mismatch")
        except (CustodyError, ValueError, TypeError, RecursionError):
            return Observation("divergent_or_unavailable", None)
        complete = len(prefix) == len(exact.records)
        return Observation(
            "complete_visible" if complete else ("prior_visible_unresolved" if not prefix else "prefix_visible_unresolved"),
            pin, sum(r.kind == "stage_attempt" for r in prefix),
            sum(r.kind == "fake_artifact" for r in prefix),
            sum(r.kind == "stage_observed" for r in prefix),
            exact.final_observation if complete else "HOLD",
        )
