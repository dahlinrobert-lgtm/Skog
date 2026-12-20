"""Offline-only abstraction of Azure single-blob CAS vs separate retained evidence.

Not an Azure emulator, SDK adapter, authority, or production configuration.
Opaque revision IDs are synthetic; methods model assumed service semantics.
No filesystem, network, Azure client, credentials, retry, repair or deletion API.
"""
from dataclasses import dataclass
from hashlib import sha256
import json

MAX_EVENTS = 16


class Rejected(ValueError):
    pass


@dataclass(frozen=True)
class State:
    sequence: int
    generation: int
    writer: str
    head: str


@dataclass(frozen=True)
class Pin:
    state: State
    etag: str
    version: str


@dataclass(frozen=True)
class Intent:
    before: Pin
    after: State
    kind: str
    caller: str
    request: str


@dataclass(frozen=True)
class ReturnedReceipt:
    intent_sha256: str
    pin: Pin


def digest(intent):
    # Exact canonical fixture identity including prior revision and transition.
    from dataclasses import asdict
    return sha256(json.dumps(asdict(intent), sort_keys=True,
                             separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


class Fixture:
    """One scope, bounded witness objects, provider versions and outcomes.

    A retained intent is created before the mutable provider PUT. The two
    writes are NOT atomic. A lost response cannot be inferred from observation.
    Raw PUT demonstrates the data-plane bypass if broker exclusivity fails.
    """
    def __init__(self):
        self._counter = 0
        self.genesis = Pin(State(0, 0, "writer-a", "initial"), "etag-0", "version-0")
        self.current = self.genesis
        self.versions = {self.genesis.version: self.genesis}
        self.intents = {}
        self.outcomes = {}
        self.sent = set()
        self._returned = {}

    def read_version(self, version):
        # No latest fallback.
        try:
            return self.versions[version]
        except KeyError:
            raise Rejected("missing exact version") from None

    def observed(self):
        """Read-only diagnostic; never proof of live readiness or authority."""
        prior = self.genesis
        if len(self.intents) > MAX_EVENTS or set(self.intents) != set(range(1, len(self.intents)+1)):
            return "HOLD"
        if set(self.outcomes) != set(self.intents):
            return "HOLD"
        seen = set()
        for seq in range(1, len(self.intents)+1):
            intent = self.intents[seq]
            token, receipt = self.outcomes[seq]
            if (intent.before != prior or intent.after.sequence != seq
                    or intent.request in seen
                    or token != digest(intent) or receipt.state != intent.after
                    or receipt.etag == prior.etag or receipt.version == prior.version
                    or self.versions.get(receipt.version) != receipt):
                return "HOLD"
            seen.add(intent.request)
            prior = receipt
        if self.versions.get(prior.version) != prior or self.current != prior:
            return "HOLD"
        return "MATCHED_FIXTURE_ONLY"

    def propose(self, kind, caller, request, *, head=None, next_writer=None):
        if self.observed() != "MATCHED_FIXTURE_ONLY":
            raise Rejected("unresolved history")
        old = self.current.state
        if (old.sequence >= MAX_EVENTS or type(request) is not str
                or not 1 <= len(request) <= 64
                or any(x.request == request for x in self.intents.values())):
            raise Rejected("capacity or request identity")
        if kind == "CAS" and caller == old.writer and next_writer is None:
            if type(head) is not str or not 1 <= len(head) <= 64 or head == old.head:
                raise Rejected("invalid target")
            after = State(old.sequence+1, old.generation, old.writer, head)
        elif kind == "ROTATE" and caller == "rotation-authority" and head is None:
            # Only two proposed writer identities; no reusing the retired one.
            if old.writer != "writer-a" or next_writer != "writer-b":
                raise Rejected("invalid rotation")
            after = State(old.sequence+1, old.generation+1, next_writer, old.head)
        else:
            raise Rejected("wrong role or operation")
        return Intent(self.current, after, kind, caller, request)

    def reserve(self, intent):
        """Model create-only witness object at a fixed sequence (If-None-Match: *)."""
        if type(intent) is not Intent:
            raise Rejected("invalid intent")
        seq = intent.after.sequence
        if seq in self.intents:
            raise Rejected("witness create conflict")
        expected = self.propose(intent.kind, intent.caller, intent.request,
                                head=intent.after.head if intent.kind == "CAS" else None,
                                next_writer=intent.after.writer if intent.kind == "ROTATE" else None)
        if expected != intent:
            raise Rejected("forged or stale intent")
        self.intents[seq] = intent

    def raw_provider_put(self, expected_etag, new_state, *, identity):
        """Only ETag at provider boundary, no application generation check.

        'broker' is assumed to be the only storage mutator. Negative control
        deliberately calls as broker to model a leaked/bypassed broker role.
        """
        if identity != "broker":
            raise Rejected("storage role denied")
        if expected_etag != self.current.etag:
            raise Rejected("provider precondition 412")
        self._counter += 1
        self.current = Pin(new_state, f"etag-{self._counter}", f"version-{self._counter}")
        self.versions[self.current.version] = self.current
        return self.current

    def dispatch(self, intent):
        """One synthetic send. May be delivered after local timeout."""
        seq = intent.after.sequence
        if self.intents.get(seq) != intent or seq in self.sent or self.current != intent.before:
            raise Rejected("unreserved, stale or previously sent")
        self.sent.add(seq)
        pin = self.raw_provider_put(intent.before.etag, intent.after, identity="broker")
        response = ReturnedReceipt(digest(intent), pin)
        self._returned[seq] = response
        return response

    def record(self, intent, receipt):
        """Model retained outcome creation after an exact returned receipt.

        Test fixture caller is trusted: this is not authenticated evidence.
        No inference or repair from a subsequent GET is implemented.
        """
        seq = intent.after.sequence
        if (type(receipt) is not ReturnedReceipt or self._returned.get(seq) is not receipt
                or receipt.intent_sha256 != digest(intent)
                or self.intents.get(seq) != intent or seq not in self.sent
                or seq in self.outcomes or receipt.pin != self.current
                or receipt.pin.state != intent.after or receipt.pin.version == intent.before.version
                or receipt.pin.etag == intent.before.etag
                or self.versions.get(receipt.pin.version) != receipt.pin):
            raise Rejected("invalid or duplicate outcome")
        self.outcomes[seq] = (digest(intent), receipt.pin)
        del self._returned[seq]
