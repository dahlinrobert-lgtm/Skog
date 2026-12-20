"""Offline-only generation CAS with witnessed admission and bounded direct child.

Known public fixture service/cleanup keys, fixed fixture epoch, one spawn.
Deadline includes spawn and receipt validation, not admission, final durable
record or cleanup grace. No hard-real-time guarantee or remote quiescence.
"""
import multiprocessing as mp
import os
import signal
import sys
import time

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_own,_pub,MAX_FRAME
from scripts.lantmateriet_reader_head_anchor import provision_anchor
from scripts.lantmateriet_pinned_worker_supervisor import _reap,_block
from scripts.lantmateriet_remote_anchor_supervisor_journal import (
    _provision,_unseal,_seal,_decode,MAX_RECORD,Snapshot,_JOURNAL,
)
from scripts.lantmateriet_remote_anchor_supervisor_witness import _locations
from scripts.lantmateriet_remote_anchor_generation_supervisor import (
    GenerationSupervisor,_identity,_witness,_challenge,_verify_observation_body,
)
from scripts.lantmateriet_remote_anchor_writer_rotation import RotatingWriterService,RECEIPT

_SERVICE = Ed25519PrivateKey.from_private_bytes(b"\x75"*32)
_CLEANUP = Ed25519PrivateKey.from_private_bytes(b"\x77"*32)
_NOW = 1797638400
EVIDENCE = b"skog/synthetic-generation-direct-child/cleanup/v1\x00"
OBSERVATION = b"skog/synthetic-generation-direct-child/observation/v1\x00"
_CASES = frozenset({"ok","before","in-transaction","after-commit","after-result",
                    "ignore-term","crash-result","partial-result","wrong-result","missing-result"})
_PHASES = ("STARTING","BEFORE_DISPATCH","IN_TRANSACTION","COMMITTED","RESULT")


def _identity_deadline(ledger,scope,observer):
    b = _json(_identity(ledger,scope,observer))
    b["domain"] = "skog/synthetic-generation-deadline/v1"
    b["cleanup"] = _hash(_own(_CLEANUP))
    return _canonical(b)


def _witness_deadline(binding,anchor_id):
    b = _json(_witness(binding,anchor_id))
    b["domain"] = "skog/synthetic-generation-deadline-witness/v1"
    return _canonical(b)


def provision(root,ledger,anchor_path,anchor_id,*,scope,observer):
    binding = _identity_deadline(ledger,scope,observer)
    if anchor_id in (ledger,scope):
        raise ActivationRejected("distinct witness identity")
    root,anchor_path = _locations(root,anchor_path)
    if os.path.lexists(root) or os.path.lexists(anchor_path):
        raise ActivationRejected("fresh deadline journal and witness required")
    _provision(root,binding)
    provision_anchor(anchor_path,_witness_deadline(binding,anchor_id))


def _settings(case,deadline_ms,*,witnessed=False):
    if (sys.platform!="linux" or type(case) is not str or (case not in _CASES and not (witnessed and case=="after-witness"))
            or type(deadline_ms) is not int or not 100<=deadline_ms<=10000):
        raise ActivationRejected("invalid direct child fixture settings")


