"""Read-only local observation and explicit signed confirmation of safe AFTER.

Separate exclusive witness + journal flocks; recovery never appends a reader
event or rewrites history. BEFORE and all potentially releasing event kinds
remain HOLD. Caller supplies trusted identity and independent authority.
"""
from contextlib import contextmanager

from scripts.lantmateriet_durable_reader_fence import _Journal, _identity
from scripts.lantmateriet_reader_head_witness import HeadWitness
from scripts.lantmateriet_reader_head_anchor import require_distinct
from scripts.lantmateriet_head_recovery_intent import (
    ALLOWED, HeadObservation, HeadRecoveryReceipt, recovery_bytes,
    encode_recovery, verify_recovery,
)
from scripts.lantmateriet_pinned_activation import ActivationRejected, _hash
from scripts.lantmateriet_signed_activation import _transaction


@contextmanager
def _fenced(census,*,reader_path,head_witness_path,registry_id,path,ledger_id,trusted_key,
            head_witness_id,head_recovery_key,orphan_resolution_key=None,
            head_anchor_id=None,head_anchor_path=None):
    from pathlib import Path
    if (head_recovery_key is None or len({Path(p).resolve() for p in
                    (reader_path,head_witness_path,path)})!=3):
        raise ActivationRejected("explicit independent recovery stores/authority required")
    if (head_anchor_path is None)!=(head_anchor_id is None):
        raise ActivationRejected("anchor path/identity mismatch")
    if head_anchor_path is not None:
        require_distinct(reader_path,head_witness_path,path,head_anchor_path)
    binding=_identity(census,registry_id,ledger_id,trusted_key,orphan_resolution_key,
                      head_witness_id,head_recovery_key,head_anchor_id)
    w=HeadWitness(head_witness_path,binding,anchor_path=head_anchor_path)
    try:
        j=_Journal(reader_path,binding,w,recovery_only=True)
        try:
            yield j,w,binding
        finally:
            j.close()
    finally:
        w.close()


def _observe(j,w,binding,db):
    rev,_,held,_=j.scan(db)
    actual=j._head(db)
    with w.transaction() as witnessdb:
        _,current,pending=w.scan(witnessdb)
    if pending is None:
        raise ActivationRejected("no pending witness")
    before,after=pending
    if current!=before:
        raise ActivationRejected("pending witness inconsistent")
    kind,digest="", "0"*64
    status="MISMATCH_HOLD"
    if actual==before:
        status="BEFORE_HOLD"
    elif actual==after and j._head(db,limit=before[0])==before:
        kind,raw=db.execute("SELECT kind,payload FROM event WHERE seq=?",(rev,)).fetchone()
        digest=_hash(raw)
        status="EXACT_AFTER_SAFE" if kind in ALLOWED and not held else "AFTER_UNSAFE_HOLD"
    return HeadObservation(_hash(binding),*before,*after,*actual,kind,digest,status)


def observe_pending_head(census,**kwargs):
    """No mutation (including no new START); no authority to recover."""
    with _fenced(census,**kwargs) as (j,w,binding):
        with j.transaction() as db:
            return _observe(j,w,binding,db)


def resolve_pending_head(census,intent,signature,*,clock,**kwargs):
    message=recovery_bytes(intent)
    with _fenced(census,**kwargs) as (j,w,binding):
        # Recovery is independently keyed, also distinct from the existing
        # activation-resolution authority. No activation mutation or release.
        with _transaction(kwargs["path"],kwargs["ledger_id"],kwargs["trusted_key"]) as (ledger,extended):
            if (not extended or ledger.execute("SELECT fingerprint FROM resolution_authority").fetchone()
                    == (_hash(kwargs["head_recovery_key"]),)):
                raise ActivationRejected("independent head recovery authority required")
        with j.transaction() as db:
            observed=_observe(j,w,binding,db)
            if observed!=intent.observation or observed.status!="EXACT_AFTER_SAFE":
                raise ActivationRejected("fresh exact safe AFTER required")
            raw=encode_recovery(intent,signature,clock())
            before=(observed.before_rev,observed.before_head)
            after=(observed.after_rev,observed.after_head)
            verify_recovery(raw,binding=binding,before=before,after=after)
            w._recover(before,after,raw)
            w.verify(after)
    return HeadRecoveryReceipt(_hash(message),*after)
