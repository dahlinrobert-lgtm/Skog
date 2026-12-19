"""Offline-only signed reconciliation assessment ledger.

Records a separately authorized assessment of exact APPLIED receipt evidence
while fresh read-only observation holds all three cooperating local locks.
Never completes a pending journal, retries, releases, mutates anchor, resumes
workers or authorizes deletion. No distributed quiescence/rollback proof.
"""
from contextlib import closing,contextmanager
from dataclasses import asdict,dataclass
import os
from pathlib import Path
import sqlite3
import sys
try:
    import fcntl
except ImportError:
    fcntl=None

from cryptography.exceptions import InvalidSignature
from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_signed_activation import _epoch,_hex
from scripts.lantmateriet_reader_head_anchor import require_distinct
from scripts.lantmateriet_remote_head_anchor import _own,_pub,MAX_FRAME
from scripts.lantmateriet_remote_anchor_observation import (
    ObservationChallenge,ObservationVerifier,locked_pending_observation,
)

DOMAIN=b"skog/synthetic-remote-anchor/reconciliation-intent/v1\x00"
WINDOW=30
MAX_RECORDS=256
MAX_RECORD=12288
_META="CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS="CREATE TABLE assessment (seq INTEGER PRIMARY KEY, payload BLOB NOT NULL)"
_SCHEMA={"identity":_META,"assessment":_EVENTS}
DISPOSITION="RECORD_VERIFIED_APPLIED_KEEP_HOLD"


@dataclass(frozen=True)
class ReconciliationIntent:
    ledger_id:str
    scope:str
    request_sha256:str
    observation_sha256:str
    nonce:str
    issued_at:int
    expires_at:int
    disposition:str=DISPOSITION


@dataclass(frozen=True)
class AssessmentReceipt:
    record_sha256:str
    request_sha256:str
    assessment_recorded:bool=True
    hold:bool=True
    release_authorized:bool=False
    deletion_authorized:bool=False


def intent_bytes(i):
    if (type(i) is not ReconciliationIntent
            or not all(_hex(v,64) for v in (i.ledger_id,i.scope,i.request_sha256,i.observation_sha256))
            or i.ledger_id==i.scope or not _hex(i.nonce,32)
            or not _epoch(i.issued_at) or not _epoch(i.expires_at)
            or not 0<i.expires_at-i.issued_at<=WINDOW or i.disposition!=DISPOSITION):
        raise ActivationRejected("invalid reconciliation intent")
    return DOMAIN+_canonical(asdict(i))


def _identity(ledger_id,scope,client_id,service_id,client_key,server_key,observer_key,decision_key):
    keys=(client_key,server_key,observer_key,decision_key)
    for k in keys:
        _pub(k)
    ids=(ledger_id,scope,client_id,service_id)
    if not all(_hex(v,64) for v in ids) or len(set(ids))!=4 or len(set(keys))!=4:
        raise ActivationRejected("independent reconciliation identity and authorities required")
    return _canonical({"domain":"skog/synthetic-reconciliation-ledger/v1","ledger_id":ledger_id,
                       "scope":scope,"client_id":client_id,"service_id":service_id,
                       "keys":[_hash(k) for k in keys]})


def provision_assessment(path,**identity):
    binding=_identity(**identity)
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _SCHEMA.values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)",(binding,))


def _decode_frame(value):
    if type(value) is not str or len(value)>2*MAX_FRAME:
        raise ActivationRejected("assessment frame bound")
    try:
        raw=bytes.fromhex(value)
    except ValueError as exc:
        raise ActivationRejected("assessment frame encoding") from exc
    if raw.hex()!=value:
        raise ActivationRejected("noncanonical assessment frame")
    return raw


