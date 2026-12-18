"""Synthetic persistent witness authority, not a real trusted service.

The third local file must be pinned by an independently retained authority head.
All operations are inert with respect to actual model access.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import os
from pathlib import Path
import sqlite3

import project_manager_ai_activation as activation
import project_manager_ai_anchor_custody as anchor
import project_manager_ai_evidence as evidence
import project_manager_ai_readiness_custody as ledger
from project_manager_ai_routing import _check, _sha

MAX_GENERATIONS = 2 * ledger.MAX_EVENTS
TTL = 300


@dataclass(frozen=True)
class AuthorityHead:
    generation: int
    sha256: str


@dataclass(frozen=True)
class Reservation:
    before: anchor.Witness
    staged: anchor.Witness
    acknowledged: anchor.Witness
    pending: ledger.Pending
    reserved_at: int
    expires_at: int


@dataclass(frozen=True)
class State:
    head: AuthorityHead
    stable: anchor.Witness
    reservation: Reservation | None
    last_time: int
    records: tuple[bytes, ...]


def _genesis(pin):
    return AuthorityHead(0,evidence._digest(evidence._canonical(
        {"schema":1,"kind":"authority_genesis","manifest_sha256":pin})))


def _valid(h):
    return (type(h) is AuthorityHead and type(h.generation) is int
            and 0 <= h.generation <= MAX_GENERATIONS and _sha(h.sha256))


def _next(w,kind,payload):
    raw = evidence._canonical({"schema":1,"generation":w.generation+1,
                              "previous_sha256":w.sha256,"kind":kind,"payload":payload})
    return anchor.Witness(w.generation+1,evidence._digest(raw))


def _predicted(before,pending,reserved_at):
    staged = _next(before,"pending",anchor._pending_payload(pending))
    ack = _next(staged,"ack",{"pending_sha256":staged.sha256,"head":asdict(pending.candidate)})
    return Reservation(before,staged,ack,pending,reserved_at,reserved_at+TTL)


def _payload(r):
    return {"before":asdict(r.before),"staged":asdict(r.staged),
            "acknowledged":asdict(r.acknowledged),"pending":anchor._pending_payload(r.pending),
            "reserved_at":r.reserved_at,"expires_at":r.expires_at}


class WitnessAuthority:
    """Exclusive local authority fixture: reserve -> stage -> commit -> ack -> seal.

    Lock order authority -> anchor -> readiness. No automatic discovery of a
    latest head, no cancellation, and no authority inferred from local files.
    """

    def __init__(self,path,anchor_custody,manifest_pin):
        _check(isinstance(anchor_custody,anchor.AnchorCustody) and _sha(manifest_pin)
               and anchor_custody._pin == manifest_pin,"authority binding")
        self._path = Path(path).absolute()
        for other in (anchor_custody._path,anchor_custody._readiness._path):
            _check(self._path.resolve()!=other.resolve() and not (
                self._path.exists() and other.exists() and self._path.samefile(other)),
                "distinct authority path")
        self._anchor,self._pin = anchor_custody,manifest_pin

    @contextmanager
    def _connection(self,write=False):
        db = None
        try:
            db = sqlite3.connect(self._path.as_uri()+("?mode=rw" if write else "?mode=ro"),
                                 uri=True,timeout=2,isolation_level=None)
            db.execute("PRAGMA trusted_schema=OFF")
            if write:
                _check(db.execute("PRAGMA journal_mode").fetchone()==("delete",),"journal mode")
                db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
        except sqlite3.Error as exc:
            raise evidence.LedgerError("authority storage hold") from exc
        finally:
            if db is not None:
                db.close()

    def initialize(self):
        s = self._anchor.inspect(anchor._genesis(self._pin))
        self._anchor._readiness.inspect(s.stable_head)
        try:
            fd = os.open(self._path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            os.close(fd)
        except OSError as exc:
            raise evidence.LedgerError("authority exclusive initialization denied") from exc
        with self._connection(write=True) as db:
            db.execute("CREATE TABLE metadata (manifest_sha256 TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?)",(self._pin,))
            db.execute("CREATE TABLE records (generation INTEGER PRIMARY KEY,payload BLOB NOT NULL)")
            db.commit()
        return _genesis(self._pin)

    def _replay(self,records):
        _check(type(records) is tuple and len(records)<=MAX_GENERATIONS,"authority history bound")
        h,stable,r,last = _genesis(self._pin),anchor._genesis(self._pin),None,0
        stable_ledger = ledger._genesis(self._pin)
        for raw in records:
            row = anchor._decode(raw)
            _check(set(row)=={"schema","generation","previous_sha256","kind","payload"}
                   and type(row["schema"]) is int and row["schema"]==1
                   and type(row["generation"]) is int and row["generation"]==h.generation+1
                   and row["previous_sha256"]==h.sha256,"authority lineage")
            p = row["payload"]
            _check(type(p) is dict,"authority payload")
            if row["kind"]=="reserve":
                _check(r is None and set(p)=={"before","staged","acknowledged","pending",
                                              "reserved_at","expires_at"}
                       and activation._time(p["reserved_at"]) and p["reserved_at"]>=last
                       and activation._time(p["expires_at"]),"reservation fields")
                intent = self._anchor._decode_pending(p["pending"])
                _check(intent.previous==stable_ledger and intent.previous.count*2==stable.generation,
                       "readiness lineage binding")
                r = _predicted(stable,intent,p["reserved_at"])
                _check(evidence._canonical(p)==evidence._canonical(_payload(r)),
                       "reservation exact prediction")
                last = r.reserved_at
            elif row["kind"]=="seal":
                _check(r is not None and set(p)=={"reservation_sha256","acknowledged","sealed_at"}
                       and p["reservation_sha256"]==h.sha256
                       and evidence._canonical(p["acknowledged"])==evidence._canonical(asdict(r.acknowledged))
                       and activation._time(p["sealed_at"])
                       and last<=p["sealed_at"]<r.expires_at,"seal binding")
                stable_ledger = r.pending.candidate
                stable,last,r = r.acknowledged,p["sealed_at"],None
            else:
                raise evidence.LedgerError("authority event")
            h = AuthorityHead(h.generation+1,evidence._digest(raw))
        return State(h,stable,r,last,records)

    def _load(self,db,expected):
        _check(_valid(expected),"independent authority head required")
        _check(db.execute("SELECT manifest_sha256 FROM metadata LIMIT 2").fetchall()==[(self._pin,)],
               "authority manifest")
        rows = db.execute("SELECT generation,length(payload),substr(payload,1,?) "
                          "FROM records ORDER BY generation LIMIT ?",
                          (anchor.MAX_ROW+1,MAX_GENERATIONS+1)).fetchall()
        _check(len(rows)<=MAX_GENERATIONS and all(type(n) is int and n==i and type(raw) is bytes
               and type(size) is int and 0<size<=anchor.MAX_ROW and len(raw)==size
               for i,(n,size,raw) in enumerate(rows,1)),"authority storage bounds")
        s = self._replay(tuple(raw for _,_,raw in rows))
        _check(s.head==expected,"authority rollback/tamper/unretained head")
        return s

    def inspect(self,head):
        with self._connection() as db:
            return self._load(db,head)

    def _checkpoint(self,stage):
        """No-op; overridden by crash fixtures only."""

    def _append(self,db,s,kind,payload):
        raw = evidence._canonical({"schema":1,"generation":s.head.generation+1,
              "previous_sha256":s.head.sha256,"kind":kind,"payload":payload})
        result = self._replay(s.records+(raw,))
        db.execute("INSERT INTO records(generation,payload) VALUES (?,?)",
                   (result.head.generation,raw))
        self._checkpoint("before_authority_commit")
        db.commit()
        self._checkpoint("after_authority_commit")
        return result.head

    def reserve(self,head,event,now):
        _check(activation._time(now) and activation._time(now+TTL),"reservation clock")
        with self._connection(write=True) as db:
            s = self._load(db,head)
            _check(s.reservation is None and now>=s.last_time,"reservation hold or clock rollback")
            local = self._anchor.inspect(s.stable)
            _check(local.pending is None,"anchor pending hold")
            observed = now if type(event) is activation.OwnerDecision else None
            pending = self._anchor._readiness.prepare(local.stable_head,event,now=observed)
            r = _predicted(s.stable,pending,now)
            return self._append(db,s,"reserve",_payload(r))

    def _active(self,s,now):
        r=s.reservation
        _check(r is not None and activation._time(now) and r.reserved_at<=now<r.expires_at,
               "no fresh reservation; hold")
        return r

    def stage(self,head,now):
        with self._connection(write=True) as db:
            r=self._active(self._load(db,head),now)
            raw=evidence._decode(r.pending.record)
            event=ledger.EVENT_TYPES[raw["kind"]](**raw["payload"])
            _check(type(event) is not activation.OwnerDecision or now<event.expires_at,
                   "owner expired before stage")
            w=self._anchor.stage(r.before,event,now=raw["observed_at"],expected_pending=r.pending)
            _check(w==r.staged,"stage prediction mismatch")
            return w

    def commit(self,head,now):
        with self._connection(write=True) as db:
            r=self._active(self._load(db,head),now)
            raw=evidence._decode(r.pending.record)
            _check(raw["kind"]!="owner" or now<raw["payload"]["expires_at"],
                   "owner expired before commit")
            _check(self._anchor.inspect(r.staged).pending==r.pending,"exact staged intent required")
            committed=self._anchor.commit(r.staged)
            _check(committed==r.pending.candidate,"commit prediction mismatch")
            return committed

    def acknowledge(self,head,now):
        with self._connection(write=True) as db:
            r=self._active(self._load(db,head),now)
            _check(self._anchor.inspect(r.staged).pending==r.pending,"exact staged intent required")
            w=self._anchor.acknowledge(r.staged)
            _check(w==r.acknowledged,"ack prediction mismatch")
            return w

    def seal(self,head,now):
        with self._connection(write=True) as db:
            s=self._load(db,head)
            r=self._active(s,now)
            local=self._anchor.inspect(r.acknowledged)
            _check(local.pending is None and local.stable_head==r.pending.candidate,
                   "exact acknowledgment required")
            self._anchor._readiness.inspect(local.stable_head)
            return self._append(db,s,"seal",{"reservation_sha256":head.sha256,
                                 "acknowledged":asdict(r.acknowledged),"sealed_at":now})

    def assess(self,head,now):
        try:
            with self._connection() as db:
                s=self._load(db,head)
                if s.reservation is not None:
                    return activation.Result("authority_pending_hold")
                if not activation._time(now) or now<s.last_time:
                    return activation.Result("authority_clock_hold")
                return self._anchor.assess(s.stable,now)
        except evidence.LedgerError:
            return activation.Result("authority_hold")
