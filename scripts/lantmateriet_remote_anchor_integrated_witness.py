"""Offline-only four-store generation CAS, deadline and retained witnesses.

Exact provider prefix at admission and child dispatch, independently retained
supervisor outcome high-water, signed diagnostic only. Both witness locks
cover cooperating transactions; separate files are not physical independence.
No production credentials, remote execution, retry, repair or release.
"""
import os

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_pub,MAX_FRAME
from scripts.lantmateriet_reader_head_anchor import provision_anchor,require_distinct,witness_genesis
from scripts.lantmateriet_remote_anchor_supervisor_journal import _provision,_seal,_unseal,_decode,Snapshot
from scripts.lantmateriet_remote_anchor_supervisor_witness import _locations
from scripts.lantmateriet_remote_anchor_generation_supervisor import _challenge,_verify_observation_body
from scripts.lantmateriet_remote_anchor_generation_deadline import (
    DeadlineGenerationSupervisor,_identity_deadline,_witness_deadline,_settings,_launch_bound,_SERVICE,_NOW,
)
from scripts.lantmateriet_remote_anchor_provider_witness import WitnessedRotatingWriterService
from scripts.lantmateriet_remote_anchor_generation_fence import MAX_EVENTS
from scripts.lantmateriet_remote_anchor_writer_rotation import RECEIPT

OBSERVATION = b"skog/synthetic-integrated-provider-witness/observation/v1\x00"


def _identity(ledger,scope,observer):
    b = _json(_identity_deadline(ledger,scope,observer))
    b["domain"] = "skog/synthetic-integrated-provider-witness/v1"
    return _canonical(b)


def _witness(binding,anchor_id):
    b = _json(_witness_deadline(binding,anchor_id))
    b["domain"] = "skog/synthetic-integrated-supervisor-witness/v1"
    return _canonical(b)


def provision(root,ledger,anchor_path,anchor_id,*,provider,observer):
    if type(provider) is not WitnessedRotatingWriterService:
        raise ActivationRejected("exact witnessed provider required")
    if len({ledger,anchor_id,provider.scope,_json(provider.binding)["witness_id"],
            _json(provider.binding)["service_id"]})!=5:
        raise ActivationRejected("distinct integrated identities required")
    root,anchor_path = _locations(root,anchor_path)
    if os.path.lexists(root) or os.path.lexists(anchor_path):
        raise ActivationRejected("fresh integrated journal and witness required")
    provider.status()
    binding = _identity(ledger,provider.scope,observer)
    _provision(root,binding)
    provision_anchor(anchor_path,_witness(binding,anchor_id))


def _prefix(value):
    if (type(value) is not list or len(value)!=2 or type(value[0]) is not int
            or not 0<=value[0]<=MAX_EVENTS or not _hex(value[1],64)):
        raise ActivationRejected("invalid retained provider prefix")
    return value


def _launch_integrated(provider,a,expected):
    witness = (provider.witness_path,provider.witness_inode,_json(provider.binding)["witness_id"],
               provider.scope,a["provider_before"])
    return _launch_bound(provider,a,expected,witness=witness)


