"""Offline-only service-side generation fencing contract.

A separate synthetic fixture models the atomic provider transaction: fence
epoch, exact head CAS and signed replay/outcome history are one SQLite
transaction. No network, runtime integration, owner authority, rollback-proof
store, or proof of remote quiescence. Existing anchor protocols unchanged.
"""
from contextlib import closing,contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
import stat

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_signed_activation import _hex,_epoch
from scripts.lantmateriet_remote_head_anchor import (
    _frame,_open,_pub,_own,_state,_next,MAX_FRAME,MAX_WINDOW,
)

CAS = b"skog/synthetic-fenced-anchor/cas/v1\x00"
FENCE = b"skog/synthetic-fenced-anchor/fence/v1\x00"
RECEIPT = b"skog/synthetic-fenced-anchor/receipt/v1\x00"
MAX_EVENTS = 256
_META = "CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS = ("CREATE TABLE event (seq INTEGER PRIMARY KEY, request BLOB NOT NULL, "
           "receipt BLOB NOT NULL, observed INTEGER NOT NULL)")
_SCHEMA = {"identity":_META,"event":_EVENTS}


def _binding(service_id,writer_key,fence_key,service_key):
    keys = (writer_key,fence_key,service_key)
    for k in keys:
        _pub(k)
    if not _hex(service_id,64) or len(set(keys))!=3:
        raise ActivationRejected("distinct fixture authority and service identity required")
    return _canonical({"domain":"skog/synthetic-fenced-anchor/v1","service_id":service_id,
                       "writer":_hash(writer_key),"fence":_hash(fence_key),"service":_hash(service_key)})


@dataclass(frozen=True)
class Snapshot:
    generation: int
    head: tuple[int,str]
    event_count: int
    hold: bool = True
    release_authorized: bool = False


def provision(path,*,service_id,writer_key,fence_key,service_key):
    """Explicit fresh fixture store, never inferred from old histories."""
    binding = _binding(service_id,writer_key,fence_key,service_key)
    _provision(path,binding)


def _provision(path,binding):
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _SCHEMA.values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)",(binding,))


def _gen(value):
    if type(value) is not int or not 1<=value<=MAX_EVENTS+1:
        raise ActivationRejected("invalid generation")
    return value


