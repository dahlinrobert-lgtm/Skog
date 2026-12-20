"""Offline-only witnessed one-shot admission for the rotating writer provider.

Synchronous synthetic dispatch, not a hard-deadline child supervisor. A separate
signed observation diagnoses committed evidence under cooperating locks; never
retries, repairs, releases, or proves remote quiescence. No live service or keys.
"""
import os

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_signed_activation import _hex,_epoch
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_pub,_own,_state,MAX_FRAME
from scripts.lantmateriet_reader_head_anchor import provision_anchor,require_distinct
from scripts.lantmateriet_remote_anchor_supervisor_journal import (
    _provision,_unseal,_seal,_decode,MAX_RECORD,Snapshot,_JOURNAL,
)
from scripts.lantmateriet_remote_anchor_supervisor_witness import WitnessedSupervisorJournal,_locations
from scripts.lantmateriet_remote_anchor_writer_rotation import RotatingWriterService,CAS,RECEIPT
from scripts.lantmateriet_remote_anchor_generation_fence import _gen

OBSERVATION = b"skog/synthetic-generation-supervisor/observation/v1\x00"
WINDOW = 30


def _identity(ledger,scope,observer):
    _pub(observer)
    if not all(_hex(v,64) for v in (ledger,scope)) or ledger==scope:
        raise ActivationRejected("distinct supervisor and provider identity")
    return _canonical({"domain":"skog/synthetic-generation-supervisor/v1",
                       "ledger":ledger,"scope":scope,"observer":_hash(observer),
                       "journal":_hash(_own(_JOURNAL))})


def _witness(binding,anchor_id):
    if not _hex(anchor_id,64):
        raise ActivationRejected("invalid witness identity")
    return _canonical({"domain":"skog/synthetic-generation-supervisor-witness/v1",
                       "head_anchor_id":anchor_id,"journal":_hash(binding)})


def provision(root,ledger,anchor_path,anchor_id,*,scope,observer):
    binding = _identity(ledger,scope,observer)
    if anchor_id in (ledger,scope):
        raise ActivationRejected("distinct witness identity")
    root,anchor_path = _locations(root,anchor_path)
    if os.path.lexists(root) or os.path.lexists(anchor_path):
        raise ActivationRejected("fresh supervisor and witness required")
    _provision(root,binding)
    provision_anchor(anchor_path,_witness(binding,anchor_id))