class IntegratedWitnessSupervisor(DeadlineGenerationSupervisor):
    _provider_type = WitnessedRotatingWriterService
    _identity_for = staticmethod(_identity)
    _witness_for = staticmethod(_witness)

    def __init__(self,root,ledger,anchor_path,anchor_id,*,provider,observer):
        if type(provider) is not self._provider_type:
            raise ActivationRejected("exact witnessed provider required")
        if len({ledger,anchor_id,provider.scope,_json(provider.binding)["witness_id"],
                _json(provider.binding)["service_id"]})!=5:
            raise ActivationRejected("distinct integrated identities required")
        super().__init__(root,ledger,anchor_path,anchor_id,provider=provider,observer=observer)
        try:
            require_distinct(self.path,self.anchor.path,provider.path,provider.witness_path)
            self.status()
        except BaseException:
            self.close()
            raise

    def _canonical_admission(self,a):
        _settings(a["case"],a["deadline_ms"],witnessed=True)
        return dict(self._admission_record(_decode(a["request"],MAX_FRAME),_decode(a["writer"],32)),
                    case=a["case"],deadline_ms=a["deadline_ms"],provider_before=_prefix(a["provider_before"]))

    def _canonical_outcome(self,a_raw,a,receipt,evidence,o):
        p = _prefix(o["provider_after"])
        before = _prefix(a["provider_before"])
        if p[0]<before[0] or (p[0]==before[0] and p!=before) or (receipt is not None and p[0]<=before[0]):
            raise ActivationRejected("outcome provider prefix regression")
        return dict(self._deadline_outcome(a_raw,a,receipt,evidence),provider_after=p)

    def _retained(self,pd,*prefixes):
        current,rows,_ = self.provider._history(pd)
        for value in prefixes:
            seq,digest = _prefix(value)
            if seq>current[0] or digest!=(witness_genesis(self.provider.witness_binding) if seq==0 else rows[seq-1][1]):
                raise ActivationRejected("admitted or outcome provider history not retained; HOLD")
        return list(current)

    def status(self):
        with self.lock,self._transaction() as db:
            self._verify(db)
            snapshot,a_raw = self._scan(db)
            with self.provider._transaction() as pd:
                self._provider_state(pd)
                if a_raw is not None:
                    a = _unseal(a_raw)
                    self._observation_context(pd,a,db)
                    if snapshot.outcome_sha256 is not None:
                        self._check_retained_outcome(db,self._exact_provider_receipt(pd,_decode(a["request"],MAX_FRAME)))
            return snapshot

    def run(self,raw,case="ok",*,deadline_ms=2000):
        _settings(case,deadline_ms,witnessed=True)
        with self.lock:
            with self._transaction() as db:
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("integrated admission consumed")
                with self.provider._transaction() as pd:
                    state,nonces,last,used = self._provider_state(pd)
                    if self.provider.clock()!=_NOW:
                        raise ActivationRejected("fixed synthetic clock required")
                    a = dict(self._admission_record(raw,state.writer_key),case=case,deadline_ms=deadline_ms,
                             provider_before=self._retained(pd))
                    _,_,body = self.provider._apply_rotation(raw,_NOW,state,nonces,last,used)
                    expected = _frame(body,_SERVICE,RECEIPT)
                    self._append(db,1,a)
            receipt,evidence = _launch_integrated(self.provider,a,expected)
            if evidence is None:
                return Snapshot("PENDING_KEEP_HOLD",a["request_sha256"])
            a_raw = _seal(a)
            with self._transaction() as db:
                snap,stored = self._scan(db)
                if snap.state!="PENDING_KEEP_HOLD" or stored!=a_raw:
                    raise ActivationRejected("integrated admission changed")
                with self.provider._transaction() as pd:
                    self._provider_state(pd)
                    after = self._retained(pd,a["provider_before"])
                    if receipt is not None and self._exact_provider_receipt(pd,raw)!=receipt:
                        raise ActivationRejected("receipt not retained")
                    outcome = self._canonical_outcome(a_raw,a,receipt,evidence,{"provider_after":after})
                    self._append(db,2,outcome)
                return self._scan(db)[0]

    def _observation_context(self,pd,a,db):
        row = db.execute("SELECT payload FROM event WHERE seq=2").fetchone()
        outcome = None if row is None else _unseal(row[0])
        after = None if outcome is None else outcome["provider_after"]
        current = self._retained(pd,a["provider_before"],*(() if after is None else (after,)))
        return {"admitted_provider_prefix":a["provider_before"],"provider_prefix":current,
                "outcome_provider_prefix":after,
                "cleanup_sha256":None if outcome is None else _hash(_decode(outcome["cleanup"],MAX_FRAME))}

    def _observation_frame(self,challenge,body,observer_key,now,db):
        frame = _frame(body,observer_key,OBSERVATION)
        verify_observation(challenge,frame,binding=self.binding,scope=self.provider.scope,
                           observer=self.observer,now=now)
        return frame


def verify_observation(q,raw,*,binding,scope,observer,now):
    _challenge(q,binding,scope,now)
    b = _open(raw,_pub(observer),OBSERVATION)
    extra = {"admitted_provider_prefix","provider_prefix","outcome_provider_prefix","cleanup_sha256"}
    if not extra.issubset(b):
        raise ActivationRejected("missing integrated observation context")
    before,current = _prefix(b["admitted_provider_prefix"]),_prefix(b["provider_prefix"])
    after,cleanup = b["outcome_provider_prefix"],b["cleanup_sha256"]
    pending = b.get("journal_state")=="PENDING_KEEP_HOLD"
    if (pending!=(after is None) or pending!=(cleanup is None)
            or (cleanup is not None and not _hex(cleanup,64))):
        raise ActivationRejected("integrated observation outcome binding")
    pairs = [(before,current)] if pending else [(before,_prefix(after)),(after,current)]
    if any(y[0]<x[0] or (y[0]==x[0] and y!=x) for x,y in pairs):
        raise ActivationRejected("integrated observation prefix regression")
    if b.get("receipt_sha256") is not None and current[0]<=before[0]:
        raise ActivationRejected("receipt without provider successor")
    _verify_observation_body(q,{k:v for k,v in b.items() if k not in extra},scope,now,cleanup_state=True)
    return b
