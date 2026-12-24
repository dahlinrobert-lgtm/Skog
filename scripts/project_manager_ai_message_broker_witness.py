"""One-shot synthetic broker intent/witness rehearsal, never operational authority.

Trusted disposable directories only. Independently retained typed expectations
are supplied by the test caller. No authenticated witness or production storage.
"""
from dataclasses import asdict, dataclass
import os
from pathlib import Path
import stat

from project_manager_ai_message_broker_custody import (
    CustodyError, CustodyFixture, JournalHead, _command, _pin, canonical, digest, require,
)
from project_manager_ai_message_broker_fixture import _ident

PILOT = "PM-036-PCP-BROKER-WITNESS-001"
INTENT = "synthetic-intent.json"
ATTEMPT = "synthetic-attempt.json"
OBSERVATION = "synthetic-observation.json"
MAX_BYTES = 4096


@dataclass(frozen=True)
class Intent:
    experiment_id: str
    genesis: JournalHead
    previous: JournalHead
    candidate: JournalHead
    command_sha256: str


@dataclass(frozen=True)
class Observation:
    reason: str
    observed: JournalHead | None
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False


def _intent_bytes(intent):
    require(type(intent) is Intent and _ident(intent.experiment_id), "intent_scope")
    for p in (intent.genesis, intent.previous, intent.candidate):
        _pin(p)
    require(intent.genesis.count == 0 and intent.candidate.count == intent.previous.count + 1
            and type(intent.command_sha256) is str and len(intent.command_sha256) == 64
            and all(c in "0123456789abcdef" for c in intent.command_sha256), "intent_fields")
    return canonical({"pilot": PILOT, "kind": "intent", **asdict(intent)})


def _attempt_bytes(intent):
    return canonical({"pilot": PILOT, "kind": "attempt",
                      "intent_sha256": digest(_intent_bytes(intent))})


def _observation_bytes(intent, observation):
    require(type(observation) is Observation and observation.status == "HOLD"
            and all(getattr(observation, flag) is False for flag in (
                "execution_allowed", "identity_verified", "provenance_verified",
                "model_bytes_verified", "mutation_authorized")), "observation_scope")
    _pin(observation.observed)
    require((observation.reason == "candidate_visible" and observation.observed == intent.candidate)
            or (observation.reason == "prior_visible_unresolved" and observation.observed == intent.previous),
            "observation_binding")
    return canonical({"pilot": PILOT, "kind": "observation",
                      "attempt_sha256": digest(_attempt_bytes(intent)),
                      "result": asdict(observation)})


def _create(path, raw):
    """Exclusive bounded fixed-file marker; never overwrite or retry."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "witness_size")
    try:
        # POSIX directory fsync is part of this local rehearsal, not proof of
        # storage-device durability. An ambiguous failure leaves the marker.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as stream:
            require(stream.write(raw) == len(raw), "short_marker_write")
            stream.flush()
            os.fsync(stream.fileno())
        dfd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except OSError as error:
        raise CustodyError("witness_exclusive_write_hold") from error


def _check_exact(path, raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "witness_size")
    try:
        # Not a hostile filesystem security boundary; trusted temporary dirs.
        require(not path.is_symlink() and stat.S_ISREG(path.stat().st_mode), "witness_file")
        with path.open("rb") as stream:
            found = stream.read(MAX_BYTES + 1)
        require(found == raw, "witness_bytes_mismatch")
    except OSError as error:
        raise CustodyError("witness_unavailable") from error


class WitnessFixture:
    """One retained intent and one attempted append for a single experiment.

    The caller retains the Intent independently; the disk never supplies it.
    Reconciliation only observes two pre-retained possibilities after external
    quiescence, never retries, repairs, chooses a new pin or resumes execution.
    """

    def __init__(self, directory, broker):
        self._directory = Path(directory).absolute()
        require(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "posix_rehearsal_only")
        require(type(broker) is CustodyFixture and self._directory.is_dir()
                and not self._directory.is_symlink()
                and self._directory.resolve() != broker._path.parent.resolve(),
                "separate_disposable_directory_required")
        self._broker = broker

    def plan(self, experiment_id, previous, command):
        require(_ident(experiment_id), "experiment_scope")
        candidate = self._broker.preview(previous, command)
        return Intent(experiment_id, self._broker.genesis, previous, candidate,
                      digest(canonical(_command(command))))

    def _bound(self, intent):
        raw = _intent_bytes(intent)
        require(intent.genesis == self._broker.genesis, "genesis_mismatch")
        return raw

    def retain(self, intent, command):
        raw = self._bound(intent)
        require(self.plan(intent.experiment_id, intent.previous, command) == intent,
                "intent_candidate_mismatch")
        # Never reuse a directory with remnants of an earlier attempt.
        require(not (self._directory / ATTEMPT).exists()
                and not (self._directory / OBSERVATION).exists(), "witness_remnant")
        _create(self._directory / INTENT, raw)

    def commit_once(self, intent, command):
        _check_exact(self._directory / INTENT, self._bound(intent))
        require(digest(canonical(_command(command))) == intent.command_sha256,
                "command_mismatch")
        require(not (self._directory / OBSERVATION).exists(), "already_observed")
        # Revalidate exact candidate without writing, then consume a one-shot
        # marker before attempting the existing broker CAS. All failures HOLD.
        require(self.plan(intent.experiment_id, intent.previous, command) == intent,
                "intent_candidate_mismatch")
        _create(self._directory / ATTEMPT, _attempt_bytes(intent))
        return self._broker.append(intent.previous, intent.candidate, command)

    def observe(self, intent):
        """Read-only after caller-observed worker exit; not an atomic census."""
        _check_exact(self._directory / INTENT, self._bound(intent))
        _check_exact(self._directory / ATTEMPT, _attempt_bytes(intent))
        visible = []
        for pin in (intent.previous, intent.candidate):
            try:
                self._broker.inspect(pin)
            except CustodyError:
                continue
            visible.append(pin)
        if visible == [intent.candidate]:
            return Observation("candidate_visible", intent.candidate)
        if visible == [intent.previous]:
            # Prior visibility does not prove that no commit ever happened.
            return Observation("prior_visible_unresolved", intent.previous)
        return Observation("divergent_or_unavailable", None)

    def retain_observation(self, intent, expected):
        """Explicit observation custody; never a commit acknowledgement/authority."""
        raw = _observation_bytes(intent, expected)
        require(self.observe(intent) == expected, "observation_unresolved_or_changed")
        _create(self._directory / OBSERVATION, raw)

    def verify_observation(self, intent, expected):
        require(type(expected) is Observation and expected.observed is not None,
                "observation_scope")
        _check_exact(self._directory / OBSERVATION, _observation_bytes(intent, expected))
        require(self.observe(intent) == expected, "observation_changed")
        return expected
