"""Opt-in local restart-durable synthetic remote-anchor request/outcome ledger.

Append REQUEST before dispatch or provider action; append RECEIPT only for an
authenticated exact outcome. A lone REQUEST is permanent HOLD for this fixture.
No reset, retry, inferred outcome, recovery grant, network or production wiring.
Trusted local files only: rollback of ledger(s), hostile code, distributed
fencing, trusted clocks and fs/power-loss guarantees are outside this model.
"""
from contextlib import closing,contextmanager
import os
from pathlib import Path
import sqlite3
import sys
try:
    import fcntl
except ImportError:
    fcntl=None

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_signed_activation import _epoch,_hex
from scripts.lantmateriet_reader_head_anchor import require_distinct,reject_sqlite_sidecars
from scripts.lantmateriet_remote_head_anchor import (
    AnchorClient,SyntheticAnchorService,MAX_FRAME,REQUEST,RESPONSE,_pub,_own,_open,_request,_state,
)

MAX_JOURNAL_CALLS=1024
_META="CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS=("CREATE TABLE event (seq INTEGER PRIMARY KEY, phase TEXT NOT NULL, "
         "frame BLOB NOT NULL, observed INTEGER NOT NULL)")
_SCHEMA={"identity":_META,"event":_EVENTS}


def _binding(role,journal_id,scope,client_key,server_key):
    _pub(client_key)
    _pub(server_key)
    if (role not in ("CLIENT","SERVICE") or not _hex(journal_id,64) or not _hex(scope,64)
            or journal_id==scope or client_key==server_key):
        raise ActivationRejected("independent journal identity/role/authorities required")
    return _canonical({"domain":"skog/synthetic-remote-anchor-ledger/v1","role":role,
                       "journal_id":journal_id,"scope":scope,
                       "client":_hash(client_key),"server":_hash(server_key)})


def provision_remote_journal(path,*,role,journal_id,scope,client_key,server_key):
    """Explicit empty fixture; never auto-created on reopen or populated from state."""
    binding=_binding(role,journal_id,scope,client_key,server_key)
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _SCHEMA.values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)",(binding,))


