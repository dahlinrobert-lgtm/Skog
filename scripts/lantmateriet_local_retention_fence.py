"""One-process, cooperating synthetic municipal reader/activation/retention fence.

No durable reader registry, cross-process lock, cloud fencing or deletion API.
All reference/retirement inputs and the immutable fake storage are trusted;
bypassing this instance or restarting it defeats the local lease model.
A failed activation or reader validation latches HOLD until a separate
recovery design exists. The existing signed SQLite ledger is reused, not
made into a new authority or modified by this coordinator.
"""
from contextlib import contextmanager
from dataclasses import replace
from threading import Lock

from scripts.lantmateriet_active_version_reader import (
    ActiveReadPin, VerifiedActiveSnapshot, _observe_active_pointer, _read_approved_delivery,
)
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor
from scripts.lantmateriet_signed_activation import (
    SignedRequest, activate_signed_once, _transaction,
)
from scripts.lantmateriet_version_retention_plan import (
    Census, Delivery, Protection, Plan, plan_retention, recheck_retention, _time,
)

MAX_READERS = 64


class LocalRetentionFence:
    """Fixed local fixture instance, not a production or multi-process API."""

    def __init__(self, transport, census, *, path, ledger_id, trusted_key, clock, grace_seconds):
        if (type(census) is not Census or
                plan_retention(census, grace_seconds=grace_seconds).status != "CANDIDATE_ONLY"
                or any(r.role == "reader" for r in census.protections)):
            raise ActivationRejected("invalid initial trusted fixture census")
        self._transport, self._census = transport, census
        self._path, self._ledger_id, self._key = path, ledger_id, trusted_key
        self._clock, self._grace = clock, grace_seconds
        self._lock, self._readers, self._held = Lock(), {}, False

    def _tick(self):
        now = self._clock()
        if not _time(now) or now < self._census.observed_at:
            raise ActivationRejected("fixture clock regressed")
        self._census = replace(self._census, observed_at=now)
        return now

    def _advance(self):
        self._census = replace(self._census, revision=self._census.revision+1)

    def _hold(self):
        self._held = True
        self._advance()

    def _guard(self):
        if self._held:
            raise ActivationRejected("local fixture HOLD latched")
        self._tick()
        # Even a resolved UNKNOWN remains conservative HOLD here. No implicit
        # integration of the independent resolution protocol into this fixture.
        with _transaction(self._path, self._ledger_id, self._key) as (db, extended):
            if not extended or db.execute("""SELECT 1 FROM reservation r
                    LEFT JOIN outcome o ON r.nonce=o.nonce
                    WHERE o.state IS NULL OR o.state='UNKNOWN' LIMIT 1""").fetchone():
                raise ActivationRejected("unresolved or unfenced ledger")
        return _observe_active_pointer(self._transport, self._census.active)

    def _fresh(self):
        self._guard()
        # Multiple live leases of one delivery map to one exact reader pin;
        # every individual admission/release advances revision (including ABA).
        refs = tuple(Protection("reader", a) for a in dict.fromkeys(self._readers.values()))
        return replace(self._census, protections=self._census.protections+refs)

    def stage(self, delivery):
        """Register trusted already provisioned immutable pins, no storage write."""
        with self._lock:
            if type(delivery) is not Delivery or delivery.retired_at is not None:
                raise ActivationRejected("invalid staging row")
            try:
                fresh = self._fresh()
            except Exception:
                self._hold()
                raise
            proposed = replace(fresh, deliveries=self._census.deliveries+(delivery,))
            if plan_retention(proposed, grace_seconds=self._grace).status != "CANDIDATE_ONLY":
                raise ActivationRejected("ambiguous or invalid staging inventory")
            self._census = replace(self._census, deliveries=proposed.deliveries)
            self._advance()

    @contextmanager
    def read(self, pin):
        """Register exact pin before releasing lock; retain until context exit.

        Caller must use the synchronous result only inside this context. No
        external task/process or async lifetime is covered.
        """
        token = object()
        with self._lock:
            if (type(pin) is not ActiveReadPin or pin != self._census.active
                    or len(self._readers) >= MAX_READERS):
                raise ActivationRejected("stale pin or local reader capacity")
            try:
                adapter = self._guard()
            except Exception:
                self._hold()
                raise
            self._readers[token] = pin.approval
            self._advance()
        try:
            try:
                package, manifest = _read_approved_delivery(adapter, pin.approval)
            except Exception:
                with self._lock:
                    self._hold()
                raise
            yield VerifiedActiveSnapshot(pin, package, manifest)
        finally:
            with self._lock:
                del self._readers[token]
                self._advance()

    def rotate(self, request, signature):
        """Use the existing independently signed, one-use pinned activation."""
        with self._lock:
            try:
                self._guard()
                old = self._census.active
                if type(request) is not SignedRequest:
                    raise ActivationRejected("invalid rotation request")
                new = request.custody
                old_id = old.approval.activation.delivery_id
                if (new.activation.predecessor != Predecessor(old_id, old.pointer_sha256, old.pointer_etag)
                        or new == old.approval or Delivery(new) not in self._census.deliveries):
                    raise ActivationRejected("rotation not exact staged successor")
                result = activate_signed_once(self._transport, request, signature,
                        path=self._path, ledger_id=self._ledger_id, trusted_key=self._key, clock=self._clock)
                new_pin = ActiveReadPin(new, result["pointer_sha256"], result["committed_etag"])
                _observe_active_pointer(self._transport, new_pin)
                retired = self._tick()
                self._census = replace(self._census, active=new_pin,
                    deliveries=tuple(replace(d, retired_at=retired) if d.approval == old.approval
                                     else d for d in self._census.deliveries))
                self._advance()
                return new_pin
            except Exception:
                self._hold()
                raise

    def plan(self):
        with self._lock:
            try:
                return plan_retention(self._fresh(), grace_seconds=self._grace)
            except Exception:
                self._hold()
                return Plan("HOLD", "local fence observation unavailable")

    def recheck(self, original):
        with self._lock:
            try:
                return recheck_retention(original, self._fresh(), grace_seconds=self._grace)
            except Exception:
                self._hold()
                return Plan("HOLD", "local fence observation unavailable")
