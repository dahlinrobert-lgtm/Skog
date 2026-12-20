"""Offline-only generation-scoped synthetic provider writer authority.

Reuse the previous SQLite transaction and event schema with a distinct,
non-migrating identity/domain. Rotation authorizes exactly a fresh writer key
with proof of possession in the same commit as the generation increment.
Old keys cannot sign even fresh current-generation requests. No real key
custody, owner authorization, distributed quiescence or rollback guarantee.
"""
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_signed_activation import _hex,_epoch
from scripts.lantmateriet_remote_head_anchor import (
    _frame,_open,_pub,_state,_next,MAX_FRAME,MAX_WINDOW,
)
from scripts.lantmateriet_remote_anchor_generation_fence import (
    FencedAnchorService,MAX_EVENTS,_binding,_provision,_gen,
)

CAS = b"skog/synthetic-rotating-writer/cas/v1\x00"
ROTATE = b"skog/synthetic-rotating-writer/rotate/v1\x00"
POSSESSION = b"skog/synthetic-rotating-writer/possession/v1\x00"
RECEIPT = b"skog/synthetic-rotating-writer/receipt/v1\x00"


def _identity(service_id,writer_key,fence_key,service_key):
    b = _json(_binding(service_id,writer_key,fence_key,service_key))
    b["domain"] = "skog/synthetic-rotating-writer/v1"
    return _canonical(b)


def provision(path,*,service_id,writer_key,fence_key,service_key):
    """Fresh explicit v2 fixture; no adoption of older unscoped writer state."""
    _provision(path,_identity(service_id,writer_key,fence_key,service_key))


def possession_bytes(body):
    """Proof bound to full rotation intent except its proof field itself."""
    if type(body) is not dict:
        raise ActivationRejected("exact rotation intent required")
    return POSSESSION+_canonical({k:v for k,v in body.items() if k!="next_proof"})


@dataclass(frozen=True)
class Snapshot:
    generation: int
    head: tuple[int,str]
    event_count: int
    writer_key: bytes  # public key, not a credential
    hold: bool = True
    release_authorized: bool = False


class RotatingWriterService(FencedAnchorService):
    """Reconstruct current and retired keys solely from signed committed history."""
    _identity_binding = staticmethod(_identity)

    def _apply_rotation(self,raw,observed,state,nonces,last,used):
        # Only the current writer is tried for CAS, not an archived writer.
        # Historical evaluation uses the active writer at that historical step.
        try:
            b = _open(raw,_pub(state.writer_key),CAS)
            op,issuer = "CAS",_hash(state.writer_key)
        except ActivationRejected:
            b = _open(raw,self.fencer,ROTATE)
            op,issuer = "ROTATE",self.issuers["FENCE"]
        if (set(b)!={"scope","issuer","audience","op","nonce","issued","expires",
                     "generation","next_generation","before","after","writer",
                     "next_writer","next_proof"}
                or b["scope"]!=self.scope or b["issuer"]!=issuer or b["audience"]!=self.audience
                or b["op"]!=op or b["writer"]!=_hash(state.writer_key)
                or not _hex(b["nonce"],32) or b["nonce"] in nonces
                or not _epoch(b["issued"]) or not _epoch(b["expires"])
                or not 0<b["expires"]-b["issued"]<=MAX_WINDOW
                or not _epoch(observed) or observed<last
                or not b["issued"]<=observed<b["expires"]
                or _gen(b["generation"])!=state.generation or _state(b["before"])!=state.head):
            raise ActivationRejected("rotating writer identity, freshness or stale state")
        generation,head,writer = state.generation,state.head,state.writer_key
        retired = None
        if op=="CAS":
            if any(b[k] is not None for k in ("next_generation","next_writer","next_proof")):
                raise ActivationRejected("writer cannot rotate authority")
            head = _next(head,b["after"])
            result = "APPLIED_KEEP_HOLD"
        else:
            if (b["after"] is not None or _gen(b["next_generation"])!=generation+1
                    or not _hex(b["next_writer"],64) or not _hex(b["next_proof"],128)):
                raise ActivationRejected("exact next generation and writer proof required")
            new = bytes.fromhex(b["next_writer"])
            if new in used or _hash(new) in (self.audience,self.issuers["FENCE"]):
                raise ActivationRejected("writer keys are never reused or shared with authorities")
            try:
                _pub(new).verify(bytes.fromhex(b["next_proof"]),possession_bytes(b))
            except (InvalidSignature,ValueError) as exc:
                raise ActivationRejected("new writer proof of possession invalid") from exc
            retired = _hash(writer)
            writer = new
            generation += 1
            result = "ROTATED_KEEP_HOLD"
        updated = Snapshot(generation,head,state.event_count+1,writer)
        receipt = {"scope":self.scope,"issuer":self.audience,"audience":issuer,
                   "request_sha256":_hash(raw),"nonce":b["nonce"],"op":op,
                   "generation":generation,"head":list(head),"writer":_hash(writer),
                   "retired_writer":retired,"observed":observed,
                   "result":result,"hold":True,"release":False}
        return updated,b["nonce"],receipt

    def _scan(self,db):
        rows = db.execute("SELECT seq,CASE WHEN length(request)<=? THEN request END,"
                          "CASE WHEN length(receipt)<=? THEN receipt END,observed "
                          "FROM event ORDER BY seq LIMIT ?",(MAX_FRAME,MAX_FRAME,MAX_EVENTS+1)).fetchall()
        if len(rows)>MAX_EVENTS:
            raise ActivationRejected("rotating writer capacity")
        initial = self.writer.public_bytes_raw()
        state = Snapshot(1,(0,_hash(b"skog/rotating-writer/genesis/v1\x00"+self.binding)),0,initial)
        nonces,last,used = set(),0,{initial}
        for seq,(stored,request,receipt,observed) in enumerate(rows,1):
            if stored!=seq:
                raise ActivationRejected("rotating writer sequence gap")
            state,nonce,expected = self._apply_rotation(request,observed,state,nonces,last,used)
            actual = _open(receipt,self.key.public_key(),RECEIPT)
            if _canonical(actual)!=_canonical(expected):
                raise ActivationRejected("rotating writer stored receipt mismatch")
            nonces.add(nonce)
            used.add(state.writer_key)
            last = observed
        return state,nonces,last,used

    def dispatch(self,raw):
        with self._transaction() as db:
            state,nonces,last,used = self._scan(db)
            if state.event_count>=MAX_EVENTS:
                raise ActivationRejected("rotating writer exhausted")
            now = self.clock()
            updated,nonce,body = self._apply_rotation(raw,now,state,nonces,last,used)
            receipt = _frame(body,self.key,RECEIPT)
            self._append(db,updated.event_count,raw,receipt,now)
            if self._scan(db)[0]!=updated:
                raise ActivationRejected("rotating writer transaction mismatch")
        return receipt
