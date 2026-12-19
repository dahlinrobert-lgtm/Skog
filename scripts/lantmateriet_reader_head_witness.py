"""Independent logical local high-water witness for a synthetic reader journal.

A trusted second SQLite file records PREPARE before each journal commit and
CONFIRM afterwards. Any pending/missing/different head blocks; never catch up
or truncate automatically. This detects journal-only rollback/replacement,
not coordinated rollback of both stores, hostile code or power-loss proof.
"""
from contextlib import closing, contextmanager
try:
    import fcntl
except ImportError:
    fcntl = None
import os
from pathlib import Path
import sqlite3
import sys

from scripts.lantmateriet_pinned_activation import ActivationRejected, _hash, _canonical, _json
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_head_recovery_intent import verify_recovery
from scripts.lantmateriet_reader_head_anchor import (
    HeadAnchor, witness_genesis, witness_extend, require_distinct,
)

MAX_STEPS = 4096
_META = "CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS = ("CREATE TABLE checkpoint (seq INTEGER PRIMARY KEY, phase TEXT NOT NULL, "
           "before_rev INTEGER NOT NULL, before_head TEXT NOT NULL, "
           "after_rev INTEGER NOT NULL, after_head TEXT NOT NULL)")
_SCHEMA = {"identity":_META,"checkpoint":_EVENTS}
_RECOVERY = "CREATE TABLE recovery (seq INTEGER PRIMARY KEY, payload BLOB NOT NULL)"
_MAX_RECORD = 16384

def _schema(binding):
    return dict(_SCHEMA,recovery=_RECOVERY) if "head_recovery_key" in _json(binding) else _SCHEMA


def genesis(binding):
    return _hash(b"skog/reader-head/v1\x00"+binding)


def extend(head,seq,owner,kind,token,raw):
    return _hash(_canonical({"domain":"skog/reader-event/v1","previous":head,"seq":seq,
                            "session":owner,"kind":kind,"token":token,"payload_sha256":_hash(raw)}))


def provision_head(path,binding):
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _schema(binding).values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)",(binding,))


