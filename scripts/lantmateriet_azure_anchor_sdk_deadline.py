"""Offline-only scope SDK direct-child deadline candidate.

Trusted spawnable *test fixture* factory supplies the terminal SDK transport;
no live client configuration. The parent alone owns the journal and witness.
An uncertain result never records a successful outcome or releases HOLD.
"""
from dataclasses import dataclass
import multiprocessing as mp
import os
import signal
import time

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_own,MAX_FRAME
from scripts.lantmateriet_remote_anchor_generation_deadline import _SERVICE,_NOW
from scripts.lantmateriet_pinned_worker_supervisor import _reap,_block
from scripts.lantmateriet_remote_anchor_supervisor_journal import _seal,_unseal,_decode,MAX_RECORD,Snapshot
from scripts.lantmateriet_remote_anchor_provider_witness import WitnessedRotatingWriterService
from scripts.lantmateriet_azure_anchor_sdk_generation import GenerationSdkJournal,_GenerationSdkPlan
from scripts.lantmateriet_azure_anchor_sdk_journal import SdkJournal,SdkFixtureSession,Receipt
from scripts.lantmateriet_azure_anchor_sdk_scope import ScopeSdkJournal
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

_CLEANUP=Ed25519PrivateKey.from_private_bytes(b"\x83"*32)
DOMAIN=b"skog/synthetic-azure-sdk-scope-deadline/cleanup/v1\x00"
_CASES=frozenset({"ok","before","ignore-term","after-commit","after-result",
                  "missing-result","partial-result","bad-result","crash-result",
                  "blocked-control","lost-control","blocked-readback","after-witness"})
_PHASES=("STARTING","BEFORE_SDK","SDK","PROVIDER_COMMITTED","RESULT")


def _settings(case,budget):
    if type(case) is not str or case not in _CASES or type(budget) is not int or not 100<=budget<=10000:
        raise ActivationRejected("invalid direct child fixture settings")


class _Execution(_GenerationSdkPlan):
    # No journal path, lock or witness handle is passed to the child.
    _perform=SdkJournal._perform
    _outcome=SdkJournal._outcome
    _evidence=SdkJournal._evidence

    def __init__(self,binding,provider):
        self.binding,self.provider=binding,provider


def _worker(config,binding,admission_raw,request,case,factory,phase,packet):
    try:
        if case=="ignore-term":
            signal.signal(signal.SIGTERM,signal.SIG_IGN)
        phase.value=1
        if case in ("before","ignore-term"):
            _block()
        path,wpath,inode,winode,sid,wid,scope,writer,fencer=config
        provider=WitnessedRotatingWriterService(path,wpath,service_id=sid,witness_id=wid,
                    writer_key=writer,fence_key=fencer,service_key=_SERVICE,clock=lambda:_NOW)
        if (provider.inode,provider.witness_inode,provider.scope)!=(inode,winode,scope):
            raise ActivationRejected("provider identity changed")
        if case=="after-witness":
            advance=provider._advance_witness
            def stop(*args):
                advance(*args)
                _block()
            provider._advance_witness=stop
        with factory(provider,case) as session:
            if type(session) is not SdkFixtureSession:
                raise ActivationRejected("exact trusted fixture session required")
            phase.value=2
            outcome=_Execution(binding,provider)._dispatch_admitted(request,session,admission_raw)
        phase.value=3
        if case=="after-commit":
            _block()
        if case=="missing-result":
            return
        raw=_seal(outcome)
        record=raw+bytes(MAX_RECORD-len(raw))
        if case=="partial-result":
            packet[:16]=record[:16]
            return
        if case=="bad-result":
            record=record[:-1]+b"\x01"
        packet[:]=record
        phase.value=4
        if case=="crash-result":
            os._exit(76)
        if case=="after-result":
            _block()
    except Exception:
        os._exit(77)


