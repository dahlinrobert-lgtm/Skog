"""Offline retained checkpoint for the scope SDK deadline journal.

The existing signed journal remains the authority for request and result.
A fifth, separately retained local HeadAnchor commits the exact journal/witness
prefix before the journal transaction commits. No catch-up, repair, release,
migration or physical independence proof. Trusted fixture roots only.
"""
import os
from pathlib import Path
import stat

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash
from scripts.lantmateriet_reader_head_anchor import (
    HeadAnchor,provision_anchor,require_distinct,witness_genesis,
)
from scripts.lantmateriet_azure_anchor_sdk_generation import _anchor_binding
from scripts.lantmateriet_azure_anchor_sdk_scope import _identity,_layout,_provider,_provision_layout
from scripts.lantmateriet_azure_anchor_sdk_deadline import DeadlineScopeSdkJournal,DeadlineGenerationJournal


def _protected_identity(service_id,witness_id,writer_key,fence_key,service_key):
    scope,ledger,anchor=_identity(service_id,witness_id,writer_key,fence_key,service_key)
    def derive(role,previous):
        return _hash(_canonical({"domain":"skog/synthetic-sdk-scope-retained/identity/v1",
                                 "scope":scope,"role":role,"previous":previous}))
    # Same canonical scope directory, but legacy journal entry points cannot
    # open even an empty protected pair. No migration of old scopes.
    return scope,derive("journal",ledger),derive("witness",anchor)


def _retained_binding(scope,ledger,anchor):
    local=_anchor_binding(ledger,scope,anchor)
    aid=_hash(_canonical({"domain":"skog/synthetic-sdk-scope-retained/id/v1",
                          "provider_scope":scope,"witness_sha256":_hash(local)}))
    return _canonical({"domain":"skog/synthetic-sdk-scope-retained/v1",
                       "head_anchor_id":aid,"provider_scope":scope,
                       "local_witness_sha256":_hash(local)})


def _paths(parent,retained_parent,scope):
    local=_layout(parent,scope)
    parent=local[0].parent
    other=Path(retained_parent).absolute()
    if (not other.is_dir() or other.resolve()!=other or other==parent
            or parent in other.parents or other in parent.parents):
        raise ActivationRejected("distinct canonical fixture parents required")
    retained=other/(scope+".sqlite")
    if retained.is_symlink():
        raise ActivationRejected("no retained store symlink")
    return local,retained


def provision_retained_scope(parent,retained_parent,*,service_id,witness_id,writer_key,
                             fence_key,service_key,clock):
    """Both domains fresh explicitly. Retained reservation precedes local creation."""
    scope,ledger,anchor=_protected_identity(service_id,witness_id,writer_key,fence_key,service_key)
    paths,retained=_paths(parent,retained_parent,scope)
    if os.path.lexists(paths[0]) or os.path.lexists(retained):
        raise ActivationRejected("scope or retained reservation exists; HOLD")
    # Exclusive creation; even a partial reservation is never reset.
    provision_anchor(retained,_retained_binding(scope,ledger,anchor))
    _provision_layout(paths,ledger,anchor,dict(service_id=service_id,witness_id=witness_id,
        writer_key=writer_key,fence_key=fence_key,service_key=service_key,clock=clock))


def _unique_regular(path):
    st=path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
        raise ActivationRejected("unique retained store required")
    return st.st_dev,st.st_ino


class _RetainedDeadlineJournal(DeadlineGenerationJournal):
    def __init__(self,root,ledger,anchor_path,anchor,provider,retained):
        self.retained=retained
        self.retained_inode=_unique_regular(retained.path)
        # Lock order: external retained flock (caller), journal, local witness,
        # provider. No handle or path of the retained witness passes to child.
        require_distinct(root/"supervisor.sqlite",anchor_path,provider.path,
                         provider.witness_path,retained.path)
        super().__init__(root,ledger,anchor_path,anchor,provider)

    def _retained_file(self):
        opened=os.fstat(self.retained.file.fileno())
        if (_unique_regular(self.retained.path)!=self.retained_inode
                or (opened.st_dev,opened.st_ino)!=self.retained_inode):
            raise ActivationRejected("retained checkpoint inode changed; HOLD")

    def _retained_history(self,db):
        # Semantically validate the same signed primary records through the
        # existing local witness history, then domain-separate the checkpoints.
        _,local=self._history(db)
        head=witness_genesis(self.retained.binding)
        history=[]
        for seq,digest,previous in local:
            nxt=_hash(_canonical({"domain":"skog/synthetic-sdk-scope-retained/step/v1",
                "binding":_hash(self.retained.binding),"seq":seq,"previous":head,
                "local_digest":digest,"local_previous":previous}))
            history.append((seq,nxt,head))
            head=nxt
        return (len(history),head),history

    def _verify_retained(self,state,history):
        self._retained_file()
        with self.retained.transaction() as rd:
            if (self.retained.scan(rd)!=state
                    or rd.execute("SELECT seq,digest,previous FROM anchor ORDER BY seq LIMIT 3").fetchall()!=history):
                raise ActivationRejected("scope retained prefix mismatch; HOLD")

    def _verify(self,db):
        local=super()._verify(db)
        self._verify_retained(*self._retained_history(db))
        return local

    def _append(self,db,seq,body):
        before,prior=self._retained_history(db)
        self._verify_retained(before,prior)
        super()._append(db,seq,body)
        # Local witness has committed but primary has not. Commit the external
        # exact successor before the primary and before any SDK dispatch.
        after,history=self._retained_history(db)
        if after[0]!=before[0]+1 or seq!=after[0] or history[:-1]!=prior:
            raise ActivationRejected("retained checkpoint not exact successor")
        self._advance_retained(before,after)
        self._verify_retained(after,history)

    def _advance_retained(self,before,after):
        self.retained.advance(before,after)


class RetainedScopeSdkJournal(DeadlineScopeSdkJournal):
    """New explicit offline candidate; never provision or repair on reopen.

    Both roots and provider configuration are trusted, independently retained
    in the threat model. Full rollback of all copies, alternate roots and direct
    legacy entry points remain outside this local proof.
    """
    def __init__(self,parent,retained_parent,*,service_id,witness_id,writer_key,
                 fence_key,service_key,clock):
        self.scope,self.ledger,self.anchor_id=_protected_identity(
            service_id,witness_id,writer_key,fence_key,service_key)
        self.paths,path=_paths(parent,retained_parent,self.scope)
        inode=_unique_regular(path)
        retained=HeadAnchor(path,_retained_binding(self.scope,self.ledger,self.anchor_id))
        self.retained=retained
        try:
            if _unique_regular(path)!=inode or (os.fstat(retained.file.fileno()).st_dev,
                    os.fstat(retained.file.fileno()).st_ino)!=inode:
                raise ActivationRejected("retained checkpoint changed during open")
            self.provider=_provider(self.paths,service_id=service_id,witness_id=witness_id,
                writer_key=writer_key,fence_key=fence_key,service_key=service_key,clock=clock)
            self._journal=_RetainedDeadlineJournal(self.paths[3],self.ledger,self.paths[4],
                                                  self.anchor_id,self.provider,retained)
        except BaseException:
            retained.close()
            raise

    def close(self):
        self._journal.close()
        self.retained.close()