def _child(path,inode,sid,initial,fencer,raw,case,phase,packet,witness=None):
    try:
        if case=="ignore-term":
            signal.signal(signal.SIGTERM,signal.SIG_IGN)
        phase.value = 1
        if case in ("before","ignore-term"):
            _block()
        common = dict(service_id=sid,writer_key=initial,fence_key=fencer,
                      service_key=_SERVICE,clock=lambda:_NOW)
        if witness is None:
            s = RotatingWriterService(path,**common)
        else:
            from scripts.lantmateriet_remote_anchor_provider_witness import WitnessedRotatingWriterService
            wpath,winode,wid,scope,prefix = witness
            s = WitnessedRotatingWriterService(path,wpath,witness_id=wid,**common)
            if s.witness_inode!=winode or s.scope!=scope:
                raise ActivationRejected("provider witness identity changed")
            advance = s._advance_witness
            def after_witness(*args):
                advance(*args)
                if case=="after-witness":
                    _block()
            s._advance_witness = after_witness
        if s.inode!=inode:
            raise ActivationRejected("provider inode changed")
        append = s._append
        def inside(*args):
            append(*args)
            phase.value = 2
            if case=="in-transaction":
                _block()
        s._append = inside
        receipt = s.dispatch(raw) if witness is None else s.dispatch_at_prefix(raw,prefix)
        phase.value = 3
        if case=="after-commit":
            _block()
        if case=="missing-result":
            return
        record = receipt+bytes(MAX_FRAME-len(receipt))
        if case=="partial-result":
            packet[:16] = record[:16]
            return
        if case=="wrong-result":
            record = record[:-1]+b"\x01"
        packet[:] = record
        phase.value = 4
        if case=="crash-result":
            os._exit(76)
        if case=="after-result":
            _block()
    except Exception:
        os._exit(77)


def _launch(provider,admission,expected):
    """Return bounded signed diagnostic only when direct-child exit confirmed."""
    return _launch_bound(provider,admission,expected)


def _launch_bound(provider,admission,expected,*,witness=None):
    case,deadline_ms = admission["case"],admission["deadline_ms"]
    _settings(case,deadline_ms,witnessed=witness is not None)
    start = time.monotonic_ns()
    deadline = start+deadline_ms*1_000_000
    ctx = mp.get_context("spawn")
    packet,phase = ctx.RawArray("B",MAX_FRAME),ctx.RawValue("B",0)
    process = ctx.Process(target=_child,args=(provider.path,provider.inode,
        _json(provider.binding)["service_id"],provider.writer.public_bytes_raw(),
        provider.fencer.public_bytes_raw(),_decode(admission["request"],MAX_FRAME),
        case,phase,packet,witness),daemon=True)
    status,receipt,reaped,timely = "SUPERVISOR_ERROR",None,False,False
    pid,code = None,None
    try:
        if time.monotonic_ns()<deadline:
            process.start()
            process.join(max(0,deadline-time.monotonic_ns())/1e9)
            timely = process.exitcode is not None and time.monotonic_ns()<deadline
            status = "REJECTED" if timely else "DEADLINE"
        else:
            status = "DEADLINE"
    except (OSError,ValueError,RuntimeError):
        status = "SUPERVISOR_ERROR"
    finally:
        pid = process.pid
        if pid is not None:
            try:
                reaped = _reap(process)
            except (OSError,ValueError):
                reaped = False
            if reaped:
                code = process.exitcode
                process.close()
        else:
            process.close()
    if not reaped or code is None:
        return None,None
    name = _PHASES[phase.value] if phase.value<len(_PHASES) else "INVALID"
    if (timely and status=="REJECTED" and code==0 and name=="RESULT"
            and bytes(packet)==expected+bytes(MAX_FRAME-len(expected))):
        _open(expected,_SERVICE.public_key(),RECEIPT)
        if time.monotonic_ns()<deadline:
            receipt,status = expected,"VERIFIED_LOCAL_RECEIPT_KEEP_HOLD"
        else:
            status = "DEADLINE"
    elapsed = (time.monotonic_ns()-start)//1_000_000
    if receipt is not None and elapsed>=deadline_ms:
        receipt,status = None,"DEADLINE"
    body = {"admission_sha256":_hash(_seal(admission)),"request_sha256":admission["request_sha256"],
            "case":case,"deadline_ms":deadline_ms,"pid":pid,"exit_code":code,
            "elapsed_ms":elapsed,"phase":name,"status":status,
            "receipt_sha256":None if receipt is None else _hash(receipt),
            "direct_child_reaped":True,"hold":True,"release":False}
    return receipt,_frame(body,_CLEANUP,EVIDENCE)


