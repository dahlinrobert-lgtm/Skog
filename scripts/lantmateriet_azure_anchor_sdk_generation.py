"""Offline-only four-store generation/key authority + witnessed SDK journal.

The existing provider policy is authoritative in this fixture. Hold its
cooperating locks across all SDK work and commit the provider event only after
verified readbacks. Cross-store gaps remain HOLD; no distributed atomicity,
live broker exclusivity, deadline, recovery, release or production authority.
"""
import os
import sys

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_signed_activation import _hex,_epoch
from scripts.lantmateriet_remote_head_anchor import _frame,_open,_own,_pub,_state
from scripts.lantmateriet_remote_anchor_generation_fence import MAX_EVENTS,_gen
from scripts.lantmateriet_remote_anchor_writer_rotation import RECEIPT
from scripts.lantmateriet_remote_anchor_provider_witness import WitnessedRotatingWriterService
from scripts.lantmateriet_reader_head_anchor import provision_anchor,require_distinct,witness_genesis
from scripts.lantmateriet_remote_anchor_supervisor_journal import _provision,_seal,_unseal,_decode
from scripts.lantmateriet_remote_anchor_supervisor_witness import _locations
from scripts.lantmateriet_azure_anchor_sdk_journal import SdkJournal,SdkFixtureSession,ReadPin,INTENT
from scripts.lantmateriet_azure_anchor_sdk_wire import CONTROL_NAME,WriteSpec

AUTH=b"skog/synthetic-azure-sdk-generation/authorization/v1\x00"
MAX_BUNDLE=3500


def _binding(ledger,scope):
    if not _hex(ledger,64) or not _hex(scope,64) or ledger==scope:
        raise ActivationRejected("exact distinct fixture identity required")
    return _canonical({"domain":"skog/synthetic-azure-sdk-generation/v1","ledger":ledger,"provider_scope":scope})


def _anchor_binding(ledger,scope,anchor):
    if not _hex(anchor,64) or anchor in (ledger,scope):
        raise ActivationRejected("distinct journal witness required")
    return _canonical({"domain":"skog/synthetic-azure-sdk-generation-witness/v1","head_anchor_id":anchor,
                       "supervisor_binding_sha256":_hash(_binding(ledger,scope))})


def _identities(provider,ledger,anchor):
    if type(provider) is not WitnessedRotatingWriterService:
        raise ActivationRejected("exact witnessed provider required")
    b=_json(provider.binding)
    if len({ledger,anchor,provider.scope,b["service_id"],b["witness_id"]})!=5:
        raise ActivationRejected("distinct four-store fixture identities required")


def provision(root,ledger,anchor_path,anchor,provider):
    if sys.platform!="linux":
        raise ActivationRejected("Linux fixture required")
    _identities(provider,ledger,anchor)
    root,anchor_path=_locations(root,anchor_path)
    if os.path.lexists(root) or os.path.lexists(anchor_path):
        raise ActivationRejected("fresh journal and witness required")
    provider.status()
    _provision(root,_binding(ledger,provider.scope))
    provision_anchor(anchor_path,_anchor_binding(ledger,provider.scope,anchor))


def state_body(state):
    return {"generation":state.generation,"head":list(state.head),"writer":_hash(state.writer_key),
            "event_count":state.event_count}


def _state_body(b):
    if (type(b) is not dict or set(b)!={"generation","head","writer","event_count"}
            or not _hex(b["writer"],64) or type(b["event_count"]) is not int
            or not 0<=b["event_count"]<=MAX_EVENTS):
        raise ActivationRejected("bounded provider state required")
    _gen(b["generation"])
    _state(b["head"])
    return b


def _prefix(p):
    if (type(p) is not list or len(p)!=2 or type(p[0]) is not int
            or not 0<=p[0]<MAX_EVENTS or not _hex(p[1],64)):
        raise ActivationRejected("exact retained prefix required")
    return p


def bundle(ledger,scope,raw,actor,prefix,before,after,etag,version,observed):
    """Synthetic caller signs exact operation, provider prefix and SDK revisions."""
    b={"binding":_hash(_binding(ledger,scope)),"scope":scope,"actor":_own(actor).hex(),
       "provider_request_sha256":_hash(raw),"prefix":prefix,"before":before,"after":after,
       "previous_etag":etag,"previous_version":version,"observed":observed}
    frame=_frame(b,actor,AUTH)
    return _canonical({"authorization":frame.decode("ascii"),"provider_request":raw.decode("ascii")})