class GenerationSupervisor(WitnessedSupervisorJournal):
    _provider_type = RotatingWriterService
    _identity_for = staticmethod(_identity)
    _witness_for = staticmethod(_witness)

    def __init__(self,root,ledger,anchor_path,anchor_id,*,provider,observer):
        if type(provider) is not self._provider_type:
            raise ActivationRejected("exact rotating fixture required")
        self.provider,self.observer = provider,observer
        binding = self._identity_for(ledger,provider.scope,observer)
        if anchor_id in (ledger,provider.scope):
            raise ActivationRejected("distinct witness identity")
        self._binding_for = lambda _:binding
        self._anchor_binding_for = lambda _,a:self._witness_for(binding,a)
        super().__init__(root,ledger,anchor_path,anchor_id)
        try:
            require_distinct(self.path,self.anchor.path,provider.path)
            with provider._transaction() as db:
                self._provider_state(db)
        except BaseException:
            self.close()
            raise

    def _provider_state(self,db):
        state,nonces,last,used = self.provider._scan(db)
        if (self.observer in used or _hash(self.observer) in
                (self.provider.audience,self.provider.issuers["FENCE"],_hash(_own(_JOURNAL)))
                or _own(_JOURNAL) in used or _hash(_own(_JOURNAL)) in
                (self.provider.audience,self.provider.issuers["FENCE"])):
            raise ActivationRejected("distinct observer/journal and provider authorities required")
        return state,nonces,last,used

    def _admission_record(self,raw,writer):
        b = _open(raw,_pub(writer),CAS)
        if (b.get("scope")!=self.provider.scope or b.get("op")!="CAS"
                or b.get("issuer")!=_hash(writer) or b.get("writer")!=_hash(writer)
                or b.get("audience")!=self.provider.audience):
            raise ActivationRejected("exact generation CAS request required")
        _gen(b["generation"])
        _state(b["before"])
        return {"binding":_hash(self.binding),"phase":"ADMISSION",
                "request":raw.hex(),"request_sha256":_hash(raw),"writer":writer.hex(),
                "hold":True,"release":False}

    def _outcome_record(self,a_raw,a,receipt):
        r = _open(receipt,self.provider.key.public_key(),RECEIPT)
        b = _open(_decode(a["request"],MAX_FRAME),_pub(bytes.fromhex(a["writer"])),CAS)
        if (r.get("scope")!=self.provider.scope or r.get("issuer")!=self.provider.audience
                or r.get("audience")!=b["issuer"] or r.get("request_sha256")!=a["request_sha256"]
                or r.get("nonce")!=b["nonce"] or r.get("generation")!=b["generation"]
                or r.get("writer")!=b["writer"] or r.get("op")!="CAS"
                or r.get("head")!=b["after"] or r.get("result")!="APPLIED_KEEP_HOLD"
                or r.get("hold") is not True or r.get("release") is not False):
            raise ActivationRejected("receipt not exact admitted CAS")
        return {"binding":_hash(self.binding),"phase":"OUTCOME",
                "admission_sha256":_hash(a_raw),"receipt":receipt.hex(),"hold":True,"release":False}

    def _scan(self,db):
        rows = db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END "
                          "FROM event ORDER BY seq LIMIT 3",(MAX_RECORD,)).fetchall()
        if len(rows)>2 or [r[0] for r in rows]!=list(range(1,len(rows)+1)):
            raise ActivationRejected("generation supervisor sequence")
        if not rows:
            return Snapshot("EMPTY_KEEP_HOLD"),None
        a_raw = rows[0][1]
        a = _unseal(a_raw)
        try:
            if not _hex(a["writer"],64):
                raise ActivationRejected("invalid admitted public writer")
            if _canonical(a)!=_canonical(self._admission_record(_decode(a["request"],MAX_FRAME),bytes.fromhex(a["writer"]))):
                raise ActivationRejected("admission mismatch")
            if len(rows)==1:
                return Snapshot("PENDING_KEEP_HOLD",a["request_sha256"]),a_raw
            o_raw = rows[1][1]
            o = _unseal(o_raw)
            if _canonical(o)!=_canonical(self._outcome_record(a_raw,a,_decode(o["receipt"],MAX_FRAME))):
                raise ActivationRejected("outcome mismatch")
            return Snapshot("RECEIPT_KEEP_HOLD",a["request_sha256"],_hash(o_raw)),a_raw
        except (KeyError,TypeError,ValueError) as exc:
            raise ActivationRejected("malformed generation supervisor record") from exc

    def _exact_provider_receipt(self,db,raw):
        rows = db.execute("SELECT receipt FROM event WHERE request=? LIMIT 2",(raw,)).fetchall()
        if len(rows)>1:
            raise ActivationRejected("ambiguous provider evidence")
        return rows[0][0] if rows else None

    def _admitted_prefix(self,db,b):
        # The provider scan already verified every bounded event and receipt.
        genesis = [0,_hash(b"skog/rotating-writer/genesis/v1\x00"+self.provider.binding)]
        expected = (b["generation"],b["before"],b["writer"])
        if expected==(1,genesis,self.provider.issuers["CAS"]):
            return
        for (raw,) in db.execute("SELECT receipt FROM event ORDER BY seq"):
            r = _open(raw,self.provider.key.public_key(),RECEIPT)
            if expected==(r["generation"],r["head"],r["writer"]):
                return
        raise ActivationRejected("admitted predecessor not retained in provider history")

    def run(self,raw):
        """One irrevocable admission, then one synchronous local CAS attempt."""
        with self.lock:
            with self._transaction() as db:
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("admission already consumed")
                with self.provider._transaction() as pd:
                    state,nonces,last,used = self._provider_state(pd)
                    a = self._admission_record(raw,state.writer_key)
                    self.provider._apply_rotation(raw,self.provider.clock(),state,nonces,last,used)
                    self._append(db,1,a)
            # No dispatch before both witness and admission commit. Rotation
            # in this gap causes provider denial, never a second attempt.
            receipt = self.provider.dispatch(raw)
            a_raw = _seal(a)
            with self._transaction() as db:
                snapshot,stored = self._scan(db)
                if snapshot.state!="PENDING_KEEP_HOLD" or stored!=a_raw:
                    raise ActivationRejected("admission changed")
                with self.provider._transaction() as pd:
                    self._provider_state(pd)
                    if self._exact_provider_receipt(pd,raw)!=receipt:
                        raise ActivationRejected("provider receipt not retained")
                    self._append(db,2,self._outcome_record(a_raw,a,receipt))
                return self._scan(db)[0]

    def _check_retained_outcome(self,db,receipt):
        outcome = _unseal(db.execute("SELECT payload FROM event WHERE seq=2").fetchone()[0])
        if receipt!=_decode(outcome["receipt"],MAX_FRAME):
            raise ActivationRejected("retained supervisor outcome differs from provider")

    def _observation_frame(self,challenge,body,observer_key,now,db):
        frame = _frame(body,observer_key,OBSERVATION)
        verify_observation(challenge,frame,binding=self.binding,scope=self.provider.scope,observer=self.observer,now=now)
        return frame

    def _observation_context(self,pd,admission,db):
        return {}

    def observe(self,challenge,*,observer_key,clock):
        """Read-only diagnostic under supervisor, witness and provider locks.

        Fresh caller nonce, exact request and journal binding. An absent receipt
        is not proof of no remote execution; old generation is not quiescence.
        """
        if _own(observer_key)!=self.observer:
            raise ActivationRejected("wrong independent observer")
        _challenge(challenge,self.binding,self.provider.scope,clock())
        with self.lock,self._transaction() as db:
            witness = self._verify(db)
            snapshot,a_raw = self._scan(db)
            if a_raw is None or snapshot.request_sha256!=challenge["request_sha256"]:
                raise ActivationRejected("no exact admitted request")
            a = _unseal(a_raw)
            raw = _decode(a["request"],MAX_FRAME)
            b = _open(raw,_pub(bytes.fromhex(a["writer"])),CAS)
            with self.provider._transaction() as pd:
                state,_,last,_ = self._provider_state(pd)
                self._admitted_prefix(pd,b)
                receipt = self._exact_provider_receipt(pd,raw)
                if receipt is not None:
                    self._outcome_record(a_raw,a,receipt)
                if snapshot.outcome_sha256 is not None:
                    self._check_retained_outcome(db,receipt)
                now = clock()
                _challenge(challenge,self.binding,self.provider.scope,now)
                if now<last:
                    raise ActivationRejected("observation clock regression")
                if state.head[0]<b["before"][0] or (state.head[0]==b["before"][0] and list(state.head)!=b["before"]):
                    raise ActivationRejected("provider predecessor rollback")
                body = {"challenge_sha256":_hash(_canonical(challenge)),
                        "scope":self.provider.scope,"journal":_hash(self.binding),
                        "request_sha256":snapshot.request_sha256,"issued":now,
                        "witness":list(witness),"journal_state":snapshot.state,
                        "receipt_sha256":None if receipt is None else _hash(receipt),
                        "generation":state.generation,"head":list(state.head),"writer":_hash(state.writer_key),
                        "admitted_generation":b["generation"],"admitted_writer":b["writer"],
                        "classification":"EXACT_RECEIPT_KEEP_HOLD" if receipt else "NO_EXACT_RECEIPT_KEEP_HOLD",
                        "hold":True,"release":False}
                body.update(self._observation_context(pd,a,db))
                return self._observation_frame(challenge,body,observer_key,now,db)