class AssessmentLedger:
    def __init__(self,path,**identity):
        if sys.platform!="linux" or fcntl is None:
            raise ActivationRejected("Linux flock required for assessment journal")
        self.binding=_identity(**identity)
        self.identity=identity
        self.key=_pub(identity["decision_key"])
        self.path=Path(path)
        self.file=self.path.open("r+b")
        try:
            fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.transaction() as db:
                self.scan(db)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.file.close()

    @contextmanager
    def transaction(self):
        if self.file.closed:
            raise ActivationRejected("assessment ledger closed")
        st,opened=self.path.stat(),os.fstat(self.file.fileno())
        if (st.st_dev,st.st_ino)!=(opened.st_dev,opened.st_ino):
            raise ActivationRejected("assessment inode changed")
        with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=rw",uri=True,
                                     timeout=5,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone()!=("delete",):
                raise ActivationRejected("assessment journal mode")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                actual={name:(kind,sql) for name,kind,sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual!={k:("table",v) for k,v in _SCHEMA.items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall()!=[(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone()!=("ok",)):
                    raise ActivationRejected("assessment identity/schema")
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def _intent(self,i,signature,q,original,at):
        cfg=self.identity
        if (type(signature) is not bytes or len(signature)!=64 or not _epoch(at)
                or i.ledger_id!=cfg["ledger_id"] or i.scope!=cfg["scope"]
                or i.request_sha256!=q.request_sha256 or i.observation_sha256!=_hash(original)
                or not i.issued_at<=at<i.expires_at or i.nonce==q.nonce
                or q.scope!=cfg["scope"] or q.client_journal_id!=cfg["client_id"]
                or q.service_journal_id!=cfg["service_id"]):
            raise ActivationRejected("assessment intent binding/freshness")
        try:
            self.key.verify(signature,intent_bytes(i))
        except InvalidSignature as exc:
            raise ActivationRejected("invalid independent decision signature") from exc

    def _verify_record(self,raw):
        if type(raw) is not bytes or not 0<len(raw)<=MAX_RECORD:
            raise ActivationRejected("assessment record bound")
        try:
            r=_json(raw)
            if set(r)!={"intent","signature","original_q","original","fresh_q","fresh","recorded_at"} or raw!=_canonical(r):
                raise ActivationRejected("noncanonical assessment record")
            i=ReconciliationIntent(**r["intent"])
            q=ObservationChallenge(**r["original_q"])
            fresh_q=ObservationChallenge(**r["fresh_q"])
            original,fresh=_decode_frame(r["original"]),_decode_frame(r["fresh"])
            at=r["recorded_at"]
            if not _hex(r["signature"],128):
                raise ActivationRejected("assessment signature encoding")
            self._intent(i,bytes.fromhex(r["signature"]),q,original,at)
            if (fresh_q.scope,fresh_q.client_journal_id,fresh_q.service_journal_id,fresh_q.request_sha256)!=(
                    q.scope,q.client_journal_id,q.service_journal_id,q.request_sha256):
                raise ActivationRejected("fresh observation scope differs")
            if len({q.nonce,fresh_q.nonce,i.nonce})!=3 or fresh_q.issued_at<i.issued_at:
                raise ActivationRejected("fresh observation challenge not independent")
            cfg=self.identity
            v=ObservationVerifier(observer_key=cfg["observer_key"],client_key=cfg["client_key"],
                                  server_key=cfg["server_key"],clock=lambda:at)
            a=v.verify(q,original)
            b=v.verify(fresh_q,fresh)
            if a["issued"]>i.issued_at or b["issued"]<i.issued_at:
                raise ActivationRejected("assessment chronology")
            if a["classification"]!="APPLIED_RECEIPT_HOLD" or b["classification"]!="APPLIED_RECEIPT_HOLD":
                raise ActivationRejected("exact current applied receipt required")
            ignored={"challenge_sha256","nonce","issued"}
            if {k:v for k,v in a.items() if k not in ignored}!={k:v for k,v in b.items() if k not in ignored}:
                raise ActivationRejected("observation changed since decision")
            return i,q,fresh_q,at
        except (TypeError,KeyError,ValueError,RecursionError) as exc:
            raise ActivationRejected("invalid assessment record") from exc

    def scan(self,db):
        rows=db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END FROM assessment "
                        "ORDER BY seq LIMIT ?",(MAX_RECORD,MAX_RECORDS+1)).fetchall()
        if len(rows)>MAX_RECORDS:
            raise ActivationRejected("assessment capacity")
        nonces,requests,last=set(),set(),0
        for seq,(actual,raw) in enumerate(rows,1):
            if actual!=seq:
                raise ActivationRejected("assessment sequence")
            i,q,f,at=self._verify_record(raw)
            new={i.nonce,q.nonce,f.nonce}
            if at<last or nonces.intersection(new) or i.request_sha256 in requests:
                raise ActivationRejected("assessment replay or clock regression")
            nonces.update(new)
            requests.add(i.request_sha256)
            last=at
        return len(rows),nonces,requests,last

    def _append(self,raw):
        with self.transaction() as db:
            count,_,_,_=self.scan(db)
            if count>=MAX_RECORDS:
                raise ActivationRejected("assessment ledger exhausted")
            db.execute("INSERT INTO assessment VALUES (?,?)",(count+1,raw))
            self.scan(db)

    def assess(self,i,signature,q,original,fresh_q,*,binding,client_path,service_path,anchor_path,
               observer_key,clock):
        """Append only a verified assessment, under all three local read locks."""
        cfg=self.identity
        intent_bytes(i)
        at=clock()
        self._intent(i,signature,q,original,at)
        if _own(observer_key)!=cfg["observer_key"]:
            raise ActivationRejected("wrong observer authority")
        require_distinct(self.path,client_path,service_path,anchor_path)
        with locked_pending_observation(fresh_q,binding=binding,client_path=client_path,
                 service_path=service_path,anchor_path=anchor_path,client_key=cfg["client_key"],
                 server_key=cfg["server_key"],observer_key=observer_key,clock=clock) as fresh:
            now=clock()
            if now<at:
                raise ActivationRejected("assessment clock regression")
            raw=_canonical({"intent":asdict(i),"signature":signature.hex(),"original_q":asdict(q),
                            "original":original.hex(),"fresh_q":asdict(fresh_q),"fresh":fresh.hex(),
                            "recorded_at":now})
            self._verify_record(raw)
            self._append(raw)
            return AssessmentReceipt(_hash(raw),i.request_sha256)
