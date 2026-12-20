"""Offline retained high-water gate for the generation/key provider.

A distinct fixture identity prevents legacy dispatch from opening this store.
Both cooperating locks cover validation and exact witness-ahead append before
provider commit. Any mismatch fails closed; no repair/catch-up/retry/release.
Separate local SQLite files model retention, not physical independence.
"""
from contextlib import contextmanager,ExitStack
import os
from pathlib import Path
import stat

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_remote_head_anchor import _frame,_own,MAX_FRAME
from scripts.lantmateriet_remote_anchor_writer_rotation import (
    RotatingWriterService,_identity,RECEIPT,
)
from scripts.lantmateriet_remote_anchor_generation_fence import MAX_EVENTS,_provision
from scripts.lantmateriet_reader_head_anchor import (
    HeadAnchor,provision_anchor,require_distinct,witness_genesis,
)


def _provider_binding(service_id,writer_key,fence_key,service_key,witness_id):
    b = _json(_identity(service_id,writer_key,fence_key,service_key))
    if not _hex(witness_id,64) or witness_id==service_id:
        raise ActivationRejected("distinct provider witness identity required")
    b["domain"] = "skog/synthetic-witnessed-rotating-writer/v1"
    b["witness_id"] = witness_id
    return _canonical(b)


def _witness_binding(binding,witness_id):
    return _canonical({"domain":"skog/synthetic-provider-witness/v1",
                       "head_anchor_id":witness_id,"provider_binding_sha256":_hash(binding)})


def _paths(path,witness_path):
    p,w = Path(path).absolute(),Path(witness_path).absolute()
    if p.is_symlink() or w.is_symlink() or p.resolve()==w.resolve():
        raise ActivationRejected("distinct nonsymlink fixture paths required")
    return p.resolve(),w.resolve()


def provision(path,witness_path,*,witness_id,service_id,writer_key,fence_key,service_key):
    """Only explicit fresh pair; no adoption or rebuilding either retained store."""
    binding = _provider_binding(service_id,writer_key,fence_key,service_key,witness_id)
    path,witness_path = _paths(path,witness_path)
    if os.path.lexists(path) or os.path.lexists(witness_path):
        raise ActivationRejected("fresh provider and witness required")
    _provision(path,binding)
    provision_anchor(witness_path,_witness_binding(binding,witness_id))