class _GenerationSdkPlan:
    """Shared generation policy and SDK execution, without journal ownership."""
    def _parts(self,request):
        if type(request) is not bytes or not 0<len(request)<=MAX_BUNDLE:
            raise ActivationRejected("bounded generation bundle required")
        try:
            env=_json(request)
            if set(env)!={"authorization","provider_request"} or request!=_canonical(env):
                raise ActivationRejected("canonical bundle required")
            sig=env["authorization"].encode("ascii")
            raw=env["provider_request"].encode("ascii")
            actor=bytes.fromhex(_json(sig)["body"]["actor"])
            b=_open(sig,_pub(actor),AUTH)
            if (set(b)!={"binding","scope","actor","provider_request_sha256","prefix","before","after",
                         "previous_etag","previous_version","observed"} or b["actor"]!=actor.hex()
                    or b["binding"]!=_hash(self.binding) or b["scope"]!=self.provider.scope
                    or b["provider_request_sha256"]!=_hash(raw) or not _epoch(b["observed"])):
                raise ActivationRejected("signed generation bundle mismatch")
            prefix=_prefix(b["prefix"])
            before,after=_state_body(b["before"]),_state_body(b["after"])
            if before["event_count"]!=prefix[0] or after["event_count"]!=prefix[0]+1:
                raise ActivationRejected("exact event successor required")
            return b,raw,actor
        except (ValueError,TypeError,KeyError,AttributeError,UnicodeError) as exc:
            raise ActivationRejected("malformed generation bundle") from exc

    def _plan(self,request):
        b,_,_=self._parts(request)
        before,after=_canonical(b["before"]),_canonical(b["after"])
        prev=ReadPin(CONTROL_NAME,_hash(before),len(before),b["previous_etag"],b["previous_version"])
        return prev,WriteSpec(INTENT,request),WriteSpec(CONTROL_NAME,after,prev.etag,prev.version_id)

    def _request_bytes(self,a):
        return _decode(a["request"],MAX_BUNDLE)

    def _authorize(self,db,scanned,request):
        b,raw,actor=self._parts(request)
        if list(self.provider._history(db)[0])!=b["prefix"]:
            raise ActivationRejected("admitted provider prefix changed")
        state,nonces,last,used=scanned
        now=self.provider.clock()
        if now!=b["observed"]:
            raise ActivationRejected("fixture observation changed")
        updated,_,body=self.provider._apply_rotation(raw,now,state,nonces,last,used)
        if (state_body(state)!=b["before"] or state_body(updated)!=b["after"]
                or body["audience"]!=_hash(actor)):
            raise ActivationRejected("SDK authorization does not match provider policy")
        return updated,raw,_frame(body,self.provider.key,RECEIPT),now

    def _retained(self,pd,request,completed):
        b,raw,_=self._parts(request)
        current,rows,_=self.provider._history(pd)
        seq,digest=b["prefix"]
        if seq>current[0] or digest!=(witness_genesis(self.provider.witness_binding) if seq==0 else rows[seq-1][1]):
            raise ActivationRejected("admitted provider history not retained; HOLD")
        if completed:
            event=pd.execute("SELECT request,receipt,observed FROM event WHERE seq=?",(seq+1,)).fetchone()
            if event is None or event[0]!=raw or event[2]!=b["observed"]:
                raise ActivationRejected("completed provider event not retained; HOLD")
            receipt=_open(event[1],self.provider.key.public_key(),RECEIPT)
            if (receipt["generation"]!=b["after"]["generation"] or receipt["head"]!=b["after"]["head"]
                    or receipt["writer"]!=b["after"]["writer"]):
                raise ActivationRejected("completed provider event mismatch; HOLD")

    def _dispatch_admitted(self,request,session,admission_raw):
        # Both provider locks span the SDK work and witness-first provider commit.
        with self.provider._paired_transaction(advance=True) as (pd,scanned):
            updated,raw,receipt,now=self._authorize(pd,scanned,request)
            self.provider._append(pd,updated.event_count,raw,receipt,now)
            if self.provider._scan(pd)[0]!=updated:
                raise ActivationRejected("provider transition mismatch")
            def recheck_observation():
                if self.provider.clock()!=now:
                    raise ActivationRejected("fixture observation changed during SDK operation; HOLD")
            outcome=self._perform(request,session,admission_raw,before_control=recheck_observation)
            recheck_observation()
        return outcome


class GenerationSdkJournal(_GenerationSdkPlan,SdkJournal):
    def __init__(self,root,ledger,anchor_path,anchor,provider):
        _identities(provider,ledger,anchor)
        self.provider=provider
        self._binding_for=lambda lid:_binding(lid,provider.scope)
        self._anchor_binding_for=lambda lid,aid:_anchor_binding(lid,provider.scope,aid)
        super().__init__(root,ledger,anchor_path,anchor)
        try:
            require_distinct(self.path,self.anchor.path,provider.path,provider.witness_path)
            self.status()
        except BaseException:
            self.close()
            raise

    def status(self):
        with self.lock,self._transaction() as db:
            self._verify(db)
            snapshot,a=self._scan(db)
            with self.provider._transaction() as pd:
                if a is not None:
                    self._retained(pd,self._request_bytes(_unseal(a)),snapshot.outcome_sha256 is not None)
            return snapshot

    def run(self,request,session):
        if type(session) is not SdkFixtureSession:
            raise ActivationRejected("exact SDK fixture session required")
        admission=self._admission(request)
        with self.lock:
            with self._transaction() as db:
                self._verify(db)
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("admission consumed; HOLD")
                with self.provider._paired_transaction() as (pd,scanned):
                    self._authorize(pd,scanned,request)
                self._append(db,1,admission)
            admission_raw=_seal(admission)
            outcome=self._dispatch_admitted(request,session,admission_raw)
            # Only this invocation after confirmed provider commit can record outcome.
            with self._transaction() as db:
                self._verify(db)
                snap,stored=self._scan(db)
                if snap.state!="PENDING_KEEP_HOLD" or stored!=admission_raw:
                    raise ActivationRejected("pending admission changed")
                with self.provider._transaction() as pd:
                    self._retained(pd,request,True)
                    self._append(db,2,outcome)
                return self._scan(db)[0]