def _check_evidence(admission,receipt,evidence):
    b = _open(evidence,_CLEANUP.public_key(),EVIDENCE)
    verified = b.get("status")=="VERIFIED_LOCAL_RECEIPT_KEEP_HOLD"
    if (set(b)!={"admission_sha256","request_sha256","case","deadline_ms","pid","exit_code",
                "elapsed_ms","phase","status","receipt_sha256","direct_child_reaped","hold","release"}
            or b["admission_sha256"]!=_hash(_seal(admission))
            or b["request_sha256"]!=admission["request_sha256"]
            or b["case"]!=admission["case"] or type(b["deadline_ms"]) is not int
            or b["deadline_ms"]!=admission["deadline_ms"] or type(b["pid"]) is not int or b["pid"]<=0
            or type(b["exit_code"]) is not int or type(b["elapsed_ms"]) is not int or b["elapsed_ms"]<0
            or b["phase"] not in _PHASES or b["status"] not in
                ("VERIFIED_LOCAL_RECEIPT_KEEP_HOLD","DEADLINE","REJECTED","SUPERVISOR_ERROR")
            or b["direct_child_reaped"] is not True or b["hold"] is not True or b["release"] is not False
            or verified!=(receipt is not None)
            or b["receipt_sha256"]!=(None if receipt is None else _hash(receipt))
            or (verified and (b["exit_code"]!=0 or b["phase"]!="RESULT"
                             or b["elapsed_ms"]>=b["deadline_ms"]))):
        raise ActivationRejected("cleanup evidence binding")
    return b