class HeadWitness:
    """Trusted, independently maintained, exclusive cooperating local witness."""
    def __init__(self,path,binding,*,anchor_path=None):
        if sys.platform!="linux" or fcntl is None:
            raise ActivationRejected("Linux flock required for head witness")
        self.path,self.binding = Path(path),binding
        if ("head_anchor_id" in _json(binding)) != (anchor_path is not None):
            raise ActivationRejected("required independent anchor unavailable")
        self.anchor = None
        if anchor_path is not None:
            require_distinct(path,anchor_path)
            self.anchor = HeadAnchor(anchor_path,binding)
        try:
            self.file = self.path.open("r+b")
        except BaseException:
            if self.anchor is not None:
                self.anchor.close()
            raise
        try:
            fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.transaction() as db:
                self.scan(db)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.file.close()
        if self.anchor is not None:
            self.anchor.close()

    @contextmanager
    def transaction(self):
        if self.file.closed:
            raise ActivationRejected("head witness closed")
        st,opened = self.path.stat(),os.fstat(self.file.fileno())
        if (st.st_dev,st.st_ino)!=(opened.st_dev,opened.st_ino):
            raise ActivationRejected("head witness inode changed")
        uri = self.path.resolve().as_uri()+"?mode=rw"
        with closing(sqlite3.connect(uri,uri=True,timeout=5,isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone()!=("delete",):
                raise ActivationRejected("head witness journal mode")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            try:
                actual = {name:(kind,sql) for name,kind,sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual!={k:("table",v) for k,v in _schema(self.binding).items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall()!=[(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone()!=("ok",)):
                    raise ActivationRejected("head witness identity/schema")
                if self.anchor is not None:
                    before=self._snapshot(db)
                    self.anchor.verify(before)
                yield db
                if self.anchor is not None:
                    after=self._snapshot(db)
                    if before!=after:
                        if after[0]!=before[0]+1 or self._snapshot(db,limit=before[0])!=before:
                            raise ActivationRejected("witness history not append-only")
                        # Advance independently before committing the witness.
                        # If either result is uncertain, mismatch stays blocked.
                        self.anchor.advance(before,after)
                    else:
                        self.anchor.verify(before)
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def scan(self,db):
        rows = db.execute("SELECT seq,phase,before_rev,before_head,after_rev,after_head "
                          "FROM checkpoint ORDER BY seq LIMIT ?",(2*MAX_STEPS+1,)).fetchall()
        if len(rows)>2*MAX_STEPS:
            raise ActivationRejected("head witness capacity")
        records={}
        if "head_recovery_key" in _json(self.binding):
            records=dict(db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload ELSE NULL END "
                                    "FROM recovery ORDER BY seq LIMIT ?",(_MAX_RECORD,MAX_STEPS+1)).fetchall())
            if len(records)>MAX_STEPS:
                raise ActivationRejected("recovery record cap")
        nonces=set()
        current,pending = (0,genesis(self.binding)),None
        for expected,(seq,phase,b_rev,b_head,a_rev,a_head) in enumerate(rows,1):
            if (seq!=expected or type(b_rev) is not int or type(a_rev) is not int
                    or not _hex(b_head,64) or not _hex(a_head,64)
                    or (b_rev,b_head)!=current or a_rev!=b_rev+1 or a_rev>MAX_STEPS):
                raise ActivationRejected("invalid witness transition")
            transition = ((b_rev,b_head),(a_rev,a_head))
            if phase=="PREPARE" and pending is None:
                pending=transition
            elif phase=="CONFIRM" and pending==transition:
                current,pending=transition[1],None
            elif phase=="RECOVER" and pending==transition and seq in records:
                raw=records.pop(seq)
                if type(raw) is not bytes:
                    raise ActivationRejected("invalid recovery payload")
                intent=verify_recovery(raw,binding=self.binding,before=transition[0],after=transition[1])
                if intent.nonce in nonces:
                    raise ActivationRejected("recovery nonce replay")
                nonces.add(intent.nonce)
                current,pending=transition[1],None
            else:
                raise ActivationRejected("invalid witness phase")
        if records:
            raise ActivationRejected("unbound recovery records")
        return len(rows),current,pending

    def _snapshot(self,db,limit=None):
        """Hash complete validated checkpoint history, including signed records."""
        count,_,_=self.scan(db)
        if limit is not None and not 0<=limit<=count:
            raise ActivationRejected("invalid witness prefix")
        count=count if limit is None else limit
        records={}
        if "head_recovery_key" in _json(self.binding):
            records=dict(db.execute("SELECT seq,payload FROM recovery WHERE seq<=?",(count,)))
        head=witness_genesis(self.binding)
        for row in db.execute("SELECT seq,phase,before_rev,before_head,after_rev,after_head "
                              "FROM checkpoint ORDER BY seq LIMIT ?",(count,)):
            head=witness_extend(head,row,records.get(row[0]))
        return count,head

    def verify(self,head):
        with self.transaction() as db:
            _,current,pending=self.scan(db)
            if pending is not None or current!=head:
                raise ActivationRejected("reader head mismatch or pending witness")

    def prepare(self,before,after):
        with self.transaction() as db:
            count,current,pending=self.scan(db)
            if pending is not None or current!=before or after[0]!=before[0]+1:
                raise ActivationRejected("reader head not eligible for prepare")
            db.execute("INSERT INTO checkpoint VALUES (?,?,?,?,?,?)",
                       (count+1,"PREPARE",*before,*after))
            self.scan(db)

    def confirm(self,before,after):
        with self.transaction() as db:
            count,current,pending=self.scan(db)
            if current!=before or pending!=(before,after):
                raise ActivationRejected("reader head not eligible for confirm")
            db.execute("INSERT INTO checkpoint VALUES (?,?,?,?,?,?)",
                       (count+1,"CONFIRM",*before,*after))
            self.scan(db)

    def _recover(self,before,after,raw):
        """Private signed append; caller must hold the actual journal fence."""
        with self.transaction() as db:
            count,current,pending=self.scan(db)
            if current!=before or pending!=(before,after):
                raise ActivationRejected("pending witness changed")
            verify_recovery(raw,binding=self.binding,before=before,after=after)
            db.execute("INSERT INTO recovery VALUES (?,?)",(count+1,raw))
            db.execute("INSERT INTO checkpoint VALUES (?,?,?,?,?,?)",
                       (count+1,"RECOVER",*before,*after))
            self.scan(db)