class FencedAnchorService:
    """Cooperating processes serialize through actual SQLite write transactions.

    No fence check outside the CAS transaction is authoritative. Both request
    and receipt are persisted atomically with the resulting generation/head.
    Rejected requests do not create a success receipt or mutate the store.
    A receipt is returned only after commit; loss of that receipt is uncertain.
    """
    _identity_binding = staticmethod(_binding)

    def __init__(self,path,*,service_id,writer_key,fence_key,service_key,clock):
        self.writer,self.fencer = _pub(writer_key),_pub(fence_key)
        own = _own(service_key)
        self.binding = self._identity_binding(service_id,writer_key,fence_key,own)
        self.scope = _hash(self.binding)
        self.issuers = {"CAS":_hash(writer_key),"FENCE":_hash(fence_key)}
        self.audience = _hash(own)
        self.key,self.clock = service_key,clock
        self.path = Path(path).absolute()
        st = self.path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
            raise ActivationRejected("unique regular fixture store required")
        self.path = self.path.resolve(strict=True)
        self.inode = st.st_dev,st.st_ino
        with self._transaction() as db:
            self._scan(db)

    @contextmanager
    def _transaction(self):
        st = self.path.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1
                or (st.st_dev,st.st_ino)!=self.inode):
            raise ActivationRejected("fenced service inode changed")
        with closing(sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,
                                     timeout=5,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone()!=("delete",):
                raise ActivationRejected("fenced service journal mode")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                actual = {name:(kind,sql) for name,kind,sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual!={k:("table",v) for k,v in _SCHEMA.items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall()!=[(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone()!=("ok",)):
                    raise ActivationRejected("fenced service schema/identity")
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def _apply(self,raw,observed,generation,head,nonces,last):
        # Distinct signed domains: writer cannot rotate the generation and
        # fencing authority cannot write a head.
        try:
            b = _open(raw,self.writer,CAS)
            op = "CAS"
        except ActivationRejected:
            b = _open(raw,self.fencer,FENCE)
            op = "FENCE"
        if (set(b)!={"scope","issuer","audience","op","nonce","issued","expires",
                     "generation","next_generation","before","after"}
                or b["scope"]!=self.scope or b["issuer"]!=self.issuers[op]
                or b["audience"]!=self.audience or b["op"]!=op
                or not _hex(b["nonce"],32) or b["nonce"] in nonces
                or not _epoch(b["issued"]) or not _epoch(b["expires"])
                or not 0<b["expires"]-b["issued"]<=MAX_WINDOW
                or not _epoch(observed) or observed<last
                or not b["issued"]<=observed<b["expires"]
                or _gen(b["generation"])!=generation
                or _state(b["before"])!=head):
            raise ActivationRejected("fenced request denied: identity, freshness, replay or stale state")
        if op=="CAS":
            if b["next_generation"] is not None:
                raise ActivationRejected("CAS cannot rotate generation")
            head = _next(head,b["after"])
            result = "APPLIED_KEEP_HOLD"
        else:
            if b["after"] is not None or _gen(b["next_generation"])!=generation+1:
                raise ActivationRejected("exact next generation without head mutation required")
            generation += 1
            result = "FENCED_KEEP_HOLD"
        receipt = {"scope":self.scope,"issuer":self.audience,"audience":self.issuers[op],
                   "request_sha256":_hash(raw),"nonce":b["nonce"],"op":op,
                   "generation":generation,"head":list(head),"observed":observed,
                   "result":result,"hold":True,"release":False}
        return generation,head,b["nonce"],receipt

    def _scan(self,db):
        rows = db.execute("SELECT seq,CASE WHEN length(request)<=? THEN request END,"
                          "CASE WHEN length(receipt)<=? THEN receipt END,observed "
                          "FROM event ORDER BY seq LIMIT ?",(MAX_FRAME,MAX_FRAME,MAX_EVENTS+1)).fetchall()
        if len(rows)>MAX_EVENTS:
            raise ActivationRejected("fenced service capacity")
        generation,head,nonces,last = 1,(0,_hash(b"skog/fenced-anchor/genesis/v1\x00"+self.binding)),set(),0
        for seq,(stored,request,receipt,observed) in enumerate(rows,1):
            if stored!=seq:
                raise ActivationRejected("fenced sequence gap")
            generation,head,nonce,expected = self._apply(request,observed,generation,head,nonces,last)
            actual = _open(receipt,self.key.public_key(),RECEIPT)
            if _canonical(actual)!=_canonical(expected):
                raise ActivationRejected("fenced stored receipt mismatch")
            nonces.add(nonce)
            last = observed
        return Snapshot(generation,head,len(rows)),nonces,last

    def status(self):
        with self._transaction() as db:
            return self._scan(db)[0]

    def _append(self,db,seq,raw,receipt,observed):
        db.execute("INSERT INTO event VALUES (?,?,?,?)",(seq,raw,receipt,observed))

    def dispatch(self,raw):
        with self._transaction() as db:
            state,nonces,last = self._scan(db)
            if state.event_count>=MAX_EVENTS:
                raise ActivationRejected("fenced service exhausted")
            # Sample only after acquiring the write transaction, not when
            # enqueued. The persisted watermark rejects clock regression.
            now = self.clock()
            generation,head,nonce,body = self._apply(raw,now,state.generation,state.head,nonces,last)
            receipt = _frame(body,self.key,RECEIPT)
            self._append(db,state.event_count+1,raw,receipt,now)
            if self._scan(db)[0]!=Snapshot(generation,head,state.event_count+1):
                raise ActivationRejected("fenced transaction mismatch")
        return receipt