def _challenge(q,binding,scope,now):
    if (type(q) is not dict or set(q)!={"journal","scope","nonce","request_sha256","issued","expires"}
            or q["journal"]!=_hash(binding) or q["scope"]!=scope
            or not _hex(q["nonce"],32) or not _hex(q["request_sha256"],64)
            or not all(_epoch(v) for v in (q["issued"],q["expires"],now))
            or not 0<q["expires"]-q["issued"]<=WINDOW or not q["issued"]<=now<q["expires"]):
        raise ActivationRejected("observation challenge identity/freshness")


def verify_observation(q,raw,*,binding,scope,observer,now):
    _challenge(q,binding,scope,now)
    b = _open(raw,_pub(observer),OBSERVATION)
    return _verify_observation_body(q,b,scope,now)


def _verify_observation_body(q,b,scope,now,*,cleanup_state=False):
    states = ("PENDING_KEEP_HOLD","RECEIPT_KEEP_HOLD") + (("CLEANUP_KEEP_HOLD",) if cleanup_state else ())
    if (set(b)!={"challenge_sha256","scope","journal","request_sha256","issued","witness",
                "journal_state","receipt_sha256","generation","head","writer","admitted_generation",
                "admitted_writer","classification","hold","release"}
            or b["challenge_sha256"]!=_hash(_canonical(q)) or b["scope"]!=scope
            or b["journal"]!=q["journal"] or b["request_sha256"]!=q["request_sha256"]
            or not _epoch(b["issued"]) or not q["issued"]<=b["issued"]<=now
            or b["hold"] is not True or b["release"] is not False
            or not all(_hex(b[k],64) for k in ("writer","admitted_writer"))
            or b["journal_state"] not in states
            or b["classification"]!=("NO_EXACT_RECEIPT_KEEP_HOLD" if b["receipt_sha256"] is None
                                    else "EXACT_RECEIPT_KEEP_HOLD")
            or (b["receipt_sha256"] is not None and not _hex(b["receipt_sha256"],64))
            or (b["journal_state"]=="RECEIPT_KEEP_HOLD" and b["receipt_sha256"] is None)):
        raise ActivationRejected("invalid generation observation")
    _gen(b["generation"])
    _gen(b["admitted_generation"])
    _state(b["head"])
    w = _state(b["witness"])
    if w[0]!=(1 if b["journal_state"]=="PENDING_KEEP_HOLD" else 2):
        raise ActivationRejected("observation witness sequence mismatch")
    if b["generation"]<b["admitted_generation"]:
        raise ActivationRejected("provider generation rollback")
    if (b["generation"]==b["admitted_generation"])!=(b["writer"]==b["admitted_writer"]):
        raise ActivationRejected("generation/writer inconsistent")
    return b