def _check_cleanup(a_raw,a,raw,evidence):
    b=_open(evidence,_CLEANUP.public_key(),DOMAIN)
    verified=b.get("status")=="VERIFIED_KEEP_HOLD"
    if (set(b)!={"admission_sha256","request_sha256","case","deadline_ms","pid","exit_code",
                "elapsed_ms","phase","status","outcome_sha256","direct_child_reaped","hold","release"}
            or b["admission_sha256"]!=_hash(a_raw) or b["request_sha256"]!=a["request_sha256"]
            or b["case"]!=a["case"] or type(b["deadline_ms"]) is not int or b["deadline_ms"]!=a["deadline_ms"]
            or type(b["pid"]) is not int or b["pid"]<=0 or type(b["exit_code"]) is not int
            or type(b["elapsed_ms"]) is not int or b["elapsed_ms"]<0 or b["phase"] not in _PHASES
            or b["status"] not in ("VERIFIED_KEEP_HOLD","DEADLINE","REJECTED","SUPERVISOR_ERROR")
            or b["direct_child_reaped"] is not True or b["hold"] is not True or b["release"] is not False
            or verified!=(raw is not None) or b["outcome_sha256"]!=(None if raw is None else _hash(raw))
            or (verified and (b["exit_code"]!=0 or b["phase"]!="RESULT" or b["elapsed_ms"]>=b["deadline_ms"]))):
        raise ActivationRejected("invalid cleanup evidence")
    return b


@dataclass(frozen=True)
class Result:
    snapshot: Snapshot
    cleanup: bytes | None