class WitnessedRotatingWriterService(RotatingWriterService):
    """Exact signed event prefix plus separately retained compare-and-append.

    Lock order: provider SQLite write transaction, then witness flock. Keep
    witness lock until provider transaction has committed or rolled back.
    Cross-store failure intentionally sacrifices availability, preserving HOLD.
    """
    def __init__(self,path,witness_path,*,witness_id,service_id,writer_key,fence_key,service_key,clock):
        path,self.witness_path = _paths(path,witness_path)
        require_distinct(path,self.witness_path)
        st = self.witness_path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
            raise ActivationRejected("unique regular witness required")
        self.witness_inode = st.st_dev,st.st_ino
        binding = _provider_binding(service_id,writer_key,fence_key,_own(service_key),witness_id)
        self.witness_binding = _witness_binding(binding,witness_id)
        self._identity_binding = lambda *args: _provider_binding(*args,witness_id)
        super().__init__(path,service_id=service_id,writer_key=writer_key,fence_key=fence_key,
                         service_key=service_key,clock=clock)

    def _witness_file(self,anchor=None):
        st = self.witness_path.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1
                or (st.st_dev,st.st_ino)!=self.witness_inode):
            raise ActivationRejected("provider witness inode changed")
        if anchor is not None:
            opened = os.fstat(anchor.file.fileno())
            if (opened.st_dev,opened.st_ino)!=self.witness_inode:
                raise ActivationRejected("provider witness opened unexpected inode")

    def _history(self,db):
        # Full authenticated replay is mandatory before deriving prefix.
        scanned = self._scan(db)
        rows = db.execute("SELECT seq,CASE WHEN length(request)<=? THEN request END,"
                          "CASE WHEN length(receipt)<=? THEN receipt END,observed "
                          "FROM event ORDER BY seq LIMIT ?",(MAX_FRAME,MAX_FRAME,MAX_EVENTS+1)).fetchall()
        if len(rows)>MAX_EVENTS or len(rows)!=scanned[0].event_count:
            raise ActivationRejected("provider witness capacity or count mismatch")
        head = witness_genesis(self.witness_binding)
        history = []
        for seq,request,receipt,observed in rows:
            if type(request) is not bytes or type(receipt) is not bytes:
                raise ActivationRejected("bounded provider history required")
            digest = _hash(_canonical({"domain":"skog/synthetic-provider-witness-step/v1",
                "binding":_hash(self.witness_binding),"seq":seq,"previous":head,
                "request_sha256":_hash(request),"receipt_sha256":_hash(receipt),"observed":observed}))
            history.append((seq,digest,head))
            head = digest
        return (len(history),head),history,scanned

    def _verify_history(self,anchor,state,history):
        self._witness_file(anchor)
        with anchor.transaction() as ad:
            if (anchor.scan(ad)!=state
                    or ad.execute("SELECT seq,digest,previous FROM anchor ORDER BY seq LIMIT ?",
                                  (MAX_EVENTS+1,)).fetchall()!=history):
                raise ActivationRejected("provider and retained witness mismatch; HOLD")

    @contextmanager
    def _paired_transaction(self,*,advance=False):
        # ExitStack outlives the provider transaction so the witness lock
        # remains held through provider COMMIT, including exceptional exit.
        with ExitStack() as stack:
            with super()._transaction() as db:
                self._witness_file()
                require_distinct(self.path,self.witness_path)
                anchor = HeadAnchor(self.witness_path,self.witness_binding)
                stack.callback(anchor.close)
                self._witness_file(anchor)
                before,history,scanned = self._history(db)
                self._verify_history(anchor,before,history)
                yield db,scanned
                after,updated,_ = self._history(db)
                if advance:
                    if after[0]!=before[0]+1 or updated[:-1]!=history:
                        raise ActivationRejected("exact one-event provider successor required")
                    # Witness commits FIRST; no success until provider commit.
                    self._advance_witness(anchor,before,after)
                    self._verify_history(anchor,after,updated)
                elif before!=after or history!=updated:
                    raise ActivationRejected("read-only provider transaction changed history")
                else:
                    self._verify_history(anchor,before,history)

    @contextmanager
    def _transaction(self):
        with self._paired_transaction() as (db,_):
            yield db

    def _advance_witness(self,anchor,before,after):
        anchor.advance(before,after)

    def dispatch(self,raw):
        return self._dispatch(raw,None)

    def dispatch_at_prefix(self,raw,prefix):
        """One exact compare-and-append under both provider locks."""
        if (type(prefix) is not list or len(prefix)!=2 or type(prefix[0]) is not int
                or not 0<=prefix[0]<=MAX_EVENTS or not _hex(prefix[1],64)):
            raise ActivationRejected("exact admitted provider prefix required")
        return self._dispatch(raw,prefix)

    def _dispatch(self,raw,prefix):
        with self._paired_transaction(advance=True) as (db,scanned):
            if prefix is not None and list(self._history(db)[0])!=prefix:
                raise ActivationRejected("admitted provider prefix changed")
            state,nonces,last,used = scanned
            if state.event_count>=MAX_EVENTS:
                raise ActivationRejected("witnessed provider exhausted")
            now = self.clock()
            updated,_,body = self._apply_rotation(raw,now,state,nonces,last,used)
            receipt = _frame(body,self.key,RECEIPT)
            self._append(db,updated.event_count,raw,receipt,now)
            if self._scan(db)[0]!=updated:
                raise ActivationRejected("witnessed provider transaction mismatch")
        return receipt