class RemoteJournal:
    def __init__(self,path,*,role,journal_id,scope,client_key,server_key,observation_only=False):
        if sys.platform!="linux" or fcntl is None:
            raise ActivationRejected("Linux flock required for remote fixture journal")
        self.path,self.role,self.scope=Path(path),role,scope
        self.binding=_binding(role,journal_id,scope,client_key,server_key)
        self.client,self.server=_pub(client_key),_pub(server_key)
        self.issuer,self.audience=_hash(client_key),_hash(server_key)
        self.observation_only=observation_only
        self.file=self.path.open("rb" if observation_only else "r+b")
        try:
            fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.status()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.file.close()

    @contextmanager
    def transaction(self):
        if self.file.closed:
            raise ActivationRejected("remote journal closed")
        st,opened=self.path.stat(),os.fstat(self.file.fileno())
        if (st.st_dev,st.st_ino)!=(opened.st_dev,opened.st_ino):
            raise ActivationRejected("remote journal inode changed")
        if self.observation_only:
            reject_sqlite_sidecars(self.path)
        mode="?mode=ro" if self.observation_only else "?mode=rw"
        with closing(sqlite3.connect(self.path.resolve().as_uri()+mode,
                                     uri=True,timeout=5,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone()!=("delete",):
                raise ActivationRejected("remote journal mode")
            if self.observation_only:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
            else:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
            try:
                actual={name:(kind,sql) for name,kind,sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual!={k:("table",v) for k,v in _SCHEMA.items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall()!=[(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone()!=("ok",)):
                    raise ActivationRejected("remote journal schema/identity")
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def _receipt(self,raw,request_raw,request,at):
        r=_open(raw,self.server,RESPONSE)
        if (set(r)!={"scope","issuer","audience","request_sha256","nonce","op","result","state","issued"}
                or r["scope"]!=self.scope or r["issuer"]!=self.audience or r["audience"]!=self.issuer
                or r["request_sha256"]!=_hash(request_raw) or r["nonce"]!=request["nonce"]
                or r["op"]!=request["op"] or not _epoch(r["issued"])
                or not request["issued"]<=r["issued"]<=at<request["expires"]):
            raise ActivationRejected("stored receipt binding/freshness")
        before=_state(request["before"])
        state=_state(r["state"])
        if r["result"]=="CONFLICT" and self.role=="SERVICE" and state!=before:
            return state
        if request["op"]=="VERIFY" and r["result"]=="MATCH" and state==before:
            return state
        if request["op"]=="CAS" and r["result"]=="APPLIED" and state==_state(request["after"]):
            return state
        raise ActivationRejected("stored receipt has no exact accepted outcome")

    def scan(self,db):
        rows=db.execute("SELECT seq,phase,CASE WHEN length(frame)<=? THEN frame END,observed "
                        "FROM event ORDER BY seq LIMIT ?",(MAX_FRAME,2*MAX_JOURNAL_CALLS+1)).fetchall()
        if len(rows)>2*MAX_JOURNAL_CALLS:
            raise ActivationRejected("remote journal capacity")
        nonces,last,pending,state=set(),0,None,None
        for expected,(seq,phase,raw,at) in enumerate(rows,1):
            if seq!=expected or type(raw) is not bytes or not _epoch(at) or at<last:
                raise ActivationRejected("remote journal malformed or regressed")
            if phase=="REQUEST" and pending is None:
                body=_open(raw,self.client,REQUEST)
                _request(body,self.scope,self.issuer,self.audience,at)
                if body["nonce"] in nonces:
                    raise ActivationRejected("remote journal replay")
                nonces.add(body["nonce"])
                pending=(raw,body)
            elif phase=="RECEIPT" and pending is not None:
                state=self._receipt(raw,*pending,at)
                pending=None
            else:
                raise ActivationRejected("remote journal invalid transition")
            last=at
        return len(rows),nonces,last,pending,state

    def status(self):
        """Read-only diagnostic, including pending exact request; no release."""
        with self.transaction() as db:
            return self.scan(db)

    def reserve(self,raw,at):
        if self.observation_only:
            raise ActivationRejected("read-only remote journal observation")
        with self.transaction() as db:
            count,nonces,last,pending,_=self.scan(db)
            if pending is not None or len(nonces)>=MAX_JOURNAL_CALLS or not _epoch(at) or at<last:
                raise ActivationRejected("remote journal HOLD or exhausted")
            db.execute("INSERT INTO event VALUES (?,?,?,?)",(count+1,"REQUEST",raw,at))
            self.scan(db)

    def finish(self,raw,at):
        if self.observation_only:
            raise ActivationRejected("read-only remote journal observation")
        with self.transaction() as db:
            count,_,last,pending,_=self.scan(db)
            if pending is None or not _epoch(at) or at<last:
                raise ActivationRejected("no pending remote journal request")
            db.execute("INSERT INTO event VALUES (?,?,?,?)",(count+1,"RECEIPT",raw,at))
            self.scan(db)


class DurableAnchorClient(AnchorClient):
    """Separate explicitly provisioned client fixture; pending denies reopen."""
    def __init__(self,*,journal_path,journal_id,scope,client_key,server_key,**kwargs):
        super().__init__(scope=scope,client_key=client_key,server_key=server_key,**kwargs)
        self.journal=RemoteJournal(journal_path,role="CLIENT",journal_id=journal_id,
                                  scope=scope,client_key=_own(client_key),server_key=server_key)
        try:
            _,self.nonces,self.last,pending,_=self.journal.status()
            if pending is not None:
                raise ActivationRejected("durable client HOLD: pending request")
        except BaseException:
            self.close()
            raise

    def close(self):
        self.journal.close()

    def _before_dispatch(self,raw,now):
        self.journal.reserve(raw,now)

    def _after_receipt(self,response,observed):
        self.journal.finish(response,observed)


class DurableSyntheticAnchorService(SyntheticAnchorService):
    """Explicit local service replay journal; pending denies reopen or action."""
    def __init__(self,backend,*,journal_path,journal_id,client_key,server_key,clock):
        super().__init__(backend,client_key=client_key,server_key=server_key,clock=clock)
        require_distinct(backend.path,journal_path)
        self.journal=RemoteJournal(journal_path,role="SERVICE",journal_id=journal_id,
                                  scope=self.scope,client_key=client_key,server_key=_own(server_key))
        try:
            _,self.nonces,self.last,pending,state=self.journal.status()
            if pending is not None:
                raise ActivationRejected("durable service HOLD: pending action")
            if state is not None:
                backend.verify(state)
            else:
                # A freshly provisioned empty ledger is not a migration or catch-up path.
                from scripts.lantmateriet_reader_head_anchor import witness_genesis
                backend.verify((0,witness_genesis(backend.binding)))
        except BaseException:
            self.close()
            raise

    def close(self):
        self.journal.close()

    def _before_action(self,raw,now):
        # Deny a changed backend even during this service lifetime.
        _,_,_,pending,state=self.journal.status()
        if pending is not None:
            raise ActivationRejected("durable service HOLD")
        if state is not None:
            self.backend.verify(state)
        else:
            from scripts.lantmateriet_reader_head_anchor import witness_genesis
            self.backend.verify((0,witness_genesis(self.backend.binding)))
        self.journal.reserve(raw,now)

    def _after_action(self,receipt,now):
        self.journal.finish(receipt,now)