class DeadlineGenerationJournal(GenerationSdkJournal):
    def _deadline_admission(self,request,case,budget):
        _settings(case,budget)
        return dict(self._admission(request),case=case,deadline_ms=budget)

    def _validate_worker(self,a_raw,request,raw):
        o=_unseal(raw)
        expected=self._outcome(a_raw,request,Receipt(**o["intent"]),Receipt(**o["control"]),
                               Receipt(**o["outcome"]))
        if _canonical(o)!=_canonical(expected):
            raise ActivationRejected("worker outcome differs from exact SDK plan")
        return o

    def _scan(self,db):
        rows=db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END "
                        "FROM event ORDER BY seq LIMIT 3",(MAX_RECORD,)).fetchall()
        if not rows:
            return super()._scan(db)
        a_raw=rows[0][1]
        a=_unseal(a_raw)
        if "deadline_ms" not in a:
            # Existing scope is not re-initialized or migrated.
            return super()._scan(db)
        if len(rows)>2 or [r[0] for r in rows]!=list(range(1,len(rows)+1)):
            raise ActivationRejected("deadline journal sequence")
        try:
            request=self._request_bytes(a)
            if _canonical(a)!=_canonical(self._deadline_admission(request,a["case"],a["deadline_ms"])):
                raise ActivationRejected("deadline admission mismatch")
            if len(rows)==1:
                return Snapshot("PENDING_KEEP_HOLD",_hash(request)),a_raw
            o=_unseal(rows[1][1])
            if set(o)!={"worker","cleanup"}:
                raise ActivationRejected("deadline outcome shape")
            worker=_decode(o["worker"],MAX_RECORD)
            self._validate_worker(a_raw,request,worker)
            _check_cleanup(a_raw,a,worker,_decode(o["cleanup"],MAX_FRAME))
            return Snapshot("READBACK_VERIFIED_KEEP_HOLD",_hash(request),_hash(rows[1][1]),True),a_raw
        except (KeyError,ValueError,TypeError) as exc:
            raise ActivationRejected("malformed deadline journal") from exc

    def _launch(self,a_raw,a,request,factory):
        start=time.monotonic_ns()
        deadline=start+a["deadline_ms"]*1_000_000
        p=self.provider
        b=_json(p.binding)
        config=(p.path,p.witness_path,p.inode,p.witness_inode,b["service_id"],b["witness_id"],
                p.scope,p.writer.public_bytes_raw(),p.fencer.public_bytes_raw())
        ctx=mp.get_context("spawn")
        packet,phase=ctx.RawArray("B",MAX_RECORD),ctx.RawValue("B",0)
        child=ctx.Process(target=_worker,args=(config,self.binding,a_raw,request,a["case"],
                                              factory,phase,packet),daemon=True)
        status,timely,reaped="SUPERVISOR_ERROR",False,False
        pid,code=None,None
        try:
            if time.monotonic_ns()<deadline:
                child.start()
                child.join(max(0,deadline-time.monotonic_ns())/1e9)
                timely=child.exitcode is not None and time.monotonic_ns()<deadline
                status="REJECTED" if timely else "DEADLINE"
            else:
                status="DEADLINE"
        except (OSError,ValueError,RuntimeError):
            status="SUPERVISOR_ERROR"
        finally:
            pid=child.pid
            if pid is not None:
                try:
                    reaped=_reap(child)
                except (OSError,ValueError):
                    reaped=False
                if reaped:
                    code=child.exitcode
                    child.close()
            else:
                child.close()
        if not reaped or code is None:
            return None,None
        name=_PHASES[phase.value] if phase.value<len(_PHASES) else "STARTING"
        worker=None
        if timely and code==0 and name=="RESULT":
            try:
                raw=bytes(packet).rstrip(b"\x00")
                self._validate_worker(a_raw,request,raw)
                if time.monotonic_ns()<deadline:
                    worker,status=raw,"VERIFIED_KEEP_HOLD"
                else:
                    status="DEADLINE"
            except (ActivationRejected,KeyError,TypeError,ValueError):
                status="REJECTED"
        elapsed=(time.monotonic_ns()-start)//1_000_000
        if worker is not None and elapsed>=a["deadline_ms"]:
            worker,status=None,"DEADLINE"
        evidence=_frame({"admission_sha256":_hash(a_raw),"request_sha256":a["request_sha256"],
            "case":a["case"],"deadline_ms":a["deadline_ms"],"pid":pid,"exit_code":code,
            "elapsed_ms":elapsed,"phase":name,"status":status,
            "outcome_sha256":None if worker is None else _hash(worker),
            "direct_child_reaped":True,"hold":True,"release":False},_CLEANUP,DOMAIN)
        _check_cleanup(a_raw,a,worker,evidence)
        return worker,evidence

    def run(self,request,factory,case="ok",*,deadline_ms=2500):
        # The factory is trusted test code, not an untrusted request parameter.
        if _own(self.provider.key)!=_own(_SERVICE) or self.provider.clock()!=_NOW:
            raise ActivationRejected("known fixed service and clock required")
        a=self._deadline_admission(request,case,deadline_ms)
        a_raw=_seal(a)
        with self.lock:
            with self._transaction() as db:
                self._verify(db)
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("scope admission consumed; HOLD")
                with self.provider._paired_transaction() as (pd,scanned):
                    self._authorize(pd,scanned,request)
                self._append(db,1,a)
            worker,evidence=self._launch(a_raw,a,request,factory)
            if worker is None:
                # Do not acquire provider locks or write an outcome, even if
                # cleanup was confirmed. A missing receipt is ambiguous.
                return Result(Snapshot("PENDING_KEEP_HOLD",_hash(request)),evidence)
            _check_cleanup(a_raw,a,worker,evidence)
            self._validate_worker(a_raw,request,worker)
            with self._transaction() as db:
                self._verify(db)
                snap,stored=self._scan(db)
                if snap.state!="PENDING_KEEP_HOLD" or stored!=a_raw:
                    raise ActivationRejected("pending admission changed")
                with self.provider._transaction() as pd:
                    self._retained(pd,request,True)
                    self._append(db,2,{"worker":worker.hex(),"cleanup":evidence.hex()})
                return Result(self._scan(db)[0],evidence)


class DeadlineScopeSdkJournal(ScopeSdkJournal):
    _journal_type=DeadlineGenerationJournal

    def run(self,request,factory,case="ok",*,deadline_ms=2500):
        return self._journal.run(request,factory,case,deadline_ms=deadline_ms)