class DeadlineGenerationSupervisor(GenerationSupervisor):
    _identity_for = staticmethod(_identity_deadline)
    _witness_for = staticmethod(_witness_deadline)

    def __init__(self,*args,provider,observer,**kwargs):
        if type(provider) is not self._provider_type or _own(provider.key)!=_own(_SERVICE):
            raise ActivationRejected("known synthetic service fixture required")
        super().__init__(*args,provider=provider,observer=observer,**kwargs)

    def _provider_state(self,db):
        state,nonces,last,used = super()._provider_state(db)
        if (_own(_CLEANUP) in used or _hash(_own(_CLEANUP)) in
                (self.provider.audience,self.provider.issuers["FENCE"],_hash(self.observer),_hash(_own(_JOURNAL)))):
            raise ActivationRejected("distinct cleanup signer required")
        return state,nonces,last,used

    def _deadline_admission(self,raw,writer,case,budget):
        _settings(case,budget)
        return dict(self._admission_record(raw,writer),case=case,deadline_ms=budget)

    def _deadline_outcome(self,a_raw,a,receipt,evidence):
        _check_evidence(a,receipt,evidence)
        if receipt is not None:
            self._outcome_record(a_raw,a,receipt)
        return {"binding":_hash(self.binding),"phase":"OUTCOME","admission_sha256":_hash(a_raw),
                "receipt":None if receipt is None else receipt.hex(),"cleanup":evidence.hex(),
                "hold":True,"release":False}

    def _canonical_admission(self,a):
        return self._deadline_admission(_decode(a["request"],MAX_FRAME),
                                       _decode(a["writer"],32),a["case"],a["deadline_ms"])

    def _canonical_outcome(self,a_raw,a,receipt,evidence,o):
        return self._deadline_outcome(a_raw,a,receipt,evidence)

    def _scan(self,db):
        rows = db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END "
                          "FROM event ORDER BY seq LIMIT 3",(MAX_RECORD,)).fetchall()
        if len(rows)>2 or [r[0] for r in rows]!=list(range(1,len(rows)+1)):
            raise ActivationRejected("deadline journal sequence")
        if not rows:
            return Snapshot("EMPTY_KEEP_HOLD"),None
        a_raw = rows[0][1]
        a = _unseal(a_raw)
        try:
            expected = self._canonical_admission(a)
            if _canonical(a)!=_canonical(expected):
                raise ActivationRejected("deadline admission mismatch")
            if len(rows)==1:
                return Snapshot("PENDING_KEEP_HOLD",a["request_sha256"]),a_raw
            o_raw = rows[1][1]
            o = _unseal(o_raw)
            receipt = None if o["receipt"] is None else _decode(o["receipt"],MAX_FRAME)
            evidence = _decode(o["cleanup"],MAX_FRAME)
            if _canonical(o)!=_canonical(self._canonical_outcome(a_raw,a,receipt,evidence,o)):
                raise ActivationRejected("deadline outcome mismatch")
            return Snapshot("RECEIPT_KEEP_HOLD" if receipt else "CLEANUP_KEEP_HOLD",
                            a["request_sha256"],_hash(o_raw),True),a_raw
        except (KeyError,TypeError,ValueError) as exc:
            raise ActivationRejected("invalid deadline supervisor record") from exc

    def run(self,raw,case="ok",*,deadline_ms=2000):
        _settings(case,deadline_ms)
        with self.lock:
            with self._transaction() as db:
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("deadline admission consumed")
                with self.provider._transaction() as pd:
                    state,nonces,last,used = self._provider_state(pd)
                    if self.provider.clock()!=_NOW:
                        raise ActivationRejected("fixed synthetic clock required")
                    a = self._deadline_admission(raw,state.writer_key,case,deadline_ms)
                    _,_,body = self.provider._apply_rotation(raw,_NOW,state,nonces,last,used)
                    expected = _frame(body,_SERVICE,RECEIPT)
                    self._append(db,1,a)
            receipt,evidence = _launch(self.provider,a,expected)
            if evidence is None:
                # Do not acquire provider locks when child cleanup unconfirmed.
                return Snapshot("PENDING_KEEP_HOLD",a["request_sha256"])
            a_raw = _seal(a)
            outcome = self._deadline_outcome(a_raw,a,receipt,evidence)
            with self._transaction() as db:
                snapshot,stored = self._scan(db)
                if snapshot.state!="PENDING_KEEP_HOLD" or stored!=a_raw:
                    raise ActivationRejected("deadline admission changed")
                with self.provider._transaction() as pd:
                    self._provider_state(pd)
                    if receipt is not None and self._exact_provider_receipt(pd,raw)!=receipt:
                        raise ActivationRejected("receipt not retained")
                    self._append(db,2,outcome)
                return self._scan(db)[0]

    def _check_retained_outcome(self,db,receipt):
        o = _unseal(db.execute("SELECT payload FROM event WHERE seq=2").fetchone()[0])
        if o["receipt"] is not None and receipt!=_decode(o["receipt"],MAX_FRAME):
            raise ActivationRejected("retained deadline receipt differs from provider")

    def _observation_frame(self,challenge,body,observer_key,now,db):
        row = db.execute("SELECT payload FROM event WHERE seq=2").fetchone()
        body["cleanup_sha256"] = None if row is None else _hash(_decode(_unseal(row[0])["cleanup"],MAX_FRAME))
        frame = _frame(body,observer_key,OBSERVATION)
        verify_observation(challenge,frame,binding=self.binding,scope=self.provider.scope,
                           observer=self.observer,now=now)
        return frame


def verify_observation(q,raw,*,binding,scope,observer,now):
    _challenge(q,binding,scope,now)
    b = _open(raw,_pub(observer),OBSERVATION)
    cleanup = b.get("cleanup_sha256")
    from scripts.lantmateriet_signed_activation import _hex
    if ("cleanup_sha256" not in b or (cleanup is not None and not _hex(cleanup,64))
            or (cleanup is None)!=(b.get("journal_state")=="PENDING_KEEP_HOLD")):
        raise ActivationRejected("invalid observation cleanup binding")
    _verify_observation_body(q,{k:v for k,v in b.items() if k!="cleanup_sha256"},scope,now,cleanup_state=True)
    return b
