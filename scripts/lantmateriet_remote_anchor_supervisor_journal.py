"""One-shot restart-durable HOLD for the synthetic direct-child CAS fixture.

A committed admission precedes any worker launch. Even a verified local
receipt is diagnostic only. No restart may finalize, retry or release an
attempt. Cooperating local Linux fixture, not rollback-proof storage, remote
quiescence, owner authentication or a production entry point.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
import stat
import sys
from threading import Lock
try:
    import fcntl
except ImportError:
    fcntl = None

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_remote_anchor_worker import (
    _CASES, _fixture, _CLIENT, _SERVICE, _SUPERVISOR, Result, rehearse, verify_evidence,
)
from scripts.lantmateriet_remote_head_anchor import _own

# Public synthetic fixture key, distinct from the worker's three fixture keys.
_JOURNAL = Ed25519PrivateKey.from_private_bytes(b"\x55"*32)
DOMAIN = b"skog/synthetic-direct-child/admission-journal/v1\x00"
MAX_RECORD = 8192
_META = "CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS = "CREATE TABLE event (seq INTEGER PRIMARY KEY, payload BLOB NOT NULL)"
_SCHEMA = {"identity": _META, "event": _EVENTS}


def _binding(ledger_id):
    if not _hex(ledger_id,64):
        raise ActivationRejected("exact supervisor ledger identity required")
    return _canonical({"domain":"skog/synthetic-supervisor-journal/v1","ledger_id":ledger_id,
                       "keys":[_hash(_own(k)) for k in (_CLIENT,_SERVICE,_SUPERVISOR,_JOURNAL)]})


def _check_attempt(nonce, case, deadline_ms):
    if (not _hex(nonce,32) or type(case) is not str or case not in _CASES
            or type(deadline_ms) is not int or not 100 <= deadline_ms <= 10000):
        raise ActivationRejected("invalid fixed synthetic attempt")


def _seal(body):
    raw = _canonical({"body":body,"signature":_JOURNAL.sign(DOMAIN+_canonical(body)).hex()})
    if len(raw)>MAX_RECORD:
        raise ActivationRejected("supervisor journal record cap")
    return raw


def _unseal(raw):
    if type(raw) is not bytes or not 0<len(raw)<=MAX_RECORD:
        raise ActivationRejected("supervisor journal record bound")
    try:
        envelope = _json(raw)
        if (set(envelope)!={"body","signature"} or raw!=_canonical(envelope)
                or type(envelope["body"]) is not dict or not _hex(envelope["signature"],128)):
            raise ActivationRejected("noncanonical supervisor journal")
        body = envelope["body"]
        _JOURNAL.public_key().verify(bytes.fromhex(envelope["signature"]),DOMAIN+_canonical(body))
        return body
    except Exception as exc:
        raise ActivationRejected("invalid supervisor journal signature") from exc


def _decode(value, limit):
    if type(value) is not str or len(value)>limit*2:
        raise ActivationRejected("bounded evidence encoding")
    try:
        raw = bytes.fromhex(value)
    except ValueError as exc:
        raise ActivationRejected("invalid evidence encoding") from exc
    if raw.hex()!=value:
        raise ActivationRejected("noncanonical evidence encoding")
    return raw


def provision(root, ledger_id):
    """Explicit fresh fixture directory only; never inferred from worker stores."""
    if sys.platform!="linux" or fcntl is None:
        raise ActivationRejected("Linux fixture required")
    _provision(root,_binding(ledger_id))


def _provision(root,binding):
    root = Path(root)
    root.mkdir(mode=0o700)
    path = root/"supervisor.sqlite"
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _SCHEMA.values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)",(binding,))


@dataclass(frozen=True)
class Snapshot:
    state: str
    request_sha256: str | None = None
    outcome_sha256: str | None = None
    cleanup_confirmed: bool = False
    hold: bool = True
    release_authorized: bool = False


class SupervisorJournal:
    _binding_for = staticmethod(_binding)

    def __init__(self, root, ledger_id):
        if sys.platform!="linux" or fcntl is None:
            raise ActivationRejected("Linux fixture required")
        self.binding = self._binding_for(ledger_id)
        self.root = Path(root).absolute()
        if self.root.is_symlink() or not self.root.is_dir():
            raise ActivationRejected("existing fixture root required")
        self.root = self.root.resolve(strict=True)
        self.root_identity = self._identity(self.root.stat())
        self.path = self.root/"supervisor.sqlite"
        self.worker = self.root/"worker"
        self.lock = Lock()
        fd = os.open(self.path,os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK)
        self.file = os.fdopen(fd,"r+b")
        try:
            st = os.fstat(self.file.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
                raise ActivationRejected("unique regular supervisor journal required")
            fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self._transaction() as db:
                self._scan(db)
        except BaseException:
            self.file.close()
            raise

    @staticmethod
    def _identity(st):
        return st.st_dev,st.st_ino

    def close(self):
        with self.lock:
            self.file.close()

    @contextmanager
    def _transaction(self):
        if self.file.closed:
            raise ActivationRejected("supervisor journal closed")
        st,opened = self.path.lstat(),os.fstat(self.file.fileno())
        if (self.root.is_symlink() or self._identity(self.root.stat())!=self.root_identity
                or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1
                or self._identity(st)!=self._identity(opened)):
            raise ActivationRejected("supervisor journal identity changed")
        with closing(sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,
                                     timeout=5,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone()!=("delete",):
                raise ActivationRejected("supervisor journal mode")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                actual = {name:(kind,sql) for name,kind,sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual!={k:("table",v) for k,v in _SCHEMA.items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall()!=[(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone()!=("ok",)):
                    raise ActivationRejected("supervisor journal schema/identity")
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def _admission(self,nonce,case,deadline_ms):
        _check_attempt(nonce,case,deadline_ms)
        _,scope,_,_,_,_,request,_ = _fixture(nonce)
        return {"binding":_hash(self.binding),"phase":"ADMISSION","nonce":nonce,
                "case":case,"deadline_ms":deadline_ms,"scope":scope,
                "request_sha256":_hash(request),"hold":True,"release":False}

    def _outcome(self, admission_raw, admission, result):
        # No cleanup attestation -> no claim of receipt or reaping.
        if (type(result) is not Result or result.hold is not True):
            raise ActivationRejected("not a fixture HOLD result")
        if result.evidence is None:
            if result.receipt is not None:
                raise ActivationRejected("receipt without confirmed cleanup")
            return {"binding":_hash(self.binding),"phase":"OUTCOME","admission_sha256":_hash(admission_raw),
                    "state":"UNCONFIRMED_KEEP_HOLD","result":None,"hold":True,"release":False}
        verify_evidence(result,nonce=admission["nonce"],case=admission["case"],
                        deadline_ms=admission["deadline_ms"])
        record = {"status":result.status,"phase":result.phase,"exit_code":result.exit_code,
                  "elapsed_ms":result.elapsed_ms,"receipt":None if result.receipt is None else result.receipt.hex(),
                  "evidence":result.evidence.hex()}
        return {"binding":_hash(self.binding),"phase":"OUTCOME","admission_sha256":_hash(admission_raw),
                "state":"CONFIRMED_CLEANUP_KEEP_HOLD","result":record,"hold":True,"release":False}

    def _scan(self,db):
        rows = db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END "
                          "FROM event ORDER BY seq LIMIT 3",(MAX_RECORD,)).fetchall()
        if len(rows)>2 or [r[0] for r in rows]!=list(range(1,len(rows)+1)):
            raise ActivationRejected("supervisor journal transition/capacity")
        if not rows:
            if os.path.lexists(self.worker):
                raise ActivationRejected("worker exists without admission")
            return Snapshot("EMPTY_KEEP_HOLD"),None
        raw = rows[0][1]
        a = _unseal(raw)
        try:
            expected = self._admission(a["nonce"],a["case"],a["deadline_ms"])
            if _canonical(a)!=_canonical(expected):
                raise ActivationRejected("admission binding")
            if len(rows)==1:
                return Snapshot("PENDING_KEEP_HOLD",a["request_sha256"]),raw
            outcome_raw = rows[1][1]
            o = _unseal(outcome_raw)
            r = o["result"]
            if r is None:
                # The absence of attestation cannot imply that a child exited.
                result = Result("CLEANUP_UNCONFIRMED","STARTING",None,0,None,None)
            else:
                result = Result(r["status"],r["phase"],r["exit_code"],r["elapsed_ms"],
                                None if r["receipt"] is None else _decode(r["receipt"],2048),
                                _decode(r["evidence"],2048))
            if _canonical(o)!=_canonical(self._outcome(raw,a,result)):
                raise ActivationRejected("outcome binding")
            return Snapshot(o["state"],a["request_sha256"],_hash(outcome_raw),r is not None),raw
        except (KeyError,TypeError,ValueError) as exc:
            raise ActivationRejected("malformed supervisor journal") from exc

    def status(self):
        with self.lock,self._transaction() as db:
            return self._scan(db)[0]

    def _append(self,db,seq,body):
        db.execute("INSERT INTO event VALUES (?,?)",(seq,_seal(body)))
        self._scan(db)

    def run(self,nonce,case,*,deadline_ms=2000):
        """One irrevocable admission; only this invocation may append its outcome.

        A crash before outcome commit leaves pending HOLD. No recovery append
        from disk or republished evidence, no second attempt even after success.
        Cooperating exclusive file lock spans admission, worker and outcome.
        """
        a = self._admission(nonce,case,deadline_ms)
        with self.lock:
            with self._transaction() as db:
                if self._scan(db)[0].state!="EMPTY_KEEP_HOLD":
                    raise ActivationRejected("supervisor admission already consumed")
                self._append(db,1,a)
            # No worker launch before the durable admission COMMIT above.
            raw = _seal(a)
            result = rehearse(self.worker,nonce,case,deadline_ms=deadline_ms)
            outcome = self._outcome(raw,a,result)
            with self._transaction() as db:
                snapshot,stored = self._scan(db)
                if snapshot.state!="PENDING_KEEP_HOLD" or stored!=raw:
                    raise ActivationRejected("supervisor pending admission changed")
                self._append(db,2,outcome)
                return self._scan(db)[0]
