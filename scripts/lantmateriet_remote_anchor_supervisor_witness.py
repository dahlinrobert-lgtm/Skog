"""Offline retained high-water gate for the one-shot supervisor journal.

Reuses the trusted local HeadAnchor as a separately retained store. Anchor
append precedes journal commit; any mismatch denies admission and recovery.
This models retention of one store while the other rolls back, not physical
independence, coordinated rollback defense, orphan or remote fencing proof.
Cooperating fixture callers must use this gate, not the legacy journal alone.
"""
from pathlib import Path
import os
import stat

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_signed_activation import _hex
from scripts.lantmateriet_reader_head_anchor import (
    HeadAnchor, provision_anchor, require_distinct, witness_genesis,
)
from scripts.lantmateriet_remote_anchor_supervisor_journal import (
    SupervisorJournal, MAX_RECORD, _binding, provision,
)


def _anchor_binding(ledger_id, anchor_id):
    ledger = _binding(ledger_id)
    if not _hex(anchor_id,64) or anchor_id==ledger_id:
        raise ActivationRejected("exact distinct supervisor witness identity required")
    return _canonical({"domain":"skog/synthetic-supervisor-witness/v1",
                       "head_anchor_id":anchor_id,"supervisor_binding_sha256":_hash(ledger)})


def _locations(root, anchor_path):
    root, anchor_path = Path(root).absolute(),Path(anchor_path).absolute()
    if root.is_symlink() or anchor_path.is_symlink():
        raise ActivationRejected("no symlink fixture roots")
    root, anchor_path = root.resolve(),anchor_path.resolve()
    if anchor_path==root or root in anchor_path.parents:
        raise ActivationRejected("witness must be outside supervisor fixture root")
    return root,anchor_path


def provision_pair(root, ledger_id, anchor_path, anchor_id):
    """Only new fixture locations; no witnessing/catch-up of existing data."""
    binding = _anchor_binding(ledger_id,anchor_id)
    root,anchor_path = _locations(root,anchor_path)
    if os.path.lexists(root) or os.path.lexists(anchor_path):
        raise ActivationRejected("fresh supervisor and witness required")
    # Failure between provisioning steps is not a recovery path.
    provision(root,ledger_id)
    provision_anchor(anchor_path,binding)


class WitnessedSupervisorJournal(SupervisorJournal):
    """One trusted cooperating local anchor, held across the entire attempt.

    Fixed lock order: supervisor journal, then separate anchor. No repair,
    catch-up or late outcome acceptance after restart. A crash between anchor
    and journal commit intentionally sacrifices availability, preserving HOLD.
    """
    _anchor_binding_for = staticmethod(_anchor_binding)

    def __init__(self, root, ledger_id, anchor_path, anchor_id):
        binding = self._anchor_binding_for(ledger_id,anchor_id)
        root,anchor_path = _locations(root,anchor_path)
        self.anchor = None
        super().__init__(root,ledger_id)
        try:
            require_distinct(self.path,anchor_path)
            st = anchor_path.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
                raise ActivationRejected("unique regular witness required")
            self.anchor = HeadAnchor(anchor_path,binding)
            with self._transaction() as db:
                self._verify(db)
        except BaseException:
            self.close()
            raise

    def close(self):
        # Both locks remain held until the inherited run/status mutex releases.
        with self.lock:
            if self.anchor is not None:
                self.anchor.close()
            self.file.close()

    def _anchor_file(self):
        st = self.anchor.path.lstat()
        opened = os.fstat(self.anchor.file.fileno())
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=1
                or self._identity(st)!=self._identity(opened)):
            raise ActivationRejected("supervisor witness inode changed")

    def _history(self, db):
        # Reuse full semantic validation of signed admission and outcome.
        self._scan(db)
        rows = db.execute("SELECT seq,CASE WHEN length(payload)<=? THEN payload END "
                          "FROM event ORDER BY seq LIMIT 3",(MAX_RECORD,)).fetchall()
        if len(rows)>2:
            raise ActivationRejected("supervisor witness capacity")
        head = witness_genesis(self.anchor.binding)
        history = []
        for seq,raw in rows:
            if type(raw) is not bytes:
                raise ActivationRejected("bounded supervisor payload")
            digest = _hash(_canonical({"domain":"skog/synthetic-supervisor-witness-step/v1",
                                       "binding":_hash(self.anchor.binding),
                                       "seq":seq,"previous":head,"record_sha256":_hash(raw)}))
            history.append((seq,digest,head))
            head = digest
        return (len(history),head),history

    def _verify_history(self,state,history):
        self._anchor_file()
        with self.anchor.transaction() as ad:
            if (self.anchor.scan(ad)!=state
                    or ad.execute("SELECT seq,digest,previous FROM anchor ORDER BY seq LIMIT 3").fetchall()!=history):
                raise ActivationRejected("supervisor journal and retained witness mismatch; HOLD")

    def _verify(self,db):
        state,history = self._history(db)
        self._verify_history(state,history)
        return state

    def status(self):
        with self.lock,self._transaction() as db:
            self._verify(db)
            return self._scan(db)[0]

    def _append(self,db,seq,body):
        # Called by the inherited one-shot run under both cooperating locks.
        before = self._verify(db)
        super()._append(db,seq,body)
        after,history = self._history(db)
        if after[0]!=before[0]+1 or seq!=after[0]:
            raise ActivationRejected("non-successor supervisor witness")
        # Commit anchor FIRST, before the outer journal transaction commits.
        # If either side is uncertain, do not paper over the mismatch.
        self.anchor.advance(before,after)
        self._verify_history(after,history)
